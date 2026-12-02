# Componentes do Jogo

O Auto Magic organiza os combatentes pelo padrão de componentes: uma entidade reúne
peças independentes que cuidam de dados, comportamento e apresentação. Assim, heróis,
mago e inimigos compartilham a mesma estrutura, mas podem ter atributos e equipes
diferentes.

## Entidade e componentes

A `Entity` funciona como contêiner: identifica a unidade e mantém seus componentes.
No jogo, cada combatente compartilha os componentes de entidade abaixo; ataques
em área usam um componente adicional:

| Componente | Responsabilidade |
| --- | --- |
| `TargetingComponent` | Escolhe um adversário vivo conforme a preferência configurada (mais próximo, retaguarda ou menor proporção de vida) e controla o estado da unidade: andando, preparando o ataque, atacando ou morta. Quando há um alvo fora de alcance, indica a direção do movimento; quando não há alvo, usa a direção padrão. |
| `TransformComponent` | Guarda a posição e as dimensões da unidade, além dos limites usados para calcular distâncias e posicionamento. |
| `MovementComponent` | Desloca a unidade de acordo com sua velocidade e com a direção definida pelo componente de alvo. |
| `HealthComponent` | Controla a vida atual e máxima, aplica dano e identifica quando a unidade morre. Após aplicar dano, publica `dano_recebido` com atacante, alvo e quantidade efetiva; a morte também gera `entidade_morta`. |
| `CombatComponent` | Guarda dano, alcance e tempo de recarga. Determina quando a unidade está pronta para atacar, desde que tenha um alvo válido e esteja no alcance. |
| `AreaAttackComponent` | Configura o raio e a proporção de dano secundário de ataques em área; é usado pelo Mage. |
| `AnimationStateComponent` | Executa a FSM visual (`idle`, `move`, `attack`, `hurt`, `dead`), avança tempos por quadro, aplica regras de interrupção, emite o evento de combate do clip e controla o fade do corpo. |
| `SpriteComponent` | Renderiza a unidade e os indicadores de nome, vida, recarga, dano e feedback. Lê o quadro, a orientação e a opacidade de `AnimationStateComponent`; não decide dano nem transições da FSM. |

Os três aliados carregam os spritesheets e metadados próprios
(`duelist_min`, `hunter_min`, `mage_min`). Todos compartilham a lógica da FSM,
mas usam dimensões de célula, âncoras e eventos definidos em seus JSONs. Os sprites
são apresentados a 2×; a âncora mantém os pés no mesmo ponto do mundo, inclusive
ao espelhar. Inimigos continuam desenhados com formas e cores.

## Como os componentes trabalham juntos

1. O `TargetingComponent` localiza um adversário vivo e verifica a distância.
2. Se o alvo estiver fora do alcance, o componente de alvo define a direção; o
   `MovementComponent` atualiza a posição guardada no `TransformComponent`.
3. Ao chegar ao alcance, a unidade para e entra no estado de preparação. O
   `CombatComponent` avança a recarga e sinaliza quando o ataque está pronto.
4. A `BattleScene` coordena o ataque e informa o atacante ao aplicar dano. O
   `HealthComponent` do alvo atualiza a vida e publica `dano_recebido`; a morte,
   quando ocorre, publica também `entidade_morta`.
5. O `AnimationStateComponent` mapeia o estado de alvo para locomoção e recebe
   comandos de ataque/dano/morte. Regras compartilhadas controlam prioridade e
   interrupções; o `SpriteComponent` apenas desenha o quadro que a FSM seleciona.
6. No quadro de evento do ataque, a FSM entrega o alvo travado à `BattleScene`,
   que aplica o dano. Projéteis visuais do Hunter e efeitos de magia ainda estão
   adiados; por enquanto o efeito é resolvido diretamente no evento do clip.
7. Como observadora de `dano_recebido`, a `BattleScene` registra janelas de reação:
   o jogador pode clicar no aliado ferido para ativar Rally ou no inimigo atingido
   para ativar Critical. O evento registra o resultado do dano, mas não delega a
   alteração de vida ao observador.
8. `BuffDeFuria` observa `entidade_morta`. Cada aliado derrotado concede uma pilha
   multiplicativa de 25% aos aliados vivos, calculada a partir do dano-base para
   evitar deriva de arredondamento.

## Composição e coordenação

Heróis e inimigos compartilham os componentes de posição, vida, movimento, combate,
alvo e apresentação. Velocidade, vida,
dano, alcance, recarga, cores e equipe são definidos conforme cada unidade, sem
precisar criar um sistema de combate separado para cada tipo.

Essa organização em **controle** (alvos e estados), **física e regras** (posição,
movimento, vida e combate) e **gráfico** (apresentação) é apenas um agrupamento
explicativo: não corresponde a três componentes ou classes agregadoras no código.
A `BattleScene` coordena o ciclo da batalha e observa os eventos de dano para
registrar as reações. O `StageManager` observa mortes para verificar vitória,
derrota e progressão de salas. Cada componente mantém sua responsabilidade
específica; o EventBus comunica resultados sem fazer os componentes conhecerem
diretamente esses sistemas.

## Referências no código

- [`src/entity.py`](../../src/entity.py): entidade, componentes e estados das unidades.
- [`src/events.py`](../../src/events.py): EventBus e estrutura dos eventos observados.
- [`src/scenes/battle_scene.py`](../../src/scenes/battle_scene.py): criação dos aliados, atualização da batalha e aplicação do dano.
- [`src/stage_data.py`](../../src/stage_data.py): configuração e criação dos inimigos.
