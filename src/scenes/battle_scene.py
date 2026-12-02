from dataclasses import dataclass
from typing import Optional, Sequence

import pygame
from src import config
from src.characters import create_character
from src.entity import (
    AnimationState,
    AnimationStateComponent,
    AreaAttackComponent,
    CombatComponent,
    Entity,
    TargetingComponent,
    SpriteComponent,
)
from src.effects import ArrowProjectileEffect, MagicOrbEffect
from src.scenes.base_scene import BaseScene
from src.events import (
    BuffDeFuria,
    DamageEvent,
    EventBus,
    FuryStackApplied,
    Observador,
)
from src.stage_manager import StageManager, StageState


@dataclass
class RallyOpportunity:
    attacker: Entity
    ally: Entity
    damage_taken: int
    time_left: float


@dataclass
class CriticalOpportunity:
    attacker: Entity
    enemy: Entity
    damage_dealt: int
    time_left: float


class FloatingText:
    """Texto flutuante para animação de dano na tela."""
    def __init__(self, text: str, x: int, y: int, color=config.COLOR_HP_LOW):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.alpha = 255
        self.lifetime = 1.0  # dura 1 segundo

    def update(self, dt: float):
        self.y -= 30 * dt    # Sobe 30px/s
        self.lifetime -= dt
        self.alpha = max(0, int(255 * (self.lifetime / 1.0)))

    def is_dead(self) -> bool:
        return self.lifetime <= 0


