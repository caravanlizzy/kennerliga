from decimal import Decimal
from typing import Optional, List, Dict, Iterable
from django.db import transaction
from django.db.models import Count, Prefetch
from game.models import SelectedGame, ResultConfig, SelectedOption
from league.models import (
    League,
    LeagueStatus,
    LeagueStanding,
    GameStanding,
    LeagueTieResolution,
)
from season.models import SeasonParticipant
from league import queries as q
from api.constants import get_ban_amount_for_success


def _format_ordinal(n: Optional[int]) -> Optional[str]:
    if n is None:
        return None
    try:
        n_int = int(n)
    except (ValueError, TypeError):
        return str(n)
    if 11 <= (n_int % 100) <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n_int % 10, "th")
    return f"{n_int}{suffix}"


def _format_points(val) -> Optional[str]:
    if val is None:
        return None
    try:
        dec = Decimal(str(val))
        if dec % 1 == 0:
            return str(int(dec))
        return f"{dec:.2f}".rstrip("0").rstrip(".")
    except Exception:
        return str(val)


def _serialize_selected_game(sg) -> Dict:
    """
    Serializes a SelectedGame object into a dictionary for API payloads.
    """
    configs = list(sg.game.resultconfig_set.all())

    # Build settings list from selected options
    settings = []
    for so in sg.selected_options.all():
        value_str = ""
        if so.choice:
            value_str = so.choice.name
        elif so.value is not None:
            value_str = "Yes" if so.value else "No"

        if value_str:
            settings.append({"name": so.game_option.name, "value": value_str})

    return {
        "id": sg.id,
        "game_name": sg.game.name,
        "game_short_name": sg.game.short_name,
        "platform_name": sg.game.platform.name,
        "game_link": sg.game_link,
        "has_points": configs[0].has_points if configs else True,
        "selected_by_id": sg.profile.id if sg.profile else None,
        "selected_by_name": sg.profile.profile_name if sg.profile else None,
        "settings": settings,
    }


def _gs_row(gs, has_points: bool = True, is_record: bool = False) -> Dict:
    """
    Serializes a GameStanding object into a dictionary row for API payloads.
    """
    display_rank = _format_ordinal(gs.rank) if gs.rank is not None else None
    if not has_points:
        display_val = display_rank
    else:
        display_val = _format_points(gs.points)

    return {
        "points": str(gs.points) if gs.points is not None else None,
        "league_points": str(gs.league_points) if gs.league_points is not None else None,
        "rank": gs.rank,
        "display_rank": display_rank,
        "display_value": display_val,
        "decisive_tie_breaker_name": gs.decisive_tie_breaker.name
        if gs.decisive_tie_breaker
        else None,
        "tie_breaker_value": gs.tie_breaker_value,
        "is_record": is_record,
    }


