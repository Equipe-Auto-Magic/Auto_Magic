import pygame
from src import config
from src.scenes.menu_scene import MenuScene


class Game:
    """
    Classe Principal do Jogo.
    Inicializa o Pygame, gerencia fontes, controla a taxa de quadros (60 FPS),
    executa o loop principal de eventos e gerencia a máquina de estados de cenas.
    """
    MAX_CATCH_UP_STEPS_PER_FRAME = 5

    def __init__(self):
        pygame.init()
        pygame.font.init()

        # Configuração da Janela
        self.window = pygame.Window(
            config.WINDOW_TITLE,
            size=(config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        )
        self.screen = self.window.get_surface()

        # Relógio para controle de FPS (60 FPS)
        self.clock = pygame.time.Clock()
        self.is_running = True

        # Carregamento de Fontes de Sistema de Alta Qualidade
        font_names = ["Segoe UI", "Arial", "Helvetica", "sans-serif"]
        self.font_title = pygame.font.SysFont(font_names, 48, bold=True)
        self.font_large = pygame.font.SysFont(font_names, 32, bold=True)
        self.font_bold = pygame.font.SysFont(font_names, 22, bold=True)
        self.font_medium = pygame.font.SysFont(font_names, 20)
        self.font_small = pygame.font.SysFont(font_names, 14, bold=True)

        # Cena Inicial: Menu Principal
        self.current_scene = MenuScene(self)

    def change_scene(self, new_scene):
        """Altera a cena atual do jogo."""
        self.current_scene.cleanup()
        self.current_scene = new_scene

    def _dispatch_events(self) -> bool:
        """Encaminha o lote de entrada apenas à cena ativa no início do lote."""
        scene_at_dispatch_start = self.current_scene
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.is_running = False
                break
            if self.current_scene is scene_at_dispatch_start:
                scene_at_dispatch_start.handle_event(event)
        return self.is_running

    def _update_fixed_step(self, dt: float) -> None:
        """Executa um passo de simulação na cena atualmente ativa."""
        self.current_scene.update(dt)

    def _render_frame(self) -> None:
        """Desenha a cena atual e apresenta o quadro."""
        self.current_scene.draw(self.screen)
        self.window.flip()

    def run(self):
        """Loop principal com atualização de lógica em passo fixo de 60 FPS."""
        fixed_dt = 1.0 / config.FPS
        lag = 0.0

        try:
            while self.is_running:
                # Mede o tempo real decorrido e limita a renderização a 60 FPS.
                elapsed = self.clock.tick(config.FPS) / 1000.0
                lag += elapsed

                if not self._dispatch_events():
                    break

                # Limita catch-up e descarta passos vencidos para evitar recuperação
                # sem fim após uma pausa longa do sistema.
                update_steps = 0
                while (
                    lag >= fixed_dt
                    and update_steps < self.MAX_CATCH_UP_STEPS_PER_FRAME
                ):
                    self._update_fixed_step(fixed_dt)
                    lag -= fixed_dt
                    update_steps += 1

                if lag >= fixed_dt:
                    lag %= fixed_dt

                self._render_frame()
        finally:
            try:
                self.current_scene.cleanup()
            finally:
                try:
                    self.window.destroy()
                finally:
                    pygame.quit()
