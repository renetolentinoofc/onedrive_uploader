# OneDrive Uploader

Uploader automático para OneDrive em Python, com monitoramento de pasta, upload resumível, SQLite, logs, autenticação persistente e integração com systemd.

## Recursos

- Monitoramento automático de uma pasta local
- Upload para uma pasta específica do OneDrive
- Upload em blocos usando Upload Session
- Retomada de upload interrompido enquanto a sessão estiver válida
- Autenticação Microsoft via Device Flow
- Token salvo localmente
- Controle de arquivos por SHA-256
- Banco SQLite para histórico e estado
- Logs em arquivo e no terminal
- Serviço systemd de usuário
- Configuração via `.env`
- CLI instalável: `onedrive-uploader start`

## Estrutura

```text
onedrive_uploader/
├── bin/
├── data/
│   └── uploader.db
├── logs/
│   └── uploader.log
├── src/
│   └── onedrive_uploader/
│       ├── __init__.py
│       ├── auth.py
│       ├── cli.py
│       ├── config.py
│       ├── database.py
│       ├── hash_utils.py
│       ├── logger.py
│       ├── main.py
│       └── uploader.py
├── upload/
├── .env
├── .token_cache.bin
├── pyproject.toml
└── requirements.txt
