#!/usr/bin/env python3
"""Interaction tests for the free 2027 1099 checklist email form (assets/lead-form.js).

No real network is touched: every Supabase request is intercepted with page.route and answered
locally, so the tests run offline and never write a real row.

Covers, on home + tools hub + a tool page + two state pages:
  * no Supabase request on page load
  * invalid email -> inline error, no request sent
  * valid email -> POST https://jlppjolcwvpmwcygbvoh.supabase.co/rest/v1/tax_tool_leads with the
    publishable key header, lowercase email, source_page = page path, lead_magnet
  * 201 -> success panel: free checklist link + $19 Pass upsell link visible
  * 409 (already subscribed) -> success panel with "already on the list" note
  * 500 / network abort -> friendly error with a working fallback checklist link
  * honeypot filled -> success shown, no request sent

Run: python3 tests/lead_form_test.py
"""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
results = []
ENDPOINT = "https://jlppjolcwvpmwcygbvoh.supabase.co/rest/v1/tax_tool_leads"


def check(name, cond, detail=""):
    ok = bool(cond)
    results.append({"name": name, "ok": ok, "detail": str(detail)[:400]})
    if not ok:
        print("  FAIL  " + name + ((" — " + str(detail)[:300]) if detail else ""))
    return ok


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


PAGES = ["index.html", "tools/index.html", "tools/safe-harbor.html",
         "states/california-1099-tax-calculator-2027.html", "states/texas-1099-tax-calculator-2027.html"]


