from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient
from user.models import User, PlayerProfile, Platform
from season.models import Season, SeasonParticipant
from league.models import League, LeagueStatus
from game.models import (
    Game,
    SelectedGame,
    ResultConfig,
    WinCondition,
    TieBreaker,
    StartingPointSystem,
)
from result.models import Result
from result.queries import get_game_records_map


class ResultAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_superuser(username="admin", password="password")
        self.client.force_authenticate(user=self.user)

        self.platform = Platform.objects.create(name="BGA")
        self.season = Season.objects.create(
            year=2026, month=1, status=Season.SeasonStatus.RUNNING
        )
        self.profile = PlayerProfile.objects.create(
            user=self.user, profile_name="Admin Profile"
        )
        self.participant = SeasonParticipant.objects.create(
            season=self.season, profile=self.profile, rank=1
        )

        self.league = League.objects.create(
            season=self.season, level=1, status=LeagueStatus.PLAYING
        )
        self.league.members.add(self.participant)
        self.league.save()

        self.sps = StartingPointSystem.objects.create(
            id=1, code="FIXED", description="Fixed points"
        )
        self.game = Game.objects.create(
            name="Catan", min_players=1, max_players=4, platform=self.platform
        )
        self.config = ResultConfig.objects.create(
            game=self.game, has_points=True, starting_points_system=self.sps
        )
        self.win_condition = WinCondition.objects.create(
            result_config=self.config,
            name="Punkte",
            condition_type=WinCondition.WinConditionType.POINTS,
            order=0,
        )
        self.selected_game = SelectedGame.objects.create(
            game=self.game, league=self.league, profile=self.profile
        )

    def _add_second_member(self):
        user = User.objects.create(username="user2")
        profile = PlayerProfile.objects.create(user=user, profile_name="Profile 2")
        participant = SeasonParticipant.objects.create(
            season=self.season, profile=profile, rank=2
        )
        self.league.members.add(participant)
        return profile

    def _match_result_payload(self, profile2):
        return {
            "selected_game": self.selected_game.id,
            "win_condition": self.win_condition.id,
            "results": [
                {
                    "player_profile": self.profile.id,
                    "points": 10,
                    "starting_position": 1,
                },
                {"player_profile": profile2.id, "points": 8, "starting_position": 2},
            ],
        }

    def test_submit_match_result(self):
        # Create another player as MatchResultViewSet requires at least 2 results
        user2 = User.objects.create(username="user2")
        profile2 = PlayerProfile.objects.create(user=user2, profile_name="Profile 2")
        participant2 = SeasonParticipant.objects.create(
            season=self.season, profile=profile2, rank=2
        )
        self.league.members.add(participant2)

        data = {
            "selected_game": self.selected_game.id,
            "win_condition": self.win_condition.id,
            "results": [
                {
                    "player_profile": self.profile.id,
                    "points": 10,
                    "starting_position": 1,
                },
                {"player_profile": profile2.id, "points": 8, "starting_position": 2},
            ],
        }
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Result.objects.count(), 2)

        result = Result.objects.get(player_profile=self.profile)
        self.assertEqual(result.points, 10)
        self.assertEqual(result.position, 1)

    def test_submit_match_result_calculates_game_records_once(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            response = self.client.post(
                "/api/result/match-results/", data, format="json"
            )

        self.assertEqual(response.status_code, 201)
        records_map.assert_called_once_with(self.game.id)
        self.assertEqual(
            {
                result["player_profile"]: result["is_record"]
                for result in response.data["results"]
            },
            {self.profile.id: True, profile2.id: False},
        )

    def test_submit_match_result_preserves_existing_higher_record(self):
        profile2 = self._add_second_member()
        previous_game = SelectedGame.objects.create(
            game=self.game, league=self.league, profile=profile2
        )
        Result.objects.create(
            player_profile=profile2,
            selected_game=previous_game,
            league=self.league,
            season=self.season,
            win_condition=self.win_condition,
            points=12,
            position=1,
        )

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            response = self.client.post(
                "/api/result/match-results/",
                self._match_result_payload(profile2),
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        records_map.assert_called_once_with(self.game.id)
        self.assertEqual(
            {
                result["player_profile"]: result["is_record"]
                for result in response.data["results"]
            },
            {self.profile.id: False, profile2.id: False},
        )

    def test_submit_match_result_ignores_records_for_other_games(self):
        profile2 = self._add_second_member()
        other_game = Game.objects.create(
            name="Other Game", min_players=1, max_players=4, platform=self.platform
        )
        ResultConfig.objects.create(game=other_game, has_points=True)
        other_selected_game = SelectedGame.objects.create(
            game=other_game, league=self.league, profile=self.profile
        )
        Result.objects.create(
            player_profile=self.profile,
            selected_game=other_selected_game,
            league=self.league,
            season=self.season,
            points=100,
            position=1,
        )

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            response = self.client.post(
                "/api/result/match-results/",
                self._match_result_payload(profile2),
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        records_map.assert_called_once_with(self.game.id)
        self.assertEqual(
            {
                result["player_profile"]: result["is_record"]
                for result in response.data["results"]
            },
            {self.profile.id: True, profile2.id: False},
        )

    def test_scoped_game_records_filter_games_and_point_free_configs_in_queries(self):
        other_game = Game.objects.create(
            name="Other Game", min_players=1, max_players=4, platform=self.platform
        )
        ResultConfig.objects.create(game=other_game, has_points=True)
        no_points_game = Game.objects.create(
            name="No Points", min_players=1, max_players=4, platform=self.platform
        )
        ResultConfig.objects.create(game=no_points_game, has_points=False)
        points_by_game = {
            self.game.id: 10,
            other_game.id: 100,
            no_points_game.id: 500,
        }
        for game in (self.game, other_game, no_points_game):
            selected_game = SelectedGame.objects.create(
                game=game, league=self.league, profile=self.profile
            )
            Result.objects.create(
                player_profile=self.profile,
                selected_game=selected_game,
                league=self.league,
                season=self.season,
                points=points_by_game[game.id],
                position=1,
            )

        with CaptureQueriesContext(connection) as captured_queries:
            records = get_game_records_map(self.game.id)

        self.assertEqual(records, {self.game.id: 10})
        self.assertEqual(len(captured_queries), 2)
        for query in captured_queries:
            self.assertIn("game_id", query["sql"])
            self.assertIn(str(self.game.id), query["sql"])

        with CaptureQueriesContext(connection) as captured_queries:
            no_points_records = get_game_records_map(no_points_game.id)

        self.assertEqual(no_points_records, {})
        self.assertEqual(len(captured_queries), 2)
        for query in captured_queries:
            self.assertIn(str(no_points_game.id), query["sql"])

    def test_submit_match_result_skips_record_calculation_below_threshold(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)
        data["results"][0]["points"] = 1
        data["results"][1]["points"] = 0

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            response = self.client.post(
                "/api/result/match-results/", data, format="json"
            )

        self.assertEqual(response.status_code, 201)
        records_map.assert_not_called()
        self.assertEqual(
            {
                result["player_profile"]: result["is_record"]
                for result in response.data["results"]
            },
            {self.profile.id: False, profile2.id: False},
        )

    def test_result_lists_calculate_records_once_and_preserve_ties(self):
        profile2 = self._add_second_member()
        for profile in (self.profile, profile2):
            Result.objects.create(
                selected_game=self.selected_game,
                player_profile=profile,
                points=10,
                position=1,
                league=self.league,
                season=self.season,
            )

        for endpoint in (
            f"/api/result/match-results/?selected_game={self.selected_game.id}",
            f"/api/result/results/?selected_game={self.selected_game.id}",
        ):
            with self.subTest(endpoint=endpoint):
                with patch(
                    "result.queries.get_game_records_map", wraps=get_game_records_map
                ) as records_map:
                    response = self.client.get(endpoint)

                self.assertEqual(response.status_code, 200)
                records_map.assert_called_once_with()
                self.assertEqual(
                    [result["is_record"] for result in response.data],
                    [True, True],
                )

    def test_selected_game_list_shares_records_calculation_across_games(self):
        game2 = Game.objects.create(
            name="Another Game", min_players=1, max_players=4, platform=self.platform
        )
        ResultConfig.objects.create(game=game2, has_points=True)
        selected_game2 = SelectedGame.objects.create(
            game=game2, league=self.league, profile=self.profile
        )
        Result.objects.create(
            selected_game=self.selected_game,
            player_profile=self.profile,
            points=10,
            position=1,
            league=self.league,
            season=self.season,
        )
        Result.objects.create(
            selected_game=selected_game2,
            player_profile=self.profile,
            points=7,
            position=1,
            league=self.league,
            season=self.season,
        )

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            response = self.client.get(
                f"/api/game/selected-games/?league={self.league.id}"
            )

        self.assertEqual(response.status_code, 200)
        records_map.assert_called_once_with()
        result_flags = {
            result["selected_game"]: result["is_record"]
            for selected_game in response.data
            for result in selected_game["results"]
        }
        self.assertEqual(
            result_flags,
            {self.selected_game.id: True, selected_game2.id: True},
        )

    def test_result_serializer_record_threshold_and_context(self):
        from result.serializers import ResultSerializer

        low_result = Result.objects.create(
            selected_game=self.selected_game,
            player_profile=self.profile,
            points=1,
            position=1,
            league=self.league,
            season=self.season,
        )
        game_without_points = Game.objects.create(
            name="No Points", min_players=1, max_players=4, platform=self.platform
        )
        ResultConfig.objects.create(game=game_without_points, has_points=False)
        selected_game_without_points = SelectedGame.objects.create(
            game=game_without_points, league=self.league, profile=self.profile
        )
        no_points_result = Result.objects.create(
            selected_game=selected_game_without_points,
            player_profile=self.profile,
            points=None,
            position=1,
            league=self.league,
            season=self.season,
        )

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            data = ResultSerializer([low_result, no_points_result], many=True).data
        records_map.assert_not_called()
        self.assertEqual([result["is_record"] for result in data], [False, False])

        qualifying_result = Result.objects.create(
            selected_game=self.selected_game,
            player_profile=self.profile,
            points=10,
            position=1,
            league=self.league,
            season=self.season,
        )
        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            empty_map_data = ResultSerializer(
                qualifying_result, context={"game_records": {}}
            ).data
        records_map.assert_not_called()
        self.assertFalse(empty_map_data["is_record"])

        with patch(
            "result.queries.get_game_records_map", wraps=get_game_records_map
        ) as records_map:
            supplied_map_data = ResultSerializer(
                qualifying_result,
                context={"game_records": {self.game.id: qualifying_result.points}},
            ).data
        records_map.assert_not_called()
        self.assertTrue(supplied_map_data["is_record"])

    def test_submit_match_result_with_tie(self):
        # Create another player
        user2 = User.objects.create(username="user2")
        profile2 = PlayerProfile.objects.create(user=user2, profile_name="Profile 2")
        participant2 = SeasonParticipant.objects.create(
            season=self.season, profile=profile2, rank=2
        )
        self.league.members.add(participant2)

        tb = TieBreaker.objects.create(win_condition=self.win_condition, name="TB1", order=1)

        data = {
            "selected_game": self.selected_game.id,
            "win_condition": self.win_condition.id,
            "game_link": "https://boardgamearena.com/table?table=123",
            "results": [
                {
                    "player_profile": self.profile.id,
                    "points": 10,
                    "starting_position": 1,
                },
                {"player_profile": profile2.id, "points": 10, "starting_position": 2},
            ],
        }
        # First submission with equal points
        response = self.client.post("/api/result/match-results/", data, format="json")
        # Based on result/views.py:152, it returns 202 ACCEPTED for ties
        self.assertEqual(response.status_code, 202)
        self.assertIn("tie_groups", response.data)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, "")

        # Submit with tiebreaker
        data["tiebreaker"] = {"id": tb.id}
        data["results"][0]["tie_breaker_value"] = 5
        data["results"][1]["tie_breaker_value"] = 3

        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.selected_game.refresh_from_db()
        self.assertEqual(
            self.selected_game.game_link, "https://boardgamearena.com/table?table=123"
        )

        res1 = Result.objects.get(player_profile=self.profile)
        res2 = Result.objects.get(player_profile=profile2)

        self.assertEqual(res1.position, 1)
        self.assertEqual(res2.position, 2)
        self.assertEqual(res1.decisive_tie_breaker, tb)

    def test_game_link_can_be_created_edited_omitted_and_cleared(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)
        data["game_link"] = "https://boardgamearena.com/table?table=123"

        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, data["game_link"])

        response = self.client.get(
            f"/api/game/selected-games/{self.selected_game.id}/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["game_link"], data["game_link"])

        results_response = self.client.get("/api/result/results/")
        self.assertEqual(results_response.status_code, 200)
        self.assertTrue(len(results_response.data) > 0)
        self.assertEqual(results_response.data[0]["game_link"], data["game_link"])

        data.pop("game_link")
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, "https://boardgamearena.com/table?table=123")

        data["game_link"] = "https://boardgamers.space/game/456"
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, data["game_link"])

        data["game_link"] = ""
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, "")

    def test_invalid_game_links_are_rejected(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)

        invalid_links = (
            "ftp://example.com/match",
            "javascript:alert(1)",
            "https://example.com/match/123",
            "https://google.com/search?q=game",
            "https://evil-boardgamearena.com/table/123",
            "https://boardgamearena.com.attacker.com/table/123",
            "https://yucata.com/game/123",
            "https://fake-boardgamers.space/game/123",
        )

        for game_link in invalid_links:
            with self.subTest(game_link=game_link):
                data["game_link"] = game_link
                response = self.client.post(
                    "/api/result/match-results/", data, format="json"
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("game_link", response.data)
                self.assertEqual(Result.objects.count(), 0)
                self.selected_game.refresh_from_db()
                self.assertEqual(self.selected_game.game_link, "")

    def test_valid_game_link_domains_are_accepted(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)

        valid_links = (
            "https://boardgamearena.com/table?table=123456",
            "https://en.boardgamearena.com/archive?table=123456",
            "http://www.boardgamearena.com/table?table=123456",
            "https://yucata.de/en/Game/123456",
            "http://www.yucata.de/de/Game/123456",
            "https://boardgamers.space/game/123456",
            "https://www.boardgamers.space/game/123456",
        )

        for game_link in valid_links:
            with self.subTest(game_link=game_link):
                data["game_link"] = game_link
                response = self.client.post(
                    "/api/result/match-results/", data, format="json"
                )
                self.assertEqual(response.status_code, 201)
                self.selected_game.refresh_from_db()
                self.assertEqual(self.selected_game.game_link, game_link)

    def test_platforms_json_dynamic_domain_loading(self):
        from unittest.mock import patch, mock_open
        from result.serializers import get_allowed_game_link_domains, validate_game_link_domain

        domains = get_allowed_game_link_domains()
        self.assertIn("boardgamearena.com", domains)
        self.assertIn("yucata.de", domains)
        self.assertIn("boardgamers.space", domains)

        # Verify that adding a custom domain in platforms config dynamically allows it
        mock_data = '[{"id": "custom", "name": "Custom Platform", "domains": ["customplatform.org"]}]'
        with patch("builtins.open", mock_open(read_data=mock_data)):
            custom_domains = get_allowed_game_link_domains()
            self.assertEqual(custom_domains, ("customplatform.org",))
            self.assertEqual(
                validate_game_link_domain("https://sub.customplatform.org/match/1"),
                "https://sub.customplatform.org/match/1",
            )
            response = self.client.get(
                "/api/result/match-results/allowed-game-link-domains/"
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data["domains"], ["customplatform.org"])

    def test_allowed_game_link_domains_endpoint_uses_fallback_domains(self):
        from unittest.mock import patch

        with patch("result.serializers.PLATFORMS_CONFIG_PATH") as config_path:
            config_path.exists.return_value = False
            response = self.client.get(
                "/api/result/match-results/allowed-game-link-domains/"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["domains"],
            ["boardgamearena.com", "yucata.de", "boardgamers.space"],
        )

    def test_deleting_match_results_clears_game_link(self):
        profile2 = self._add_second_member()
        data = self._match_result_payload(profile2)
        data["game_link"] = "https://boardgamearena.com/table?table=123"
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)

        response = self.client.delete(
            f"/api/result/match-results/{self.selected_game.id}/"
        )
        self.assertEqual(response.status_code, 204)
        self.selected_game.refresh_from_db()
        self.assertEqual(self.selected_game.game_link, "")

    def test_fractional_wins_on_tie(self):
        # Create another player
        user2 = User.objects.create(username="user2")
        profile2 = PlayerProfile.objects.create(user=user2, profile_name="Profile 2")
        participant2 = SeasonParticipant.objects.create(
            season=self.season, profile=profile2, rank=2
        )
        self.league.members.add(participant2)

        data = {
            "selected_game": self.selected_game.id,
            "win_condition": self.win_condition.id,
            "results": [
                {
                    "player_profile": self.profile.id,
                    "points": 10,
                    "starting_position": 1,
                },
                {"player_profile": profile2.id, "points": 10, "starting_position": 2},
            ],
        }
        # Submission with equal points and NO tie-breakers defined for this game in setUp
        # Actually, let's make sure no tie-breakers exist so it stays a tie.
        TieBreaker.objects.filter(win_condition=self.win_condition).delete()

        response = self.client.post("/api/result/match-results/", data, format="json")
        # Since there are no tie-breakers, it should finalize immediately with a tie
        self.assertEqual(response.status_code, 201)

        from league.models import LeagueStanding, GameStanding

        # Check GameStanding for win_share
        gs1 = GameStanding.objects.get(
            selected_game=self.selected_game, player_profile=self.profile
        )
        gs2 = GameStanding.objects.get(
            selected_game=self.selected_game, player_profile=profile2
        )

        # Both should have 0.5 wins
        self.assertEqual(float(gs1.win_share), 0.5)
        self.assertEqual(float(gs2.win_share), 0.5)

        # Check LeagueStanding for total wins
        ls1 = LeagueStanding.objects.get(
            league=self.league, player_profile=self.profile
        )
        ls2 = LeagueStanding.objects.get(league=self.league, player_profile=profile2)

        self.assertEqual(float(ls1.wins), 0.5)
        self.assertEqual(float(ls2.wins), 0.5)

    def test_game_records_detection_and_user_profile(self):
        user2 = User.objects.create(username="user2")
        profile2 = PlayerProfile.objects.create(user=user2, profile_name="Profile 2")
        participant2 = SeasonParticipant.objects.create(
            season=self.season, profile=profile2, rank=2
        )
        self.league.members.add(participant2)

        # Game with points: profile scores 10 (record), profile2 scores 8
        r1 = Result.objects.create(
            selected_game=self.selected_game,
            player_profile=self.profile,
            points=10,
            position=1,
            league=self.league,
            season=self.season,
        )
        r2 = Result.objects.create(
            selected_game=self.selected_game,
            player_profile=profile2,
            points=8,
            position=2,
            league=self.league,
            season=self.season,
        )

        # Test queries
        from result.queries import get_game_records_map
        records = get_game_records_map()
        self.assertEqual(records.get(self.game.id), 10)

        # Test ResultSerializer
        from result.serializers import ResultSerializer
        s1 = ResultSerializer(r1).data
        s2 = ResultSerializer(r2).data
        self.assertTrue(s1["is_record"])
        self.assertFalse(s2["is_record"])

        # Test a 1-point score is not considered a record (min 2 points)
        game2 = Game.objects.create(name="GameNoPoints", min_players=1, max_players=4, platform=self.platform)
        ResultConfig.objects.create(game=game2, has_points=False)
        sg2 = SelectedGame.objects.create(game=game2, league=self.league, profile=self.profile)
        r3 = Result.objects.create(
            selected_game=sg2,
            player_profile=self.profile,
            points=1,
            position=1,
            league=self.league,
            season=self.season,
        )
        records_after = get_game_records_map()
        self.assertNotIn(game2.id, records_after)
        self.assertFalse(ResultSerializer(r3).data["is_record"])

        # Test user statistics returns held records
        stats_resp = self.client.get(f"/api/user/users/{self.user.id}/statistics/")
        self.assertEqual(stats_resp.status_code, 200)
        self.assertIn("records", stats_resp.data)
        held_records = stats_resp.data["records"]
        self.assertEqual(len(held_records), 1)
        self.assertEqual(held_records[0]["game_id"], self.game.id)
        self.assertEqual(held_records[0]["game_name"], "Catan")
        self.assertEqual(held_records[0]["record_score"], 10)

        # User 2 shouldn't have any records
        stats_resp2 = self.client.get(f"/api/user/users/{user2.id}/statistics/")
        self.assertEqual(stats_resp2.status_code, 200)
        self.assertEqual(len(stats_resp2.data["records"]), 0)

    def test_submit_match_result_with_decimal_points(self):
        user2 = User.objects.create(username="user2")
        profile2 = PlayerProfile.objects.create(user=user2, profile_name="Profile 2")
        participant2 = SeasonParticipant.objects.create(
            season=self.season, profile=profile2, rank=2
        )
        self.league.members.add(participant2)

        data = {
            "selected_game": self.selected_game.id,
            "win_condition": self.win_condition.id,
            "results": [
                {
                    "player_profile": self.profile.id,
                    "points": -0.5,
                    "starting_position": 1,
                    "starting_points": -0.5,
                },
                {
                    "player_profile": profile2.id,
                    "points": -1.0,
                    "starting_position": 2,
                    "starting_points": 0,
                },
            ],
        }
        response = self.client.post("/api/result/match-results/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Result.objects.count(), 2)

        res1 = Result.objects.get(player_profile=self.profile)
        res2 = Result.objects.get(player_profile=profile2)

        self.assertEqual(float(res1.points), -0.5)
        self.assertEqual(float(res1.starting_points), -0.5)
        self.assertEqual(res1.position, 1)

        self.assertEqual(float(res2.points), -1.0)
        self.assertEqual(float(res2.starting_points), 0.0)
        self.assertEqual(res2.position, 2)

        # Verify ResultSerializer serialization formats numbers without trailing .00 strings
        from result.serializers import ResultSerializer
        r_neg8 = Result.objects.create(
            selected_game=self.selected_game,
            player_profile=self.profile,
            points=-8,
            starting_points=-0.5,
            position=1,
            league=self.league,
            season=self.season,
        )
        s_data = ResultSerializer(r_neg8).data
        from rest_framework.renderers import JSONRenderer
        import json
        rendered = json.loads(JSONRenderer().render(s_data))
        self.assertEqual(rendered["points"], -8.0)
        self.assertEqual(rendered["starting_points"], -0.5)
