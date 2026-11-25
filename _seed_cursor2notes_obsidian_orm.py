"""Cria a sprint Exportação Obsidian no board cursor2notes.

O script só cria a sprint (planning) e os cards na coluna TODO,
atribuídos a Aldaeso.

Não grava comentário de entrega, não move para REVIEW ou DONE
e não marca a sprint como completed.

Uso:
    cd E:\\Github\\KaptureBOARD\\services\\board_api
    .\\.venv\\Scripts\\python.exe E:\\Github\\KaptureBOARD\\scripts\\seed_cursor2notes_obsidian_orm.py
"""
from __future__ import annotations

import os
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(r"E:\Github\KaptureBOARD")
API = ROOT / "services" / "board_api"
sys.path.insert(0, str(API))
os.chdir(API)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "kaptureboard.settings")

import django  # noqa: E402

django.setup()

from django.db.models import Max  # noqa: E402
from django.utils import timezone  # noqa: E402

from kaptureboard_standalone.models import (  # noqa: E402
    BoardCard,
    BoardColumn,
    BoardProject,
    BoardSprint,
)

ORG = "kaptureiq"
BOARD_NAME = "cursor2notes"
ASSIGNEE = "aldaeso.terenzi@gmail.com"
AUTHOR = "cursor-agent-cursor2notes"
TZ = ZoneInfo("America/Sao_Paulo")
SPRINT_NAME = "Exportação Obsidian"
GOAL = (
    "O usuário informa a pasta do vault do Obsidian e o Cursor2Notes grava "
    "as notas já em Markdown do Obsidian nessa pasta, com subpasta por origem, "
    "incremento, índice com wikilinks e sem sobrescrever nota editada à mão."
)

