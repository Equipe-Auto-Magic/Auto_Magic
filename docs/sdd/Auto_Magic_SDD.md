# SDD — Auto Magic

**Metodologia:** Spec-Driven Development (desenvolvimento orientado a
especificações)  
**Status:** Fases 1 e 2 implementadas; Fase 3 pendente
**Escopo:** Catálogo de combatentes, seleção de equipe e evolução tática

Este documento organiza as mudanças por dependência. Implemente uma fase por vez:
confirme seu escopo, cumpra seus critérios de aceitação e só então avance. As
decisões registradas abaixo são acordadas; propostas futuras devem ser marcadas
como tal e aprovadas antes de orientar código.

## Como pedir uma implementação à IA

Para iniciar qualquer fase, basta enviar:

> Leia o SDD e implemente somente a Fase N.

Substitua `N` pelo número da fase descrita na seção 4. Essa instrução autoriza a
IA a editar o código e os testes necessários para aquela fase. Ela deve:

1. Ler este SDD e inspecionar o código, os testes e as alterações existentes no
   repositório antes de editar.
2. Conferir se as fases anteriores das quais a solicitada depende já estão
   implementadas. Se faltar uma dependência, parar e explicar o bloqueio; não
   implementar outra fase sem autorização.
3. Executar somente o escopo da fase solicitada e as mudanças diretamente
   necessárias para integrá-la. Não antecipar fases futuras nem fazer refactors
   não relacionados.
4. Seguir as decisões aprovadas neste documento sem pedir que sejam repetidas.
   Decisões em aberto só bloqueiam uma fase quando forem necessárias para ela.
5. Se faltar uma decisão de produto importante para a fase, fazer uma pergunta
   objetiva antes de assumir um comportamento. Para escolhas técnicas locais,
   seguir os padrões existentes do projeto.
6. Executar os testes relevantes, verificar os critérios de aceitação da fase e
   relatar alterações, testes e eventuais bloqueios. Não declarar a fase concluída
   se algum critério não foi verificado.

O comando não precisa repetir requisitos, valores ou critérios: a especificação
da fase neste documento é a fonte de verdade.

Este SDD complementa o [SGDD](../sgdd/SGDD_Auto_Magic.md): o SGDD descreve a visão
ampla do jogo; este documento especifica decisões e entregas verificáveis.

## 1. Visão do produto

Auto Magic é um RPG tático para um jogador com combate automático em tempo real.
O jogador escolhe e prepara uma pequena equipe, acompanha as decisões dos
combatentes e interfere em janelas de oportunidade como Rally e Critical. O foco
é tomar decisões táticas antes e durante encontros, não controlar diretamente
um personagem como em um RPG de ação.

### Objetivos

- Dar significado à escolha de equipe e às táticas dos aliados.
- Diferenciar combatentes, inimigos e chefes por comportamento, não apenas por
  atributos numéricos.
- Tornar alvos, recargas e ataques importantes legíveis.
- Preservar o loop de auto-battler e as intervenções pontuais já existentes.
- Permitir adicionar conteúdo por dados e assets sem acoplar combatentes às cenas.

### Fora do escopo inicial

- Controle direto de movimento, pulo, defesa em tempo real ou combos manuais.
- Multiplayer, contas, serviços online ou novas dependências.
- Inventário, equipamentos ou um sistema amplo de elementos e estados antes da
  seleção de equipe e das táticas básicas.

## 2. Estado atual e restrições

- A campanha tem duas fases e quatro salas. O jogador escolhe dois aliados entre
  Duelist, Hunter e Mage antes da campanha; a equipe e sua vida persistem entre
  salas.
- Cada morte aliada concede uma pilha multiplicativa de Fúria aos aliados vivos:
  `dano = int(dano_base * 1.25 ** pilhas)`. Cada entidade derrotada só concede
  uma pilha; a equipe atual de dois permite no máximo uma pilha útil por campanha.
- Os combatentes se movem, selecionam alvos e atacam automaticamente. Inimigos
  podem priorizar linha de frente, retaguarda ou aliado vulnerável.
- O jogador pode acionar Rally e Critical por clique em janelas temporizadas.
- O Goblin Curandeiro não cura e o Lorde Bruxo não tem uma mecânica de chefe
  própria.
- Duelist, Hunter e Mage têm perfis reutilizáveis com atributos, spritesheets e
  animações orientadas por dados.
- Mage causa dano em área segundo a regra da seção 3.3; essa regra não substitui
  a especificação da fase.
- Manter Python e Pygame-CE e evitar novas dependências para estas etapas.