def build_full_standings_payload(
    league: League,
    selected_games: List,
    league_standing_list: List,
    game_standings: Iterable,
    members: Iterable,
    tie_resolutions: Iterable,
    is_season_completed: Optional[bool] = None,
    game_records: Optional[Dict[int, int]] = None,
) -> Dict:
    """Build the full-standings payload for one league from pre-loaded data.

    All inputs are expected to already be filtered to this league. This keeps
    the function reusable between the per-league endpoint and the batched
    season-wide endpoint, where data is bulk-loaded once and grouped by
    league_id.

    ``is_season_completed`` should be passed by callers that build payloads
    for several leagues of the same season: ``Season.is_completed`` inspects
    every league of the season, so computing it per league turns the batched
    endpoint back into an O(leagues^2) query fan-out.
    """
    selected_game_list = [_serialize_selected_game(sg) for sg in selected_games]
    selected_game_ids = [sg.id for sg in selected_games]
    game_id_by_sg = {sg.id: sg.game_id for sg in selected_games}
    has_points_by_sg = {
        sg.id: sg.game.resultconfig_set.all()[0].has_points
        if sg.game.resultconfig_set.all()
        else True
        for sg in selected_games
    }

    from result.queries import get_game_records_map

    if game_records is None:
        game_records = get_game_records_map()

    league_standing_dict = {ls.player_profile_id: ls for ls in league_standing_list}

    # Build a lookup: {player_profile_id: {selected_game_id: {...}}}
    game_data_by_player: Dict[int, Dict[int, Dict]] = {}
    for gs in game_standings:
        has_pts = has_points_by_sg.get(gs.selected_game_id, True)
        g_id = game_id_by_sg.get(gs.selected_game_id)
        is_rec = False
        if has_pts and gs.points is not None and g_id in game_records:
            try:
                is_rec = int(gs.points) >= 2 and int(gs.points) == game_records[g_id]
            except (ValueError, TypeError):
                is_rec = False
        game_data_by_player.setdefault(gs.player_profile_id, {})[
            gs.selected_game_id
        ] = _gs_row(gs, has_points=has_pts, is_record=is_rec)

    # 5. Build the response rows
    standings_list = []
    for member in members:
        pid = member.profile_id
        ls = league_standing_dict.get(pid)
        player_games = game_data_by_player.get(pid, {})

        games_dict = {}
        for sg_id in selected_game_ids:
            if sg_id in player_games:
                games_dict[str(sg_id)] = player_games[sg_id]
            else:
                games_dict[str(sg_id)] = {
                    "points": None,
                    "league_points": None,
                    "rank": None,
                    "display_rank": None,
                    "display_value": None,
                    "is_record": False,
                }

        user = member.profile.user if hasattr(member.profile, "user") else None
        standings_list.append(
            {
                "player_profile_id": pid,
                "profile_name": member.profile.profile_name,
                "user_id": user.id if user else None,
                "username": user.username if user else None,
                "avatar_shape": getattr(user, "avatar_shape", "squircle") if user else "squircle",
                "avatar_color": getattr(user, "avatar_color", "") if user else "",
                "total_league_points": str(ls.league_points) if ls else "0",
                "total_wins": str(ls.wins) if ls else "0",
                "unresolved_tie_group": ls.unresolved_tie_group if ls else None,
                "games": games_dict,
            }
        )

    # Sort standings_list: if we have LeagueStandings, sort by them, otherwise stick to member rank
    if league_standing_list:
        standings_list.sort(
            key=lambda x: (
                -float(x["total_league_points"]),
                -float(x["total_wins"]),
                -league_standing_dict[x["player_profile_id"]].second_places if x["player_profile_id"] in league_standing_dict else 0,
                -league_standing_dict[x["player_profile_id"]].third_places if x["player_profile_id"] in league_standing_dict else 0,
                -league_standing_dict[x["player_profile_id"]].tie_break_priority if x["player_profile_id"] in league_standing_dict else 0,
                x["profile_name"],
            )
        )

    # 6. Build tie groups information (unresolved and resolved)
    # Unresolved groups from current snapshot - reuse already-loaded
    # ``league_standing_list`` instead of re-querying LeagueStanding.
    unresolved_map: Dict[str, Dict] = {}
    for ls in league_standing_list:
        key = ls.unresolved_tie_group
        if not key:
            continue
        if key not in unresolved_map:
            unresolved_map[key] = {
                "group_key": key,
                "unresolved": True,
                "members": [],
                # optional snapshot metrics (useful for UI hints)
                "league_points": str(ls.league_points),
                "wins": str(ls.wins),
                "resolution": None,
            }
        user = ls.player_profile.user if hasattr(ls.player_profile, "user") else None
        unresolved_map[key]["members"].append(
            {
                "player_profile_id": ls.player_profile_id,
                "profile_name": ls.player_profile.profile_name,
                "user_id": user.id if user else None,
                "username": user.username if user else None,
                "avatar_shape": getattr(user, "avatar_shape", "squircle") if user else "squircle",
                "avatar_color": getattr(user, "avatar_color", "") if user else "",
            }
        )

    # Resolutions (may include groups already resolved and thus not present as unresolved anymore)
    resolution_map: Dict[str, Dict] = {}
    for res in tie_resolutions:
        # Members ordered by order_index for display
        ordered_entries = sorted(res.entries.all(), key=lambda e: e.order_index)
        tied_standings = [league_standing_dict.get(e.player_profile_id) for e in ordered_entries]
        if len(tied_standings) < 2 or any(ls is None for ls in tied_standings):
            continue
        first = tied_standings[0]
        current_key = (f"lp:{first.league_points:.2f}|w:{first.wins:.2f}"
                       f"|s:{first.second_places}|t:{first.third_places}")
        same_standings = [ls for ls in league_standing_list if
                          (ls.league_points, ls.wins, ls.second_places, ls.third_places)
                          == (first.league_points, first.wins, first.second_places, first.third_places)]
        if {ls.player_profile_id for ls in same_standings} != {e.player_profile_id for e in ordered_entries} or res.group_key != current_key or any(
            (ls.league_points, ls.wins, ls.second_places, ls.third_places)
            != (first.league_points, first.wins, first.second_places, first.third_places)
            for ls in tied_standings
        ):
            continue
        members = []
        for e in ordered_entries:
            user = e.player_profile.user if hasattr(e.player_profile, "user") else None
            members.append(
                {
                    "player_profile_id": e.player_profile_id,
                    "profile_name": e.player_profile.profile_name,
                    "user_id": user.id if user else None,
                    "username": user.username if user else None,
                    "avatar_shape": getattr(user, "avatar_shape", "squircle") if user else "squircle",
                    "avatar_color": getattr(user, "avatar_color", "") if user else "",
                    "order_index": e.order_index,
                }
            )

        resolution_map[res.group_key] = {
            "group_key": res.group_key,
            "unresolved": False,
            "members": members,
            "resolution": {
                "reason": res.reason,
                "reason_display": res.get_reason_display(),
                "note": res.note,
                "is_resolved": res.is_resolved,
            },
        }

    # Merge: unresolved first, then add resolved groups that aren't currently unresolved
    tie_groups: List[Dict] = []

    # Add unresolved groups
    for key, group in unresolved_map.items():
        merged = group.copy()
        # If there is a resolution object, it's NOT unresolved anymore for the UI's "unresolved" badges
        # but it keeps its asterisk and reason.
        if key in resolution_map:
            merged["unresolved"] = not resolution_map[key]["resolution"]["is_resolved"]
            merged["resolution"] = resolution_map[key]["resolution"]
            # prefer current unresolved membership ordering; do not override members
        else:
            merged["unresolved"] = True

        tie_groups.append(merged)

    # Add purely resolved groups (no longer tied in snapshot points/wins - though this shouldn't happen with current snapshot logic)
    for key, group in resolution_map.items():
        if key not in unresolved_map:
            tie_groups.append(group)

    # Stable sort: unresolved groups first by points/wins desc, then resolved by group_key
    def _tg_sort_key(g):
        if g.get("unresolved"):
            return (
                0,
                -(float(g.get("league_points") or 0)),
                -(float(g.get("wins") or 0)),
                g["group_key"],
            )
        return (1, 0, 0, g["group_key"])

    tie_groups.sort(key=_tg_sort_key)

    # Determine whether all games in the league are finished:
    # every (member, selected_game) pair must have a GameStanding row.
    expected_pairs = len(standings_list) * len(selected_game_ids)
    actual_pairs = sum(
        1
        for row in standings_list
        for sg_id in selected_game_ids
        if row["games"].get(str(sg_id), {}).get("points") is not None
    )
    all_games_finished = expected_pairs > 0 and actual_pairs == expected_pairs

    if is_season_completed is None:
        is_season_completed = False
        if league and hasattr(league, "season") and league.season:
            is_season_completed = league.season.is_completed

    return {
        "selected_games": selected_game_list,
        "standings": standings_list,
        "season_id": league.season_id,
        "tie_groups": tie_groups,
        "all_games_finished": all_games_finished,
        "is_season_completed": is_season_completed,
    }