CARDS = [
    {
        "prefix": "[O1]",
        "title": "[O1] Gravar uma conversa no vault do Obsidian",
        "points": 5,
        "priority": "alta",
        "labels": ["exportacao", "obsidian", "vault"],
        "body": """### Contexto
A exportação Markdown já gera front matter (título, sessão, pasta, datas, favorita, tags) pensado para colar no Obsidian. O usuário ainda baixa o arquivo e move à mão. A nova opção pede o caminho do vault e grava a nota lá.

### Escopo
- Na conversa aberta, campo para o caminho do vault e botão que grava o `.md` nesse disco. Não é download.
- Guardar o caminho ao lado do app (no `export.json` ou num JSON próprio) para a próxima abertura. Caminho vazio não grava.
- Aceitar só pasta existente que contenha `.obsidian`. Se faltar, mostrar o erro e não criar arquivo.
- Gravar só dentro de `Cursor2Notes/<origem>/<rótulo da pasta>/`, nunca na raiz do vault e nunca fora do caminho informado.
- Nome do arquivo = o mesmo `file_stem` da exportação atual (título + 8 caracteres da sessão).
- Markdown próprio do Obsidian, separado do botão Markdown: o download atual não muda. Front matter com os campos já existentes mais `origem` (Cursor, Claude Code, Claude, VS Code, Antigravity ou Cowork).
- A redação de segredos continua obrigatória, pelo mesmo caminho de `redacao`.
- Depois de gravar, mostrar o caminho do arquivo e um link `obsidian://open` com o vault e o arquivo.
- Rótulos nos seis idiomas de `i18n.py`.
- Fora de escopo: pasta inteira, índice, incremento e a proteção de nota editada (cards [O2] e [O3]). Não apagar notas. Não ler o vault de volta. Não incluir o corpo de arquivos da conversa.

### Critérios de aceite
- [ ] Com um vault temporário (pasta com `.obsidian`), gravar a conversa aberta cria um único `.md` em `Cursor2Notes/<origem>/<pasta>/`
- [ ] O caminho informado fica salvo e reaparece na próxima abertura da tela
- [ ] Pasta inexistente ou sem `.obsidian` não cria arquivo e a tela explica o motivo
- [ ] O `.md` passa pela redação de segredos e traz front matter com `origem`, tags e favorita
- [ ] O botão Markdown (download) continua gerando o arquivo para baixar, sem gravar no vault
- [ ] A tela mostra o caminho gravado e um link `obsidian://open` dessa nota
- [ ] `python -m unittest discover -p "test_*.py"` passa, com teste de vault temporário

### Pistas técnicas
- `export_formats.py` — `to_markdown`, `_front_matter`, `file_stem`, `build_download`. Criar a variante Obsidian sem alterar o Markdown de download.
- `app.py` — `_export_bar`. O caminho vale para todas as origens do seletor.
- `export.json` — hoje só tem `cabecalho` e `logo`; um campo novo de vault não pode quebrar o PDF.
- `i18n.py` — chaves novas ao lado de `export.*`.
- Dependência: nenhuma. [O2] e [O3] usam o gravador deste card.

### Execução
Agents Window, um agente só neste card. Worktree ou Cloud. Não pegar [O2] nem [O3].
""",
    },
    {
        "prefix": "[O2]",
        "title": "[O2] Exportar a pasta inteira para o vault",
        "points": 3,
        "priority": "alta",
        "labels": ["exportacao", "obsidian", "lote"],
        "body": """### Contexto
O ZIP da pasta já exporta várias conversas e já sabe pular o que não mudou (`metadados.precisa_exportar`). O vault precisa do mesmo para a pasta selecionada, gravando no disco em vez de montar um ZIP.

### Escopo
- Depende do gravador do [O1]. Não reimplementar caminho, validação do `.obsidian` nem o Markdown.
- No expander de exportar a pasta, ação que grava todas as conversas da pasta no mesmo subdiretório `Cursor2Notes/<origem>/<pasta>/`.
- Checkbox **Só conversas novas ou alteradas**, no mesmo espírito do ZIP. A chave de formato no `metadados.json` é `obsidian`, separada de `html`, `md` e `pdf`.
- Ao final, mostrar quantas notas foram gravadas e quantas foram puladas por não terem mudado.
- Não apagar do vault uma conversa que sumiu da origem. Não gerar o índice (isso é o [O3]).
- Fora de escopo: mudar o ZIP, a proteção contra nota editada à mão e o botão da conversa única.

### Critérios de aceite
- [ ] A pasta selecionada gera um `.md` por conversa dentro do subdiretório do [O1]
- [ ] Com **Só conversas novas ou alteradas** marcado, uma segunda execução não regrava a nota cujo `updated_at` não mudou
- [ ] O registro `obsidian` em `metadados.json` não altera o registro de `md` nem o do ZIP
- [ ] A tela informa gravadas e puladas
- [ ] Nenhuma nota some do vault se a conversa deixar de aparecer na lista
- [ ] `python -m unittest discover -p "test_*.py"` passa, com teste de duas execuções (a segunda pula o que não mudou)

### Pistas técnicas
- `lote.py` — `montar_zip` e `metadados.precisa_exportar` são o modelo; a saída aqui é arquivo no vault, não ZIP.
- `metadados.py` — `registrar_exportacao` / `precisa_exportar` já aceitam o nome do formato.
- `app.py` — `_exportar_pasta`.
- Dependência: [O1] em REVIEW. Não iniciar antes disso.

### Execução
Agents Window, um agente só neste card, depois do [O1]. Não pegar [O3].
""",
    },
    {
        "prefix": "[O3]",
        "title": "[O3] Índice com wikilinks e nota editada no Obsidian",
        "points": 3,
        "priority": "normal",
        "labels": ["exportacao", "obsidian", "indice"],
        "body": """### Contexto
Um vault cheio de notas soltas não navega no Obsidian. E regravar por cima apaga o que a pessoa escreveu na nota depois da exportação. Este card acrescenta o índice e essa proteção.

### Escopo
- Depende do gravador do [O1] e da exportação de pasta do [O2].
- Cada gravação (uma conversa ou a pasta) atualiza `indice.md` na mesma subpasta. Cada linha é um wikilink para a nota, com a data, a estrela de favorita e as tags. A nota, por sua vez, tem no topo um wikilink de volta para o índice.
- Antes de sobrescrever, comparar o arquivo do vault com o último conteúdo gerado por este app (hash guardado no registro da conversa, em `metadados.json`). Se o arquivo divergir, não gravar e listar a nota como protegida.
- Checkbox **Sobrescrever notas editadas no Obsidian**, desmarcado por padrão. Marcado, a gravação substitui mesmo assim e passa a valer o hash novo.
- Nota nova (arquivo ausente) grava normalmente. O índice é sempre regravado pelo app e não entra na proteção.
- Fora de escopo: apagar notas órfãs, sincronizar texto do Obsidian de volta para o Cursor2Notes, callouts e anexos.

### Critérios de aceite
- [ ] `indice.md` lista as notas gravadas com wikilink, e cada nota aponta de volta para o índice
- [ ] Editar uma nota no vault e exportar de novo, com a checkbox desmarcada, deixa o texto editado intacto e a tela cita essa nota
- [ ] Com a checkbox marcada, a mesma nota é substituída pelo Markdown gerado
- [ ] Arquivo que ainda não existe é criado mesmo com a checkbox desmarcada
- [ ] `python -m unittest discover -p "test_*.py"` passa, com teste de nota intacta, nota sobrescrita e índice

### Pistas técnicas
- O hash fica junto do registro que `metadados.registrar_exportacao` já atualiza. Não criar outro arquivo de estado.
- Wikilink no formato `[[nome sem .md]]`. Se o título tiver `]` ou `#`, escapar para o link não quebrar.
- `app.py` — a checkbox fica junto da exportação para o vault, não no ZIP.
- Dependência: [O1] e [O2] em REVIEW. Não iniciar antes.

### Execução
Agents Window, um agente só neste card, por último. Parar em REVIEW.
""",
    },
]


