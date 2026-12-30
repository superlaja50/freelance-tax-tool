#!/usr/bin/env python3
"""Headless Chromium end-to-end check for the 2027 Freelance Tax Tool.

Covers: desktop 1280x900 + mobile 390x844 rendering, tab switching, live recalculation,
.ics download contents, Payhip CTA links, no console errors, no external requests,
no horizontal overflow, and the three required screenshots.

Run: python3 tests/e2e.py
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
SHOTS = ROOT / "screenshots"
BASE = None

results = []


def check(name, cond, detail=""):
    ok = bool(cond)
    results.append({"name": name, "ok": ok, "detail": str(detail)[:300]})
    print(("  PASS  " if ok else "  FAIL  ") + name + ((" — " + str(detail)[:200]) if (detail and not ok) else ""))
    return ok


def text_of(page, selector):
    return page.locator(selector).inner_text().strip()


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


def attach(page, errors, bad_responses, external_requests):
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("response", lambda r: bad_responses.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.on("request", lambda r: external_requests.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith("blob:") and not r.url.startswith("data:") else None)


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

        with sync_playwright() as pw:
            # The sandbox Chromium needs its shared libraries from the local sysroot.
            launch_env = dict(os.environ)
            sysroot_lib = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
            if Path("/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu").exists():
                launch_env["LD_LIBRARY_PATH"] = sysroot_lib + ((":" + launch_env["LD_LIBRARY_PATH"]) if launch_env.get("LD_LIBRARY_PATH") else "")
            if Path("/workspace/tmp/fonts.conf").exists():
                launch_env.setdefault("FONTCONFIG_FILE", "/workspace/tmp/fonts.conf")
            browser = pw.chromium.launch(headless=True, env=launch_env)

            # ---------------- DESKTOP ----------------
            print("\n[desktop 1280x900]")
            ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            page = ctx.new_page()
            errors, bad_responses, external = [], [], []
            attach(page, errors, bad_responses, external)
            page.goto(BASE, wait_until="load")
            page.wait_for_timeout(150)

            check("title", "2027 Freelancer Tax Calculator" in page.title(), page.title())
            meta_desc = page.locator('meta[name="description"]').get_attribute("content") or ""
            check("meta description present", len(meta_desc) > 80, meta_desc)
            check("canonical link", page.locator('link[rel="canonical"]').get_attribute("href") == "https://superlaja50.github.io/freelance-tax-tool/")
            check("og:title + og:image", "2027 Freelancer Tax Calculator" in (page.locator('meta[property="og:title"]').get_attribute("content") or "")
                  and "og-cover.png" in (page.locator('meta[property="og:image"]').get_attribute("content") or ""))
            ld = page.locator('script[type="application/ld+json"]').inner_text()
            ldj = json.loads(ld)
            types = [n.get("@type") for n in ldj.get("@graph", [])]
            check("JSON-LD WebApplication + FAQPage", "WebApplication" in types and "FAQPage" in types, types)

            # default calculator state (60,000 gross / 5,000 expenses / 5% state / single)
            check("default total tax $14,406.97", text_of(page, "#totalTax") == "$14,406.97", text_of(page, "#totalTax"))
            check("default effective rate pill", text_of(page, "#ratePill") == "24.0% effective rate", text_of(page, "#ratePill"))
            check("default monthly set-aside $1,200.58", text_of(page, "#monthlySetAside") == "$1,200.58", text_of(page, "#monthlySetAside"))
            check("default per paycheck $554.11", text_of(page, "#perPaycheck") == "$554.11", text_of(page, "#perPaycheck"))
            check("default take-home $40,593.03", text_of(page, "#takeHome") == "$40,593.03", text_of(page, "#takeHome"))
            check("breakdown SE tax $7,771.25", text_of(page, "#bdSE") == "$7,771.25", text_of(page, "#bdSE"))
            check("breakdown federal $3,885.72", text_of(page, "#bdFederal") == "$3,885.72", text_of(page, "#bdFederal"))
            check("breakdown state $2,750.00", text_of(page, "#bdState") == "$2,750.00", text_of(page, "#bdState"))
            check("breakdown standard deduction −$16,600.00", text_of(page, "#bdStd") == "\u2212$16,600.00", text_of(page, "#bdStd"))
            check("quarterly Q1 $3,601.74", text_of(page, "#qAmt0") == "$3,601.74", text_of(page, "#qAmt0"))
            check("quarterly Q4 $3,601.75", text_of(page, "#qAmt3") == "$3,601.75", text_of(page, "#qAmt3"))
            check("donut label 24.0%", text_of(page, "#donutLabel") == "24.0%", text_of(page, "#donutLabel"))
            check("cta headline quotes $60,000",
                  text_of(page, "#ctaHeadline") == "Tracking $60,000 in 2027 income? Stop recalculating by hand.",
                  text_of(page, "#ctaHeadline"))

            # CTA links (tax tab)
            check("primary CTA href", page.locator("#ctaPrimary").get_attribute("href") == "https://payhip.com/b/f4bN5")
            check("primary CTA label", text_of(page, "#ctaPrimary") == "Get the 2027 Freelancer Tax & Invoice Tracker — $14.90", text_of(page, "#ctaPrimary"))
            check("bundle CTA href", page.locator("#ctaBundle").get_attribute("href") == "https://payhip.com/b/A7sYV")
            check("bundle CTA label", text_of(page, "#ctaBundle") == "Complete Money OS Bundle — $19.90 (Save $4.90)", text_of(page, "#ctaBundle"))
            check("free CTA href", page.locator("#ctaFree").get_attribute("href") == "https://payhip.com/b/UGOPL")
            check("free CTA label", text_of(page, "#ctaFree") == "Just starting out? Grab the free budget starter ($0+)", text_of(page, "#ctaFree"))
            rels = [page.locator(s).get_attribute("rel") for s in ("#ctaPrimary", "#ctaBundle", "#ctaFree")]
            targets = [page.locator(s).get_attribute("target") for s in ("#ctaPrimary", "#ctaBundle", "#ctaFree")]
            check("CTA links open in new tab safely", all(t == "_blank" for t in targets) and all("noopener" in r for r in rels), (targets, rels))

            page.screenshot(path=str(SHOTS / "desktop.png"))
            page.screenshot(path=str(SHOTS / "desktop_full.png"), full_page=True)

            # live recalculation: single $100k with $10k expenses
            page.fill("#grossInput", "100000")
            page.fill("#expensesInput", "10000")
            check("$100k/$10k total $26,507.27", text_of(page, "#totalTax") == "$26,507.27", text_of(page, "#totalTax"))
            check("$100k/$10k effective 26.5%", text_of(page, "#ratePill") == "26.5% effective rate", text_of(page, "#ratePill"))
            check("$100k/$10k monthly $2,208.94", text_of(page, "#monthlySetAside") == "$2,208.94", text_of(page, "#monthlySetAside"))
            check("$100k/$10k take-home $63,492.73", text_of(page, "#takeHome") == "$63,492.73", text_of(page, "#takeHome"))
            check("cta quotes $100,000", text_of(page, "#ctaHeadline") == "Tracking $100,000 in 2027 income? Stop recalculating by hand.", text_of(page, "#ctaHeadline"))
            page.locator("#grossInput").press("Tab")
            check("blur formats gross with commas", page.locator("#grossInput").input_value() == "100,000", page.locator("#grossInput").input_value())

            # filing status toggle -> MFJ
            page.click('#filingSeg button[data-value="mfj"]')
            check("MFJ $100k/$10k total $22,757.60", text_of(page, "#totalTax") == "$22,757.60", text_of(page, "#totalTax"))
            check("MFJ standard deduction −$33,200.00", text_of(page, "#bdStd") == "\u2212$33,200.00", text_of(page, "#bdStd"))
            page.click('#filingSeg button[data-value="single"]')
            check("back to single $26,507.27", text_of(page, "#totalTax") == "$26,507.27", text_of(page, "#totalTax"))

            # custom set-aside override
            page.fill("#customInput", "30")
            check("custom 30% monthly $2,500.00", text_of(page, "#monthlySetAside") == "$2,500.00", text_of(page, "#monthlySetAside"))
            check("custom note mentions 30%", "custom 30%" in text_of(page, "#setAsideNote"), text_of(page, "#setAsideNote"))
            page.fill("#customInput", "")
            check("clearing custom restores $2,208.94", text_of(page, "#monthlySetAside") == "$2,208.94", text_of(page, "#monthlySetAside"))

            # monthly period: $8,000/mo, no expenses -> $28,881.78
            page.fill("#grossInput", "8000")
            page.fill("#expensesInput", "0")
            page.click('#periodSeg button[data-value="monthly"]')
            check("monthly $8,000 -> total $28,881.78", text_of(page, "#totalTax") == "$28,881.78", text_of(page, "#totalTax"))
            check("monthly $8,000 -> annual gross $96,000.00", text_of(page, "#bdGross") == "$96,000.00", text_of(page, "#bdGross"))
            page.click('#periodSeg button[data-value="annual"]')

            # high earner: SS wage base cap + additional Medicare
            page.fill("#grossInput", "250000")
            page.fill("#expensesInput", "0")
            check("$250k single total $88,812.97", text_of(page, "#totalTax") == "$88,812.97", text_of(page, "#totalTax"))
            check("SS cap note visible", page.locator("#ssCapNote").is_visible())
            check("additional Medicare row visible", page.locator("#rowAddlMedicare").is_visible())
            check("additional Medicare $277.88", text_of(page, "#bdAddlMedicare") == "$277.88", text_of(page, "#bdAddlMedicare"))

            # loss case
            page.fill("#expensesInput", "300000")
            check("loss -> total $0.00", text_of(page, "#totalTax") == "$0.00", text_of(page, "#totalTax"))
            check("loss note visible", page.locator("#lossNote").is_visible())
            check("loss -> take-home $0.00", text_of(page, "#takeHome") == "$0.00", text_of(page, "#takeHome"))

            # reset to default demo numbers and download .ics
            page.fill("#expensesInput", "5000")
            page.fill("#grossInput", "60000")
            page.locator("#grossInput").press("Tab")
            check("reset default total $14,406.97", text_of(page, "#totalTax") == "$14,406.97", text_of(page, "#totalTax"))

            with page.expect_download(timeout=8000) as dl_info:
                page.click("#icsBtn")
            download = dl_info.value
            check("ics suggested filename", download.suggested_filename == "2027-estimated-tax-deadlines.ics", download.suggested_filename)
            ics_path = ROOT / "tests" / "last_download.ics"
            download.save_as(str(ics_path))
            raw = ics_path.read_bytes()
            ics = raw.decode("utf-8")
            check("ics CRLF line endings", b"\r\n" in raw and b"\n\n" not in raw.replace(b"\r\n", b"\n"))
            check("ics 4 VEVENT blocks", ics.count("BEGIN:VEVENT") == 4 and ics.count("END:VEVENT") == 4, ics.count("BEGIN:VEVENT"))
            check("ics 2027 dates", all(d in ics for d in ("DTSTART;VALUE=DATE:20270415", "DTSTART;VALUE=DATE:20270615", "DTSTART;VALUE=DATE:20270915", "DTSTART;VALUE=DATE:20280118")))
            check("ics 4 alarms", ics.count("TRIGGER:-P7D") == 4, ics.count("TRIGGER:-P7D"))
            unfolded = ics.replace("\r\n ", "")
            check("ics carries quarter amount from current calc", "$3\\,601.74 of $14\\,406.97" in unfolded, unfolded[:200])
            check("ics Q4 carries last quarter", "$3\\,601.75" in unfolded)
            check("ics lines <= 75 octets", all(len(line.encode("utf-8")) <= 75 for line in ics.split("\r\n")))
            check("download feedback shown", "2027-estimated-tax-deadlines.ics" in text_of(page, "#icsBtn"), text_of(page, "#icsBtn"))

            # ---- tab 2: invoice fees ----
            page.click("#tab-fees")
            check("fee panel visible after tab switch", page.locator("#panel-fees").is_visible() and not page.locator("#panel-tax").is_visible())
            check("hash updates to #fees", page.evaluate("location.hash") == "#fees", page.evaluate("location.hash"))
            page.wait_for_timeout(100)
            page.screenshot(path=str(SHOTS / "fees_tab.png"))
            page.screenshot(path=str(SHOTS / "fees_tab_full.png"), full_page=True)

            check("fee default best net $1,000.00", text_of(page, "#feeBig") == "$1,000.00", text_of(page, "#feeBig"))
            check("fee default best = Wise bank transfer", text_of(page, "#feeBestName") == "Wise · Bank / Wise transfer", text_of(page, "#feeBestName"))
            check("fee table has 5 rows", page.locator("#feeRows .fee-row").count() == 5, page.locator("#feeRows .fee-row").count())
            expected_rows = {
                "paypal-invoice": ("$35.39", "$964.61"),
                "stripe-card": ("$29.30", "$970.70"),
                "stripe-ach": ("$5.00", "$995.00"),
                "wise-card": ("$29.30", "$970.70"),
                "wise-bank": ("$0.00", "$1,000.00"),
            }
            for pid, (fee, net) in expected_rows.items():
                got_fee = text_of(page, f'.fee-row[data-provider="{pid}"] .fee-num:not(.fee-net) .m-val')
                got_net = text_of(page, f'.fee-row[data-provider="{pid}"] .fee-net .m-val')
                check(f"domestic absorb {pid} fee {fee} / net {net}", got_fee == fee and got_net == net, (got_fee, got_net))
            check("fee note swing $35.39", text_of(page, "#feeNote") == "Fee $0.00 — $35.39 more in your pocket than PayPal Invoice / Checkout on the same invoice.", text_of(page, "#feeNote"))
            check("best badge on wise-bank", page.locator('.fee-row[data-provider="wise-bank"]').get_attribute("class").find("is-best") != -1)
            check("fee CTA links", page.locator("#feeCtaPrimary").get_attribute("href") == "https://payhip.com/b/f4bN5"
                  and page.locator("#feeCtaBundle").get_attribute("href") == "https://payhip.com/b/A7sYV"
                  and page.locator("#feeCtaFree").get_attribute("href") == "https://payhip.com/b/UGOPL")
            check("fee CTA headline quotes invoice", text_of(page, "#feeCtaHeadline") == "Invoicing $1,000 at a time? Track the fee math on every one.", text_of(page, "#feeCtaHeadline"))

            # international
            page.click('#paymentSeg button[data-value="international"]')
            check("intl ACH marked unavailable", "unavailable" in page.locator('.fee-row[data-provider="stripe-ach"]').get_attribute("class")
                  and text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-net .m-val') == "Not available",
                  text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-net .m-val'))
            check("intl best net $993.89", text_of(page, "#feeBig") == "$993.89", text_of(page, "#feeBig"))
            check("intl paypal net $949.61", text_of(page, '.fee-row[data-provider="paypal-invoice"] .fee-net .m-val') == "$949.61")
            check("intl stripe card net $955.70", text_of(page, '.fee-row[data-provider="stripe-card"] .fee-net .m-val') == "$955.70")
            check("intl wise card net $957.70", text_of(page, '.fee-row[data-provider="wise-card"] .fee-net .m-val') == "$957.70")
            check("intl note swing $44.28", text_of(page, "#feeNote") == "Fee $6.11 — $44.28 more in your pocket than PayPal Invoice / Checkout on the same invoice.", text_of(page, "#feeNote"))

            # gross-up (pass fee to client)
            page.click('#feeModeSeg button[data-value="grossup"]')
            check("grossup intl best invoice $1,006.11", text_of(page, "#feeBig") == "$1,006.11", text_of(page, "#feeBig"))
            check("grossup table header updates", "invoice this" in text_of(page, "#feeHead").lower(), text_of(page, "#feeHead"))
            grossup_expected = {"paypal-invoice": "$1,053.04", "stripe-card": "$1,046.34", "wise-card": "$1,044.16", "wise-bank": "$1,006.11"}
            for pid, inv in grossup_expected.items():
                got = text_of(page, f'.fee-row[data-provider="{pid}"] .fee-net .m-val')
                check(f"grossup intl {pid} invoice {inv}", got == inv, got)
            check("grossup note $46.93", text_of(page, "#feeNote") == "Add $6.11 to the invoice — $46.93 less than PayPal Invoice / Checkout ($1,053.04).", text_of(page, "#feeNote"))

            # domestic gross-up (stripe ACH cap)
            page.click('#paymentSeg button[data-value="domestic"]')
            check("grossup domestic best invoice $1,000.00", text_of(page, "#feeBig") == "$1,000.00", text_of(page, "#feeBig"))
            check("grossup domestic ACH $1,005.00", text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-net .m-val') == "$1,005.00", text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-net .m-val'))
            check("grossup domestic paypal $1,036.67", text_of(page, '.fee-row[data-provider="paypal-invoice"] .fee-net .m-val') == "$1,036.67", text_of(page, '.fee-row[data-provider="paypal-invoice"] .fee-net .m-val'))
            check("grossup domestic note $36.67", text_of(page, "#feeNote") == "Add $0.00 to the invoice — $36.67 less than PayPal Invoice / Checkout ($1,036.67).", text_of(page, "#feeNote"))

            # ACH cap: $500 invoice -> $4.00 fee
            page.click('#feeModeSeg button[data-value="absorb"]')
            page.fill("#invoiceInput", "500")
            check("domestic $500 ACH fee $4.00", text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-num:not(.fee-net) .m-val') == "$4.00", text_of(page, '.fee-row[data-provider="stripe-ach"] .fee-num:not(.fee-net) .m-val'))
            check("domestic $500 paypal net $482.06", text_of(page, '.fee-row[data-provider="paypal-invoice"] .fee-net .m-val') == "$482.06", text_of(page, '.fee-row[data-provider="paypal-invoice"] .fee-net .m-val'))

            # internal consistency: displayed total equals engine result for current inputs
            consistency = page.evaluate("""() => {
                const t = window.__freelanceTaxTool;
                return { taxOk: t.tax.totalTax === 14406.97, feesRows: t.fees.rows.length, icsLen: (t.lastICS || '').length };
            }""")
            check("engine state exposed for tests", consistency["taxOk"] and consistency["feesRows"] == 5 and consistency["icsLen"] > 500, consistency)

            check("desktop console errors = 0", len(errors) == 0, errors)
            check("desktop no failed http responses", len(bad_responses) == 0, bad_responses)
            check("no external network requests (self-contained page)", len(external) == 0, external)
            ctx.close()

            # ---------------- MOBILE ----------------
            print("\n[mobile 390x844]")
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            mpage = mctx.new_page()
            merrors, mbad, mext = [], [], []
            attach(mpage, merrors, mbad, mext)
            mpage.goto(BASE, wait_until="load")
            mpage.wait_for_timeout(150)

            overflow = mpage.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("mobile no horizontal overflow (tax tab)", overflow <= 0, overflow)
            check("mobile total tax visible", text_of(mpage, "#totalTax") == "$14,406.97", text_of(mpage, "#totalTax"))
            mpage.screenshot(path=str(SHOTS / "mobile.png"))
            mpage.screenshot(path=str(SHOTS / "mobile_full.png"), full_page=True)

            # tap through on mobile: fees tab
            mpage.tap("#tab-fees")
            mpage.wait_for_timeout(150)
            check("mobile fee panel visible", mpage.locator("#panel-fees").is_visible())
            overflow2 = mpage.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("mobile no horizontal overflow (fees tab)", overflow2 <= 0, overflow2)
            check("mobile fee best $1,000.00", text_of(mpage, "#feeBig") == "$1,000.00", text_of(mpage, "#feeBig"))
            mpage.screenshot(path=str(SHOTS / "mobile_fees.png"))

            # mobile live edit
            mpage.fill("#invoiceInput", "2000")
            check("mobile $2,000 stripe card net $1,941.70",
                  text_of(mpage, '.fee-row[data-provider="stripe-card"] .fee-net .m-val') == "$1,941.70",
                  text_of(mpage, '.fee-row[data-provider="stripe-card"] .fee-net .m-val'))
            # mobile tax tab edit
            mpage.tap("#tab-tax")
            mpage.wait_for_timeout(100)
            mpage.fill("#grossInput", "100000")
            mpage.fill("#expensesInput", "10000")
            check("mobile $100k/$10k total $26,507.27", text_of(mpage, "#totalTax") == "$26,507.27", text_of(mpage, "#totalTax"))
            overflow3 = mpage.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            check("mobile no overflow after edits", overflow3 <= 0, overflow3)

            check("mobile console errors = 0", len(merrors) == 0, merrors)
            check("mobile no failed http responses", len(mbad) == 0, mbad)
            check("mobile no external requests", len(mext) == 0, mext)
            mctx.close()

            # ---------------- deep link #fees ----------------
            dctx = browser.new_context(viewport={"width": 1280, "height": 900})
            dpage = dctx.new_page()
            dpage.goto(BASE + "#fees", wait_until="load")
            check("deep link #fees opens the fee tab", dpage.locator("#panel-fees").is_visible() and not dpage.locator("#panel-tax").is_visible())
            dctx.close()

            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=3)
        except Exception:
            server.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = len(results) - passed
    report = {"passed": passed, "failed": failed, "total": len(results), "results": results}
    (ROOT / "tests" / "e2e_report.json").write_text(json.dumps(report, indent=2))
    print(f"\n{passed} passed, {failed} failed — report: tests/e2e_report.json")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
