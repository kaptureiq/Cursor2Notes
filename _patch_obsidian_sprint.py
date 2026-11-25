"""Atualiza o seed da sprint Obsidian e acrescenta os cards [O4], [O5] e [O6]."""
from pathlib import Path

DESTINO = Path(r"E:\Github\KaptureBOARD\scripts\seed_cursor2notes_obsidian_orm.py")

GOAL_ANTIGO = '''GOAL = (
    "O usuário informa a pasta do vault do Obsidian e o Cursor2Notes grava "
    "as notas já em Markdown do Obsidian nessa pasta, com subpasta por origem, "
    "incremento, índice com wikilinks e sem sobrescrever nota editada à mão."
)'''

GOAL_NOVO = '''GOAL = (
    "O usuário informa a pasta do vault do Obsidian e o Cursor2Notes grava "
    "as notas já em Markdown do Obsidian nessa pasta, com callouts, subpasta "
    "por origem, incremento, índice com wikilinks, proteção da nota editada, "
    "remoção do que sumiu da origem e leitura de volta do texto escrito no vault."
)'''

TROCAS = [
    (
        "- Fora de escopo: pasta inteira, índice, incremento e a proteção de nota editada (cards [O2] e [O3]). Não apagar notas. Não ler o vault de volta. Não incluir o corpo de arquivos da conversa.",
        "- Fora de escopo: pasta inteira ([O2]), índice e proteção da nota editada ([O3]), callouts ([O4]), remoção do que sumiu ([O5]) e trazer o texto de volta ([O6]). Não incluir o corpo de arquivos da conversa.",
    ),
    (
        "- Depende do gravador do [O1]. Não reimplementar caminho, validação do `.obsidian` nem o Markdown.",
        "- Depende do gravador do [O1] e dos callouts do [O4]. Não reimplementar caminho, validação do `.obsidian` nem o Markdown.",
    ),
    (
        "- Dependência: [O1] em REVIEW. Não iniciar antes disso.",
        "- Dependência: [O1] e [O4] em REVIEW. Não iniciar antes disso.",
    ),
    (
        "Agents Window, um agente só neste card, depois do [O1]. Não pegar [O3].",
        "Agents Window, um agente só neste card, depois do [O4]. Não pegar [O3].",
    ),
    (
        "- Fora de escopo: apagar notas órfãs, sincronizar texto do Obsidian de volta para o Cursor2Notes, callouts e anexos.",
        "- Fora de escopo: callouts ([O4]), apagar notas órfãs ([O5]), trazer o texto editado de volta ([O6]) e anexos.",
    ),
    (
        "Agents Window, um agente só neste card, por último. Parar em REVIEW.",
        "Agents Window, um agente só neste card, depois do [O2]. Não pegar [O5] nem [O6].",
    ),
]

