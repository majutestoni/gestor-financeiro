from __future__ import annotations

import html
import streamlit as st
from mysql.connector import Error as MySQLError

from gerenciador_financeiro import database

VINCULO_OPTIONS: list[str] = ["ATIVO", "CATEGORIA", "GERAL"]
VINCULO_LABELS: dict[str, str] = {
    "ATIVO": "Ativo",
    "CATEGORIA": "Categoria",
    "GERAL": "Geral",
}

PAGE_CSS = """
<style>
  .notes-header {
    padding: 16px 20px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.22);
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.14), rgba(59, 130, 246, 0.08));
    margin-bottom: 14px;
  }
  .notes-header h1 {
    margin: 0;
    font-size: 1.55rem;
    line-height: 1.25;
  }
  .notes-header p {
    margin: 4px 0 0;
    font-size: 0.9rem;
    opacity: 0.82;
  }
  .note-badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid rgba(128, 128, 128, 0.3);
    background: rgba(128, 128, 128, 0.10);
    margin-right: 6px;
  }
  .note-body {
    white-space: pre-wrap;
    line-height: 1.5;
    margin-top: 8px;
  }
  .note-meta {
    font-size: 0.78rem;
    opacity: 0.7;
    margin-top: 8px;
  }
</style>
"""


@st.cache_data(ttl=60)
def _get_link_options() -> tuple[list[str], list[str]]:
    return database.listar_ativos_e_categorias()


def _apply_reset_if_needed() -> None:
    if st.session_state.pop("reset_note_form", False):
        st.session_state["note_type"] = "ATIVO"
        st.session_state["note_target"] = None
        st.session_state["note_title"] = ""
        st.session_state["note_content"] = ""
        st.session_state["note_pinned"] = False