def main():
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(ROOT)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        if not wait_for_port(port):
            raise RuntimeError("local server did not start")
        base = f"http://127.0.0.1:{port}/"

        env = dict(os.environ)
        sysroot = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
        if Path("/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu").exists():
            env["LD_LIBRARY_PATH"] = sysroot + ((":" + env["LD_LIBRARY_PATH"]) if env.get("LD_LIBRARY_PATH") else "")
        if Path("/workspace/tmp/fonts.conf").exists():
            env.setdefault("FONTCONFIG_FILE", "/workspace/tmp/fonts.conf")

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, env=env)

            for rel in PAGES:
                print(f"[{rel}]")
                # ---------- 201 created ----------
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                seen = {"load_external": []}
                page.on("request", lambda r: seen["load_external"].append(r.url)
                        if r.url.startswith("https://jlppjolcwvpmwcygbvoh.supabase.co") else None)
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(120)
                check(f"[{rel}] no Supabase request on page load", len(seen["load_external"]) == 0, seen["load_external"])

                captured = []

                def handler_201(route):
                    req = route.request
                    captured.append({"url": req.url, "method": req.method, "headers": req.headers, "body": req.post_data})
                    route.fulfill(status=201, body="", headers={"content-type": "application/json"})

                page.route(ENDPOINT, handler_201)

                card = page.locator("[data-lead-form]")
                check(f"[{rel}] lead card visible", card.is_visible())
                # invalid email -> error, no request
                page.fill("#leadEmail", "not-an-email")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_timeout(80)
                check(f"[{rel}] invalid email shows inline error, no request",
                      page.locator(".lead-error").is_visible() and len(captured) == 0,
                      (page.locator(".lead-error").inner_text(), len(captured)))

                # valid email, mixed case + spaces -> normalized
                page.fill("#leadEmail", "  Test.User+Lead@Example.COM ")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_selector("[data-lead-form] .lead-success:not([hidden])", timeout=4000)
                page.wait_for_timeout(60)
                check(f"[{rel}] exactly one POST on valid submit", len(captured) == 1, len(captured))
                if captured:
                    c = captured[0]
                    body = json.loads(c["body"] or "{}")
                    hdr = {k.lower(): v for k, v in c["headers"].items()}
                    check(f"[{rel}] POST url + method", c["url"] == ENDPOINT and c["method"] == "POST", (c["url"], c["method"]))
                    check(f"[{rel}] publishable apikey header (no secret)",
                          hdr.get("apikey", "").startswith("sb_publishable_") and hdr.get("authorization", "") == "Bearer " + hdr.get("apikey", ""),
                          (hdr.get("apikey", "")[:20], hdr.get("authorization", "")[:30]))
                    check(f"[{rel}] body email lowercased + trimmed", body.get("email") == "test.user+lead@example.com", body.get("email"))
                    check(f"[{rel}] body source_page is the page path", body.get("source_page") == rel, body.get("source_page"))
                    check(f"[{rel}] body lead_magnet", body.get("lead_magnet") == "2027-1099-quick-checklist", body.get("lead_magnet"))
                    check(f"[{rel}] only email/source_page/lead_magnet sent", sorted(body.keys()) == ["email", "lead_magnet", "source_page"], body.keys())
                check(f"[{rel}] success panel replaces form",
                      page.locator("[data-lead-form] .lead-success").is_visible() and not page.locator("[data-lead-form] form.lead-form").is_visible())
                chk = page.locator("[data-lead-form] [data-lead-checklist]")
                up = page.locator("[data-lead-form] [data-lead-upsell]")
                exp_chk = "checklist-free.html" if rel == "index.html" else "../checklist-free.html"
                check(f"[{rel}] checklist link visible with right href", chk.is_visible() and chk.get_attribute("href") == exp_chk, chk.get_attribute("href"))
                check(f"[{rel}] $19 upsell link visible to Payhip",
                      up.is_visible() and up.get_attribute("href") == "https://payhip.com/b/z98Dc"
                      and "$19" in up.inner_text() and "Tax Season Pass" in up.inner_text()
                      and up.get_attribute("target") == "_blank", up.inner_text())
                page.screenshot(path=str(ROOT / "screenshots" / f"lead_success_{rel.replace('/', '_').replace('.html', '')}.png"))
                ctx.close()

                # ---------- 409 duplicate ----------
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                page.route(ENDPOINT, lambda route: route.fulfill(status=409, body='{"code":"23505"}', headers={"content-type": "application/json"}))
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(80)
                page.fill("#leadEmail", "repeat@example.com")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_selector("[data-lead-form] .lead-success:not([hidden])", timeout=4000)
                note = page.locator("[data-lead-form] [data-lead-note]").inner_text()
                check(f"[{rel}] 409 duplicate -> friendly success note", "already on the list" in note.lower(), note)
                ctx.close()

                # ---------- 500 server error ----------
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                page.route(ENDPOINT, lambda route: route.fulfill(status=500, body="boom"))
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(80)
                page.fill("#leadEmail", "retry@example.com")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_selector("[data-lead-form] .lead-error:not([hidden])", timeout=4000)
                err = page.locator("[data-lead-form] .lead-error")
                fallback = err.locator("a")
                exp_chk = "checklist-free.html" if rel == "index.html" else "../checklist-free.html"
                check(f"[{rel}] 500 -> friendly error with fallback checklist link",
                      "try again" in err.inner_text().lower() and fallback.count() == 1 and fallback.get_attribute("href") == exp_chk,
                      (err.inner_text(), fallback.count()))
                check(f"[{rel}] 500 -> form stays usable (submit re-enabled)", page.locator("[data-lead-form] button[type=submit]").is_enabled())
                ctx.close()

                # ---------- network abort ----------
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                page.route(ENDPOINT, lambda route: route.abort())
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(80)
                page.fill("#leadEmail", "offline@example.com")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_selector("[data-lead-form] .lead-error:not([hidden])", timeout=4000)
                check(f"[{rel}] network failure -> friendly error, no crash",
                      "couldn't reach the server" in page.locator("[data-lead-form] .lead-error").inner_text().lower()
                      and page.locator("[data-lead-form] button[type=submit]").is_enabled(),
                      page.locator("[data-lead-form] .lead-error").inner_text())
                ctx.close()

                # ---------- honeypot ----------
                ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                page = ctx.new_page()
                calls = []
                page.route(ENDPOINT, lambda route: (calls.append(1), route.fulfill(status=201, body="")))
                page.goto(base + rel, wait_until="load")
                page.wait_for_timeout(80)
                page.fill("#leadEmail", "bot@example.com")
                page.evaluate("document.querySelector('input[name=company_website]').value = 'spam.biz'")
                page.click("[data-lead-form] button[type=submit]")
                page.wait_for_selector("[data-lead-form] .lead-success:not([hidden])", timeout=4000)
                check(f"[{rel}] honeypot filled -> success shown, 0 requests sent", len(calls) == 0, len(calls))
                ctx.close()

            # ---------- source pages are unique across all 57 pages ----------
            pages_html = [ROOT / "index.html"] + sorted((ROOT / "tools").glob("*.html")) + sorted((ROOT / "states").glob("*.html"))
            import re
            sources = []
            for f in pages_html:
                m = re.findall(r'data-lead-source="([^"]+)"', f.read_text(encoding="utf-8"))
                if len(m) == 1:
                    sources.append(m[0])
            check("57 pages carry exactly one unique data-lead-source", len(pages_html) == 57 and len(sources) == 57 and len(set(sources)) == 57,
                  (len(pages_html), len(sources), len(set(sources))))

            # ---------- static: lead-form.js never asks for read/update/delete ----------
            js = (ROOT / "assets" / "lead-form.js").read_text(encoding="utf-8")
            check("lead-form.js uses only REST INSERT (single POST, no table query string)",
                  js.count("fetch(") == 1 and 'method: "POST"' in js
                  and "/rest/v1/tax_tool_leads?" not in js and 'method: "PATCH"' not in js and 'method: "DELETE"' not in js)
            check("lead-form.js has no secret key literal",
                  "sb_publishable_" in js and ("sb_" + "secret") not in js)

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
    (ROOT / "tests" / "lead_form_report.json").write_text(json.dumps(report, indent=1))
    print(f"\n{passed} passed, {failed} failed — report: tests/lead_form_report.json")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
