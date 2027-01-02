from django.db.models import (
    BooleanField,
    Count,
    Exists,
    IntegerField,
    OuterRef,
    Prefetch,
    Subquery,
)
from django.db.models.functions import Coalesce, Lower
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from api.permissions import IsAdminOrReadOnly

from game.models import (
    Game,
    GameOption,
    GameOptionChoice,
    Faction,
    TieBreaker,
    ResultConfig,
    StartingPointSystem,
    Platform,
    SelectedGame,
    SelectedOption,
    BanDecision,
    WinCondition,
    WinConditionOption,
)
from game.serializers import (
    GameSerializer,
    GameOptionSerializer,
    GameOptionChoiceSerializer,
    FactionSerializer,
    TieBreakerSerializer,
    ResultConfigSerializer,
    StartingPointSystemSerializer,
    PlatformSerializer,
    SelectedGameSerializer,
    PlayerHistoryGameSerializer,
    SelectedOptionSerializer,
    FullGameSerializer,
    BanDecisionSerializer,
    WinConditionSerializer,
    WinConditionOptionSerializer,
)

from league.models import League
from result.models import Result
from .queries import (
    get_all_games,
    get_selected_game_ids_for_league_including_related,
    get_max_selected_game_ids_for_profile_in_year_including_related,
)


class GameViewSet(ModelViewSet):
    """
    API viewset for viewing and editing games.
    Supports filtering based on league member count and preventing duplicate game selections.
    """
    queryset = Game.objects.all().order_by(Lower("name"))
    serializer_class = GameSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        """
        Filters the games based on league constraints and availability.
        """
        if self.action in ("update", "partial_update"):
            return Game.objects.all().order_by(Lower("name"))

        queryset = get_all_games()
        league_id = self.request.query_params.get("league")
        manage_only = (
                self.request.query_params.get("manage_only", "false").lower() == "true"
        )
        is_admin = self.request.user and self.request.user.is_staff

        if manage_only:
            queryset = Game.objects.all()

        if league_id:
            try:
                league = League.objects.get(id=league_id)
                member_count = league.members.count()

                if not (manage_only and is_admin):
                    queryset = queryset.filter(
                        min_players__lte=member_count, max_players__gte=member_count
                    )

                    selected_games = get_selected_game_ids_for_league_including_related(
                        league
                    )
                    max_selected = (
                        get_max_selected_game_ids_for_profile_in_year_including_related(
                            self.request.user.profile,
                            league.season,
                        )
                    )

                    queryset = queryset.exclude(id__in=selected_games).exclude(
                        id__in=max_selected
                    )
            except League.DoesNotExist:
                pass

        return queryset.order_by(Lower("name"))


class GameOptionViewSet(ModelViewSet):
    """
    API viewset for viewing and editing game options.
    """
    queryset = GameOption.objects.all()
    serializer_class = GameOptionSerializer
    filterset_fields = ["game"]
    permission_classes = [IsAdminOrReadOnly]


class GameOptionChoiceViewSet(ModelViewSet):
    """
    API viewset for viewing and editing game option choices.
    """
    queryset = GameOptionChoice.objects.all()
    serializer_class = GameOptionChoiceSerializer
    filterset_fields = ["option"]
    permission_classes = [IsAdminOrReadOnly]


class FactionViewSet(ModelViewSet):
    """
    API viewset for viewing and editing game factions.
    """
    queryset = Faction.objects.all()
    serializer_class = FactionSerializer
    filterset_fields = ["game"]
    permission_classes = [IsAdminOrReadOnly]


class TieBreakerViewSet(ModelViewSet):
    """
    API viewset for viewing and editing tie-breakers.
    """
    queryset = TieBreaker.objects.all()
    serializer_class = TieBreakerSerializer
    filterset_fields = ["win_condition"]
    permission_classes = [IsAuthenticated]


class WinConditionViewSet(ModelViewSet):
    """
    API viewset for viewing and editing win conditions.
    """
    queryset = WinCondition.objects.all().prefetch_related("options", "tie_breakers")
    serializer_class = WinConditionSerializer
    filterset_fields = ["result_config"]
    permission_classes = [IsAdminOrReadOnly]


class WinConditionOptionViewSet(ModelViewSet):
    """
    API viewset for viewing and editing win condition options.
    """
    queryset = WinConditionOption.objects.all()
    serializer_class = WinConditionOptionSerializer
    filterset_fields = ["win_condition"]
    permission_classes = [IsAuthenticated]


class ResultConfigViewSet(ModelViewSet):
    """
    API viewset for viewing and editing game result configurations.
    """
    queryset = ResultConfig.objects.all()
    serializer_class = ResultConfigSerializer
    filterset_fields = ["game"]
    permission_classes = [IsAdminOrReadOnly]


