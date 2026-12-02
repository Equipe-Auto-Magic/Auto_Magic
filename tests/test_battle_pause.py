import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from src import config
from src.scenes.battle_scene import BattleScene
from src.scenes.menu_scene import MenuScene


class FakeGame:
    def __init__(self):
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 48)
        self.font_large = pygame.font.Font(None, 32)
        self.font_bold = pygame.font.Font(None, 22)
        self.font_medium = pygame.font.Font(None, 20)
        self.font_small = pygame.font.Font(None, 14)
        self.changed_scenes = []

    def change_scene(self, scene):
        self.changed_scenes.append(scene)


class BattlePauseTests(unittest.TestCase):
    def setUp(self):
        self.game = FakeGame()
        self.background_patcher = patch(
            "src.scenes.battle_scene.BaseScene._load_background",
            return_value=None,
        )
        self.background_patcher.start()
        self.addCleanup(self.background_patcher.stop)
        self.scene = BattleScene(
            self.game,
            team_ids=("duelist", "hunter"),
        )
        self.addCleanup(self.scene.cleanup)

    def send_key(self, key):
        self.scene.handle_event(
            pygame.event.Event(pygame.KEYDOWN, key=key)
        )

    def click(self, position):
        self.scene.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=position,
            )
        )

    def test_escape_pauses_all_battle_updates_until_resumed(self):
        self.send_key(pygame.K_ESCAPE)
        self.assertTrue(self.scene.is_paused)

        floating_text = SimpleNamespace(
            update=Mock(),
            is_dead=Mock(return_value=False),
        )
        self.scene.floating_texts.append(floating_text)
        with patch.object(self.scene.stage_manager, "update") as stage_update:
            self.scene.update(1.0)

        stage_update.assert_not_called()
        floating_text.update.assert_not_called()

        self.send_key(pygame.K_ESCAPE)
        self.assertFalse(self.scene.is_paused)
        with patch.object(self.scene.stage_manager, "update", return_value=None) as stage_update:
            self.scene.update(1.0 / config.FPS)
        stage_update.assert_called_once()

    def test_exit_requires_confirmation_and_can_be_cancelled(self):
        self.send_key(pygame.K_ESCAPE)
        self.click(self.scene.pause_exit_button.center)

        self.assertTrue(self.scene.is_paused)
        self.assertTrue(self.scene.exit_confirmation)
        self.assertEqual(self.game.changed_scenes, [])

        self.send_key(pygame.K_ESCAPE)

        self.assertTrue(self.scene.is_paused)
        self.assertFalse(self.scene.exit_confirmation)
        self.assertEqual(self.game.changed_scenes, [])

        self.click(self.scene.pause_exit_button.center)
        self.click(self.scene.cancel_exit_button.center)

        self.assertTrue(self.scene.is_paused)
        self.assertFalse(self.scene.exit_confirmation)
        self.assertEqual(self.game.changed_scenes, [])

    def test_confirmed_exit_returns_to_main_menu(self):
        self.send_key(pygame.K_ESCAPE)
        self.click(self.scene.pause_exit_button.center)
        self.click(self.scene.confirm_exit_button.center)

        self.assertEqual(len(self.game.changed_scenes), 1)
        self.assertIsInstance(self.game.changed_scenes[0], MenuScene)

    def test_paused_battle_draws_overlay(self):
        self.send_key(pygame.K_ESCAPE)
        surface = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))

        self.scene.draw(surface)

        self.assertEqual(
            surface.get_at(
                (self.scene.pause_resume_button.left + 20,
                 self.scene.pause_resume_button.centery)
            )[:3],
            config.COLOR_BUTTON_IDLE,
        )

    def test_battle_entities_share_a_campaign_scoped_event_bus(self):
        other_scene = BattleScene(
            self.game,
            team_ids=("duelist", "mage"),
        )
        self.addCleanup(other_scene.cleanup)

        self.assertTrue(
            all(
                entity.event_bus is self.scene.event_bus
                for entity in self.scene.todas_entidades()
            )
        )
        self.assertIsNot(self.scene.event_bus, other_scene.event_bus)
        self.assertTrue(
            all(
                entity.event_bus is other_scene.event_bus
                for entity in other_scene.todas_entidades()
            )
        )


if __name__ == "__main__":
    unittest.main()
