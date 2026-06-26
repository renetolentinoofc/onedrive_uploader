import time
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .uploader import upload_file
from .config import WATCH_DIR, PROCESSED_DIR
from .auth import get_token

from .logger import logger
from .database import inicializar_db, registrar_status, hash_ja_enviado
from .hash_utils import calcular_sha256
from .database import inicializar_db, registrar_status, hash_ja_enviado

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

IGNORAR_EXTENSOES = {
    ".aria2",
    ".part",
    ".tmp",
    ".crdownload",
}


def deve_ignorar(path: Path):
    if not path.is_file():
        return True

    if path.suffix.lower() in IGNORAR_EXTENSOES:
        return True

    if path.parent == PROCESSED_DIR:
        return True

    if path.name.startswith("."):
        return True

    return False


def arquivo_pronto(path: Path, espera=3):
    tamanho_anterior = -1

    while True:
        tamanho_atual = path.stat().st_size

        if tamanho_atual == tamanho_anterior:
            return True

        tamanho_anterior = tamanho_atual
        time.sleep(espera)


def processar_arquivo(path):
    path = Path(path)

    if deve_ignorar(path):
        return

    logger.info(f"Pendente: {path.name}")

    arquivo_pronto(path)

    logger.info(f"Calculando SHA-256: {path.name}")
    sha256 = calcular_sha256(path)

    if hash_ja_enviado(sha256):
        logger.info(f"Ignorado, conteúdo já enviado: {path.name}")
        registrar_status(path, "duplicado", sha256=sha256)
        return

    registrar_status(path, "pendente", sha256=sha256)
    registrar_status(path, "enviando", sha256=sha256)

    if upload_file(path, sha256=sha256):
        registrar_status(path, "enviado", sha256=sha256)
        destino = PROCESSED_DIR / path.name
        path.rename(destino)
        logger.info(f"Movido para: {destino}")
    else:
        registrar_status(path, "erro", sha256=sha256, error="Falha no upload")


def subir_arquivos_existentes():
    for path in WATCH_DIR.iterdir():
        processar_arquivo(path)


class UploadHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            processar_arquivo(event.src_path)


def main():
    inicializar_db()

    WATCH_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Monitorando: {WATCH_DIR}")
    print(f"[INFO] Enviados vão para: {PROCESSED_DIR}")

    subir_arquivos_existentes()

    observer = Observer()
    observer.schedule(UploadHandler(), str(WATCH_DIR), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()


if __name__ == "__main__":
    main()
