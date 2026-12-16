# Série Dadish — Tradução PT-BR 🇧🇷

Tradução **não oficial**, feita por fã, da série **Dadish** (Thomas Young / Pixel Rush) para o português do Brasil, com instalador e desinstalador.

> Você precisa ter os jogos originais (Steam). Este repositório **não contém arquivos dos jogos nem os textos originais em inglês**: só as traduções (em tabelas indexadas por hash do texto original) e o código que refaz fontes e imagens a partir dos **seus** arquivos.

## Jogos

| Jogo | Motor | O que está em português |
|---|---|---|
| **Dadish** | Stencyl | Diálogos, menus, mundos, créditos e botões em imagem (CONTINUAR, IR, VIBRAR, FIM) |
| **Dadish 2** | Stencyl | Idem |
| **Dadish 3** | GameMaker | Diálogos, menus, mundos, créditos, botões e placas do tutorial |
| **Dadish 4** | GameMaker | Idem |
| **Daily Dadish** | GameMaker | Os 366 diálogos diários, nomes das fases, tutorial, menus, calendário e títulos grandes |
| **Dadish Collection** | GameMaker | Reaproveita os textos do 1, 2 e 3 (inclui a tela de escolha do jogo) |
| **Dadish 3D** | Unity | Diálogos, menus, mundos, créditos, menu de pausa e placas do tutorial |

**Dunkadillo** já tem português do Brasil oficial: não precisa de tradução.

## Como instalar

Requisitos: **Windows**, **Python 3.10+** ([python.org](https://www.python.org/downloads/), marque *Add python.exe to PATH*). Na primeira vez o instalador oferece instalar as bibliotecas necessárias (numpy, pillow, fonttools e, para o Dadish 3D, UnityPy).

1. Feche o jogo.
2. Baixe este repositório e dê dois cliques em **`instalar.bat`** (ou rode `python instalar.py`).
3. No menu, escolha **[1] Instalar** e digite o número do jogo (ou vários, ex.: `3 4`). **Cada jogo é instalado e desinstalado separadamente.**
4. Para voltar ao original: **[2] Desinstalar** e o jogo desejado. Os originais ficam guardados em `_backup_ptbr` dentro da pasta de cada jogo.

Também funciona por linha de comando:

```
python instalar.py --listar
python instalar.py --instalar d3 d4          # d1 d2 d3 d4 daily col d3d
python instalar.py --desinstalar d3
python instalar.py --pasta d3="D:\Jogos\Dadish 3" --instalar d3
```

O instalador procura os jogos nas suas bibliotecas do Steam. Se atualizar o jogo, rode a instalação de novo; se a versão for diferente da usada na tradução, ele avisa.

## Observações

- **Nomes:** Dadish virou **Papanete**; Momato, **Tomãete**; Burgurgular, **Ladramburguer**; nomes inventados em esperanto (Abaro, Strando, Monto…) ficam e só o substantivo é traduzido.
- **Logos e imagens de título** não foram alterados.
- **Imagens com texto** (botões, "FIM", títulos): as letras vêm de um pequeno pacote de glifos (`tabelas/glifos.json`) tirado das próprias imagens do jogo, então cada jogo é instalado sozinho, sem precisar de outro jogo da série.
- Algumas imagens e textos curtos podem escapar. Abra uma *issue* com um print.

## Créditos

Dadish © Thomas Young / Pixel Rush. Tradução e adaptação para PT-BR por fã. Sem fins lucrativos e sem relação oficial com os criadores.
