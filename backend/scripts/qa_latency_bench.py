"""Benchmark latensi Q&A dokumen (~120 s transkrip). Tanpa edit kode app.
Tahap: (1) doc_chunks+bm25_rank, (2) _ilmu_messages, (3) ilmu_chat (nyata / mock).
Run: .venv/bin/python scripts/qa_latency_bench.py [N] [--mock]
Env ILMU_* dibaca dari environment; nilai tidak pernah dicetak.
"""
import asyncio, os, statistics as st, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import httpx
from app import research, research_assistant as ra

N = int([a for a in sys.argv[1:] if a.isdigit()][0]) if any(a.isdigit() for a in sys.argv[1:]) else 7
MOCK = "--mock" in sys.argv
TOPICS = ["fotosintesis mengubah cahaya matahari menjadi energi kimia di kloroplas",
          "ekonomi sirkular menekan limbah dengan daur ulang dan penggunaan ulang material",
          "jaringan saraf tiruan belajar lewat propagasi balik dan penurunan gradien",
          "revolusi industri mengubah pola kerja dari agraris ke manufaktur massal",
          "mitigasi perubahan iklim memerlukan penurunan emisi karbon dan energi terbarukan"]
# ~120 s bicara ≈ 400 kata
text = "\n\n".join(f"Segmen {i}. " + " ".join(f"Pembicara menjelaskan bahwa {TOPICS[i % 5]} pada bagian {i}." for _ in range(2)) + " Hal ini penting untuk dipahami oleh mahasiswa dan peneliti." for i in range(14))
WORDS = len(text.split())
Q = "Apa peran kloroplas dalam fotosintesis menurut pembicara?"

def pct(v, p):
    v = sorted(v); return v[min(len(v)-1, round(p/100*(len(v)-1)))]
def rep(name, v):
    print(f"{name:34s} n={len(v)} p50={st.median(v)*1000:9.1f}ms p95={pct(v,95)*1000:9.1f}ms max={max(v)*1000:9.1f}ms")

async def ttft():
    base = os.environ.get("ILMU_BASE_URL", "http://localhost:20128/v1").rstrip("/")
    key = os.environ.get("ILMU_API_KEY", "")
    h = {"Authorization": f"Bearer {key}"} if key else {}
    body = {"model": os.environ.get("ILMU_MODEL", "il/ilmu-glm-5.3"), "messages": msgs,
            "max_tokens": 700, "temperature": 0.2, "stream": True}
    t0 = time.perf_counter(); first = None
    async with httpx.AsyncClient(timeout=60) as c:
        async with c.stream("POST", f"{base}/chat/completions", headers=h, json=body) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if line.startswith("data:") and "[DONE]" not in line and '"content":"' in line:
                    first = time.perf_counter() - t0; break
    return first

class R: pass
f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8"); f.write(text); f.close()
r = R(); r.kind, r.storage_path = "txt", f.name
t1, t1b, t2, t3, tt, tot = [], [], [], [], [], []
for i in range(N):
    a = time.perf_counter(); chunks = ra.doc_chunks(r); b = time.perf_counter()
    top = ra.bm25_rank(chunks, Q); c = time.perf_counter()
    msgs = ra._ilmu_messages(Q, top, ""); d = time.perf_counter()
    t1.append(b - a); t1b.append(c - b); t2.append(d - c)
    if MOCK:
        t3.append(0.0)
    else:
        try:
            e0 = time.perf_counter(); ans = asyncio.run(research.ilmu_chat(msgs, max_tokens=700)); t3.append(time.perf_counter() - e0)
            ft = asyncio.run(ttft()); tt.append(ft) if ft else None
        except Exception as ex:
            print("LLM err", type(ex).__name__); t3.append(float("nan"))
    tot.append(d - a + (t3[-1] if t3 else 0))
os.unlink(f.name)
print(f"doc: {WORDS} kata, {len(chunks)} chunks, prompt {sum(len(m['content']) for m in msgs)} char, N={N}, mock={MOCK}")
rep("1a doc_chunks (parse+chunk)", t1); rep("1b bm25_rank", t1b); rep("2 prompt build", t2)
good = [x for x in t3 if x == x]
if good and not MOCK: rep("3 ilmu_chat (non-stream total)", good)
if tt: rep("3' TTFT streaming (token pertama)", tt)
if good and not MOCK: rep("total (1+2+3)", [a+b+c+d for a,b,c,d in zip(t1,t1b,t2,good)])