def _selected_games_qs(league_filter, season_ids):
    """SelectedGame queryset with the lean ResultConfig prefetch.

    Ordered by the picker's ``SeasonParticipant.rank`` for the relevant
    season(s). ``season_ids`` constrains the ``season_participants`` join so
    we don't pull rank rows from unrelated seasons.
    """
    return (
        SelectedGame.objects.filter(**league_filter)
        .filter(profile__season_participants__season_id__in=season_ids)
        .annotate(ban_count=Count("bandecision"))
        .select_related("game__platform", "profile")
        .prefetch_related(
            Prefetch(
                "game__resultconfig_set",
                queryset=ResultConfig.objects.only("id", "has_points", "game_id"),
            ),
            Prefetch(
                "selected_options",
                queryset=SelectedOption.objects.select_related("game_option", "choice"),
            ),
        )
        .order_by("profile__season_participants__rank", "id")
    )


def get_full_standings_data(league: League) -> Dict:
    """Per-league entry point. Loads the five datasets and delegates the
    payload construction to ``build_full_standings_payload``."""
    members_list = list(
        league.members.select_related("profile__user").order_by(
            "rank", "profile__profile_name"
        )
    )
    required_bans = get_ban_amount_for_success(len(members_list))

    selected_games = list(
        _selected_games_qs({"league_id": league.id}, [league.season_id])
        .filter(ban_count__lt=required_bans)
    )
    league_standing_list = list(
        LeagueStanding.objects.filter(league_id=league.id).select_related(
            "player_profile__user"
        )
    )
    game_standings = list(
        GameStanding.objects.filter(league_id=league.id).select_related(
            "decisive_tie_breaker"
        )
    )
    tie_resolutions = list(
        LeagueTieResolution.objects.filter(league_id=league.id).prefetch_related(
            "entries__player_profile__user"
        )
    )

    return build_full_standings_payload(
        league=league,
        selected_games=selected_games,
        league_standing_list=league_standing_list,
        game_standings=game_standings,
        members=members_list,
        tie_resolutions=tie_resolutions,
    )


