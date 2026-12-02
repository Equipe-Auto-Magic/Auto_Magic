import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src import config


@dataclass(frozen=True)
class AnimationClip:
    frame_rects: tuple[tuple[int, int, int, int], ...]
    fps: float
    loop: bool


@dataclass(frozen=True)
class SpriteAnimationData:
    sheet_path: Path
    cell_size: tuple[int, int]
    feet_anchor: tuple[int, int]
    clips: dict[str, AnimationClip]


def _positive_integer_pair(value: Any, field: str) -> tuple[int, int]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(type(item) is not int or item <= 0 for item in value)
    ):
        raise ValueError(f"{field} deve conter dois inteiros positivos.")
    return value[0], value[1]


def load_animation_data(json_path: Path) -> SpriteAnimationData:
    """Carrega e valida a definição de animações em grade."""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("A raiz da definição de animações deve ser um objeto.")

    sheet_name = data.get("sheet")
    if not isinstance(sheet_name, str) or not sheet_name:
        raise ValueError("'sheet' deve indicar o nome do spritesheet.")
    sheet_path = (json_path.parent / sheet_name).resolve()
    try:
        sheet_path.relative_to(config.PROJECT_ROOT.resolve())
    except ValueError:
        raise ValueError("O spritesheet deve estar dentro do diretório do projeto.") from None

    cell_width, cell_height = _positive_integer_pair(data.get("celula"), "celula")
    anchor = data.get("ancora_pes")
    if (
        not isinstance(anchor, list)
        or len(anchor) != 2
        or any(type(value) is not int for value in anchor)
        or not 0 <= anchor[0] <= cell_width
        or not 0 <= anchor[1] <= cell_height
    ):
        raise ValueError("'ancora_pes' deve estar dentro dos limites da célula.")

    raw_animations = data.get("animacoes")
    if not isinstance(raw_animations, dict) or not raw_animations:
        raise ValueError("'animacoes' deve conter pelo menos um clip.")

    clips = {}
    for name, raw_clip in raw_animations.items():
        if not isinstance(name, str) or not name or not isinstance(raw_clip, dict):
            raise ValueError("Cada animação deve ter um nome e uma definição válidos.")

        raw_frames = raw_clip.get("frames")
        if not isinstance(raw_frames, list) or not raw_frames:
            raise ValueError(f"A animação {name!r} precisa de pelo menos um frame.")

        frame_rects = []
        for frame in raw_frames:
            if (
                not isinstance(frame, dict)
                or type(frame.get("col")) is not int
                or frame["col"] < 0
                or type(frame.get("row")) is not int
                or frame["row"] < 0
            ):
                raise ValueError(f"A animação {name!r} contém coordenadas inválidas.")
            frame_rects.append((
                frame["col"] * cell_width,
                frame["row"] * cell_height,
                cell_width,
                cell_height,
            ))

        fps = raw_clip.get("fps_sugerido")
        loop = raw_clip.get("loop")
        if (
            isinstance(fps, bool)
            or not isinstance(fps, (int, float))
            or not math.isfinite(fps)
            or fps <= 0
            or not isinstance(loop, bool)
        ):
            raise ValueError(f"A animação {name!r} tem FPS ou loop inválido.")

        clips[name] = AnimationClip(tuple(frame_rects), float(fps), loop)

    return SpriteAnimationData(
        sheet_path=sheet_path,
        cell_size=(cell_width, cell_height),
        feet_anchor=(anchor[0], anchor[1]),
        clips=clips,
    )