def _p(msg: str) -> None:
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "replace").decode("ascii"))


def _today() -> date:
    return timezone.now().astimezone(TZ).date()


def _deadline(open_date: date):
    naive = datetime.combine(open_date + timedelta(days=1), time(23, 59, 59))
    return timezone.make_aware(naive, TZ)


def _board() -> BoardProject:
    board = BoardProject.objects.filter(
        org_id=ORG, nm_board__iexact=BOARD_NAME, ativo=True
    ).first()
    if not board:
        raise SystemExit(f"Board {BOARD_NAME} (org={ORG}) nao encontrado")
    return board


def _column(board: BoardProject, code: str) -> BoardColumn:
    column = BoardColumn.objects.filter(
        id_board_project=board, cd_column=code, ativo=True
    ).first()
    if column:
        return column
    found = list(
        BoardColumn.objects.filter(id_board_project=board, ativo=True).values_list(
            "cd_column", flat=True
        )
    )
    raise SystemExit(f"Coluna {code} nao encontrada. Colunas: {found}")


def ensure_sprint(board: BoardProject) -> BoardSprint:
    today = _today()
    sprint = BoardSprint.objects.filter(
        id_board_project=board, nm_sprint=SPRINT_NAME, ativo=True
    ).first()
    if sprint:
        if sprint.status == "completed":
            raise SystemExit(f"Sprint completed — nao reabrir: {SPRINT_NAME}")
        sprint.dt_inicio = today
        sprint.dt_fim = today + timedelta(days=1)
        sprint.goal = GOAL
        sprint.updated_by = AUTHOR
        if sprint.status not in {"planning", "active"}:
            sprint.status = "planning"
        sprint.save(
            update_fields=["status", "dt_inicio", "dt_fim", "goal", "updated_by", "updated_at"]
        )
        _p(f"SPRINT exists ({sprint.status}): {SPRINT_NAME} ({sprint.dt_inicio} .. {sprint.dt_fim})")
        return sprint

    ultimo = (
        BoardSprint.objects.filter(id_board_project=board, ativo=True).aggregate(
            maior=Max("nr_sprint")
        )["maior"]
        or 0
    )
    sprint = BoardSprint.objects.create(
        id_board_project=board,
        org_id=board.org_id,
        nm_sprint=SPRINT_NAME,
        nr_sprint=ultimo + 1,
        dt_inicio=today,
        dt_fim=today + timedelta(days=1),
        status="planning",
        goal=GOAL,
        created_by=AUTHOR,
        updated_by=AUTHOR,
    )
    _p(
        f"SPRINT created: {SPRINT_NAME} #{sprint.nr_sprint} "
        f"({sprint.dt_inicio} .. {sprint.dt_fim}) status={sprint.status}"
    )
    return sprint


def ensure_card(board: BoardProject, sprint: BoardSprint, spec: dict) -> BoardCard:
    deadline = _deadline(_today())
    todo = _column(board, "TODO")
    card = BoardCard.objects.filter(
        id_board_project=board, nm_card__startswith=spec["prefix"], ativo=True
    ).first()
    fields = dict(
        nm_card=spec["title"],
        ds_card=spec["body"].strip(),
        id_sprint=sprint,
        id_user_assignee=ASSIGNEE,
        prioridade=spec["priority"],
        labels=spec["labels"],
        nr_story_points=spec["points"],
        dt_deadline=deadline,
        updated_by=AUTHOR,
    )
    if card:
        for key, value in fields.items():
            setattr(card, key, value)
        card.save(update_fields=[*fields.keys(), "updated_at"])
        _p(f"CARD exists ({card.id_board_column.cd_column}): {card.nm_card}")
        return card

    card = BoardCard.objects.create(
        id_board_project=board,
        id_board_column=todo,
        created_by=AUTHOR,
        **fields,
    )
    _p(f"CARD created: {card.nm_card} ({card.id})")
    return card


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    board = _board()
    _p(f"Board: {board.nm_board} ({board.id}) org={board.org_id}")
    sprint = ensure_sprint(board)
    for spec in CARDS:
        card = ensure_card(board, sprint, spec)
        card.refresh_from_db()
        _p(
            f"STATUS card={card.nm_card} coluna={card.id_board_column.cd_column} "
            f"assignee={card.id_user_assignee}"
        )
    sprint.refresh_from_db()
    _p(
        f"STATUS sprint={sprint.nm_sprint} #{sprint.nr_sprint} ({sprint.status}) "
        f"{sprint.dt_inicio} .. {sprint.dt_fim}"
    )
    _p("Sprint em planning. Cards em TODO. Sem comentario de entrega.")


if __name__ == "__main__":
    main()
