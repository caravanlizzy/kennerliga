import json
from pathlib import Path
from urllib.parse import urlparse
from django.conf import settings
from django.core.validators import URLValidator
from rest_framework import serializers
from game.models import ResultConfig, Faction, TieBreaker, WinCondition, WinConditionOption
from .models import Result, EloChange


PLATFORMS_CONFIG_PATH = (
    getattr(settings, "BASE_DIR", Path(__file__).resolve().parent.parent)
    / "platforms.json"
)


def get_allowed_game_link_domains():
    if PLATFORMS_CONFIG_PATH.exists():
        try:
            with open(PLATFORMS_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            domains = []
            for item in data:
                if isinstance(item, dict):
                    for domain in item.get("domains", []):
                        if isinstance(domain, str) and domain.strip():
                            d = domain.strip().lower()
                            if d not in domains:
                                domains.append(d)
            if domains:
                return tuple(domains)
        except Exception:
            pass
    return (
        "boardgamearena.com",
        "yucata.de",
        "boardgamers.space",
    )


def format_allowed_domains(domains):
    if not domains:
        return ""
    if len(domains) == 1:
        return domains[0]
    if len(domains) == 2:
        return f"{domains[0]} and {domains[1]}"
    return f"{', '.join(domains[:-1])}, and {domains[-1]}"


def validate_game_link_domain(value):
    if not value:
        return value
    parsed = urlparse(value)
    hostname = (parsed.hostname or "").lower()
    allowed_domains = get_allowed_game_link_domains()
    if not any(
        hostname == domain or hostname.endswith("." + domain)
        for domain in allowed_domains
    ):
        raise serializers.ValidationError(
            f"Invalid domain. Only links from {format_allowed_domains(allowed_domains)} are allowed."
        )
    return value


class MatchResultSubmissionSerializer(serializers.Serializer):
    game_link = serializers.URLField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=500,
        validators=[
            URLValidator(schemes=["http", "https"]),
            validate_game_link_domain,
        ],
    )


