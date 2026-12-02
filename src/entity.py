"""
Módulo de Entidades e Componentes do Auto-Battler.
Implementa o Padrão de Componentes com Máquina de Estados e Feedback Visual por Cores.
A classe Entity atua puramente como contêiner modular de componentes.
"""
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, Type, TypeVar, Optional, Any, List, Union
import pygame
from src import config
from src.animation_data import AnimationRules, SpriteAnimationData
from src.events import EventBus

T = TypeVar('T', bound='Component')


class EntityState(str, Enum):
    """
    Estados da lógica de combate, distintos da FSM de apresentação.
    """
    ANDANDO = "ANDANDO"
    PREPARANDO = "PREPARANDO"
    ATACANDO = "ATACANDO"
    MORTO = "MORTO"

    def __str__(self) -> str:
        return self.value


class Component:
    """Classe base para todos os componentes do sistema."""
    def __init__(self):
        self.entity: Optional['Entity'] = None

    def update(self, dt: float) -> None:
        """Executa atualização lógica do componente."""
        pass

    def draw(self, surface: pygame.Surface, font_bold: pygame.font.Font, font_small: pygame.font.Font) -> None:
        """Executa renderização do componente visual."""
        pass


class Entity:
    """
    Entidade base do jogo estruturada puramente como contêiner de componentes.
    Elimina classes monolíticas pesadas e desacopla renderização e regras de combate.
    """
    def __init__(
        self,
        name: str = "Entidade",
        team: str = "aliado",
        *,
        event_bus: Optional[EventBus] = None,
    ):
        self.name: str = name
        self.team: str = team
        self.event_bus = event_bus if event_bus is not None else EventBus()
        self._components: Dict[Type[Component], Component] = {}

    def add_component(self, component: Component) -> 'Entity':
        """Registra um componente nesta entidade e vincula a referência reversa."""
        component.entity = self
        self._components[type(component)] = component
        return self

    def get_component(self, component_type: Type[T]) -> Optional[T]:
        """Obtém um componente registrado pelo seu tipo ou None caso não exista."""
        comp = self._components.get(component_type)
        if comp is not None:
            return comp
        # Suporte a polimorfismo/subclasses
        for c_type, comp_inst in self._components.items():
            if issubclass(c_type, component_type):
                return comp_inst
        return None

    def update(self, dt: float) -> None:
        """Percorre todos os componentes iterando o método update(dt) se implementado."""
        for component in list(self._components.values()):
            component.update(dt)

    def draw(self, surface: pygame.Surface, font_bold: pygame.font.Font, font_small: pygame.font.Font) -> None:
        """Percorre todos os componentes chamando o draw() dos componentes visuais."""
        for component in list(self._components.values()):
            component.draw(surface, font_bold, font_small)

    # ------------------------------------------------------------------
    # Propriedades e Métodos Facilitadores de Compatibilidade
    # ------------------------------------------------------------------

    @property
    def x(self) -> float:
        transform = self.get_component(TransformComponent)
        return transform.x if transform else 0.0

    @x.setter
    def x(self, val: float):
        transform = self.get_component(TransformComponent)
        if transform:
            transform.x = float(val)

    @property
    def y(self) -> float:
        transform = self.get_component(TransformComponent)
        return transform.y if transform else 0.0

    @y.setter
    def y(self, val: float):
        transform = self.get_component(TransformComponent)
        if transform:
            transform.y = float(val)

    @property
    def width(self) -> int:
        sprite = self.get_component(SpriteComponent)
        return sprite.width if sprite else 100

    @property
    def height(self) -> int:
        sprite = self.get_component(SpriteComponent)
        return sprite.height if sprite else 140

    @property
    def rect(self) -> pygame.Rect:
        transform = self.get_component(TransformComponent)
        if transform:
            return transform.rect
        return pygame.Rect(0, 0, 100, 140)

    @property
    def current_hp(self) -> int:
        health = self.get_component(HealthComponent)
        return health.current_hp if health else 0

    @current_hp.setter
    def current_hp(self, val: int):
        health = self.get_component(HealthComponent)
        if health:
            health.current_hp = val

    @property
    def max_hp(self) -> int:
        health = self.get_component(HealthComponent)
        return health.max_hp if health else 0

    @property
    def attack_damage(self) -> int:
        combat = self.get_component(CombatComponent)
        return combat.damage if combat else 0

    @attack_damage.setter
    def attack_damage(self, val: int):
        combat = self.get_component(CombatComponent)
        if combat:
            combat.damage = val

    @property
    def attack_cooldown(self) -> float:
        combat = self.get_component(CombatComponent)
        return combat.cooldown if combat else 1.5

    @property
    def cooldown_timer(self) -> float:
        combat = self.get_component(CombatComponent)
        return combat.cooldown_timer if combat else 0.0

    @cooldown_timer.setter
    def cooldown_timer(self, val: float):
        combat = self.get_component(CombatComponent)
        if combat:
            combat.cooldown_timer = val

    @property
    def speed(self) -> float:
        movement = self.get_component(MovementComponent)
        return movement.speed if movement else 0.0

    @property
    def attack_range(self) -> float:
        combat = self.get_component(CombatComponent)
        return combat.attack_range if combat else 0.0

    @property
    def state(self) -> EntityState:
        """Consulta o estado unificado da máquina de estados."""
        health = self.get_component(HealthComponent)
        if health and not health.is_alive():
            return EntityState.MORTO

        targeting = self.get_component(TargetingComponent)
        if targeting:
            return targeting.state
        return EntityState.ANDANDO

    @state.setter
    def state(self, val: str):
        targeting = self.get_component(TargetingComponent)
        if targeting:
            # Aceita formatos maiúsculos ou minúsculos mantendo normalização
            try:
                targeting.state = EntityState(val.upper())
            except ValueError:
                raise ValueError(f"Estado de combate desconhecido: {val}") from None

    @property
    def target(self) -> Optional['Entity']:
        targeting = self.get_component(TargetingComponent)
        return targeting.target if targeting else None

    @target.setter
    def target(self, val: Optional['Entity']):
        targeting = self.get_component(TargetingComponent)
        if targeting:
            targeting.target = val

    @property
    def flash_timer(self) -> float:
        sprite = self.get_component(SpriteComponent)
        return sprite.flash_timer if sprite else 0.0

    @flash_timer.setter
    def flash_timer(self, val: float):
        sprite = self.get_component(SpriteComponent)
        if sprite:
            sprite.flash_timer = val

    def is_alive(self) -> bool:
        """Verifica se a entidade está viva através de seu HealthComponent."""
        health = self.get_component(HealthComponent)
        return health.is_alive() if health else False

    def take_damage(
        self,
        amount: int,
        attacker: Optional['Entity'] = None,
        *,
        critical_eligible: bool = True,
    ) -> int:
        """Aplica dano e retorna a quantidade efetivamente removida da vida."""
        health = self.get_component(HealthComponent)
        damage_taken = (
            health.take_damage(
                amount,
                attacker,
                critical_eligible=critical_eligible,
            )
            if health
            else 0
        )
        sprite = self.get_component(SpriteComponent)
        if sprite and damage_taken > 0:
            sprite.trigger_damage_flash()
        return damage_taken

    def heal(self, amount: int) -> int:
        """Recupera vida sem ultrapassar o máximo e retorna o valor efetivo."""
        health = self.get_component(HealthComponent)
        return health.heal(amount) if health else 0

    def can_attack(self) -> bool:
        """Verifica disponibilidade de ataque via CombatComponent."""
        combat = self.get_component(CombatComponent)
        return combat.can_attack() if combat else False

    def trigger_attack_feedback(self) -> None:
        """Ativa feedback visual do instante exato do ataque."""
        targeting = self.get_component(TargetingComponent)
        if targeting:
            targeting.state = EntityState.ATACANDO

        sprite = self.get_component(SpriteComponent)
        if sprite:
            sprite.trigger_attack_feedback(duration=0.1)

    def start_attack_animation(self, target: 'Entity') -> bool:
        """Inicia o clip de ataque quando a entidade usa a FSM de animação."""
        animation_state = self.get_component(AnimationStateComponent)
        if not animation_state:
            return False
        return animation_state.start_attack(target)

    def reset_cooldown(self) -> None:
        """Reinicia o temporizador de ataque."""
        combat = self.get_component(CombatComponent)
        if combat:
            combat.reset_cooldown()

    def set_opponent_team(self, opponent_team: List['Entity']) -> None:
        """Configura a lista de oponentes no TargetingComponent."""
        targeting = self.get_component(TargetingComponent)
        if targeting:
            targeting.set_opponent_team(opponent_team)

    def set_opponents(self, opponents: List['Entity']) -> None:
        """Alias para set_opponent_team."""
        self.set_opponent_team(opponents)


