import json
import tempfile
import unittest
from pathlib import Path

from src import config
from src.animation_data import load_animation_data


class AnimationDataTests(unittest.TestCase):
    def test_rejects_non_positive_clip_fps(self):
        data = json.loads(config.DUELIST_ANIMATION_DATA_PATH.read_text("utf-8"))
        data["sheet"] = str(config.DUELIST_SPRITE_PATH)
        data["animacoes"]["idle"]["fps_sugerido"] = 0

        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = Path(temp_dir) / "invalid-animation.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "FPS ou loop inválido"):
                load_animation_data(path)

    def test_rejects_spritesheet_outside_project_root(self):
        data = {
            "sheet": "../../../../outside.png",
            "celula": [81, 59],
            "ancora_pes": [43, 57],
            "animacoes": {
                "idle": {
                    "frames": [{"col": 0, "row": 0}],
                    "fps_sugerido": 3,
                    "loop": True,
                },
            },
        }

        with tempfile.TemporaryDirectory(dir=config.PROJECT_ROOT) as temp_dir:
            path = Path(temp_dir) / "invalid-animation.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "dentro do diretório do projeto"):
                load_animation_data(path)


if __name__ == "__main__":
    unittest.main()
