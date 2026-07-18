"""Agente BI — interfaz web (Streamlit).

Dos vistas sobre el mismo motor: **Chat** (consultas en lenguaje natural) y
**Configuración** (API key de Groq, conexión y modelos semánticos con sus prompts
editables). Toda la lógica se delega en ``Copilot``; la config se persiste en
``config/user_config.json`` vía ``config.store``.
"""

from __future__ import annotations

import streamlit as st

from config.store import ModelConfig, load_config, save_config
from core.copilot import Copilot, build_copilot
from services.powerbi_client import PowerBIClient
from utils.formatting import short_title

# ── CONFIGURACIÓN DE LA PÁGINA ───────────────────────────────
st.set_page_config(page_title="Agente BI", page_icon="🟢", layout="wide")

# ── ESTILOS — TEMA OSCURO ESMERALDA ──────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg:         #0A0F0D;
    --surface:    #121A16;
    --surface-2:  #0E1512;
    --border:     rgba(255,255,255,0.08);
    --border-2:   rgba(255,255,255,0.14);
    --accent:     #10B981;
    --accent-2:   #059669;
    --accent-soft:rgba(16,185,129,0.12);
    --text:       #E6EFEA;
    --muted:      #7C8B84;
    --error:      #F87171;
}

*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp { background: var(--bg); color: var(--text); }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 0 !important; max-width: 100% !important; }

/* ── SIDEBAR ─────────────────────────────────────────────── */
section[data-testid="stSidebar"] {
    background: var(--surface-2) !important;
    border-right: 1px solid var(--border) !important;
    width: 288px !important;
}
section[data-testid="stSidebar"] > div { padding: 0 !important; }
section[data-testid="stSidebar"] * { color: var(--text); }

.brand {
    padding: 1.5rem 1.25rem 1.1rem;
    border-bottom: 1px solid var(--border);
    display: flex; align-items: center; gap: 12px;
}
.brand-icon {
    width: 38px; height: 38px; border-radius: 11px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0; box-shadow: 0 4px 14px rgba(16,185,129,0.30);
}
.brand-name { font-size: 1.35rem; font-weight: 700; color: var(--text); letter-spacing: -0.5px; line-height: 1; }
.brand-sub { font-size: 0.56rem; color: var(--muted); letter-spacing: 2px; text-transform: uppercase; margin-top: 4px; font-weight: 600; }

.side-label { font-size: 0.6rem !important; color: var(--muted) !important; letter-spacing: 1.8px; text-transform: uppercase; font-weight: 600 !important; padding: 1rem 1.25rem 0.4rem; }
.hist-item { padding: 0.55rem 1.25rem; border-left: 2px solid transparent; margin: 1px 0; }
.hist-item.active { background: var(--accent-soft); border-left-color: var(--accent); }
.hist-title { font-size: 0.8rem; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 210px; line-height: 1.3; }
.hist-meta { font-size: 0.6rem; color: var(--muted); margin-top: 3px; display: flex; gap: 5px; align-items: center; }
.hist-tag { background: var(--accent-soft); color: var(--accent); font-size: 0.55rem; padding: 1px 6px; border-radius: 4px; font-weight: 600; letter-spacing: 0.4px; }
.sidebar-sep { border: none; border-top: 1px solid var(--border); margin: 0.75rem 1.1rem; }