## 3. Decisões de produto e catálogo

### 3.1 Aliados

Os nomes são nomes de classe provisórios baseados nos assets, não nomes próprios.
Os sprites sustentam visualmente espada, arco e cajado, mas não determinam
atributos ou regras de combate.

| Identificador | Asset | Papel decidido |
| --- | --- | --- |
| `duelist` | `duelist_min.json` + `duelist_min.png` | Linha de frente, combate corpo a corpo |
| `hunter` | `hunter_min.json` + `hunter_min.png` | Atacante rápido à distância, focado em alvo único |
| `mage` | `mage_min.json` + `mage_min.png` | Conjurador de dano em área |

A equipe inicial terá **dois personagens distintos escolhidos entre os três**.
Ela permanece fixa durante a campanha e mantém a vida entre salas. Cura e
suporte não fazem parte do papel inicial do Mage.

### 3.2 Parâmetros aprovados

Os atributos atuais do Duelist e do Mage são preservados. Os valores do Hunter
são os parâmetros iniciais aprovados para a implementação.

| Personagem | HP | Dano-base | Recarga | Velocidade | Alcance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Duelist | 240 | 18 | 1,5 s | 120 px/s | 45 px |
| Hunter | 120 | 9 | 1,0 s | 110 px/s | 300 px |
| Mage | 80 | 12 | 2,0 s | 90 px/s | 350 px |

Alcance e velocidade são medidos em pixels e pixels por segundo,
respectivamente. A recarga é o intervalo entre ataques.

### 3.3 Regra aprovada para o ataque em área do Mage

- O alvo principal precisa estar ao alcance de 350 px e recebe 12 de dano.
- Cada outro inimigo vivo cujo centro esteja a até 135 px do centro do alvo
  principal recebe uma única aplicação de 6 de dano.
- Inimigos fora do raio não são atingidos; aliados nunca recebem dano.
- Critical pode ser ativado somente no alvo principal. Dano secundário não cria
  uma oportunidade de Critical e não pode receber o bônus.

Critérios de teste: o alvo principal recebe 12; um inimigo secundário dentro do
raio recebe 6; inimigos fora do raio e aliados não recebem dano; somente o alvo
principal pode ter uma oportunidade de Critical.

### 3.4 Assets candidatos para inimigos

| Asset | Nome candidato |
| --- | --- |
| `Enemies - Whyte.png` | Whyte |
| `Enemies - Spectre.png` | Spectre |
| `Enemies - Dragontooth.png` | Dragontooth |
| `Enemies - Zombie.png` | Zombie |
| `Enemies - Revenant.png` | Revenant |
| `Enemies - Phantom.png` | Phantom |

Preservar `Whyte` como está escrito até confirmação. Ainda não há decisão para
associar esses sprites aos Goblins, guardas ou demais inimigos nomeados nas salas.
Essa associação não bloqueia a seleção dos aliados.

## 4. Ordem de implementação

Cada fase depende das anteriores. Não é necessário implementar agora as fases
posteriores para considerar uma fase concluída.

| Fase | Entrega | Dependência |
| --- | --- | --- |
| 1 | Catálogo de combatentes baseado em dados, sprites e ataques funcionais | Decisões da seção 3 |
| 2 | Seleção de equipe conectada à batalha e à campanha | Fase 1 |
| 3 | Táticas básicas configuráveis | Fase 2 |
| 4 | Ataques telegrafados e conjuração interrompível | Fase 3 |
| 5 | Comportamentos próprios de inimigos e mecânica do Lorde Bruxo | Fase 4 |
| 6 | Recursos, elementos e estados alterados (opcional) | Fases 1–5 validadas |

### Fase 1 — Catálogo e combate dos aliados

Definir Duelist, Hunter e Mage como perfis reutilizáveis fora da interface de
seleção. Integrar os respectivos assets, preservar os atributos aprovados e
implementar os comportamentos distintos acordados. Esta fundação vem antes da
tela para que toda opção apresentada seja um combatente funcional.

**Critérios de aceitação**

- Os três perfis podem ser criados a partir de definições de dados e possuem
  identificadores estáveis, atributos e asset associado.
- Duelist mantém os valores e o comportamento corpo a corpo atuais.
- Hunter usa os valores aprovados e ataca um único alvo.
- A FSM inicia o disparo do Hunter no evento `disparo`; a flecha percorre uma
  trajetória parabólica e o dano é aplicado ao chegar ao alvo. Um Critical válido
  aplica o bônus no clique e acrescenta uma flecha visual penetrante.
