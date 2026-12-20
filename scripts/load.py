"""Cria um órgão descartável e executa o R37. Não toca no banco normal."""

import argparse
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seconds", type=int, default=900)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as d, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        url = f"http://127.0.0.1:{port}"
        env = {**os.environ, "TRILHA_DIR": d, "TRILHA_DEMO": "1", "OPENBLAS_NUM_THREADS": "1"}
        env.pop("OIDC_ISSUER", None)
        py = sys.executable
        subprocess.run([py, "-m", "trilha", "init"], env=env, check=True)
        f = Path(d) / "load.token"
        f.write_bytes(subprocess.check_output([py, "-m", "trilha", "demo"], env=env))
        subprocess.run(
            [
                py,
                "-c",
                "from trilha.store import db\nwith db() as c:c.execute('update routes set price=1')",
            ],
            env=env,
            check=True,
        )
        server = subprocess.Popen(
            [py, "-m", "uvicorn", "trilha.api:app", "--no-access-log", "--port", str(port)], env=env
        )
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(url + "/health", timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.15)
            subprocess.run(
                [
                    py,
                    "-m",
                    "trilha.ops",
                    "load",
                    str(f),
                    "--url",
                    url,
                    "--seconds",
                    str(args.seconds),
                ],
                env=env,
                check=True,
            )
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
