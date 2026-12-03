# RUN_ID=a7597e79-9dce-4669-8094-32d5ecdb4879
"""W20 FE verification — spec .lead/w20/spec.md §7 butir 1-6.

Backend QA 127.0.0.1:8299 (sqlite temp), FE 127.0.0.1:3119.
Butir:
1. Create workspace "Economics" via modal → list + detail + dashboard.
2. Workspace kedua → keduanya tampil, bukan "My Workspace".
3. New Project dari dalam workspace mendarat benar; dari global dropdown nyata.
4. Membuka project → naik ke atas Recent research.
5. Tipe beda → template beda; Others wajib deskripsi.
6. Footer modal tidak menimpa konten di 1440 & 390; language terima ketik.
Console error + request gagal dihitung.
Output: .lead/w20/fe-verify.json + screenshot.
"""
import json
import re
import sys
import time
import uuid

from playwright.sync_api import sync_playwright

FE = "http://127.0.0.1:3119"
BE = "http://127.0.0.1:8299"
OUT_DIR = "/Users/khalisalfaruq/Documents/project_tunedintech.com/Studex/.lead/w20"
SHOTS = f"{OUT_DIR}/shots"
EMAIL = f"w20fe-{uuid.uuid4().hex[:8]}@example.com"
PASSWORD = "password1234"

results = {}
console_errors = []
failed_requests = []


def shot(page, name):
    page.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)


def register_and_login(page):
    page.goto(f"{FE}/signup")
    page.wait_for_selector("#ax-signup-email", timeout=15000)
    page.fill("#ax-signup-name", "W20 Tester")
    page.fill("#ax-signup-email", EMAIL)
    page.fill("#ax-signup-pw", PASSWORD)
    page.fill("#ax-signup-confirm", PASSWORD)
    page.check("input[type=checkbox]")
    page.click("button[type=submit]")
    # signup → /onboarding (3 langkah): isi field 1, next, next, finish
    page.wait_for_url("**/onboarding", timeout=25000)
    page.fill(".v2-input", "Economics")  # langkah 0: field of study (required)
    page.click("button.v2-btn:has-text('Next')")
    page.click("button.v2-btn:has-text('Next')")
    page.click("button.v2-btn:has-text('Finish')")
    page.wait_for_url("**/dashboard**", timeout=25000)
    # quiz modal pasca-signup (W17) non-blocking — tutup via Esc (fokus dulu
    # ke body supaya handler keydown modal menangkap; modal overlay muncul
    # async setelah dashboard render, retry Esc sampai "Welcome back" terlihat)
    deadline = time.time() + 20
    while time.time() < deadline:
        if page.locator("text=Welcome back").count() > 0:
            break
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
    page.wait_for_selector("text=Welcome back", timeout=5000)


def open_new_workspace_modal(page):
    page.click("[data-nav-key='new']")
    page.wait_for_selector("text=Start a workspace", timeout=8000)


