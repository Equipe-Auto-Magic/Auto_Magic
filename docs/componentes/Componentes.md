# Componentes do Jogo

O Auto Magic organiza os combatentes pelo padrão de componentes: uma entidade reúne
peças independentes que cuidam de dados, comportamento e apresentação. Assim, heróis,
mago e inimigos compartilham a mesma estrutura, mas podem ter atributos e equipes
diferentes.

O PDF de apresentação é um material didático complementar e representa um snapshot
anterior da arquitetura. Este documento descreve o estado atual do código.

## Entidade e componentes

A `Entity` funciona como contêiner: identifica a unidade e mantém seus componentes.
Os componentes são adicionados conforme a função da unidade:

| Componente | Responsabilidade |
| --- | --- |
| `TargetingComponent` | Escolhe um adversário vivo conforme a preferência configurada (mais próximo, retaguarda ou menor proporção de vida) e controla o estado da unidade: andando, preparando o ataque, atacando ou morta. Quando há um alvo fora de alcance, indica a direção do movimento; quando não há alvo, usa a direção padrão. |
| `TransformComponent` | Guarda a posição e as dimensões da unidade, além de um retângulo usado para medir distância, posicionamento e detectar cliques sobre a unidade. Não resolve colisões entre corpos. |
| `MovementComponent` | Desloca a unidade de acordo com sua velocidade e com a direção definida pelo componente de alvo. |
| `HealthComponent` | Controla a vida atual e máxima, aplica dano e identifica quando a unidade morre. Após aplicar dano, publica `dano_recebido` com atacante, alvo e quantidade efetiva; a morte também gera `entidade_morta`. |
| `CombatComponent` | Guarda dano, alcance e tempo de recarga. Determina quando a unidade está pronta para atacar, desde que tenha um alvo válido e esteja no alcance. |
| `AreaAttackComponent` | Configura o raio e a proporção de dano secundário de ataques em área; é usado pelo Mage. |
| `AnimationStateComponent` | Executa a FSM visual (`idle`, `move`, `attack`, `dead`), avança tempos por quadro, aplica regras de interrupção, emite o evento de combate do clip e controla o fade do corpo. |
| `SpriteComponent` | Renderiza a unidade e os indicadores de nome, vida, recarga, dano e feedback. Lê o quadro, a orientação e a opacidade de `AnimationStateComponent`; aplica tint vermelho temporário ao receber dano sem alterar o clip ativo. |

Os três aliados carregam os spritesheets e metadados próprios
(`duelist_min`, `hunter_min`, `mage_min`). Todos compartilham a lógica da FSM,
mas usam dimensões de célula, âncoras e eventos definidos em seus JSONs. Os sprites
são apresentados a 2×; a âncora mantém os pés no mesmo ponto do mundo, inclusive
ao espelhar. Na composição atual, todos os combatentes têm componentes de posição,
vida, movimento, combate, seleção de alvo e sprite; os aliados também têm
`AnimationStateComponent`, e o Mage tem `AreaAttackComponent`. Inimigos continuam
desenhados com formas e cores e não usam a FSM visual dos aliados.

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
   comandos de ataque/morte. Regras compartilhadas controlam prioridade e
   interrupções; dano recebido produz tint visual sem transição na FSM.
6. No quadro de evento do ataque, a FSM entrega o alvo travado à `BattleScene`,
   que aplica o dano. Duelist e Mage resolvem o ataque nesse evento; o Mage inicia
   o orbe no começo do clip e sincroniza o impacto elétrico ao evento. O evento
   `disparo` do Hunter cria um projétil parabólico; a `BattleScene` aplica o dano
   quando a flecha chega ao alvo. Um Critical válido cria uma flecha penetrante
   visual sem alterar o dano bônus imediato.
7. As entidades da campanha compartilham um `EventBus` de escopo local, injetado
   na criação; entidades isoladas recebem seu próprio barramento. Como observadora
   de `dano_recebido`, a `BattleScene` registra janelas de reação:
   o jogador pode clicar no aliado ferido para ativar Rally ou no inimigo atingido
   para ativar Critical. O evento registra o resultado do dano, mas não delega a
   alteração de vida ao observador.
8. `BuffDeFuria` observa `entidade_morta` e aplica apenas a regra de combate.
   Publica `furia_aplicada`; a `BattleScene` converte esse resultado em texto
   flutuante. A regra não conhece a cena nem a interface.

## Alcance e interação espacial

O combate não usa um sistema geral de colisão ou resolução física. O
`TargetingComponent` mede a distância horizontal borda a borda entre as unidades
e compara o resultado com o alcance do `CombatComponent`. Ataques em área usam
distância entre os centros dos alvos. Cliques de Rally e Critical usam
`pygame.Rect.collidepoint` para identificar a unidade sob o cursor. Projéteis
seguem uma trajetória visual e têm um instante de impacto calculado; não colidem
com obstáculos nem com outros corpos.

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
específica; o barramento local comunica resultados sem fazer os componentes
conhecerem diretamente esses sistemas. A cena desinscreve seus observadores e
o gerenciador ao executar `cleanup`.

O `EventBus` entrega notificações síncronas aos observadores inscritos, usando um
snapshot da lista durante a entrega para tolerar inscrições ou remoções feitas por
um callback. A regra de Fúria publica um resultado de domínio (`FuryStackApplied`);
a cena decide como apresentá-lo. Isso evita que a regra de combate dependa de
`BattleScene` ou de elementos gráficos.

## Referências no código

- [`src/entity.py`](../../src/entity.py): entidade, componentes e estados das unidades.
- [`src/events.py`](../../src/events.py): EventBus e estrutura dos eventos observados.
- [`src/scenes/battle_scene.py`](../../src/scenes/battle_scene.py): criação dos aliados, atualização da batalha e aplicação do dano.
- [`src/stage_data.py`](../../src/stage_data.py): configuração e criação dos inimigos.
