"""Conta e backup: sair, exportar dados e ver onde estão salvos."""
import io
import json
import zipfile

import pandas as pd
import streamlit as st

import auth
import database as db
import ui


def _zip_csv(data: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for table, rows in data.items():
            z.writestr(f"{table}.csv", pd.DataFrame(rows).to_csv(index=False))
    return buf.getvalue()


def render(ctx):
    ui.section("Conta")
    user = auth.current_user_name()
    if user:
        ui.html(f'<div class="panel"><div class="line"><div class="ic">{ui.icon("person")}</div>'
                f'<div class="mid"><div class="t">{user}</div><div class="s ok">Conectado neste aparelho</div></div></div></div>')
        auth.render_logout_button()
        st.caption("Em computador que não é seu (trabalho, por exemplo), use Sair ao terminar.")
    else:
        ui.html('<div class="panel"><div class="t">Login desativado</div>'
                '<div class="s">Configure AUTH_USERNAME e uma senha nos Secrets para exigir login.</div></div>')

    ui.section("Backup dos dados")
    data = db.export_all()
    stamp = ctx.today.isoformat()
    c1, c2 = st.columns(2)
    c1.download_button("Baixar backup (JSON)", data=json.dumps(data, ensure_ascii=False, indent=2, default=str),
                       file_name=f"vchek-backup-{stamp}.json", mime="application/json", width="stretch")
    c2.download_button("Baixar planilhas (CSV)", data=_zip_csv(data), file_name=f"vchek-planilhas-{stamp}.zip",
                       mime="application/zip", width="stretch")
    total = sum(len(v) for v in data.values())
    st.caption(f"Dados salvos em: {db.backend_name()} · {total} registro(s)")

    ui.section("Sobre")
    tested = "1.68.0"
    note = "" if st.__version__ == tested else f" (o app foi testado com a versão {tested}; rode pip install -r requirements.txt)"
    st.caption(f"VChek 2.0 · Streamlit {st.__version__}{note}")
