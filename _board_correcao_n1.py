"""Acrescenta a correção do card [N1]. Não move para DONE."""
from __future__ import annotations

import os
import sys
from pathlib import Path

API = Path(r"E:\Github\KaptureBOARD\services\board_api")
sys.path.insert(0, str(API))
os.chdir(API)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "kaptureboard.settings")

import django

django.setup()

from kaptureboard_standalone.models import BoardCard, BoardCardComment, BoardProject, BoardSprint  # noqa: E402

ORG = "kaptureiq"
BOARD = "cursor2notes"
SPRINT = "Novas Origens - Claude- VSCODE"
PREFIX = "[N1]"
AUTHOR = "cursor-agent-cursor2notes"
BODY = """
## Correção — conversas que estavam só no LevelDB

### Raciocínio
1. O leitor abria só os blobs externos do IndexedDB. Neste computador isso mostrava 2 conversas.
2. As outras cópias com texto estão na tabela LevelDB e no registro `.log` do mesmo diretório. A cópia com mais mensagens prevalece. Um resumo sem a árvore de mensagens não vira sessão.
3. O cache local não diz a qual projeto cada conversa pertence. A interface só guarda quais pastas de projeto estão abertas, sem nome e sem a lista de conversas. Conversa de projeto que o aplicativo não baixou para este computador não está no disco.

### Arquivos atualizados
- `claude_app_sessions.py` — lê a tabela e o registro do LevelDB, além dos blobs
- `test_claude_app.py` — tabela temporária com duas conversas, um resumo sem texto e um registro `.log`

### Erros e correções
`python -m unittest discover -p "test_*.py"`: 50 testes, OK. A origem Claude passou a listar 14 conversas com texto, numa única pasta. O conteúdo das conversas não foi impresso.
""".strip()

board = BoardProject.objects.get(org_id=ORG, nm_board__iexact=BOARD, ativo=True)
sprint = BoardSprint.objects.get(id_board_project=board, nm_sprint=SPRINT, ativo=True)
card = BoardCard.objects.get(id_board_project=board, nm_card__startswith=PREFIX, ativo=True)
existe = BoardCardComment.objects.filter(
    id_board_card=card, created_by=AUTHOR, body__startswith="## Correção", ativo=True
).exists()
if not existe:
    BoardCardComment.objects.create(
        id_board_card=card, body=BODY, created_by=AUTHOR, updated_by=AUTHOR
    )
    print("comentario criado")
else:
    print("comentario ja existe")
card.refresh_from_db()
print(f"sprint={sprint.status} card={card.nm_card} coluna={card.id_board_column.cd_column}")