def _render_header() -> None:
    st.markdown(PAGE_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="notes-header">
          <h1>📝 Anotações</h1>
          <p>Registre teses, lembretes ou observações vinculadas a um ativo, categoria ou gerais.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    try:
        st.set_page_config(page_title="Anotações", page_icon="📝", layout="wide")
    except st.StreamlitAPIException:
        pass

    _render_header()
    _apply_reset_if_needed()

    if st.session_state.pop("note_flash", False):
        st.toast("Anotação salva!", icon="✅")
        st.success("Anotação registrada com sucesso.")

    ativos, categorias = _get_link_options()

    with st.container(border=True):
        st.subheader("Nova anotação")

        c_tipo, c_alvo, c_pin = st.columns([1.3, 2.5, 1.0], vertical_alignment="bottom")
        with c_tipo:
            vinculo_tipo = st.selectbox(
                "Vincular a",
                options=VINCULO_OPTIONS,
                format_func=lambda k: VINCULO_LABELS[k],
                key="note_type",
            )

        with c_alvo:
            if vinculo_tipo == "ATIVO":
                vinculo_valor = st.selectbox(
                    "Ativo",
                    options=ativos,
                    index=None,
                    placeholder="Ex.: BBDC3, HGLG11, AUPO11...",
                    accept_new_options=True,
                    key="note_target_ativo",
                )
            elif vinculo_tipo == "CATEGORIA":
                vinculo_valor = st.selectbox(
                    "Categoria",
                    options=categorias,
                    index=None,
                    placeholder="Ex.: Estudo, Carro, Assinatura...",
                    accept_new_options=True,
                    key="note_target_cat",
                )
            else:
                vinculo_valor = None
                st.text_input("Vínculo", value="Anotação geral", disabled=True)

        with c_pin:
            fixada = st.checkbox("Fixar no topo", key="note_pinned")

        with st.form("form_note", clear_on_submit=False):
            titulo = st.text_input(
                "Título",
                placeholder="Ex.: Meta de preço médio, revisão de contrato...",
                key="note_title",
            )
            conteudo = st.text_area(
                "Anotação",
                height=120,
                placeholder="Escreva seus detalhes aqui...",
                key="note_content",
            )
            salvar = st.form_submit_button("Salvar anotação", type="primary", width="stretch")

        if salvar:
            valor_limpo = (vinculo_valor or "").strip()
            erros: list[str] = []
            if vinculo_tipo in ("ATIVO", "CATEGORIA") and not valor_limpo:
                erros.append(f"Selecione ou digite um(a) {VINCULO_LABELS[vinculo_tipo].lower()}.")
            if not titulo.strip():
                erros.append("Informe um título.")
            if not conteudo.strip():
                erros.append("Escreva o conteúdo da anotação.")

            if erros:
                st.error(" • " + "\n • ".join(erros))
            else:
                try:
                    database.inserir_anotacao(
                        vinculo_tipo=vinculo_tipo,
                        vinculo_valor=valor_limpo if vinculo_tipo != "GERAL" else None,
                        titulo=titulo,
                        conteudo=conteudo,
                        fixada=fixada,
                    )
                    _get_link_options.clear()
                except (MySQLError, RuntimeError) as exc:
                    st.error(f"Erro ao salvar anotação: {exc}")
                else:
                    st.session_state["reset_note_form"] = True
                    st.session_state["note_flash"] = True
                    st.rerun()

    st.divider()
    st.subheader("Anotações salvas")

    f1, f2, f3 = st.columns([1.3, 1.7, 2.5], vertical_alignment="bottom")
    with f1:
        filtro_tipo = st.selectbox(
            "Tipo de vínculo",
            options=["TODOS", "ATIVO", "CATEGORIA", "GERAL"],
            format_func=lambda k: "Todos" if k == "TODOS" else VINCULO_LABELS[k],
            key="filter_note_type",
        )
    with f2:
        opcoes_filtro = ["Todos"] + sorted({*ativos, *categorias})
        filtro_valor = st.selectbox(
            "Ativo / Categoria",
            options=opcoes_filtro,
            key="filter_note_target",
        )
    with f3:
        filtro_busca = st.text_input(
            "Buscar nas anotações",
            placeholder="Título, conteúdo ou sigla...",
            key="filter_note_search",
        )

    try:
        notas = database.listar_anotacoes(
            vinculo_tipo=filtro_tipo,
            vinculo_valor=None if filtro_valor == "Todos" else filtro_valor,
            termo=filtro_busca,
        )
    except (MySQLError, RuntimeError) as exc:
        st.error(f"Erro ao carregar anotações: {exc}")
        return

    if not notas:
        st.info("Nenhuma anotação encontrada com os filtros atuais.")
        return

    for nota in notas:
        nota_id = int(nota["id"])
        tipo = str(nota.get("vinculo_tipo") or "GERAL")
        valor = nota.get("vinculo_valor")
        titulo_txt = html.escape(str(nota.get("titulo") or ""))
        conteudo_txt = html.escape(str(nota.get("conteudo") or ""))
        is_pinned = bool(nota.get("fixada"))
        atualizado = str(nota.get("atualizado_em") or "")

        with st.container(border=True):
            col_main, col_actions = st.columns([6.5, 1.5])
            with col_main:
                pin_badge = '<span class="note-badge">📌 Fixada</span>' if is_pinned else ""
                vinculo_txt = VINCULO_LABELS.get(tipo, tipo)
                if valor:
                    vinculo_txt = f"{vinculo_txt}: {html.escape(str(valor))}"
                st.markdown(
                    f"""
                    <div>{pin_badge}<span class="note-badge">{vinculo_txt}</span></div>
                    <h4 style="margin:6px 0 0;">{titulo_txt}</h4>
                    <div class="note-body">{conteudo_txt}</div>
                    <div class="note-meta">Atualizada em: {html.escape(atualizado)}</div>
                    """,
                    unsafe_allow_html=True,
                )
            with col_actions:
                pin_label = "Desafixar" if is_pinned else "Fixar"
                if st.button(pin_label, key=f"pin_{nota_id}", width="stretch"):
                    database.alternar_fixar_anotacao(nota_id, not is_pinned)
                    st.rerun()
                if st.button("Excluir", key=f"del_{nota_id}", width="stretch"):
                    database.excluir_anotacao(nota_id)
                    st.rerun()


main()