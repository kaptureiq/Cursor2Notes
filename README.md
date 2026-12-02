# Cursor2Notes

<img width="2160" height="619" alt="Cursor2Notes_ Exportação Inteligente" src="https://github.com/user-attachments/assets/0ba12bf0-ee9a-4f15-8d46-574c4a680078" />

Consulta local das conversas dos agentes do Cursor, Claude Code, Claude Desktop (Cowork), Claude, VS Code e Antigravity. O aplicativo roda localmente: não sobe servidor, não pede login e não altera as conversas originais.

Na barra lateral, escolha o aplicativo: **Cursor**, **Claude Code**, **Claude Desktop (Cowork)**, **Claude**, **VS Code** ou **Antigravity**. Cada pasta listada corresponde a um projeto deste computador. As pastas temporárias (worktrees e pastas temporárias do Windows) ficam escondidas por padrão nas origens que listam pastas de projeto. A tela lista as conversas dessa pasta, com o pedido, os comandos executados, os comentários e o comentário final. Dá para filtrar a pasta e buscar por pedido, comando ou comentário.

A conversa aberta exporta a ata inteira e, na Versão 5, também o processo em recortes curtos:

- **HTML** — página única, para abrir no navegador ou imprimir
- **Markdown** — texto para arquivar ou colar em outro editor
- **PDF** — documento paginado, com acentos
- **Roteiro** — um passo por pedido, com os comandos daquele passo
- **Capítulos** — a mesma conversa, com um título por pedido
- **Rastro** — a ordem do que foi lido, buscado, executado, gravado, substituído ou apagado

O arquivo da ata leva a conversa inteira. O corpo de arquivos gravados ou editados na conversa não entra: o registro fica só com o caminho. Na tela, a leitura pode ficar em pedidos, comentários, comandos, pensamento ou capítulos.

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

## Versão 5 — A conversa vira o processo

A ata continua disponível. Os documentos novos leem a mesma conversa e não alteram as conversas de origem. Pensamento fica de fora do roteiro e dos capítulos. Senhas, tokens e strings de conexão passam pela redação antes do download. A tela da conversa segue com o texto original.

- **Roteiro.** Cada pedido vira um passo. Debaixo dele ficam o pedido, os comandos daquele passo (texto, descrição e pasta de trabalho) e o comentário do agente. O que aconteceu antes do primeiro pedido entra no passo inicial. O arquivo é Markdown.
- **Capítulos.** A vista **Capítulos**, na conversa aberta, mostra um título por pedido — a primeira linha do pedido — e, debaixo, comentário, comando e ferramenta, na ordem do passo. A vista não grava arquivo. O botão **Capítulos** baixa o mesmo recorte em Markdown; esse download é que passa pela redação.
- **Rastro.** Uma linha por comando ou ferramenta, na ordem da conversa: leu, buscou, executou, gravou, substituiu, apagou. Outra ferramenta entra com o nome dela. O alvo é o caminho, o padrão de busca ou a primeira linha do comando com a pasta. Diff e corpo de arquivo não entram. Os verbos ficam em português.
- **Apêndice.** No HTML, no Markdown, no PDF e na nota do Obsidian, o fio principal sai primeiro. O trabalho de cada agente auxiliar vai para o fim, num bloco **Agente auxiliar** com o identificador da sessão. A ordem dentro do fio e dentro de cada bloco é a original. A tela da conversa aberta não muda de ordem.
- **Aviso de corte.** Quando o leitor encurta um texto, a tela, o HTML, o Markdown, o PDF e a nota do Obsidian avisam quantos caracteres ficaram de fora (`Texto cortado: N caracteres ficaram de fora.`). O trecho omitido não é gravado. O aviso também aparece no comentário final da lista e no apêndice. Os tetos de leitura continuam os mesmos.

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
- **Idiomas:** português (Brasil), inglês, espanhol, francês (França), francês (Canadá) e alemão. Os textos ficam em `i18n.py`. A troca vale para a interface e para os rótulos do roteiro, dos capítulos, do apêndice e do aviso de corte. O texto lido das conversas permanece como foi escrito. Os verbos do rastro ficam em português.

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

O `requirements.txt` pede o Streamlit, para a tela, o fpdf2, para gerar o PDF, e o pypdf, para os testes lerem esse PDF. O ambiente `.venv` fica só nesta pasta.

O navegador abre em `http://localhost:8501`. Para encerrar, use o botão **Sair** no fim da barra lateral ou Ctrl+C no terminal. Na próxima vez, basta ativar o `.venv` e repetir o `streamlit run`.