class StartingPointSystemViewSet(ModelViewSet):
    """
    API viewset for viewing starting point systems.
    """
    queryset = StartingPointSystem.objects.all()
    serializer_class = StartingPointSystemSerializer
    permission_classes = [IsAdminOrReadOnly]


class PlatformViewSet(ModelViewSet):
    """
    API viewset for viewing and editing gaming platforms.
    """
    queryset = Platform.objects.all()
    serializer_class = PlatformSerializer
    permission_classes = [IsAdminOrReadOnly]


# Subqueries to count members/results without cross-join inflation that
# would occur when combining multiple Count() annotations on different
# multi-valued relations of SelectedGame.
_RESULT_COUNT_SQ = Subquery(
    Result.objects.filter(selected_game=OuterRef("pk"))
    .order_by()
    .values("selected_game")
    .annotate(c=Count("*"))
    .values("c"),
    output_field=IntegerField(),
)
_LEAGUE_MEMBER_COUNT_SQ = Subquery(
    League.members.through.objects.filter(league_id=OuterRef("league_id"))
    .order_by()
    .values("league_id")
    .annotate(c=Count("*"))
    .values("c"),
    output_field=IntegerField(),
)
_BAN_COUNT_SQ = Subquery(
    BanDecision.objects.filter(selected_game=OuterRef("pk"))
    .order_by()
    .values("selected_game")
    .annotate(c=Count("*"))
    .values("c"),
    output_field=IntegerField(),
)
# Highest SelectedGame id within the same league — used by the serializer to
# flag the most recent pick without querying once per serialized row.
_LAST_SELECTED_GAME_ID_SQ = Subquery(
    SelectedGame.objects.filter(league_id=OuterRef("league_id"))
    .order_by("-id")
    .values("id")[:1],
    output_field=IntegerField(),
)
_FIRST_RESULT_CONFIG_HAS_POINTS_SQ = Subquery(
    ResultConfig.objects.filter(game_id=OuterRef("game_id"))
    .order_by("id")
    .values("has_points")[:1],
    output_field=BooleanField(),
)


class PlayerHistoryPagination(PageNumberPagination):
    page_size = 20


