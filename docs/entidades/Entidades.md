# Entidades do Jogo

O PDF de apresentação é um material visual de apoio; este documento e o README
descrevem o estado atual do jogo.

## Estrutura

Cada combatente é uma `Entity`, um contêiner composto por componentes de posição,
vida, movimento, combate, seleção de alvo e apresentação. Duelist, Mage e inimigos
compartilham essa estrutura; seus atributos e sua equipe definem suas diferenças.
As responsabilidades dos componentes estão descritas em
[Componentes](../componentes/Componentes.md).

## Aliados

Os perfis de aliados são definidos em [`src/characters.py`](../../src/characters.py)
e instanciados pelos componentes de entidade. Duelist, Hunter e Mage têm atributos,
comportamentos e sprites associados. Antes da campanha, o jogador escolhe dois
personagens distintos; a composição escolhida e a vida dos membros são mantidas
entre as salas.

| Personagem | Papel e comportamento | Perfil configurado |
| --- | --- | --- |
| **Duelist** | Linha de frente corpo a corpo; avança até o inimigo vivo mais próximo. | 240 HP, 18 de dano, velocidade 120 px/s, alcance 45 px e recarga de 1,5 s. |
| **Hunter** | Atacante rápido à distância, com ataque de alvo único. | 120 HP, 9 de dano, velocidade 110 px/s, alcance 300 px e recarga de 1 s. |
| **Mage** | Conjurador de dano em área; busca o alvo principal dentro do alcance e usa o sprite correspondente. | 80 HP, 12 de dano, velocidade 90 px/s, alcance 350 px e recarga de 2 s. |

Os três aliados usam os clips `idle`, `move`, `attack` e `dead` definidos
em JSONs próprios, com dimensões e âncoras específicas. A FSM compartilhada aplica
os tempos de cada quadro, interrupções e eventos do ataque; os sprites são
renderizados a 2× e mantêm os pés ancorados ao virar. Movimento usa quadros de
140 ms e idle de 380 ms. Ao receber dano, o sprite recebe um tint vermelho
temporário sem trocar o clip, inclusive durante um ataque. A morte permanece
visível por 1200 ms e desaparece em um fade de 600 ms. Os ataques duram
580 ms (Duelist e Mage) ou
620 ms (Hunter); isso não altera as recargas configuradas.

O Hunter dispara uma flecha em arco no evento `disparo`; ela acompanha a posição
do alvo durante o voo e causa dano ao atingi-lo. O impacto gera a oportunidade de
Critical. Ao ativá-lo, o bônus é aplicado imediatamente e uma flecha visual
atravessa o alvo. O Mage lança um orbe no início do ataque e sincroniza o impacto
elétrico e o dano ao evento do clip.

O Mage causa 12 de dano ao alvo principal e 6 aos outros inimigos vivos cujos
centros estejam a até 135 px do centro do alvo principal. Aliados e inimigos fora
da área não recebem dano. Apenas o alvo principal pode gerar uma oportunidade de
Critical ou receber o bônus. O Mage pode avançar até o alvo se ele estiver além
do alcance; não há uma regra para mantê-lo sempre na retaguarda.

## Inimigos

Os inimigos são criados no início de cada sala a partir das configurações de fase.
Cada um usa o perfil de combate `Warrior` (corpo a corpo) ou `Mage` (à distância),
com atributos definidos para o encontro.

| Fase e sala | Inimigos |
| --- | --- |
| Floresta Sombria — Entrada da Floresta | Goblin Soldado (`Warrior`), Goblin Curandeiro (`Mage`), Goblin Batedor (`Warrior`) |
| Floresta Sombria — Clareira dos Guardiões | Guarda Corrompido (`Warrior`), Invocador Noturno (`Mage`), Cão Corrompido (`Warrior`) |
| Santuário Oculto — Ponte das Brumas | Cavaleiro Negro (`Warrior`), Feiticeiro Sombrio (`Mage`), Sentinela das Brumas (`Mage`) |
| Santuário Oculto — Câmara do Lorde Bruxo | Golem Protetor (`Warrior`), Lorde Bruxo (`Mage`), Acólito do Lorde (`Mage`) |

Cada sala combina inimigos corpo a corpo e à distância. As configurações também
definem prioridades de alvo: linha de frente (alvo mais próximo), retaguarda (alvo
mais distante) ou vulnerável (menor proporção de vida). Os nomes indicam identidade,
mas não acrescentam habilidades próprias: o Goblin Curandeiro não cura e o Lorde
Bruxo ainda não tem mecânicas exclusivas de chefe.

## Ciclo e interação

Durante a batalha, os aliados selecionam o adversário vivo mais próximo. Os
inimigos podem selecionar o mais próximo, o mais distante ou o aliado com menor
proporção de vida. Fora do alcance, a unidade se move em direção ao alvo; ao
alcançá-lo, para e prepara o ataque enquanto a recarga avança. Quando está pronta,
a `BattleScene` resolve o ataque no evento definido pelo clip ou, para a flecha,
no impacto do projétil. A unidade pode passar pelos estados **andando**,
**preparando**, **atacando** e **morto**.

Após um inimigo atingir um aliado, o jogador tem 1 segundo para clicar no aliado
ferido e recuperar 50% do dano recente recebido. O Rally não ultrapassa a vida
máxima, não revive aliados e destaca visualmente o aliado com recuperação disponível.
Após um aliado atingir um inimigo, o jogador tem 1 segundo para clicar nesse inimigo
e ativar um Critical, adicionando 25% do dano do golpe recente. A ação tem recarga
global de 5 segundos e destaca os inimigos com uma janela ativa.

O `StageManager` monta cada sala e configura as equipes oponentes; a `BattleScene`
atualiza e desenha as entidades e coordena os ataques. Cada morte aliada concede
uma pilha de Fúria a cada aliado vivo. As pilhas são multiplicativas e calculadas
a partir do dano-base (`int(dano_base * 1.25 ** pilhas)`), com arredondamento para
baixo; a mesma morte só conta uma vez. Como a equipe tem dois membros, no máximo
uma pilha pode beneficiar o sobrevivente antes do fim da campanha. As pilhas e o
dano resultante persistem entre salas e reiniciam em uma nova campanha.

## Observação sobre as classes

Os perfis de aliados são montados como `Entity` com os componentes
correspondentes; `AreaAttackComponent` configura o dano secundário do Mage. As
classes `Warrior` e `Mage` também existem em `src/entity.py`, mas a configuração
`Warrior`/`Mage` dos inimigos continua definindo seus valores padrão de velocidade
e alcance.

## Referências

- [Apresentação das entidades](./Apresentacao_Entidades_Auto_Magic.pdf)
- [Componentes](../componentes/Componentes.md)
- [`src/characters.py`](../../src/characters.py): catálogo de perfis e fábrica de aliados.
- [`src/entity.py`](../../src/entity.py): entidade, componentes e estados.
- [`src/stage_data.py`](../../src/stage_data.py): inimigos, atributos e salas.
- [`src/stage_manager.py`](../../src/stage_manager.py): criação das equipes e progressão.
- [`src/scenes/battle_scene.py`](../../src/scenes/battle_scene.py): aliados e resolução do combate.
