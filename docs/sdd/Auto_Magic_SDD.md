Passo a passo:

Clone o repositório e abra a pasta no VS Code, com a extensão do Copilot instalada.
Descompacte assets_auto_battler.zip na raiz do projeto. Ele cria assets/backgrounds/, assets/sprites/ e um CREDITOS.md. Faça um commit antes de começar, para poder desfazer.
Abra o Copilot Chat, troque o modo para Agent e cole o prompt 1. Revise o que ele propõe, rode o jogo, e só então cole o prompt 2.
Se precisar apontar arquivos, digite # no chat e escolha o arquivo, ou arraste-o para a caixa de texto.

Prompt 1: ajustar a tela

Leia a estrutura do projeto e me diga em poucas linhas onde a janela e o desenho são configurados. Depois ajuste a tela assim:

- Crie uma superfície lógica de 320x240 (constantes LOGICAL_W e LOGICAL_H) onde todo o jogo é desenhado.
- No fim de cada frame, amplie essa superfície para a janela com pygame.transform.scale (nunca smoothscale), usando um fator inteiro configurável (padrão 3, janela de 960x720).
- Atualize posições e tamanhos que dependiam da resolução antiga, sem mudar a lógica do jogo.
- Mantenha as mudanças pequenas e explique cada arquivo alterado.

Prompt 2: inserir os cenários

Em assets/backgrounds há bg_morle.json/.png e bg_forest.json/.png. Leia os dois JSON (têm campos "nota" explicando o formato) e implemente uma classe Background:

- load(caminho_json): carrega o atlas PNG (convert_alpha) e prepara as superfícies de cada camada uma única vez.
- draw(superficie, camera_x): desenha as camadas na ordem em que aparecem em "camadas" (de trás para frente), ignorando as com ativa=false.
- Cada camada tem: origem [x,y,w,h] no atlas, y na tela, parallax, repetir_x e, às vezes, opacidade (0 a 1).
- Se repetir_x, o deslocamento é (camera_x * parallax) % largura_total, e a camada repete até cobrir a largura da tela.
- Camadas com "ladrilhos" e "sequencia": cada item da sequência é um ladrilho (n = chave em "ladrilhos"), e "espelhar": true significa flip horizontal. A camada repete na ordem da lista.
- Use cor_fundo para limpar a superfície e linha_do_chao_y como a altura em que os pés dos personagens ficam.
- Permita escolher o cenário por parâmetro e trocar de cenário. Para testar, deixe uma tecla que mova camera_x.

Não mexa na lógica do jogo além do necessário e mostre o que mudou.

Dois cuidados:

Repositório privado. Esses sprites e fundos são da Namco / Bandai Namco. Se o repositório for público, eles ficam redistribuídos. Use um repositório privado, ou deixe a pasta assets fora do Git (no .gitignore) e mantenha só o CREDITOS.md e as instruções.
Revise o que o agente escrever. Como você prefere programar por conta própria, uma opção é pedir só o plano e escrever você mesmo a parte do pygame, usando o Copilot como consultor.