"""Exportação local de uma conversa, sem Streamlit."""
from __future__ import annotations

import unittest

import i18n

from export_formats import build_download, events_html, file_stem, to_html, to_markdown, to_obsidian, to_pdf

DETAIL = {
    "session": {
        "id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        "title": "Avaliar <safra> do clima",
        "started_at": "2026-11-13T14:13:20",
        "updated_at": "2026-11-13T15:00:00",
        "last_comment": "Janela operacional revisada.",
        "truncated": False,
    },
    "events": [
        {"seq": 1, "kind": "user", "text": "Liste os talhões<script>", "at": "2026-11-13T14:13:20"},
        {
            "seq": 2,
            "kind": "command",
            "tool": "Shell",
            "text": "Get-ChildItem E:\\dados\\" + ("X" * 400),
            "detail": "Listar dados",
            "cwd": "E:\\Github\\meu-projeto",
        },
        {"seq": 3, "kind": "comment", "text": "Encontrei a view exemplo.v_resumo."},
        {"seq": 4, "kind": "tool", "tool": "Read", "text": "services\\api\\views.py"},
    ],
}
FOLDER = {"slug": "e-Github-meu-projeto", "label": "E:\\Github\\meu-projeto", "sessions": 7}


class ExportFormatsTest(unittest.TestCase):
    def test_filename_drops_forbidden_characters(self):
        self.assertEqual(file_stem('a/b:c*?"<>|', "12345678-rest"), "a-b-c (12345678)")

    def test_markdown_quotes_the_request_and_indents_the_command(self):
        text = to_markdown(DETAIL, FOLDER)
        self.assertIn("# Avaliar <safra> do clima", text)
        self.assertIn("E:\\Github\\meu-projeto", text)
        self.assertIn("> Liste os talhões<script>", text)
        self.assertIn("    Get-ChildItem E:\\dados", text)
        self.assertIn("## Comentário final", text)

    def test_html_escapes_markup(self):
        text = to_html(DETAIL, FOLDER)
        self.assertIn("&lt;script&gt;", text)
        self.assertIn("&lt;safra&gt;", text)
        self.assertNotIn("<script>", text)
        self.assertIn("<pre>Get-ChildItem", text)

    def test_pdf_is_a_real_document(self):
        data = to_pdf(DETAIL, FOLDER)
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertGreater(len(data), 800)

    def test_download_names(self):
        html_data, html_name, html_mime = build_download(DETAIL, FOLDER, "html")
        md_data, md_name, md_mime = build_download(DETAIL, FOLDER, "markdown")
        pdf_data, pdf_name, pdf_mime = build_download(DETAIL, FOLDER, "pdf")
        self.assertTrue(html_name.endswith(".html") and html_mime == "text/html")
        self.assertTrue(md_name.endswith(".md") and md_mime == "text/markdown")
        self.assertTrue(pdf_name.endswith(".pdf") and pdf_mime == "application/pdf")
        self.assertIn(b"talh", html_data)
        self.assertIn("talh".encode(), md_data)
        self.assertTrue(pdf_data.startswith(b"%PDF"))



AGENT_A = "11111111-aaaa-bbbb-cccc-dddddddddddd"
AGENT_B = "22222222-aaaa-bbbb-cccc-dddddddddddd"
ROTULOS = {
    "pt-BR": "Agente auxiliar",
    "en": "Helper agent",
    "es": "Agente auxiliar",
    "fr": "Agent auxiliaire",
    "fr-CA": "Agent auxiliaire",
    "de": "Hilfsagent",
}


def _texto_pdf(dados: bytes) -> str:
    from pypdf import PdfReader
    import io

    return "\n".join(pagina.extract_text() or "" for pagina in PdfReader(io.BytesIO(dados)).pages)