def build_full_standings_for_season(leagues: List[League]) -> List[Dict]:
    """Bulk-load every dataset once for all leagues in the season and build
    the per-league full-standings payload in Python.

    This is the constant-query backend for ``GET /seasons/{id}/full-standings/``
    used by the season-standings page on the frontend, replacing the previous
    ``1 + N`` HTTP round-trips and ``O(N)`` SQL fan-out.
    """
    if not leagues:
        return []

    league_ids = [l.id for l in leagues]
    season_ids = list({l.season_id for l in leagues})

    # ---- one bulk query per dataset, grouped by league_id in Python --------
    selected_games_by_league: Dict[int, List] = {lid: [] for lid in league_ids}
    for sg in _selected_games_qs({"league_id__in": league_ids}, season_ids):
        selected_games_by_league.setdefault(sg.league_id, []).append(sg)

    members_by_league: Dict[int, List] = {lid: [] for lid in league_ids}
    members_qs = (
        SeasonParticipant.objects.filter(leagues_member__in=league_ids)
        .select_related("profile__user")
        .prefetch_related("leagues_member")
    )
    for m in members_qs:
        # A participant can belong to multiple leagues (theoretically), so
        # bucket them by every league in ``league_ids`` they're a member of.
        for lg in m.leagues_member.all():
            if lg.id in members_by_league:
                members_by_league[lg.id].append(m)
    # Stable per-league ordering: rank, then profile_name
    for lid, lst in members_by_league.items():
        lst.sort(
            key=lambda m: (
                m.rank if m.rank is not None else 10**9,
                (m.profile.profile_name or ""),
            )
        )

    league_standings_by_league: Dict[int, List] = {lid: [] for lid in league_ids}
    for ls in LeagueStanding.objects.filter(league_id__in=league_ids).select_related(
        "player_profile__user"
    ):
        league_standings_by_league.setdefault(ls.league_id, []).append(ls)

    game_standings_by_league: Dict[int, List] = {lid: [] for lid in league_ids}
    for gs in GameStanding.objects.filter(league_id__in=league_ids).select_related(
        "decisive_tie_breaker"
    ):
        game_standings_by_league.setdefault(gs.league_id, []).append(gs)

    tie_resolutions_by_league: Dict[int, List] = {lid: [] for lid in league_ids}
    for tr in LeagueTieResolution.objects.filter(
        league_id__in=league_ids
    ).prefetch_related("entries__player_profile__user"):
        tie_resolutions_by_league.setdefault(tr.league_id, []).append(tr)

    # Every league here belongs to the same season (or a handful of them),
    # so resolve completion once per season rather than once per league.
    completed_by_season: Dict[int, bool] = {}
    for league in leagues:
        if league.season_id in completed_by_season or league.season is None:
            continue
        completed_by_season[league.season_id] = league.season.is_completed

    from result.queries import get_game_records_map

    game_records = get_game_records_map()

    # ---- per-league payload (filter selected_games by ban threshold) -------
    payloads: List[Dict] = []
    for league in leagues:
        members_for_league = members_by_league.get(league.id, [])
        required_bans = get_ban_amount_for_success(len(members_for_league))
        sgs = [
            sg
            for sg in selected_games_by_league.get(league.id, [])
            if sg.ban_count < required_bans
        ]
        payload = build_full_standings_payload(
            league=league,
            selected_games=sgs,
            league_standing_list=league_standings_by_league.get(league.id, []),
            game_standings=game_standings_by_league.get(league.id, []),
            members=members_for_league,
            tie_resolutions=tie_resolutions_by_league.get(league.id, []),
            is_season_completed=completed_by_season.get(league.season_id, False),
            game_records=game_records,
        )
        payload.update({"id": league.id, "level": league.level, "name": str(league)})
        payloads.append(payload)

    return payloads


