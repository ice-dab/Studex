"""W19 A4 benchmark: 40 sumber, mock latensi realistis (Crossref ~300ms,
OpenAlex ~200ms, sebagian 404, beberapa 5xx lambat 3s). NOL jaringan nyata.

Jalankan: python bench_w19_verify.py
"""
import asyncio
import random
import statistics
import time

import httpx

import app.autopilot_stages as st

N = 40
rng = random.Random(42)
# realistis: ~70% crossref 200 (~300ms), sisanya 404 (~250ms);
# 2 DOI sumber 5xx lambat 3s; OpenAlex ~200ms, ~25% 404.
slow = {"10.1000/slow1", "10.1000/slow2"}


async def handler(request: httpx.Request) -> httpx.Response:  # noqa: D401
    host = request.url.host
    doi = request.url.path.rsplit("/", 1)[-1].replace("doi:", "")
    r = rng.random()
    if host == "api.crossref.org":
        if doi in slow:
            await asyncio.sleep(3)
            return httpx.Response(500)
        if r < 0.3:
            await asyncio.sleep(0.25)
            return httpx.Response(404)
        await asyncio.sleep(0.3)
        return httpx.Response(200, json={"message": {"title": ["T"]}})
    if r < 0.25:
        await asyncio.sleep(0.15)
        return httpx.Response(404)
    await asyncio.sleep(0.2)
    return httpx.Response(200, json={"is_retracted": False,
                                     "display_name": "T"})


class S:
    def __init__(self, id, doi):
        self.id, self.doi = id, doi


sources = [S(f"s{i}", f"10.1000/x{i}") for i in range(N)]
st._TRANSPORT_OVERRIDE = httpx.MockTransport(handler)

latencies: list[float] = []
_orig_verify = st._verify_doi


async def timed_verify(doi):
    t0 = time.monotonic()
    r = await _orig_verify(doi)
    latencies.append(time.monotonic() - t0)
    return r


st._verify_doi = timed_verify
t0 = time.monotonic()
out = asyncio.run(st._verify_all(sources, st.VERIFY_BUDGET))
new_wall = time.monotonic() - t0
st._verify_doi = _orig_verify
st._TRANSPORT_OVERRIDE = None

lat = sorted(latencies)
p50 = lat[len(lat) // 2]
p95 = lat[int(len(lat) * 0.95)]


def pct(vals):
    from collections import Counter

    return dict(Counter(v["status"] for v in vals.values()))


print("N sources:", N, "unique DOIs checked:", len(lat))
print("per-request p50: %.3fs  p95: %.3fs" % (p50, p95))
print("new (concurrent, budget %.0fs) wall: %.2fs" % (st.VERIFY_BUDGET,
                                                      new_wall))
print("statuses:", pct(out))

# SEKUENSIAL-LAMA: satu-per-satu tanpa konkurensi, tanpa budget (dihitung
# dari jumlah request unik x latensi; simulasi langsung agar jujur):
st._TRANSPORT_OVERRIDE = httpx.MockTransport(handler)
latencies.clear()
t0 = time.monotonic()


async def sequential():
    res = {}
    for s in sources:
        res[s.id] = await _orig_verify(s.doi)
    return res


seq = asyncio.run(sequential())
old_wall = time.monotonic() - t0
st._TRANSPORT_OVERRIDE = None
print("OLD sequential wall: %.2fs" % old_wall)
print("OLD statuses:", pct(seq))
