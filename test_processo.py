"""Roteiro: um passo por pedido, comando no passo certo e redação."""
from __future__ import annotations

import unittest
from pathlib import Path

import i18n
import redacao
from export_formats import to_markdown
from processo import agrupar_passos, to_capitulos, to_roteiro

TOKEN = "ghp_" + "a" * 36
DETALHE = {
    "session": {
        "id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        "title": "Fechar a safra",
        "started_at": "2026-11-13T14:13:20",
        "updated_at": "2026-11-13T15:00:00",
    },
    "events": [
        {"kind": "command", "text": "echo antes", "detail": "Preparar", "cwd": "E:\\trabalho"},
        {"kind": "thinking", "text": "raciocinio interno que nao entra"},
        {"kind": "user", "text": "primeiro pedido"},
        {"kind": "comment", "text": "comentario do primeiro"},
        {"kind": "tool", "tool": "Read", "text": "CORPO_DE_ARQUIVO services/api/views.py"},
        {
            "kind": "user",
            "text": "segundo pedido postgresql://app:s3cr3t@localhost:5432/banco",
        },
        {
            "kind": "command",
            "text": "psql --password=segredo -h db",
            "detail": "Consultar",
            "cwd": "E:\\dados",
        },
        {"kind": "comment", "text": f"token {TOKEN}"},
    ],
}
PASTA = {"slug": "e-trabalho", "label": "E:\\trabalho"}


class ProcessoTest(unittest.TestCase):
    def test_dois_pedidos_comando_no_passo_certo_e_redacao(self):
        passos = agrupar_passos(DETALHE["events"])
        self.assertEqual(len(passos), 3)
        self.assertIsNone(passos[0]["pedido"])
        self.assertEqual(passos[0]["eventos"][0]["text"], "echo antes")
        self.assertEqual(passos[1]["pedido"]["text"], "primeiro pedido")
        self.assertEqual([evento["kind"] for evento in passos[1]["eventos"]], ["comment", "tool"])
        self.assertIn("s3cr3t", passos[2]["pedido"]["text"])
        self.assertEqual(passos[2]["eventos"][0]["text"], "psql --password=segredo -h db")

        texto = to_roteiro(DETALHE, PASTA)
        partes = texto.split("\n## ")
        self.assertIn("# Fechar a safra", partes[0])
        self.assertIn("- Pasta: E:\\trabalho", partes[0])
        self.assertIn("- Início: 2026-11-13T14:13:20", partes[0])
        self.assertIn("- Atualizada: 2026-11-13T15:00:00", partes[0])
        self.assertEqual(len(partes), 4)

        inicial, primeiro, segundo = partes[1], partes[2], partes[3]
        self.assertIn("Passo 1", inicial)
        self.assertIn("echo antes", inicial)
        self.assertIn("Preparar", inicial)
        self.assertIn("`E:\\trabalho`", inicial)
        self.assertNotIn("primeiro pedido", inicial)
        self.assertNotIn("raciocinio interno", inicial)

        self.assertIn("Passo 2", primeiro)
        self.assertIn("> primeiro pedido", primeiro)
        self.assertIn("> comentario do primeiro", primeiro)
        self.assertNotIn("psql", primeiro)
        self.assertNotIn("echo antes", primeiro)
        self.assertNotIn("CORPO_DE_ARQUIVO", primeiro)
        self.assertNotIn("raciocinio interno", primeiro)

        self.assertIn("Passo 3", segundo)
        self.assertIn("postgresql://app:[REDIGIDO]@localhost:5432/banco", segundo)
        self.assertIn("psql --password=[REDIGIDO] -h db", segundo)
        self.assertIn("Consultar", segundo)
        self.assertIn("`E:\\dados`", segundo)
        self.assertIn("[REDIGIDO]", segundo)
        self.assertNotIn("s3cr3t", segundo)
        self.assertNotIn("segredo", segundo)
        self.assertNotIn(TOKEN, segundo)
        self.assertNotIn("raciocinio interno", texto)
        self.assertNotIn("CORPO_DE_ARQUIVO", texto)

        self.assertIn("s3cr3t", DETALHE["events"][5]["text"])
        self.assertIn("segredo", DETALHE["events"][6]["text"])
        self.assertIn(TOKEN, DETALHE["events"][7]["text"])

        completo = to_markdown(DETALHE, PASTA)
        self.assertIn("primeiro pedido", completo)
        self.assertIn("segundo pedido", completo)
        self.assertIn("echo antes", completo)
        self.assertIn("psql --password=segredo -h db", completo)
        self.assertIn("raciocinio interno que nao entra", completo)
        self.assertIn("CORPO_DE_ARQUIVO services/api/views.py", completo)

    def test_rotulos_nos_seis_idiomas(self):
        chaves = (
            "roteiro.botao",
            "roteiro.pasta",
            "roteiro.inicio",
            "roteiro.atualizada",
            "roteiro.passo",
            "roteiro.pedido",
            "roteiro.comando",
            "roteiro.comentario",
        )
        for chave in chaves:
            self.assertEqual(len(i18n.CATALOGO[chave]), 6, chave)
        ingles = to_roteiro(DETALHE, PASTA, idioma="en")
        self.assertIn("## Step 1", ingles)
        self.assertIn("**Request**", ingles)
        self.assertIn("**Command**", ingles)
        self.assertIn("**Comment**", ingles)
        self.assertEqual(i18n.texto("pt-BR", "roteiro.botao"), "Roteiro")
        self.assertEqual(i18n.texto("es", "roteiro.botao"), "Guion")
        self.assertEqual(i18n.texto("fr", "roteiro.botao"), "Scénario")
        self.assertEqual(i18n.texto("fr-CA", "roteiro.botao"), "Canevas")
        self.assertEqual(i18n.texto("de", "roteiro.botao"), "Ablauf")