/* Botones */
.stButton > button {
    background: rgba(255,255,255,0.05) !important; color: var(--text) !important;
    border: 1px solid var(--border-2) !important; border-radius: 10px !important;
    font-weight: 500 !important; font-family: 'Inter', sans-serif !important;
    padding: 0.55rem 1rem !important; font-size: 0.82rem !important;
    width: 100% !important; text-align: left !important; transition: all 0.14s !important;
}
.stButton > button:hover { background: var(--accent-soft) !important; border-color: var(--accent) !important; color: #fff !important; }

/* Inputs / textarea / selects */
.stTextInput > div > div > input, .stTextArea textarea {
    background: var(--surface) !important; border: 1px solid var(--border-2) !important;
    border-radius: 10px !important; color: var(--text) !important;
    font-family: 'Inter', sans-serif !important;
}
.stTextArea textarea { font-family: 'JetBrains Mono', monospace !important; font-size: 0.76rem !important; line-height: 1.5 !important; }
.stTextInput > div > div > input:focus, .stTextArea textarea:focus {
    border-color: var(--accent) !important; box-shadow: 0 0 0 2px var(--accent-soft) !important;
}
.stTextInput > div > div > input::placeholder { color: var(--muted) !important; }
.stTextInput > label, .stTextArea > label { color: var(--muted) !important; font-size: 0.72rem !important; }
.stSelectbox div[data-baseweb="select"] > div {
    background: var(--surface) !important; border-color: var(--border-2) !important; color: var(--text) !important;
}
[data-testid="stExpander"] { border: 1px solid var(--border) !important; border-radius: 12px !important; background: var(--surface) !important; margin-bottom: 0.6rem; }
[data-testid="stExpander"] summary { color: var(--text) !important; font-weight: 500 !important; }

/* ── TOPBAR ──────────────────────────────────────────────── */
.topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.9rem 2rem; border-bottom: 1px solid var(--border); background: rgba(18,26,22,0.7); backdrop-filter: blur(8px); position: sticky; top: 0; z-index: 100; }
.topbar-title { font-size: 0.85rem; font-weight: 500; color: var(--muted); letter-spacing: 0.3px; }
.model-pill { display: inline-flex; align-items: center; gap: 7px; background: var(--accent-soft); border: 1px solid rgba(16,185,129,0.35); border-radius: 99px; padding: 4px 12px 4px 9px; font-size: 0.68rem; color: var(--accent); font-weight: 600; letter-spacing: 0.4px; }
.model-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); }

/* ── CONTENIDO ───────────────────────────────────────────── */
.wrap { padding: 2.2rem 0; max-width: 840px; margin: 0 auto; width: 100%; }
.wrap-pad { padding: 2.2rem 2rem; max-width: 880px; margin: 0 auto; width: 100%; }
.cfg-h { font-size: 1.05rem; font-weight: 700; color: var(--text); margin: 1.6rem 0 0.2rem; }
.cfg-hint { font-size: 0.78rem; color: var(--muted); margin-bottom: 0.9rem; line-height: 1.5; }
.cfg-card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 1.2rem 1.3rem; margin-bottom: 1rem; }

.welcome { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 50vh; text-align: center; padding: 2rem; }
.welcome-icon { width: 76px; height: 76px; border-radius: 22px; background: linear-gradient(135deg, var(--accent), var(--accent-2)); display: flex; align-items: center; justify-content: center; margin: 0 auto 1.3rem; box-shadow: 0 10px 34px rgba(16,185,129,0.32); }
.welcome-title { font-size: 2.1rem; font-weight: 700; color: var(--text); letter-spacing: -1px; margin-bottom: 0.6rem; }
.welcome-sub { font-size: 0.95rem; color: var(--muted); max-width: 440px; line-height: 1.65; }

