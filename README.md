# Auto Magic

**Auto Magic** é um RPG de fantasia com combate automático, desenvolvido em Python
com Pygame-CE. O jogador conduz uma equipe de heróis por uma floresta ameaçada por
forças sombrias. A equipe luta sozinha; a estratégia está na escolha dos heróis e
nas intervenções pontuais durante o combate.

## A aventura

Na premissa planejada, uma força sombria corrompe as criaturas da Floresta Sombria
e avança em direção ao Santuário Oculto. A campanha implementada tem duas regiões
e quatro salas, com encontros progressivamente mais difíceis.

Como visão futura, o jogo poderá permitir que o jogador examine os inimigos e
organize a equipe antes de cada batalha. No MVP atual, a equipe é escolhida uma
única vez antes da campanha; durante o combate, os heróis selecionam alvos, avançam
até o alcance e lutam automaticamente.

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
  feedback visual para ataque e derrota. Ao receber dano, aliados e inimigos
  recebem um breve tint vermelho que desaparece sem interromper os clips ativos.
- Duelist, Hunter e Mage usam spritesheets e metadados próprios para definir
  quadros, tempos, interrupções e âncora. Uma FSM visual compartilhada dispara
  ataques nos eventos dos clips; os três sprites são exibidos em escala 2×.
  O ataque do Mage lança um orbe em arco no início do clip e mostra o impacto
  elétrico expansivo junto ao dano. O Hunter lança uma flecha em trajetória
  parabólica; o dano e a oportunidade de Critical surgem no impacto. Ao ativar
  Critical, o bônus de dano é aplicado imediatamente e uma flecha visual
  atravessa o alvo. Inimigos seguem usando formas coloridas.
- Os ataques dos aliados têm clips mais longos para melhorar a leitura visual:
  580 ms para Duelist e Mage, 620 ms para Hunter. Os quadros de movimento duram
  140 ms e os de idle 380 ms; a morte permanece visível por 1200 ms antes de um
  fade de 600 ms. Cooldowns e janelas de reação continuam iguais.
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
│   ├── Projectiles/
│   │   └── hunter_flecha.png
│   └── images/
│       ├── backgrounds/
│       └── Characters/
│           ├── duelist_min.json
│           ├── duelist_min.png
│           ├── hunter_min.json
│           ├── hunter_min.png
│           ├── mage_min.json
│           ├── mage_min.png
│           └── regras_animacao.json
├── docs/
│   ├── arquitetura/
│   │   ├── 01_diagrama_fluxo_jogo.puml
│   │   ├── 02_diagrama_game_loop.puml
│   │   ├── 03_diagrama_input_eventos.puml
│   │   ├── 04_diagrama_entidades_componentes.puml
│   │   ├── 05_diagrama_alcance_interacoes.puml
│   │   ├── 06_diagrama_maquinas_estado.puml
│   │   ├── 07_diagrama_fsm_animacao.puml
│   │   ├── 08_diagrama_observer_eventbus.puml
│   │   ├── 08b_diagrama_observer_eventbus_alternativo.puml
│   │   ├── 09_diagrama_update_batalha.puml
│   │   ├── diagrama_arquitetura.puml
│   │   └── diagrama_fluxo_eventos.puml
│   ├── componentes/
│   │   ├── Apresentacao_Componentes_Auto_Magic.pdf
│   │   └── Componentes.md
│   ├── sdd/
│   │   └── Auto_Magic_SDD.md
│   ├── entidades/
│   │   ├── Apresentacao_Entidades_Auto_Magic.pdf
│   │   └── Entidades.md
│   └── sgdd/
│       └── SGDD_Auto_Magic.md
├── tests/
│   ├── test_animation_data.py
│   ├── test_battle_pause.py
│   ├── test_character_catalog.py
│   ├── test_duelist_animations.py
│   ├── test_fury.py
│   ├── test_game_loop.py
│   ├── test_gameplay_reactions.py
│   ├── test_magic_effects.py
│   └── test_team_selection.py
└── src/
    ├── animation_data.py
    ├── characters.py
    ├── config.py
    ├── effects.py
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
- [01 — Fluxo geral do jogo](docs/arquitetura/01_diagrama_fluxo_jogo.puml): navegação entre cenas, campanha, pausa e resultados.
- [02 — Game Loop](docs/arquitetura/02_diagrama_game_loop.puml): ordem de input, passos fixos de simulação, renderização e encerramento.
- [03 — Input e eventos](docs/arquitetura/03_diagrama_input_eventos.puml): despacho de eventos da janela e tratamento por cena.
- [04 — Entidades e componentes](docs/arquitetura/04_diagrama_entidades_componentes.puml): entidade como contêiner e papéis dos componentes.
- [05 — Alcance e interações](docs/arquitetura/05_diagrama_alcance_interacoes.puml): alvo, distância, hit tests e efeitos especiais.
- [06 — Máquinas de estado](docs/arquitetura/06_diagrama_maquinas_estado.puml): estados da unidade e da progressão da campanha.
- [07 — FSM visual](docs/arquitetura/07_diagrama_fsm_animacao.puml): clips, eventos de ataque, morte e tint de dano.
- [08 — Observer e EventBus](docs/arquitetura/08_diagrama_observer_eventbus.puml): publicação e reação a dano, morte e Fúria.
- [08b — Observer e EventBus, alternativa didática](docs/arquitetura/08b_diagrama_observer_eventbus_alternativo.puml): visão simplificada em três grupos — emissor, barramento e observadores.
- [09 — Update da batalha](docs/arquitetura/09_diagrama_update_batalha.puml): ordem de atualização da simulação, ataques e efeitos por passo fixo.
- [Diagrama UML de classes](docs/arquitetura/diagrama_arquitetura.puml): visão estrutural de cenas, entidades, componentes e progressão.
- [Diagrama UML de eventos](docs/arquitetura/diagrama_fluxo_eventos.puml): sequência do dano, eventos Observer e reações manuais.
- [Entidades do jogo](docs/entidades/Entidades.md): perfis, comportamento e inimigos do MVP.
- [Apresentação das entidades](docs/entidades/Apresentacao_Entidades_Auto_Magic.pdf): material visual de apoio; consulte `Entidades.md` para o estado atual.
- [Apresentação dos componentes](docs/componentes/Apresentacao_Componentes_Auto_Magic.pdf): apresentação didática complementar; consulte `Componentes.md` para o estado atual.
- `src/stage_data.py`: configuração das fases, salas e inimigos.
- `src/characters.py`: perfis de combate e fábrica dos aliados.
- `src/entity.py`: entidades e componentes de vida, movimento, combate e apresentação.
- `src/animation_data.py`: leitura e validação dos dados de animação.
- `src/effects.py`: efeitos visuais do orbe mágico, do impacto elétrico e das flechas.
- `src/stage_manager.py`: progressão entre salas, fases e resultados.
- `src/events.py`: eventos do jogo e habilidade passiva de fúria.
- `src/scenes/`: menu, seleção de equipe e cena de batalha.
- `assets/images/`: imagens de personagens e cenários; os arquivos `*_min.json`
  descrevem as animações dos três aliados e `regras_animacao.json` compartilha
  prioridades, interrupções e fade.

