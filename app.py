"""Cursor2Notes — consulta local das conversas de Cursor, Claude, VS Code e Antigravity.

Uso, a partir desta pasta:

    streamlit run app.py
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

import streamlit as st

import i18n
import metadados
import obsidian_vault
import processo
import redacao
import rastro
import temas
from export_formats import ExportError, build_download, events_html, file_stem
from obsidian_vault import VaultError
from lote import montar_zip
from metadados import MetadadosError
import reader
from cursor_agent_sessions import CursorSessionsError

TODAS = "(todas)"
FONTES = ("cursor", "claude", "desktop", "claude_app", "vscode", "antigravity")

st.set_page_config(
    page_title="Cursor2Notes",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.logo(str(Path(__file__).with_name("assets") / "logo.png"), size="large")


def T(chave: str, **kwargs) -> str:
    """Texto do app no idioma escolhido na barra lateral."""
    return i18n.texto(st.session_state.get("idioma", i18n.PADRAO), chave, **kwargs)


def _encerrar() -> None:
    """Fecha o servidor depois que a página mostra a mensagem de saída."""
    st.session_state["encerrando"] = True
    threading.Timer(1.5, os._exit, args=(0,)).start()


def _barra_aparencia(catalogo: dict) -> None:
    with st.expander(T("tema.aparencia")):
        st.selectbox(
            T("idioma.label"),
            options=list(i18n.IDIOMAS),
            format_func=lambda codigo: i18n.IDIOMAS[codigo],
            key="idioma",
        )
        st.selectbox(
            T("tema.label"),
            options=list(catalogo),
            format_func=lambda nome: temas.rotulo(catalogo[nome]),
            key="tema",
        )


def _botao_sair() -> None:
    st.divider()
    st.button(T("sair.botao"), key="sair", use_container_width=True, on_click=_encerrar)
    if st.session_state.get("encerrando"):
        st.info(T("sair.encerrando"))


@st.cache_data(show_spinner=False)
def load_folders(fonte: str, include_temporary: bool) -> tuple[list[dict], str]:
    payload = reader.fonte(fonte).list_folders(include_temporary=include_temporary)
    return payload.get("folders") or [], payload.get("note") or ""


@st.cache_data(show_spinner=False)
def load_session_list(fonte: str, slug: str) -> dict:
    return reader.fonte(fonte).list_sessions(slug)


@st.cache_data(show_spinner=False)
def load_detail(fonte: str, slug: str, session_id: str, updated_at: str, full: bool) -> dict:
    del updated_at
    return reader.fonte(fonte).session_detail(slug, session_id, full=full)


@st.cache_data(show_spinner=False)
def cached_download(fonte: str, slug: str, session_id: str, updated_at: str, label: str, fmt: str, tags: tuple, favorita: bool, idioma: str):
    detail = load_detail(fonte, slug, session_id, updated_at, True)
    return build_download(detail, {"slug": slug, "label": label}, fmt, list(tags), favorita, idioma)


@st.cache_data(show_spinner=False)
def cached_roteiro(fonte: str, slug: str, session_id: str, updated_at: str, label: str, idioma: str):
    """Roteiro da conversa inteira. A tela segue com o detalhe original, sem redação."""
    detail = load_detail(fonte, slug, session_id, updated_at, True)
    pasta = {"slug": slug, "label": label}
    texto = processo.to_roteiro(detail, pasta, idioma=idioma)
    session = redacao.redact_detail(detail, redacao.load_rules()).get("session") or {}
    stem = file_stem(str(session.get("title") or ""), str(session.get("id") or ""))
    return texto.encode("utf-8"), f"{stem} - roteiro.md", "text/markdown"


@st.cache_data(show_spinner=False)
def cached_capitulos(fonte: str, slug: str, session_id: str, updated_at: str, label: str, idioma: str):
    """Download dos capítulos. A tela chama to_capitulos no detalhe original."""
    detail = load_detail(fonte, slug, session_id, updated_at, True)
    pasta = {"slug": slug, "label": label}
    limpo = redacao.redact_detail(detail, redacao.load_rules())
    texto = processo.to_capitulos(limpo, pasta, idioma=idioma)
    session = limpo.get("session") or {}
    stem = file_stem(str(session.get("title") or ""), str(session.get("id") or ""))
    return texto.encode("utf-8"), f"{stem} - capitulos.md", "text/markdown"


@st.cache_data(show_spinner=False)
def cached_rastro(fonte: str, slug: str, session_id: str, updated_at: str, label: str):
    detail = load_detail(fonte, slug, session_id, updated_at, True)
    limpo = redacao.redact_detail(detail, redacao.load_rules())
    texto = rastro.to_rastro(limpo, {"slug": slug, "label": label})
    session = limpo.get("session") or {}
    nome = f"{file_stem(str(session.get('title') or ''), str(session.get('id') or session_id))}-rastro.md"
    return texto.encode("utf-8"), nome, "text/markdown"


@st.cache_data(show_spinner=False)
def load_temas() -> list[dict]:
    return temas.carregar()


def main() -> None:
    st.session_state.setdefault("tema", temas.TEMA_PADRAO)
    st.session_state.setdefault("idioma", i18n.PADRAO)
    st.session_state.setdefault("fonte", FONTES[0])
    if "obsidian_vault" not in st.session_state:
        try:
            st.session_state["obsidian_vault"] = obsidian_vault.caminho_salvo()
        except VaultError:
            st.session_state["obsidian_vault"] = ""
    catalogo = temas.por_nome(load_temas())
    tema = catalogo.get(st.session_state["tema"]) or catalogo[temas.TEMA_PADRAO]
    st.markdown(f"<style>{temas.css(tema)}{temas.ESTILO_COMUM}</style>", unsafe_allow_html=True)

    with st.sidebar:
        pagina = st.radio(
            T("nav.label"),
            options=["conversas", "ficha"],
            format_func=lambda item: T("nav.conversas" if item == "conversas" else "nav.ficha"),
            key="pagina",
            label_visibility="collapsed",
        )

    if pagina == "ficha":
        with st.sidebar:
            _barra_aparencia(catalogo)
            _botao_sair()
        _ficha()
        return

    with st.sidebar:
        st.header(T("folder.titulo"))
        fonte = st.selectbox(
            T("fonte.label"),
            options=list(FONTES),
            format_func=lambda codigo: T(f"fonte.{codigo}"),
            key="fonte",
        )
        query = st.text_input(T("folder.filtrar"), placeholder=T("folder.filtrar_placeholder"))
        include_temporary = st.checkbox(T("folder.temporarias"))
        if st.button(T("btn.atualizar"), use_container_width=True):
            load_folders.clear()
            load_session_list.clear()
            load_detail.clear()
            cached_download.clear()
            cached_roteiro.clear()
            cached_capitulos.clear()
            cached_rastro.clear()
            st.rerun()
        pasta_box = st.container()
        aparencia_box = st.container()
        sair_box = st.container()
    with aparencia_box:
        _barra_aparencia(catalogo)
    with sair_box:
        _botao_sair()

    st.title("Cursor2Notes")
    st.caption(f"{T('app.ajuda')} {T('app.lista_ajuda')}")

    try:
        folders, note = load_folders(fonte, include_temporary)
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return

    needle = query.strip().casefold()
    shown = [
        item
        for item in folders
        if not needle or needle in f"{item.get('label')} {item.get('slug')}".casefold()
    ]
    if not shown:
        st.info(note or T("folder.vazio"))
        return

    labels = {item["slug"]: f"{item.get('label') or item['slug']} ({item.get('sessions') or 0})" for item in shown}
    options = [item["slug"] for item in shown]
    if st.session_state.get("folder_choice") not in options:
        st.session_state["folder_choice"] = options[0]
    with pasta_box:
        slug = st.selectbox(
            T("folder.titulo"),
            options=options,
            format_func=lambda item: labels.get(item, item),
            key="folder_choice",
        )
    if st.session_state.get("folder_slug") != slug:
        st.session_state["folder_slug"] = slug
        st.session_state["session_id"] = ""

    folder = {**next(item for item in shown if item["slug"] == slug), "fonte": fonte}
    try:
        payload = load_session_list(fonte, slug)
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return

    with pasta_box:
        _exportar_pasta(folder, payload)

    try:
        store = metadados.carregar()
    except MetadadosError as exc:
        st.error(str(exc))
        return
    prefixo = f"{slug}|"
    tags_da_pasta = sorted(
        {tag for chave, reg in store["conversas"].items() if chave.startswith(prefixo) for tag in (reg.get("tags") or [])}
    )

    with pasta_box:
        somente_favoritas = st.checkbox(T("filtro.favoritas"))
        tag_filtro = st.selectbox(
            T("filtro.tag"),
            options=[TODAS, *tags_da_pasta],
            format_func=lambda valor: T("filtro.todas") if valor == TODAS else valor,
        )

    search = st.text_input(T("busca.pasta"), placeholder=T("busca.placeholder"))
    term = search.strip().casefold()
    found = []
    for item in payload.get("sessions") or []:
        blob = "\n".join(
            [item.get("title") or "", item.get("last_comment") or "", *(item.get("command_preview") or [])]
        ).casefold()
        registro = metadados.obter(store, metadados.chave(slug, item["id"]))
        if term and term not in blob:
            continue
        if somente_favoritas and not registro["favorita"]:
            continue
        if tag_filtro != TODAS and tag_filtro not in registro["tags"]:
            continue
        found.append(item)

    list_col, detail_col = st.columns([1, 1.7], gap="medium")
    with list_col:
        st.subheader(T("lista.titulo", n=len(found)))
        if not found:
            st.caption(T("lista.vazia"))
        with st.container(height=680):
            for item in found:
                active = item["id"] == st.session_state.get("session_id")
                registro = metadados.obter(store, metadados.chave(slug, item["id"]))
                marca = "★ " if registro["favorita"] else ""
                tags_txt = " ".join(f"#{tag}" for tag in registro["tags"])
                caption = (
                    f"{marca}{item.get('title') or T('lista.sem_pedido')}\n\n"
                    f"{item.get('updated_at') or ''} · "
                    f"{T('lista.pedidos', n=item.get('user_turns') or 0)} · "
                    f"{T('lista.comandos', n=item.get('commands') or 0)} · "
                    f"{T('lista.comentarios', n=item.get('comments') or 0)}"
                    + (f"\n\n{tags_txt}" if tags_txt else "")
                )
                if st.button(
                    caption,
                    key=f"open-{item['id']}",
                    use_container_width=True,
                    type="primary" if active else "secondary",
                ):
                    st.session_state["session_id"] = item["id"]

    with detail_col:
        _render_detail(folder, found)


def _ficha() -> None:
    st.title(T("ficha.titulo"))
    st.markdown(f"`{T('ficha.badge')}`")
    st.write(T("ficha.subtitulo"))
    secoes = [
        (T("ficha.identidade"), [
            (T("ficha.campo.nome"), "Cursor2Notes"),
            (T("ficha.campo.descricao"), T("ficha.valor.descricao")),
            (T("ficha.campo.licenca"), "MIT"),
            (T("ficha.campo.repositorio"), "https://github.com/kaptureiq/Cursor2Notes"),
        ]),
        (T("ficha.stack"), [("Python", "3.11+"), ("Streamlit", "interface web local"), ("fpdf2", "PDF")]),
        (T("ficha.dados"), [
            (T("ficha.campo.origem"), T("ficha.valor.origem")),
            (T("ficha.campo.arquivos"), T("ficha.valor.arquivos")),
            (T("ficha.campo.idiomas"), ", ".join(i18n.IDIOMAS.values())),
        ]),
        (T("ficha.integracoes"), [(T("ficha.integracoes"), T("ficha.valor.integracoes"))]),
        (T("ficha.fronteiras"), [(T("ficha.fronteiras"), T("ficha.valor.fronteiras"))]),
        (T("ficha.operacao"), [(T("ficha.operacao"), T("ficha.valor.operacao"))]),
    ]
    for titulo, campos in secoes:
        st.subheader(titulo)
        for rotulo, valor in campos:
            st.markdown(f"**{rotulo}:** {valor}")


def _render_detail(folder: dict, found: list[dict]) -> None:
    session_id = st.session_state.get("session_id") or ""
    current = next((item for item in found if item["id"] == session_id), None)
    if current is None:
        st.subheader(T("detalhe.titulo"))
        st.caption(T("detalhe.escolha"))
        return

    try:
        detail = load_detail(folder["fonte"], folder["slug"], current["id"], current.get("updated_at") or "", False)
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return

    session = detail.get("session") or current
    st.subheader(session.get("title") or T("lista.sem_pedido"))
    meta = session.get("started_at") or session.get("updated_at") or ""
    if session.get("subagents"):
        meta = f"{meta} · {T('detalhe.agentes', n=session['subagents'])}"
    st.caption(meta)

    _export_bar(folder, current)
    _organizacao(folder, current)

    final = (session.get("last_comment") or "").strip()
    if final:
        aviso = ""
        if session.get("last_comment_cortado"):
            linha = _plain(T("evento.cortado", n=int(session.get("last_comment_omitidos") or 0)))
            aviso = f"<p class=\"corte\">{linha}</p>"
        st.html(
            f"<div class=\"final\"><span>{T('detalhe.final')}</span><p>{_plain(final)}</p>{aviso}</div>"
        )

    view = st.radio(
        T("detalhe.filtro"),
        options=("conversation", "user", "comment", "command", "thinking", "chapters"),
        format_func=lambda item: T({
            "conversation": "vista.conversa",
            "user": "vista.pedido",
            "comment": "vista.comentario",
            "command": "vista.comando",
            "thinking": "vista.pensamento",
            "chapters": "vista.capitulos",
        }[item]),
        horizontal=True,
        label_visibility="collapsed",
    )
    visible = None
    if view != "chapters":
        show_tools = st.checkbox(T("detalhe.ferramentas"))
        visible = [
            event
            for event in detail.get("events") or []
            if _visible(event, view, show_tools)
        ]
    if session.get("truncated"):
        st.caption(f"{T('detalhe.omitidos_tela')} {T('detalhe.omitidos_arquivo')}")
    with st.container(height=680, border=True):
        if view == "chapters":
            st.markdown(processo.to_capitulos(
                detail,
                folder,
                idioma=st.session_state.get("idioma", i18n.PADRAO),
            ))
        else:
            st.html(events_html(visible, st.session_state.get("idioma", i18n.PADRAO)))


def _export_bar(folder: dict, summary: dict) -> None:
    st.markdown(f"**{T('export.conversa')}**")
    registro = metadados.obter(metadados.carregar(), metadados.chave(folder["slug"], summary["id"]))
    columns = st.columns(6)
    for column, fmt, label in zip(columns, ("html", "markdown", "pdf"), ("HTML", "Markdown", "PDF")):
        with column:
            try:
                with st.spinner(T("export.preparando")):
                    data, name, mime = cached_download(
                        folder["fonte"],
                        folder["slug"],
                        summary["id"],
                        summary.get("updated_at") or "",
                        folder.get("label") or folder["slug"],
                        fmt,
                        tuple(registro["tags"]),
                        registro["favorita"],
                        st.session_state.get("idioma", i18n.PADRAO),
                    )
            except CursorSessionsError as exc:
                st.error(exc.detail)
                return
            except ExportError as exc:
                st.error(str(exc))
                continue
            st.download_button(
                label,
                data=data,
                file_name=name,
                mime=mime,
                key=f"dl-{summary['id']}-{fmt}",
                use_container_width=True,
                on_click=_registrar_exportacao,
                args=(folder["slug"], summary["id"], summary.get("updated_at") or "", fmt),
            )
    with columns[3]:
        _botao_roteiro(folder, summary)
    with columns[4]:
        _botao_capitulos(folder, summary)
    with columns[5]:
        _botao_rastro(folder, summary)
    _obsidian_conversa(folder, summary)


def _botao_roteiro(folder: dict, summary: dict) -> None:
    try:
        with st.spinner(T("export.preparando")):
            data, name, mime = cached_roteiro(
                folder["fonte"],
                folder["slug"],
                summary["id"],
                summary.get("updated_at") or "",
                folder.get("label") or folder["slug"],
                st.session_state.get("idioma", i18n.PADRAO),
            )
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return
    except (ExportError, redacao.RedacaoError) as exc:
        st.error(str(exc))
        return
    st.download_button(
        T("roteiro.botao"),
        data=data,
        file_name=name,
        mime=mime,
        key=f"dl-{summary['id']}-roteiro",
        use_container_width=True,
        on_click=_registrar_exportacao,
        args=(folder["slug"], summary["id"], summary.get("updated_at") or "", "roteiro"),
    )


def _botao_capitulos(folder: dict, summary: dict) -> None:
    try:
        with st.spinner(T("export.preparando")):
            data, name, mime = cached_capitulos(
                folder["fonte"],
                folder["slug"],
                summary["id"],
                summary.get("updated_at") or "",
                folder.get("label") or folder["slug"],
                st.session_state.get("idioma", i18n.PADRAO),
            )
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return
    except (ExportError, redacao.RedacaoError) as exc:
        st.error(str(exc))
        return
    st.download_button(
        T("capitulos.botao"),
        data=data,
        file_name=name,
        mime=mime,
        key=f"dl-{summary['id']}-capitulos",
        use_container_width=True,
        on_click=_registrar_exportacao,
        args=(folder["slug"], summary["id"], summary.get("updated_at") or "", "capitulos"),
    )


def _botao_rastro(folder: dict, summary: dict) -> None:
    try:
        with st.spinner(T("export.preparando")):
            data, name, mime = cached_rastro(
                folder["fonte"],
                folder["slug"],
                summary["id"],
                summary.get("updated_at") or "",
                folder.get("label") or folder["slug"],
            )
    except CursorSessionsError as exc:
        st.error(exc.detail)
        return
    except (ExportError, redacao.RedacaoError) as exc:
        st.error(str(exc))
        return
    st.download_button(
        T("rastro.botao"),
        data=data,
        file_name=name,
        mime=mime,
        key=f"dl-{summary['id']}-rastro",
        use_container_width=True,
    )


def _obsidian_conversa(folder: dict, summary: dict) -> None:
    st.markdown(f"**{T('obsidian.titulo')}**")
    aviso = st.session_state.get("obsidian_trazer_msg") or {}
    if aviso.get("id") == summary["id"]:
        if aviso.get("novo"):
            st.success(T("obsidian.trazida"))
        else:
            st.info(T("obsidian.sem_novidade"))
    _mostrar_anotacao(folder, summary)
    with st.form("obsidian-gravar", border=False):
        st.text_input(T("obsidian.caminho"), key="obsidian_vault")
        sobrescrever = st.checkbox(T("obsidian.sobrescrever"))
        gravar = st.form_submit_button(T("obsidian.gravar"), width="stretch")
    if gravar:
        _gravar_conversa_no_vault(folder, summary, sobrescrever)
    else:
        _mostrar_nota_gravada(summary["id"])
    if st.button(T("obsidian.trazer"), key=f"trazer-{summary['id']}", width="stretch"):
        _trazer_do_vault(folder, summary)


def _gravar_conversa_no_vault(folder: dict, summary: dict, sobrescrever: bool) -> None:
    texto = st.session_state.get("obsidian_vault") or ""
    try:
        vault = obsidian_vault.validar_vault(texto)
        obsidian_vault.salvar_caminho(str(vault))
        dados = metadados.carregar()
        chave = metadados.chave(folder["slug"], summary["id"])
        registro = metadados.obter(dados, chave)
        with st.spinner(T("obsidian.gravando")):
            detalhe = load_detail(
                folder["fonte"],
                folder["slug"],
                summary["id"],
                summary.get("updated_at") or "",
                True,
            )
            nota = obsidian_vault.gravar_nota(
                vault,
                detalhe,
                folder,
                registro["tags"],
                registro["favorita"],
                sobrescrever=sobrescrever,
                hash_anterior=registro["hash_obsidian"],
                idioma=st.session_state.get("idioma", i18n.PADRAO),
            )
        if not nota.protegida:
            relativo = nota.arquivo.resolve().relative_to(vault.resolve()).as_posix()
            metadados.definir_obsidian(dados, chave, nota.hash_gerado, relativo)
            metadados.salvar(dados)
    except VaultError as exc:
        st.error(T(f"obsidian.erro.{exc.codigo}"))
        return
    except (CursorSessionsError, ExportError, MetadadosError, OSError) as exc:
        st.error(getattr(exc, "detail", None) or str(exc))
        return
    st.session_state["obsidian_nota"] = {
        "id": summary["id"],
        "arquivo": str(nota.arquivo),
        "uri": nota.uri,
        "protegida": nota.protegida,
        "nome": nota.arquivo.name,
    }
    _mostrar_nota_gravada(summary["id"])


def _mostrar_nota_gravada(session_id: str) -> None:
    nota = st.session_state.get("obsidian_nota") or {}
    if nota.get("id") != session_id or not nota.get("arquivo"):
        return
    if nota.get("protegida"):
        st.warning(T("obsidian.protegida", nome=nota.get("nome") or ""))
    else:
        st.success(T("obsidian.gravado", caminho=nota["arquivo"]))
    st.link_button(T("obsidian.abrir"), nota["uri"], width="stretch")


def _mostrar_anotacao(folder: dict, summary: dict) -> None:
    try:
        registro = metadados.obter(metadados.carregar(), metadados.chave(folder["slug"], summary["id"]))
    except MetadadosError as exc:
        st.error(str(exc))
        return
    texto = (registro.get("nota_obsidian") or "").strip()
    if not texto:
        return
    st.markdown(f"**{T('obsidian.anotacao')}**")
    st.markdown(texto)


def _trazer_do_vault(folder: dict, summary: dict) -> None:
    texto_vault = st.session_state.get("obsidian_vault") or ""
    try:
        vault = obsidian_vault.validar_vault(texto_vault)
        dados = metadados.carregar()
        chave = metadados.chave(folder["slug"], summary["id"])
        registro = metadados.obter(dados, chave)
        with st.spinner(T("obsidian.gravando")):
            detalhe = load_detail(
                folder["fonte"],
                folder["slug"],
                summary["id"],
                summary.get("updated_at") or "",
                True,
            )
            texto, novo = obsidian_vault.ler_anotacao(
                vault, detalhe, folder, registro["tags"], registro["favorita"],
                idioma=st.session_state.get("idioma", i18n.PADRAO),
            )
        metadados.definir_nota_obsidian(dados, chave, texto if novo else "")
        metadados.salvar(dados)
    except VaultError as exc:
        st.error(T(f"obsidian.erro.{exc.codigo}"))
        return
    except (CursorSessionsError, ExportError, MetadadosError, OSError) as exc:
        st.error(getattr(exc, "detail", None) or str(exc))
        return
    st.session_state["obsidian_trazer_msg"] = {"id": summary["id"], "novo": novo}
    st.rerun()


def _exportar_pasta(folder: dict, payload: dict) -> None:
    with st.expander(T("export.pasta")):
        formatos = st.multiselect(
            T("export.formatos"),
            options=["html", "md", "pdf"],
            default=["html", "md"],
            format_func=lambda item: {"html": "HTML", "md": "Markdown", "pdf": "PDF"}[item],
        )
        somente_novas = st.checkbox(T("export.so_novas"))
        if st.button(T("export.preparar_zip"), use_container_width=True, disabled=not formatos):
            conversas = []
            with st.spinner(T("export.preparando_zip")):
                for resumo in payload.get("sessions") or []:
                    detalhe = load_detail(folder["fonte"], folder["slug"], resumo["id"], resumo.get("updated_at") or "", True)
                    conversas.append((resumo, detalhe))
                conteudo, gravados = montar_zip(
                    folder, conversas, formatos, metadados.carregar(), somente_novas,
                    st.session_state.get("idioma", i18n.PADRAO),
                )
            st.session_state["zip_pronto"] = {
                "slug": folder["slug"],
                "nome": _nome_zip(folder),
                "dados": conteudo,
                "gravados": gravados,
            }
        pronto = st.session_state.get("zip_pronto")
        if pronto and pronto["slug"] == folder["slug"]:
            st.caption(T("export.arquivos_zip", n=len(pronto["gravados"])))
            st.download_button(
                T("export.baixar_zip"),
                data=pronto["dados"],
                file_name=pronto["nome"],
                mime="application/zip",
                use_container_width=True,
                on_click=_registrar_lote,
                args=(pronto["gravados"],),
            )
        st.divider()
        somente_novas_vault = st.checkbox(T("export.so_novas"), key="obsidian_so_novas")
        sobrescrever_vault = st.checkbox(T("obsidian.sobrescrever"), key="obsidian_sobrescrever_pasta")
        remover_ausentes = st.checkbox(T("obsidian.remover"), key="obsidian_remover")
        remover_editadas = st.checkbox(T("obsidian.remover_editadas"), key="obsidian_remover_editadas")
        if st.button(T("obsidian.gravar_pasta"), width="stretch"):
            _gravar_pasta_no_vault(
                folder, payload, somente_novas_vault, sobrescrever_vault, remover_ausentes, remover_editadas
            )


def _gravar_pasta_no_vault(
    folder: dict,
    payload: dict,
    somente_novas: bool,
    sobrescrever: bool,
    remover: bool,
    remover_editadas: bool,
) -> None:
    texto = st.session_state.get("obsidian_vault") or ""
    try:
        vault = obsidian_vault.validar_vault(texto)
        obsidian_vault.salvar_caminho(str(vault))
        conversas = []
        with st.spinner(T("obsidian.gravando_pasta")):
            for resumo in payload.get("sessions") or []:
                detalhe = load_detail(
                    folder["fonte"],
                    folder["slug"],
                    resumo["id"],
                    resumo.get("updated_at") or "",
                    True,
                )
                conversas.append((resumo, detalhe))
            dados = metadados.carregar()
            gravados, puladas, protegidas = obsidian_vault.gravar_pasta(
                vault, folder, conversas, dados, somente_novas, sobrescrever,
                idioma=st.session_state.get("idioma", i18n.PADRAO),
            )
            removidas: list[str] = []
            mantidas: list[str] = []
            if remover:
                ids = {resumo["id"] for resumo, _ in conversas}
                removidas, mantidas = obsidian_vault.remover_ausentes(
                    vault, folder, ids, dados, remover_editadas
                )
        for chave, fmt, atualizada in gravados:
            metadados.registrar_exportacao(dados, chave, fmt, atualizada)
        metadados.salvar(dados)
    except VaultError as exc:
        st.error(T(f"obsidian.erro.{exc.codigo}"))
        return
    except (CursorSessionsError, ExportError, MetadadosError, OSError) as exc:
        st.error(getattr(exc, "detail", None) or str(exc))
        return
    st.success(T("obsidian.resultado", gravadas=len(gravados), puladas=puladas))
    if protegidas:
        st.warning(T("obsidian.protegidas", nomes=", ".join(protegidas)))
    if remover:
        st.info(T("obsidian.removidas", n=len(removidas)))
        if mantidas:
            st.warning(T("obsidian.mantidas", nomes=", ".join(mantidas)))


def _nome_zip(folder: dict) -> str:
    base = str(folder.get("label") or folder["slug"])
    limpo = "".join("-" if c in '\\/:*?"<>|' else c for c in base).strip(" .-") or "conversas"
    return f"{limpo}.zip"


def _registrar_lote(gravados: list) -> None:
    dados = metadados.carregar()
    for chave, fmt, atualizada in gravados:
        metadados.registrar_exportacao(dados, chave, fmt, atualizada)
    metadados.salvar(dados)


def _registrar_exportacao(slug: str, session_id: str, updated_at: str, fmt: str) -> None:
    dados = metadados.carregar()
    metadados.registrar_exportacao(dados, metadados.chave(slug, session_id), fmt, updated_at)
    metadados.salvar(dados)


def _organizacao(folder: dict, summary: dict) -> None:
    chave = metadados.chave(folder["slug"], summary["id"])
    dados = metadados.carregar()
    registro = metadados.obter(dados, chave)
    st.markdown(f"**{T('org.titulo')}**")
    coluna_fav, coluna_tags = st.columns([1, 3])
    with coluna_fav:
        rotulo = T("org.favorita") if registro["favorita"] else T("org.favoritar")
        if st.button(rotulo, key=f"fav-{summary['id']}", use_container_width=True):
            metadados.alternar_favorita(dados, chave)
            metadados.salvar(dados)
            st.rerun()
    with coluna_tags:
        with st.form(key=f"tags-{summary['id']}", border=False):
            texto = st.text_input(
                T("org.tags"),
                value=", ".join(registro["tags"]),
                placeholder="oracle, migracao, postgres",
            )
            if st.form_submit_button(T("org.salvar_tags")):
                metadados.definir_tags(dados, chave, texto)
                metadados.salvar(dados)
                st.rerun()


def _visible(event: dict, view: str, show_tools: bool) -> bool:
    kind = event.get("kind")
    if kind == "tool" and not show_tools:
        return False
    if view == "conversation":
        return True
    return kind == view


def _plain(text: str) -> str:
    import html as html_lib

    return "<br>".join(html_lib.escape(line) for line in text.splitlines())


main()