class ApendiceAgentesTest(unittest.TestCase):
    def _detail(self):
        return {
            "session": {
                "id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
                "title": "Fio e apendice",
                "started_at": "2026-11-13T14:13:20",
                "updated_at": "2026-11-13T15:00:00",
            },
            "events": [
                {"seq": 1, "kind": "user", "text": "pedido do fio"},
                {
                    "seq": 2,
                    "kind": "command",
                    "tool": "Shell",
                    "text": "comando-do-agente-a",
                    "subagent": AGENT_A,
                },
                {"seq": 3, "kind": "comment", "text": "comentario ainda no fio"},
                {
                    "seq": 4,
                    "kind": "subagent",
                    "tool": "subagent",
                    "text": AGENT_B,
                    "detail": "Agente auxiliar desta tela",
                },
                {"seq": 5, "kind": "comment", "text": "comentario-do-agente-b", "subagent": AGENT_B},
                {"seq": 6, "kind": "comment", "text": "segundo-do-agente-a", "subagent": AGENT_A},
                {
                    "seq": 7,
                    "kind": "subagent",
                    "tool": "invoke_subagent",
                    "text": "prompt do fio",
                    "detail": "explorador",
                },
            ],
        }

    def _fio(self, texto: str, marca: str) -> str:
        pos = texto.index(marca)
        return texto[:pos]

    def test_markdown_separa_dois_agentes_e_mantem_o_fio(self):
        texto = to_markdown(self._detail(), FOLDER)
        fio = self._fio(texto, f"## Agente auxiliar {AGENT_A}")
        self.assertIn("pedido do fio", fio)
        self.assertLess(fio.index("pedido do fio"), fio.index("comentario ainda no fio"))
        self.assertLess(fio.index("comentario ainda no fio"), fio.index("prompt do fio"))
        self.assertNotIn(AGENT_A, fio)
        self.assertNotIn(AGENT_B, fio)
        self.assertNotIn("comando-do-agente-a", fio)
        self.assertNotIn("comentario-do-agente-b", fio)
        resto = texto[len(fio):]
        self.assertLess(resto.index("comando-do-agente-a"), resto.index("segundo-do-agente-a"))
        self.assertLess(resto.index("segundo-do-agente-a"), resto.index(f"## Agente auxiliar {AGENT_B}"))
        bloco_b = resto[resto.index(f"## Agente auxiliar {AGENT_B}"):]
        self.assertLess(bloco_b.index("Agente auxiliar desta tela"), bloco_b.index("comentario-do-agente-b"))
        self.assertEqual(texto.count("comando-do-agente-a"), 1)
        self.assertEqual(texto.count("comentario ainda no fio"), 1)
        self.assertEqual(texto.count("prompt do fio"), 1)

    def test_html_pdf_e_obsidian_repetem_a_mesma_ordem(self):
        detalhe = self._detail()
        html = to_html(detalhe, FOLDER)
        self.assertIn(f'<h2 class="apendice">Agente auxiliar {AGENT_A}</h2>', html)
        self.assertIn(f'<h2 class="apendice">Agente auxiliar {AGENT_B}</h2>', html)
        fio = self._fio(html, f'<h2 class="apendice">Agente auxiliar {AGENT_A}</h2>')
        self.assertIn("pedido do fio", fio)
        self.assertIn("comentario ainda no fio", fio)
        self.assertIn("prompt do fio", fio)
        self.assertNotIn("comando-do-agente-a", fio)
        self.assertEqual(html.count("comando-do-agente-a"), 1)
        self.assertLess(html.index("comando-do-agente-a"), html.index("segundo-do-agente-a"))
        self.assertLess(html.index("segundo-do-agente-a"), html.index(AGENT_B))

        nota = to_obsidian(detalhe, FOLDER, voltar_indice=True)
        self.assertLess(nota.index("[[indice]]"), nota.index("## Conversa"))
        fio_nota = self._fio(nota, f"## Agente auxiliar {AGENT_A}")
        self.assertIn("[[indice]]", fio_nota)
        self.assertIn("comentario ainda no fio", fio_nota)
        self.assertNotIn("comando-do-agente-a", fio_nota)
        self.assertIn("> [!example]", nota)
        self.assertEqual(nota.count("comando-do-agente-a"), 1)
        self.assertLess(nota.index("comando-do-agente-a"), nota.index(f"## Agente auxiliar {AGENT_B}"))

        pdf = _texto_pdf(to_pdf(detalhe, FOLDER))
        fio_pdf = self._fio(pdf, f"Agente auxiliar {AGENT_A}")
        self.assertIn("pedido do fio", fio_pdf)
        self.assertIn("comentario ainda no fio", fio_pdf)
        self.assertIn("prompt do fio", fio_pdf)
        self.assertNotIn("comando-do-agente-a", fio_pdf)
        self.assertLess(pdf.index("comando-do-agente-a"), pdf.index("segundo-do-agente-a"))
        self.assertLess(pdf.index("segundo-do-agente-a"), pdf.index(f"Agente auxiliar {AGENT_B}"))
        self.assertLess(pdf.index("Agente auxiliar desta tela"), pdf.index("comentario-do-agente-b"))

    def test_rotulo_do_apendice_segue_o_idioma_e_o_id_fica(self):
        self.assertEqual(tuple(i18n.IDIOMAS), tuple(ROTULOS))
        self.assertEqual(len(i18n.CATALOGO["export.apendice"]), 6)
        for codigo, rotulo in ROTULOS.items():
            self.assertEqual(i18n.texto(codigo, "export.apendice"), rotulo)
            texto = to_markdown(self._detail(), FOLDER, idioma=codigo)
            self.assertIn(f"## {rotulo} {AGENT_A}", texto)
            self.assertIn(f"## {rotulo} {AGENT_B}", texto)

    def test_tela_mantem_a_ordem_original(self):
        eventos = self._detail()["events"]
        tela = events_html(eventos)
        self.assertNotIn("<h2", tela)
        self.assertLess(tela.index("pedido do fio"), tela.index("comando-do-agente-a"))
        self.assertLess(tela.index("comando-do-agente-a"), tela.index("comentario ainda no fio"))
        self.assertLess(tela.index("comentario ainda no fio"), tela.index("comentario-do-agente-b"))
        self.assertLess(tela.index("comentario-do-agente-b"), tela.index("segundo-do-agente-a"))
        self.assertLess(tela.index("segundo-do-agente-a"), tela.index("prompt do fio"))

    def test_indice_do_vault_nao_recebe_o_apendice(self):
        import tempfile
        from pathlib import Path

        import obsidian_vault

        with tempfile.TemporaryDirectory() as pasta:
            vault = Path(pasta) / "Vault"
            (vault / ".obsidian").mkdir(parents=True)
            nota = obsidian_vault.gravar_nota(vault, self._detail(), {**FOLDER, "fonte": "cursor"})
            corpo = nota.arquivo.read_text(encoding="utf-8")
            self.assertIn("[[indice]]", corpo)
            self.assertIn(f"## Agente auxiliar {AGENT_A}", corpo)
            indice = (nota.arquivo.parent / "indice.md").read_text(encoding="utf-8")
            self.assertIn(f"[[{nota.arquivo.stem}]]", indice)
            self.assertNotIn(AGENT_A, indice)
            self.assertNotIn("comando-do-agente-a", indice)
            self.assertNotIn("## Agente auxiliar", indice)

