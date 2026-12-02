from abc import ABC, abstractmethod
from pathlib import Path

import pygame

from src import config


class BaseScene(ABC):
    """
    Classe base abstrata para todas as cenas do jogo.
    Define a interface padrão para gerenciamento de eventos, atualização lógica e renderização.
    """
    def __init__(self, game):
        self.game = game
        self.background = self._load_background()

    def cleanup(self) -> None:
        """Libera recursos e inscrições de eventos ao deixar a cena."""

    def _load_background(self, path=None):
        """Carrega e ajusta a imagem de fundo da cena."""
        try:
            bg_target = path if path is not None else config.IMG_BG_PATH
            bg_path = Path(bg_target)
            if not bg_path.is_absolute():
                bg_path = config.PROJECT_ROOT / bg_path

            image = pygame.image.load(str(bg_path)).convert()
            return pygame.transform.smoothscale(image, (config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        except Exception as exc:
            print(f"[SCENE] Não foi possível carregar o fundo: {exc}")
            return None

    def set_background(self, path: str):
        """Permite alterar dinamicamente o fundo da cena."""
        new_bg = self._load_background(path)
        if new_bg is not None:
            self.background = new_bg

    def draw_background(self, surface: pygame.Surface):
        """Desenha o fundo da cena ou um fallback de cor."""
        if self.background is not None:
            surface.blit(self.background, (0, 0))
        else:
            surface.fill(config.COLOR_BG_DARK)

    @abstractmethod
    def handle_event(self, event: pygame.event.Event):
        """Traduz eventos de entrada em ações da cena."""

    @abstractmethod
    def update(self, dt: float):
        """Atualiza a simulação usando o passo fixo fornecido pelo Game."""

    @abstractmethod
    def draw(self, surface: pygame.Surface):
        """Renderiza o estado atual sem avançar a simulação."""