## Estrutura de execução e arquitetura

- `Game` separa despacho de eventos de entrada, atualização de simulação e
  renderização. A lógica roda em passo fixo de 1/60 s, com até cinco passos de
  recuperação por quadro; a renderização é limitada a 60 FPS. Fechar a janela é
  tratado globalmente, enquanto cada lote de entrada pertence à cena ativa no
  início do despacho.
- Cada cena implementa `handle_event`, `update`, `draw` e `cleanup`. Entrada muda
  intenções, `update` avança a simulação e `draw` apenas apresenta o estado atual.
  `cleanup` encerra inscrições e recursos antes da troca de cena ou do shutdown.
- As interações espaciais não usam um sistema geral de colisão: o combate mede
  alcance horizontal entre unidades, ataques em área comparam centros e cliques
  usam hit tests retangulares. Projéteis têm trajetórias e impactos programados,
  sem colisão com obstáculos.
- As unidades usam composição de componentes (Entity-Component), adequada à escala
  atual do jogo, sem impor uma ECS data-oriented com armazenamento em arrays ou
  scheduler geral. `Entity` coordena ciclo de vida de componentes; componentes
  guardam responsabilidades de transformação, vida, movimento, combate, alvo e
  apresentação.
- Estados de combate (`EntityState`), progressão (`StageState`) e animação
  (`AnimationState`) são distintos e tipados. A FSM visual é orientada pelos JSONs
  dos personagens e por regras compartilhadas; a FSM de campanha controla combate,
  transição, vitória e derrota.
- Cada campanha cria um `EventBus` próprio, compartilhado pelas entidades e pelos
  observadores daquele combate. Não há singleton global. `BuffDeFuria` aplica a
  regra de dano e publica o resultado; a cena converte o evento em feedback visual.
  Observadores são desinscritos no `cleanup`.

O jogo é local e para um jogador; multiplayer, contas, ranking online e publicação
em redes sociais estão fora do escopo atual.
