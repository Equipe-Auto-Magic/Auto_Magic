# SGDD — Auto Magic

## 1. Visão Geral

* **Título:** Auto Magic
* **Gênero:** RPG de fantasia tático com combate automático.
* **Plataforma/Tecnologia:** PC / Local para um jogador (Python com Pygame-CE).
* **Resumo:** O jogador conduz uma equipe de heróis por uma floresta ameaçada por forças sombrias. Na visão do produto, prepara combatentes antes de cada batalha e acompanha a luta; no MVP atual, escolhe a equipe uma vez e intervém durante o combate automático.

> **Estado do documento:** este SGDD registra a visão pretendida do produto. Os
> fluxos planejados não devem ser interpretados como funcionalidades já entregues;
> o recorte efetivamente implementado está discriminado na seção 4.

---

## 2. Fluxo do Jogo e Experiência do Jogador

### 2.1 Tela de Abertura e Introdução

* **Implementado:** o aplicativo abre no menu principal com os botões **Jogar** e **Sair**. **Jogar** abre a seleção de equipe.
* **Planejado:** uma apresentação narrativa sobre o avanço das forças sombrias em direção ao Santuário Oculto. Não há atualmente uma tela narrativa, logotipo de abertura ou áudio.

### 2.2 Fase de Preparação

* **Implementado:** antes da campanha, o jogador escolhe exatamente dois personagens distintos entre Duelist, Hunter e Mage. A equipe permanece fixa nas quatro salas.
* **Planejado:** uma tela de preparação antes de cada confronto, com visualização dos inimigos e configuração da formação. Atualmente não há posicionamento manual nem preparação entre salas.

### 2.3 Fase de Batalha (Combate Automático)

* A arena mostra o cenário da região; a seleção de fundos é feita pelo jogo. Não há trilha sonora.
* As unidades escolhem alvos vivos e se movem até o alcance. Inimigos podem priorizar o alvo mais próximo, a retaguarda ou o aliado com menor proporção de vida; não há posicionamento seguro automatizado para unidades à distância.
* Ao alcançar o alvo, a unidade para e aguarda a recarga. Indicadores de vida, recarga e estados, números de dano e feedback de combate são exibidos.
* Duelist e Mage resolvem o dano no evento do clip. O Mage lança um orbe visual no início do ataque e mostra o impacto elétrico no momento do dano. O Hunter lança uma flecha em trajetória parabólica; o dano e a oportunidade de Critical surgem quando ela atinge o alvo. Se o alvo morrer durante o voo, a flecha é cancelada.
* O ataque do Mage causa 12 de dano ao alvo principal e 6 aos inimigos a até 135 px do centro dele. Apenas o alvo principal pode gerar uma oportunidade de Critical.
* Após um aliado receber dano, o jogador pode clicar nele em até 1 segundo para recuperar 50% do dano recebido nessa janela, limitado à vida que falta.
* Após um aliado causar dano elegível a um inimigo, o jogador pode clicar nesse inimigo em até 1 segundo para aplicar um bônus de 25% do dano do golpe. Critical tem recarga global de 5 segundos. O dano secundário do Mage não cria oportunidades de Critical.
* Ao ativar Critical, o bônus é aplicado imediatamente e, para o Hunter, uma flecha visual atravessa o alvo; essa flecha adicional não aplica outro dano.
* Quando um aliado é derrotado, cada aliado sobrevivente recebe uma pilha multiplicativa de **Fúria**. O dano é calculado como `int(dano_base * 1.25 ** pilhas)`; a mesma morte não concede pilhas repetidas. O efeito de combate está implementado, mas não há aura visual nem som.
* Inimigos derrotados saem de combate. Os inimigos ainda são apresentados com formas coloridas, não com sprites.

### 2.4 Progressão de Salas e Transições

* Derrotar todos os inimigos da sala conclui o encontro. Uma faixa anuncia a transição de dois segundos.
* A equipe avança para a próxima sala **mantendo a vida restante e as pilhas de Fúria**.
* O combate percorre quatro salas, com três inimigos em cada encontro:
1. **Floresta Sombria** `[música planejada: Tema da Floresta]` — Entrada da Floresta e Clareira dos Guardiões (Goblins e Guardas Corrompidos).
2. **Santuário Oculto** `[música planejada: Tema do Santuário]` — Ponte das Brumas e Câmara do Lorde Bruxo (Guardiões e o Lorde Bruxo).



### 2.5 Pausa e Encerramentos

* Pressionar `Esc` durante a batalha abre uma sobreposição de pausa. A simulação e seus temporizadores ficam congelados até o jogador retomar ou sair.
* A opção de sair abre uma confirmação; confirmá-la encerra a campanha atual e retorna ao menu principal. Cancelar mantém a batalha pausada.
* **Implementado:** vitória ou derrota exibe uma sobreposição de resultado e retorna automaticamente ao menu após três segundos.
* **Planejado:** telas de resultado com opções de revanche ou retorno manual ao menu. Não há botão de tentar novamente.

---

## 3. Listas Mapeadas de Elementos (Visão do Produto Final)

Os itens abaixo descrevem a direção pretendida do produto; não são uma lista de
funcionalidades já entregues. Consulte a seção 4 para o estado atual do MVP.

### 🎨 Arte & UI

