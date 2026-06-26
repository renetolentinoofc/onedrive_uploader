import os
from pathlib import Path

import msal
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")

AUTHORITY = "https://login.microsoftonline.com/consumers"

SCOPES = [
    "Files.ReadWrite",
    "User.Read",
]

TOKEN_CACHE_FILE = Path(".token_cache.bin")


def load_cache():
    cache = msal.SerializableTokenCache()

    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text())

    return cache


def save_cache(cache):
    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize())
        TOKEN_CACHE_FILE.chmod(0o600)


def get_token():
    if not CLIENT_ID:
        raise RuntimeError("CLIENT_ID não encontrado no .env")

    cache = load_cache()

    app = msal.PublicClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        token_cache=cache,
    )

    accounts = app.get_accounts()

    if accounts:
        result = app.acquire_token_silent(
            SCOPES,
            account=accounts[0],
        )

        if result and "access_token" in result:
            save_cache(cache)
            return result["access_token"]

    print("\nAutenticação necessária.\n")

    flow = app.initiate_device_flow(scopes=SCOPES)

    if "user_code" not in flow:
        print(flow)
        raise Exception("Erro ao iniciar autenticação.")

    print(flow["message"])

    result = app.acquire_token_by_device_flow(flow)

    if "access_token" not in result:
        raise Exception(f"Erro ao obter token: {result}")

    save_cache(cache)

    return result["access_token"]