- Mage usa o sprite aprovado, mantém os atributos atuais e aplica a regra de
  dano em área da seção 3.3.
- A área não atinge aliados ou inimigos fora do raio e não gera Critical para
  alvos secundários.
- As regras essenciais podem ser testadas sem abrir a interface gráfica.

**Estado:** concluída. Os três perfis, spritesheets e metadados estão integrados à
FSM visual compartilhada. A flecha do Hunter causa dano no impacto; o Mage mostra
um orbe e um impacto elétrico sincronizados ao evento de dano. Testes cobrem os
ataques, a área e a elegibilidade de Critical do Mage, a trajetória e o impacto
da flecha, os dados de animação e a seleção de equipe.

### Fase 2 — Seleção de equipe

Fluxo implementado: `Menu -> Seleção de equipe -> Batalha`. Por decisão de escopo,
a tela de preparação não faz parte desta fase.

A tela lista nome, sprite, papel e atributos relevantes. O jogador escolhe dois
personagens distintos; a confirmação fica indisponível até a equipe ser válida.
Depois de confirmada, a equipe permanece fixa e preserva vida entre salas.

**Requisitos**

- **SEL-01:** Listar apenas personagens com definição e asset disponíveis.
- **SEL-02:** Exigir exatamente dois personagens distintos.
- **SEL-03:** Indicar a seleção atual e impedir confirmação incompleta ou inválida.
- **SEL-04:** Instanciar em batalha os dois personagens escolhidos.
- **SEL-05:** Preservar a equipe e a vida dos membros nas transições entre salas.
- **SEL-06:** Informar falhas de configuração de asset/personagem; não deixar uma
  opção que falha silenciosamente ao iniciar.

**Critérios de aceitação**

- Cada combinação válida de dois aliados inicia a campanha.
- Não é possível iniciar com menos ou mais de dois ou escolher o mesmo aliado
  duas vezes.
- A equipe em batalha corresponde à seleção e mantém sua vida entre salas.
- A interface usa caminhos de asset relativos ao projeto, não caminhos absolutos
  da máquina.

**Estado:** concluída. A seleção inicia a campanha com a dupla escolhida e o
`StageManager` mantém as mesmas instâncias e a vida entre salas. Assets ou perfis
inválidos são indicados e não podem ser selecionados. A tela de preparação e o
posicionamento tático permanecem fora deste escopo.

### Fase 3 — Táticas básicas

Adicionar poucas configurações observáveis, por exemplo preferência de alvo
(mais próximo, retaguarda ou vulnerável) e postura (agressiva, equilibrada ou
protetora). Prioridade de dano ou suporte só se aplica quando o personagem tiver
mais de uma habilidade relevante.

**Critérios de aceitação:** alterar uma tática muda a decisão correspondente;
os defaults preservam o comportamento atual sempre que possível; as opções são
explicadas na interface.

### Fase 4 — Ataques telegrafados e conjuração

Introduzir ataques especiais com preparação visual antes da resolução. Definir
quais podem ser interrompidos por dano ou por uma intervenção do jogador.

**Critérios de aceitação:** preparação e ataque resolvido são distinguíveis;
interrupção cancela o efeito e aplica o custo/recarga definidos; a morte do
conjurador durante a preparação não deixa ações pendentes.

### Fase 5 — Inimigos e chefe

Adicionar comportamentos únicos gradualmente, começando por uma mecânica do Lorde
Bruxo que tenha aviso legível e uma resposta possível, em vez de apenas mais vida
ou dano. Decidir separadamente quais assets de inimigo correspondem ao elenco
atual.

**Critérios de aceitação:** cada habilidade tem condição de ativação, aviso,
efeito e término verificáveis; a morte do inimigo cancela ações pendentes com
segurança.

### Fase 6 — Recursos e estados (opcional)

Após validar as fases anteriores, avaliar um recurso limitado para habilidades
e um conjunto pequeno de condições de estado. TP/mana, elementos e estados não
são requisitos para seleção de equipe.

**Critérios de aceitação:** cada recurso tem custo e recuperação explícitos,
apresentados ao jogador; cada estado tem duração, efeito e forma de remoção
definidos; esgotamento e expiração têm testes.

## 5. Requisitos transversais

- Manter o conteúdo de combatentes, fases e inimigos orientado a dados e seguir
  os padrões existentes do projeto.
- Manter as regras testáveis sem interação gráfica sempre que possível.
- Cobrir seleção, vida persistente, área de efeito, Critical, interrupção e fim de
  combate com testes focados conforme cada fase for implementada.
