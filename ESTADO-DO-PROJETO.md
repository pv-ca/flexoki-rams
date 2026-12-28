# Estado do projeto

Atualizado em 2026-11-14. Branch `docs/decisoes-de-design`, HEAD `1825204` mais mudanças ainda não commitadas (GTK, testes, aviso de versão, README). Dois commits (`483e0d0`, `1825204`) só existem localmente.

Flexoki-Rams é um Global Theme para KDE Plasma 6.8 (Fedora 44), baseado no Breeze, com a paleta Flexoki e referência estética Apple/Ive/Rams. Decisões de design: `docs/DESIGN.md`. Ordem de trabalho: `docs/ROADMAP.md`. Como cada teste funciona: `tests/README.md`.

## O que já foi feito

### Cores e Plasma Style
- Esquemas escuro e claro, com contraste verificado por `tests/verificar-contraste.py`.
- Plasma Style com molduras de 12 px (painel, popup, tooltip), geradas por `scripts/gerar-molduras.py`.
- Dois Global Themes (escuro e claro) sobre o mesmo Plasma Style. Esquemas do Konsole em `src/konsole/`.
- Papéis de parede próprios, gerados de forma determinística por `scripts/gerar-fundo.py` (`src/fundos/`).

### Decoração de janela e estilo de aplicativos (`src/breeze-modificado/`)
- Fork do Breeze 6.8.2 com nomes próprios: decoração `org.pvca.flexokirams`, estilo `FlexokiRams`, config `flexokiramsrc`.
- Cantos de 12 px nas janelas, botões finos como no Darkly Rounded.
- Estilo de aplicativos com o desenho do Darkly 0.6.3 sobre o código do Breeze (2026-12-27): controles de 9 px, sombras no lugar de contornos, abas e seleções em pílula. Medido por `tests/comparar-estilos.py`.
- Barra de endereço do Dolphin sem caixa e barras de rolagem finas (4 px, 8 px sob o mouse, sem separador), medidas iguais às do Darkly.
- Bug corrigido: o plugin só respondia à chave `breeze`, então todo app caía no Breeze. `tests/verificar-estilo.py` guarda isso.
- `scripts/compilar-breeze.sh` compila em `~/.local`; o `install.sh` grava `QT_PLUGIN_PATH` em `~/.config/plasma-workspace/env/`. É preciso sair e entrar de novo.
- Aviso no login quando Plasma, Qt ou KDecoration mudam e os plugins precisam ser recompilados.

### GTK
- `src/gtk/flexoki-rams.css`, importado do `gtk.css` do GTK 3 e 4: liga as cores do libadwaita ao esquema ativo do KDE e usa cantos de 6 px (controles) e 12 px (janelas). GTK 3 usa o tema Breeze-GTK, que a sessão já seleciona.
- Aviso no login se o KDE reescrever `gtk.css` e a linha do tema sumir.

### Dock, ícones, cursor, login
- Dock própria, com o `Backend` do gerenciador de tarefas compilado pelo `install.sh`; layout padrão com barra superior e dock flutuante.
- Dock com placa que segue o esquema de cores (escuro e claro), ponto de app aberto sob o ícone e altura de 72 px (capturas sem tela nas duas variantes; o mouse ainda precisa conferir).
- Tiles dos apps do KDE (Discover, Dolphin, Konsole, KWrite, Kate, Spectacle, Okular, Gwenview e outros; sem Configurações e Kontact, cujos nomes são prefixo de dezenas de ícones do Breeze) e pastas azuis Flexoki (`scripts/gerar-icones-de-app.py`, `tests/verificar-icones-de-app.py`). Apps de marca, como o Firefox, mantêm o ícone próprio.
- Ícones simbólicos Lucide (ISC) adaptados ao Flexoki, mais 15 ícones extras; cursor WhiteSur de 24 px (GPL-3.0, licença copiada do upstream).
- Tela de login SDDM própria, opcional (`sudo scripts/instalar-tela-de-login.sh`).

### Instalador
- `install.sh` guarda cópia dos ajustes que altera (inclui `gtk.css`); o ponteiro `backup-original` aponta para o primeiro backup; uma execução sem mudanças reaproveita o último. `uninstall.sh` devolve cada ajuste e remove só o que instalou.

### Testes (todos sem tela e sem mouse; veja `tests/README.md`)
Contraste, molduras, chave do estilo, estados dos widgets (normal, hover, foco, desativado), decoração no KWin virtual (inclui plugin corrompido e ausente), aviso de versão, GTK (cores e formato dos botões), ciclo instalar duas vezes e desinstalar em `HOME` isolado. `shellcheck` passa em todos os scripts.
Revisão externa (Gemini) e review pontual (ponytail) em cada etapa, com os achados corrigidos.

## O que falta

Nenhum item abaixo afeta clientes, cobrança ou produção.

| # | Pendência | Depende de |
| --- | --- | --- |
| 1 | Instalar o tema na sessão real (`./install.sh`, depois sair e entrar e aplicar o Global Theme) e conferir na tela | Paulo |
| 2 | Instalar a tela de login real (`sudo scripts/instalar-tela-de-login.sh`) e testar login, botões de energia e reboot | Paulo, com sudo e um boot |
| 3 | Conferir no mouse: hover dos botões da janela, tooltips, menus da dock, badges e ampliação | Alguém no mouse |
| 4 | Refazer `preview.png` e `fullscreenpreview.jpg` dos dois temas sobre os nossos papéis de parede e tirar o crédito da Fedora de `docs/LICENSING.md` | Plasma completo em sessão virtual |
| 5 | Medir desempenho contra o Breeze (`scripts/medir-desempenho.py`) e registrar a linha de base | Paulo roda o script |
| 6 | Verificar o GTK na variante clara, com GTK3 real e com Flatpak | Máquina de teste |
| 7 | Testar procedimentos de recuperação na versão suportada do Fedora Plasma; testar um plugin que carrega e quebra por ABI diferente | Máquina de teste |
| 8 | Instalar os pacotes `-devel` de forma permanente; hoje a compilação usa um prefixo temporário | dnf, com sudo |
| 9 | Resolver licenças e créditos, escolher fontes publicáveis e publicar a primeira versão utilizável | Itens anteriores |

Depois da primeira versão: variante translúcida do Plasma Style, prévia ao vivo da configuração da dock, blur opcional.

## Riscos e avisos

- Aplicar o Global Theme antes de sair e entrar de novo grava `widgetStyle=Breeze` em `~/.config/kdedefaults/kdeglobals`, porque o plugin do estilo ainda não está no `QT_PLUGIN_PATH` da sessão (visto em 2026-11-14). Depois do primeiro login, aplique de novo; ou aplique já com `QT_PLUGIN_PATH=$HOME/.local/lib64/plugins plasma-apply-lookandfeel -a ...`.
- O script do SDDM troca o gerenciador de login do sistema. Use `--remover` para voltar.
- Instalar na sessão real altera `kdeglobals`, `kwinrc`, `kcminputrc` e os `gtk.css`, e põe plugins em `~/.local`. O instalador faz backup antes.
- Nada foi instalado na sessão real (`pvca` ou `flexoki-test`) nem no SDDM até agora; tudo foi verificado em sessões virtuais e em `HOME` isolado.
- Os `.so` antigos da dock não têm fonte e nunca devem ser versionados.
