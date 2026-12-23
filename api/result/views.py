from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet, ViewSet
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db import transaction

from game.models import SelectedGame, ResultConfig, WinCondition
from league.models import GameStanding, LeagueStatus
from services.standings_snapshot import rebuild_game_snapshot, rebuild_league_snapshot
from season.models import Season
from season.serializer import SeasonSerializer
from . import queries
from .models import Result
from .serializers import (
    MatchResultSubmissionSerializer,
    ResultSerializer,
    get_allowed_game_link_domains,
)
from .services import finalize_results, get_game_standings_data, get_tie_groups


class IsAdminOrMemberInCurrentLeague(permissions.BasePermission):
    """
    Custom permission to allow only admins or league members in a running season to perform actions.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        # For 'create' action, we need to check the SelectedGame in the payload
        if view.action == "create":
            selected_game_id = request.data.get("selected_game")
            if not selected_game_id:
                return False

            try:
                selected_game = SelectedGame.objects.select_related(
                    "league__season"
                ).get(id=selected_game_id)
                season = selected_game.league.season

                # Check if season is current  or RUNNING)
                if season.status != Season.SeasonStatus.RUNNING:
                    return False

                # Check if user is a member of the league
                # League.members is M2M to SeasonParticipant. SeasonParticipant.profile.user = user
                return selected_game.league.members.filter(
                    profile__user=request.user
                ).exists()
            except SelectedGame.DoesNotExist:
                return False

        return True


class ResultViewSet(ModelViewSet):
    """
    API viewset for viewing and creating individual results.
    """
    queryset = Result.objects.all()
    serializer_class = ResultSerializer
    filterset_fields = ["selected_game", "player_profile"]

    def get_permissions(self):
        """
        Determines the permissions for the current action.
        """
        if self.action == "create":
            return [IsAdminOrMemberInCurrentLeague()]
        if self.action in ["list", "retrieve"]:
            return [permissions.IsAuthenticated()]
        return [permissions.IsAdminUser()]


class MatchResultViewSet(ViewSet):
    """
    Manages match results within a league with support for operations like creation, retrieval,
    tie resolution, and listing results.

    This class extends a `ViewSet` to provide API endpoints for handling match results. It includes
    tie-breaking logic and ensures the validation and finalization of results while considering league
    configurations, game selections, and player profiles. The class works interactively with serializers
    and external utility functions for result processing and tie detection.

    Attributes:
        None

    Methods:
        get_permissions():
            Determines the permissions required for the requested action.

        create(request, *args, **kwargs):
            Handles the creation of match results, including validation, tie resolution, and
            result finalization.

        list(request):
            Retrieves a list of match results filtered by season, league, and selected game.

        retrieve(request, pk=None):
            Fetches a specific match result by its primary key.

        seasons_with_results(request):
            Retrieves a list of seasons that have associated match results.
    """

    def get_permissions(self):
        if self.action == "create":
            return [IsAdminOrMemberInCurrentLeague()]
        if self.action == "destroy":
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

    def _fnum(self, x, default=None):
        """
        Safely converts a value to float, returning a default if conversion fails.
        """
        try:
            return float(x)
        except (TypeError, ValueError):
            return default

    def _get_tie_groups(self, rows, base_field, use_points, tbs, level):
        """
        Delegates tie detection to the service layer.
        """
        return get_tie_groups(rows, base_field, use_points, tbs, level)

    def _finalize_results(
        self,
        serializers,
        rows,
        base_field,
        use_points,
        tbs,
        selected_game,
        league,
        decisive_tb=None,
        needing_pids=None,
        game_link=None,
        update_game_link=False,
    ):
        """
        Finalizes and saves the result set, and returns the serialized results and standings.
        """
        with transaction.atomic():
            saved = finalize_results(
                serializers,
                rows,
                base_field,
                use_points,
                tbs,
                selected_game,
                league,
                decisive_tb,
                needing_pids,
            )
            if update_game_link:
                selected_game.game_link = game_link or ""
                selected_game.save(update_fields=["game_link", "updated_at"])

        game_standings = get_game_standings_data(league, selected_game.id)
        game_records = {}
        if any(result.points is not None and result.points >= 2 for result in saved):
            game_records = queries.get_game_records_map(selected_game.game_id)

        return Response(
            {
                "results": ResultSerializer(
                    saved, many=True, context={"game_records": game_records}
                ).data,
                "game_standings": game_standings,
            },
            status=status.HTTP_201_CREATED,
        )

    def create(self, request, *args, **kwargs):
        selected_game_id = request.data.get("selected_game")
        result_data = request.data.get("results", [])
        requested_tb_id = (request.data.get("tiebreaker") or {}).get("id")

        if (
            not selected_game_id
            or not isinstance(result_data, list)
            or len(result_data) < 2
        ):
            return Response(
                {"detail": "Invalid payload."}, status=status.HTTP_400_BAD_REQUEST
            )

        submission_serializer = MatchResultSubmissionSerializer(data=request.data)
        if not submission_serializer.is_valid():
            return Response(
                submission_serializer.errors, status=status.HTTP_400_BAD_REQUEST
            )
        game_link = submission_serializer.validated_data.get("game_link")
        update_game_link = "game_link" in submission_serializer.validated_data

        try:
            selected_game = SelectedGame.objects.select_related(
                "game", "league__season"
            ).get(pk=selected_game_id)
            result_config = ResultConfig.objects.get(game=selected_game.game)
        except (SelectedGame.DoesNotExist, ResultConfig.DoesNotExist):
            return Response(
                {"detail": "Game or Config not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        league = selected_game.league
        season = league.season

        # Per-match (per game) win condition: one selected for the whole result set.
        win_condition_id = request.data.get("win_condition")
        win_condition = WinCondition.objects.filter(
            pk=win_condition_id, result_config=result_config
        ).first()
        if not win_condition:
            return Response(
                {"detail": "Win condition is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tbs = list(win_condition.tie_breakers.order_by("-order"))

        if win_condition.is_points:
            use_points = True
            base_field = "points"
        elif win_condition.is_option:
            # Lower option.order wins; ties only between players with the same option.
            use_points = False
            base_field = "win_condition_option_order"
        else:
            return Response(
                {"detail": "Unsupported win condition type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(result_data) != league.members.count():
            return Response(
                {"detail": "Incorrect result count."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializers, seen = [], set()
        for entry in result_data:
            entry.update(
                {
                    "selected_game": selected_game.id,
                    "league": league.id,
                    "season": season.id,
                    "win_condition": win_condition.id,
                }
            )
            if win_condition.is_points:
                # Points WCs cannot have an option; clear if frontend sent one.
                entry["win_condition_option"] = None
            player_profile_id = entry.get("player_profile")
            if player_profile_id in seen:
                return Response(
                    {"detail": "Duplicate player."}, status=status.HTTP_400_BAD_REQUEST
                )
            seen.add(player_profile_id)

            # Check for existing result to update
            existing_result = Result.objects.filter(
                selected_game=selected_game, player_profile_id=player_profile_id
            ).first()

            if existing_result:
                s = ResultSerializer(
                    existing_result, data=entry, context={"request": request}
                )
            else:
                s = ResultSerializer(data=entry, context={"request": request})

            if not s.is_valid():
                return Response(s.errors, status=status.HTTP_400_BAD_REQUEST)
            serializers.append(s)

        rows = [s.validated_data for s in serializers]

        # For OPTION win conditions, ranking is by WinConditionOption.order (lower wins).
        # Inject a numeric base value into each row so services.* stays generic.
        if win_condition.is_option:
            for row in rows:
                opt = row.get("win_condition_option")
                row["win_condition_option_order"] = (
                    opt.order if opt is not None else float("inf")
                )

        # If a tie breaker was requested, ensure it actually belongs to this win condition.
        if requested_tb_id is not None and requested_tb_id not in {tb.id for tb in tbs}:
            return Response(
                {"detail": "Tie breaker doesn't belong to win condition."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Initial tie check
        if requested_tb_id is None:
            groups = self._get_tie_groups(rows, base_field, use_points, tbs, -1)
            if not groups or not tbs:
                return self._finalize_results(
                    serializers,
                    rows,
                    base_field,
                    use_points,
                    tbs,
                    selected_game,
                    league,
                    game_link=game_link,
                    update_game_link=update_game_link,
                )

            next_tb = tbs[0]
            return Response(
                {
                    "detail": "Tie detected.",
                    "unresolved_tie": True,
                    "required_tie_breaker": {
                        "id": next_tb.id,
                        "name": next_tb.name,
                        "order": next_tb.order,
                        "higher_wins": next_tb.higher_wins,
                    },
                    "tie_groups": [
                        {
                            "points": g[0].get("points"),
                            "position": g[0].get("position"),
                            "players": [r["player_profile"].id for r in g],
                        }
                        for g in groups
                    ],
                },
                status=status.HTTP_202_ACCEPTED,
            )

        # TB Resolution
        tb_map = {tb.id: idx for idx, tb in enumerate(tbs)}
        if requested_tb_id not in tb_map:
            return Response(
                {"detail": "Invalid TB."}, status=status.HTTP_400_BAD_REQUEST
            )

        level = tb_map[requested_tb_id]
        prev_groups = self._get_tie_groups(rows, base_field, use_points, tbs, level - 1)
        needing_pids = {r["player_profile"].id for g in prev_groups for r in g}

        if any(
            self._fnum(r.get("tie_breaker_value")) is None
            for r in rows
            if r["player_profile"].id in needing_pids
        ):
            return Response(
                {
                    "detail": "Missing TB values.",
                    "required_tie_breaker": {"id": requested_tb_id},
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        remaining = self._get_tie_groups(rows, base_field, use_points, tbs, level)
        if remaining and level + 1 < len(tbs):
            next_tb = tbs[level + 1]
            return Response(
                {
                    "detail": "Still tied.",
                    "unresolved_tie": True,
                    "required_tie_breaker": {
                        "id": next_tb.id,
                        "name": next_tb.name,
                        "order": next_tb.order,
                        "higher_wins": next_tb.higher_wins,
                    },
                    "tie_groups": [
                        {
                            "points": g[0].get("points"),
                            "position": g[0].get("position"),
                            "players": [r["player_profile"].id for r in g],
                        }
                        for g in remaining
                    ],
                },
                status=status.HTTP_202_ACCEPTED,
            )

        return self._finalize_results(
            serializers,
            rows,
            base_field,
            use_points,
            tbs,
            selected_game,
            league,
            decisive_tb=tbs[level],
            needing_pids=needing_pids,
            game_link=game_link,
            update_game_link=update_game_link,
        )

    def list(self, request):
        season_id = request.query_params.get("season")
        league = request.query_params.get("league")
        selected_game_id = request.query_params.get("selected_game")

        if any(v == "undefined" for v in [season_id, league, selected_game_id]):
            return Response(
                {"detail": "Invalid parameters."}, status=status.HTTP_400_BAD_REQUEST
            )

        qs = Result.objects.all().select_related(
            "player_profile",
            "selected_game",
            "selected_game__game",
            "win_condition",
            "win_condition_option",
            "decisive_tie_breaker",
        ).prefetch_related("factions")

        if season_id:
            qs = qs.filter(season_id=season_id)
        if league:
            qs = qs.filter(league=league)
        if selected_game_id:
            qs = qs.filter(selected_game_id=selected_game_id)

        return Response(ResultSerializer(qs, many=True).data)

    def retrieve(self, request, pk=None):
        try:
            obj = Result.objects.get(pk=pk)
            return Response(ResultSerializer(obj).data)
        except Result.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

    def destroy(self, request, pk=None):
        """
        Deletes all Results for the given selected_game id (pk).
        """
        try:
            selected_game = SelectedGame.objects.get(pk=pk)
            results = Result.objects.filter(selected_game=selected_game)
            if not results.exists():
                return Response(
                    {"detail": "No results found for this game."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            with transaction.atomic():
                # Delete results
                results.delete()
                selected_game.game_link = ""
                selected_game.save(update_fields=["game_link", "updated_at"])
                # Delete game standings
                GameStanding.objects.filter(selected_game=selected_game).delete()

                # Revert league status if it was DONE
                league = selected_game.league
                if league.status == LeagueStatus.DONE:
                    league.status = LeagueStatus.PLAYING
                    league.save(update_fields=["status", "updated_at"])

                # Rebuild snapshots (this will effectively clear them since results are gone)
                rebuild_game_snapshot(selected_game, win_mode="fractional")
                rebuild_league_snapshot(league, win_mode="fractional")

                from services.elo import rebuild_all_elo
                rebuild_all_elo()

            return Response(status=status.HTTP_204_NO_CONTENT)
        except SelectedGame.DoesNotExist:
            return Response(
                {"detail": "SelectedGame not found."}, status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["get"], url_path="seasons-with-results")
    def seasons_with_results(self, request):
        seasons = Season.objects.filter(results__isnull=False).distinct()
        return Response(SeasonSerializer(seasons, many=True).data)

    @action(detail=False, methods=["get"], url_path="allowed-game-link-domains")
    def allowed_game_link_domains(self, request):
        return Response({"domains": get_allowed_game_link_domains()})
