"""
Configurações globais e constantes do jogo Auto-Magic.
"""

from pathlib import Path

# Configurações da Janela
SCREEN_WIDTH = 1080
SCREEN_HEIGHT = 720
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "assets"
BACKGROUND_DIR = ASSETS_DIR / "images" / "backgrounds"
IMG_BG_PATH = str(BACKGROUND_DIR / "bg-flore.jpg")
BACKGROUND_IMAGES = [
    str(BACKGROUND_DIR / "bg-flore.jpg"),
    str(BACKGROUND_DIR / "bg-floresta-magica.png"),
    str(BACKGROUND_DIR / "bg-floresta-outono.png"),
]
CHARACTER_DIR = ASSETS_DIR / "images" / "Characters"
DUELIST_SPRITE_PATH = CHARACTER_DIR / "PC - Duelist.png"
HUNTER_SPRITE_PATH = CHARACTER_DIR / "PC - Hunter.png"
MAGE_SPRITE_PATH = CHARACTER_DIR / "PC - Mage.png"
DUELIST_SPRITE_FACES_RIGHT = False
DUELIST_FRAME_SIZE = (50, 48)
DUELIST_ANIMATIONS = {
    "hurt": [21],
}
DUELIST_ANIMATION_RECTS = {
    "idle": [(141, 156, 40, 46), (183, 156, 38, 46)],
    "attack": [
        (205, 0, 40, 57),
        (148, 0, 54, 57),
        (101, 0, 34, 57),
        (63, 0, 36, 57),
        (0, 0, 56, 57),
    ],
    "walk": [
        (110, 156, 30, 45),
        (70, 156, 37, 45),
        (37, 156, 31, 45),
        (0, 156, 35, 45),
    ],
    "death": [
        (164, 64, 38, 41),
        (157, 123, 46, 30),
    ],
}
DUELIST_ANIMATION_FPS = 10
HUNTER_ANIMATION_RECTS = {
    "idle": [(10, 48, 43, 47)],
}
MAGE_ANIMATION_RECTS = {
    "idle": [(102, 84, 43, 46)],
}
WINDOW_TITLE = "Auto-Magic: Auto Battler RPG (MVP)"
FPS = 60
STAGE_TRANSITION_DELAY = 2.0        # Segundos de transição entre salas
GROUND_Y = 500                      # Posição vertical do chão dos personagens (ajustado +20px)

# Paleta de Cores (Estilo Dark / Cyber Fantasy)
COLOR_BG_DARK = (15, 18, 28)
COLOR_BG_CARD = (25, 32, 48)
COLOR_BG_ARENA = (20, 26, 38)
COLOR_PANEL_BORDER = (45, 58, 85)

# Cores dos Personagens
COLOR_HERO = (45, 156, 219)        # Azul Ciano Vibrante
COLOR_HERO_SHADOW = (20, 80, 130)
COLOR_ENEMY = (235, 87, 87)        # Vermelho Carmesim
COLOR_ENEMY_SHADOW = (130, 30, 30)
COLOR_MAGE = (150, 120, 25)         # Amarelo Dourado
COLOR_MAGE_SHADOW = (150, 120, 0)

# Cores da Máquina de Estados (Feedback Visual)
COLOR_STATE_WALK_ALLY = (45, 156, 219)     # Azul (Aliados em movimento)
COLOR_STATE_WALK_ENEMY = (242, 153, 74)    # Laranja (Inimigos em movimento)
COLOR_STATE_PREPARING = (241, 196, 15)     # Amarelo (Carregando golpe/cooldown no range)
COLOR_STATE_ATTACKING = (235, 87, 87)      # Vermelho (Instante do ataque / dano)
COLOR_STATE_ATTACK_FLASH = (255, 255, 255) # Flash branco no ataque
COLOR_STATE_DEAD = (128, 128, 128)         # Cinza (Fora de combate)
COLOR_RALLY_NEON = (57, 255, 20)

# Cores da Interface e Barras de HP
COLOR_HP_HIGH = (46, 204, 113)     # Verde
COLOR_HP_MEDIUM = (241, 196, 15)   # Amarelo
COLOR_HP_LOW = (231, 76, 60)       # Vermelho
COLOR_HP_BG = (35, 42, 58)
COLOR_HP_BORDER = (60, 70, 95)

# Cores de Texto e UI
COLOR_TEXT_PRIMARY = (245, 247, 250)
COLOR_TEXT_SECONDARY = (160, 175, 200)
COLOR_TEXT_GOLD = (255, 215, 0)
COLOR_TEXT_MUTED = (100, 115, 140)

# Cores de Botões
COLOR_BUTTON_IDLE = (35, 45, 68)
COLOR_BUTTON_HOVER = (55, 75, 115)
COLOR_BUTTON_TEXT = (245, 247, 250)
COLOR_BUTTON_BORDER = (75, 100, 150)
COLOR_BUTTON_BORDER_HOVER = (100, 140, 210)

# Configurações de Gameplay
ATTACK_COOLDOWN_DEFAULT = 1.5      # Segundos entre cada ataque
RESULT_SCREEN_DELAY = 3.0          # Segundos para retornar ao menu após o fim da batalha
RALLY_WINDOW_SECONDS = 1.0         # Tempo para clicar no aliado após receber um golpe
RALLY_RECOVERY_RATIO = 0.5         # Fração do dano recente recuperada no Rally
CRITICAL_WINDOW_SECONDS = 1.0      # Tempo para reagir após um ataque aliado
CRITICAL_DAMAGE_MULTIPLIER = 1.25
CRITICAL_COOLDOWN_SECONDS = 5.0    # Recarga global entre acertos críticos

# Configurações de Movimentação e Alcance
# Guerreiro
WARRIOR_SPEED = 120                # Velocidade do Guerreiro (pixels por segundo)
WARRIOR_ATTACK_RANGE = 45         # Distância melee para iniciar ataque (pixels)
# Mago
MAGE_SPEED = 90
MAGE_ATTACK_RANGE = 350