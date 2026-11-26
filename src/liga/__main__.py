import os
import sys

from liga.bot import build_bot
from liga.db import connect


def main() -> None:
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        print("Defina a variável de ambiente DISCORD_TOKEN com o token do bot.")
        sys.exit(1)
    caminho_db = os.environ.get("LIGA_DB", "liga.db")
    conn = connect(caminho_db)
    build_bot(conn).run(token)


if __name__ == "__main__":
    main()
