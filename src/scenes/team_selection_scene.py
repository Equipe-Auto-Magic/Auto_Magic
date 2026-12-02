from dataclasses import dataclass
from pathlib import Path

import pygame

from src import config
from src.characters import CHARACTER_PROFILES, CharacterProfile, create_character
from src.entity import SpriteComponent
from src.scenes.base_scene import BaseScene
from src.scenes.battle_scene import BattleScene
from src.scenes.menu_scene import MenuScene


@dataclass
class CharacterCard:
    identifier: str
    profile: CharacterProfile
    rect: pygame.Rect
    preview: pygame.Surface


class TeamSelectionScene(BaseScene):
    """Permite escolher dois combatentes antes de iniciar a campanha."""

    TEAM_SIZE = 2
    CARD_WIDTH = 300
    CARD_HEIGHT = 380
    CARD_GAP = 20

    def __init__(self, game):
        super().__init__(game)
        self.cards: list[CharacterCard] = []
        self.selected_ids: list[str] = []
        self.asset_errors: list[str] = []
        self.status_message = ""
        self._load_available_characters()
        self._layout_cards()

        self.back_button = pygame.Rect(60, 638, 180, 50)
        self.confirm_button = pygame.Rect(
            config.SCREEN_WIDTH // 2 - 140,
            638,
            280,
            50,
        )

    def _project_asset_path(self, profile: CharacterProfile) -> tuple[Path, Path]:
        configured_path = Path(profile.sprite_sheet_path)
        asset_path = (
            configured_path
            if configured_path.is_absolute()
            else config.PROJECT_ROOT / configured_path
        ).resolve()
        project_root = config.PROJECT_ROOT.resolve()
        try:
            relative_path = asset_path.relative_to(project_root)
        except ValueError:
            raise ValueError("o asset está fora do diretório do projeto") from None
        return asset_path, relative_path

    def _load_available_characters(self) -> None:
        for identifier, profile in CHARACTER_PROFILES.items():
            if identifier != profile.identifier:
                self.asset_errors.append(
                    f"{profile.display_name}: identificador do perfil inconsistente."
                )
                continue

            try:
                asset_path, relative_path = self._project_asset_path(profile)
            except (OSError, ValueError) as exc:
                self.asset_errors.append(
                    f"{profile.display_name}: configuração de asset inválida ({exc})."
                )
                continue

            if not asset_path.is_file():
                self.asset_errors.append(
                    f"{profile.display_name}: asset ausente "
                    f"({relative_path.as_posix()})."
                )
                continue

            try:
                character = create_character(identifier, x=0, y=0)
                sprite = character.get_component(SpriteComponent)
                idle_frames = sprite.animations.get("idle", []) if sprite else []
                if not idle_frames:
                    self.asset_errors.append(
                        f"{profile.display_name}: o asset não tem quadro idle válido "
                        f"({relative_path.as_posix()})."
                    )
                    continue
            except (OSError, pygame.error, ValueError) as exc:
                print(
                    f"[SELECAO] Falha ao carregar {profile.display_name} "
                    f"({relative_path.as_posix()}): {exc}"
                )
                self.asset_errors.append(
                    f"{profile.display_name}: não foi possível carregar "
                    f"{relative_path.as_posix()} ({type(exc).__name__})."
                )
                continue

            self.cards.append(
                CharacterCard(
                    identifier=identifier,
                    profile=profile,
                    rect=pygame.Rect(0, 0, self.CARD_WIDTH, self.CARD_HEIGHT),
                    preview=idle_frames[0],
                )
            )

    def _layout_cards(self) -> None:
        card_count = len(self.cards)
        if not card_count:
            return

        total_width = (
            card_count * self.CARD_WIDTH
            + (card_count - 1) * self.CARD_GAP
        )
        start_x = (config.SCREEN_WIDTH - total_width) // 2
        error_lines = self._wrap_text(
            "Indisponíveis: " + " ".join(self.asset_errors),
            self.game.font_small,
            config.SCREEN_WIDTH - 100,
        ) if self.asset_errors else []
        start_y = max(145, 112 + len(error_lines) * 18)

        for index, card in enumerate(self.cards):
            card.rect.topleft = (
                start_x + index * (self.CARD_WIDTH + self.CARD_GAP),
                start_y,
            )

    @staticmethod
    def _wrap_text(
        text: str,
        font: pygame.font.Font,
        max_width: int,
    ) -> list[str]:
        lines: list[str] = []
        current_line = ""
        for word in text.split():
            candidate = f"{current_line} {word}".strip()
            if font.size(candidate)[0] > max_width:
                if current_line:
                    lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)
        return lines

    def _asset_error_lines(self) -> list[str]:
        if not self.asset_errors:
            return []
        return self._wrap_text(
            "Indisponíveis: " + " ".join(self.asset_errors),
            self.game.font_small,
            config.SCREEN_WIDTH - 100,
        )

    def _toggle_character(self, identifier: str) -> None:
        if identifier not in {card.identifier for card in self.cards}:
            return
        if identifier in self.selected_ids:
            self.selected_ids.remove(identifier)
        elif len(self.selected_ids) < self.TEAM_SIZE:
            self.selected_ids.append(identifier)

    def _start_campaign(self) -> None:
        if len(self.selected_ids) != self.TEAM_SIZE:
            return

        try:
            ordered_team_ids = tuple(
                identifier
                for identifier in CHARACTER_PROFILES
                if identifier in self.selected_ids
            )
            battle_scene = BattleScene(
                self.game,
                team_ids=ordered_team_ids,
            )
        except (OSError, pygame.error, ValueError) as exc:
            print(
                f"[SELECAO] Falha ao iniciar equipe {self.selected_ids}: {exc}"
            )
            self.status_message = (
                "Não foi possível iniciar a equipe. Verifique os perfis e assets."
            )
            return

        self.game.change_scene(battle_scene)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.change_scene(MenuScene(self.game))
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._start_campaign()
            return

        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return

        if self.back_button.collidepoint(event.pos):
            self.game.change_scene(MenuScene(self.game))
            return

        if self.confirm_button.collidepoint(event.pos):
            self._start_campaign()
            return

        for card in self.cards:
            if card.rect.collidepoint(event.pos):
                self._toggle_character(card.identifier)
                self.status_message = ""
                return

    def update(self, dt: float) -> None:
        pass

    def _draw_button(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        enabled: bool = True,
    ) -> None:
        color = (
            config.COLOR_BUTTON_IDLE
            if enabled
            else config.COLOR_BG_DARK
        )
        border = (
            config.COLOR_BUTTON_BORDER
            if enabled
            else config.COLOR_PANEL_BORDER
        )
        pygame.draw.rect(surface, color, rect, border_radius=10)
        pygame.draw.rect(surface, border, rect, width=2, border_radius=10)
        text_color = (
            config.COLOR_BUTTON_TEXT
            if enabled
            else config.COLOR_TEXT_MUTED
        )
        text = self.game.font_bold.render(label, True, text_color)
        surface.blit(text, text.get_rect(center=rect.center))

    def _draw_card(self, surface: pygame.Surface, card: CharacterCard) -> None:
        selected = card.identifier in self.selected_ids
        fill = config.COLOR_BG_CARD
        border = config.COLOR_TEXT_GOLD if selected else config.COLOR_PANEL_BORDER
        pygame.draw.rect(surface, fill, card.rect, border_radius=16)
        pygame.draw.rect(
            surface,
            border,
            card.rect,
            width=3 if selected else 2,
            border_radius=16,
        )

        profile = card.profile
        title = self.game.font_bold.render(
            profile.display_name,
            True,
            config.COLOR_TEXT_GOLD if selected else config.COLOR_TEXT_PRIMARY,
        )
        surface.blit(title, title.get_rect(center=(card.rect.centerx, card.rect.y + 25)))

        preview_size = (100, 115)
        preview = pygame.transform.smoothscale(card.preview, preview_size)
        surface.blit(
            preview,
            preview.get_rect(center=(card.rect.centerx, card.rect.y + 100)),
        )

        role_lines = self._wrap_text(
            profile.role,
            self.game.font_small,
            card.rect.width - 32,
        )
        for index, line in enumerate(role_lines):
            role = self.game.font_small.render(
                line,
                True,
                config.COLOR_TEXT_SECONDARY,
            )
            surface.blit(
                role,
                role.get_rect(center=(card.rect.centerx, card.rect.y + 171 + index * 17)),
            )

        stats = (
            f"HP {profile.max_hp}  |  Dano {profile.attack_damage}",
            f"Alcance {profile.attack_range:g} px  |  Recarga "
            f"{profile.attack_cooldown:g} s",
            f"Velocidade {profile.speed:g} px/s",
        )
        for index, line in enumerate(stats):
            rendered = self.game.font_small.render(
                line,
                True,
                config.COLOR_TEXT_PRIMARY,
            )
            surface.blit(
                rendered,
                rendered.get_rect(center=(card.rect.centerx, card.rect.y + 235 + index * 24)),
            )

        if selected:
            state_text = "Selecionado"
        elif len(self.selected_ids) == self.TEAM_SIZE:
            state_text = "Limite de 2 selecionados"
        else:
            state_text = "Clique para selecionar"
        state = self.game.font_small.render(state_text, True, config.COLOR_TEXT_MUTED)
        surface.blit(
            state,
            state.get_rect(center=(card.rect.centerx, card.rect.bottom - 22)),
        )

    def draw(self, surface: pygame.Surface) -> None:
        self.draw_background(surface)
        title = self.game.font_title.render(
            "ESCOLHA SUA EQUIPE",
            True,
            config.COLOR_TEXT_GOLD,
        )
        surface.blit(title, title.get_rect(center=(config.SCREEN_WIDTH // 2, 42)))
        subtitle = self.game.font_medium.render(
            f"Selecione {self.TEAM_SIZE} personagens distintos para a campanha",
            True,
            config.COLOR_TEXT_SECONDARY,
        )
        surface.blit(
            subtitle,
            subtitle.get_rect(center=(config.SCREEN_WIDTH // 2, 82)),
        )

        for index, line in enumerate(self._asset_error_lines()):
            warning = self.game.font_small.render(
                line,
                True,
                config.COLOR_HP_LOW,
            )
            surface.blit(warning, (50, 108 + index * 18))

        for card in self.cards:
            self._draw_card(surface, card)

        selected_names = [
            CHARACTER_PROFILES[identifier].display_name
            for identifier in self.selected_ids
        ]
        selection_text = (
            "Equipe: " + " + ".join(selected_names)
            if selected_names
            else f"Equipe: escolha {self.TEAM_SIZE} personagens"
        )
        status = self.game.font_small.render(
            self.status_message or selection_text,
            True,
            config.COLOR_HP_LOW if self.status_message else config.COLOR_TEXT_SECONDARY,
        )
        surface.blit(
            status,
            status.get_rect(center=(config.SCREEN_WIDTH // 2, 590)),
        )

        self._draw_button(surface, self.back_button, "Voltar")
        self._draw_button(
            surface,
            self.confirm_button,
            "Iniciar campanha",
            enabled=len(self.selected_ids) == self.TEAM_SIZE,
        )