* **Telas e Menus:**
* Tela de Abertura (Logotipo *Auto Magic* + Fundo Artístico + UI de Botões).
* Tela de Apresentação Narrativa (Ilustração de fundo + Caixa de texto).
* Tela de Preparação (Painel de seleção/posicionamento + Visualizador de inimigos).
* Tela de Pausa (Menu sobreposto com opções de Retomar/Sair e confirmação de saída).
* Telas Finais (Painéis de Vitória e Game Over com botões de ação).


* **Cenários (Backgrounds):**
* Fundo da Floresta Sombria (Entrada e Clareira).
* Fundo do Santuário Oculto (Ponte e Câmara do Boss).
* Outros cenários.


* **Personagens e Animações (Sprite Sheets):**
* **Heróis (Duelist, Hunter, Mage, etc):** Animações de Parado/Idle, Andar, Preparar/Cooldown, Ataque, Magia, Dano, Morte.
* **Inimigos (Goblin, Guarda, Invocador, Guardião, Lorde Bruxo, etc):** Animações de Parado, Andar, Ataque, Dano, Morte.


* **Elementos de Interface e Efeitos Visuais (VFX):**
* Barras de Vida e Barras de Cooldown dinâmicas.
* Números flutuantes de dano.
* Indicadores de estado e alvos.
* Destaques e contadores das janelas de Rally e Critical.
* Efeito visual de Fúria (Aura de luz vermelha nos sobreviventes).
* Partículas e projéteis mágicos.



### 🎵 Música & Efeitos Sonoros (SFX)

* **Trilhas Sonoras:**
* Tema da Tela de Abertura e Menus.
* Trilha Sonora da Floresta Sombria.
* Trilha Sonora do Santuário Oculto e Batalha Final.
* Trilha de Vitória.
* Trilha de Game Over.


* **Efeitos Sonoros (SFX):**
* `SFX_Clique`: Som de seleção em botões.
* `SFX_Inicio_Batalha`: Sinal sonoro ao confirmar a formação.
* `SFX_Ataque_Fisico`: Som de impacto de golpes corpo a corpo.
* `SFX_Ataque_Magico`: Som de disparo de feitiços e projéteis.
* `SFX_Dano`: Ruído de impacto na armadura/corpo.
* `SFX_Morte_Heroi`: Som de queda de um aliado.
* `SFX_Morte_Inimigo`: Som de derrota de um oponente.
* `SFX_Furia`: Acionamento do efeito de bônus de dano.
* `SFX_Pausa`: Ruído de abertura do menu de pausa.



### 💻 Programação

* Gerenciador de Estados da Aplicação (Abertura ➔ História ➔ Preparação ➔ Batalha ➔ Pausa ➔ Resultado).
* Sistema de IA para aquisição automática de alvos por proximidade, retaguarda ou vulnerabilidade.
* Janelas temporizadas de Rally e Critical com recarga global para Critical.
* Máquina de estados das unidades de combate (Movimento, Recarga, Ataque, Morte).
* Sistema de persistência de HP entre as salas da campanha.
* Sistema de gatilho para o estado de Fúria (ao perder um aliado).
* Controle de fluxo das 4 salas e spawner progressivo de inimigos/Boss.
* Gerenciador de áudio e reprodução de trilhas/SFX.

---

## 4. Status de Desenvolvimento: Recorte do MVP Atual

*Esta seção isola o que está entregue nesta versão de testes, permitindo que o documento principal permaneça estável enquanto o jogo evolui.*

### ✅ O que já está implementado no MVP:

* **Fluxo Principal:** Menu inicial, seleção de equipe, combate, pausa e transições de vitória/derrota.
* **Combate Automático:** Lógica de movimento, verificação de alcance, temporizadores de recarga, cálculo de dano e fim de rodada.
* **Reações Manuais:** Rally ao clicar no aliado ferido (50% do dano recente em até 1 segundo) e Critical ao clicar no inimigo atingido (bônus de 25%, janela de 1 segundo e recarga global de 5 segundos).
* **Escopo Inicial:** O jogador escolhe dois personagens entre **Duelist**, **Hunter** e **Mage**. A equipe fica fixa durante a campanha e mantém a vida entre salas; cada sala contém três inimigos ao longo de 2 fases.
* **Alvos dos Inimigos:** Preferência configurável por linha de frente, retaguarda ou aliado com menor proporção de vida.
* **Interface e animação:** Fundos de cenário, seleção de equipe, indicadores de combate, pausa e sobreposições de resultado em funcionamento. Os três aliados usam animações orientadas por dados e uma FSM visual compartilhada. Mage tem orbe e impacto elétrico visuais; Hunter tem flecha parabólica, dano no impacto e Critical visual penetrante. Inimigos ainda usam formas geométricas.
* **Tempos visuais:** Ataques de 580 ms para Duelist e Mage e 620 ms para Hunter; quadros de movimento de 140 ms e idle de 380 ms; morte com permanência de 1200 ms e fade de 600 ms. Dano recebido aplica tint vermelho sem interromper o clip ativo. Os cooldowns e as janelas de reação não foram alterados.

### ⏳ Pendente para a Versão Final (Backlog):

* **Assets Visuais:** Substituir as formas geométricas dos inimigos por sprites.
* **Motor de Áudio:** Conectar os arquivos de música e efeitos sonoros descritos na lista de som.
* **Tela de Preparação Avançada:** Desenvolver a interface interativa de visualização dos inimigos e posicionamento estratégico antes das batalhas.
* **Mecânicas Complementares:** Tela narrativa, revanche, pontuação, salvamento e mecânicas exclusivas para o Lorde Bruxo.
