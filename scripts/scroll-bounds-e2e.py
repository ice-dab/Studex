# RUN_ID=1f47138d-2c13-4bb0-88f2-3c662714ae35
"""B3 e2e: tiap route AppChrome — document tidak boleh bisa discroll, header tetap terlihat
setelah <main> digulir ke bawah. API di-mock via page.route (tanpa backend).
Pakai:  BASE=http://localhost:3457 API=http://localhost:8241 /usr/local/bin/python3 scripts/scroll-bounds-e2e.py
Exit 1 bila ada route gagal. Screenshot: ~/workspace/p0/evidence/b3-<tag>-<route>-<w>.png (TAG env)."""
import json, os, re, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:3457")
API = os.environ.get("API", "http://localhost:8241")
TAG = os.environ.get("TAG", "after")
OUT = os.path.expanduser("~/workspace/p0/evidence"); os.makedirs(OUT, exist_ok=True)
WIDTHS = [(390, 844), (768, 1024), (1440, 900)]
TID = "t-b3"

def journals(n):
    return [{"id": f"j{i}", "title": f"Paper {i}: effect of widgets on outcomes", "authors": ["A. Author"], "year": 2020,
             "citation_count": 3, "is_retracted": False, "doi": None, "source": "openalex", "source_url": None, "journal": "J",
             "credibility_rubric": {"score": 70, "retracted": False}, "prisma_stage": "included"} for i in range(n)]

TOPIC = {"topic": {"id": TID, "title": "B3 topic", "purpose": "assignment", "derived_query": "q", "status": "completed", "created_at": None},
         "journals": journals(14),
         "prisma": [{"stage": s, "count": c, "exclude_reasons": []} for s, c in [("identified", 40), ("screened", 30), ("eligible", 20), ("included", 14)]],
         "citation_stats": {"2019": 5, "2020": 7, "2021": 9, "2022": 4}, "draft_id": None}
DASH = {"user": {"name": "Rani", "email": "r@x.io"},
        "workspaces": [{"id": "w1", "name": "WS", "type": "Thesis", "project_count": 1}],
        "recent_projects": []}
WS = {"id": "w1", "name": "WS", "type": "Thesis"}

def mock(route):
    p = route.request.url.replace(API, "").split("?")[0]
    def ok(b): route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*"}, body=json.dumps(b))
    if route.request.method == "OPTIONS": return ok({})
    if p == "/api/me/onboarding": return ok({"done": True})
    if p == "/api/dashboard": return ok(DASH)
    if p == f"/api/topics/{TID}": return ok(TOPIC)
    if p.endswith("/summary"): return ok({"topic_id": TID, "summary": "Ringkasan [J1] panjang. " * 20, "reason": None, "claims": [{"marker": "J1", "journal_id": "j0"}]})
    if p == "/api/workspaces": return ok({"workspaces": [WS]})
    if p == "/api/workspaces/w1": return ok(WS)
    if p == "/api/workspaces/w1/projects/p1": return ok({"id": "p1", "name": "Proj", "workspace_id": "w1", "documents": [], "files": []})
    if re.fullmatch(r"/api/workspaces/w1/projects", p): return ok({"projects": []})
    if p.startswith("/api/history"): return ok({"items": [{"id": TID, "title": f"T{i}", "purpose": "assignment", "derived_query": "q", "status": "completed", "created_at": None} for i in range(30)], "total": 30, "page": 1, "size": 30, "pages": 1})
    return ok({"items": [], "total": 0, "page": 1, "size": 20, "pages": 0, "workspaces": [], "projects": [], "journals": [], "sessions": []})

ROUTES = ["/dashboard", "/history", "/library", "/library/synthesis", "/settings", "/tools/pdf", "/tools/research",
          "/workspace", "/workspace/w1", "/research/new", "/research/advisor", f"/research/{TID}", f"/research/{TID}/draft",
          "/drafts/d1", "/workspace/w1/project/p1", "/rubric", "/transcriber", "/search"]

M = """() => { const d = document.scrollingElement, m = document.querySelector('main'), sh = document.querySelector('.v2-shell');
  const hdr = document.querySelector('header, [data-testid=topbar]');
  document.querySelectorAll('main details').forEach(x => x.open = true);  // konten sr-only di dalam details ikut dirender
  m && m.scrollTo({top: m.scrollHeight, behavior: 'instant'});
  d.scrollTo({top: d.scrollHeight, behavior: 'instant'});  // coba gulir dokumen (html scroll-behavior:smooth -> paksa instant)
  const r = hdr ? hdr.getBoundingClientRect() : null;
  return { docSH: d.scrollHeight, inner: innerHeight, docY: d.scrollTop, mainSH: m && m.scrollHeight, mainCH: m && m.clientHeight, mainTop: m && m.scrollTop,
           hdrTop: r && Math.round(r.top), hdrBottom: r && Math.round(r.bottom), shell: !!sh, shellH: sh && sh.getBoundingClientRect().height }; }"""

def main():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script("localStorage.setItem('studex-token','tok')")
            ctx.route(re.compile(re.escape(API) + r"/.*"), mock)
            pg = ctx.new_page()
            for r in ROUTES:
                pg.goto(BASE + r, wait_until="load"); pg.wait_for_timeout(1800)
                m = pg.evaluate(M); pg.wait_for_timeout(150)
                slug = r.strip("/").replace("/", "_") or "root"
                pg.screenshot(path=f"{OUT}/b3-{TAG}-{slug}-{w}.png")
                fails = []
                if not m["shell"]: fails.append("tanpa AppChrome shell")
                if m["docSH"] > m["inner"] + 1: fails.append(f"document scrollable {m['docSH']}>{m['inner']}")
                if m["docY"] > 1: fails.append(f"document tergulir y={m['docY']}")
                if m["hdrTop"] is not None and (m["hdrTop"] < -1 or m["hdrBottom"] <= 0): fails.append(f"header tergulir top={m['hdrTop']}")
                print(("FAIL" if fails else "ok  "), w, r, m, fails)
                if fails: bad.append((w, r, fails))
            ctx.close()
        b.close()
    print(f"\n{len(bad)} gagal")
    sys.exit(1 if bad else 0)

main()
