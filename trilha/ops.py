"""Ensaios contra servidor de laboratório e sonda mensal."""

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path
from uuid import uuid4

import httpx


async def run(cfg):
    async with httpx.AsyncClient(base_url=cfg.url, timeout=12, trust_env=False) as c:
        if cfg.mode == "probe":
            minute = int(time.time() // 60)
            try:
                ok = (await c.get("/health")).is_success
                if cfg.tokens:
                    for token_path in cfg.tokens:
                        token = token_path.read_text().strip()
                        resp = await c.get(
                            "/v1/prontidao", headers={"Authorization": "Bearer " + token}
                        )
                        ok = ok and resp.is_success
            except (httpx.HTTPError, OSError):
                ok = False
            with cfg.file.open("a") as f:
                f.write(json.dumps([minute, ok]) + "\n")
            samples = dict(json.loads(row) for row in cfg.file.read_text().splitlines())
            start = (
                minute
                - (time.gmtime().tm_mday - 1) * 1440
                - time.gmtime().tm_hour * 60
                - time.gmtime().tm_min
            )
            print(
                "Disponibilidade no mês UTC (ausências são falhas)",
                sum(samples.get(i, False) for i in range(start, minute + 1)) / (minute - start + 1),
            )
            return
        token = cfg.file.read_text().strip()
        times = []
        failures = []
        end = time.monotonic() + cfg.seconds

        async def worker():
            while time.monotonic() < end:
                t = time.monotonic()
                try:
                    r = await c.post(
                        "/v1/consultas",
                        headers={
                            "Authorization": "Bearer " + token,
                            "Idempotency-Key": str(uuid4()),
                        },
                        json=dict(
                            texto="acompanhar protocolo", rota="svm", finalidade="atendimento"
                        ),
                    )
                    if r.status_code != 200 or r.json()["status"] != "rascunho":
                        failures.append(r.status_code)
                except (httpx.HTTPError, OSError):
                    failures.append(0)
                times.append((time.monotonic() - t) * 1000)
                await asyncio.sleep(max(0, 1 - (time.monotonic() - t)))

        await asyncio.gather(*(worker() for _ in range(20)))
        p95 = statistics.quantiles(times, n=100)[94]
        print(
            json.dumps(
                dict(duration=cfg.seconds, n=len(times), errors=len(failures), p95_ms=round(p95, 2))
            )
        )
        if len(failures) / len(times) >= 0.01 or p95 > 300:
            raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["load", "probe"])
    p.add_argument("file", type=Path)
    p.add_argument("--tokens", type=Path, nargs="+")
    p.add_argument("--seconds", type=int, default=900)
    p.add_argument("--url", default="http://127.0.0.1:8000")
    asyncio.run(run(p.parse_args()))