class BattleScene(BaseScene, Observador):
    """Cena de Batalha com Sistema de Fases e Salas (Auto Battler RPG)."""

    def __init__(self, game, team_ids: Sequence[str]):
        super().__init__(game)

        if len(team_ids) != 2 or len(set(team_ids)) != 2:
            raise ValueError(
                "A equipe deve conter exatamente dois personagens distintos."
            )

        ground_y = config.GROUND_Y

        # --- Sistema de Grupos / Times (Facções) ---
        self.event_bus = EventBus()
        self.time_aliados = []
        self.time_inimigos = []
        self.rally_opportunities = []
        self.critical_opportunities = []
        self.critical_cooldown_timer = 0.0
        self.floating_texts = []
        self.magic_effects = []
        self.projectiles = []
        self.is_paused = False
        self.exit_confirmation = False

        # Os personagens escolhidos persistem como instâncias durante a campanha.
        self.time_aliados.extend(
            create_character(
                identifier,
                x=180 - index * 120,
                y=ground_y + (index % 2) * 10,
                event_bus=self.event_bus,
            )
            for index, identifier in enumerate(team_ids)
        )

        # 3. Gerenciador de Fases e Salas (cria inimigos sob demanda e controla progressão)
        self.stage_manager = StageManager(
            self.time_aliados,
            self.time_inimigos,
            self,
            self.event_bus,
        )

        self.buff_furia = BuffDeFuria(self.time_aliados, self.event_bus)
        self.event_bus.inscrever("dano_recebido", self)
        self.event_bus.inscrever("furia_aplicada", self)

        center_x = config.SCREEN_WIDTH // 2
        self.pause_resume_button = pygame.Rect(center_x - 150, 365, 300, 58)
        self.pause_exit_button = pygame.Rect(center_x - 150, 440, 300, 58)
        self.confirm_exit_button = pygame.Rect(center_x - 155, 390, 145, 54)
        self.cancel_exit_button = pygame.Rect(center_x + 10, 390, 145, 54)

    def cleanup(self):
        """Limpa inscrições de observadores para evitar retenção de referências."""
        if hasattr(self, 'buff_furia'):
            self.buff_furia.cleanup()
        if hasattr(self, "event_bus"):
            self.event_bus.desinscrever("dano_recebido", self)
            self.event_bus.desinscrever("furia_aplicada", self)
        if hasattr(self, 'stage_manager'):
            self.stage_manager.cleanup()

    def todas_entidades(self):
        """Retorna lista com todas as entidades de ambos os times."""
        return self.time_aliados + self.time_inimigos

    def handle_event(self, event: pygame.event.Event):
        if self.is_paused:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.exit_confirmation:
                        self.exit_confirmation = False
                    else:
                        self.is_paused = False
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if self.exit_confirmation:
                        self._return_to_menu()
                    else:
                        self.is_paused = False
                return

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.exit_confirmation:
                    if self.confirm_exit_button.collidepoint(event.pos):
                        self._return_to_menu()
                    elif self.cancel_exit_button.collidepoint(event.pos):
                        self.exit_confirmation = False
                elif self.pause_resume_button.collidepoint(event.pos):
                    self.is_paused = False
                elif self.pause_exit_button.collidepoint(event.pos):
                    self.exit_confirmation = True
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.is_paused = True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_reaction_click(event.pos)

    def _return_to_menu(self) -> None:
        from src.scenes.menu_scene import MenuScene
        self.game.change_scene(MenuScene(self.game))

    def ao_notificar(self, evento: str, dados) -> None:
        """Registra janelas de reação a partir dos eventos de dano da batalha."""
        if evento == "furia_aplicada" and isinstance(dados, FuryStackApplied):
            self.floating_texts.append(
                FloatingText(
                    (
                        f"FÚRIA x{dados.stack_count}: ATK "
                        f"{dados.base_damage} -> {dados.attack_damage}"
                    ),
                    int(dados.ally.x) + 10,
                    int(dados.ally.y) - 40,
                    config.COLOR_TEXT_GOLD,
                )
            )
            return

        if evento != "dano_recebido" or not isinstance(dados, DamageEvent):
            return
        if self.stage_manager.state != StageState.COMBATE or dados.attacker is None:
            return
        if not dados.target.is_alive():
            return

        if dados.attacker.team == "inimigo" and dados.target.team == "aliado":
            self.rally_opportunities.append(
                RallyOpportunity(
                    attacker=dados.attacker,
                    ally=dados.target,
                    damage_taken=dados.amount,
                    time_left=config.RALLY_WINDOW_SECONDS,
                )
            )
        elif (
            dados.critical_eligible
            and dados.attacker.team == "aliado"
            and dados.target.team == "inimigo"
        ):
            self.critical_opportunities.append(
                CriticalOpportunity(
                    attacker=dados.attacker,
                    enemy=dados.target,
                    damage_dealt=dados.amount,
                    time_left=config.CRITICAL_WINDOW_SECONDS,
                )
            )

    def _handle_reaction_click(self, position: tuple[int, int]) -> None:
        if self.stage_manager.state != StageState.COMBATE:
            return

        ally = next(
            (ally for ally in reversed(self.time_aliados)
             if ally.is_alive() and ally.rect.collidepoint(position)),
            None
        )
        if ally is not None:
            self._try_rally(ally)
            return

        enemy = next(
            (enemy for enemy in reversed(self.time_inimigos)
             if enemy.is_alive() and enemy.rect.collidepoint(position)),
            None
        )
        if enemy is not None:
            self._try_critical(enemy)

    def _try_rally(self, ally: Entity) -> None:
        opportunities = [
            opportunity for opportunity in self.rally_opportunities
            if opportunity.ally is ally and opportunity.time_left > 0
        ]
        if not opportunities:
            return

        self.rally_opportunities = [
            opportunity for opportunity in self.rally_opportunities
            if opportunity.ally is not ally
        ]
        if not ally.is_alive():
            return

        recovery = self._rally_recovery_amount(ally, opportunities)
        amount_recovered = ally.heal(recovery)
        if amount_recovered > 0:
            self.floating_texts.append(
                FloatingText(
                    f"RALLY +{amount_recovered}",
                    int(ally.x) + 10,
                    int(ally.y) - 40,
                    config.COLOR_RALLY_NEON
                )
            )

    def _rally_recovery_amount(
        self,
        ally: Entity,
        opportunities: Optional[list[RallyOpportunity]] = None,
    ) -> int:
        if not ally.is_alive():
            return 0

        if opportunities is None:
            opportunities = [
                opportunity for opportunity in self.rally_opportunities
                if opportunity.ally is ally and opportunity.time_left > 0
            ]
        recent_damage = sum(opportunity.damage_taken for opportunity in opportunities)
        recovery = int(recent_damage * config.RALLY_RECOVERY_RATIO)
        return min(recovery, ally.max_hp - ally.current_hp)

    def _try_critical(self, enemy: Entity) -> None:
        if self.critical_cooldown_timer > 0:
            return

        opportunity = next(
            (opportunity for opportunity in reversed(self.critical_opportunities)
             if opportunity.enemy is enemy and opportunity.time_left > 0),
            None
        )
        if opportunity is None or not enemy.is_alive():
            return

        bonus_damage = int(
            opportunity.damage_dealt * (config.CRITICAL_DAMAGE_MULTIPLIER - 1.0)
        )
        if bonus_damage <= 0:
            return

        damage_dealt = enemy.take_damage(bonus_damage)
        self.critical_opportunities = [
            pending for pending in self.critical_opportunities
            if pending.enemy is not enemy
        ]
        if damage_dealt <= 0:
            return

        self.critical_cooldown_timer = config.CRITICAL_COOLDOWN_SECONDS
        self.floating_texts.append(
            FloatingText(
                f"CRITICAL {opportunity.attacker.name} -{damage_dealt}",
                int(enemy.x) + 30,
                int(enemy.y) - 40,
                config.COLOR_STATE_ATTACKING
            )
        )
        self._launch_critical_arrow(opportunity)

    def _update_reaction_opportunities(self, dt: float, blocked: bool) -> None:
        if blocked:
            self.rally_opportunities.clear()
            self.critical_opportunities.clear()
            return

        self.critical_cooldown_timer = max(0.0, self.critical_cooldown_timer - dt)
        for opportunity in self.rally_opportunities:
            opportunity.time_left -= dt
        self.rally_opportunities = [
            opportunity for opportunity in self.rally_opportunities
            if opportunity.time_left > 0
            and opportunity.ally.is_alive()
        ]
        for opportunity in self.critical_opportunities:
            opportunity.time_left -= dt
        self.critical_opportunities = [
            opportunity for opportunity in self.critical_opportunities
            if opportunity.time_left > 0
            and opportunity.enemy.is_alive()
        ]

    def _draw_reaction_targets(self, surface: pygame.Surface) -> None:
        if self.stage_manager.state != StageState.COMBATE:
            return

        active_rallies = {}
        for opportunity in self.rally_opportunities:
            if opportunity.time_left <= 0 or not opportunity.ally.is_alive():
                continue
            active_rallies[opportunity.ally] = max(
                active_rallies.get(opportunity.ally, 0.0),
                opportunity.time_left
            )

        for ally, time_left in active_rallies.items():
            if self._rally_recovery_amount(ally) <= 0:
                continue

            outline = ally.rect.inflate(8, 8)
            pygame.draw.rect(
                surface,
                (0, 110, 30),
                outline.inflate(4, 4),
                width=7,
                border_radius=18
            )
            pygame.draw.rect(
                surface,
                config.COLOR_RALLY_NEON,
                outline,
                width=3,
                border_radius=14
            )
            label = self.game.font_small.render(
                f"RALLY {time_left:.1f}s",
                True,
                config.COLOR_RALLY_NEON
            )
            label_rect = label.get_rect(center=(ally.rect.centerx, ally.rect.top - 94))
            surface.blit(label, label_rect)

        active_criticals = {}
        for opportunity in self.critical_opportunities:
            if opportunity.time_left <= 0 or not opportunity.enemy.is_alive():
                continue
            active_criticals[opportunity.enemy] = max(
                active_criticals.get(opportunity.enemy, 0.0),
                opportunity.time_left
            )

        for enemy, time_left in active_criticals.items():
            pygame.draw.rect(
                surface,
                config.COLOR_STATE_ATTACKING,
                enemy.rect.inflate(8, 8),
                width=3,
                border_radius=14
            )
            label = self.game.font_small.render(
                f"CRITICAL {time_left:.1f}s",
                True,
                config.COLOR_STATE_ATTACKING
            )
            label_rect = label.get_rect(center=(enemy.rect.centerx, enemy.rect.top - 94))
            surface.blit(label, label_rect)

    def _draw_reaction_status(self, surface: pygame.Surface) -> None:
        if self.stage_manager.state != StageState.COMBATE:
            return

        if self.critical_cooldown_timer > 0:
            message = (
                f"Rally: clique no aliado ferido  |  "
                f"Critical recarrega em {self.critical_cooldown_timer:.1f}s"
            )
            color = config.COLOR_TEXT_SECONDARY
        else:
            message = (
                "Clique no aliado ferido: Rally  |  "
                "Clique no inimigo atingido: Critical"
            )
            color = config.COLOR_TEXT_GOLD

        label = self.game.font_small.render(message, True, color)
        rect = label.get_rect(center=(config.SCREEN_WIDTH // 2, 100))
        surface.blit(label, rect)

    def _resolve_attack(self, attacker: Entity, primary_target: Entity) -> None:
        attack_targets = [(primary_target, attacker.attack_damage, True)]
        area_attack = attacker.get_component(AreaAttackComponent)
        targeting = attacker.get_component(TargetingComponent)
        if area_attack and targeting:
            radius_squared = area_attack.radius ** 2
            secondary_damage = int(
                attacker.attack_damage * area_attack.secondary_damage_ratio
            )
            if secondary_damage > 0:
                for target in targeting.opponent_team:
                    if target is primary_target or not target.is_alive():
                        continue
                    dx = target.rect.centerx - primary_target.rect.centerx
                    dy = target.rect.centery - primary_target.rect.centery
                    if dx * dx + dy * dy <= radius_squared:
                        attack_targets.append((target, secondary_damage, False))

        is_mage = attacker.name == "Mage"
        is_hunter = attacker.name == "Hunter"
        icon = "[MAGIA]" if is_mage else "[ARCO]" if is_hunter else "[GOLPE]"
        color = (
            config.COLOR_MAGE
            if is_mage
            else config.COLOR_HERO
            if is_hunter
            else config.COLOR_HP_LOW
        )

        for target, damage, critical_eligible in attack_targets:
            damage_dealt = target.take_damage(
                damage,
                attacker=attacker,
                critical_eligible=critical_eligible,
            )
            if damage_dealt <= 0:
                continue

            try:
                print(f"{icon} [COMBATE] {attacker.name} causou {damage_dealt} de dano! "
                      f"(HP {target.name}: {target.current_hp}/{target.max_hp})")
            except UnicodeEncodeError:
                pass

            offset_x = 50 if is_mage or is_hunter else 30
            offset_y = -30 if is_mage or is_hunter else -10
            self.floating_texts.append(
                FloatingText(
                    f"-{damage_dealt}",
                    int(target.x) + offset_x,
                    int(target.y) + offset_y,
                    color,
                )
            )

    def _launch_hunter_arrow(self, attacker: Entity, target: Entity) -> None:
        animation_state = attacker.get_component(AnimationStateComponent)
        sprite = attacker.get_component(SpriteComponent)
        if (
            not animation_state
            or not sprite
            or not animation_state.animation_data.projectile
            or not animation_state.projectile_surface
        ):
            raise RuntimeError("O Hunter precisa dos dados e da imagem da flecha.")

        projectile_data = animation_state.animation_data.projectile
        self.projectiles.append(
            ArrowProjectileEffect(
                image=animation_state.projectile_surface,
                tip=(
                    round(projectile_data.tip[0] * projectile_data.display_scale),
                    round(projectile_data.tip[1] * projectile_data.display_scale),
                ),
                attacker=attacker,
                target=target,
                start=sprite.world_position_from_frame_point(
                    projectile_data.source_point
                ),
                speed_px_per_second=projectile_data.speed_px_per_second,
            )
        )

    def _launch_critical_arrow(self, opportunity: CriticalOpportunity) -> None:
        attacker = opportunity.attacker
        target = opportunity.enemy
        animation_state = attacker.get_component(AnimationStateComponent)
        if (
            not animation_state
            or not animation_state.animation_data.projectile
            or not animation_state.projectile_surface
        ):
            return

        projectile_data = animation_state.animation_data.projectile
        direction = 1 if target.rect.centerx >= attacker.rect.centerx else -1
        start = (target.rect.centerx - direction * 55, target.rect.centery - 10)
        destination = (
            target.rect.centerx + direction * 100,
            target.rect.centery + 4,
        )
        self.projectiles.append(
            ArrowProjectileEffect(
                image=animation_state.projectile_surface,
                tip=(
                    round(projectile_data.tip[0] * projectile_data.display_scale),
                    round(projectile_data.tip[1] * projectile_data.display_scale),
                ),
                attacker=attacker,
                target=target,
                start=start,
                destination=destination,
                speed_px_per_second=projectile_data.speed_px_per_second,
                piercing=True,
            )
        )

    def _update_projectiles(self, dt: float) -> None:
        for projectile in self.projectiles[:]:
            projectile.update(dt)
            if projectile.impact_pending:
                projectile.register_impact()
                if not projectile.piercing and projectile.target.is_alive():
                    self._resolve_attack(projectile.attacker, projectile.target)
            if projectile.finished:
                self.projectiles.remove(projectile)

    def _launch_magic_orb(self, attacker: Entity, target: Entity) -> None:
        animation_state = attacker.get_component(AnimationStateComponent)
        if not animation_state:
            return
        attack_clip = animation_state.animation_data.clips["attack"]
        event_frame = animation_state.animation_data.attack_event_frame
        flight_seconds = sum(
            frame.duration or 0.0 for frame in attack_clip.frames[:event_frame]
        )
        area_attack = attacker.get_component(AreaAttackComponent)
        self.magic_effects.append(
            MagicOrbEffect(
                source_entity=attacker,
                target_entity=target,
                impact_radius=area_attack.radius if area_attack else 36.0,
                flight_seconds=flight_seconds,
            )
        )

    def _trigger_magic_impact(self, attacker: Entity, target: Entity) -> None:
        for effect in self.magic_effects:
            if (
                effect.source_entity is attacker
                and effect.target_entity is target
                and effect.awaiting_impact
            ):
                effect.trigger_impact()
                return

    def _cancel_invalid_magic_effects(self) -> None:
        for effect in self.magic_effects:
            if not effect.awaiting_impact:
                continue
            animation_state = effect.source_entity.get_component(
                AnimationStateComponent
            )
            if (
                not effect.source_entity.is_alive()
                or not effect.target_entity.is_alive()
                or not animation_state
                or animation_state.state != AnimationState.ATTACK
            ):
                effect.cancel()

    def update(self, dt: float):
        if self.is_paused:
            return

        # Atualiza textos flutuantes
        for ft in self.floating_texts[:]:
            ft.update(dt)
            if ft.is_dead():
                self.floating_texts.remove(ft)

        for effect in self.magic_effects[:]:
            effect.update(dt)
            if effect.finished:
                self.magic_effects.remove(effect)

        # Atualiza a máquina de estados do StageManager
        action = self.stage_manager.update(dt)
        if action == "MENU":
            print("[BATALHA] Retornando ao Menu Principal...\n")
            from src.scenes.menu_scene import MenuScene
            self.game.change_scene(MenuScene(self.game))
            return

        is_game_over = self.stage_manager.state in (StageState.JOGO_CONCLUIDO, StageState.DERROTA)
        is_transition = self.stage_manager.state in (StageState.TRANSICAO, StageState.FASE_CONCLUIDA)
        self._update_reaction_opportunities(dt, is_transition or is_game_over)

        # Durante transições ou fim de jogo, o combate direto fica pausado
        if is_transition or is_game_over:
            for effect in self.magic_effects:
                if effect.awaiting_impact:
                    effect.cancel()
            for projectile in self.projectiles:
                projectile.cancel()
            self.projectiles.clear()
            for entidade in self.todas_entidades():
                animation_state = entidade.get_component(AnimationStateComponent)
                if animation_state:
                    animation_state.drain_events()
                    animation_state.update(dt)
                sprite = entidade.get_component(SpriteComponent)
                if sprite:
                    sprite.update(dt)
            return

        self._update_projectiles(dt)

        # Atualiza movimentação/estado dos personagens
        for entidade in self.todas_entidades():
            entidade.update(dt)

        for attacker in self.todas_entidades():
            if self.stage_manager.state != StageState.COMBATE:
                break
            animation_state = attacker.get_component(AnimationStateComponent)
            if not animation_state:
                continue
            for animation_event in animation_state.drain_events():
                target = animation_event.target
                if target and target.is_alive():
                    if (
                        attacker.name == "Hunter"
                        and animation_event.event_type
                        == animation_state.animation_data.attack_event_type
                    ):
                        self._launch_hunter_arrow(attacker, target)
                    elif attacker.name == "Mage":
                        self._trigger_magic_impact(attacker, target)
                        self._resolve_attack(attacker, target)
                    else:
                        self._resolve_attack(attacker, target)
                elif attacker.name == "Mage":
                    for effect in self.magic_effects:
                        if (
                            effect.source_entity is attacker
                            and effect.target_entity is target
                        ):
                            effect.cancel()

        self._cancel_invalid_magic_effects()

        if self.stage_manager.state != StageState.COMBATE:
            for entity in self.todas_entidades():
                animation_state = entity.get_component(AnimationStateComponent)
                if animation_state:
                    animation_state.drain_events()
            return

        # --- LOOP DE COMBATE AUTÔNOMO ENTRE TIMES ---
        for attacker in self.todas_entidades():
            if attacker.can_attack() and attacker.target is not None and attacker.target.is_alive():
                if attacker.start_attack_animation(attacker.target):
                    if attacker.name == "Mage":
                        self._launch_magic_orb(attacker, attacker.target)
                    attacker.reset_cooldown()
                    continue
                if attacker.get_component(AnimationStateComponent):
                    continue
                self._resolve_attack(attacker, attacker.target)
                attacker.reset_cooldown()
                attacker.trigger_attack_feedback()

    def draw(self, surface: pygame.Surface):
        # Fundo da Cena
        self.draw_background(surface)

        # Header com Fase e Sala Atual
        stage = self.stage_manager.current_stage
        room = self.stage_manager.current_room
        header_text = f"FASE {stage.stage_number}: {stage.name.upper()}  —  SALA {room.room_number}/{self.stage_manager.total_rooms_in_current_stage}"
        header_surf = self.game.font_large.render(header_text, True, config.COLOR_TEXT_PRIMARY)
        header_rect = header_surf.get_rect(center=(config.SCREEN_WIDTH // 2, 40))
        surface.blit(header_surf, header_rect)

        sub_surf = self.game.font_small.render(f"Sala atual: {room.name}", True, config.COLOR_TEXT_MUTED)
        sub_rect = sub_surf.get_rect(center=(config.SCREEN_WIDTH // 2, 70))
        surface.blit(sub_surf, sub_rect)

        # VS Central Icon/Text
        vs_surf = self.game.font_title.render("VS", True, config.COLOR_PANEL_BORDER)
        vs_rect = vs_surf.get_rect(center=(config.SCREEN_WIDTH // 2, 450))
        surface.blit(vs_surf, vs_rect)

        # Desenha autonomamente todas as Entidades
        for entidade in self.todas_entidades():
            entidade.draw(surface, self.game.font_bold, self.game.font_small)

        for effect in self.magic_effects:
            effect.draw(surface)
        for projectile in self.projectiles:
            projectile.draw(surface)

        self._draw_reaction_targets(surface)
        self._draw_reaction_status(surface)

        # Desenha Textos Flutuantes de Dano
        for ft in self.floating_texts:
            surf = self.game.font_large.render(ft.text, True, ft.color)
            surf.set_alpha(ft.alpha)
            surface.blit(surf, (ft.x, ft.y))

        # --- BANNER DE TRANSIÇÃO DE SALA OU FASE ---
        if self.stage_manager.state in (StageState.TRANSICAO, StageState.FASE_CONCLUIDA):
            banner_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 250, 100, 500, 50)
            pygame.draw.rect(surface, config.COLOR_BG_CARD, banner_rect, border_radius=10)
            pygame.draw.rect(surface, config.COLOR_TEXT_GOLD, banner_rect, width=2, border_radius=10)

            msg_surf = self.game.font_bold.render(self.stage_manager.status_message, True, config.COLOR_TEXT_GOLD)
            msg_rect = msg_surf.get_rect(center=banner_rect.center)
            surface.blit(msg_surf, msg_rect)

        # --- TELA DE VITÓRIA COMPLETA / DERROTA (OVERLAY FINAL) ---
        if self.stage_manager.state in (StageState.JOGO_CONCLUIDO, StageState.DERROTA):
            overlay = pygame.Surface((config.SCREEN_WIDTH, config.SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 12, 20, 200))
            surface.blit(overlay, (0, 0))

            banner_rect = pygame.Rect(config.SCREEN_WIDTH // 2 - 280, config.SCREEN_HEIGHT // 2 - 100, 560, 200)
            pygame.draw.rect(surface, config.COLOR_BG_CARD, banner_rect, border_radius=16)
            pygame.draw.rect(surface, self.stage_manager.result_color, banner_rect, width=3, border_radius=16)

            res_surf = self.game.font_title.render(self.stage_manager.result_message, True, self.stage_manager.result_color)
            res_rect = res_surf.get_rect(center=(config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 - 30))
            surface.blit(res_surf, res_rect)

            countdown_text = f"Retornando ao Menu em {max(1, int(self.stage_manager.result_timer + 0.9))}s..."
            cnt_surf = self.game.font_medium.render(countdown_text, True, config.COLOR_TEXT_SECONDARY)
            cnt_rect = cnt_surf.get_rect(center=(config.SCREEN_WIDTH // 2, config.SCREEN_HEIGHT // 2 + 40))
            surface.blit(cnt_surf, cnt_rect)

        if self.is_paused:
            self._draw_pause_overlay(surface)

    def _draw_pause_button(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        label: str,
    ) -> None:
        pygame.draw.rect(
            surface,
            config.COLOR_BUTTON_IDLE,
            rect,
            border_radius=10,
        )
        pygame.draw.rect(
            surface,
            config.COLOR_BUTTON_BORDER,
            rect,
            width=2,
            border_radius=10,
        )
        text = self.game.font_bold.render(label, True, config.COLOR_BUTTON_TEXT)
        surface.blit(text, text.get_rect(center=rect.center))

    def _draw_pause_overlay(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface(
            (config.SCREEN_WIDTH, config.SCREEN_HEIGHT),
            pygame.SRCALPHA,
        )
        overlay.fill((5, 8, 15, 205))
        surface.blit(overlay, (0, 0))

        panel_rect = pygame.Rect(
            config.SCREEN_WIDTH // 2 - 240,
            config.SCREEN_HEIGHT // 2 - 190,
            480,
            380,
        )
        pygame.draw.rect(
            surface,
            config.COLOR_BG_CARD,
            panel_rect,
            border_radius=18,
        )
        pygame.draw.rect(
            surface,
            config.COLOR_PANEL_BORDER,
            panel_rect,
            width=2,
            border_radius=18,
        )

        if self.exit_confirmation:
            title = self.game.font_title.render(
                "SAIR DA BATALHA?",
                True,
                config.COLOR_TEXT_GOLD,
            )
            message = self.game.font_medium.render(
                "A campanha atual será encerrada.",
                True,
                config.COLOR_TEXT_SECONDARY,
            )
            surface.blit(
                title,
                title.get_rect(center=(config.SCREEN_WIDTH // 2, 275)),
            )
            surface.blit(
                message,
                message.get_rect(center=(config.SCREEN_WIDTH // 2, 330)),
            )
            self._draw_pause_button(
                surface,
                self.confirm_exit_button,
                "Confirmar",
            )
            self._draw_pause_button(
                surface,
                self.cancel_exit_button,
                "Cancelar",
            )
            return

        title = self.game.font_title.render(
            "JOGO PAUSADO",
            True,
            config.COLOR_TEXT_GOLD,
        )
        message = self.game.font_medium.render(
            "O combate está pausado.",
            True,
            config.COLOR_TEXT_SECONDARY,
        )
        surface.blit(
            title,
            title.get_rect(center=(config.SCREEN_WIDTH // 2, 270)),
        )
        surface.blit(
            message,
            message.get_rect(center=(config.SCREEN_WIDTH // 2, 315)),
        )
        self._draw_pause_button(
            surface,
            self.pause_resume_button,
            "Retomar",
        )
        self._draw_pause_button(
            surface,
            self.pause_exit_button,
            "Sair para o menu principal",
        )