# ----------------------------------------------------------------------
# Componentes Modulares de Dados, Lógica e Visual
# ----------------------------------------------------------------------

class TransformComponent(Component):
    """
    Guarda apenas x e y (posição no mundo) e retângulo de colisão/bounds.
    """
    def __init__(self, x: float, y: float, width: int = 100, height: int = 140):
        super().__init__()
        self._x: float = float(x)
        self._y: float = float(y)
        self.width: int = width
        self.height: int = height
        self.rect: pygame.Rect = pygame.Rect(int(x), int(y), width, height)

    @property
    def x(self) -> float:
        return self._x

    @x.setter
    def x(self, val: float):
        self._x = float(val)
        self.rect.x = int(self._x)

    @property
    def y(self) -> float:
        return self._y

    @y.setter
    def y(self, val: float):
        self._y = float(val)
        self.rect.y = int(self._y)

    @property
    def center_x(self) -> float:
        return self._x + self.width / 2.0

    @property
    def center_y(self) -> float:
        return self._y + self.height / 2.0


class HealthComponent(Component):
    """
    Guarda hp_max, hp_atual e estado (morto ou vivo).
    Gerencia a lógica de receber dano e disparar eventos de morte via EventBus.
    """
    def __init__(self, max_hp: int):
        super().__init__()
        self.max_hp: int = max_hp
        self.current_hp: int = max_hp
        self.state: str = "vivo"

    def is_alive(self) -> bool:
        return self.current_hp > 0 and self.state != EntityState.MORTO

    def take_damage(
        self,
        amount: int,
        attacker: Optional[Entity] = None,
        *,
        critical_eligible: bool = True,
    ) -> int:
        if not self.is_alive():
            return 0

        damage_taken = min(max(0, amount), self.current_hp)
        self.current_hp -= damage_taken
        if damage_taken > 0 and self.entity is not None:
            from src.events import DamageEvent
            self.entity.event_bus.notificar(
                "dano_recebido",
                DamageEvent(
                    target=self.entity,
                    attacker=attacker,
                    amount=damage_taken,
                    critical_eligible=critical_eligible,
                ),
            )
        if self.current_hp <= 0:
            self.state = EntityState.MORTO
            if self.entity is not None:
                self.entity.event_bus.notificar("entidade_morta", self.entity)
        return damage_taken

    def heal(self, amount: int) -> int:
        if not self.is_alive() or amount <= 0:
            return 0

        amount_recovered = min(amount, self.max_hp - self.current_hp)
        self.current_hp += amount_recovered
        return amount_recovered

    def get_hp_percentage(self) -> float:
        if self.max_hp <= 0:
            return 0.0
        return max(0.0, min(1.0, self.current_hp / self.max_hp))

    def get_hp_color(self) -> tuple:
        pct = self.get_hp_percentage()
        if pct > 0.5:
            return config.COLOR_HP_HIGH
        elif pct > 0.25:
            return config.COLOR_HP_MEDIUM
        else:
            return config.COLOR_HP_LOW


class MovementComponent(Component):
    """
    Recebe velocidade e direção padrão.
    No update, move a entidade baseada na direção fornecida pelo TargetingComponent.
    """
    def __init__(self, speed: float = 0.0, default_direction: float = 1.0):
        super().__init__()
        self.speed: float = float(speed)
        self.default_direction: float = float(default_direction)
        self.current_direction: float = 0.0

    def move(self, direction: float, dt: float) -> None:
        """Aplica o movimento no TransformComponent de acordo com a velocidade e delta time."""
        if not self.entity or self.speed <= 0:
            return
        transform = self.entity.get_component(TransformComponent)
        if transform:
            transform.x += direction * self.speed * dt

    def update(self, dt: float) -> None:
        """Se houver direção contínua definida e a entidade puder andar, aplica o deslocamento."""
        health = self.entity.get_component(HealthComponent) if self.entity else None
        if health and not health.is_alive():
            return

        if self.current_direction != 0.0:
            self.move(self.current_direction, dt)


