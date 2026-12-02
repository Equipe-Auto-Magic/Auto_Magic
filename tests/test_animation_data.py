import json
import tempfile
import unittest
from pathlib import Path

from src import config
from src.animation_data import load_animation_data, load_animation_rules


class AnimationDataTests(unittest.TestCase):
    def write_data_copy(self, temp_dir, mutate):
        data = json.loads(config.DUELIST_ANIMATION_DATA_PATH.read_text("utf-8"))
        mutate(data)
        path = Path(temp_dir) / "invalid-animation.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def write_hunter_data_copy(self, temp_dir, mutate):
        data = json.loads(config.HUNTER_ANIMATION_DATA_PATH.read_text("utf-8"))
        mutate(data)
        path = Path(temp_dir) / "invalid-hunter-animation.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_rejects_non_positive_frame_duration(self):
        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = self.write_data_copy(
                temp_dir,
                lambda data: data["animacoes"]["idle"]["frames"][0].update(
                    duracao_ms=0
                ),
            )

            with self.assertRaisesRegex(ValueError, "duração inválida"):
                load_animation_data(path)

    def test_rejects_attack_event_frame_that_does_not_match_clip(self):
        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = self.write_data_copy(
                temp_dir,
                lambda data: data["combate"].update(quadro_evento=0),
            )

            with self.assertRaisesRegex(ValueError, "não corresponde"):
                load_animation_data(path)

    def test_rejects_spritesheet_outside_project_root(self):
        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = self.write_data_copy(
                temp_dir,
                lambda data: data.update(sheet="../../../../outside.png"),
            )

            with self.assertRaisesRegex(ValueError, "dentro do diretório do projeto"):
                load_animation_data(path)

    def test_rejects_animation_data_for_a_different_character(self):
        with self.assertRaisesRegex(ValueError, "não corresponde"):
            load_animation_data(
                config.DUELIST_ANIMATION_DATA_PATH,
                expected_character="hunter",
            )

    def test_loads_hunter_projectile_metadata(self):
        animation_data = load_animation_data(
            config.HUNTER_ANIMATION_DATA_PATH,
            expected_character="hunter",
        )

        self.assertEqual(animation_data.projectile.size, (46, 12))
        self.assertEqual(animation_data.projectile.tip, (45, 6))
        self.assertEqual(animation_data.projectile.source_point, (48, 31))
        self.assertEqual(animation_data.projectile.display_scale, 2.0)
        self.assertEqual(animation_data.projectile.speed_px_per_second, 1400)

    def test_rejects_hunter_projectile_exit_point_outside_sprite_cell(self):
        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = self.write_hunter_data_copy(
                temp_dir,
                lambda data: data["projetil"].update(
                    arquivo="hunter_flecha.png",
                    ponto_de_saida=[58, 31],
                ),
            )

            with self.assertRaisesRegex(ValueError, "ponto_de_saida"):
                load_animation_data(path)

    def test_loads_shared_interrupt_and_corpse_rules(self):
        rules = load_animation_rules(config.ANIMATION_RULES_PATH)

        self.assertEqual(
            rules.priority,
            ("dead", "hurt", "attack", "move", "idle"),
        )
        self.assertEqual(rules.corpse_hold_seconds, 1.2)
        self.assertEqual(rules.corpse_fade_seconds, 0.6)

    def test_rejects_duplicate_animation_priority_entries(self):
        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = Path(temp_dir) / "invalid-rules.json"
            data = json.loads(config.ANIMATION_RULES_PATH.read_text("utf-8"))
            data["escolha_do_proximo_clip_prioridade"][0] = "hurt"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "prioridade dos clips"):
                load_animation_rules(path)


if __name__ == "__main__":
    unittest.main()