class ResultSerializer(serializers.ModelSerializer):
    """
    Serializer for the Result model.
    Handles complex validation based on the game's ResultConfig, including factions,
    starting points, and win conditions.
    """
    faction_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, write_only=True
    )
    factions = serializers.SerializerMethodField(read_only=True)
    player_profile_name = serializers.SerializerMethodField(read_only=True)
    decisive_tie_breaker = serializers.PrimaryKeyRelatedField(
        queryset=TieBreaker.objects.all(), required=False, allow_null=True
    )
    win_condition = serializers.PrimaryKeyRelatedField(
        queryset=WinCondition.objects.all(),
        required=False,
        allow_null=True
    )
    win_condition_option = serializers.PrimaryKeyRelatedField(
        queryset=WinConditionOption.objects.all(),
        required=False,
        allow_null=True,
    )
    game_name = serializers.CharField(source="selected_game.game.name", read_only=True)
    game_link = serializers.CharField(
        source="selected_game.game_link", read_only=True, allow_null=True
    )
    is_record = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Result
        fields = [
            'id',
            'player_profile',
            'player_profile_name',
            'selected_game',
            'game_name',
            'game_link',
            'points',
            'is_record',
            'starting_points',
            'starting_position',
            'position',
            'win_condition',
            'win_condition_option',
            'notes',
            'tie_breaker_value',
            'decisive_tie_breaker',
            'faction_ids',
            'factions',
        ]

    def get_is_record(self, obj):
        if obj.points is None or obj.points < 2:
            return False
        game_records = self.context.get("game_records")
        if game_records is None:
            from result.queries import get_game_records_map

            game_records = get_game_records_map()
            self.context["game_records"] = game_records
        sg = getattr(obj, "selected_game", None)
        game_id = getattr(sg, "game_id", None)
        if not game_id:
            return False
        return game_records.get(game_id) == obj.points

    def get_factions(self, obj):
        """
        Returns a list of factions associated with the result.
        """
        return [
            {"id": f.id, "name": f.name, "level": f.level} for f in obj.factions.all()
        ]

    def get_player_profile_name(self, obj):
        """
        Returns the name of the player profile associated with the result.
        """
        return obj.player_profile.profile_name

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        if instance.decisive_tie_breaker:
            ret["decisive_tie_breaker"] = {
                "id": instance.decisive_tie_breaker.id,
                "name": instance.decisive_tie_breaker.name,
            }
        if instance.win_condition:
            ret['win_condition'] = {
                "id": instance.win_condition.id,
                "name": instance.win_condition.name
            }
        if instance.win_condition_option:
            ret['win_condition_option'] = {
                "id": instance.win_condition_option.id,
                "name": instance.win_condition_option.name,
                "order": instance.win_condition_option.order,
            }
        return ret

    def validate(self, data):
        selected_game = data.get("selected_game")
        if not selected_game:
            raise serializers.ValidationError("SelectedGame is required.")

        result_config = ResultConfig.objects.filter(game=selected_game.game).first()
        if not result_config:
            raise serializers.ValidationError("ResultConfig is missing for this game.")

        # ✅ Validate faction requirement
        if result_config.is_asymmetric:
            if (
                "faction_ids" not in self.initial_data
                or not self.initial_data["faction_ids"]
            ):
                raise serializers.ValidationError(
                    "At least one faction is required for asymmetric games."
                )

        # ✅ Validate starting points system
        if (
            result_config.starting_points_system
            and result_config.starting_points_system.code == "DYNAMIC"
        ):
            if "starting_points" not in data or data["starting_points"] is None:
                raise serializers.ValidationError(
                    "Starting points are required when the system is DYNAMIC."
                )

        # ✅ Validate starting position requirement
        if not result_config.has_starting_player_order:
            data["starting_position"] = None  # ignore if not needed
        elif "starting_position" not in data:
            raise serializers.ValidationError("Starting position is required.")

        # ✅ Validate win condition
        win_condition = data.get('win_condition')
        win_condition_option = data.get('win_condition_option')

        # ✅ Validate points requirement
        is_points_wc = win_condition and win_condition.is_points
        if is_points_wc or (not win_condition and result_config.has_points):
            if data.get("points") is None:
                raise serializers.ValidationError("Points are required.")

        if win_condition:
            if win_condition.result_config.game != selected_game.game:
                raise serializers.ValidationError("Win condition must belong to the selected game.")
            if win_condition.is_option:
                if not win_condition_option:
                    raise serializers.ValidationError("Option is required for this win condition.")
                if win_condition_option.win_condition_id != win_condition.id:
                    raise serializers.ValidationError("Option does not belong to selected win condition.")
            elif win_condition.is_points and win_condition_option is not None:
                raise serializers.ValidationError("Points win conditions cannot have an option.")
        elif win_condition_option is not None:
            raise serializers.ValidationError("Win condition is required when an option is provided.")

        return data

    def create(self, validated_data):
        selected_game = validated_data["selected_game"]
        faction_ids = validated_data.pop("faction_ids", [])

        # Auto-fill league and season
        validated_data["league"] = selected_game.league
        validated_data["season"] = selected_game.league.season

        instance = super().create(validated_data)

        # Set factions (Many-to-Many)
        if faction_ids:
            factions = Faction.objects.filter(id__in=faction_ids)
            instance.factions.set(factions)

        return instance

    def update(self, instance, validated_data):
        faction_ids = validated_data.pop("faction_ids", None)
        instance = super().update(instance, validated_data)

        if faction_ids is not None:
            factions = Faction.objects.filter(id__in=faction_ids)
            instance.factions.set(factions)

        return instance


class EloChangeSerializer(serializers.ModelSerializer):
    """
    Serializer for the EloChange model.
    """
    game_name = serializers.CharField(source="selected_game.game.name", read_only=True)
    player_profile_name = serializers.CharField(
        source="player_profile.profile_name", read_only=True
    )
    season_name = serializers.CharField(source="season.name", read_only=True)
    league_level = serializers.IntegerField(source="league.level", read_only=True)

    class Meta:
        model = EloChange
        fields = [
            "id",
            "player_profile",
            "player_profile_name",
            "selected_game",
            "game_name",
            "season",
            "season_name",
            "league",
            "league_level",
            "rating_before",
            "rating_after",
            "delta",
            "created_at",
        ]
