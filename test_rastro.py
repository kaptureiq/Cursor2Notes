"""Rastro de operações: verbos, ordem e ausência de corpo de arquivo."""
from __future__ import annotations

import unittest

import i18n
import redacao
from cursor_agent_sessions import _tool_event
from rastro import to_rastro

CORPO = "CORPO_QUE_NAO_PODE_APARECER\n" + ("Z" * 500)
DIFF = "DIFF_QUE_NAO_PODE_APARECER\n" + ("D" * 400)
NOVO = "NEW_STRING_QUE_NAO_PODE_APARECER\n" + ("N" * 400)
CONTEUDO = "CONTENTS_QUE_NAO_PODE_APARECER\n" + ("C" * 400)


def _evento(nome: str, entrada: dict) -> dict:
    evento = _tool_event({"name": nome, "input": entrada}, "")
    evento["contents"] = CONTEUDO
    evento["new_string"] = NOVO
    evento["old_string"] = CORPO
    evento["diff"] = DIFF
    return evento


class RastroTest(unittest.TestCase):
    def test_seis_verbos_na_ordem_sem_corpo(self):
        eventos = [
            {"kind": "user", "text": "pedido que nao entra"},
            _evento("Read", {"path": "a.py"}),
            {"kind": "comment", "text": "comentario que nao entra"},
            _evento("Grep", {"pattern": "def main", "path": "src"}),
            {"kind": "thinking", "text": "pensamento que nao entra"},
            _evento(
                "Shell",
                {
                    "command": "git status\nsegunda linha que nao entra",
                    "working_directory": r"E:\repo",
                    "description": "descricao que nao entra",
                },
            ),
            _evento("Write", {"path": "b.py", "contents": CONTEUDO}),
            _evento("StrReplace", {"path": "c.py", "old_string": CORPO, "new_string": NOVO}),
            _evento("Delete", {"path": "d.py"}),
            _evento("Glob", {"glob_pattern": "*.py", "target_directory": "src"}),
            _evento("WebSearch", {"search_term": "cursor rastro"}),
        ]
        texto = to_rastro({"session": {"title": "Sprint"}, "events": eventos}, {"label": r"E:\repo"})
        operacoes = [
            linha
            for linha in texto.splitlines()
            if linha.startswith("- ") and not linha.startswith("- Folder:")
        ]
        self.assertEqual(
            operacoes,
            [
                "- leu `a.py`",
                "- buscou `def main` em `src`",
                r"- executou `git status` em `E:\repo`",
                "- gravou `b.py`",
                "- substituiu `c.py`",
                "- apagou `d.py`",
                "- buscou `*.py` em `src`",
                "- WebSearch `search_term=cursor rastro`",
            ],
        )
        for proibido in (
            CORPO,
            DIFF,
            NOVO,
            CONTEUDO,
            "CORPO_QUE_NAO_PODE_APARECER",
            "DIFF_QUE_NAO_PODE_APARECER",
            "NEW_STRING_QUE_NAO_PODE_APARECER",
            "CONTENTS_QUE_NAO_PODE_APARECER",
            "pedido que nao entra",
            "comentario que nao entra",
            "pensamento que nao entra",
            "segunda linha que nao entra",
            "descricao que nao entra",
        ):
            self.assertNotIn(proibido, texto)

    def test_segredo_no_comando_sai_redigido_e_o_original_fica(self):
        detalhe = {
            "session": {"title": "banco"},
            "events": [
                {
                    "kind": "command",
                    "tool": "Shell",
                    "text": "psql --password=xyz -h db",
                    "cwd": r"E:\db",
                }
            ],
        }
        limpo = redacao.redact_detail(detalhe, redacao.load_rules())
        texto = to_rastro(limpo, {"slug": "pasta"})
        self.assertIn("executou `psql --password=[REDIGIDO] -h db`", texto)
        self.assertNotIn("xyz", texto)
        self.assertIn("xyz", detalhe["events"][0]["text"])

    def test_rotulos_em_seis_idiomas(self):
        self.assertEqual(len(i18n.CATALOGO["rastro.botao"]), 6)
        self.assertEqual(i18n.texto("pt-BR", "rastro.botao"), "Rastro")
        self.assertEqual(i18n.texto("en", "rastro.botao"), "Trace")
        self.assertEqual(i18n.texto("es", "rastro.botao"), "Rastro")
        self.assertEqual(i18n.texto("fr", "rastro.botao"), "Trace")
        self.assertEqual(i18n.texto("fr-CA", "rastro.botao"), "Trace")
        self.assertEqual(i18n.texto("de", "rastro.botao"), "Spur")


if __name__ == "__main__":
    unittest.main()