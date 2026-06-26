import argparse

from .main import main as start_main

def main():
    parser = argparse.ArgumentParser(
        prog="onedrive-uploader",
        description="Uploader automático para OneDrive"
    )

    parser.add_argument(
        "command",
        choices=["start"],
        help="Comando a executar"
    )

    args = parser.parse_args()

    if args.command == "start":
        start_main()