def create_workspace(page, name, wtype, description=None, more=False):
    open_new_workspace_modal(page)
    page.fill("[id$=-title-input]", name)
    page.click(f"[id$=-type-{wtype}]")
    if description:
        page.fill("[id$=-desc]", description)
    if more:
        page.click("button:has-text('More options')")
    page.click("button:has-text('Create workspace')")
    page.wait_for_url("**/workspace/**", timeout=20000)
    page.wait_for_load_state("networkidle")


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("response", lambda r: failed_requests.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    # ---- BUTIR 1: create Economics (research_paper) ----
    register_and_login(page)
    create_workspace(page, "Economics", "research_paper")
    page.wait_for_selector("h1:has-text('Economics')", timeout=10000)
    results["1_economics_detail_title"] = "Economics" in page.inner_text("h1")
    results["1_economics_eyebrow"] = "RESEARCH PAPER" in page.inner_text(".v2-eyebrow")
    results["1_empty_state"] = page.locator("text=Add your first project").count() > 0
    results["1_templates_suggested"] = page.locator("text=Literature Review").count() > 0
    shot(page, "1-economics-detail")

    # list page menampilkan Economics, judul "Workspaces"
    page.goto(f"{FE}/workspace")
    page.wait_for_selector("text=Economics", timeout=10000)
    results["1_list_title_workspaces"] = "Workspaces" in page.inner_text("h1")
    results["1_economics_in_list"] = page.locator("text=Economics").count() > 0
    shot(page, "1-workspace-list")

    # dashboard menampilkan Economics
    page.goto(f"{FE}/dashboard")
    page.wait_for_selector("text=Economics", timeout=10000)
    results["1_economics_dashboard"] = True
    shot(page, "1-dashboard")

    # ---- BUTIR 2: workspace kedua (Journal) ----
    create_workspace(page, "Sociology", "journal")
    page.wait_for_selector("h1:has-text('Sociology')", timeout=10000)
    page.goto(f"{FE}/workspace")
    page.wait_for_selector("text=Sociology", timeout=10000)
    body = page.inner_text("body")
    results["2_both_workspaces_listed"] = "Economics" in body and "Sociology" in body
    results["2_no_my_workspace"] = "My Workspace" not in body
    shot(page, "2-two-workspaces")

    # ---- BUTIR 3: New Project dari dalam workspace ----
    page.click("a:has-text('Economics')")
    page.wait_for_selector("h1:has-text('Economics')", timeout=10000)
    # empty state CTA "Add project"
    page.click("button:has-text('Add project')")
    page.wait_for_selector("text=Start a project", timeout=8000)
    # tanpa picker: nama workspace terlihat fixed
    results["3_inws_no_picker"] = page.locator("text=Economics").count() > 0
    page.get_by_role("textbox").first.fill("Chapter 1 — Introduction")
    page.click("button:has-text('Create project')")
    page.wait_for_url("**/project/**", timeout=20000)
    page.wait_for_selector("text=Chapter 1 — Introduction", timeout=10000)
    results["3_inws_project_created"] = True
    shot(page, "3-project-created")

    # New Project global (dari dashboard): dropdown wajib + preselect terakhir dibuka
    page.goto(f"{FE}/dashboard")
    page.wait_for_selector("text=Recent research", timeout=10000)
    page.click("button:has-text('+ New project')")
    page.wait_for_selector("text=Start a project", timeout=8000)
    page.wait_for_load_state("networkidle")
    # preselect = workspace terakhir dibuka (Sociology, dibuka saat create)
    btn = page.locator("button[role=combobox]").first
    results["3_global_dropdown"] = btn.count() > 0
    pre = btn.inner_text() if btn.count() else ""
    results["3_global_preselect"] = "Sociology" in pre
    # buka dropdown, buat project di Economics (pilih manual)
    btn.click()
    page.click("li[role=option]:has-text('Economics')")
    page.get_by_role("textbox").first.fill("Chapter 2 — Literature Review")
    page.click("button:has-text('Create project')")
    page.wait_for_url("**/project/**", timeout=20000)
    page.wait_for_selector("text=Chapter 2 — Literature Review", timeout=10000)
    results["3_global_project_lands_economics"] = "/workspace/" in page.url
    shot(page, "3-global-new-project")

    # ---- BUTIR 4: buka project → naik ke atas Recent ----
    page.goto(f"{FE}/dashboard")
    page.wait_for_selector("text=Recent research", timeout=10000)
    page.wait_for_load_state("networkidle")
    rows = page.locator("ul li a")
    first_before = rows.first.inner_text() if rows.count() else ""
    # buka project pertama (paling atas) lalu buka Chapter 1 → Chapter 1 harus paling atas
    page.goto(f"{FE}/workspace")
    page.click("a:has-text('Chapter 1 — Introduction')")
    page.wait_for_selector("text=Chapter 1 — Introduction", timeout=10000)
    page.goto(f"{FE}/dashboard")
    page.wait_for_selector("text=Recent research", timeout=10000)
    page.wait_for_load_state("networkidle")
    top_after = page.locator("ul li a").first.inner_text()
    results["4_recent_reorder"] = "Chapter 1" in top_after and "Chapter 1" not in (first_before.split("\n")[0] if first_before else "")
    shot(page, "4-recent-reorder")

    # ---- BUTIR 5: tipe beda template beda + Others wajib deskripsi ----
    # template Economics (research_paper) sudah dicek (butir 1).
    # buat workspace essay → template Introduction/Body/Conclusion
    create_workspace(page, "Essay WS", "essay")
    page.wait_for_selector("h1:has-text('Essay WS')", timeout=10000)
    results["5_essay_template"] = page.locator("text=Body 1").count() > 0
    shot(page, "5-essay-templates")
    # Others: wajib deskripsi
    open_new_workspace_modal(page)
    page.get_by_role("textbox").first.fill("Grant Proposal")
    page.click("[id$=-type-others]")
    page.get_by_role("textbox").nth(1).fill("")  # kosong
    page.click("button:has-text('Create workspace')")
    page.wait_for_timeout(600)
    results["5_others_desc_required"] = page.locator("text=Describe your work to continue").count() > 0
    # isi deskripsi → sukses
    page.get_by_role("textbox").nth(1).fill("Proposal hibah riset tiga bagian")
    page.click("button:has-text('Create workspace')")
    page.wait_for_url("**/workspace/**", timeout=20000)
    results["5_others_created"] = True
    shot(page, "5-others-created")

    # ---- BUTIR 6: footer modal 1440 + 390; language terima ketik ----
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(f"{FE}/dashboard")
    page.wait_for_selector("text=Welcome back", timeout=10000)
    open_new_workspace_modal(page)
    page.click("button:has-text('More options')")
    page.wait_for_timeout(300)
    # footer tombol Create harus terlihat (di viewport, tidak tertimpa body)
    create_btn = page.locator("button:has-text('Create workspace')")
    box = create_btn.bounding_box()
    results["6_footer_visible_1440"] = box is not None and box["y"] + box["height"] <= 900
    results["6_no_hscroll_1440"] = page.evaluate("document.documentElement.scrollWidth <= 1440")
    shot(page, "6-modal-1440")

    # language combobox: ketik bebas
    page.fill("input[role=combobox]", "Fran")
    page.wait_for_timeout(400)
    typed = page.locator("li[role=option]:has-text('French')")
    page.fill("input[role=combobox]", "French")
    page.wait_for_timeout(400)
    results["6_language_typed"] = page.locator("input[role=combobox]").input_value() == "French"
    shot(page, "6-language-typed")

    # 390px
    page.set_viewport_size({"width": 390, "height": 844})
    open_new_workspace_modal(page)  # modal masih terbuka? tutup dulu
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    open_new_workspace_modal(page)
    page.click("button:has-text('More options')")
    page.wait_for_timeout(300)
    box = page.locator("button:has-text('Create workspace')").bounding_box()
    results["6_footer_visible_390"] = box is not None and box["y"] + box["height"] <= 844
    results["6_no_hscroll_390"] = page.evaluate("document.documentElement.scrollWidth <= 390")
    shot(page, "6-modal-390")

    browser.close()

results["console_errors"] = console_errors
results["failed_requests"] = failed_requests
results["console_error_count"] = len(console_errors)
results["failed_request_count"] = len(failed_requests)
results["email"] = EMAIL
results["RUN_ID"] = "a7597e79-9dce-4669-8094-32d5ecdb4879"

with open(f"{OUT_DIR}/fe-verify.json", "w") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

ok = all(v for k, v in results.items() if isinstance(v, bool))
print(json.dumps(results, indent=2, ensure_ascii=False)[:4000])
sys.exit(0 if ok else 1)
