"""Roteiro e capítulos da conversa: cada pedido é um passo.

O agrupamento (`agrupar_passos`) é a assinatura estável. O roteiro e os
capítulos leem `pedido` e `eventos` e não reimplementam o corte por pedido.
"""
from __future__ import annotations

import i18n
import redacao


def agrupar_passos(events: list[dict]) -> list[dict]:
    """Devolve os passos da conversa, na ordem em que aconteceram.

    Cada passo é um dict com `pedido` e `eventos`. `pedido` é o evento
    `user` daquele passo, ou None quando ainda não houve pedido. `eventos`
    são os eventos seguintes, até o próximo pedido (sem incluir esse pedido).
    O que veio antes do primeiro pedido forma um passo com `pedido` None.
    """
    passos: list[dict] = []
    pedido = None
    eventos: list[dict] = []
    aberto = False
    for evento in events or []:
        if evento.get("kind") == "user":
            if aberto:
                passos.append({"pedido": pedido, "eventos": eventos})
            pedido = evento
            eventos = []
            aberto = True
            continue
        if not aberto:
            pedido = None
            eventos = []
            aberto = True
        eventos.append(evento)
    if aberto:
        passos.append({"pedido": pedido, "eventos": eventos})
    return passos


def to_roteiro(detail: dict, folder: dict, *, idioma: str | None = None) -> str:
    """Markdown do roteiro: título, pasta, datas e um passo por pedido.

    A redação de segredos roda numa cópia, antes de montar o texto. Pensamento
    fica de fora. Comando entra só com o texto, a descrição e a pasta de trabalho.
    """
    idioma = idioma or i18n.PADRAO
    limpo = redacao.redact_detail(detail, redacao.load_rules())
    session = limpo.get("session") or {}
    pasta = folder.get("label") or folder.get("slug") or ""
    titulo = session.get("title") or _rotulo(idioma, "lista.sem_pedido")
    linhas = [
        f"# {titulo}",
        "",
        f"- {_rotulo(idioma, 'roteiro.pasta')}: {pasta}",
        f"- {_rotulo(idioma, 'roteiro.inicio')}: {session.get('started_at') or '—'}",
        f"- {_rotulo(idioma, 'roteiro.atualizada')}: {session.get('updated_at') or '—'}",
        "",
    ]
    numero = 0
    for passo in agrupar_passos(limpo.get("events") or []):
        bloco = _passo(passo, idioma)
        if not bloco:
            continue
        numero += 1
        linhas.extend([f"## {_rotulo(idioma, 'roteiro.passo', n=numero)}", "", *bloco])
    return "\n".join(linhas).rstrip() + "\n"



def to_capitulos(detail: dict, folder: dict, *, idioma: str | None = None) -> str:
    """Markdown com um ## por pedido. Não redige e não grava arquivo.

    O título é a primeira linha do pedido. O passo anterior ao primeiro
    pedido usa o título traduzido de `capitulos.antes`. Debaixo entram, na
    ordem do passo, só comentário, comando e ferramenta. Pensamento fica de
    fora. `folder` acompanha a conversa aberta; o texto continua numa nota só.
    """
    del folder
    idioma = idioma or i18n.PADRAO
    blocos = [
        _capitulo(passo, idioma)
        for passo in agrupar_passos((detail or {}).get("events") or [])
    ]
    if not blocos:
        return ""
    return "\n".join(blocos).rstrip() + "\n"


def _capitulo(passo: dict, idioma: str) -> str:
    linhas = [f"## {_titulo_capitulo(passo, idioma)}", ""]
    for evento in passo.get("eventos") or []:
        kind = evento.get("kind")
        if kind == "comment":
            linhas.extend(_comentario(evento, idioma))
        elif kind == "command":
            linhas.extend(_comando(evento, idioma))
        elif kind == "tool":
            linhas.extend(_ferramenta(evento, idioma))
    return "\n".join(linhas).rstrip()


def _titulo_capitulo(passo: dict, idioma: str) -> str:
    pedido = passo.get("pedido")
    if pedido is None:
        return _rotulo(idioma, "capitulos.antes")
    linhas = str(pedido.get("text") or "").splitlines()
    primeira = linhas[0].strip() if linhas else ""
    return primeira or _rotulo(idioma, "lista.sem_pedido")


def _passo(passo: dict, idioma: str) -> list[str]:
    linhas: list[str] = []
    pedido = passo.get("pedido")
    if pedido is not None:
        linhas.extend(_pedido(pedido, idioma))
    for evento in passo.get("eventos") or []:
        kind = evento.get("kind")
        if kind == "command":
            linhas.extend(_comando(evento, idioma))
        elif kind == "comment":
            linhas.extend(_comentario(evento, idioma))
    if pedido is None and not linhas:
        return []
    return linhas


def _pedido(evento: dict, idioma: str) -> list[str]:
    return [f"**{_rotulo(idioma, 'roteiro.pedido')}**", "", _citacao(str(evento.get("text") or "")), ""]


def _comentario(evento: dict, idioma: str) -> list[str]:
    texto = str(evento.get("text") or "")
    if not texto.strip():
        return []
    return [f"**{_rotulo(idioma, 'roteiro.comentario')}**", "", _citacao(texto), ""]


def _ferramenta(evento: dict, idioma: str) -> list[str]:
    nome = str(evento.get("tool") or "").strip()
    texto = str(evento.get("text") or "")
    detalhe = str(evento.get("detail") or "")
    if not (nome or texto.strip() or detalhe.strip()):
        return []
    linhas = [f"**{_rotulo(idioma, 'capitulos.ferramenta')}**", ""]
    if nome:
        linhas.extend([f"`{nome}`", ""])
    if texto.strip():
        linhas.extend([_citacao(texto), ""])
    if detalhe.strip():
        linhas.extend([detalhe, ""])
    return linhas


def _comando(evento: dict, idioma: str) -> list[str]:
    texto = str(evento.get("text") or "")
    detalhe = str(evento.get("detail") or "")
    cwd = str(evento.get("cwd") or "")
    if not (texto.strip() or detalhe.strip() or cwd.strip()):
        return []
    linhas = [f"**{_rotulo(idioma, 'roteiro.comando')}**", ""]
    if texto.strip():
        linhas.extend([_recuo(texto), ""])
    if detalhe.strip():
        linhas.extend([detalhe, ""])
    if cwd.strip():
        linhas.extend([f"`{cwd}`", ""])
    return linhas


def _rotulo(idioma: str, chave: str, **kwargs) -> str:
    return i18n.texto(idioma, chave, **kwargs)


def _citacao(texto: str) -> str:
    return "\n".join(f"> {linha}" for linha in (texto.splitlines() or [""]))


def _recuo(texto: str) -> str:
    return "\n".join(f"    {linha}" for linha in (texto.splitlines() or [""]))
