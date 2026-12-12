"""Uygulamayı başlatır: python -m emlakasistan [--host 127.0.0.1] [--port 8000]"""
import argparse
import logging

import uvicorn

from .config import Settings, load_dotenv


def main() -> None:
    load_dotenv()
    p = argparse.ArgumentParser(description="EmlakAsistan sunucusu")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from .web.app import create_app
    uvicorn.run(create_app(Settings()), host=a.host, port=a.port)


if __name__ == "__main__":
    main()