class CombatComponent(Component):
    """
    Guarda dano, alcance e cooldown.
    Contém a lógica do temporizador e a verificação de prontidão para ataque.
    """
    def __init__(self, dano: int, alcance: float, cooldown: float = config.ATTACK_COOLDOWN_DEFAULT):
        super().__init__()
        self.damage: int = dano
        self.attack_range: float = float(alcance)
        self.cooldown: float = float(cooldown)
        self.cooldown_timer: float = 0.0

    def update(self, dt: float) -> None:
        health = self.entity.get_component(HealthComponent) if self.entity else None
        if health and not health.is_alive():
            self.cooldown_timer = 0.0
            return

        # Acumula cooldown apenas se a entidade estiver parada no range (PREPARANDO ou ATACANDO)
        targeting = self.entity.get_component(TargetingComponent) if self.entity else None
        if targeting and targeting.state in (EntityState.PREPARANDO, EntityState.ATACANDO):
            self.cooldown_timer += dt
        elif targeting and targeting.state == EntityState.ANDANDO:
            self.cooldown_timer = 0.0

    def can_attack(self) -> bool:
        health = self.entity.get_component(HealthComponent) if self.entity else None
        if not health or not health.is_alive():
            return False

        targeting = self.entity.get_component(TargetingComponent) if self.entity else None
        if not targeting or targeting.target is None or not targeting.target.is_alive():
            return False

        # Pode atacar caso esteja no alcance
        if targeting.state not in (EntityState.PREPARANDO, EntityState.ATACANDO):
            return False

        return self.cooldown_timer >= self.cooldown

    def reset_cooldown(self) -> None:
        self.cooldown_timer = 0.0


class AreaAttackComponent(Component):
    """Configura o dano secundário aplicado ao redor do alvo principal."""

    def __init__(self, radius: float, secondary_damage_ratio: float):
        super().__init__()
        self.radius = float(radius)
        self.secondary_damage_ratio = float(secondary_damage_ratio)


class TargetingComponent(Component):
    """
    Cérebro da IA autônoma e Máquina de Estados de Comportamento:
    - 'ANDANDO': Movendo-se até alcançar o range.
    - 'PREPARANDO': No alcance, aguardando o cooldown carregar.
    - 'ATACANDO': Instante em que desfere o ataque.
    - 'MORTO': HP <= 0.
    """
    def __init__(
        self,
        opponent_team: Optional[List[Entity]] = None,
        target_preference: str = "nearest",
    ):
        super().__init__()
        self.opponent_team: List[Entity] = opponent_team if opponent_team is not None else []
        self.target: Optional[Entity] = None
        self.state = EntityState.ANDANDO
        self.target_preference = target_preference

    @property
    def state(self) -> EntityState:
        return self._state

    @state.setter
    def state(self, value: EntityState | str) -> None:
        try:
            self._state = EntityState(value)
        except ValueError:
            raise ValueError(f"Estado de combate desconhecido: {value}") from None

    def set_opponent_team(self, team: List[Entity]) -> None:
        self.opponent_team = team
        self.target = self.find_target()

    def find_target(self) -> Optional[Entity]:
        """Busca o adversário mais próximo que esteja vivo."""
        if not self.entity:
            return None

        living = [
            opp for opp in self.opponent_team
            if opp is not None and opp.is_alive()
        ]
        if not living:
            return None

        self_transform = self.entity.get_component(TransformComponent)
        if not self_transform:
            return living[0]

        distances = {
            opponent: abs(opponent.rect.centerx - self_transform.rect.centerx)
            for opponent in living
        }

        if self.target_preference == "backline":
            return max(living, key=lambda opponent: distances[opponent])
        if self.target_preference == "vulnerable":
            return min(
                living,
                key=lambda opponent: (
                    opponent.current_hp / opponent.max_hp
                    if opponent.max_hp > 0 else 0.0,
                    distances[opponent],
                ),
            )
        return min(living, key=lambda opponent: distances[opponent])

    def get_distance_to(self, target: Entity) -> float:
        """Calcula distância horizontal borda a borda até o alvo."""
        if not self.entity:
            return 0.0
        self_trans = self.entity.get_component(TransformComponent)
        target_trans = target.get_component(TransformComponent)
        if not self_trans or not target_trans:
            return 0.0

        if target_trans.x >= self_trans.x:
            dist = target_trans.x - (self_trans.x + self_trans.width)
        else:
            dist = self_trans.x - (target_trans.x + target_trans.width)
        return max(0.0, dist)

    def update(self, dt: float) -> None:
        if not self.entity:
            return

        health = self.entity.get_component(HealthComponent)
        if health and not health.is_alive():
            self.state = EntityState.MORTO
            self.target = None
            movement = self.entity.get_component(MovementComponent)
            if movement:
                movement.current_direction = 0.0
            return

        combat = self.entity.get_component(CombatComponent)
        movement = self.entity.get_component(MovementComponent)
        self_trans = self.entity.get_component(TransformComponent)

        self.target = self.find_target()

        if self.target is not None:
            dist = self.get_distance_to(self.target)
            attack_range = combat.attack_range if combat else 0.0

            if dist > attack_range:
                # Distância MAIOR que alcance: Estado 'ANDANDO'
                self.state = EntityState.ANDANDO
                if movement and movement.speed > 0 and self_trans:
                    target_center = self.target.rect.centerx
                    direction = 1.0 if target_center > self_trans.center_x else -1.0
                    movement.current_direction = direction
                else:
                    if movement:
                        movement.current_direction = 0.0
            else:
                # Distância MENOR OU IGUAL: Para de andar
                if movement:
                    movement.current_direction = 0.0

                # Se não estiver no instante de 'ATACANDO', fica em 'PREPARANDO' (recarregando cooldown)
                if self.state != EntityState.ATACANDO:
                    self.state = EntityState.PREPARANDO
        else:
            # Sem alvos vivos na sala: caminha na direção padrão
            self.state = EntityState.ANDANDO
            if movement and movement.speed > 0:
                movement.current_direction = movement.default_direction
            elif movement:
                movement.current_direction = 0.0


class AnimationState(str, Enum):
    IDLE = "idle"
    MOVE = "move"
    ATTACK = "attack"
    HURT = "hurt"
    DEAD = "dead"


