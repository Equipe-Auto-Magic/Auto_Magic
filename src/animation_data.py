import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src import config


@dataclass(frozen=True)
class AnimationFrame:
    rect: tuple[int, int, int, int]
    duration: float | None
    event: str | None = None


@dataclass(frozen=True)
class AnimationClip:
    frames: tuple[AnimationFrame, ...]
    loop: bool
    hold_last_frame: bool = False

    @property
    def duration(self) -> float:
        return sum(frame.duration or 0.0 for frame in self.frames)


@dataclass(frozen=True)
class AnimationRules:
    priority: tuple[str, ...]
    interruptions: dict[str, Any]
    corpse_hold_seconds: float
    corpse_fade_seconds: float


@dataclass(frozen=True)
class ProjectileData:
    image_path: Path
    size: tuple[int, int]
    tip: tuple[int, int]
    source_point: tuple[int, int]
    display_scale: float
    speed_px_per_second: float


@dataclass(frozen=True)
class SpriteAnimationData:
    sheet_path: Path
    cell_size: tuple[int, int]
    feet_anchor: tuple[int, int]
    display_scale: float | None
    sprite_faces_right: bool
    clips: dict[str, AnimationClip]
    attack_event_frame: int
    attack_event_type: str
    projectile: ProjectileData | None


def _positive_integer_pair(value: Any, field: str) -> tuple[int, int]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(type(item) is not int or item <= 0 for item in value)
    ):
        raise ValueError(f"{field} deve conter dois inteiros positivos.")
    return value[0], value[1]


def load_animation_rules(path: Path) -> AnimationRules:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("versao") != 2:
        raise ValueError("A definição compartilhada de animações deve usar versão 2.")

    priority = data.get("escolha_do_proximo_clip_prioridade")
    expected_states = ("dead", "hurt", "attack", "move", "idle")
    if (
        not isinstance(priority, list)
        or len(priority) != len(expected_states)
        or any(not isinstance(state, str) for state in priority)
        or set(priority) != set(expected_states)
    ):
        raise ValueError("A prioridade dos clips deve listar os cinco estados.")

    interruptions = data.get("interrupcoes")
    if not isinstance(interruptions, dict):
        raise ValueError("'interrupcoes' deve ser um objeto.")

    corpse = data.get("corpo_apos_morte")
    if not isinstance(corpse, dict) or corpse.get("politica") != "fade":
        raise ValueError("A política de corpo após a morte deve ser 'fade'.")
    hold_ms = corpse.get("manter_ms")
    fade_ms = corpse.get("fade_ms")
    if (
        isinstance(hold_ms, bool)
        or not isinstance(hold_ms, (int, float))
        or not math.isfinite(hold_ms)
        or hold_ms < 0
        or isinstance(fade_ms, bool)
        or not isinstance(fade_ms, (int, float))
        or not math.isfinite(fade_ms)
        or fade_ms <= 0
    ):
        raise ValueError("Os tempos de permanência e fade da morte são inválidos.")

    return AnimationRules(
        priority=tuple(priority),
        interruptions=interruptions,
        corpse_hold_seconds=float(hold_ms) / 1000.0,
        corpse_fade_seconds=float(fade_ms) / 1000.0,
    )


