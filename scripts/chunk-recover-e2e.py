import os, re
from playwright.sync_api import sync_playwright
OUT = os.path.expanduser("~/workspace/p0/evidence"); os.makedirs(OUT, exist_ok=True)
B = "http://localhost:3457"

def run(name, always):
    logs = []; reqs = {"n": 0}; navs = []
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.on("console", lambda m: m.type == "error" and logs.append(m.text[:140]))
        pg.on("pageerror", lambda e: logs.append("pageerror: " + str(e)[:140]))
        pg.on("framenavigated", lambda f: f == pg.main_frame and navs.append(f.url))
        state = {"block": True}
        def h(route):
            reqs["n"] += 1
            if state["block"]:
                route.fulfill(status=404, content_type="text/html", body="<html>404</html>")
            else:
                route.continue_()
        pg.route(re.compile(r"/_next/static/chunks/249-.*\.js"), h)
        if not always:  # deploy selesai setelah reload pertama: chunk pulih
            docs = {"n": 0}
            def on_req(r):
                if r.resource_type == "document":
                    docs["n"] += 1
                    if docs["n"] >= 2: state.update(block=False)
            pg.on("request", on_req)
        pg.goto(B + "/login")
        pg.wait_for_timeout(5000)
        key = pg.evaluate("sessionStorage.getItem('studex-chunk-reload')")
        txt = pg.inner_text("body")[:160].replace("\n", " | ")
        pg.screenshot(path=f"{OUT}/chunk-recover-{name}.png")
        print(name, "| navs:", len(navs), "| guard key:", bool(key), "| chunk requests:", reqs["n"])
        print(name, "| banner:", pg.locator("#chunk-stale").count(), "| hscroll:", pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
        print(name, "| body:", txt[:60])
        print(name, "| console errors:", len(logs), logs[:3])
        b.close()

run("blocked-once", False)
run("blocked-always", True)
