# Estado do projeto

Atualizado em 2026-11-14. Branch `docs/decisoes-de-design`, HEAD `6140d3b`.

Flexoki-Rams é um Global Theme para KDE Plasma 6.8 (Fedora 44), baseado no Breeze, com a paleta Flexoki e referência estética Apple/Ive/Rams. Os detalhes de decisão estão em `docs/DESIGN.md`; a ordem de trabalho, em `docs/ROADMAP.md`.

## O que já foi feito

### Cores e Plasma Style
- Esquemas de cores escuro e claro, com contraste verificado por `tests/verificar-contraste.py`.
- Plasma Style com molduras de painel, popup e tooltip de 12 px, geradas por `scripts/gerar-molduras.py`.
- Dois Global Themes (escuro e claro) com a mesma base, prévias incluídas.
- Esquemas de cores do Konsole em `src/konsole/`.

### Dock e layout
- Dock própria com módulos nativos substituídos por QML; o `Backend` do gerenciador de tarefas vai dentro do pacote e é compilado pelo `install.sh`.
- Layout padrão: barra superior fixa e dock flutuante embaixo, com fallback para o `icontasks`. Só se aplica com `--resetLayout`.
- O `uninstall.sh` troca a dock por `icontasks` nos painéis antes de removê-la.

### Decoração de janela e estilo de aplicativos (`src/breeze-modificado/`)
- Fork do Breeze 6.8.2 com nomes próprios: decoração `org.pvca.flexokirams`, estilo `FlexokiRams`, config `flexokiramsrc`.
- Cantos de 12 px nas janelas e controles com raio de 6 px.
- Botões da janela como no Darkly Rounded: traço fino monocromático, título à esquerda e círculo suave no hover (vermelho no fechar).
- `scripts/compilar-breeze.sh` compila em `~/.local` e grava `~/.config/plasma-workspace/env/flexoki-rams.sh` com o `QT_PLUGIN_PATH`. É preciso sair e entrar de novo. Se a compilação falhar, os defaults ficam com o Breeze.

### Ícones e cursor
- Ícones simbólicos Lucide do Paulo (PVCA-Flexoki-v8, ISC) em `src/icons/flexoki-rams/` e nos `icons/*.svgz` do estilo Plasma, gerados por `scripts/gerar-icones.py`. O tema herda o tema de ícones atual do usuário.
- Cursor WhiteSur de 24 px em `src/cursores/WhiteSur-cursors`, marcado com `.flexoki-rams` para só remover a própria cópia.
- Versões descartadas (Phosphor, Iconoir) ficam só no histórico do git.

### Tela de login
- Tema SDDM próprio em `src/sddm/flexoki-rams/` (QtQuick puro, Flexoki escuro, pensado para leveza e velocidade).
- `sudo scripts/instalar-tela-de-login.sh` troca o Plasma Login pelo SDDM; `--remover` desfaz.

### Testes feitos
- Instalar e desinstalar em sandbox.
- Plasma invisível (painéis, popups, notificações).
- `sddm-greeter-qt6 --test-mode`.
- `reuse lint` e `shellcheck` passam.
- Revisão externa (Gemini) em cada etapa, com os achados válidos corrigidos.

## O que falta

Nenhum item abaixo afeta clientes, cobrança ou produção.

| # | Pendência | Depende de |
| --- | --- | --- |
| 1 | Instalar a tela de login real (`sudo scripts/instalar-tela-de-login.sh`) e testar login, botões de energia e reboot | Paulo, com sudo e um boot |
| 2 | Conferir na tela: hover dos botões da janela, tooltips, menus da dock, badges e ampliação | Alguém no mouse |
| 3 | Revisar hover, foco e estados desativados nas duas variantes; testar o tema claro com a decoração e os ícones novos | Alguém no mouse |
| 4 | Medir desempenho contra o Breeze (`scripts/medir-desempenho.py`) e registrar a linha de base na conta `flexoki-test` | Paulo roda o script |
| 5 | Verificar a licença do cursor WhiteSur no upstream (hoje marcada como GPL-3.0-only sem verificação) | Consulta ao upstream |
| 6 | Instalar os pacotes `-devel` de forma permanente (`plasma-workspace-devel` etc.); hoje a compilação usa um prefixo temporário | dnf, com sudo |
| 7 | Estilo de aplicativos: decidir se aproxima mais do Darkly (por exemplo, campo de endereço sem fundo) | Decisão do Paulo |
| 8 | Testar procedimentos de recuperação na versão suportada do Fedora Plasma | Máquina de teste |
| 9 | Resolver licenças e créditos, escolher fontes publicáveis e publicar a primeira versão utilizável | Itens anteriores |
| 10 | Integrar comportamento focado do KWin, só onde for necessário | Depois da medição |

Depois da primeira versão: prévia ao vivo da configuração da dock (`ConfigurationPreview`) e blur opcional (`RoundedBlur`).

## Riscos e avisos

- O script do SDDM troca o gerenciador de login do sistema. Use `--remover` para voltar.
- Instalar na sessão real altera `kdeglobals`, `kwinrc` e `kcminputrc` e põe plugins em `~/.local`.
- Nada foi instalado na sessão real (`pvca`) nem no SDDM até agora.
- Os `.so` antigos da dock não têm fonte e nunca devem ser versionados.
