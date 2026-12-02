"""Grava notas Markdown direto num vault do Obsidian.

O download HTML, Markdown e PDF não passa por aqui. As conversas de origem
não são alteradas.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

import i18n
import redacao
import metadados
from export_formats import CONFIG_PDF, file_stem, to_obsidian

_INVALIDO = re.compile(r'[\\/:*?"<>|]+')

ROTULOS = {
    "cursor": "Cursor",
    "claude": "Claude Code",
    "desktop": "Cowork",
    "claude_app": "Claude",
    "vscode": "VS Code",
    "antigravity": "Antigravity",
}


class VaultError(Exception):
    def __init__(self, codigo: str) -> None:
        self.codigo = codigo
        super().__init__(codigo)


class NotaGravada:
    def __init__(self, arquivo: Path, uri: str, protegida: bool = False, hash_gerado: str = "") -> None:
        self.arquivo = arquivo
        self.uri = uri
        self.protegida = protegida
        self.hash_gerado = hash_gerado


def caminho_salvo(config: Path = CONFIG_PDF) -> str:
    return str(_ler_config(config).get("vault") or "").strip()


def salvar_caminho(pasta: str, config: Path = CONFIG_PDF) -> None:
    dados = _ler_config(config) if config.is_file() else {}
    dados["vault"] = pasta.strip()
    temporario = config.with_suffix(".json.tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporario, config)


def validar_vault(texto: str) -> Path:
    bruto = (texto or "").strip()
    if not bruto:
        raise VaultError("vazio")
    pasta = Path(bruto)
    if not pasta.is_dir():
        raise VaultError("inexistente")
    if not (pasta / ".obsidian").is_dir():
        raise VaultError("sem_obsidian")
    return pasta.resolve()


def gravar_nota(
    vault: Path,
    detail: dict,
    folder: dict,
    tags: list[str] | None = None,
    favorita: bool = False,
    sobrescrever: bool = False,
    hash_anterior: str = "",
    idioma: str = i18n.PADRAO,
) -> NotaGravada:
    """Escreve um único `.md` dentro de `Cursor2Notes/<origem>/<pasta>/`.

    Se o arquivo divergir do último conteúdo gerado, não grava, salvo `sobrescrever`.
    O `indice.md` é sempre reescrito e não entra nessa proteção.
    """
    base = vault.resolve()
    if not (base / ".obsidian").is_dir():
        raise VaultError("sem_obsidian")
    limpo = redacao.redact_detail(detail, redacao.load_rules())
    sessao = limpo.get("session") or {}
    origem = ROTULOS.get(str(folder.get("fonte") or ""), "Origem")
    rotulo = str(folder.get("label") or folder.get("slug") or "")
    destino = _dentro(base, base / "Cursor2Notes" / _seguro(origem) / _seguro(rotulo))
    destino.mkdir(parents=True, exist_ok=True)
    nome = file_stem(str(sessao.get("title") or ""), str(sessao.get("id") or "")) + ".md"
    arquivo = _dentro(base, destino / nome)
    conteudo = to_obsidian(limpo, folder, tags or [], favorita, origem, voltar_indice=True, idioma=idioma)
    gerado = hash_texto(conteudo)
    protegida = _editada(arquivo, conteudo, hash_anterior) and not sobrescrever
    if not protegida:
        arquivo.write_text(conteudo, encoding="utf-8", newline="\n")
    atualizar_indice(destino)
    return NotaGravada(arquivo, uri_abrir(base, arquivo), protegida, "" if protegida else gerado)


def uri_abrir(vault: Path, arquivo: Path) -> str:
    relativo = arquivo.resolve().relative_to(vault.resolve()).as_posix()
    return f"obsidian://open?vault={quote(vault.name, safe='')}&file={quote(relativo, safe='/')}"


def hash_texto(texto: str) -> str:
    normalizado = texto.replace("\r\n", "\n")
    return hashlib.sha256(normalizado.encode("utf-8")).hexdigest()


def atualizar_indice(destino: Path) -> None:
    linhas = ["# Índice", ""]
    notas = sorted(caminho for caminho in destino.glob("*.md") if caminho.name != "indice.md")
    if not notas:
        linhas.append("_Nenhuma nota._")
    for arquivo in notas:
        meta = _ler_front_matter(arquivo)
        favorita = " ★" if meta.get("favorita") else ""
        tags = " ".join(f"#{tag}" for tag in meta.get("tags") or [])
        data = str(meta.get("atualizada") or "")
        linhas.append(f"- [[{escapar_wikilink(arquivo.stem)}]] · {data}{favorita} {tags}".rstrip())
    (destino / "indice.md").write_text("\n".join(linhas).rstrip() + "\n", encoding="utf-8", newline="\n")


def escapar_wikilink(nome: str) -> str:
    return nome.replace("\\", "\\\\").replace("]", "\\]").replace("#", "\\#")


def _editada(arquivo: Path, conteudo: str, hash_anterior: str) -> bool:
    if not arquivo.is_file():
        return False
    atual = hash_texto(arquivo.read_text(encoding="utf-8"))
    if atual == hash_texto(conteudo):
        return False
    if hash_anterior and atual == hash_anterior:
        return False
    return True


def _ler_front_matter(arquivo: Path) -> dict:
    texto = arquivo.read_text(encoding="utf-8")
    if not texto.startswith("---\n"):
        return {}
    fim = texto.find("\n---", 4)
    if fim < 0:
        return {}
    dados: dict = {}
    for linha in texto[4:fim].splitlines():
        if ": " not in linha:
            continue
        chave, valor = linha.split(": ", 1)
        try:
            dados[chave] = json.loads(valor)
        except json.JSONDecodeError:
            continue
    return dados


def gravar_pasta(
    vault: Path,
    folder: dict,
    conversas: list[tuple[dict, dict]],
    store: dict,
    somente_novas: bool,
    sobrescrever: bool = False,
    idioma: str = i18n.PADRAO,
) -> tuple[list[tuple[str, str, str]], int, list[str]]:
    """Grava as conversas da pasta. Não apaga nota de conversa que sumiu da lista.

    Devolve as notas escritas, a contagem pulada e os nomes protegidos por edição.
    """
    base = vault.resolve()
    gravados: list[tuple[str, str, str]] = []
    protegidas: list[str] = []
    puladas = 0
    for resumo, detalhe in conversas:
        chave = metadados.chave(folder["slug"], resumo["id"])
        atualizada = resumo.get("updated_at") or ""
        if somente_novas and not metadados.precisa_exportar(store, chave, "obsidian", atualizada):
            puladas += 1
            continue
        registro = metadados.obter(store, chave)
        nota = gravar_nota(
            base,
            detalhe,
            folder,
            registro["tags"],
            registro["favorita"],
            sobrescrever=sobrescrever,
            hash_anterior=registro.get("hash_obsidian") or "",
            idioma=idioma,
        )
        if nota.protegida:
            protegidas.append(nota.arquivo.name)
            continue
        relativo = nota.arquivo.resolve().relative_to(base).as_posix()
        metadados.definir_obsidian(store, chave, nota.hash_gerado, relativo)
        gravados.append((chave, "obsidian", atualizada))
    return gravados, puladas, protegidas


def remover_ausentes(
    vault: Path,
    folder: dict,
    ids_atuais: set[str],
    store: dict,
    remover_editadas: bool,
) -> tuple[list[str], list[str]]:
    """Apaga só o `.md` rastreado de conversa que não está mais na lista.

    Nota editada permanece, salvo `remover_editadas`. Não mexe em `indice.md`
    nem em arquivo fora da subpasta desta origem.
    """
    base = vault.resolve()
    origem = ROTULOS.get(str(folder.get("fonte") or ""), "Origem")
    rotulo = str(folder.get("label") or folder.get("slug") or "")
    destino = _dentro(base, base / "Cursor2Notes" / _seguro(origem) / _seguro(rotulo))
    removidas: list[str] = []
    mantidas: list[str] = []
    if not destino.is_dir():
        return removidas, mantidas
    prefixo = f"{folder['slug']}|"
    for chave in list(store.get("conversas") or {}):
        if not chave.startswith(prefixo):
            continue
        session_id = chave[len(prefixo):]
        if session_id in ids_atuais:
            continue
        registro = metadados.obter(store, chave)
        if not registro["exportadas"].get("obsidian") and not registro["arquivo_obsidian"]:
            continue
        arquivo = _arquivo_rastreado(base, destino, registro, session_id)
        if arquivo is None:
            continue
        if _foi_editada(arquivo, registro["hash_obsidian"]) and not remover_editadas:
            mantidas.append(arquivo.name)
            continue
        arquivo.unlink()
        metadados.limpar_obsidian(store, chave)
        removidas.append(arquivo.name)
    atualizar_indice(destino)
    return removidas, mantidas


def ler_anotacao(
    vault: Path,
    detail: dict,
    folder: dict,
    tags: list[str] | None = None,
    favorita: bool = False,
    idioma: str = i18n.PADRAO,
) -> tuple[str, bool]:
    """Lê a nota do vault. Devolve o texto e se ele diverge do Markdown gerado.

    Não grava no vault e não altera o transcript de origem.
    """
    base = vault.resolve()
    limpo = redacao.redact_detail(detail, redacao.load_rules())
    sessao = limpo.get("session") or {}
    origem = ROTULOS.get(str(folder.get("fonte") or ""), "Origem")
    rotulo = str(folder.get("label") or folder.get("slug") or "")
    destino = _dentro(base, base / "Cursor2Notes" / _seguro(origem) / _seguro(rotulo))
    nome = file_stem(str(sessao.get("title") or ""), str(sessao.get("id") or "")) + ".md"
    arquivo = _permitido(destino, destino / nome)
    if arquivo is None:
        raise VaultError("sem_nota")
    atual = arquivo.read_text(encoding="utf-8")
    gerado = to_obsidian(limpo, folder, tags or [], favorita, origem, voltar_indice=True, idioma=idioma)
    if hash_texto(atual) == hash_texto(gerado):
        return "", False
    return atual, True


def _arquivo_rastreado(base: Path, destino: Path, registro: dict, session_id: str) -> Path | None:
    relativo = str(registro.get("arquivo_obsidian") or "")
    if relativo:
        return _permitido(destino, base / relativo)
    sufixo = f" ({(session_id or 'sessao')[:8]}).md"
    achados = [caminho for caminho in destino.glob(f"*{sufixo}") if caminho.is_file() and caminho.name != "indice.md"]
    if len(achados) != 1:
        return None
    return _permitido(destino, achados[0])


def _permitido(destino: Path, candidato: Path) -> Path | None:
    try:
        final = candidato.resolve()
        final.relative_to(destino.resolve())
    except (OSError, ValueError):
        return None
    if not final.is_file() or final.name == "indice.md":
        return None
    return final


def _foi_editada(arquivo: Path, hash_anterior: str) -> bool:
    if not hash_anterior:
        return False
    return hash_texto(arquivo.read_text(encoding="utf-8")) != hash_anterior


def _ler_config(config: Path) -> dict:
    if not config.is_file():
        return {}
    try:
        dados = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erro:
        raise VaultError("config") from erro
    if not isinstance(dados, dict):
        raise VaultError("config")
    return dados


def _seguro(texto: str) -> str:
    limpo = _INVALIDO.sub("-", texto or "")
    limpo = re.sub(r"\s+", " ", limpo)
    limpo = re.sub(r"-{2,}", "-", limpo).strip(" .-")[:80]
    return limpo or "pasta"


def _dentro(base: Path, alvo: Path) -> Path:
    final = alvo.resolve()
    final.relative_to(base)
    return final
