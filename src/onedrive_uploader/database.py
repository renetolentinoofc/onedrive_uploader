import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("data/uploader.db")
DB_PATH.parent.mkdir(exist_ok=True)


def conectar():
    return sqlite3.connect(DB_PATH)


def inicializar_db():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                path TEXT NOT NULL,
                size INTEGER,
                sha256 TEXT,
                status TEXT NOT NULL,
                error TEXT,
                upload_url TEXT,
                upload_expires_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        colunas = [row[1] for row in conn.execute("PRAGMA table_info(uploads)")]

        for coluna, tipo in {
            "sha256": "TEXT",
            "upload_url": "TEXT",
            "upload_expires_at": "TEXT",
        }.items():
            if coluna not in colunas:
                conn.execute(f"ALTER TABLE uploads ADD COLUMN {coluna} {tipo}")


def registrar_status(path, status, sha256=None, error=None):
    path = Path(path)
    now = datetime.now().isoformat(timespec="seconds")
    size = path.stat().st_size if path.exists() else 0

    with conectar() as conn:
        conn.execute("""
            INSERT INTO uploads (
                filename, path, size, sha256, status, error, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            path.name,
            str(path),
            size,
            sha256,
            status,
            error,
            now,
            now,
        ))


def hash_ja_enviado(sha256):
    if not sha256:
        return False

    with conectar() as conn:
        row = conn.execute("""
            SELECT 1 FROM uploads
            WHERE sha256 = ? AND status = 'enviado'
            LIMIT 1
        """, (sha256,)).fetchone()

    return row is not None


def salvar_upload_session(path, sha256, upload_url, expires_at):
    path = Path(path)
    now = datetime.now().isoformat(timespec="seconds")
    size = path.stat().st_size if path.exists() else 0

    with conectar() as conn:
        conn.execute("""
            INSERT INTO uploads (
                filename, path, size, sha256, status,
                upload_url, upload_expires_at,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            path.name,
            str(path),
            size,
            sha256,
            "sessao_upload",
            upload_url,
            expires_at,
            now,
            now,
        ))


def buscar_upload_session(sha256):
    if not sha256:
        return None

    with conectar() as conn:
        row = conn.execute("""
            SELECT upload_url, upload_expires_at
            FROM uploads
            WHERE sha256 = ?
              AND upload_url IS NOT NULL
              AND status = 'sessao_upload'
            ORDER BY id DESC
            LIMIT 1
        """, (sha256,)).fetchone()

    if not row:
        return None

    return {
        "upload_url": row[0],
        "expires_at": row[1],
    }


def limpar_upload_session(sha256):
    if not sha256:
        return

    now = datetime.now().isoformat(timespec="seconds")

    with conectar() as conn:
        conn.execute("""
            UPDATE uploads
            SET status = 'sessao_finalizada',
                updated_at = ?
            WHERE sha256 = ?
              AND status = 'sessao_upload'
        """, (now, sha256))