@dataclass(frozen=True)
class AnimationEvent:
    event_type: str
    target: Optional[Entity]


class AnimationStateComponent(Component):
    """Finite-state animation playback and combat-event timing for one entity."""

    def __init__(
        self,
        animation_data: SpriteAnimationData,
        rules: AnimationRules,
        display_scale: float,
    ):
        super().__init__()
        self.animation_data = animation_data
        self.rules = rules
        self.display_scale = display_scale
        sheet = pygame.image.load(str(animation_data.sheet_path))
        sheet.set_colorkey(sheet.get_at((0, 0)))

        self.animations: dict[str, list[pygame.Surface]] = {}
        for clip_name, clip in animation_data.clips.items():
            frames = []
            for frame in clip.frames:
                rect = pygame.Rect(frame.rect)
                if not sheet.get_rect().contains(rect):
                    raise ValueError(
                        f"Frame {tuple(frame.rect)} is outside the sprite sheet "
                        f"for animation {clip_name!r}"
                    )
                frames.append(sheet.subsurface(rect).copy())
            self.animations[clip_name] = frames

        self.projectile_surface: Optional[pygame.Surface] = None
        if animation_data.projectile:
            projectile = animation_data.projectile
            image = pygame.image.load(str(projectile.image_path))
            if image.get_size() != projectile.size:
                raise ValueError(
                    f"Projectile image size {image.get_size()} does not match "
                    f"metadata size {projectile.size}"
                )
            self.projectile_surface = pygame.transform.scale(
                image,
                (
                    round(projectile.size[0] * projectile.display_scale),
                    round(projectile.size[1] * projectile.display_scale),
                ),
            )

        self.state = AnimationState.IDLE
        self.frame_index = 0
        self.frame_elapsed = 0.0
        self.death_elapsed = 0.0
        self.attack_target: Optional[Entity] = None
        self.attack_event_fired = False
        self.pending_events: list[AnimationEvent] = []
        self.finished = False

    @property
    def current_clip(self):
        return self.animation_data.clips[self.state.value]

    @property
    def current_frame(self) -> pygame.Surface:
        return self.animations[self.state.value][self.frame_index]

    @property
    def alpha(self) -> int:
        if self.state != AnimationState.DEAD:
            return 255
        if self.death_elapsed <= self.rules.corpse_hold_seconds:
            return 255
        fade_progress = (
            self.death_elapsed - self.rules.corpse_hold_seconds
        ) / self.rules.corpse_fade_seconds
        return max(0, int(255 * (1.0 - fade_progress)))

    def start_attack(self, target: Entity) -> bool:
        if self.state in (AnimationState.ATTACK, AnimationState.HURT, AnimationState.DEAD):
            return False
        self.attack_target = target
        self.attack_event_fired = False
        self._enter(AnimationState.ATTACK)
        if self.entity:
            targeting = self.entity.get_component(TargetingComponent)
            if targeting:
                targeting.state = EntityState.ATACANDO
        self._emit_current_frame_event()
        return True

    def on_damage(self) -> None:
        if not self.entity:
            return
        if not self.entity.is_alive():
            self._enter(AnimationState.DEAD)
            return
        if self.state in (AnimationState.HURT, AnimationState.DEAD):
            return
        if self.state == AnimationState.ATTACK:
            attack_rules = self.rules.interruptions.get("attack", {})
            if not attack_rules.get("dano") or self.attack_event_fired:
                return
            self.attack_target = None
            targeting = self.entity.get_component(TargetingComponent)
            if targeting and targeting.state == EntityState.ATACANDO:
                targeting.state = EntityState.PREPARANDO
        self._enter(AnimationState.HURT)

    def drain_events(self) -> list[AnimationEvent]:
        events = self.pending_events
        self.pending_events = []
        return events

    def _enter(self, state: AnimationState) -> None:
        self.state = state
        self.frame_index = 0
        self.frame_elapsed = 0.0
        self.finished = False
        if state == AnimationState.DEAD:
            self.death_elapsed = 0.0

    def _locomotion_state(self) -> AnimationState:
        if not self.entity:
            return AnimationState.IDLE
        targeting = self.entity.get_component(TargetingComponent)
        moving = bool(targeting and targeting.state == EntityState.ANDANDO)
        conditions = {
            AnimationState.MOVE.value: moving,
            AnimationState.IDLE.value: not moving,
        }
        for state_name in self.rules.priority:
            if conditions.get(state_name):
                return AnimationState(state_name)
        return AnimationState.IDLE

    def _emit_current_frame_event(self) -> None:
        if self.state != AnimationState.ATTACK or self.attack_event_fired:
            return
        frame = self.current_clip.frames[self.frame_index]
        if frame.event is None:
            return
        self.attack_event_fired = True
        self.pending_events.append(
            AnimationEvent(frame.event, self.attack_target)
        )

    def _finish_non_looping_clip(self) -> None:
        finished_state = self.state
        if finished_state == AnimationState.DEAD:
            self.finished = True
            return
        if finished_state == AnimationState.ATTACK:
            self.attack_target = None
            targeting = self.entity.get_component(TargetingComponent) if self.entity else None
            if targeting and targeting.state == EntityState.ATACANDO:
                targeting.state = EntityState.PREPARANDO
        self._enter(self._locomotion_state())

    def update(self, dt: float) -> None:
        if not self.entity:
            return
        if not self.entity.is_alive():
            if self.state != AnimationState.DEAD:
                self._enter(AnimationState.DEAD)
            self.death_elapsed += dt
            if (
                self.death_elapsed
                >= self.rules.corpse_hold_seconds + self.rules.corpse_fade_seconds
            ):
                self.finished = True
            return

        if self.state in (AnimationState.IDLE, AnimationState.MOVE):
            desired_state = self._locomotion_state()
            if desired_state != self.state:
                self._enter(desired_state)

        remaining = dt
        while remaining > 0 and self.state not in (
            AnimationState.IDLE,
            AnimationState.MOVE,
            AnimationState.DEAD,
        ):
            clip = self.current_clip
            frame = clip.frames[self.frame_index]
            if frame.duration is None:
                break
            time_left = frame.duration - self.frame_elapsed
            if remaining < time_left:
                self.frame_elapsed += remaining
                break
            remaining -= time_left
            self.frame_elapsed = 0.0
            if self.frame_index + 1 < len(clip.frames):
                self.frame_index += 1
                self._emit_current_frame_event()
            elif clip.loop:
                self.frame_index = 0
                self._emit_current_frame_event()
            else:
                self._finish_non_looping_clip()

        if self.state in (AnimationState.IDLE, AnimationState.MOVE):
            clip = self.current_clip
            if len(clip.frames) > 1 and remaining > 0:
                while remaining > 0:
                    frame = clip.frames[self.frame_index]
                    if frame.duration is None:
                        break
                    time_left = frame.duration - self.frame_elapsed
                    if remaining < time_left:
                        self.frame_elapsed += remaining
                        break
                    remaining -= time_left
                    self.frame_elapsed = 0.0
                    if self.frame_index + 1 < len(clip.frames):
                        self.frame_index += 1
                    elif clip.loop:
                        self.frame_index = 0
                    else:
                        self.finished = True
                        break


