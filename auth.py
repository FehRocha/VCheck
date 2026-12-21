"""
Login do VChek (usuário e senha definidos por você nos Secrets).

Como funciona
-------------
- Se AUTH_USERNAME e uma senha (AUTH_PASSWORD_HASH ou AUTH_PASSWORD) estiverem
  configurados, o app exige login antes de mostrar qualquer dado.
- Depois de entrar, um cookie lembra o aparelho por AUTH_COOKIE_DAYS dias
  (padrão: 365). Cada aparelho entra uma vez.
- Se nada disso estiver configurado, o app abre direto (uso local, sem login).

Onde configurar
---------------
- Local: variáveis de ambiente ou .streamlit/secrets.toml
- Streamlit Cloud: App settings > Secrets
Veja .streamlit/secrets.toml.example e o README.
"""

import os

import streamlit as st
import streamlit_authenticator as stauth

_SESSION_KEY = "_vchek_authenticator"


def _secret(key, default=None):
    val = os.environ.get(key)
    if val:
        return val
    try:
        val = st.secrets.get(key, default)
        return val if val else default
    except Exception:
        return default


def auth_enabled() -> bool:
    return bool(_secret("AUTH_USERNAME") and
                (_secret("AUTH_PASSWORD_HASH") or _secret("AUTH_PASSWORD")))


def _get_authenticator():
    """Cria o autenticador uma vez por sessão (evita refazer o hash a cada clique)."""
    if _SESSION_KEY in st.session_state:
        return st.session_state[_SESSION_KEY]

    username = str(_secret("AUTH_USERNAME"))
    pw_hash = _secret("AUTH_PASSWORD_HASH")
    password = pw_hash or _secret("AUTH_PASSWORD")

    credentials = {
        "usernames": {
            username: {
                "name": _secret("AUTH_NAME", username),
                "password": str(password),
            }
        }
    }
    authenticator = stauth.Authenticate(
        credentials,
        cookie_name="vchek_auth",
        cookie_key=_secret("AUTH_COOKIE_KEY", "vchek-troque-esta-chave-nos-secrets"),
        cookie_expiry_days=float(_secret("AUTH_COOKIE_DAYS", 365)),
        auto_hash=not bool(pw_hash),
    )
    st.session_state[_SESSION_KEY] = authenticator
    return authenticator


def require_login(header=None) -> bool:
    """True se o app pode ser exibido; False se deve parar (tela de login)."""
    if not auth_enabled():
        return True

    authenticator = _get_authenticator()

    if st.session_state.get("authentication_status") is not True and header:
        header()

    authenticator.login(
        max_login_attempts=5,
        fields={
            "Form name": "Entrar",
            "Username": "Usuário",
            "Password": "Senha",
            "Login": "Entrar",
        },
    )

    status = st.session_state.get("authentication_status")
    if status is False:
        st.error("Usuário ou senha incorretos.")
        return False
    if status is None:
        return False
    return True


def current_user_name():
    if not auth_enabled():
        return None
    return st.session_state.get("name")


def render_logout_button(key="logout_main"):
    """Botão Sair (só aparece se o login estiver ativo)."""
    if not auth_enabled():
        return
    authenticator = st.session_state.get(_SESSION_KEY)
    if authenticator is not None:
        authenticator.logout("Sair", "main", key=key)
