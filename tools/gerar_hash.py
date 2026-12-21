"""Gera a senha criptografada (hash) para colocar nos Secrets como AUTH_PASSWORD_HASH.

Uso:  python tools/gerar_hash.py
"""
import getpass

import streamlit_authenticator as stauth

senha = getpass.getpass("Digite a senha que você quer usar: ")
confirma = getpass.getpass("Repita a senha: ")
if senha != confirma:
    raise SystemExit("As senhas não conferem.")
print("\nCole isto nos Secrets (entre aspas):\n")
print(f'AUTH_PASSWORD_HASH = "{stauth.Hasher.hash(senha)}"')
