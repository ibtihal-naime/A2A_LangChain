import asyncio, time, statistics
import httpx
from common.a2a_client import build_send_payload, extract_text

PLANNER_URL = "http://localhost:8000/a2a"

TESTS = [
    "Calcule 12*(3+4).",
    "Calcule (2+3)^5.",
    "Cherche ce que signifie JSON-RPC 2.0 et résume en 3 points.",
    "Calcule 18/7 et explique l'arrondi à 3 décimales."
]

async def one_call(client, prompt: str):
    payload = build_send_payload(prompt)
    t0 = time.perf_counter()
    r = await client.post(PLANNER_URL, json=payload)
    dt = (time.perf_counter() - t0) * 1000
    r.raise_for_status()
    txt = extract_text(r.json())
    return dt, txt

async def main(n=20):
    lat = []
    async with httpx.AsyncClient(timeout=60) as client:
        for i in range(n):
            prompt = TESTS[i % len(TESTS)]
            dt, _ = await one_call(client, prompt)
            lat.append(dt)

    print(f"calls={n}")
    print(f"p50={statistics.median(lat):.1f}ms")
    print(f"p95={sorted(lat)[int(0.95*(n-1))]:.1f}ms")
    print(f"min={min(lat):.1f}ms max={max(lat):.1f}ms")

if __name__ == "__main__":
    asyncio.run(main())