- Não transmitir seleção, recargas, alvos ou avisos exclusivamente por cor.
- Atualizar este SDD e o SGDD quando decisões de produto mudarem.

### Robustez do loop e contrato de cenas

- O loop mantém passo fixo, com no máximo cinco atualizações de catch-up por
  quadro; passos vencidos além desse limite são descartados, preservando apenas
  a fração de tempo restante.
- Eventos de fechamento da janela são sempre processados. Se um evento trocar a
  cena ativa, os demais eventos de entrada já coletados naquele lote são
  descartados, sem encaminhá-los à cena nova.
- Botões atualizam o estado visual de hover por movimento e verificam a posição
  do próprio evento de clique para executar ações.
- `Game.run()` retorna ao chamador e encerra recursos em uma limpeza garantida;
  o ponto de entrada decide o término do processo.
- `BaseScene` exige em tempo de instanciação implementações de `handle_event`,
  `update` e `draw`.
- O contrato de cena inclui `cleanup`, chamado na troca de cena e ao encerrar o
  jogo, para liberar inscrições e recursos próprios.
- `Game` mantém fases separadas para despacho de eventos, passos fixos de simulação
  e renderização; `draw` não avança a lógica. O catch-up é limitado a cinco passos.

### Componentes, eventos e máquinas de estado

- As entidades usam composição de componentes, não herança por tipo de personagem.
  O desenho atual é Entity-Component orientado a objetos, não uma ECS data-oriented
  com armazenamento em arrays ou scheduler genérico.
- `EntityState`, `StageState` e `AnimationState` representam, respectivamente,
  estados de combate, progressão da campanha e apresentação. Os estados são
  tipados; dados dos clips e regras de interrupção permanecem nos JSONs.
- Cada campanha cria e injeta um `EventBus` compartilhado apenas por suas entidades
  e observadores. `BuffDeFuria` mantém a regra de combate sem dependência da cena e
  publica `furia_aplicada` para a apresentação. Não existe barramento singleton no
  fluxo do jogo.

### Animações dos aliados orientadas por dados

- Os JSONs individuais definem grade, recortes, duração por quadro, evento de
  ataque e âncora. `regras_animacao.json` define prioridade, interrupções e fade.
- `AnimationStateComponent` mantém uma FSM visual por entidade; `SpriteComponent`
  apresenta quadro e opacidade e aplica feedback de dano sem controlar as
  transições da FSM.
- `BattleScene` inicia a animação quando o cooldown vence e aplica o dano no evento
  definido pelo clip. O cooldown começa no início do ataque e nunca é inferior à
  duração do clip.
- Os três aliados usam escala 2× e mantêm os pés ancorados ao espelhar.
- Os quadros de movimento duram 140 ms e os de idle 380 ms. Receber dano não
  interrompe nem troca o clip ativo: o sprite recebe um tint vermelho temporário
  aplicado durante o desenho. O corpo permanece visível por 1200 ms após a morte
  e então desaparece em um fade de 600 ms.
- O Mage lança um orbe em arco no início do clip e exibe o impacto elétrico
  expansivo no evento da animação; o dano do Mage permanece sincronizado a esse
  evento. O Hunter lança uma flecha parabólica no evento `disparo`, e o dano e a
  oportunidade de Critical são gerados ao atingir o alvo. Um Critical válido
  aplica o bônus de dano no clique e mostra uma segunda flecha atravessando o alvo.
- Os clips de ataque foram ampliados para 580 ms (Duelist e Mage) e 620 ms
  (Hunter), com recuperação suficiente para a flecha chegar dentro da animação.
  Cooldowns, janelas Rally/Critical e transições de sala permanecem inalterados.

## 6. Decisões ainda em aberto

Estas decisões não bloqueiam as fases 1 e 2:

1. Os assets candidatos de inimigos substituem ou representam inimigos já
   nomeados (Goblins, guardas e criaturas), ou ampliam o elenco?
2. Quais ações adicionais do jogador, além de Rally e Critical, são desejadas?
3. Em uma versão futura, será possível trocar a equipe entre salas? Se sim,
   como serão tratados vida e recursos dos personagens fora da equipe?

## 7. Como desenvolver usando este SDD

Use o comando curto da seção inicial. Depois de validar uma fase, a próxima
implementação deve seguir a ordem e as dependências da seção 4. Atualize este SDD
e o SGDD se uma decisão de produto ou comportamento acordado mudar; não altere
decisões aprovadas sem confirmação.