class AvisoCorteExportTest(unittest.TestCase):
    def _detail(self):
        return {
            "session": {
                "id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
                "title": "Corte visivel",
                "last_comment": "comentario limitado",
                "last_comment_cortado": True,
                "last_comment_omitidos": 42,
            },
            "events": [
                {"seq": 1, "kind": "comment", "text": "comentario inteiro", "cortado": False, "omitidos": 0},
                {
                    "seq": 2,
                    "kind": "comment",
                    "text": "trecho do agente",
                    "cortado": True,
                    "omitidos": 17,
                    "subagent": AGENT_A,
                },
            ],
        }

    def test_tela_e_quatro_exports_mostram_so_a_quantidade(self):
        resto = "RESTOOMITIDOQUE NAO PODE APARECER"
        detalhe = self._detail()
        self.assertEqual(len(i18n.CATALOGO["evento.cortado"]), 6)
        self.assertEqual(len(i18n.CATALOGO["export.apendice"]), 6)
        aviso_17 = i18n.texto("pt-BR", "evento.cortado", n=17)
        aviso_42 = i18n.texto("pt-BR", "evento.cortado", n=42)
        md = to_markdown(detalhe, FOLDER)
        html = to_html(detalhe, FOLDER)
        nota = to_obsidian(detalhe, FOLDER)
        pdf = _texto_pdf(to_pdf(detalhe, FOLDER))
        tela = events_html(detalhe["events"])
        for saida in (md, html, nota, pdf, tela):
            self.assertNotIn(resto, saida)
            self.assertIn("trecho do agente", saida)
        for saida in (md, html, nota):
            self.assertIn(aviso_17, saida)
            self.assertIn(aviso_42, saida)
        self.assertLess(md.index(f"## Agente auxiliar {AGENT_A}"), md.index(aviso_17))
        self.assertLess(nota.index(f"## Agente auxiliar {AGENT_A}"), nota.index(aviso_17))
        self.assertLess(html.index(f'class="apendice">Agente auxiliar {AGENT_A}'), html.index(aviso_17))
        self.assertIn(aviso_17, pdf)
        self.assertIn(aviso_42, pdf)
        self.assertLess(pdf.index(f"Agente auxiliar {AGENT_A}"), pdf.index("17"))
        artigos = tela.split("<article")
        self.assertNotIn("corte", artigos[1])
        self.assertIn(aviso_17, artigos[2])
        ingles = to_markdown(detalhe, FOLDER, idioma="en")
        self.assertIn(i18n.texto("en", "evento.cortado", n=17), ingles)
        self.assertIn(i18n.texto("de", "evento.cortado", n=17), to_obsidian(detalhe, FOLDER, idioma="de"))
        self.assertIn("> " + aviso_17, nota)


if __name__ == "__main__":
    unittest.main()
