"""Rastro de operações de uma conversa.

Uma linha por comando ou ferramenta, na ordem em que o agente agiu.
O alvo sai do resumo já curto do evento (ferramenta, texto, detalhe e pasta).
Corpo de arquivo, diff e trechos substituídos não entram.
"""
from __future__ import annotations

_VERBOS = {
    "Read": "leu",
    "Grep": "buscou",
    "Glob": "buscou",
    "Shell": "executou",
    "Write": "gravou",
    "StrReplace": "substituiu",
    "Delete": "apagou",
}
_BUSCA = frozenset({"Grep", "Glob"})
_CAMINHO = frozenset({"Read", "Write", "StrReplace", "Delete"})


def to_rastro(detail: dict, folder: dict) -> str:
    """Markdown com o rastro. `detail` e `folder` não são alterados."""
    session = detail.get("session") or {}
    titulo = str(session.get("title") or "(sem pedido)").splitlines()[0]
    linhas = [
        f"# Rastro — {titulo}",
        "",
        f"- Folder: {folder.get('label') or folder.get('slug') or ''}",
        "",
    ]
    for evento in detail.get("events") or []:
        if str(evento.get("kind") or "") not in {"command", "tool"}:
            continue
        linhas.append(_linha(evento))
    return "\n".join(linhas).rstrip() + "\n"


def _linha(evento: dict) -> str:
    ferramenta = str(evento.get("tool") or "").strip()
    verbo = _VERBOS.get(ferramenta) or ferramenta or str(evento.get("kind") or "tool")
    alvo = _alvo(evento, ferramenta)
    if alvo:
        return f"- {verbo} {alvo}"
    return f"- {verbo}"


def _alvo(evento: dict, ferramenta: str) -> str:
    texto = str(evento.get("text") or "").strip()
    detalhe = str(evento.get("detail") or "").strip()
    pasta = str(evento.get("cwd") or "").strip()
    if ferramenta == "Shell" or (not ferramenta and evento.get("kind") == "command"):
        primeira = _primeira(texto or detalhe)
        if primeira and pasta:
            return f"`{primeira}` em `{pasta}`"
        if primeira:
            return f"`{primeira}`"
        if pasta:
            return f"em `{pasta}`"
        return ""
    if ferramenta in _BUSCA:
        padrao, onde = _busca(texto)
        if padrao and onde:
            return f"`{padrao}` em `{onde}`"
        if padrao:
            return f"`{padrao}`"
        return ""
    if ferramenta in _CAMINHO:
        caminho = _caminho(texto, ferramenta)
        if caminho:
            return f"`{caminho}`"
        return ""
    resto = _sem_nome(texto, ferramenta)
    if resto:
        return f"`{_primeira(resto)}`"
    if detalhe:
        return f"`{_primeira(detalhe)}`"
    return ""


def _busca(texto: str) -> tuple[str, str]:
    partes = texto.split("  ", 1)
    if len(partes) == 2:
        return partes[0].strip(), partes[1].strip()
    return texto.strip(), ""


def _caminho(texto: str, ferramenta: str) -> str:
    """No StrReplace o resumo junta o caminho e um trecho do texto antigo."""
    if ferramenta == "StrReplace" and "  " in texto:
        return texto.split("  ", 1)[0].strip()
    return texto.strip()


def _sem_nome(texto: str, ferramenta: str) -> str:
    prefixo = f"{ferramenta}: "
    if ferramenta and texto.startswith(prefixo):
        return texto[len(prefixo) :].strip()
    if texto == ferramenta:
        return ""
    return texto


def _primeira(texto: str) -> str:
    linhas = texto.splitlines()
    return linhas[0].strip() if linhas else ""