# Cursor2Notes

<img width="2160" height="619" alt="Cursor2Notes_ Exportação Inteligente" src="https://github.com/user-attachments/assets/0ba12bf0-ee9a-4f15-8d46-574c4a680078" />

Consulta local das conversas dos agentes do Cursor, Claude Code, Claude Desktop (Cowork), Claude, VS Code e Antigravity. O aplicativo roda localmente: não sobe servidor, não pede login e não altera as conversas originais.

Na barra lateral, escolha o aplicativo: **Cursor**, **Claude Code**, **Claude Desktop (Cowork)**, **Claude**, **VS Code** ou **Antigravity**. Cada pasta listada corresponde a um projeto deste computador. As pastas temporárias (worktrees e pastas temporárias do Windows) ficam escondidas por padrão nas origens que listam pastas de projeto. A tela lista as conversas dessa pasta, com o pedido, os comandos executados, os comentários e o comentário final. Dá para filtrar a pasta, buscar por pedido, comando ou comentário, e restringir a leitura a pedidos, comentários, comandos ou pensamento.

A conversa aberta tem três botões de exportação:

- **HTML** — página única, para abrir no navegador ou imprimir
- **Markdown** — texto para arquivar ou colar em outro editor
- **PDF** — documento paginado, com acentos

O arquivo exportado leva a conversa inteira. O corpo de arquivos gravados ou editados na conversa não entra: o registro fica só com o caminho.

Na barra lateral, escolha o idioma da interface e abra a página **Ficha técnica**, que descreve o aplicativo, o stack e as fronteiras de leitura.

## Origens

A leitura é local. `reader.py` escolhe o leitor da origem selecionada.

- **Cursor:** pastas em `~/.cursor/projects`, com as conversas em `agent-transcripts`. Variável: `CURSOR2NOTES_PROJECTS_ROOT`.
- **Claude Code:** pastas em `~/.claude/projects`, uma conversa por arquivo `.jsonl`. Variável: `CLAUDE2NOTES_PROJECTS_ROOT`.
- **Claude Desktop (Cowork):** sessões em `%APPDATA%\Claude\local-agent-mode-sessions`, reunidas numa única pasta. Variável: `CLAUDE_DESKTOP2NOTES_ROOT`.
- **Claude:** cache em `%APPDATA%\Claude\IndexedDB`. Variável: `CLAUDE_APP2NOTES_ROOT`.
- **VS Code:** banco do Copilot Chat em `%APPDATA%\Code\User\globalStorage\github.copilot-chat\session-store.db`, aberto só para leitura. Variável: `VSCODE2NOTES_DB`.
- **Antigravity:** transcrições em `~/.gemini/antigravity`. Variável: `ANTIGRAVITY2NOTES_ROOT`.

Defina a variável só quando a origem não estiver nesse local.

## Organização e exportação

- **Favoritas e tags:** marque uma conversa como favorita e atribua tags separadas por vírgula. Na barra lateral, filtre por favoritas ou por tag. Os dados ficam em `metadados.json`, ao lado do app, e as conversas de origem não são alteradas.
- **Front matter no Markdown:** o download `.md` começa com título, sessão, pasta, datas, favorita e tags, para colar no Notion ou em outro editor. Esse botão continua sendo um download.
- **Exportar pasta inteira:** na barra lateral, escolha os formatos e gere um ZIP com todas as conversas da pasta e um `indice.html`. Com "Só conversas novas ou alteradas", o ZIP leva apenas o que mudou desde a última exportação de cada formato.
- **Cabeçalho e logo do PDF:** edite `export.json` com o texto do cabeçalho e o caminho de um logo PNG ou JPG (relativo a esta pasta ou absoluto).
- **Redação de segredos:** antes de qualquer exportação, inclusive a gravação no vault, senhas, tokens, chaves e strings de conexão são trocados por `[REDIGIDO]`. Os padrões embutidos estão em `redacao.py`. Em `redacao.json` você pode adicionar regras próprias ou desativar regras embutidas pelo nome. A tela continua mostrando o texto original.

## Vault do Obsidian

Na conversa aberta, informe a pasta do vault e use **Gravar no vault**. A pasta precisa existir e conter `.obsidian`. O caminho fica no campo `vault` de `export.json` e volta na próxima abertura.

A nota vai para `Cursor2Notes/<origem>/<pasta>/`, com o mesmo nome do download: título e oito caracteres da sessão. O Markdown do vault traz os campos do front matter mais `origem` (Cursor, Claude Code, Cowork, Claude, VS Code ou Antigravity) e abre com o wikilink `[[indice]]`. Cada gravação reescreve o `indice.md` dessa pasta, com um wikilink por nota, a data, a estrela de favorita e as tags. A tela mostra o caminho gravado e o botão **Abrir no Obsidian**.

**Trazer do vault** lê a nota de volta e mostra o texto em **Nota vinda do Obsidian**. A cópia fica em `metadados.json`. A conversa de origem permanece como estava. Se a nota no vault for igual à gerada, a tela avisa que não há texto novo.

Uma nota editada no Obsidian fica no lugar, salvo quando **Sobrescrever notas editadas no Obsidian** está marcado. O `indice.md` é sempre reescrito.

Em **Exportar pasta inteira**, **Gravar a pasta no vault** usa o mesmo caminho e a mesma subpasta. **Só conversas novas ou alteradas** consulta o registro `obsidian` em `metadados.json`, separado dos registros de HTML, Markdown e PDF. **Remover do vault conversas que sumiram** apaga o `.md` rastreado que saiu da lista. Nota editada permanece, salvo quando **Remover também notas editadas** está marcado.

## Aparência e idioma

- **Temas:** 18 temas dos grupos Oficiais, Fintech e GeoTech, extraídos do KaptureBOARD e guardados em `temas.json`. O padrão é Kapture SAP. Escolha em **Aparência**, na barra lateral.
- **Idiomas:** português (Brasil), inglês, espanhol, francês (França), francês (Canadá) e alemão. Os textos ficam em `i18n.py`. A troca vale para a interface; os arquivos exportados e as mensagens lidas das conversas continuam em português.

## Testes

Na pasta do aplicativo, com o `.venv` ativo:

```powershell
python -m unittest discover -p "test_*.py"
```

## Instalação

A pasta do aplicativo é autossuficiente. `reader.py` escolhe a origem e os leitores ficam ao lado de `app.py`, então a pasta pode ser copiada para qualquer lugar.

É preciso ter Python 3.11 ou mais recente no PATH.

Na pasta do aplicativo, crie o ambiente virtual, instale as dependências e inicie:

```powershell
cd caminho\para\cursor2notes
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

O `requirements.txt` pede o Streamlit, para a tela, e o fpdf2, para o PDF. O ambiente `.venv` fica só nesta pasta.

O navegador abre em `http://localhost:8501`. Para encerrar, use o botão **Sair** no fim da barra lateral ou Ctrl+C no terminal. Na próxima vez, basta ativar o `.venv` e repetir o `streamlit run`.