class SelectedGameViewSet(ModelViewSet):
    """
    API viewset for viewing and managing games selected for a league.
    """
    queryset = (
        SelectedGame.objects.all()
        .select_related("game", "game__platform", "league", "league__season", "profile")
        .prefetch_related(
            "selected_options__game_option",
            "selected_options__choice",
            "result_set",
            "result_set__player_profile",
            "result_set__factions",
            "result_set__decisive_tie_breaker",
            "result_set__win_condition",
            "result_set__win_condition_option",
        )
        .annotate(
            result_count=Coalesce(_RESULT_COUNT_SQ, 0),
            league_member_count=Coalesce(_LEAGUE_MEMBER_COUNT_SQ, 0),
            ban_count=Coalesce(_BAN_COUNT_SQ, 0),
            league_last_selected_game_id=_LAST_SELECTED_GAME_ID_SQ,
            first_result_config_has_points=_FIRST_RESULT_CONFIG_HAS_POINTS_SQ,
        )
    )
    serializer_class = SelectedGameSerializer
    filterset_fields = ["league", "profile", "game"]
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=["get"], url_path="player-history")
    def player_history(self, request):
        profile_value = request.query_params.get("profile")
        try:
            profile_id = int(profile_value)
        except (TypeError, ValueError):
            return Response(
                {"detail": "profile must be an integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        filter_values = {}
        for param, field in (
            ("opponent", "opponent_id"),
            ("game", "game_id"),
            ("year", "year"),
        ):
            value = request.query_params.get(param)
            if value:
                try:
                    filter_values[field] = int(value)
                except ValueError:
                    return Response(
                        {"detail": f"{param} must be an integer."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        profile_result = Result.objects.filter(
            selected_game_id=OuterRef("pk"), player_profile_id=profile_id
        )
        history_games = SelectedGame.objects.filter(Exists(profile_result))

        game_options = list(
            history_games.values("game_id", "game__name")
            .distinct()
            .order_by("game__name", "game_id")
        )
        years = list(
            history_games.filter(league__season__year__isnull=False)
            .values_list("league__season__year", flat=True)
            .distinct()
            .order_by("-league__season__year")
        )
        opponents = list(
            Result.objects.filter(selected_game__in=history_games)
            .exclude(player_profile_id=profile_id)
            .values("player_profile_id", "player_profile__profile_name")
            .distinct()
            .order_by("player_profile__profile_name", "player_profile_id")
        )

        filtered_games = history_games
        if "game_id" in filter_values:
            filtered_games = filtered_games.filter(game_id=filter_values["game_id"])
        if "year" in filter_values:
            filtered_games = filtered_games.filter(
                league__season__year=filter_values["year"]
            )
        opponent_id = filter_values.get("opponent_id")
        if opponent_id is not None:
            if opponent_id == profile_id:
                return Response(
                    {"detail": "opponent must be different from profile."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            opponent_result = Result.objects.filter(
                selected_game_id=OuterRef("pk"), player_profile_id=opponent_id
            )
            filtered_games = filtered_games.filter(Exists(opponent_result))

        summary = {"matches": 0, "ahead": 0, "tied": 0, "behind": 0, "unranked": 0}
        if opponent_id is not None:
            matchup_results = Result.objects.filter(
                selected_game__in=filtered_games,
                player_profile_id__in=[profile_id, opponent_id],
            ).order_by("selected_game_id", "id").values_list(
                "selected_game_id", "player_profile_id", "position"
            )
            positions_by_game = {}
            for selected_game_id, result_profile_id, position in matchup_results:
                positions_by_game.setdefault(selected_game_id, {}).setdefault(
                    result_profile_id, position
                )

            for positions in positions_by_game.values():
                if profile_id not in positions or opponent_id not in positions:
                    continue
                summary["matches"] += 1
                player_position = positions[profile_id]
                opponent_position = positions[opponent_id]
                if player_position is None or opponent_position is None:
                    summary["unranked"] += 1
                elif player_position == opponent_position:
                    summary["tied"] += 1
                elif player_position < opponent_position:
                    summary["ahead"] += 1
                else:
                    summary["behind"] += 1

        match_queryset = (
            filtered_games.select_related("game", "league", "league__season")
            .prefetch_related(
                Prefetch(
                    "result_set",
                    queryset=Result.objects.select_related("player_profile").only(
                        "id",
                        "selected_game_id",
                        "player_profile_id",
                        "player_profile__profile_name",
                        "points",
                        "position",
                    ).order_by("id"),
                    to_attr="history_results",
                )
            )
            .order_by("-created_at", "-id")
        )
        paginator = PlayerHistoryPagination()
        page = paginator.paginate_queryset(match_queryset, request, view=self)
        serialized_matches = PlayerHistoryGameSerializer(page, many=True).data
        return Response(
            {
                "count": paginator.page.paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
                "results": serialized_matches,
                "filter_options": {
                    "opponents": [
                        {"id": item["player_profile_id"], "name": item["player_profile__profile_name"]}
                        for item in opponents
                    ],
                    "games": [
                        {"id": item["game_id"], "name": item["game__name"]}
                        for item in game_options
                    ],
                    "years": years,
                },
                "summary": summary,
            }
        )

    def get_queryset(self):
        queryset = super().get_queryset()
        season = self.request.query_params.get("season")
        if season:
            queryset = queryset.filter(league__season_id=season)
        has_results = self.request.query_params.get("has_results")
        if has_results is not None:
            if has_results.lower() == "true":
                queryset = queryset.filter(result_count__gt=0)
            elif has_results.lower() == "false":
                queryset = queryset.filter(result_count=0)
        participant_profile = self.request.query_params.get("participant_profile")
        if participant_profile:
            queryset = queryset.filter(
                result__player_profile_id=participant_profile
            ).distinct()
        return queryset


class BanDecisionViewSet(ModelViewSet):
    """
    API viewset for recording and viewing game ban decisions.
    """
    queryset = BanDecision.objects.all()
    serializer_class = BanDecisionSerializer
    filterset_fields = ["league", "player_banning"]
    permission_classes = [IsAuthenticated]


class SelectedOptionViewSet(ModelViewSet):
    """
    API viewset for managing options selected for a particular game in a league.
    """
    queryset = SelectedOption.objects.all()
    serializer_class = SelectedOptionSerializer
    permission_classes = [IsAuthenticated]


class FullGameViewSet(ModelViewSet):
    """
    API viewset for viewing games with all their related options, choices, and availability rules.
    """
    queryset = (
        Game.objects.all()
        .select_related("platform")
        .prefetch_related(
            "options__choices",
            "options__availability_groups__conditions__depends_on_option",
            "options__availability_groups__conditions__expected_choice",
        )
    )
    serializer_class = FullGameSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        """
        Optionally filters for selectable games unless manage_only is specified by an admin.
        """
        queryset = super().get_queryset()
        manage_only = (
                self.request.query_params.get("manage_only", "false").lower() == "true"
        )
        is_admin = self.request.user and self.request.user.is_staff

        if self.action not in ("update", "partial_update") and not (manage_only and is_admin):
            queryset = queryset.filter(selectable=True)

        return queryset
