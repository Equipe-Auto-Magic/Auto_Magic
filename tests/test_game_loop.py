import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pygame

from src.game import Game
from src.scenes.base_scene import BaseScene
from src.scenes.menu_scene import Button


class FakeWindow:
    def __init__(self):
        self.flip = Mock()
        self.destroy = Mock()


class FakeScene:
    def __init__(self):
        self.handle_event = Mock()
        self.update = Mock()
        self.draw = Mock()
        self.cleanup = Mock()


def make_game(scene, clock_ticks):
    game = Game.__new__(Game)
    game.current_scene = scene
    game.clock = SimpleNamespace(tick=Mock(side_effect=clock_ticks))
    game.window = FakeWindow()
    game.screen = pygame.Surface((1, 1))
    game.is_running = True
    return game


class GameLoopTests(unittest.TestCase):
    def test_long_stall_has_bounded_catch_up_and_returns_after_cleanup(self):
        scene = FakeScene()
        game = make_game(scene, [10_000, 16, 16])
        events = [
            [],
            [],
            [pygame.event.Event(pygame.QUIT)],
        ]

        with (
            patch("src.game.pygame.event.get", side_effect=events),
            patch("src.game.pygame.quit") as pygame_quit,
        ):
            game.run()

        self.assertGreaterEqual(
            scene.update.call_count,
            Game.MAX_CATCH_UP_STEPS_PER_FRAME,
        )
        self.assertLessEqual(
            scene.update.call_count,
            Game.MAX_CATCH_UP_STEPS_PER_FRAME + 1,
        )
        scene.cleanup.assert_called_once()
        game.window.destroy.assert_called_once()
        pygame_quit.assert_called_once()

    def test_scene_change_discards_remaining_input_but_honors_window_close(self):
        game = make_game(None, [0])
        new_scene = FakeScene()

        class SwitchingScene(FakeScene):
            def handle_event(self, event):
                self.received_events.append(event.type)
                game.change_scene(new_scene)

            def __init__(self):
                super().__init__()
                del self.handle_event
                self.received_events = []

        old_scene = SwitchingScene()
        game.current_scene = old_scene

        def change_scene(scene):
            if hasattr(game.current_scene, "cleanup"):
                game.current_scene.cleanup()
            game.current_scene = scene

        game.change_scene = change_scene
        pending_events = [
            pygame.event.Event(pygame.USEREVENT),
            pygame.event.Event(pygame.USEREVENT),
            pygame.event.Event(pygame.QUIT),
        ]

        with (
            patch("src.game.pygame.event.get", return_value=pending_events),
            patch("src.game.pygame.quit"),
        ):
            game.run()

        self.assertEqual(old_scene.received_events, [pygame.USEREVENT])
        new_scene.handle_event.assert_not_called()
        old_scene.cleanup.assert_called_once()
        new_scene.cleanup.assert_called_once()
        self.assertIs(game.current_scene, new_scene)

    def test_shutdown_cleanup_runs_when_scene_update_fails(self):
        scene = FakeScene()
        scene.update.side_effect = RuntimeError("update failed")
        game = make_game(scene, [20])

        with (
            patch("src.game.pygame.event.get", return_value=[]),
            patch("src.game.pygame.quit") as pygame_quit,
        ):
            with self.assertRaisesRegex(RuntimeError, "update failed"):
                game.run()

        scene.cleanup.assert_called_once()
        game.window.destroy.assert_called_once()
        pygame_quit.assert_called_once()

    def test_base_scene_requires_all_three_scene_methods(self):
        with self.assertRaises(TypeError):
            BaseScene(SimpleNamespace())

    def test_button_click_uses_click_position_without_prior_hover_event(self):
        action = Mock()
        button = Button(10, 10, 100, 40, "Click", action)

        button.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(20, 20),
            )
        )

        action.assert_called_once()
        self.assertTrue(button.is_hovered)

        button.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(200, 200),
            )
        )

        action.assert_called_once()
        self.assertFalse(button.is_hovered)


if __name__ == "__main__":
    unittest.main()