def load_animation_data(
    json_path: Path,
    expected_character: str | None = None,
) -> SpriteAnimationData:
    """Carrega e valida os metadados versionados de animação de um personagem."""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("versao") != 2:
        raise ValueError("A definição de animações do personagem deve usar versão 2.")
    if expected_character is not None and data.get("personagem") != expected_character:
        raise ValueError(
            f"A definição de animação não corresponde ao personagem {expected_character!r}."
        )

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

    display_scale = data.get("escala_exibicao")
    if display_scale is not None and (
        isinstance(display_scale, bool)
        or not isinstance(display_scale, (int, float))
        or not math.isfinite(display_scale)
        or display_scale <= 0
    ):
        raise ValueError("'escala_exibicao' deve ser positiva ou nula.")
    if data.get("direcao_sprite") != "direita da tela":
        raise ValueError("'direcao_sprite' deve indicar a orientação original do sprite.")

    raw_animations = data.get("animacoes")
    required_clips = {"move", "attack", "idle", "hurt", "dead"}
    if not isinstance(raw_animations, dict) or set(raw_animations) != required_clips:
        raise ValueError("Cada personagem deve definir move, attack, idle, hurt e dead.")

    clips: dict[str, AnimationClip] = {}
    for name, raw_clip in raw_animations.items():
        if not isinstance(raw_clip, dict):
            raise ValueError(f"A animação {name!r} deve ser um objeto.")
        raw_frames = raw_clip.get("frames")
        if not isinstance(raw_frames, list) or not raw_frames:
            raise ValueError(f"A animação {name!r} precisa de pelo menos um frame.")

        frames = []
        for raw_frame in raw_frames:
            if (
                not isinstance(raw_frame, dict)
                or type(raw_frame.get("col")) is not int
                or raw_frame["col"] < 0
                or type(raw_frame.get("row")) is not int
                or raw_frame["row"] < 0
            ):
                raise ValueError(f"A animação {name!r} contém coordenadas inválidas.")

            duration_ms = raw_frame.get("duracao_ms")
            if duration_ms is None:
                duration = None
            elif (
                isinstance(duration_ms, bool)
                or not isinstance(duration_ms, (int, float))
                or not math.isfinite(duration_ms)
                or duration_ms <= 0
            ):
                raise ValueError(f"A animação {name!r} contém duração inválida.")
            else:
                duration = float(duration_ms) / 1000.0

            event = raw_frame.get("evento")
            if event is not None and (not isinstance(event, str) or not event):
                raise ValueError(f"A animação {name!r} contém evento inválido.")

            frames.append(AnimationFrame(
                rect=(
                    raw_frame["col"] * cell_width,
                    raw_frame["row"] * cell_height,
                    cell_width,
                    cell_height,
                ),
                duration=duration,
                event=event,
            ))

        loop = raw_clip.get("loop")
        if not isinstance(loop, bool):
            raise ValueError(f"A animação {name!r} deve definir loop como booleano.")
        hold_last_frame = raw_clip.get("segura_ultimo_quadro", False)
        if not isinstance(hold_last_frame, bool):
            raise ValueError(f"A animação {name!r} contém regra de quadro final inválida.")
        if any(frame.duration is None for frame in frames) and not (
            name == "dead" and hold_last_frame and not loop
        ):
            raise ValueError(
                f"A animação {name!r} só pode omitir duração se mantiver o quadro final."
            )
        total_duration = raw_clip.get("duracao_total_ms")
        if total_duration is not None:
            frame_total = sum(frame.duration or 0.0 for frame in frames)
            if (
                isinstance(total_duration, bool)
                or not isinstance(total_duration, (int, float))
                or not math.isfinite(total_duration)
                or total_duration <= 0
                or not math.isclose(
                    frame_total,
                    float(total_duration) / 1000.0,
                    abs_tol=0.001,
                )
            ):
                raise ValueError(
                    f"A duração total da animação {name!r} não corresponde aos frames."
                )
        clips[name] = AnimationClip(tuple(frames), loop, hold_last_frame)

    combat = data.get("combate")
    if not isinstance(combat, dict):
        raise ValueError("'combate' deve definir o evento do ataque.")
    event_frame = combat.get("quadro_evento")
    event_type = combat.get("tipo_evento")
    if (
        type(event_frame) is not int
        or not 0 <= event_frame < len(clips["attack"].frames)
        or not isinstance(event_type, str)
        or clips["attack"].frames[event_frame].event != event_type
    ):
        raise ValueError("O quadro/evento de combate não corresponde ao clip attack.")

    projectile = None
    raw_projectile = data.get("projetil")
    if raw_projectile is not None:
        if not isinstance(raw_projectile, dict):
            raise ValueError("'projetil' deve ser um objeto.")
        projectile_name = raw_projectile.get("arquivo")
        if not isinstance(projectile_name, str) or not projectile_name:
            raise ValueError("'projetil.arquivo' deve indicar a imagem.")
        projectile_path = (json_path.parent / projectile_name).resolve()
        try:
            projectile_path.relative_to(config.PROJECT_ROOT.resolve())
        except ValueError:
            raise ValueError(
                "A imagem do projétil deve estar dentro do diretório do projeto."
            ) from None

        projectile_size = _positive_integer_pair(
            raw_projectile.get("tamanho"),
            "projetil.tamanho",
        )
        tip = raw_projectile.get("ponta")
        source_point = raw_projectile.get("ponto_de_saida")
        for point, field, bounds in (
            (tip, "projetil.ponta", projectile_size),
            (source_point, "projetil.ponto_de_saida", (cell_width, cell_height)),
        ):
            if (
                not isinstance(point, list)
                or len(point) != 2
                or any(type(value) is not int for value in point)
                or any(value < 0 or value >= limit for value, limit in zip(point, bounds))
            ):
                raise ValueError(f"'{field}' está fora dos limites configurados.")

        projectile_scale = raw_projectile.get("escala_exibicao")
        projectile_speed = raw_projectile.get("velocidade_px_s")
        for value, field in (
            (projectile_scale, "projetil.escala_exibicao"),
            (projectile_speed, "projetil.velocidade_px_s"),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"'{field}' deve ser um número positivo.")

        projectile = ProjectileData(
            image_path=projectile_path,
            size=projectile_size,
            tip=(tip[0], tip[1]),
            source_point=(source_point[0], source_point[1]),
            display_scale=float(projectile_scale),
            speed_px_per_second=float(projectile_speed),
        )

    return SpriteAnimationData(
        sheet_path=sheet_path,
        cell_size=(cell_width, cell_height),
        feet_anchor=(anchor[0], anchor[1]),
        display_scale=float(display_scale) if display_scale is not None else None,
        sprite_faces_right=True,
        clips=clips,
        attack_event_frame=event_frame,
        attack_event_type=event_type,
        projectile=projectile,
    )