.msg { margin-bottom: 1.6rem; padding: 0 1rem; }
.msg-user-row { display: flex; justify-content: flex-end; }
.bubble-user { background: linear-gradient(135deg, var(--accent), var(--accent-2)); border-radius: 18px 18px 4px 18px; padding: 0.75rem 1.1rem; color: #04120C; font-size: 0.88rem; max-width: 74%; line-height: 1.5; font-weight: 500; }
.msg-bot-row { display: flex; gap: 12px; align-items: flex-start; }
.bot-avatar { width: 32px; height: 32px; border-radius: 10px; background: var(--surface); border: 1px solid var(--border-2); display: flex; align-items: center; justify-content: center; flex-shrink: 0; margin-top: 2px; }
.bot-body { flex: 1; min-width: 0; }
.model-badge { font-size: 0.6rem; color: var(--accent); font-weight: 600; letter-spacing: 1px; text-transform: uppercase; margin-bottom: 8px; }

.dax-card { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--accent); border-radius: 0 10px 10px 0; padding: 0.8rem 1rem; margin-bottom: 0.7rem; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; color: #A7F3D0; white-space: pre-wrap; word-break: break-word; line-height: 1.55; }
.dax-label { font-size: 0.55rem; letter-spacing: 1.5px; text-transform: uppercase; color: var(--muted); margin-bottom: 7px; font-weight: 600; }
.result-card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; }
.result-head { background: rgba(255,255,255,0.02); padding: 0.55rem 1rem; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--border); }
.result-head-label { font-size: 0.6rem; color: var(--muted); letter-spacing: 1.5px; text-transform: uppercase; font-weight: 600; }
.result-count { font-size: 0.62rem; color: var(--accent); font-weight: 600; }
.result-body { padding: 1rem; font-family: 'JetBrains Mono', monospace; font-size: 0.75rem; color: var(--text); white-space: pre; overflow-x: auto; line-height: 1.8; }
.error-card { background: rgba(248,113,113,0.07); border: 1px solid rgba(248,113,113,0.28); border-radius: 12px; padding: 0.8rem 1rem; color: var(--error); font-size: 0.8rem; line-height: 1.5; }

