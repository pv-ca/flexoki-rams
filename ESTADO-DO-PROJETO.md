# Estado do projeto

Atualizado em 2026-12-28. O trabalho é feito na branch `docs/decisoes-de-design` e entra na `main` por pull request. Repositório público, ainda sem versão lançada.

Flexoki-Rams é um Global Theme para KDE Plasma 6.8 (Fedora 44 e 45), baseado no Breeze, com a paleta Flexoki e referência estética Apple/Ive/Rams. Decisões de design: `docs/DESIGN.md`. Ordem de trabalho: `docs/ROADMAP.md`. Como cada teste funciona: `tests/README.md`.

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
- Dock com placa que segue o esquema de cores (escuro e claro), ponto de app aberto sob o ícone e altura de 72 px. Conferido com o mouse na sessão real em 2026-12-28: silenciar pelo alto-falante, arquivo arrastado sobre a dock escondida, Meta+número e clique num grupo.
- Ícones de vidro dos apps do KDE, claros (`flexoki-rams`) e escuros (`flexoki-rams-dark`), e pastas azuis Flexoki; ver `src/icons/README.md` e `tests/verificar-icones-de-app.py`. O Kate ainda tem o tile antigo. Apps de marca, como o Firefox, mantêm o ícone próprio.
- Ícones simbólicos Lucide (ISC) adaptados ao Flexoki, mais 15 ícones extras; cursor WhiteSur de 24 px (GPL-3.0, licença copiada do upstream).
- Tela de login SDDM própria, opcional (`sudo scripts/instalar-tela-de-login.sh`).

### Instalador
- `install.sh` guarda cópia dos ajustes que altera (inclui `gtk.css`); o ponteiro `backup-original` aponta para o primeiro backup; uma execução sem mudanças reaproveita o último. `uninstall.sh` devolve cada ajuste e remove só o que instalou.

### Página e prévias
- README e prévias dos temas globais com a área de trabalho inteira, clara e escura, sobre os papéis de parede do projeto (2026-12-28); ver `assets/readme/README.md`.

### Testes (em sessões isoladas, fora da tela real; veja `tests/README.md`)
Contraste, molduras, chave do estilo, estados dos widgets (normal, hover, foco, desativado), decoração no KWin virtual (inclui plugin corrompido e ausente), aviso de versão, GTK (cores e formato dos botões), ciclo instalar duas vezes e desinstalar em `HOME` isolado. `tests/verificar-tela.sh` olha uma sessão Plasma inteira por variante: em 2026-12-28, 24 de 27 checagens limpas em cada uma; as três que acusam estão em "Known problems" no README. O GitHub roda as checagens que não precisam compilar a cada envio.
Revisão externa (Gemini) e review pontual (ponytail) em cada etapa, com os achados corrigidos.

## O que falta

Nenhum item abaixo afeta clientes, cobrança ou produção.

| # | Pendência | Depende de |
| --- | --- | --- |
| 1 | Rodar o `install.sh` completo num computador de uso diário (no do autor, as partes foram instaladas uma a uma) | Paulo |
| 2 | Instalar a tela de login real (`sudo scripts/instalar-tela-de-login.sh`) e testar login, botões de energia e reboot | Paulo, com sudo e um boot |
| 3 | Conferir no mouse: hover dos botões da janela, tooltips, menus e badges da dock | Alguém no mouse |
| 4 | Desenhar o ícone do Kate, claro e escuro | Sessão dos ícones |
| 5 | Baixar a memória da dock: com ela o tema fica em média 5,7% acima do Breeze, e o limite é 5%; sem ela, pesa o mesmo (`docs/MEDICAO.md`). Falta comparar o tempo de login | Nada |
| 6 | Verificar um app Flatpak com o GTK do tema | Máquina de teste |
| 7 | Testar procedimentos de recuperação; testar um plugin que carrega e quebra por ABI diferente | Máquina de teste |
| 8 | Definir o número da versão, cortar o `CHANGELOG.md` e publicar no GitHub | Paulo |

Depois da primeira versão: variante translúcida do Plasma Style, prévia ao vivo da configuração da dock, blur opcional.

## Riscos e avisos

- Aplicar o Global Theme antes de sair e entrar de novo grava `widgetStyle=Breeze` em `~/.config/kdedefaults/kdeglobals`, porque o plugin do estilo ainda não está no `QT_PLUGIN_PATH` da sessão (visto em 2026-11-14). Depois do primeiro login, aplique de novo; ou aplique já com `QT_PLUGIN_PATH=$HOME/.local/lib64/plugins plasma-apply-lookandfeel -a ...`.
- O script do SDDM troca o gerenciador de login do sistema. Use `--remover` para voltar.
- Instalar na sessão real altera `kdeglobals`, `kwinrc`, `kcminputrc` e os `gtk.css`, e põe plugins em `~/.local`. O instalador faz backup antes.
- Na sessão real do autor estão em uso as cores, o Plasma Style, a decoração, o estilo e a dock; os ícones são um conjunto particular, com marcas de terceiros que não vão para o repositório. Rodar o `install.sh` ali faz os temas globais voltarem a escolher os ícones públicos. O SDDM não foi instalado.
- Os `.so` antigos da dock não têm fonte e nunca devem ser versionados.
