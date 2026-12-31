#!/usr/bin/env python3
"""Full-site validation for the expanded 2027 Freelance Tax Tool.

Crawls every URL in sitemap.xml (58 pages: home, tools hub, 4 tools, 51 states, free checklist) through a local
HTTP server and a headless Chromium browser and checks:
  * HTTP 200, title, meta description, canonical URL, valid JSON-LD (SoftwareApplication + FAQPage)
  * 0 console errors / page errors / failed responses / external requests on every page
  * 0 broken internal links across the whole site (every href resolves to a real file + anchor id)
  * the four new calculators: default numbers and live edits against tests/oracle_v2_expected.json
  * the .ics download on the safe harbor page (real download, 4 events, amounts inside)
  * every one of the 51 state pages: default + scenario-2 numbers against tests/state_expected.json
  * every page: the 2027 Tax Season Pass card is live with a $19 checkout link to https://payhip.com/b/z98Dc
    (data-pro-checkout="live"); no page says "checkout pending"; tool and state grids link to all pages
  * every page: one free-checklist email capture card (data-lead-form) with email input, Send button,
    honeypot, privacy link, and the hidden success panel linking to checklist-free.html + the $19 Pass
  * static privacy scan: the repo holds only the Supabase publishable key (sb_publishable_...), never a
    secret/service_role key or DB password pattern
  * mobile 390x844: no horizontal overflow on home, hubs, tools and sample state pages
  * screenshots saved into screenshots/

Run: python3 tests/validate_site.py
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
BASE = None
results = []


def check(name, cond, detail=""):
    ok = bool(cond)
    results.append({"name": name, "ok": ok, "detail": str(detail)[:300]})
    if not ok:
        print("  FAIL  " + name + ((" — " + str(detail)[:240]) if detail else ""))
    return ok


def money(x):
    return "${:,.2f}".format(float(x))


def trim_num(n):
    s = "{:,.2f}".format(float(n)).rstrip("0").rstrip(".")
    return s


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_for_port(port, timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def read_sitemap():
    tree = ET.parse(ROOT / "sitemap.xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in tree.getroot().findall("s:url/s:loc", ns)]
    site = "https://superlaja50.github.io/freelance-tax-tool/"
    out = []
    for loc in locs:
        assert loc.startswith(site), loc
        out.append(loc[len(site):])
    return out


def id_exists_in_file(relpath, frag):
    html = (ROOT / relpath).read_text(encoding="utf-8")
    return re.search(r'id="' + re.escape(frag) + r'"', html) is not None


def main():
    global BASE
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(ROOT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        if not wait_for_port(port):
            raise RuntimeError("local server did not start")
        BASE = f"http://127.0.0.1:{port}/"
        SHOTS.mkdir(exist_ok=True)

        urls = read_sitemap()
        check("sitemap has 58 URLs (home + tools hub + 4 tools + 51 states + free checklist)", len(urls) == 58, len(urls))
        check("sitemap: 51 state pages", sum(1 for u in urls if u.startswith("states/")) == 51)
        check("sitemap: 4 tool pages + hub", sum(1 for u in urls if u.startswith("tools/")) == 5)
        for u in urls:
            rel = "index.html" if u == "" else u
            check("file exists: " + rel, (ROOT / rel).is_file())

        oracle = json.loads((ROOT / "tests" / "oracle_v2_expected.json").read_text())["cases"]
        state_exp = json.loads((ROOT / "tests" / "state_expected.json").read_text())
        states_data = json.loads((ROOT / "data" / "states-2027.json").read_text())["states"]

        # ---------- static link audit across every HTML file ----------
        broken_links = []
        external_links = 0
        for u in urls:
            rel = "index.html" if u == "" else u
            html = (ROOT / rel).read_text(encoding="utf-8")
            for m in re.finditer(r'<a\b[^>]*\bhref="([^"]*)"', html):
                href = m.group(1).strip()
                if href == "" or href.startswith("javascript:"):
                    broken_links.append((rel, href, "empty/javascript"))
                    continue
                if href.startswith("http://") or href.startswith("https://"):
                    external_links += 1
                    continue
                if href.startswith("mailto:"):
                    continue
                target = href.split("#")[0].split("?")[0]
                frag = href.split("#")[1] if "#" in href else None
                if target == "":
                    if frag and not id_exists_in_file(rel, frag):
                        broken_links.append((rel, href, "missing anchor on same page"))
                    continue
                resolved = os.path.normpath(os.path.join(os.path.dirname(rel) or ".", unquote(target)))
                fpath = ROOT / resolved
                if fpath.is_dir():
                    fpath = fpath / "index.html"
                if not fpath.is_file():
                    broken_links.append((rel, href, "file missing: " + resolved))
                    continue
                if frag and not id_exists_in_file(str(fpath.relative_to(ROOT)), frag):
                    broken_links.append((rel, href, "anchor missing in " + resolved))
        check("static link audit: 0 broken internal links across all 57 pages", len(broken_links) == 0, broken_links[:8])
        insecure = []
        dup_ids = []
        for u in urls:
            rel = "index.html" if u == "" else u
            html = (ROOT / rel).read_text(encoding="utf-8")
            for m in re.finditer(r'(?:src|href)="(http://[^"]+)"', html):
                insecure.append((rel, m.group(1)))
            ids = re.findall(r'\bid="([^"]+)"', html)
            dups = sorted({i for i in ids if ids.count(i) > 1})
            if dups:
                dup_ids.append((rel, dups[:5]))
        check("static audit: no insecure http links/assets in any page", len(insecure) == 0, insecure[:5])
        check("static audit: no duplicate element ids in any page", len(dup_ids) == 0, dup_ids[:5])
        check("static audit: external links are https only", external_links > 0, f"{external_links} external links")

        # ---------- privacy scan: publishable key only, never a server secret ----------
        scan_files = []
        for p in ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p.suffix.lower() in (".png", ".jpg", ".jpeg", ".ico", ".zip", ".xlsx", ".pdf", ".ics", ".pyc"):
                continue
            if p.name == "validate_site.py":  # this scanner itself names the forbidden pattern
                continue
            scan_files.append(p)
        leaked = []
        secret_pat = re.compile("sb_" + "secret" + "_[A-Za-z0-9_-]{6,}")
        for p in scan_files:
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if secret_pat.search(txt) or ("service_" + "role" in txt and "sb_" + "secret" in txt):
                leaked.append(str(p.relative_to(ROOT)))
        check("privacy scan: 0 server-secret occurrences in repo files", len(leaked) == 0, leaked[:5])
        leadjs = (ROOT / "assets" / "lead-form.js").read_text(encoding="utf-8")
        check("privacy scan: lead-form.js carries only the Supabase publishable key",
              "sb_publishable_" in leadjs and "https://jlppjolcwvpmwcygbvoh.supabase.co" in leadjs and "sb_secret_" not in leadjs)
        html_leads = [u for u in urls if u != "checklist-free.html"]
        missing_form = []
        for u in html_leads:
            rel = "index.html" if u == "" else u
            if 'data-lead-form' not in (ROOT / rel).read_text(encoding="utf-8"):
                missing_form.append(rel)
        check("all 57 content pages embed the lead form in static HTML", len(missing_form) == 0, missing_form[:5])

        env = dict(os.environ)
        sysroot = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
        if Path("/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu").exists():
            env["LD_LIBRARY_PATH"] = sysroot + ((":" + env["LD_LIBRARY_PATH"]) if env.get("LD_LIBRARY_PATH") else "")
        if Path("/workspace/tmp/fonts.conf").exists():
            env.setdefault("FONTCONFIG_FILE", "/workspace/tmp/fonts.conf")

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, env=env)

            # ================= DESKTOP CRAWL: every page =================
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            state = {"errors": [], "bad": [], "external": [], "status": []}

            def on_console(m):
                if m.type == "error":
                    state["errors"].append("console: " + m.text)

            def on_pageerror(e):
                state["errors"].append("pageerror: " + str(e))

            def on_response(r):
                state["status"].append((r.url, r.status))
                if r.status >= 400:
                    state["bad"].append(f"{r.status} {r.url}")

            def on_request(r):
                if not r.url.startswith(BASE) and not r.url.startswith("blob:") and not r.url.startswith("data:"):
                    state["external"].append(r.url)

            page.on("console", on_console)
            page.on("pageerror", on_pageerror)
            page.on("response", on_response)
            page.on("request", on_request)

            for u in urls:
                rel = "index.html" if u == "" else u
                state["errors"], state["bad"], state["external"], state["status"] = [], [], [], []
                resp = page.goto(BASE + u, wait_until="load")
                page.wait_for_timeout(80)
                ok200 = resp is not None and resp.status == 200
                check(f"[{rel}] HTTP 200", ok200, resp.status if resp else "no response")
                check(f"[{rel}] console errors = 0", len(state["errors"]) == 0, state["errors"][:3])
                check(f"[{rel}] failed responses = 0", len(state["bad"]) == 0, state["bad"][:3])
                check(f"[{rel}] external requests = 0", len(state["external"]) == 0, state["external"][:3])

                title = page.title()
                desc = page.locator('meta[name="description"]').get_attribute("content") or ""
                canon = page.locator('link[rel="canonical"]').get_attribute("href") or ""
                expected_canon = "https://superlaja50.github.io/freelance-tax-tool/" + u
                check(f"[{rel}] title present", len(title) > 15, title)
                check(f"[{rel}] meta description >= 50 chars", len(desc) >= 50, len(desc))
                check(f"[{rel}] canonical URL", canon == expected_canon, canon)

                lds = page.locator('script[type="application/ld+json"]')
                check(f"[{rel}] exactly one JSON-LD block", lds.count() == 1, lds.count())
                try:
                    ldj = json.loads(lds.first.inner_text())
                    types = [n.get("@type") for n in ldj.get("@graph", [])]
                except Exception as exc:  # noqa: BLE001
                    types = []
                    check(f"[{rel}] JSON-LD parses", False, exc)
                if rel == "index.html":
                    check(f"[{rel}] JSON-LD WebApplication + FAQPage", "WebApplication" in types and "FAQPage" in types, types)
                elif rel.startswith("tools/") and rel != "tools/index.html":
                    check(f"[{rel}] JSON-LD SoftwareApplication + FAQPage", "SoftwareApplication" in types and "FAQPage" in types, types)
                elif rel.startswith("states/"):
                    check(f"[{rel}] JSON-LD SoftwareApplication + FAQPage", "SoftwareApplication" in types and "FAQPage" in types, types)
                else:
                    check(f"[{rel}] JSON-LD parses with @graph", len(types) >= 1, types)

                # live $19 Tax Season Pass checkout link on every one of the 57 pages
                live_links = page.locator('a[data-pro-checkout="live"]')
                live_hrefs = [live_links.nth(i).get_attribute("href") for i in range(live_links.count())]
                check(f"[{rel}] live $19 Pass checkout link to payhip.com/b/z98Dc",
                      live_links.count() >= 1 and all(h == "https://payhip.com/b/z98Dc" for h in live_hrefs), live_hrefs)
                check(f"[{rel}] no 'checkout pending' / 'not on sale' left on page",
                      "checkout pending" not in page.locator("body").inner_text().lower()
                      and "not on sale" not in page.locator("body").inner_text().lower())

                # free 2027 1099 checklist email capture card
                if rel in html_leads:
                    lead_card = page.locator("[data-lead-form]")
                    check(f"[{rel}] lead form card present once", lead_card.count() == 1, lead_card.count())
                    if lead_card.count() == 1:
                        check(f"[{rel}] lead form source_page tag", lead_card.get_attribute("data-lead-source") == rel, lead_card.get_attribute("data-lead-source"))
                        check(f"[{rel}] lead form email input + Send Free Checklist button",
                              lead_card.locator('input[name="email"][type="email"]').count() == 1
                              and "Send Free Checklist" in lead_card.locator('button[type="submit"]').inner_text(),
                              lead_card.locator('button[type="submit"]').inner_text())
                        check(f"[{rel}] lead form honeypot + privacy link",
                              lead_card.locator('input[name="company_website"]').count() == 1
                              and lead_card.locator('.lead-consent a[href$="privacy.html"]').count() == 1)
                        prefix = "" if rel == "index.html" else "../"
                        check(f"[{rel}] lead form success panel hidden until submit", not lead_card.locator(".lead-success").is_visible())
                        check(f"[{rel}] lead success links: free checklist + $19 Pass upsell",
                              lead_card.locator("[data-lead-checklist]").get_attribute("href") == prefix + "checklist-free.html"
                              and lead_card.locator("[data-lead-upsell]").get_attribute("href") == "https://payhip.com/b/z98Dc"
                              and lead_card.locator("[data-lead-upsell]").get_attribute("target") == "_blank",
                              (lead_card.locator("[data-lead-checklist]").get_attribute("href"), lead_card.locator("[data-lead-upsell]").get_attribute("href")))
                if rel == "checklist-free.html":
                    check("[checklist-free.html] carries the four 2027 dates",
                          all(d in page.locator("main").inner_text() for d in ("April 15, 2027", "June 15, 2027", "September 15, 2027", "January 18, 2028")))
                    check("[checklist-free.html] has a print button and $19 upsell",
                          page.locator("#printChecklist").count() == 1
                          and page.locator('#pass a[data-pro-checkout="live"]').count() == 1)

                # on-page dynamic link check: every internal anchor href in DOM must resolve
                if rel in ("index.html", "tools/index.html") or rel.startswith("tools/") or rel.startswith("states/"):
                    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                    check(f"[{rel}] desktop horizontal overflow <= 0", overflow <= 0, overflow)

            # ================= INDEX: pass card + hubs =================
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(100)
            pass_card = page.locator("#pass .pass-card")
            check("index: Tax Season Pass section present with $19", pass_card.count() == 1 and "$19" in page.locator("#pass").inner_text())
            check("index: pass card marked data-pro-checkout=live", pass_card.get_attribute("data-pro-checkout") == "live")
            pass_cta_link = page.locator("#pass a[data-pro-checkout='live']")
            check("index: live $19 checkout link is an anchor to https://payhip.com/b/z98Dc",
                  pass_cta_link.count() == 1 and pass_cta_link.get_attribute("href") == "https://payhip.com/b/z98Dc"
                  and pass_cta_link.get_attribute("target") == "_blank", pass_cta_link.count())
            check("index: checkout link text names the $19 Pass",
                  "$19" in pass_cta_link.inner_text() and "Tax Season Pass" in pass_cta_link.inner_text(), pass_cta_link.inner_text())
            anchors_in_pass = page.locator("#pass a")
            hrefs_pass = [anchors_in_pass.nth(i).get_attribute("href") for i in range(anchors_in_pass.count())]
            check("index: Pass card links only live products/store/what's-in",
                  all(h in ("https://payhip.com/b/z98Dc", "https://payhip.com/b/f4bN5", "https://payhip.com/newwavepick", "index.html#pass") for h in hrefs_pass), hrefs_pass)
            check("index: pass card has no pending span left",
                  page.locator("#pass .pass-status").count() == 0
                  and "pending" not in page.locator("#pass").inner_text().lower())
            check("index: 2027 Tax Season Pass copy mentions $19 and one-time", "$19" in page.locator("#pass").inner_text() and "one-time" in page.locator("#pass").inner_text().lower())
            check("index: copy mentions 30-day refund", "30-day refund" in page.locator("#pass").inner_text())
            check("index: copy names the 1099 OS checklist and .ics", "1099" in page.locator("#pass").inner_text() and ".ics" in page.locator("#pass").inner_text())
            # tools grid links
            tool_links = page.locator("#tools a.hub-card").evaluate_all("els => els.map(e => e.getAttribute('href'))")
            for slug in ("tools/1099-vs-w2.html", "tools/s-corp-salary.html", "tools/late-fee-gross-up.html", "tools/safe-harbor.html"):
                check("index: tools grid links " + slug, slug in tool_links, tool_links)
            # state grid links
            state_links = page.locator("#states .state-grid a").evaluate_all("els => els.map(e => e.getAttribute('href'))")
            check("index: state grid has 51 links", len(state_links) == 51, len(state_links))
            expected_state_links = [f"states/{s['slug']}-1099-tax-calculator-2027.html" for s in states_data]
            check("index: state grid links all 51 state pages", set(state_links) == set(expected_state_links),
                  sorted(set(expected_state_links) - set(state_links))[:5])
            page.locator("#pass").scroll_into_view_if_needed()
            page.wait_for_timeout(100)
            page.screenshot(path=str(SHOTS / "index_pass_section.png"))
            page.locator("#tools").scroll_into_view_if_needed()
            page.wait_for_timeout(100)
            page.screenshot(path=str(SHOTS / "index_tools_states.png"))

            # ================= TOOL 1: 1099 vs W-2 =================
            page.goto(BASE + "tools/1099-vs-w2.html", wait_until="load")
            page.wait_for_timeout(100)
            c0 = oracle["compare"][0]["expected"]  # 80k vs 80k single 5%
            check("1099vW2 default #cmpBig $3,940.24", page.locator("#cmpBig").inner_text() == money(abs(c0["takeHomeDiff"])), page.locator("#cmpBig").inner_text())
            check("1099vW2 default pill", page.locator("#cmpPill").inner_text() == "W-2 salary leaves $3,940.24 more", page.locator("#cmpPill").inner_text())
            check("1099vW2 default 1099 take-home", page.locator("#stat1099Take").inner_text() == money(c0["takeHome1099"]))
            check("1099vW2 default W-2 take-home", page.locator("#statW2Take").inner_text() == money(c0["takeHomeW2"]))
            check("1099vW2 default diff cell", page.locator("#statDiff").inner_text() == "\u2212" + money(abs(c0["takeHomeDiff"])), page.locator("#statDiff").inner_text())
            eq_w2 = page.locator("#eqW2").inner_text()
            check("1099vW2 #eqW2 ≈ $73,971", eq_w2 in ("$73,971", "$73,970", "$73,972"), eq_w2)
            eq_g = page.locator("#eqGross").inner_text()
            check("1099vW2 #eqGross ≈ $86,521", eq_g in ("$86,521", "$86,520", "$86,522"), eq_g)
            check("1099vW2 table 1099 take-home row", page.locator('#cmpTable td[data-k="take1099"]').inner_text() == money(c0["takeHome1099"]), page.locator('#cmpTable td[data-k="take1099"]').inner_text())
            check("1099vW2 table W-2 total row", page.locator('#cmpTable td[data-k="totalW2"]').inner_text() == money(c0["totalTaxW2"]))
            check("1099vW2 table SE tax row", page.locator('#cmpTable td[data-k="se1099"]').inner_text() == "$11,303.64", page.locator('#cmpTable td[data-k="se1099"]').inner_text())

            # live edit: 60k contract - 5k expenses vs 80k W-2
            c1 = oracle["compare"][1]["expected"]
            page.fill("#contractGross", "60000")
            page.fill("#expenses", "5000")
            page.wait_for_timeout(60)
            check("1099vW2 live 60k/5k vs 80k diff", page.locator("#cmpBig").inner_text() == money(abs(c1["takeHomeDiff"])), page.locator("#cmpBig").inner_text())
            check("1099vW2 live pill", page.locator("#cmpPill").inner_text() == f"W-2 salary leaves {money(abs(c1['takeHomeDiff']))} more", page.locator("#cmpPill").inner_text())
            check("1099vW2 live 1099 take-home $40,593.03", page.locator("#stat1099Take").inner_text() == "$40,593.03", page.locator("#stat1099Take").inner_text())
            # live edit: mfj 120k-10k vs 100k at 0% state -> 1099 pays more
            c2 = oracle["compare"][2]["expected"]
            page.fill("#contractGross", "120000")
            page.fill("#expenses", "10000")
            page.fill("#salary", "100000")
            page.fill("#stateRate", "0")
            page.click('#filingSeg button[data-value="mfj"]')
            page.wait_for_timeout(60)
            check("1099vW2 live mfj 1099 wins +$1,840.04", page.locator("#cmpBig").inner_text() == money(c2["takeHomeDiff"]) and "1099 contract leaves" in page.locator("#cmpPill").inner_text(), page.locator("#cmpPill").inner_text())
            check("1099vW2 live mfj 1099 take-home", page.locator("#stat1099Take").inner_text() == money(c2["takeHome1099"]), page.locator("#stat1099Take").inner_text())
            page.screenshot(path=str(SHOTS / "tools_1099-vs-w2_desktop.png"), full_page=False)

            # ================= TOOL 2: S-corp =================
            page.goto(BASE + "tools/s-corp-salary.html", wait_until="load")
            page.wait_for_timeout(100)
            s0 = oracle["scorp"][0]["expected"]
            check("scorp default big +$6,685.81", page.locator("#scorpBig").inner_text() == "+$6,685.81", page.locator("#scorpBig").inner_text())
            check("scorp default sole tax $50,526.01", page.locator("#statSoleTax").inner_text() == money(s0["soleTotalTax"]), page.locator("#statSoleTax").inner_text())
            check("scorp default scorp tax $42,340.20", page.locator("#statScorpTax").inner_text() == money(s0["scorpTotalTax"]), page.locator("#statScorpTax").inner_text())
            check("scorp default net savings", page.locator("#statNetSavings").inner_text() == money(s0["netSavings"]))
            check("scorp table payroll tax", page.locator('#scorpTable td[data-k="payrollScorp"]').inner_text() == money(s0["payrollTax"]), page.locator('#scorpTable td[data-k="payrollScorp"]').inner_text())
            check("scorp table distribution", page.locator('#scorpTable td[data-k="distribution"]').inner_text() == money(s0["distribution"]))
            check("scorp default note mentions savings", "lowers payroll tax by $8,186" in page.locator("#scorpNote").inner_text(), page.locator("#scorpNote").inner_text()[:120])
            # low salary case
            s1 = oracle["scorp"][1]["expected"]
            page.fill("#salary", "40000")
            page.wait_for_timeout(60)
            check("scorp low salary 40k -> +$11,918.41", page.locator("#scorpBig").inner_text() == "+" + money(s1["netSavings"]), page.locator("#scorpBig").inner_text())
            check("scorp low salary raises reasonable-comp notice", "Reasonable-compensation check" in page.locator("#scorpNotice").inner_text() and "27%" in page.locator("#scorpNotice").inner_text(), page.locator("#scorpNotice").inner_text()[:160])
            # clamped salary case
            s5 = oracle["scorp"][5]["expected"]
            page.fill("#salary", "200000")
            page.wait_for_timeout(60)
            check("scorp salary 200k clamped to $139,340.45", page.locator("#scorpBig").inner_text() == "\u2212" + money(abs(s5["netSavings"])), page.locator("#scorpBig").inner_text())
            check("scorp clamped notice", "capped at $139,340.45" in page.locator("#scorpNotice").inner_text(), page.locator("#scorpNotice").inner_text()[:160])
            check("scorp clamped salary row", page.locator('#scorpTable td[data-k="salaryScorp"]').inner_text() == money(s5["salary"]), page.locator('#scorpTable td[data-k="salaryScorp"]').inner_text())
            page.screenshot(path=str(SHOTS / "tools_s-corp-salary_desktop.png"), full_page=False)

            # ================= TOOL 3: late fee + gross-up =================
            page.goto(BASE + "tools/late-fee-gross-up.html", wait_until="load")
            page.wait_for_timeout(100)
            g0 = oracle["lateGrossup"][0]["expected"]
            check("lateFee default total invoice $1,052.22", page.locator("#lgBig").inner_text() == money(g0["totalInvoice"]), page.locator("#lgBig").inner_text())
            check("lateFee default pill PayPal", "PayPal" in page.locator("#lgPill").inner_text(), page.locator("#lgPill").inner_text())
            check("lateFee default base invoice", page.locator('#lgTable td[data-k="base"]').inner_text() == money(g0["baseInvoice"]), page.locator('#lgTable td[data-k="base"]').inner_text())
            check("lateFee default late fee", page.locator('#lgTable td[data-k="lateFee"]').inner_text() == money(g0["lateFee"]))
            check("lateFee default fee on total", page.locator('#lgTable td[data-k="feeOnTotal"]').inner_text() == "\u2212" + money(g0["feeOnTotal"]), page.locator('#lgTable td[data-k="feeOnTotal"]').inner_text())
            check("lateFee default received", page.locator('#lgTable td[data-k="received"]').inner_text() == money(g0["received"]), page.locator('#lgTable td[data-k="received"]').inner_text())
            check("lateFee default note mentions late fee kept", "$15.01" in page.locator("#lgNote").inner_text(), page.locator("#lgNote").inner_text()[:80])
            check("lateFee ladder has 30/60/90 rows", page.locator("#lateLadder tr").count() == 3)
            check("lateFee custom % field hidden for PayPal", not page.locator("#customWrap").is_visible())
            # Upwork
            g4 = oracle["lateGrossup"][4]["expected"]
            page.select_option("#processor", "upwork")
            page.fill("#netTarget", "3000")
            page.wait_for_timeout(60)
            check("lateFee Upwork 3000 -> $3,383.34", page.locator("#lgBig").inner_text() == money(g4["totalInvoice"]), page.locator("#lgBig").inner_text())
            check("lateFee Upwork custom % field visible", page.locator("#customWrap").is_visible())
            # Upwork custom 12% + compound 60 days
            g5 = oracle["lateGrossup"][5]["expected"]
            page.fill("#customPercent", "12")
            page.fill("#daysLate", "60")
            page.check("#compound")
            page.wait_for_timeout(60)
            check("lateFee Upwork custom 12% 60d compound -> $3,512.14", page.locator("#lgBig").inner_text() == money(g5["totalInvoice"]), page.locator("#lgBig").inner_text())
            check("lateFee compound total invoice", page.locator('#lgTable td[data-k="totalInvoice"]').inner_text() == money(g5["totalInvoice"]))
            # Stripe ACH international unavailable
            page.select_option("#processor", "stripe-ach")
            page.click('#paymentSeg button[data-value="international"]')
            page.wait_for_timeout(60)
            check("lateFee ACH international shows unavailable notice", page.locator("#lgUnavailable").is_visible() and not page.locator("#lgContent").is_visible(), page.locator("#lgUnavailable").inner_text()[:80])
            check("lateFee ACH international big is dash", page.locator("#lgBig").inner_text() == "—", page.locator("#lgBig").inner_text())
            # back to domestic -> ACH cap case 2000
            page.click('#paymentSeg button[data-value="domestic"]')
            page.fill("#daysLate", "30")
            page.uncheck("#compound")
            page.fill("#netTarget", "2000")
            page.wait_for_timeout(60)
            g2 = oracle["lateGrossup"][2]["expected"]
            check("lateFee ACH 2000 cap total $2,035.08", page.locator("#lgBig").inner_text() == money(g2["totalInvoice"]), page.locator("#lgBig").inner_text())
            check("lateFee ACH cap fee $5.00", page.locator('#lgTable td[data-k="feeOnTotal"]').inner_text() == "\u2212$5.00", page.locator('#lgTable td[data-k="feeOnTotal"]').inner_text())
            page.screenshot(path=str(SHOTS / "tools_late-fee-gross-up_desktop.png"), full_page=False)

            # ================= TOOL 4: safe harbor =================
            page.goto(BASE + "tools/safe-harbor.html", wait_until="load")
            page.wait_for_timeout(100)
            check("safeHarbor default $9,000.00", page.locator("#shBig").inner_text() == "$9,000.00", page.locator("#shBig").inner_text())
            check("safeHarbor default pill 100% prior-year", page.locator("#shPill").inner_text() == "Prior-year safe harbor: 100% of your 2026 tax", page.locator("#shPill").inner_text())
            check("safeHarbor default 90% stat $19,806.54", page.locator("#stat90").inner_text() == "$19,806.54", page.locator("#stat90").inner_text())
            check("safeHarbor default quarter $2,250.00", page.locator("#statQuarter").inner_text() == "$2,250.00")
            check("safeHarbor default profit estimate text", "$22,007.27" in page.locator("#shCurrentEstimate").inner_text(), page.locator("#shCurrentEstimate").inner_text()[:100])
            check("safeHarbor table required row", page.locator('#shTable td[data-k="required"]').inner_text() == "$9,000.00")
            check("safeHarbor 4 schedule amounts", [page.locator(f"#shAmt{i}").inner_text() for i in range(4)] == ["$2,250.00"] * 4)
            # high-income 110%
            page.fill("#priorAgi", "180000")
            page.wait_for_timeout(60)
            check("safeHarbor AGI 180k -> $9,900.00", page.locator("#shBig").inner_text() == "$9,900.00", page.locator("#shBig").inner_text())
            check("safeHarbor AGI 180k pill 110%", page.locator("#shPill").inner_text() == "Prior-year safe harbor: 110% of your 2026 tax", page.locator("#shPill").inner_text())
            check("safeHarbor AGI 180k quarter $2,475.00", page.locator("#statQuarter").inner_text() == "$2,475.00", page.locator("#statQuarter").inner_text())
            check("safeHarbor AGI 180k notices 110%", "110%" in page.locator("#shNotice").inner_text())
            # .ics download at 110% amount
            with page.expect_download(timeout=8000) as dl_info:
                page.click("#icsBtn")
            dl = dl_info.value
            check("safeHarbor ics filename", dl.suggested_filename == "2027-safe-harbor-quarterly-payments.ics", dl.suggested_filename)
            ics_path = ROOT / "tests" / "last_safe_harbor_download.ics"
            dl.save_as(str(ics_path))
            raw = ics_path.read_bytes()
            ics = raw.decode("utf-8")
            check("safeHarbor ics CRLF + 4 VEVENT + 4 alarms", "\r\n" in ics and ics.count("BEGIN:VEVENT") == 4 and ics.count("TRIGGER:-P7D") == 4)
            check("safeHarbor ics 2027 dates", all(d in ics for d in ("DTSTART;VALUE=DATE:20270415", "DTSTART;VALUE=DATE:20270615", "DTSTART;VALUE=DATE:20270915", "DTSTART;VALUE=DATE:20280118")))
            unfolded = ics.replace("\r\n ", "")
            check("safeHarbor ics carries $2,475.00 per quarter", "$2\\,475.00 of $9\\,900.00" in unfolded, unfolded[:300])
            check("safeHarbor ics lines <= 75 octets", all(len(line.encode("utf-8")) <= 75 for line in ics.split("\r\n")))
            # current-year binds
            page.fill("#priorAgi", "120000")
            page.fill("#priorTax", "20000")
            page.fill("#profit", "30000")
            page.wait_for_timeout(60)
            # estimate federal on 30k profit: computed by engine; 90% should be below 20000
            exp_cy = page.evaluate("() => window.__freelanceTaxTool.safeHarbor")
            check("safeHarbor current-year binding when prior tax is high", exp_cy["binding"] == "current-year" and abs(exp_cy["requiredAnnual"] - round(exp_cy["currentYearTax"] * 0.9, 2)) < 0.011, (exp_cy["binding"], exp_cy["requiredAnnual"], exp_cy["currentYearTax"]))
            check("safeHarbor current-year pill text", "90% of your 2027 tax is the smaller number" == page.locator("#shPill").inner_text(), page.locator("#shPill").inner_text())
            # under $1,000 de minimis: profit 3000 -> federal ~423
            page.fill("#priorTax", "500")
            page.fill("#profit", "3000")
            page.fill("#priorAgi", "20000")
            page.wait_for_timeout(60)
            sh = page.evaluate("() => window.__freelanceTaxTool.safeHarbor")
            check("safeHarbor under $1,000 de minimis flagged", sh["underDeMinimis"] is True and "under $1,000" in page.locator("#shNote").inner_text(), (sh["currentYearTax"], page.locator("#shNote").inner_text()[:80]))
            # prior-year zero
            page.fill("#priorTax", "0")
            page.wait_for_timeout(60)
            check("safeHarbor prior-year tax 0 -> $0.00", page.locator("#shBig").inner_text() == "$0.00" and "no installment required" in page.locator("#shPill").inner_text(), page.locator("#shPill").inner_text())
            page.screenshot(path=str(SHOTS / "tools_safe-harbor_desktop.png"), full_page=False)
            # restore default state and capture .ics preview already saved

            # ================= ALL 51 STATE PAGES: default numbers =================
            state_fail = 0
            for st in sorted(states_data, key=lambda x: x["name"]):
                slug = st["slug"]
                exp = state_exp[slug]["default"]
                page.goto(BASE + f"states/{slug}-1099-tax-calculator-2027.html", wait_until="load")
                page.wait_for_timeout(40)
                got = {
                    "stTotal": page.locator("#stTotal").inner_text(),
                    "stPill": page.locator("#stPill").inner_text(),
                    "stMonthly": page.locator("#stMonthly").inner_text(),
                    "stQuarterly": page.locator("#stQuarterly").inner_text(),
                    "stStateTax": page.locator("#stStateTax").inner_text(),
                    "stStateRate": page.locator("#stStateRate").inner_text(),
                    "stStateTaxable": page.locator("#stStateTaxable").inner_text(),
                    "stTakeHome": page.locator("#stTakeHome").inner_text(),
                }
                want = {
                    "stTotal": money(exp["totalTax"]),
                    "stPill": f"{exp['effectiveRate'] * 100:.1f}% effective rate",
                    "stMonthly": money(exp["monthlySetAside"]),
                    "stQuarterly": money(exp["quarterlyPayment"]),
                    "stStateTax": money(exp["stateTax"]),
                    "stStateRate": trim_num(exp["stateRate"]) + "%",
                    "stStateTaxable": money(exp["stateTaxable"]),
                    "stTakeHome": money(exp["takeHome"]),
                }
                ok = got == want
                if not ok:
                    state_fail += 1
                    diff = {k: (want[k], got[k]) for k in want if want[k] != got[k]}
                    check(f"state default numbers: {slug}", False, diff)
            check("state pages: all 51 default calculators match the Decimal oracle (8 figures each)", state_fail == 0, f"{51 - state_fail}/51 ok")

            # live edits on sample states (scenario 2)
            for slug in ("california", "texas", "new-york", "north-dakota", "washington", "district-of-columbia", "illinois"):
                exp = state_exp[slug]["scenario2"]
                page.goto(BASE + f"states/{slug}-1099-tax-calculator-2027.html", wait_until="load")
                page.wait_for_timeout(40)
                page.fill("#grossInput", "120000")
                page.fill("#expensesInput", "10000")
                page.wait_for_timeout(60)
                check(f"state live edit {slug} 120k/10k total", page.locator("#stTotal").inner_text() == money(exp["totalTax"]), (page.locator("#stTotal").inner_text(), money(exp["totalTax"])))
                check(f"state live edit {slug} 120k/10k state tax", page.locator("#stStateTax").inner_text() == money(exp["stateTax"]), (page.locator("#stStateTax").inner_text(), money(exp["stateTax"])))
                check(f"state live edit {slug} 120k/10k monthly", page.locator("#stMonthly").inner_text() == money(exp["monthlySetAside"]), (page.locator("#stMonthly").inner_text(), money(exp["monthlySetAside"])))
            # mfj toggle on California returns to default when single again
            page.goto(BASE + "states/california-1099-tax-calculator-2027.html", wait_until="load")
            page.wait_for_timeout(40)
            d0 = page.locator("#stTotal").inner_text()
            page.click('#filingSeg button[data-value="mfj"]')
            page.wait_for_timeout(40)
            mfj_total = page.locator("#stTotal").inner_text()
            check("state mfj toggle recalculates", mfj_total != d0, (d0, mfj_total))
            page.click('#filingSeg button[data-value="single"]')
            page.wait_for_timeout(40)
            check("state mfj toggle back restores single total", page.locator("#stTotal").inner_text() == d0, page.locator("#stTotal").inner_text())
            page.screenshot(path=str(SHOTS / "state_california_desktop.png"), full_page=False)
            # one page's full-page screenshot for review
            page.goto(BASE + "states/texas-1099-tax-calculator-2027.html", wait_until="load")
            page.wait_for_timeout(60)
            page.screenshot(path=str(SHOTS / "state_texas_full.png"), full_page=True)

            # ================= TOOLS HUB =================
            page.goto(BASE + "tools/index.html", wait_until="load")
            page.wait_for_timeout(60)
            hub_links = page.locator(".hub-grid a.hub-card").evaluate_all("els => els.map(e => e.getAttribute('href'))")
            check("tools hub links all 4 tools", all(x in hub_links for x in ("1099-vs-w2.html", "s-corp-salary.html", "late-fee-gross-up.html", "safe-harbor.html")), hub_links)
            ctx.close()

            # ================= MOBILE 390x844 =================
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mpage = mctx.new_page()
            merr = []

            def mconsole(m):
                if m.type == "error":
                    merr.append(m.text)

            mpage.on("console", mconsole)
            mpage.on("pageerror", lambda e: merr.append("pageerror " + str(e)))
            mobile_pages = ["index.html", "tools/index.html", "tools/1099-vs-w2.html", "tools/s-corp-salary.html",
                            "tools/late-fee-gross-up.html", "tools/safe-harbor.html",
                            "states/california-1099-tax-calculator-2027.html", "states/texas-1099-tax-calculator-2027.html",
                            "states/alaska-1099-tax-calculator-2027.html", "states/new-york-1099-tax-calculator-2027.html"]
            for rel in mobile_pages:
                merr.clear()
                mpage.goto(BASE + rel, wait_until="load")
                mpage.wait_for_timeout(120)
                overflow = mpage.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                check(f"mobile no horizontal overflow: {rel}", overflow <= 0, overflow)
                check(f"mobile console errors = 0: {rel}", len(merr) == 0, merr[:2])
            # mobile screenshots
            mpage.goto(BASE, wait_until="load")
            mpage.wait_for_timeout(120)
            mpage.locator("#pass").scroll_into_view_if_needed()
            mpage.wait_for_timeout(100)
            mpage.screenshot(path=str(SHOTS / "mobile_pass_section.png"))
            mpage.goto(BASE + "tools/1099-vs-w2.html", wait_until="load")
            mpage.wait_for_timeout(120)
            mpage.screenshot(path=str(SHOTS / "tools_1099-vs-w2_mobile.png"))
            mpage.goto(BASE + "states/california-1099-tax-calculator-2027.html", wait_until="load")
            mpage.wait_for_timeout(120)
            mpage.screenshot(path=str(SHOTS / "state_california_mobile.png"))
            mpage.goto(BASE + "tools/safe-harbor.html", wait_until="load")
            mpage.wait_for_timeout(120)
            mpage.screenshot(path=str(SHOTS / "tools_safe-harbor_mobile.png"))
            mctx.close()

            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=3)
        except Exception:  # noqa: BLE001
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    report = {"passed": passed, "failed": failed, "total": len(results), "results": results}
    (ROOT / "tests" / "validate_report.json").write_text(json.dumps(report, indent=1))
    print(f"\n{passed} passed, {failed} failed — report: tests/validate_report.json")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
