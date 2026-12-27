#!/usr/bin/env python3
"""Ontvang de schermafbeeldingen die de sessie zelf maakt.

De machine stuurt ze hierheen omdat het beeldscherm van een virtuele machine
zonder grafische kaart kan bevriezen; wat de sessie zelf vastlegt is betrouwbaar.
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class Ontvanger(BaseHTTPRequestHandler):
    uit: Path = Path(".")

    def do_POST(self) -> None:  # noqa: N802 (naam is voorgeschreven door de standaard)
        lengte = int(self.headers.get("Content-Length", "0"))
        naam = Path(self.headers.get("X-Bestandsnaam", "")).name or "onbekend.png"
        inhoud = self.rfile.read(lengte)
        (self.uit / naam).write_bytes(inhoud)
        print(f"ontvangen: {naam} ({len(inhoud)} bytes)", flush=True)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args: object) -> None:
        """Standaardlogregels zijn ruis; de ontvangstmelding hierboven volstaat."""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("map", type=Path)
    parser.add_argument("--poort", type=int, default=8000)
    args = parser.parse_args()
    args.map.mkdir(parents=True, exist_ok=True)
    Ontvanger.uit = args.map
    print(f"ontvanger luistert op poort {args.poort}, beelden naar {args.map}", flush=True)
    HTTPServer(("0.0.0.0", args.poort), Ontvanger).serve_forever()


if __name__ == "__main__":
    main()