class SpriteComponent(Component):
    """
    Componente visual e de renderização (Render/SpriteComponent).
    Pode desenhar formas coloridas ou animar quadros de um sprite sheet.
    Mantém os indicadores de estado, vida, recarga e dano da entidade.
    """
    def __init__(self, width: int = 100, height: int = 140,
                 color=config.COLOR_HERO, shadow_color=config.COLOR_HERO_SHADOW,
                 sprite_sheet_path: Optional[Union[str, Path]] = None,
                 frame_size: tuple[int, int] = (50, 48),
                 animations: Optional[Dict[str, List[int]]] = None,
                 animation_rects: Optional[Dict[str, List[tuple[int, int, int, int]]]] = None,
                 animation_fps: int = 10,
                 sprite_faces_right: bool = False,
                 animation_settings: Optional[Dict[str, tuple[float, bool]]] = None,
                 frame_anchor: Optional[tuple[int, int]] = None,
                 animation_state_component: Optional[AnimationStateComponent] = None):
        super().__init__()
        self.width: int = width
        self.height: int = height
        self.base_color = color
        self.current_render_color = color
        self.shadow_color = shadow_color

        # Temporizadores para feedback visual instantâneo
        self.flash_timer: float = 0.0            # Flash de dano recebido
        self.attack_feedback_timer: float = 0.0  # Duração do instante de ataque (0.1s)
        self.current_alpha: int = 255
        self.shake_offset_x: int = 0
        self.shake_offset_y: int = 0
        self.animation_state_component = animation_state_component
        self._legacy_animations: Dict[str, List[pygame.Surface]] = {}
        self.sprite_faces_right = sprite_faces_right
        self.animation_fps = animation_fps
        self.animation_settings = animation_settings or {}
        self.frame_anchor = frame_anchor
        self.display_scale = (
            animation_state_component.display_scale
            if animation_state_component
            else 2.5
        )
        if animation_state_component:
            self.frame_anchor = animation_state_component.animation_data.feet_anchor
        self._animation_name: Optional[str] = None
        self._animation_frame = 0
        self.animation_timer = 0.0
        self._animation_finished = False
        self._animation_loops = True
        self._current_animation_fps = animation_fps

        if sprite_sheet_path is not None and animation_state_component is None:
            self._legacy_animations = self._load_animations(
                sprite_sheet_path,
                frame_size,
                animations or {},
                animation_rects or {},
            )
            self.set_animation("idle")
        self._sync_animation_state()

    @property
    def animations(self) -> Dict[str, List[pygame.Surface]]:
        if self.animation_state_component:
            return self.animation_state_component.animations
        return self._legacy_animations

    @property
    def animation_name(self) -> Optional[str]:
        if self.animation_state_component:
            return self.animation_state_component.state.value
        return self._animation_name

    @property
    def animation_frame(self) -> int:
        if self.animation_state_component:
            return self.animation_state_component.frame_index
        return self._animation_frame

    @property
    def animation_finished(self) -> bool:
        if self.animation_state_component:
            return self.animation_state_component.finished
        return self._animation_finished

    def _sync_animation_state(self) -> None:
        if not self.animation_state_component:
            return
        machine = self.animation_state_component
        self._animation_name = machine.state.value
        self._animation_frame = machine.frame_index
        self._animation_finished = machine.finished
        self.animation_timer = machine.frame_elapsed

    @staticmethod
    def _load_animations(
        sprite_sheet_path: Union[str, Path],
        frame_size: tuple[int, int],
        animations: Dict[str, List[int]],
        animation_rects: Dict[str, List[tuple[int, int, int, int]]],
    ) -> Dict[str, List[pygame.Surface]]:
        sheet = pygame.image.load(str(sprite_sheet_path))
        sheet.set_colorkey(sheet.get_at((0, 0)))
        frame_width, frame_height = frame_size
        columns = sheet.get_width() // frame_width
        rows = sheet.get_height() // frame_height
        frame_count = columns * rows
        loaded: Dict[str, List[pygame.Surface]] = {}

        for animation_name, frame_indices in animations.items():
            frames = []
            for frame_index in frame_indices:
                if frame_index < 0 or frame_index >= frame_count:
                    raise ValueError(
                        f"Frame {frame_index} is outside the sprite sheet "
                        f"for animation {animation_name!r}"
                    )
                source_rect = pygame.Rect(
                    (frame_index % columns) * frame_width,
                    (frame_index // columns) * frame_height,
                    frame_width,
                    frame_height,
                )
                frames.append(sheet.subsurface(source_rect).copy())
            loaded[animation_name] = frames

        for animation_name, frame_rects in animation_rects.items():
            frames = []
            for frame_rect in frame_rects:
                source_rect = pygame.Rect(frame_rect)
                if not sheet.get_rect().contains(source_rect):
                    raise ValueError(
                        f"Frame rectangle {tuple(frame_rect)} is outside the sprite sheet "
                        f"for animation {animation_name!r}"
                    )
                frames.append(sheet.subsurface(source_rect).copy())
            loaded[animation_name] = frames

        return loaded

    def set_animation(
        self,
        animation_name: str,
        loop: Optional[bool] = None,
        restart: bool = False,
    ) -> None:
        if self.animation_state_component:
            state = AnimationState(animation_name)
            if state == AnimationState.ATTACK and self.entity and self.entity.target:
                self.animation_state_component.start_attack(self.entity.target)
            elif state == AnimationState.HURT:
                self.animation_state_component.on_damage()
            elif state == AnimationState.DEAD:
                self.animation_state_component._enter(state)
            else:
                self.animation_state_component._enter(state)
            return

        if animation_name not in self.animations or (
            self._animation_name == animation_name and not restart
        ):
            return

        self._animation_name = animation_name
        self._animation_frame = 0
        self.animation_timer = 0.0
        self._animation_finished = False
        clip_settings = self.animation_settings.get(animation_name)
        if clip_settings is None:
            self._current_animation_fps = self.animation_fps
            self._animation_loops = True if loop is None else loop
        else:
            self._current_animation_fps = clip_settings[0]
            self._animation_loops = clip_settings[1]

    def _select_animation(self) -> None:
        if self.animation_state_component:
            self._sync_animation_state()
            return
        if not self.entity or not self.animations:
            return

        if self.entity.state == EntityState.MORTO:
            animation_name = "dead" if "dead" in self.animations else "death"
            loop = False
        elif self.attack_feedback_timer > 0 or self.entity.state == EntityState.ATACANDO:
            animation_name, loop = "attack", False
        elif self.flash_timer > 0:
            animation_name, loop = "hurt", False
        elif self.entity.state == EntityState.ANDANDO:
            animation_name = "move" if "move" in self.animations else "walk"
            loop = True
        else:
            animation_name, loop = "idle", True

        if (
            self._animation_name in ("attack", "hurt", "death", "dead")
            and not self._animation_finished
            and animation_name != "dead"
        ):
            return
        self.set_animation(animation_name, loop=loop)

    def _advance_animation(self, dt: float) -> None:
        if self.animation_state_component:
            self._sync_animation_state()
            return
        if (
            not self._animation_name
            or self._current_animation_fps <= 0
            or self._animation_finished
        ):
            return
        frames = self.animations[self._animation_name]
        if not frames or (len(frames) == 1 and self._animation_loops):
            return

        self.animation_timer += dt
        frame_duration = 1.0 / self._current_animation_fps
        while self.animation_timer + 1e-9 >= frame_duration:
            self.animation_timer = max(0.0, self.animation_timer - frame_duration)
            if self._animation_frame + 1 < len(frames):
                self._animation_frame += 1
            elif self._animation_loops:
                self._animation_frame = 0
            else:
                self._animation_finished = True
                self.animation_timer = 0.0
                break

    def _draw_character(self, surface: pygame.Surface, draw_x: int, draw_y: int) -> None:
        if not self.animation_name:
            return
        frame = self.animations[self.animation_name][self.animation_frame]
        display_size = (
            round(frame.get_width() * self.display_scale),
            round(frame.get_height() * self.display_scale),
        )
        scaled_frame = pygame.transform.scale(frame, display_size)
        scaled_frame = pygame.transform.flip(
            scaled_frame,
            self._should_flip_horizontally(),
            False,
        )
        scaled_frame.set_alpha(self.current_alpha)
        frame_x, frame_y = self._character_draw_position(
            frame,
            draw_x,
            draw_y,
            display_size,
        )
        surface.blit(scaled_frame, (frame_x, frame_y))

    def _character_draw_position(
        self,
        frame: pygame.Surface,
        draw_x: int,
        draw_y: int,
        display_size: Optional[tuple[int, int]] = None,
    ) -> tuple[int, int]:
        if display_size is None:
            display_size = (
                round(frame.get_width() * self.display_scale),
                round(frame.get_height() * self.display_scale),
            )
        if self.frame_anchor is None:
            return (
                draw_x + (self.width - display_size[0]) // 2,
                draw_y + self.height - display_size[1],
            )

        anchor_x = round(
            self.frame_anchor[0] * display_size[0] / frame.get_width()
        )
        anchor_y = round(
            self.frame_anchor[1] * display_size[1] / frame.get_height()
        )
        if self._should_flip_horizontally():
            anchor_x = display_size[0] - anchor_x
        return (
            draw_x + self.width // 2 - anchor_x,
            draw_y + self.height - anchor_y,
        )

    def world_position_from_frame_point(
        self,
        point: tuple[int, int],
    ) -> tuple[float, float]:
        if not self.entity or not self.animation_state_component:
            raise ValueError("A frame point requires an animated entity.")

        frame = self.animation_state_component.current_frame
        display_size = (
            round(frame.get_width() * self.display_scale),
            round(frame.get_height() * self.display_scale),
        )
        transform = self.entity.get_component(TransformComponent)
        draw_x = int(transform.x if transform else 0) + self.shake_offset_x
        draw_y = int(transform.y if transform else 0) + self.shake_offset_y
        frame_x, frame_y = self._character_draw_position(
            frame,
            draw_x,
            draw_y,
            display_size,
        )
        point_x = round(point[0] * display_size[0] / frame.get_width())
        if self._should_flip_horizontally():
            point_x = display_size[0] - point_x
        point_y = round(point[1] * display_size[1] / frame.get_height())
        return frame_x + point_x, frame_y + point_y

    def _should_flip_horizontally(self) -> bool:
        if not self.entity:
            return False

        target = self.entity.target
        if target and target.is_alive():
            faces_right = target.rect.centerx > self.entity.rect.centerx
        else:
            movement = self.entity.get_component(MovementComponent)
            direction = movement.current_direction if movement else 0.0
            if direction == 0.0 and movement:
                direction = movement.default_direction
            if direction == 0.0:
                direction = 1.0 if self.entity.team == "aliado" else -1.0
            faces_right = direction > 0

        return faces_right != self.sprite_faces_right

    def trigger_damage_flash(self, duration: float = 0.2) -> None:
        """Flash branco ao receber dano."""
        self.flash_timer = duration
        if self.animation_state_component:
            self.animation_state_component.on_damage()
        elif self.entity and self.entity.is_alive():
            self.set_animation("hurt", loop=False, restart=True)

    def trigger_attack_feedback(self, duration: float = 0.1) -> None:
        """Ativa o feedback visual do momento do ataque."""
        self.attack_feedback_timer = duration
        if self.animation_state_component:
            target = self.entity.target if self.entity else None
            if target:
                self.animation_state_component.start_attack(target)
        else:
            self.set_animation("attack", loop=False, restart=True)

    def update_visual_state(self) -> None:
        """
        Atualiza as cores de feedback e a animação baseada no estado atual.
        """
        if not self.entity:
            return

        self._select_animation()
        current_state = self.entity.state
        team = getattr(self.entity, "team", "aliado")

        if current_state == EntityState.MORTO:
            # MORTO: Cinza com 50% de opacidade (Alpha = 128)
            self.current_render_color = config.COLOR_STATE_DEAD
            self.current_alpha = (
                self.animation_state_component.alpha
                if self.animation_state_component
                else 128
            )

        elif self.attack_feedback_timer > 0 or current_state == EntityState.ATACANDO:
            # ATACANDO: Vermelho ou Flash Branco por 0.1s
            self.current_render_color = config.COLOR_STATE_ATTACK_FLASH if self.attack_feedback_timer > 0.05 else config.COLOR_STATE_ATTACKING
            self.current_alpha = 255

        elif current_state == EntityState.PREPARANDO:
            # PREPARANDO: Amarelo (aguardando/carregando cooldown no range)
            self.current_render_color = config.COLOR_STATE_PREPARING
            self.current_alpha = 255

        elif current_state == EntityState.ANDANDO:
            # ANDANDO: Azul (Aliados) / Laranja (Inimigos)
            if team == "aliado":
                self.current_render_color = config.COLOR_STATE_WALK_ALLY
            else:
                self.current_render_color = config.COLOR_STATE_WALK_ENEMY
            self.current_alpha = 255

        else:
            self.current_render_color = self.base_color
            self.current_alpha = 255

    def update(self, dt: float) -> None:
        # Atualiza temporizador de flash de dano
        if self.flash_timer > 0:
            self.flash_timer -= dt

        if self.animation_state_component:
            self.update_visual_state()
            self._sync_animation_state()
            return

        # Atualiza temporizador de feedback do ataque
        if self.attack_feedback_timer > 0:
            self.attack_feedback_timer -= dt
            if self.attack_feedback_timer <= 0:
                targeting = self.entity.get_component(TargetingComponent) if self.entity else None
                if targeting and targeting.state == EntityState.ATACANDO:
                    targeting.state = EntityState.PREPARANDO

        # Atualiza a cor/apresentação visual de acordo com a máquina de estados
        self.update_visual_state()
        self._advance_animation(dt)

    def draw(self, surface: pygame.Surface, font_bold: pygame.font.Font, font_small: pygame.font.Font) -> None:
        if not self.entity:
            return

        health = self.entity.get_component(HealthComponent)
        if health and not health.is_alive():
            if (
                not self.animations
                or self.animation_name not in ("death", "dead")
                or self.animation_finished
            ):
                return
            transform = self.entity.get_component(TransformComponent)
            draw_x = int(transform.x if transform else 0) + self.shake_offset_x
            draw_y = int(transform.y if transform else 0) + self.shake_offset_y
            self._draw_character(surface, draw_x, draw_y)
            return

        transform = self.entity.get_component(TransformComponent)
        combat = self.entity.get_component(CombatComponent)

        draw_x = int(transform.x if transform else 0) + self.shake_offset_x
        draw_y = int(transform.y if transform else 0) + self.shake_offset_y

        # Superfície do sprite com suporte a transparência (Alpha)
        sprite_w = self.width + 10
        sprite_h = self.height + 15
        if self.animation_name:
            self._draw_character(surface, draw_x, draw_y)
        else:
            sprite_surf = pygame.Surface((sprite_w, sprite_h), pygame.SRCALPHA)

            # Sombra sob o personagem
            shadow_rect = pygame.Rect(5, 10, self.width, self.height)
            pygame.draw.rect(sprite_surf, self.shadow_color, shadow_rect, border_radius=12)

            # Cor do corpo baseada no estado visual atual (ou flash de dano)
            if self.flash_timer > 0:
                main_color = (255, 255, 255)
            else:
                main_color = self.current_render_color

            char_rect = pygame.Rect(0, 0, self.width, self.height)
            pygame.draw.rect(sprite_surf, main_color, char_rect, border_radius=12)
            pygame.draw.rect(sprite_surf, config.COLOR_PANEL_BORDER, char_rect, width=2, border_radius=12)

            # Aplica opacidade
            sprite_surf.set_alpha(self.current_alpha)

            surface.blit(sprite_surf, (draw_x, draw_y))

        # Elementos de UI sobre a entidade
        current_state = self.entity.state
        if current_state == EntityState.ANDANDO:
            state_icon = "→ ANDANDO"
            state_color = config.COLOR_TEXT_PRIMARY
        elif current_state == EntityState.PREPARANDO:
            state_icon = "⏳ PREPARANDO"
            state_color = config.COLOR_STATE_PREPARING
        elif current_state == EntityState.ATACANDO:
            state_icon = "⚔ ATACANDO"
            state_color = config.COLOR_STATE_ATTACKING
        else:
            state_icon = current_state.value
            state_color = config.COLOR_TEXT_GOLD

        state_surf = font_small.render(state_icon, True, state_color)
        state_rect = state_surf.get_rect(center=(draw_x + self.width // 2, draw_y - self.height + 70))
        surface.blit(state_surf, state_rect)

        # Nome
        name_surf = font_bold.render(self.entity.name, True, config.COLOR_TEXT_PRIMARY)
        name_rect = name_surf.get_rect(center=(draw_x + self.width // 2, draw_y - 45))
        surface.blit(name_surf, name_rect)

        # Barra de Vida (HP)
        if health:
            bar_width = 130
            bar_height = 16
            bar_x = draw_x + (self.width - bar_width) // 2
            bar_y = draw_y - 25

            bg_bar_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
            pygame.draw.rect(surface, config.COLOR_HP_BG, bg_bar_rect, border_radius=8)

            hp_pct = health.get_hp_percentage()
            fill_width = int(bar_width * hp_pct)
            if fill_width > 0:
                fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
                pygame.draw.rect(surface, health.get_hp_color(), fill_rect, border_radius=8)

            pygame.draw.rect(surface, config.COLOR_HP_BORDER, bg_bar_rect, width=2, border_radius=8)

            hp_str = f"{health.current_hp}/{health.max_hp}"
            hp_surf = font_small.render(hp_str, True, config.COLOR_TEXT_PRIMARY)
            hp_rect = hp_surf.get_rect(center=bg_bar_rect.center)
            surface.blit(hp_surf, hp_rect)

        # Barra de Cooldown de Ataque
        if combat:
            cd_bar_width = self.width
            cd_bar_height = 6
            cd_bar_x = draw_x
            cd_bar_y = draw_y + self.height + 10

            cd_bg_rect = pygame.Rect(cd_bar_x, cd_bar_y, cd_bar_width, cd_bar_height)
            pygame.draw.rect(surface, config.COLOR_HP_BG, cd_bg_rect, border_radius=3)

            cd_pct = min(1.0, combat.cooldown_timer / combat.cooldown) if combat.cooldown > 0 else 1.0
            cd_fill_width = int(cd_bar_width * cd_pct)
            if cd_fill_width > 0:
                cd_fill_rect = pygame.Rect(cd_bar_x, cd_bar_y, cd_fill_width, cd_bar_height)
                # Barra amarela durante preparação, vermelha no ataque
                bar_col = config.COLOR_STATE_ATTACKING if current_state == EntityState.ATACANDO else config.COLOR_TEXT_GOLD
                pygame.draw.rect(surface, bar_col, cd_fill_rect, border_radius=3)

            dmg_str = f"ATK: {combat.damage}"
            dmg_surf = font_small.render(dmg_str, True, config.COLOR_TEXT_SECONDARY)
            dmg_rect = dmg_surf.get_rect(center=(draw_x + self.width // 2, cd_bar_y + 18))
            surface.blit(dmg_surf, dmg_rect)


# Alias para SpriteComponent
RenderComponent = SpriteComponent


# ----------------------------------------------------------------------
# Fábrica de Montagem de Entidades (Factory Functions)
# ----------------------------------------------------------------------

def criar_guerreiro(name: str, max_hp: int, attack_damage: int, x: float, y: float,
                    color=config.COLOR_HERO, shadow_color=config.COLOR_HERO_SHADOW,
                    speed: float = config.WARRIOR_SPEED,
                    attack_range: float = config.WARRIOR_ATTACK_RANGE,
                    attack_cooldown: float = config.ATTACK_COOLDOWN_DEFAULT,
                    default_direction: float = 1.0,
                    team: str = "aliado",
                    opponent_team: Optional[List[Entity]] = None,
                    event_bus: Optional[EventBus] = None) -> Entity:
    """Instancia uma Entity vazia e adiciona os componentes do Guerreiro."""
    entidade = Entity(name=name, team=team, event_bus=event_bus)
    entidade.add_component(TransformComponent(x=x, y=y, width=100, height=140))
    entidade.add_component(HealthComponent(max_hp=max_hp))
    entidade.add_component(MovementComponent(speed=speed, default_direction=default_direction))
    entidade.add_component(CombatComponent(dano=attack_damage, alcance=attack_range, cooldown=attack_cooldown))
    entidade.add_component(TargetingComponent(opponent_team=opponent_team))
    entidade.add_component(SpriteComponent(width=100, height=140, color=color, shadow_color=shadow_color))
    return entidade


def criar_mago(name: str, max_hp: int, attack_damage: int, x: float, y: float,
               color=config.COLOR_MAGE, shadow_color=config.COLOR_MAGE_SHADOW,
               speed: float = config.MAGE_SPEED,
               attack_range: float = config.MAGE_ATTACK_RANGE,
               attack_cooldown: float = 2.0,
               default_direction: float = 1.0,
               team: str = "aliado",
               opponent_team: Optional[List[Entity]] = None,
               event_bus: Optional[EventBus] = None) -> Entity:
    """Instancia uma Entity vazia e adiciona os componentes do Mago."""
    entidade = Entity(name=name, team=team, event_bus=event_bus)
    entidade.add_component(TransformComponent(x=x, y=y, width=100, height=140))
    entidade.add_component(HealthComponent(max_hp=max_hp))
    entidade.add_component(MovementComponent(speed=speed, default_direction=default_direction))
    entidade.add_component(CombatComponent(dano=attack_damage, alcance=attack_range, cooldown=attack_cooldown))
    entidade.add_component(TargetingComponent(opponent_team=opponent_team))
    entidade.add_component(SpriteComponent(width=100, height=140, color=color, shadow_color=shadow_color))
    return entidade


# Classes de fábrica para compatibilidade com instanciação anterior Warrior(...) e Mage(...)
class Warrior(Entity):
    def __init__(self, name: str, max_hp: int, attack_damage: int, x: float, y: float,
                 speed: float = config.WARRIOR_SPEED,
                 attack_range: float = config.WARRIOR_ATTACK_RANGE,
                 color=config.COLOR_HERO,
                 shadow_color=config.COLOR_HERO_SHADOW,
                 attack_cooldown: float = config.ATTACK_COOLDOWN_DEFAULT,
                 default_direction: float = 1.0,
                 team: str = "aliado",
                 opponent_team: Optional[List[Entity]] = None,
                 event_bus: Optional[EventBus] = None, **kwargs):
        super().__init__(name=name, team=team, event_bus=event_bus)
        self.add_component(TransformComponent(x=x, y=y, width=100, height=140))
        self.add_component(HealthComponent(max_hp=max_hp))
        self.add_component(MovementComponent(speed=speed, default_direction=default_direction))
        self.add_component(CombatComponent(dano=attack_damage, alcance=attack_range, cooldown=attack_cooldown))
        self.add_component(TargetingComponent(opponent_team=opponent_team))
        self.add_component(SpriteComponent(width=100, height=140, color=color, shadow_color=shadow_color))


class Mage(Entity):
    def __init__(self, name: str, max_hp: int, attack_damage: int, x: float, y: float,
                 speed: float = config.MAGE_SPEED,
                 attack_range: float = config.MAGE_ATTACK_RANGE,
                 color=config.COLOR_MAGE,
                 shadow_color=config.COLOR_MAGE_SHADOW,
                 attack_cooldown: float = 2.0,
                 default_direction: float = 1.0,
                 team: str = "aliado",
                 opponent_team: Optional[List[Entity]] = None,
                 event_bus: Optional[EventBus] = None, **kwargs):
        super().__init__(name=name, team=team, event_bus=event_bus)
        self.add_component(TransformComponent(x=x, y=y, width=100, height=140))
        self.add_component(HealthComponent(max_hp=max_hp))
        self.add_component(MovementComponent(speed=speed, default_direction=default_direction))
        self.add_component(CombatComponent(dano=attack_damage, alcance=attack_range, cooldown=attack_cooldown))
        self.add_component(TargetingComponent(opponent_team=opponent_team))
        self.add_component(SpriteComponent(width=100, height=140, color=color, shadow_color=shadow_color))