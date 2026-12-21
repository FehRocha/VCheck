"""
Interface do VChek: paleta de cores, CSS, componentes visuais reutilizáveis
e cotações de moedas.

Paleta "banco premium": azul-petróleo + dourado.
Regra de cores (cada cor tem um papel):
  teal     -> destaque, saldo positivo, pago, item ativo
  âmbar    -> pendente / vence em breve
  vermelho -> atrasado ou estourado (nunca decorativo)
  dourado  -> conquistas (streak, selo)

Todas as medidas de texto e espaço usam "rem", então o app inteiro cresce
junto em telas grandes (veja o bloco "telas grandes" no final do CSS).
"""

import requests
import streamlit as st

# ----------------------------------------------------------------- PALETA --
BG = "#0A1620"
BG_SIDEBAR = "#0D1C28"
CARD = "#102331"
CARD_2 = "#16303F"
BORDER = "#1A3345"
TEXT = "#E8EEF2"
MUTED = "#8FA5B5"
TEAL = "#2BB3B1"
TEAL_DARK = "#1F8A88"
GOLD = "#E8B84A"
AMBER = "#F2A65A"
DANGER = "#F0716F"
ON_TEAL = "#06202B"

MESES_PT = [
    "", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

# ícones de categoria (nomes do Material Symbols, já embutido no Streamlit)
CATEGORY_ICONS = {
    "Moradia": "home",
    "Contas Fixas": "bolt",
    "Alimentação": "restaurant",
    "Transporte": "directions_car",
    "Saúde": "health_and_safety",
    "Educação": "school",
    "Lazer": "sports_esports",
    "Dívidas": "credit_card",
    "Assinaturas": "subscriptions",
    "Outros": "category",
}

_CSS_VARS = (
    ":root{"
    f"--bg:{BG};--card:{CARD};--card2:{CARD_2};--border:{BORDER};--text:{TEXT};"
    f"--muted:{MUTED};--teal:{TEAL};--gold:{GOLD};--amber:{AMBER};--danger:{DANGER};"
    f"--on-teal:{ON_TEAL};--sidebar:{BG_SIDEBAR};"
    "}"
)

_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; font-variant-numeric: tabular-nums; }
.stApp { background: var(--bg); color: var(--text); }
h1, h2, h3, h4 { color: var(--text) !important; font-weight: 600 !important; letter-spacing: -0.01em; }
p, label, span, li { color: var(--text); }
#MainMenu, footer, [data-testid="stDeployButton"], [data-testid="stMainMenu"] { display: none !important; }

/* ---- estrutura: topo enxuto, sem faixas vazias ---- */
header[data-testid="stHeader"] { background: transparent; height: 2.2rem; min-height: 0; pointer-events: none; }
header[data-testid="stHeader"] button, header[data-testid="stHeader"] a { pointer-events: auto; }
.block-container { max-width: min(1800px, 100%) !important; padding: 1rem 2.4rem 2rem 3.6rem !important; }
section[data-testid="stSidebar"] { background: var(--sidebar); border-right: 1px solid var(--border); }
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { height: 2.2rem !important; min-height: 0 !important; padding: 0 .8rem !important; margin: 0 !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding: .2rem 1rem 1rem !important; }
section[data-testid="stSidebar"] hr { margin: .8rem 0 !important; opacity: .15; }

/* ---- sem traço de digitação (só nos campos de texto de verdade) ---- */
.stApp, .stApp * { caret-color: transparent; }
input, textarea, [contenteditable="true"] { caret-color: var(--teal) !important; }
[data-baseweb="select"] input { caret-color: transparent !important; }
.hero, .tile, .panel, .line, .sec, .topbar, .brand, .chip, .empty, .dayrow, .bar, .ticker-box { user-select: none; -webkit-user-select: none; }

.ms { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; font-size: 1.25rem; line-height: 1;
      letter-spacing: normal; text-transform: none; display: inline-block; white-space: nowrap; direction: ltr;
      -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased; vertical-align: middle; }

.topbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: .9rem; }
.brand { display: flex; align-items: center; gap: .6rem; font-size: 1.25rem; font-weight: 600; }
.brand img { width: 2rem; height: 2rem; border-radius: .55rem; }

