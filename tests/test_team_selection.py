import itertools
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pygame

from src import config
from src.characters import CHARACTER_PROFILES
from src.scenes.battle_scene import BattleScene
from src.scenes.menu_scene import MenuScene
from src.scenes.team_selection_scene import TeamSelectionScene


class FakeGame:
    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 36)
        self.font_bold = pygame.font.Font(None, 22)
        self.font_medium = pygame.font.Font(None, 20)
        self.font_small = pygame.font.Font(None, 14)
        self.changed_scenes = []

    def change_scene(self, scene):
        self.changed_scenes.append(scene)


class TeamSelectionTests(unittest.TestCase):
    def setUp(self):
        self.game = FakeGame()
        with patch(
            "src.scenes.team_selection_scene.BaseScene._load_background",
            return_value=pygame.Surface(
                (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
            ),
        ):
            self.scene = TeamSelectionScene(self.game)

    def click(self, position):
        self.scene.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=position,
            )
        )

    def click_character(self, identifier):
        card = next(card for card in self.scene.cards if card.identifier == identifier)
        self.click(card.rect.center)

    def test_only_profiles_with_available_assets_are_listed(self):
        self.assertEqual(
            [card.identifier for card in self.scene.cards],
            list(CHARACTER_PROFILES),
        )
        for card in self.scene.cards:
            asset_path = Path(card.profile.sprite_sheet_path)
            self.assertTrue(asset_path.is_file())
            self.assertIsInstance(card.preview, pygame.Surface)

    def test_selection_requires_two_distinct_characters(self):
        self.click_character("duelist")
        self.click_character("hunter")
        self.click_character("mage")

        self.assertEqual(self.scene.selected_ids, ["duelist", "hunter"])

        self.click_character("duelist")
        self.assertEqual(self.scene.selected_ids, ["hunter"])

    def test_confirm_does_not_start_with_an_incomplete_team(self):
        self.click_character("mage")
        self.click(self.scene.confirm_button.center)

        self.assertEqual(self.game.changed_scenes, [])

    def test_selection_scene_renders_its_cards_and_controls(self):
        surface = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))

        self.scene.draw(surface)
        card = self.scene.cards[0]
        self.assertEqual(
            surface.get_at((card.rect.left + 10, card.rect.top + 330))[:3],
            config.COLOR_BG_CARD,
        )

    def test_menu_play_opens_team_selection(self):
        with patch(
            "src.scenes.menu_scene.BaseScene._load_background",
            return_value=pygame.Surface(
                (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
            ),
        ):
            menu_scene = MenuScene(self.game)
        expected_selection = object()

        with patch(
            "src.scenes.team_selection_scene.TeamSelectionScene",
            return_value=expected_selection,
        ):
            menu_scene.on_click_play()

        self.assertEqual(self.game.changed_scenes, [expected_selection])

    def test_confirm_passes_the_selected_team_to_battle(self):
        self.click_character("mage")
        self.click_character("hunter")
        expected_battle = object()

        with patch(
            "src.scenes.team_selection_scene.BattleScene",
            return_value=expected_battle,
        ) as battle_scene:
            self.click(self.scene.confirm_button.center)

        battle_scene.assert_called_once_with(
            self.game,
            team_ids=("hunter", "mage"),
        )
        self.assertEqual(self.game.changed_scenes, [expected_battle])

    def test_battle_creation_failure_is_reported_without_changing_scene(self):
        self.click_character("duelist")
        self.click_character("mage")

        with patch(
            "src.scenes.team_selection_scene.BattleScene",
            side_effect=pygame.error("asset unavailable"),
        ):
            self.click(self.scene.confirm_button.center)

        self.assertEqual(self.game.changed_scenes, [])
        self.assertIn("não foi possível iniciar", self.scene.status_message.casefold())

    def test_missing_asset_is_reported_and_character_is_not_listed(self):
        profiles = dict(CHARACTER_PROFILES)
        profiles["duelist"] = replace(
            profiles["duelist"],
            sprite_sheet_path=str(
                config.PROJECT_ROOT / "assets" / "missing-duelist.png"
            ),
        )
        with (
            patch(
                "src.scenes.team_selection_scene.BaseScene._load_background",
                return_value=pygame.Surface(
                    (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
                ),
            ),
            patch(
                "src.scenes.team_selection_scene.CHARACTER_PROFILES",
                profiles,
            ),
        ):
            scene = TeamSelectionScene(self.game)

        self.assertNotIn("duelist", [card.identifier for card in scene.cards])
        self.assertTrue(any("Duelist" in error for error in scene.asset_errors))
        self.assertTrue(any("assets/missing-duelist.png" in error for error in scene.asset_errors))

    def test_each_valid_pair_builds_the_selected_team_and_preserves_hp(self):
        team_ids = tuple(CHARACTER_PROFILES)
        with patch(
            "src.scenes.battle_scene.BaseScene._load_background",
            return_value=None,
        ):
            for selected_ids in itertools.combinations(team_ids, 2):
                with self.subTest(team=selected_ids):
                    battle = BattleScene(self.game, team_ids=selected_ids)
                    try:
                        expected_names = [
                            CHARACTER_PROFILES[identifier].display_name
                            for identifier in selected_ids
                        ]
                        self.assertEqual(
                            [ally.name for ally in battle.time_aliados],
                            expected_names,
                        )

                        ally = battle.time_aliados[0]
                        ally.current_hp -= 1
                        hp_after_damage = ally.current_hp
                        battle.stage_manager._iniciar_sala_atual()

                        self.assertIs(battle.time_aliados[0], ally)
                        self.assertEqual(ally.current_hp, hp_after_damage)
                    finally:
                        battle.cleanup()

    def test_battle_rejects_duplicate_or_incomplete_teams(self):
        with patch(
            "src.scenes.battle_scene.BaseScene._load_background",
            return_value=None,
        ):
            for team_ids in (("duelist",), ("duelist", "duelist")):
                with self.subTest(team=team_ids):
                    with self.assertRaisesRegex(ValueError, "dois personagens distintos"):
                        BattleScene(self.game, team_ids=team_ids)


if __name__ == "__main__":
    unittest.main()
