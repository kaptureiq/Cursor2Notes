"""Corte de texto: o trecho entregue continua limitado e o leitor sabe o que ficou de fora."""
from __future__ import annotations

import inspect
import json
import tempfile
import unittest
from pathlib import Path

import claude_code_sessions as claude
import cursor_agent_sessions as cursor

SID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def _esperado(bruto: str, limite: int) -> tuple[str, bool, int]:
    texto = bruto.strip()
    if len(texto) <= limite:
        return texto, False, 0
    kept = texto[: limite - 1].rstrip()
    return kept + "…", True, len(texto) - len(kept)


def _grava(caminho: Path, linhas: list[dict]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        "\n".join(json.dumps(linha, ensure_ascii=False) for linha in linhas) + "\n",
        encoding="utf-8",
    )


class CorteCursorTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.user_longo = "U" * (cursor.TEXT_LIMIT - 1) + "FIMUSER"
        self.user_exato = "E" * cursor.TEXT_LIMIT
        self.comentario = "D" * (cursor.COMMENT_LIMIT - 1) + "FIMNOTA"
        self.comando = "C" * (cursor.COMMAND_LIMIT - 1) + "FIMCMD"
        self.caminho = "P" * 299 + "FIMPATH"
        linhas = [
            {
                "role": "user",
                "message": {"content": [{"type": "text", "text": "<user_query>\noi\n</user_query>"}]},
            },
            {
                "role": "user",
                "message": {
                    "content": [{"type": "text", "text": f"<user_query>\n{self.user_exato}\n</user_query>"}]
                },
            },
            {
                "role": "user",
                "message": {
                    "content": [{"type": "text", "text": f"<user_query>\n{self.user_longo}\n</user_query>"}]
                },
            },
            {
                "role": "assistant",
                "message": {
                    "content": [
                        {"type": "text", "text": "nota curta"},
                        {"type": "tool_use", "name": "Shell", "input": {"command": "dir", "description": "lista"}},
                        {
                            "type": "tool_use",
                            "name": "Shell",
                            "input": {"command": self.comando, "description": "longo"},
                        },
                        {"type": "tool_use", "name": "Read", "input": {"path": self.caminho}},
                        {"type": "tool_use", "name": "Read", "input": {"path": "readme.md"}},
                        {"type": "text", "text": self.comentario},
                    ]
                },
            },
        ]
        _grava(self.root / "proj" / "agent-transcripts" / SID / f"{SID}.jsonl", linhas)

    def tearDown(self):
        self._tmp.cleanup()

    def test_assinatura_de_clip_e_chaves_grandes(self):
        self.assertEqual(list(inspect.signature(cursor._clip).parameters), ["value", "limit"])
        self.assertIsInstance(cursor._clip("abc", 2), str)
        self.assertIn("contents", cursor._LARGE_KEYS)
        texto, cortado, omitidos = cursor._tool_summary("Custom", {"contents": "SEGREDO" * 40, "path": "a.py"})
        self.assertNotIn("SEGREDO", texto)
        self.assertIn("path=a.py", texto)
        self.assertFalse(cortado)
        self.assertEqual(omitidos, 0)

    def test_evento_acima_do_teto_marca_o_que_ficou_de_fora(self):
        detalhe = cursor.session_detail("proj", SID, root=self.root)
        eventos = detalhe["events"]
        por_marca = {
            "oi": next(e for e in eventos if e["text"] == "oi"),
            "exato": next(e for e in eventos if e["text"] == self.user_exato),
            "user": next(e for e in eventos if e["kind"] == "user" and e["text"].startswith("U")),
            "nota": next(e for e in eventos if e["text"] == "nota curta"),
            "dir": next(e for e in eventos if e["text"] == "dir"),
            "cmd": next(e for e in eventos if e["kind"] == "command" and e["text"].startswith("C")),
            "path": next(e for e in eventos if e["kind"] == "tool" and e["text"].startswith("P")),
            "readme": next(e for e in eventos if e["text"] == "readme.md"),
            "nota_longa": next(e for e in eventos if e["kind"] == "comment" and e["text"].startswith("D")),
        }
        self.assertEqual((por_marca["oi"]["cortado"], por_marca["oi"]["omitidos"]), (False, 0))
        self.assertEqual((por_marca["exato"]["cortado"], por_marca["exato"]["omitidos"]), (False, 0))
        self.assertEqual((por_marca["nota"]["cortado"], por_marca["nota"]["omitidos"]), (False, 0))
        self.assertEqual((por_marca["dir"]["cortado"], por_marca["dir"]["omitidos"]), (False, 0))
        self.assertEqual((por_marca["readme"]["cortado"], por_marca["readme"]["omitidos"]), (False, 0))
        self.assertEqual((por_marca["nota_longa"]["cortado"], por_marca["nota_longa"]["omitidos"]), (False, 0))
        self.assertIn("FIMNOTA", por_marca["nota_longa"]["text"])

        for evento, bruto, limite, marca in (
            (por_marca["user"], self.user_longo, cursor.TEXT_LIMIT, "FIMUSER"),
            (por_marca["cmd"], self.comando, cursor.COMMAND_LIMIT, "FIMCMD"),
            (por_marca["path"], self.caminho, 300, "FIMPATH"),
        ):
            texto, cortado, omitidos = _esperado(bruto, limite)
            self.assertTrue(evento["cortado"])
            self.assertEqual(evento["omitidos"], omitidos)
            self.assertEqual(evento["text"], texto)
            self.assertNotIn(marca, evento["text"])
            self.assertNotIn(marca, json.dumps({k: v for k, v in evento.items() if k != "text"}))

        sessao = cursor.list_sessions("proj", root=self.root)["sessions"][0]
        final, cortado, omitidos = _esperado(self.comentario, cursor.COMMENT_LIMIT)
        self.assertEqual(sessao["last_comment"], final)
        self.assertTrue(sessao["last_comment_cortado"])
        self.assertEqual(sessao["last_comment_omitidos"], omitidos)
        self.assertNotIn("FIMNOTA", sessao["last_comment"])
        self.assertEqual(detalhe["session"]["last_comment_omitidos"], omitidos)


class CorteClaudeCodeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pedido = "U" * (claude.TEXT_LIMIT - 1) + "FIMUSER"
        self.comentario = "D" * (claude.COMMENT_LIMIT - 1) + "FIMNOTA"
        self.comando = "C" * (claude.COMMAND_LIMIT - 1) + "FIMCMD"
        self.caminho = "P" * 294 + "FIMPATH"
        linhas = [
            {
                "type": "user",
                "message": {"role": "user", "content": "oi"},
                "timestamp": "2026-11-10T12:00:00.000Z",
                "cwd": "E:\\Github\\exemplo",
            },
            {
                "type": "user",
                "message": {"role": "user", "content": self.pedido},
                "timestamp": "2026-11-10T12:00:01.000Z",
                "cwd": "E:\\Github\\exemplo",
            },
            {
                "type": "assistant",
                "message": {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": self.comentario},
                        {"type": "tool_use", "name": "Bash", "input": {"command": self.comando, "description": "longo"}},
                        {"type": "tool_use", "name": "Bash", "input": {"command": "dir", "description": "curto"}},
                        {"type": "tool_use", "name": "Read", "input": {"file_path": self.caminho}},
                    ],
                },
                "timestamp": "2026-11-10T12:00:05.000Z",
                "cwd": "E:\\Github\\exemplo",
            },
        ]
        _grava(self.root / "proj" / f"{SID}.jsonl", linhas)

    def tearDown(self):
        self._tmp.cleanup()

    def test_evento_acima_do_teto_marca_o_que_ficou_de_fora(self):
        detalhe = claude.session_detail("proj", SID, root=self.root)
        eventos = detalhe["events"]
        curto = next(e for e in eventos if e["text"] == "oi")
        self.assertEqual((curto["cortado"], curto["omitidos"]), (False, 0))
        pedido = next(e for e in eventos if e["kind"] == "user" and e["text"].startswith("U"))
        comando = next(e for e in eventos if e["kind"] == "command" and e["text"].startswith("C"))
        ferramenta = next(e for e in eventos if e["kind"] == "tool")
        comentario = next(e for e in eventos if e["kind"] == "comment")
        self.assertEqual((comentario["cortado"], comentario["omitidos"]), (False, 0))
        self.assertIn("FIMNOTA", comentario["text"])
        for evento, bruto, limite, marca in (
            (pedido, self.pedido, claude.TEXT_LIMIT, "FIMUSER"),
            (comando, self.comando, claude.COMMAND_LIMIT, "FIMCMD"),
            (ferramenta, f"Read: {self.caminho}", 300, "FIMPATH"),
        ):
            texto, _, omitidos = _esperado(bruto, limite)
            self.assertTrue(evento["cortado"])
            self.assertEqual(evento["omitidos"], omitidos)
            self.assertEqual(evento["text"], texto)
            self.assertNotIn(marca, evento["text"])
        sessao = detalhe["session"]
        final, _, omitidos = _esperado(self.comentario, claude.COMMENT_LIMIT)
        self.assertEqual(sessao["last_comment"], final)
        self.assertTrue(sessao["last_comment_cortado"])
        self.assertEqual(sessao["last_comment_omitidos"], omitidos)
        self.assertNotIn("FIMNOTA", sessao["last_comment"])


if __name__ == "__main__":
    unittest.main()
