from django.db.models import Count, IntegerField, OuterRef, Subquery
from django.db.models.functions import Coalesce, Lower
from rest_framework.permissions import IsAuthenticated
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
        )
    )
    serializer_class = SelectedGameSerializer
    filterset_fields = ["league", "profile", "game"]
    permission_classes = [IsAuthenticated]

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
