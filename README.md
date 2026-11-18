# Auto Magic

**Auto Magic** é um RPG de fantasia com combate automático, desenvolvido em Python
com Pygame-CE. O jogador conduz uma equipe de heróis por uma floresta ameaçada por
forças sombrias. A equipe luta sozinha; a estratégia está em escolher os heróis e
prepará-los para cada encontro.

## A aventura

Uma força sombria corrompe as criaturas da Floresta Sombria e avança em direção ao
Santuário Oculto. Um guerreiro e um mago partem para investigar a ameaça e enfrentar
o Lorde Bruxo. A campanha planejada é curta: duas regiões e quatro salas, com
encontros progressivamente mais difíceis.

Antes de cada batalha, a visão do jogo é permitir que o jogador examine os inimigos
e organize sua equipe. Quando o combate começa, os heróis escolhem alvos, avançam
até o alcance de ataque e lutam automaticamente. O jogador acompanha a vida, a
recarga e os estados dos combatentes, e ajusta a formação antes do próximo encontro.

O elenco poderá crescer com classes de estilos diferentes — como Duelist, Hunter e
Mage — para formar equipes pequenas de dois ou três personagens. O MVP atual usa
Duelist e Mage fixos, sem seleção de elenco ou tela de preparação.

## Estado atual do MVP

- Menu principal com os botões **Jogar** e **Sair**.
- Combate automático entre Duelist e Mage, fixos, e os inimigos de cada sala.
- Inimigos corpo a corpo e de longo alcance podem priorizar a linha de frente, a
  retaguarda ou o aliado com menor proporção de vida.
- Rally: após um aliado receber dano, clique nele em até um segundo para recuperar
  50% do dano recente, sem exceder a vida máxima. Um contorno verde neon indica
  quando o clique pode recuperar vida.
- Critical: após um aliado atingir um inimigo, clique nesse inimigo em até um
  segundo para aplicar um bônus de dano de 25%. Há uma recarga global de cinco
  segundos entre Criticals.
- Indicadores de vida, dano, recarga e estado, além de números flutuantes de dano e
  feedback visual para ataque, dano e derrota.
- O Duelist usa o sprite `PC - Duelist.png`, com animações de parado, caminhada,
  ataque, dano e morte. O Mage usa um quadro de `PC - Mage.png`; os inimigos ainda
  usam formas coloridas. Hunter tem perfil e asset cadastrados, mas ainda não
  participa das batalhas.
- O ataque do Mage causa 12 de dano ao alvo principal e 6 aos inimigos a até
  135 px dele; somente o alvo principal pode receber Critical.
- Cada sala tem três inimigos, combinando combatentes corpo a corpo e de longo
  alcance.
- Duas fases com duas salas cada: Floresta Sombria e Santuário Oculto.
- A vida dos aliados persiste entre as salas; quando um aliado cai, os sobreviventes
  recebem um aumento de 25% no dano.
- Transição de dois segundos entre salas; vitória ou derrota retorna ao menu após
  três segundos.
- `Esc` durante a batalha retorna imediatamente ao menu.

O MVP ainda não tem seleção de heróis, preparação tática, pausa, revanche por botão,
pontuação, salvamento, áudio ou sprites para os inimigos. A história, a
preparação de equipe e as melhorias visuais e sonoras fazem parte da direção
planejada, não do fluxo jogável atual.

## Fases e encontros

| Região | Sala | Inimigos |
| --- | --- | --- |
| Floresta Sombria | Entrada da Floresta | Goblin Soldado, Goblin Curandeiro e Goblin Batedor |
| Floresta Sombria | Clareira dos Guardiões | Guarda Corrompido, Invocador Noturno e Cão Corrompido |
| Santuário Oculto | Ponte das Brumas | Cavaleiro Negro, Feiticeiro Sombrio e Sentinela das Brumas |
| Santuário Oculto | Câmara do Lorde Bruxo | Golem Protetor, Lorde Bruxo e Acólito do Lorde |

Os inimigos usam arquétipos de combate corpo a corpo ou à distância e podem escolher
alvos por proximidade, retaguarda ou vulnerabilidade. O Goblin Curandeiro não cura,
e o Lorde Bruxo ainda não possui uma mecânica exclusiva de chefe; ambos atacam
segundo os parâmetros de suas classes.

## Executar

Requer Python 3.10 ou superior e apenas uma dependência externa: o
[Pygame-CE](https://pypi.org/project/pygame-ce/). O pacote se instala como
`pygame-ce`, mas é importado no código como `pygame`.

É recomendado usar um ambiente virtual para manter a instalação isolada:

```bash
python -m venv .venv
```

Ative o ambiente (`.venv\Scripts\activate` no Windows ou
`source .venv/bin/activate` no Linux/macOS), instale o Pygame-CE e inicie o jogo:

```bash
python -m pip install pygame-ce
python main.py
```

Para executar os testes:

```bash
python -m unittest discover -s tests -v
```

## Estrutura do projeto

```text
.
├── main.py
├── pyproject.toml
├── assets/
│   └── images/
│       └── Characters/
│           └── PC - Duelist.png
├── docs/
│   ├── componentes/
│   │   └── Componentes.md
│   ├── sdd/
│   │   └── Auto_Magic_SDD.md
│   ├── arquitetura/
│   │   ├── diagrama_arquitetura.puml
│   │   └── diagrama_fluxo_eventos.puml
│   ├── entidades/
│   │   ├── Apresentacao_Entidades_Auto_Magic.pdf
│   │   └── Entidades.md
│   └── sgdd/
│       └── SGDD_Auto_Magic.md
└── src/
    ├── characters.py
    ├── config.py
    ├── entity.py
    ├── events.py
    ├── game.py
    ├── stage_data.py
    ├── stage_manager.py
    └── scenes/
        ├── base_scene.py
        ├── menu_scene.py
        └── battle_scene.py
```

- [SGDD — Auto Magic](docs/sgdd/SGDD_Auto_Magic.md): visão e fluxo planejado do jogo.
- [SDD — Auto Magic](docs/sdd/Auto_Magic_SDD.md): especificação incremental de seleção de equipe e evolução tática.
- [Componentes do jogo](docs/componentes/Componentes.md): responsabilidades dos componentes e sua interação no combate.
- [Diagrama UML de classes](docs/arquitetura/diagrama_arquitetura.puml): estrutura do jogo, cenas, entidades, componentes e progressão.
- [Diagrama UML de eventos](docs/arquitetura/diagrama_fluxo_eventos.puml): sequência do dano, eventos Observer e reações manuais.
- [Entidades do jogo](docs/entidades/Entidades.md): perfis, comportamento e inimigos do MVP.
- [Apresentação das entidades](docs/entidades/Apresentacao_Entidades_Auto_Magic.pdf): visão visual dos combatentes e de seu ciclo de comportamento.
- `src/stage_data.py`: configuração das fases, salas e inimigos.
- `src/characters.py`: perfis de combate e fábrica dos aliados.
- `src/entity.py`: entidades e componentes de vida, movimento, combate e apresentação.
- `src/stage_manager.py`: progressão entre salas, fases e resultados.
- `src/events.py`: eventos do jogo e habilidade passiva de fúria.
- `src/scenes/`: menu e cena de batalha.
- `assets/images/`: imagens de personagens e cenários; `PC - Duelist.png` anima o
  guerreiro na arena.

O loop principal usa atualizações de lógica em passo fixo de 1/60 segundo e limita
a renderização a 60 FPS. O jogo é local e para um jogador; multiplayer, contas,
ranking online e publicação em redes sociais estão fora do escopo atual.