CARDS_NOVOS = r'''
    {
        "prefix": "[O4]",
        "title": "[O4] Callouts por tipo de evento na nota do Obsidian",
        "points": 3,
        "priority": "alta",
        "labels": ["exportacao", "obsidian", "callout"],
        "body": """### Contexto
No Obsidian, um callout separa pedido, comando e comentário sem o leitor abrir cada bloco. O Markdown de download continua texto corrido. Só a nota gravada no vault muda.

### Escopo
- Depende do Markdown do Obsidian criado no [O1]. Não alterar HTML, Markdown de download nem PDF.
- Cada evento da nota do vault vira um callout. O título é o rótulo que a exportação já usa.
- Mapa: Pedido `> [!quote]`, Comentário `> [!note]`, Comando `> [!example]`, Ferramenta `> [!info]`, Agente auxiliar e Pensamento `> [!abstract]`.
- Várias linhas do mesmo evento ficam no mesmo callout, cada linha prefixada com `> `.
- A exportação da pasta ([O2]) precisa herdar este formato, então este card termina antes do [O2].
- Fora de escopo: índice, incremento, apagar nota e trazer texto de volta.

### Critérios de aceite
- [ ] A nota gravada no vault usa callout em pedido, comando e comentário
- [ ] Um comando com mais de uma linha permanece num único callout
- [ ] O download Markdown da mesma conversa não contém `[!`
- [ ] `python -m unittest discover -p "test_*.py"` passa, com teste dos três callouts

### Pistas técnicas
- `export_formats.py` — `LABELS`, `kind_label`, `_markdown_event`. A variante Obsidian é que ganha o callout.
- Dependência: [O1] em REVIEW. [O2] só começa depois deste card.

### Execução
Agents Window, um agente só neste card, depois do [O1]. Não pegar [O2].
""",
    },
    {
        "prefix": "[O5]",
        "title": "[O5] Remover do vault a conversa que sumiu",
        "points": 3,
        "priority": "normal",
        "labels": ["exportacao", "obsidian", "limpeza"],
        "body": """### Contexto
Sem esta opção, a nota fica no vault mesmo depois que a conversa deixa de aparecer na origem. A remoção é opcional e só alcança arquivo que este aplicativo gravou.

### Escopo
- Depende da exportação de pasta do [O2] e da proteção de nota editada do [O3].
- Na exportação da pasta, checkbox **Remover do vault conversas que sumiram**, desmarcada por padrão.
- Someu: a conversa já teve exportação `obsidian` nesta pasta e não está na lista atual.
- Apagar só o `.md` rastreado dentro de `Cursor2Notes/<origem>/<pasta>/`. Não seguir link para fora dessa pasta. Não apagar `indice.md` como se fosse conversa: o índice é regravado sem a linha removida.
- Segunda checkbox, **Remover também notas editadas**, desmarcada por padrão. Desmarcada, nota cujo arquivo diverge do último conteúdo gerado permanece e a tela cita o nome.
- Não alterar o transcript de origem (JSONL, LevelDB ou SQLite).
- Fora de escopo: trazer o texto da nota para o aplicativo ([O6]).

### Critérios de aceite
- [ ] Com a checkbox desmarcada, a conversa que sumiu continua com o arquivo no vault
- [ ] Com a checkbox marcada, o `.md` gerado por este app e não editado é apagado
- [ ] Um arquivo qualquer fora de `Cursor2Notes/` permanece
- [ ] Nota editada no Obsidian permanece, salvo se a segunda checkbox estiver marcada
- [ ] O `indice.md` deixa de apontar para a nota removida
- [ ] `python -m unittest discover -p "test_*.py"` passa, com vault temporário cobrindo os quatro casos

### Pistas técnicas
- O nome do arquivo vem de `file_stem`. O registro em `metadados.json` diz se aquela conversa já foi exportada como `obsidian`.
- A comparação com o hash é a mesma do [O3].
- `app.py` — checkbox no expander da pasta, não no ZIP.
- Dependência: [O2] e [O3] em REVIEW. Não rodar no mesmo checkout que o [O6].

### Execução
Agents Window, um agente só neste card, depois do [O3]. Não pegar [O6].
""",
    },
    {
        "prefix": "[O6]",
        "title": "[O6] Trazer para o app o texto escrito no Obsidian",
        "points": 5,
        "priority": "alta",
        "labels": ["exportacao", "obsidian", "leitura"],
        "body": """### Contexto
A exportação segue só de ida. Quem escreve na nota do Obsidian não vê esse texto na tela do Cursor2Notes. Este card lê a nota e guarda o texto no aplicativo, sem escrever de volta no transcript da origem.

### Escopo
- Depende do caminho e do arquivo do [O1] e do hash do [O3].
- Na conversa aberta, ação **Trazer do vault**. Lê o `.md` desta sessão na subpasta do vault.
- Se o arquivo é igual ao último conteúdo gerado, a tela diz que não há texto novo e remove do `metadados.json` uma anotação antiga dessa conversa.
- Se o arquivo diverge, guarda o texto inteiro da nota no registro da conversa em `metadados.json` (campo próprio, ao lado de tags e favorita).
- A tela da conversa mostra esse texto com rótulo de nota vinda do Obsidian, separado dos eventos originais.
- Não gravar no JSONL, no LevelDB nem no SQLite da origem. Não regravar o vault neste card: a proteção do [O3] continua valendo, porque o hash guardado segue sendo o do Markdown gerado, não o da nota editada.
- Rótulos nos seis idiomas.
- Fora de escopo: apagar nota ([O5]) e fundir o texto editado de volta no meio dos eventos.

### Critérios de aceite
- [ ] Depois de editar a nota no vault, **Trazer do vault** mostra esse texto na conversa
- [ ] O texto fica em `metadados.json` e o arquivo de origem da conversa permanece byte a byte
- [ ] Nota idêntica à última geração informa que não há texto novo e não deixa anotação antiga
- [ ] Uma exportação seguinte, com **Sobrescrever notas editadas no Obsidian** desmarcada, deixa a edição do vault no lugar
- [ ] `python -m unittest discover -p "test_*.py"` passa, com teste de nota editada, nota idêntica e transcript intacto

### Pistas técnicas
- `metadados.py` — o campo novo entra no registro que `obter` já devolve. Quem não tem o campo continua com anotação vazia.
- `app.py` — bloco da conversa aberta, perto de `_export_bar` e `_organizacao`.
- Dependência: [O3] em REVIEW. Este card vem depois do [O5] porque os dois alteram `app.py` e `metadados.py`.

### Execução
Agents Window, um agente só neste card, por último, depois do [O5]. Parar em REVIEW.
""",
    },
'''


def main() -> None:
    texto = DESTINO.read_text(encoding="utf-8")
    if GOAL_ANTIGO not in texto:
        raise SystemExit("GOAL antigo não encontrado")
    texto = texto.replace(GOAL_ANTIGO, GOAL_NOVO, 1)
    for antigo, novo in TROCAS:
        if antigo not in texto:
            raise SystemExit(f"Trecho não encontrado: {antigo[:80]}")
        texto = texto.replace(antigo, novo, 1)
    if '"prefix": "[O4]"' in texto:
        raise SystemExit("Cards novos já existem no seed")
    marca = "]\n\n\ndef _p("
    if marca not in texto:
        raise SystemExit("Fim da lista CARDS não encontrado")
    texto = texto.replace(marca, CARDS_NOVOS + marca, 1)
    DESTINO.write_text(texto, encoding="utf-8", newline="\n")
    print(f"seed atualizado: {DESTINO}")


if __name__ == "__main__":
    main()
