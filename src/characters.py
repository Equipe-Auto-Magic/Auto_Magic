"""Perfis de combate e fábrica dos aliados selecionáveis."""
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from src import config
from src.animation_data import load_animation_data, load_animation_rules
from src.events import EventBus
from src.entity import (
    AnimationStateComponent,
    AreaAttackComponent,
    CombatComponent,
    Entity,
    HealthComponent,
    MovementComponent,
    SpriteComponent,
    TargetingComponent,
    TransformComponent,
)


@dataclass(frozen=True)
class CharacterProfile:
    identifier: str
    display_name: str
    role: str
    max_hp: int
    attack_damage: int
    attack_cooldown: float
    speed: float
    attack_range: float
    sprite_sheet_path: str
    color: tuple[int, int, int]
    shadow_color: tuple[int, int, int]
    frame_size: tuple[int, int] = (50, 48)
    animations: Optional[Dict[str, List[int]]] = None
    animation_rects: Optional[Dict[str, List[tuple[int, int, int, int]]]] = None
    animation_fps: int = 10
    sprite_faces_right: bool = False
    animation_data_path: Optional[str] = None
    area_radius: Optional[float] = None
    secondary_damage_ratio: float = 0.0


CHARACTER_PROFILES = {
    "duelist": CharacterProfile(
        identifier="duelist",
        display_name="Duelist",
        role="Combatente corpo a corpo da linha de frente",
        max_hp=240,
        attack_damage=18,
        attack_cooldown=config.ATTACK_COOLDOWN_DEFAULT,
        speed=config.WARRIOR_SPEED,
        attack_range=config.WARRIOR_ATTACK_RANGE,
        sprite_sheet_path=str(config.DUELIST_SPRITE_PATH),
        color=config.COLOR_HERO,
        shadow_color=config.COLOR_HERO_SHADOW,
        sprite_faces_right=True,
        animation_data_path=str(config.DUELIST_ANIMATION_DATA_PATH),
    ),
    "hunter": CharacterProfile(
        identifier="hunter",
        display_name="Hunter",
        role="Atacante rápido à distância, focado em alvo único",
        max_hp=120,
        attack_damage=9,
        attack_cooldown=1.0,
        speed=110,
        attack_range=300,
        sprite_sheet_path=str(config.HUNTER_SPRITE_PATH),
        color=config.COLOR_HERO,
        shadow_color=config.COLOR_HERO_SHADOW,
        sprite_faces_right=True,
        animation_data_path=str(config.HUNTER_ANIMATION_DATA_PATH),
    ),
    "mage": CharacterProfile(
        identifier="mage",
        display_name="Mage",
        role="Conjurador de dano em área",
        max_hp=80,
        attack_damage=12,
        attack_cooldown=2.0,
        speed=config.MAGE_SPEED,
        attack_range=config.MAGE_ATTACK_RANGE,
        sprite_sheet_path=str(config.MAGE_SPRITE_PATH),
        color=config.COLOR_MAGE,
        shadow_color=config.COLOR_MAGE_SHADOW,
        sprite_faces_right=True,
        animation_data_path=str(config.MAGE_ANIMATION_DATA_PATH),
        area_radius=135,
        secondary_damage_ratio=0.5,
    ),
}


def create_character(
    identifier: str,
    x: float,
    y: float,
    opponent_team: Optional[List[Entity]] = None,
    *,
    event_bus: Optional[EventBus] = None,
) -> Entity:
    """Cria um aliado a partir de um perfil registrado."""
    try:
        profile = CHARACTER_PROFILES[identifier]
    except KeyError:
        raise ValueError(f"Perfil de personagem desconhecido: {identifier}") from None

    sprite_sheet_path = profile.sprite_sheet_path
    frame_size = profile.frame_size
    animation_rects = profile.animation_rects
    attack_cooldown = profile.attack_cooldown
    sprite_faces_right = profile.sprite_faces_right
    animation_component = None
    if profile.animation_data_path is not None:
        animation_data = load_animation_data(
            Path(profile.animation_data_path),
            expected_character=identifier,
        )
        sprite_sheet_path = str(animation_data.sheet_path)
        frame_size = animation_data.cell_size
        attack_cooldown = max(
            attack_cooldown,
            animation_data.clips["attack"].duration,
        )
        sprite_faces_right = animation_data.sprite_faces_right
        animation_rules = load_animation_rules(config.ANIMATION_RULES_PATH)
        animation_component = AnimationStateComponent(
            animation_data,
            animation_rules,
            display_scale=(
                animation_data.display_scale or config.ANIMATION_DEFAULT_SCALE
            ),
        )

    character = Entity(
        name=profile.display_name,
        team="aliado",
        event_bus=event_bus,
    )
    character.add_component(TransformComponent(x=x, y=y, width=100, height=140))
    character.add_component(HealthComponent(max_hp=profile.max_hp))
    character.add_component(MovementComponent(speed=profile.speed, default_direction=1.0))
    character.add_component(CombatComponent(
        dano=profile.attack_damage,
        alcance=profile.attack_range,
        cooldown=attack_cooldown,
    ))
    character.add_component(TargetingComponent(opponent_team=opponent_team))
    if animation_component is not None:
        character.add_component(animation_component)
    character.add_component(SpriteComponent(
        width=100,
        height=140,
        color=profile.color,
        shadow_color=profile.shadow_color,
        sprite_sheet_path=(
            None if animation_component is not None else sprite_sheet_path
        ),
        frame_size=frame_size,
        animations=profile.animations,
        animation_rects=animation_rects,
        animation_fps=profile.animation_fps,
        sprite_faces_right=sprite_faces_right,
        animation_state_component=animation_component,
    ))

    if profile.area_radius is not None:
        character.add_component(AreaAttackComponent(
            radius=profile.area_radius,
            secondary_damage_ratio=profile.secondary_damage_ratio,
        ))

    return character
