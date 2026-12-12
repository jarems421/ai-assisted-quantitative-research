"""Run the Forgehall workstation: ``python -m src.research.workstation``."""
from __future__ import annotations

import argparse
import sys
import threading
import webbrowser

from . import BANNER, DEFAULT_PORT, VERSION
from .server import make_server
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="forgehall", description="Local pixel-art workstation for Research OS.")
    parser.add_argument("--root", default=None,
                        help="workspace folder (default: .research/workstation)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    store = Store(root=args.root)
    server = make_server(store, port=args.port, verbose=args.verbose)
    host, port = server.server_address[:2]
    url = f"http://{host}:{port}/"
    print(f"{VERSION}: FORGEHALL")
    print(BANNER)
    print(f"WORKSPACE: {store.root}")
    print(f"LISTENING: {url}")
    print("Press Ctrl+C to close the hall.")
    if not args.no_open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        print("\nThe fire is banked.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