/* Barra de entrada */
.stTextInput > div > div > input { font-size: 0.9rem !important; padding: 0.9rem 1.2rem !important; caret-color: var(--accent) !important; }
.stFormSubmitButton > button, .stForm .stButton > button {
    background: linear-gradient(135deg, var(--accent), var(--accent-2)) !important; color: #04120C !important;
    border: none !important; border-radius: 11px !important; font-weight: 700 !important;
    font-family: 'Inter', sans-serif !important; padding: 0.6rem 1.5rem !important; font-size: 0.85rem !important;
    transition: all 0.15s !important; width: auto !important; text-align: center !important;
}
.stFormSubmitButton > button:hover { filter: brightness(1.08); transform: translateY(-1px); }
.stSpinner > div { border-top-color: var(--accent) !important; }
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.10); border-radius: 6px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
""",
    unsafe_allow_html=True,
)

# SVG del logo (reutilizado en sidebar y bienvenida).
_LOGO_SVG = (
    '<svg width="{w}" height="{w}" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg">'
    '<path d="M4 14.5 L9 9.5 L13 13.5 L20 6.5" stroke="{c}" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="20" cy="6.5" r="2" fill="{c}"/></svg>'
)


# ── ESTADO ───────────────────────────────────────────────────
if "config" not in st.session_state:
    st.session_state.config = load_config()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "historial_gpt" not in st.session_state:
    st.session_state.historial_gpt = []
if "conversaciones" not in st.session_state:
    st.session_state.conversaciones = []
if "conv_activa" not in st.session_state:
    st.session_state.conv_activa = None
if "view" not in st.session_state:
    st.session_state.view = "chat"

config = st.session_state.config


@st.cache_resource
def get_powerbi(adomd_path: str) -> PowerBIClient:
    """Cliente ADOMD cacheado por ruta (registrar el driver es costoso)."""
    return PowerBIClient(adomd_path)


copilot = build_copilot(config, powerbi=get_powerbi(config.adomd_path))


def persist() -> None:
    """Guarda la configuración actual en disco."""
    save_config(st.session_state.config)


def guardar_en_historial(pregunta: str) -> None:
    """Crea o actualiza la conversación activa en el historial lateral."""
    if st.session_state.conv_activa is None:
        conv = {
            "id": len(st.session_state.conversaciones),
            "titulo": short_title(pregunta),
            "msgs": st.session_state.messages.copy(),
        }
        st.session_state.conversaciones.insert(0, conv)
        st.session_state.conv_activa = conv["id"]
    else:
        for c in st.session_state.conversaciones:
            if c["id"] == st.session_state.conv_activa:
                c["msgs"] = st.session_state.messages.copy()
                break


# ── SIDEBAR ──────────────────────────────────────────────────
usuario = password = ""
modelo_forzado = None

with st.sidebar:
    st.markdown(
        f"""
    <div class="brand">
        <div class="brand-icon">{_LOGO_SVG.format(w=22, c="#04120C")}</div>
        <div>
            <div class="brand-name">Agente BI</div>
            <div class="brand-sub">Copilot BI</div>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    nav_chat, nav_cfg = st.columns(2)
    if nav_chat.button("💬 Chat", use_container_width=True):
        st.session_state.view = "chat"
        st.rerun()
    if nav_cfg.button("⚙ Configuración", use_container_width=True):
        st.session_state.view = "config"
        st.rerun()

    st.markdown('<hr class="sidebar-sep">', unsafe_allow_html=True)

    if st.session_state.view == "chat":
        if st.button("＋  Nueva consulta", key="nueva_conv", use_container_width=True):
            st.session_state.messages = []
            st.session_state.historial_gpt = []
            st.session_state.conv_activa = None
            st.rerun()

        st.markdown('<div class="side-label">Modelo semántico</div>', unsafe_allow_html=True)
        opciones = ["Auto (router)"] + config.model_names()
        seleccion = st.selectbox("Modelo", opciones, label_visibility="collapsed")
        modelo_forzado = None if seleccion == "Auto (router)" else seleccion

        st.markdown('<div class="side-label">Conexión</div>', unsafe_allow_html=True)
        usuario = st.text_input("Email", placeholder="tu@empresa.com", label_visibility="collapsed")
        password = st.text_input("Pass", placeholder="Contraseña", type="password", label_visibility="collapsed")

        if st.session_state.conversaciones:
            st.markdown('<hr class="sidebar-sep">', unsafe_allow_html=True)
            st.markdown('<div class="side-label">Historial</div>', unsafe_allow_html=True)
            for conv in st.session_state.conversaciones:
                activa = "active" if conv["id"] == st.session_state.conv_activa else ""
                modelos_usados = {
                    m["modelo"] for m in conv["msgs"] if m.get("role") == "bot" and "modelo" in m
                }
                tags = "".join(f'<span class="hist-tag">{mo}</span>' for mo in modelos_usados)
                st.markdown(
                    f'<div class="hist-item {activa}"><div class="hist-title">{conv["titulo"]}</div>'
                    f'<div class="hist-meta">{tags}</div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(conv["titulo"][:30], key=f"conv_{conv['id']}"):
                    st.session_state.messages = conv["msgs"].copy()
                    st.session_state.conv_activa = conv["id"]
                    st.session_state.historial_gpt = []
                    st.rerun()
    else:
        st.markdown('<div class="side-label">Editá desde el panel →</div>', unsafe_allow_html=True)


# ── TOPBAR ───────────────────────────────────────────────────
if st.session_state.view == "config":
    topbar_title, pill = "Configuración", "⚙ Ajustes"
else:
    topbar_title = "Panel de Control Inteligente"
    pill = f"Modelo: {modelo_forzado or 'Auto'}"

st.markdown(
    f"""
<div class="topbar">
    <div class="topbar-title">{topbar_title}</div>
    <div class="model-pill"><div class="model-dot"></div>{pill}</div>
</div>
""",
    unsafe_allow_html=True,
)


# ── VISTA: CONFIGURACIÓN ─────────────────────────────────────
def render_config() -> None:
    cfg = st.session_state.config
    st.markdown('<div class="wrap-pad">', unsafe_allow_html=True)

    # --- Groq / LLM ---
    st.markdown('<div class="cfg-h">Groq / LLM</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="cfg-hint">API key y modelos que traducen tus preguntas a DAX. '
        "Se guarda localmente (no se commitea).</div>",
        unsafe_allow_html=True,
    )
    if not cfg.groq_api_key:
        st.warning("Todavía no cargaste una API key de Groq. Sin ella no se puede generar DAX.")
    with st.form("form_llm"):
        api = st.text_input("API Key de Groq", value=cfg.groq_api_key, type="password")
        c1, c2 = st.columns(2)
        model = c1.text_input("Modelo (DAX)", value=cfg.groq_model)
        rmodel = c2.text_input("Modelo router", value=cfg.groq_router_model)
        if st.form_submit_button("Guardar LLM"):
            cfg.groq_api_key = api.strip()
            cfg.groq_model = model.strip()
            cfg.groq_router_model = rmodel.strip()
            persist()
            st.success("Configuración de LLM guardada.")
            st.rerun()

    # --- Power BI ---
    st.markdown('<div class="cfg-h">Power BI</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="cfg-hint">Workspace (endpoint XMLA) y ruta del driver ADOMD.NET.</div>',
        unsafe_allow_html=True,
    )
    with st.form("form_pbi"):
        ws = st.text_input("Workspace XMLA URL", value=cfg.xmla_server)
        adomd = st.text_input("Ruta ADOMD.NET", value=cfg.adomd_path)
        if st.form_submit_button("Guardar Power BI"):
            cfg.xmla_server = ws.strip()
            cfg.adomd_path = adomd.strip()
            persist()
            st.success("Configuración de Power BI guardada.")
            st.rerun()

    # --- Modelos semánticos ---
    st.markdown('<div class="cfg-h">Modelos semánticos</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="cfg-hint">Cada modelo tiene su <b>dataset</b> y su <b>prompt</b> (el contexto '
        "que le das a la IA: tablas, campos y medidas). Editalo cuando aparezcan parámetros nuevos.</div>",
        unsafe_allow_html=True,
    )

    for m in list(cfg.models):
        with st.expander(f"🟢  {m.name}   ·   dataset: {m.catalog}"):
            with st.form(f"form_model_{m.name}"):
                catalog = st.text_input("Dataset / catalog", value=m.catalog)
                prompt = st.text_area("Prompt (contexto para la IA)", value=m.prompt, height=340)
                fb = st.text_input("DAX de respaldo (fallback)", value=m.fallback_dax)
                col_g, col_d = st.columns([3, 1])
                guardar = col_g.form_submit_button("Guardar cambios")
                eliminar = col_d.form_submit_button("Eliminar")
            if guardar:
                cfg.upsert_model(ModelConfig(m.name, catalog.strip(), prompt.strip(), fb.strip()))
                persist()
                st.success(f"Modelo «{m.name}» guardado.")
                st.rerun()
            if eliminar:
                if len(cfg.models) <= 1:
                    st.error("Tiene que quedar al menos un modelo.")
                else:
                    cfg.delete_model(m.name)
                    persist()
                    st.rerun()

    with st.expander("＋  Nuevo modelo semántico"):
        with st.form("form_new_model"):
            nname = st.text_input("Nombre (ej: Compras)")
            ncat = st.text_input("Dataset / catalog")
            nprompt = st.text_area(
                "Prompt (contexto para la IA)",
                value="Sos un experto en DAX para Power BI. Generá UNA sola consulta DAX que empiece con EVALUATE.\n\n=== TABLAS Y CAMPOS ===\n...",
                height=260,
            )
            nfb = st.text_input("DAX de respaldo (fallback)", value='EVALUATE ROW("Resultado", BLANK())')
            if st.form_submit_button("Crear modelo"):
                if not nname.strip() or not ncat.strip():
                    st.error("El nombre y el dataset son obligatorios.")
                elif nname.strip() in cfg.model_names():
                    st.error("Ya existe un modelo con ese nombre.")
                else:
                    cfg.upsert_model(
                        ModelConfig(nname.strip(), ncat.strip(), nprompt.strip(), nfb.strip())
                    )
                    persist()
                    st.success(f"Modelo «{nname.strip()}» creado.")
                    st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# ── VISTA: CHAT ──────────────────────────────────────────────
def render_chat() -> None:
    st.markdown('<div class="wrap">', unsafe_allow_html=True)

    if not st.session_state.messages:
        st.markdown(
            f"""
        <div class="welcome">
            <div class="welcome-icon">{_LOGO_SVG.format(w=38, c="#04120C")}</div>
            <div class="welcome-title">Agente BI</div>
            <div class="welcome-sub">Consultá tus indicadores en lenguaje natural, conectándote
            directamente a tus modelos semánticos de Power BI.</div>
        </div>
        """,
            unsafe_allow_html=True,
        )
        ejemplos = ["Ventas totales de 2025", "Ventas por marca en mayo 2026", "Productos a reponer"]
        cols = st.columns(len(ejemplos))
        for col, ej in zip(cols, ejemplos):
            if col.button(ej, key=f"ej_{ej}", use_container_width=True):
                st.session_state.enviar_pregunta = ej
                st.rerun()
    else:
        for m in st.session_state.messages:
            if m["role"] == "user":
                st.markdown(
                    f'<div class="msg"><div class="msg-user-row"><div class="bubble-user">{m["content"]}</div></div></div>',
                    unsafe_allow_html=True,
                )
                continue
            dax_html = (
                f'<div class="dax-card"><div class="dax-label">DAX generado • {m.get("modelo", "")}</div>{m.get("dax", "")}</div>'
                if m.get("dax")
                else ""
            )
            if m.get("status") == "success":
                cuerpo = f"""{dax_html}
                    <div class="result-card">
                        <div class="result-head">
                            <span class="result-head-label">Resultado</span>
                            <span class="result-count">● {m.get('rows', 0)} filas</span>
                        </div>
                        <div class="result-body">{m['content']}</div>
                    </div>"""
                avatar = _LOGO_SVG.format(w=18, c="#10B981")
            else:
                cuerpo = f'{dax_html}<div class="error-card"><strong>Error de ejecución:</strong><br>{m["content"]}</div>'
                avatar = '<span style="color:#F87171;font-weight:700;">!</span>'
            st.markdown(
                f"""
            <div class="msg"><div class="msg-bot-row">
                <div class="bot-avatar">{avatar}</div>
                <div class="bot-body"><div class="model-badge">{m.get('modelo', '')}</div>{cuerpo}</div>
            </div></div>
            """,
                unsafe_allow_html=True,
            )

    st.markdown("</div>", unsafe_allow_html=True)

    # Barra de entrada
    pregunta_input = st.session_state.pop("enviar_pregunta", "")
    with st.form(key="chat_form", clear_on_submit=True):
        col_inp, col_btn = st.columns([6, 1])
        with col_inp:
            pregunta = st.text_input(
                "Consultar",
                value=pregunta_input,
                placeholder="Hacé una consulta sobre tus datos...",
                label_visibility="collapsed",
            )
        with col_btn:
            submit = st.form_submit_button("Enviar")

    if submit and pregunta.strip():
        st.session_state.messages.append({"role": "user", "content": pregunta})

        if not (usuario and password and config.xmla_server):
            st.session_state.messages.append(
                {
                    "role": "bot",
                    "status": "error",
                    "modelo": "Sistema",
                    "content": "Ingresá tu email y contraseña de Power BI en la barra lateral (y verificá el workspace en Configuración).",
                }
            )
            st.rerun()

        with st.spinner("Clasificando intención y generando DAX..."):
            result = copilot.answer(
                pregunta,
                server=config.xmla_server,
                user=usuario,
                password=password,
                modelo=modelo_forzado,
                history=st.session_state.historial_gpt,
            )
            st.session_state.historial_gpt += Copilot.history_lines(pregunta, result.dax)

            if result.ok and result.df is not None:
                st.session_state.messages.append(
                    {
                        "role": "bot",
                        "status": "success",
                        "modelo": result.modelo,
                        "dax": result.dax,
                        "rows": result.rows,
                        "content": result.df.to_string(index=False),
                    }
                )
            else:
                st.session_state.messages.append(
                    {
                        "role": "bot",
                        "status": "error",
                        "modelo": result.modelo,
                        "dax": result.dax,
                        "content": result.error,
                    }
                )

        guardar_en_historial(pregunta)
        st.rerun()


# ── ROUTER DE VISTAS ─────────────────────────────────────────
if st.session_state.view == "config":
    render_config()
else:
    render_chat()
