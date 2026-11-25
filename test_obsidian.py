"""Gravação de uma conversa num vault temporário do Obsidian."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import export_formats
import metadados
import obsidian_vault
from export_formats import to_markdown
from obsidian_vault import VaultError

DETAIL = {
    "session": {
        "id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        "title": "Avaliar a safra",
        "started_at": "2026-11-13T14:13:20",
        "updated_at": "2026-11-13T15:00:00",
        "last_comment": "Janela revisada.",
    },
    "events": [
        {"seq": 1, "kind": "user", "text": "password=supersegredo"},
        {"seq": 2, "kind": "command", "text": "psql postgresql://u:SEGREDO9@h/db"},
    ],
}
FOLDER = {"slug": "e-Github-meu-projeto", "label": "E:\\Github\\meu-projeto", "fonte": "cursor"}


class ObsidianVaultTest(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.raiz = Path(self.pasta.name)
        self.vault = self.raiz / "Meu Vault"
        (self.vault / ".obsidian").mkdir(parents=True)
        self.config = self.raiz / "export.json"
        self.config.write_text(
            json.dumps({"_comentario": "pdf", "cabecalho": "Cliente", "logo": ""}) + "\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.pasta.cleanup()

    def test_grava_um_markdown_na_subpasta_da_origem(self):
        nota = obsidian_vault.gravar_nota(self.vault, DETAIL, FOLDER, ["safra"], True)
        notas = [caminho for caminho in self.vault.rglob("*.md") if caminho.name != "indice.md"]
        self.assertEqual(notas, [nota.arquivo])
        self.assertEqual(
            nota.arquivo.parent,
            self.vault / "Cursor2Notes" / "Cursor" / "E-Github-meu-projeto",
        )
        texto = nota.arquivo.read_text(encoding="utf-8")
        self.assertIn('origem: "Cursor"', texto)
        self.assertIn("[[indice]]", texto)
        indice = (nota.arquivo.parent / "indice.md").read_text(encoding="utf-8")
        self.assertIn(f"[[{nota.arquivo.stem}]]", indice)
        self.assertIn("★", indice)
        self.assertIn("#safra", indice)
        self.assertIn("favorita: true", texto)
        self.assertIn("safra", texto)
        self.assertIn("[REDIGIDO]", texto)
        self.assertNotIn("supersegredo", texto)
        self.assertNotIn("SEGREDO9", texto)
        self.assertIn("obsidian://open?vault=Meu%20Vault&file=", nota.uri)
        self.assertIn("Cursor2Notes/Cursor/E-Github-meu-projeto/", nota.uri)
        self.assertEqual(export_formats.configuracao_pdf(self.config)["cabecalho"], "Cliente")

    def test_caminho_salvo_reaparece(self):
        obsidian_vault.salvar_caminho(str(self.vault.resolve()), self.config)
        self.assertEqual(obsidian_vault.caminho_salvo(self.config), str(self.vault.resolve()))
        dados = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(dados["cabecalho"], "Cliente")
        self.assertEqual(dados["_comentario"], "pdf")
        self.assertEqual(export_formats.configuracao_pdf(self.config)["cabecalho"], "Cliente")

    def test_pasta_invalida_nao_cria_arquivo(self):
        with self.assertRaises(VaultError) as vazio:
            obsidian_vault.validar_vault("  ")
        self.assertEqual(vazio.exception.codigo, "vazio")
        with self.assertRaises(VaultError) as ausente:
            obsidian_vault.validar_vault(str(self.raiz / "nao-existe"))
        self.assertEqual(ausente.exception.codigo, "inexistente")
        sem = self.raiz / "sem-vault"
        sem.mkdir()
        with self.assertRaises(VaultError) as marker:
            obsidian_vault.validar_vault(str(sem))
        self.assertEqual(marker.exception.codigo, "sem_obsidian")
        self.assertEqual(list(self.vault.rglob("*.md")), [])
        self.assertEqual(list(sem.rglob("*.md")), [])

    def test_callouts_ficam_no_vault_e_fora_do_download(self):
        detalhe = {
            "session": {"id": "cccccccc-1111-2222-3333-444444444444", "title": "Callout", "updated_at": "2026-11-25"},
            "events": [
                {"seq": 1, "kind": "user", "text": "pedido"},
                {"seq": 2, "kind": "command", "text": "linha um\nlinha dois"},
                {"seq": 3, "kind": "comment", "text": "comentario"},
            ],
        }
        nota = obsidian_vault.gravar_nota(self.vault, detalhe, FOLDER)
        texto = nota.arquivo.read_text(encoding="utf-8")
        self.assertEqual(texto.count("[!quote]"), 1)
        self.assertEqual(texto.count("[!example]"), 1)
        self.assertEqual(texto.count("[!note]"), 1)
        self.assertIn("> linha um\n> linha dois", texto)
        download = to_markdown(detalhe, FOLDER)
        self.assertNotIn("[!", download)

    def test_download_markdown_nao_grava_no_vault_nem_traz_origem(self):
        texto = to_markdown(DETAIL, FOLDER, ["safra"], True)
        self.assertNotIn('"origem"', texto)
        self.assertEqual(list(self.vault.rglob("*.md")), [])
        dados, nome, mime = export_formats.build_download(DETAIL, FOLDER, "markdown", ["safra"], True)
        self.assertTrue(nome.endswith(".md"))
        self.assertEqual(mime, "text/markdown")
        self.assertNotIn(b'"origem"', dados)
        self.assertEqual(list(self.vault.rglob("*.md")), [])

    def test_pasta_so_grava_de_novo_o_que_mudou(self):
        store = {"conversas": {}}
        primeira = (
            {"id": DETAIL["session"]["id"], "updated_at": "2026-11-13T15:00:00"},
            DETAIL,
        )
        outra_id = "bbbbbbbb-cccc-dddd-eeee-ffffffffffff"
        segunda = (
            {"id": outra_id, "updated_at": "2026-11-20"},
            {"session": {"id": outra_id, "title": "Outra", "updated_at": "2026-11-20"}, "events": [{"seq": 1, "kind": "user", "text": "oi"}]},
        )
        gravados, puladas, protegidas = obsidian_vault.gravar_pasta(self.vault, FOLDER, [primeira, segunda], store, True)
        self.assertEqual(len(gravados), 2)
        self.assertEqual(puladas, 0)
        self.assertEqual(protegidas, [])
        self.assertEqual(len([p for p in self.vault.rglob("*.md") if p.name != "indice.md"]), 2)
        for chave, fmt, atualizada in gravados:
            metadados.registrar_exportacao(store, chave, fmt, atualizada)
        chave = metadados.chave(FOLDER["slug"], DETAIL["session"]["id"])
        metadados.registrar_exportacao(store, chave, "md", "2026-11-01")
        nota = next(self.vault.rglob("*Avaliar*"))
        nota.write_text(nota.read_text(encoding="utf-8") + "\neditado\n", encoding="utf-8")
        de_novo, puladas, protegidas = obsidian_vault.gravar_pasta(self.vault, FOLDER, [primeira, segunda], store, True)
        self.assertEqual(de_novo, [])
        self.assertEqual(puladas, 2)
        self.assertEqual(protegidas, [])
        self.assertIn("editado", nota.read_text(encoding="utf-8"))
        self.assertEqual(metadados.obter(store, chave)["exportadas"]["md"], "2026-11-01")
        self.assertEqual(metadados.obter(store, chave)["exportadas"]["obsidian"], "2026-11-13T15:00:00")
        nomes = sorted(p.name for p in self.vault.rglob("*.md"))
        obsidian_vault.gravar_pasta(self.vault, FOLDER, [], store, False)
        self.assertEqual(sorted(p.name for p in self.vault.rglob("*.md")), nomes)

    def test_indice_e_protecao_da_nota_editada(self):
        nota = obsidian_vault.gravar_nota(self.vault, DETAIL, FOLDER, ["safra"], True)
        self.assertIn("[[indice]]", nota.arquivo.read_text(encoding="utf-8"))
        nota.arquivo.write_text(nota.arquivo.read_text(encoding="utf-8") + "\nmanual\n", encoding="utf-8")
        protegida = obsidian_vault.gravar_nota(
            self.vault, DETAIL, FOLDER, ["safra"], True, sobrescrever=False, hash_anterior=nota.hash_gerado
        )
        self.assertTrue(protegida.protegida)
        self.assertIn("manual", nota.arquivo.read_text(encoding="utf-8"))
        substituida = obsidian_vault.gravar_nota(
            self.vault, DETAIL, FOLDER, ["safra"], True, sobrescrever=True, hash_anterior=nota.hash_gerado
        )
        self.assertFalse(substituida.protegida)
        self.assertNotIn("manual", nota.arquivo.read_text(encoding="utf-8"))
        indice = nota.arquivo.parent / "indice.md"
        indice.write_text("editado pelo usuario\n", encoding="utf-8")
        obsidian_vault.gravar_nota(self.vault, DETAIL, FOLDER, ["safra"], True, hash_anterior=substituida.hash_gerado)
        self.assertIn(f"[[{nota.arquivo.stem}]]", indice.read_text(encoding="utf-8"))
        self.assertNotIn("editado pelo usuario", indice.read_text(encoding="utf-8"))

    def test_nota_nova_grava_mesmo_sem_sobrescrever_e_escapa_wikilink(self):
        detalhe = {
            "session": {
                "id": "dddddddd-eeee-ffff-0000-111111111111",
                "title": "Fecha] o #dia",
                "updated_at": "2026-11-25",
            },
            "events": [{"seq": 1, "kind": "user", "text": "oi"}],
        }
        pasta = self.vault / "Cursor2Notes" / "Cursor" / "E-Github-meu-projeto"
        self.assertFalse(pasta.exists())
        nota = obsidian_vault.gravar_nota(self.vault, detalhe, FOLDER, sobrescrever=False)
        self.assertTrue(nota.arquivo.is_file())
        self.assertFalse(nota.protegida)
        indice = (nota.arquivo.parent / "indice.md").read_text(encoding="utf-8")
        self.assertIn("[[Fecha\\] o \\#dia (dddddddd)]]", indice)

    def test_remove_conversa_que_sumiu_e_preserva_o_resto(self):
        store = {"conversas": {}}
        limpa_id = "cccccccc-dddd-eeee-ffff-000000000000"
        limpa = (
            {"id": limpa_id, "updated_at": "2026-11-21"},
            {"session": {"id": limpa_id, "title": "Limpa", "updated_at": "2026-11-21"}, "events": [{"seq": 1, "kind": "user", "text": "oi"}]},
        )
        editada = (
            {"id": DETAIL["session"]["id"], "updated_at": "2026-11-13T15:00:00"},
            DETAIL,
        )
        gravados, _, _ = obsidian_vault.gravar_pasta(self.vault, FOLDER, [limpa, editada], store, False)
        for chave, fmt, atualizada in gravados:
            metadados.registrar_exportacao(store, chave, fmt, atualizada)
        nota = next(p for p in self.vault.rglob("*.md") if "Avaliar" in p.name)
        limpa_arq = next(p for p in self.vault.rglob("*.md") if "Limpa" in p.name)
        nota.write_text(nota.read_text(encoding="utf-8") + "\nmanual\n", encoding="utf-8")
        fora = self.vault / "solta.md"
        fora.write_text("nao mexer", encoding="utf-8")
        removidas, mantidas = obsidian_vault.remover_ausentes(self.vault, FOLDER, set(), store, False)
        self.assertEqual(removidas, [limpa_arq.name])
        self.assertEqual(mantidas, [nota.name])
        self.assertFalse(limpa_arq.exists())
        self.assertTrue(nota.is_file())
        self.assertEqual(fora.read_text(encoding="utf-8"), "nao mexer")
        indice = (nota.parent / "indice.md").read_text(encoding="utf-8")
        self.assertNotIn(limpa_arq.stem, indice)
        self.assertIn(nota.stem, indice)
        removidas, mantidas = obsidian_vault.remover_ausentes(self.vault, FOLDER, set(), store, True)
        self.assertEqual(removidas, [nota.name])
        self.assertFalse(nota.exists())
        self.assertTrue(fora.is_file())

    def test_traz_texto_editado_sem_mexer_na_origem(self):
        nota = obsidian_vault.gravar_nota(self.vault, DETAIL, FOLDER, ["safra"], True)
        origem = self.raiz / "transcript.jsonl"
        origem.write_bytes(b"bytes-da-origem")
        nota.arquivo.write_text(nota.arquivo.read_text(encoding="utf-8") + "\nacrescentei\n", encoding="utf-8")
        texto, novo = obsidian_vault.ler_anotacao(self.vault, DETAIL, FOLDER, ["safra"], True)
        self.assertTrue(novo)
        self.assertIn("acrescentei", texto)
        self.assertEqual(origem.read_bytes(), b"bytes-da-origem")
        store = {"conversas": {}}
        chave = metadados.chave(FOLDER["slug"], DETAIL["session"]["id"])
        metadados.definir_nota_obsidian(store, chave, texto)
        self.assertIn("acrescentei", metadados.obter(store, chave)["nota_obsidian"])
        nota.arquivo.write_text(obsidian_vault.hash_texto.__doc__ or "")
        gerado = nota.arquivo.read_text(encoding="utf-8")
        del gerado
        nota_gerada = obsidian_vault.gravar_nota(
            self.vault, DETAIL, FOLDER, ["safra"], True, sobrescrever=True, hash_anterior=""
        )
        igual, novo = obsidian_vault.ler_anotacao(self.vault, DETAIL, FOLDER, ["safra"], True)
        self.assertFalse(novo)
        self.assertEqual(igual, "")
        metadados.definir_nota_obsidian(store, chave, "")
        self.assertEqual(metadados.obter(store, chave)["nota_obsidian"], "")
        nota_gerada.arquivo.write_text(nota_gerada.arquivo.read_text(encoding="utf-8") + "\nacrescentei\n", encoding="utf-8")
        protegida = obsidian_vault.gravar_nota(
            self.vault,
            DETAIL,
            FOLDER,
            ["safra"],
            True,
            sobrescrever=False,
            hash_anterior=nota_gerada.hash_gerado,
        )
        self.assertTrue(protegida.protegida)
        self.assertIn("acrescentei", nota_gerada.arquivo.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
