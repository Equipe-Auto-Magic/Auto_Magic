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

O jogador escolhe dois personagens distintos entre Duelist, Hunter e Mage antes
da campanha. A equipe permanece fixa durante as quatro salas e conserva a vida
entre encontros. Não há uma tela de preparação tática após a seleção.

## Estado atual do MVP

- Menu principal com os botões **Jogar** e **Sair**.
- Seleção de equipe entre Duelist, Hunter e Mage; o jogador escolhe dois antes
  da campanha.
- Combate automático com a equipe escolhida e os inimigos de cada sala.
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
- Duelist, Hunter e Mage usam spritesheets e metadados próprios para definir
  quadros, tempos, interrupções e âncora. Uma FSM visual compartilhada dispara
  ataques nos eventos dos clips; os três sprites são exibidos em escala 2×.
  Projétil do Hunter e efeitos de magia ainda estão pendentes; inimigos seguem
  usando formas coloridas.
- O ataque do Mage causa 12 de dano ao alvo principal e 6 aos inimigos a até
  135 px dele; somente o alvo principal pode receber Critical.
- Cada sala tem três inimigos, combinando combatentes corpo a corpo e de longo
  alcance.
- Duas fases com duas salas cada: Floresta Sombria e Santuário Oculto.
- A vida e as pilhas de Fúria persistem entre salas. Cada aliado derrotado concede
  aos sobreviventes uma pilha multiplicativa de 25% sobre o dano-base; com equipes
  de dois, no máximo uma pilha pode beneficiar o sobrevivente.
- Transição de dois segundos entre salas; vitória ou derrota retorna ao menu após
  três segundos.
- `Esc` durante a batalha abre a pausa. O combate e seus temporizadores ficam
  congelados; é possível retomar ou iniciar a saída para o menu, que exige
  confirmação e encerra a campanha atual.

O MVP ainda não tem preparação tática, revanche por botão,
pontuação, salvamento, áudio ou sprites para os inimigos. A história, as táticas
de posicionamento e as melhorias visuais e sonoras fazem parte da direção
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
│           ├── duelist_min.json
│           ├── duelist_min.png
│           ├── PC - Hunter.png
│           └── PC - Mage.png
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
        ├── team_selection_scene.py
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
- `src/scenes/`: menu, seleção de equipe e cena de batalha.
- `assets/images/`: imagens de personagens e cenários; os arquivos `*_min.json`
  descrevem as animações dos três aliados e `regras_animacao.json` compartilha
  prioridades, interrupções e fade.

O loop principal usa atualizações de lógica em passo fixo de 1/60 segundo e limita
a renderização a 60 FPS. O jogo é local e para um jogador; multiplayer, contas,
ranking online e publicação em redes sociais estão fora do escopo atual.
