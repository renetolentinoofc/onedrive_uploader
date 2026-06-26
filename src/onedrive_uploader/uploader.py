import time
from pathlib import Path
from urllib.parse import quote
from datetime import datetime, timezone

import requests

from .auth import get_token
from .config import ONEDRIVE_FOLDER_ID, CHUNK_SIZE
from .logger import logger
from .database import (
    buscar_upload_session,
    salvar_upload_session,
    limpar_upload_session,
)


def sessao_valida(expires_at):
    if not expires_at:
        return False

    try:
        exp = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        return exp > datetime.now(timezone.utc)
    except Exception:
        return False


def create_upload_session(file_path: Path):
    token = get_token()
    filename = quote(file_path.name)

    url = (
        "https://graph.microsoft.com/v1.0/me/drive/items/"
        f"{ONEDRIVE_FOLDER_ID}:/{filename}:/createUploadSession"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    body = {
        "item": {
            "@microsoft.graph.conflictBehavior": "rename",
            "name": file_path.name,
        }
    }

    response = requests.post(url, headers=headers, json=body)
    response.raise_for_status()

    data = response.json()

    return {
        "upload_url": data["uploadUrl"],
        "expires_at": data.get("expirationDateTime"),
    }


def get_session_status(upload_url):
    response = requests.get(upload_url, timeout=60)

    if response.status_code != 200:
        return {
            "start": 0,
            "expires_at": None,
            "valid": False,
        }

    data = response.json()
    ranges = data.get("nextExpectedRanges", ["0-"])
    first_range = ranges[0]
    start = int((first_range.split("-")[0]) or 0)

    return {
        "start": start,
        "expires_at": data.get("expirationDateTime"),
        "valid": True,
    }


def obter_ou_criar_sessao(file_path: Path, sha256: str | None):
    if sha256:
        sessao = buscar_upload_session(sha256)

        if sessao and sessao_valida(sessao["expires_at"]):
            status = get_session_status(sessao["upload_url"])

            if status["valid"]:
                logger.info(f"Retomando Upload Session salva: {file_path.name}")
                return {
                    "upload_url": sessao["upload_url"],
                    "start": status["start"],
                    "expires_at": status["expires_at"] or sessao["expires_at"],
                }

    nova = create_upload_session(file_path)
    status = get_session_status(nova["upload_url"])

    if sha256:
        salvar_upload_session(
            file_path,
            sha256,
            nova["upload_url"],
            nova["expires_at"],
        )

    return {
        "upload_url": nova["upload_url"],
        "start": status["start"],
        "expires_at": nova["expires_at"],
    }


def put_com_retry(url, headers, data, tentativas=5):
    response = None

    for tentativa in range(1, tentativas + 1):
        response = requests.put(url, headers=headers, data=data, timeout=180)

        if response.status_code in [200, 201, 202]:
            return response

        if response.status_code in [408, 429, 500, 502, 503, 504]:
            espera = min(2 ** tentativa, 60)
            logger.warning(
                f"Erro temporário {response.status_code}. Tentando novamente em {espera}s..."
            )
            time.sleep(espera)
            continue

        return response

    return response


def upload_file(file_path, sha256=None):
    file_path = Path(file_path)
    file_size = file_path.stat().st_size

    sessao = obter_ou_criar_sessao(file_path, sha256)
    upload_url = sessao["upload_url"]
    start = sessao["start"]

    logger.info(
        f"Upload iniciado: {file_path.name} "
        f"({file_size / 1024 / 1024:.2f} MB), começando em byte {start}"
    )

    with file_path.open("rb") as f:
        f.seek(start)

        while start < file_size:
            chunk = f.read(CHUNK_SIZE)

            if not chunk:
                break

            end = start + len(chunk) - 1

            headers = {
                "Content-Length": str(len(chunk)),
                "Content-Range": f"bytes {start}-{end}/{file_size}",
            }

            response = put_com_retry(upload_url, headers, chunk)

            if response.status_code in [200, 201]:
                logger.info(f"Upload concluído: {file_path.name}")
                if sha256:
                    limpar_upload_session(sha256)
                return True

            if response.status_code == 202:
                data = response.json()
                ranges = data.get("nextExpectedRanges", [f"{end + 1}-"])
                next_start = int((ranges[0].split("-")[0]) or end + 1)

                progresso = (next_start / file_size) * 100
                logger.info(f"{file_path.name}: {progresso:.2f}%")

                start = next_start
                f.seek(start)
                continue

            logger.error(
                f"Falha no upload de {file_path.name}: "
                f"{response.status_code} {response.text}"
            )
            return False

    return True