.hero { background: var(--card); border: 1px solid var(--border); border-radius: 1.4rem; padding: 1.3rem; margin-bottom: .8rem; }
.hero .lbl { font-size: .78rem; color: var(--muted); letter-spacing: .06em; text-transform: uppercase; }
.hero .big { font-size: 2.6rem; font-weight: 600; line-height: 1.15; margin: .4rem 0 .15rem; }
.hero .sub { font-size: .85rem; color: var(--muted); }
.bar { height: .45rem; border-radius: .3rem; background: var(--border); margin: .9rem 0; overflow: hidden; }
.bar > i { display: block; height: 100%; border-radius: .3rem; }
.chip { display: inline-flex; align-items: center; gap: .4rem; border-radius: 999px; padding: .3rem .8rem; font-size: .84rem; font-weight: 500; }
.chip.gold { background: #2A2312; border: 1px solid #5C4A1A; color: var(--gold); }
.chip.teal { background: #0F2E33; border: 1px solid #1D5A5C; color: var(--teal); }
.chip.red { background: #331A1F; border: 1px solid #6A2E36; color: var(--danger); }

.grid2, .grid3 { display: grid; gap: .65rem; margin-bottom: .8rem; }
.grid2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.grid3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.tile { background: var(--card); border: 1px solid var(--border); border-radius: 1rem; padding: .9rem; }
.tile .lbl { font-size: .78rem; color: var(--muted); }
.tile .val { font-size: 1.3rem; font-weight: 600; margin-top: .25rem; }
.tile .sub { font-size: .75rem; color: var(--muted); margin-top: .15rem; }

.sec { display: flex; justify-content: space-between; align-items: baseline; font-size: 1.05rem; font-weight: 600; margin: 1.1rem 0 .4rem; }
.sec small { font-size: .78rem; font-weight: 400; color: var(--muted); }
.panel { background: var(--card); border: 1px solid var(--border); border-radius: 1.1rem; padding: .9rem 1rem; margin-bottom: .8rem; }

.line { display: flex; align-items: center; gap: .75rem; }
.ic { width: 2.4rem; height: 2.4rem; border-radius: .7rem; background: var(--card2); display: flex; align-items: center; justify-content: center; color: var(--teal); flex: none; }
.line .mid { flex: 1; min-width: 0; }
.line .t { font-size: .95rem; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.line .s { font-size: .78rem; color: var(--muted); }
.line .amt { font-size: .92rem; font-weight: 500; text-align: right; white-space: nowrap; }
.s.warn { color: var(--amber); } .s.late { color: var(--danger); } .s.ok { color: var(--teal); }
.rowline { border-top: 1px solid var(--border); margin: .5rem 0; }

.empty { text-align: center; padding: 1.5rem .9rem; background: var(--card); border: 1px dashed var(--border); border-radius: 1.1rem; color: var(--muted); font-size: .9rem; }
.empty .ms { font-size: 2.1rem; color: var(--teal); }
.empty .t { color: var(--text); font-weight: 600; margin-top: .4rem; }

.badge { display: inline-block; padding: .1rem .55rem; border-radius: 999px; font-size: .7rem; background: #0F2E33; color: var(--teal); border: 1px solid #1D5A5C; }

.dayrow { display: flex; gap: .75rem; padding: .6rem 0; border-top: 1px solid var(--border); }
.daybox { width: 2.9rem; flex: none; align-self: flex-start; text-align: center; background: var(--card2); border-radius: .75rem; padding: .4rem 0; }
.daybox b { display: block; font-size: 1.1rem; } .daybox span { font-size: .7rem; color: var(--muted); }
.daybox.today { background: var(--teal); } .daybox.today b, .daybox.today span { color: var(--on-teal); }
.cal-day { border-radius: .75rem; padding: .5rem .4rem; min-height: 4.9rem; background: var(--card); border: 1px solid var(--border); }
.cal-day.today { border-color: var(--teal); box-shadow: 0 0 0 1px var(--teal); }
.cal-day .num { font-size: .75rem; color: var(--muted); font-weight: 600; }
.cal-day .item { font-size: .7rem; margin-top: .25rem; padding: .1rem .3rem; border-radius: .4rem; background: #3B2A1F; color: var(--amber); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cal-day .item.paid { background: #0F2E33; color: var(--teal); text-decoration: line-through; }
.cal-head { text-align: center; font-size: .75rem; color: var(--muted); font-weight: 600; }
.st-key-cal_list { display: none; }

.ticker-title { font-size: .7rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; font-weight: 600; margin-bottom: .4rem; }
.ticker-box { background: var(--card); border: 1px solid var(--border); border-radius: .8rem; padding: .5rem .75rem; }
.ticker-row { display: flex; justify-content: space-between; gap: .5rem; font-size: .8rem; padding: .2rem 0; }
.ticker-row .name { color: var(--muted); } .ticker-row .value { font-weight: 600; text-align: right; }
.up { color: var(--teal); font-size: .7rem; } .down { color: var(--danger); font-size: .7rem; }

/* ---- botões e campos ---- */
.stButton > button, .stDownloadButton > button { border-radius: .75rem; font-weight: 500; border: 1px solid var(--border); background: var(--card); color: var(--text); min-height: 2.6rem; }
.stButton > button[kind="primary"], .stFormSubmitButton > button { background: var(--teal); color: var(--on-teal); border: none; font-weight: 600; }
.stFormSubmitButton > button p, .stButton > button[kind="primary"] p { color: var(--on-teal) !important; }
div[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--border); border-radius: .9rem; }
div[data-testid="stForm"] { background: var(--card); border: 1px solid var(--border); border-radius: 1.1rem; }
div[data-testid="stToggle"] { transform: scale(1.2); transform-origin: right center; }
input, textarea, [data-baseweb="select"] > div { border-radius: .75rem !important; }

/* ---- menu lateral (computador): botões comuns, o ativo é marcado por mark_active() ---- */
.st-key-sidenav [data-testid="stVerticalBlock"] { gap: .4rem; }
.st-key-sidenav button { justify-content: flex-start; min-height: 2.7rem; padding: 0 .9rem; font-size: .95rem; }
.st-key-sidenav button > div { justify-content: flex-start; gap: .65rem; }
.st-key-sidenav button:hover { border-color: var(--teal); }

.st-key-menu_list button { justify-content: flex-start; min-height: 3.4rem; font-size: 1rem; padding-left: 1rem; }
.st-key-backmore button { min-height: 2.4rem; }

/* ---- celular ---- */
@media (max-width: 800px) {
  .block-container { padding: 2.7rem .8rem 8rem !important; }
}
@media (max-width: 640px) {
  [data-testid="stHorizontalBlock"]:not([class*="st-key-keep"] [data-testid="stHorizontalBlock"]):not([class*="st-key-stack"] [data-testid="stHorizontalBlock"]) { flex-wrap: wrap !important; gap: .6rem !important; }
  [data-testid="stHorizontalBlock"]:not([class*="st-key-keep"] [data-testid="stHorizontalBlock"]):not([class*="st-key-stack"] [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"] { flex: 1 1 calc(50% - .6rem) !important; min-width: calc(50% - .6rem) !important; }
  [class*="st-key-keep"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .4rem !important; align-items: center; }
  [class*="st-key-keep"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0 !important; }
  .grid3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero .big { font-size: 2.3rem; }
  .st-key-cal_grid { display: none !important; }
  .st-key-cal_list { display: block !important; }
}

/* ---- barra de baixo (celular): 5 botões; o do meio (+) é o botão de gasto ---- */
.st-key-keep_bottomnav { position: fixed; left: 0; right: 0; bottom: 0; z-index: 999; background: var(--sidebar);
    border-top: 1px solid var(--border); padding: .2rem .4rem calc(.45rem + env(safe-area-inset-bottom)); }
.st-key-keep_bottomnav [data-testid="stHorizontalBlock"] { gap: 0 !important; flex-wrap: nowrap !important; max-width: 36rem; margin: 0 auto; align-items: flex-end; }
.st-key-keep_bottomnav [data-testid="stColumn"] { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
.st-key-keep_bottomnav button { background: transparent !important; border: none !important; box-shadow: none !important; color: var(--muted); min-height: 3.2rem; padding: .2rem 0; width: 100%; }
.st-key-keep_bottomnav button > div, .st-key-keep_bottomnav button span[data-has-shortcut] { flex-direction: column !important; align-items: center; justify-content: center; gap: .1rem; }
.st-key-keep_bottomnav button p { font-size: .7rem; color: inherit; margin: 0; line-height: 1.2; }
.st-key-keep_bottomnav button span[data-testid="stIconMaterial"] { font-size: 1.6rem; }
.st-key-keep_bottomnav button * { color: inherit; }
.st-key-bot_spending button { background: var(--teal) !important; color: var(--on-teal) !important; border-radius: 50% !important; width: 3.6rem !important; height: 3.6rem !important;
    min-height: 0 !important; margin: -1.5rem auto 0; border: .25rem solid var(--bg) !important; }
.st-key-bot_spending button p { display: none; }
.st-key-bot_spending button * { color: var(--on-teal) !important; }

@media (min-width: 801px) {
  .st-key-keep_bottomnav, .st-key-backmore { display: none !important; }
  .topbar .brand img { display: none; }
}

/* ---- botão que reabre o menu lateral: sempre visível ---- */
[data-testid="stExpandSidebarButton"] { background: var(--card) !important; border: 1px solid var(--border) !important; border-radius: .6rem !important; color: var(--teal) !important; }
[data-testid="stExpandSidebarButton"] * { color: var(--teal) !important; }

/* ---- telas grandes: tudo cresce junto (as medidas usam rem) ---- */
@media (min-width: 1500px) { html { font-size: 17.5px; } }
@media (min-width: 1900px) { html { font-size: 19px; } }
@media (min-width: 2400px) { html { font-size: 21px; } }
"""


def inject_css():
    st.markdown(f"<style>{_CSS_VARS}{_CSS}</style>", unsafe_allow_html=True)


def mark_active(page_id: str, bottom_id: str):
    """Destaca, no menu lateral e na barra de baixo, a tela em que você está."""
    st.markdown(
        "<style>"
        f".st-key-side_{page_id} button{{background:var(--teal)!important;border-color:var(--teal)!important;}}"
        f".st-key-side_{page_id} button, .st-key-side_{page_id} button *{{color:var(--on-teal)!important;font-weight:600;}}"
        f".st-key-bot_{bottom_id}:not(.st-key-bot_spending) button, .st-key-bot_{bottom_id}:not(.st-key-bot_spending) button *{{color:var(--teal)!important;font-weight:600;}}"
        "</style>",
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------- FORMATAÇÃO --

def fmt_money(v: float) -> str:
    s = f"R$ {v:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def icon(name: str) -> str:
    return f'<span class="ms">{name}</span>'


def cat_icon(category: str) -> str:
    return icon(CATEGORY_ICONS.get(category, "category"))


def html(markup: str):
    """Renderiza HTML de uma linha só (evita o Markdown tratar indentação como código)."""
    st.markdown(" ".join(markup.split()), unsafe_allow_html=True)


# ------------------------------------------------------------ COMPONENTES --

def tiles(items, cols=2):
    """items: lista de (rótulo, valor, cor, sub). Mostra em grade de `cols` colunas."""
    parts = []
    for label, value, color, sub in items:
        sub_html = f'<div class="sub">{sub}</div>' if sub else ""
        parts.append(
            f'<div class="tile"><div class="lbl">{label}</div>'
            f'<div class="val" style="color:{color}">{value}</div>{sub_html}</div>'
        )
    html(f'<div class="grid{cols}">{"".join(parts)}</div>')


def progress_bar(pct: float, color: str = TEAL) -> str:
    pct = max(0.0, min(100.0, pct))
    return f'<div class="bar"><i style="width:{pct:.1f}%;background:{color}"></i></div>'


def section(title: str, hint: str = ""):
    hint_html = f"<small>{hint}</small>" if hint else ""
    html(f'<div class="sec"><span>{title}</span>{hint_html}</div>')


def empty_state(icon_name: str, title: str, text: str):
    html(
        f'<div class="empty">{icon(icon_name)}<div class="t">{title}</div>'
        f'<div>{text}</div></div>'
    )


def line_row(ic: str, title: str, sub: str, amount: str, sub_class: str = "") -> str:
    return (
        f'<div class="line"><div class="ic">{ic}</div>'
        f'<div class="mid"><div class="t">{title}</div><div class="s {sub_class}">{sub}</div></div>'
        f'<div class="amt">{amount}</div></div>'
    )


def style_fig(fig, height=260):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT, family="Inter"), height=height,
        margin=dict(l=8, r=8, t=8, b=8),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", zeroline=False),
        legend=dict(orientation="h", y=1.15),
    )
    return fig


# --------------------------------------------------------------- COTAÇÕES --

# (código, nome exibido, par na AwesomeAPI)
CURRENCIES = [
    ("USD", "Dólar", "USDBRL"),
    ("EUR", "Euro", "EURBRL"),
    ("CAD", "Dólar canadense", "CADBRL"),
    ("BTC", "Bitcoin", "BTCBRL"),
]


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_currency_quotes():
    """Cotações em reais (AwesomeAPI, gratuita). Cache de 1 hora."""
    try:
        pairs = ",".join(f"{c}-BRL" for c, _, _ in CURRENCIES)
        resp = requests.get(f"https://economia.awesomeapi.com.br/json/last/{pairs}", timeout=6)
        resp.raise_for_status()
        data = resp.json()
        result = {}
        for code, _, key in CURRENCIES:
            item = data.get(key)
            if item:
                result[code] = {"value": float(item["bid"]),
                                "pct_change": float(item.get("pctChange", 0))}
        return result or None
    except Exception:
        return None


def render_quotes():
    st.markdown('<div class="ticker-title">Cotações · atualiza 1x por hora</div>',
                unsafe_allow_html=True)
    quotes = fetch_currency_quotes()
    if not quotes:
        html('<div class="ticker-box"><span style="font-size:.78rem;color:#8FA5B5">'
             'Cotações indisponíveis agora.</span></div>')
        return
    rows = ""
    for code, label, _ in CURRENCIES:
        q = quotes.get(code)
        if not q:
            continue
        cls = "up" if q["pct_change"] >= 0 else "down"
        arrow = "▲" if q["pct_change"] >= 0 else "▼"
        rows += (
            f'<div class="ticker-row"><span class="name">{label}</span>'
            f'<span class="value">{fmt_money(q["value"])} '
            f'<span class="{cls}">{arrow} {abs(q["pct_change"]):.2f}%</span></span></div>'
        )
    html(f'<div class="ticker-box">{rows}</div>')