def _capitulos(texto: str) -> list[str]:
    bruto = texto.strip().split("\n## ")
    saida = []
    for indice, parte in enumerate(bruto):
        if indice == 0:
            saida.append(parte if parte.startswith("## ") else "## " + parte)
        else:
            saida.append("## " + parte)
    return saida


DOIS = {
    "session": {"id": "11111111-2222-3333-4444-555555555555", "title": "Dois pedidos"},
    "events": [
        {"kind": "user", "text": "abrir o silo"},
        {"kind": "comment", "text": "comentario do silo"},
        {"kind": "command", "text": "dir silo", "detail": "Listar", "cwd": "E:\\silo"},
        {"kind": "tool", "tool": "Read", "text": "NOTA_SILO"},
        {"kind": "thinking", "text": "pensamento do silo"},
        {"kind": "user", "text": "fechar o armazem\ncom cuidado"},
        {"kind": "thinking", "text": "pensamento do armazem"},
        {"kind": "tool", "tool": "Grep", "text": "NOTA_ARMAZEM"},
        {"kind": "command", "text": "psql --password=segredo -h db", "detail": "Fechar", "cwd": "E:\\armazem"},
        {"kind": "comment", "text": "comentario do armazem"},
    ],
}


class CapitulosTest(unittest.TestCase):
    def test_dois_capitulos_sem_vazar_evento(self):
        texto = to_capitulos(DOIS, PASTA)
        partes = _capitulos(texto)
        self.assertEqual(len(partes), 2)
        silo, armazem = partes
        self.assertTrue(silo.startswith("## abrir o silo"))
        self.assertIn("comentario do silo", silo)
        self.assertIn("dir silo", silo)
        self.assertIn("Listar", silo)
        self.assertIn("`E:\\silo`", silo)
        self.assertIn("NOTA_SILO", silo)
        self.assertIn("`Read`", silo)
        self.assertLess(silo.index("comentario do silo"), silo.index("dir silo"))
        self.assertLess(silo.index("dir silo"), silo.index("NOTA_SILO"))
        self.assertNotIn("fechar o armazem", silo)
        self.assertNotIn("NOTA_ARMAZEM", silo)
        self.assertNotIn("comentario do armazem", silo)
        self.assertNotIn("pensamento do silo", silo)
        self.assertNotIn("com cuidado", silo)

        self.assertTrue(armazem.startswith("## fechar o armazem"))
        self.assertNotIn("com cuidado", armazem)
        self.assertIn("NOTA_ARMAZEM", armazem)
        self.assertIn("`Grep`", armazem)
        self.assertIn("psql --password=segredo -h db", armazem)
        self.assertIn("comentario do armazem", armazem)
        self.assertLess(armazem.index("NOTA_ARMAZEM"), armazem.index("psql"))
        self.assertLess(armazem.index("psql"), armazem.index("comentario do armazem"))
        self.assertNotIn("comentario do silo", armazem)
        self.assertNotIn("dir silo", armazem)
        self.assertNotIn("NOTA_SILO", armazem)
        self.assertNotIn("pensamento do armazem", armazem)
        self.assertNotIn("pensamento", texto)

        completo = to_markdown(DOIS, PASTA)
        self.assertIn("pensamento do silo", completo)
        self.assertIn("pensamento do armazem", completo)
        self.assertIn("NOTA_SILO", completo)
        self.assertIn("NOTA_ARMAZEM", completo)

    def test_passo_sem_pedido(self):
        detalhe = {
            "events": [
                {"kind": "command", "text": "echo antes"},
                {"kind": "thinking", "text": "nao entra"},
                {"kind": "user", "text": "primeiro"},
                {"kind": "comment", "text": "depois"},
            ]
        }
        partes = _capitulos(to_capitulos(detalhe, PASTA))
        self.assertEqual(len(partes), 2)
        self.assertIn("(antes do primeiro pedido)", partes[0])
        self.assertIn("echo antes", partes[0])
        self.assertNotIn("nao entra", partes[0])
        self.assertNotIn("depois", partes[0])
        self.assertNotIn("## primeiro", partes[0])
        self.assertTrue(partes[1].startswith("## primeiro"))
        self.assertIn("depois", partes[1])
        self.assertNotIn("echo antes", partes[1])

    def test_download_redige_e_tela_nao(self):
        tela = to_capitulos(DETALHE, PASTA)
        self.assertIn("s3cr3t", tela)
        self.assertIn("segredo", tela)
        self.assertIn(TOKEN, tela)
        self.assertNotIn("raciocinio interno", tela)
        baixado = to_capitulos(redacao.redact_detail(DETALHE, redacao.load_rules()), PASTA)
        self.assertNotIn("s3cr3t", baixado)
        self.assertNotIn("segredo", baixado)
        self.assertNotIn(TOKEN, baixado)
        self.assertIn("[REDIGIDO]", baixado)
        self.assertNotIn("raciocinio interno", baixado)
        self.assertIn("s3cr3t", DETALHE["events"][5]["text"])
        self.assertIn(TOKEN, DETALHE["events"][7]["text"])

    def test_app_redige_so_o_download(self):
        fonte = Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        inicio = fonte.index("def cached_capitulos")
        fim = fonte.index("def load_temas", inicio)
        corpo = fonte[inicio:fim]
        self.assertLess(corpo.index("redacao.redact_detail"), corpo.index("processo.to_capitulos"))
        self.assertIn("True", corpo)
        render = fonte[fonte.index("def _render_detail"):fonte.index("def _export_bar")]
        self.assertIn("to_capitulos", render)
        self.assertNotIn("redact", render)
        self.assertNotIn("download_button", render)
        self.assertNotIn("gravar", render.lower())
        barra = fonte[fonte.index("def _export_bar"):fonte.index("def _obsidian_conversa")]
        self.assertIn("roteiro.botao", barra)
        self.assertIn("capitulos.botao", barra)

    def test_rotulos_capitulos_nos_seis_idiomas(self):
        chaves = ("vista.capitulos", "capitulos.botao", "capitulos.antes", "capitulos.ferramenta")
        for chave in chaves:
            self.assertEqual(len(i18n.CATALOGO[chave]), 6, chave)
        ingles = to_capitulos(DOIS, PASTA, idioma="en")
        self.assertIn("**Tool**", ingles)
        self.assertIn("**Command**", ingles)
        self.assertIn("**Comment**", ingles)
        self.assertEqual(i18n.texto("pt-BR", "capitulos.botao"), "Capítulos")
        self.assertEqual(i18n.texto("en", "vista.capitulos"), "Chapters")
        self.assertEqual(i18n.texto("es", "capitulos.botao"), "Capítulos")
        self.assertEqual(i18n.texto("fr", "capitulos.botao"), "Chapitres")
        self.assertEqual(i18n.texto("fr-CA", "capitulos.botao"), "Chapitres")
        self.assertEqual(i18n.texto("de", "capitulos.botao"), "Kapitel")
        self.assertEqual(i18n.texto("pt-BR", "capitulos.antes"), "(antes do primeiro pedido)")
        self.assertEqual(i18n.texto("de", "capitulos.ferramenta"), "Werkzeug")


if __name__ == "__main__":
    unittest.main()