def set_league_active_player(league: League, participant) -> None:
    """
    Sets the active player for a league and updates the league's timestamp.
    """
    from django.utils import timezone
    league.active_player = participant
    league.updated_at = timezone.now()
    league.save(update_fields=["active_player", "updated_at"])
    from notification.services import notify_turn

    notify_turn(league, participant)


def touch_league(league: League) -> None:
    """
    Updates the updated_at timestamp for a league.
    """
    from django.utils import timezone
    league.updated_at = timezone.now()
    league.save(update_fields=["updated_at"])


def rotate_active_player(
    league: League, reverse_order: bool = False, members=None
) -> Optional[SeasonParticipant]:
    """
    Rotates the active player in a league to the next player in order.
    Supports reverse ordering and a custom subset of members.
    """
    players = members if members is not None else league.members.all()
    ordered_players = list(players.order_by("-rank" if reverse_order else "rank"))
    if not ordered_players:
        return None

    current = league.active_player
    if current not in ordered_players:
        next_player = ordered_players[0]
    else:
        i = ordered_players.index(current)
        next_player = ordered_players[(i + 1) % len(ordered_players)]

    set_league_active_player(league, next_player)
    return next_player


@transaction.atomic
def advance_turn(league: League):
    """
    Advances the league's turn based on its current status (PICKING, BANNING, REPICKING).
    Handles transitions between these statuses and updates the active player.
    """
    if league.status == LeagueStatus.PICKING:
        if q.all_players_have_picked(league):
            from django.utils import timezone
            league.status = LeagueStatus.BANNING
            league.active_player = q.get_members_ordered(league).first()
            league.updated_at = timezone.now()
            league.save(update_fields=["status", "active_player", "updated_at"])
            from notification.services import notify_turn

            notify_turn(league, league.active_player)
        else:
            if q.is_two_player_league(league):
                if q.both_players_exactly_one_pick(league):
                    return
            rotate_active_player(league)

    elif league.status == LeagueStatus.REPICKING:
        if q.all_repickers_have_repicked(league):
            from django.utils import timezone
            league.status = LeagueStatus.PLAYING
            league.active_player = None
            league.updated_at = timezone.now()
            league.save(update_fields=["status", "active_player", "updated_at"])
        else:
            players_to_repick = q.get_players_to_repick(league)
            # rotate_active_player expects a queryset (uses order_by),
            # so convert the returned list of members to a queryset
            qs = league.members.filter(id__in=[m.id for m in players_to_repick])
            rotate_active_player(league, members=qs)

    elif league.status == LeagueStatus.BANNING:
        if q.all_players_have_banned(league):
            players_to_repick = q.get_players_to_repick(league)
            from django.utils import timezone
            if players_to_repick:
                league.status = LeagueStatus.REPICKING
                league.updated_at = timezone.now()
                league.save(update_fields=["status", "updated_at"])
                qs = league.members.filter(id__in=[m.id for m in players_to_repick])
                rotate_active_player(league, members=qs)
            else:
                league.status = LeagueStatus.PLAYING
                league.active_player = None
                league.updated_at = timezone.now()
                league.save(update_fields=["status", "active_player", "updated_at"])
        else:
            rotate_active_player(league)

    # PLAYING/DONE → do nothing
