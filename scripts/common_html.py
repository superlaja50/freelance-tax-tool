#!/usr/bin/env python3
"""Shared HTML fragments for the generated pages (tools/*.html and states/*.html).

Every page is self-contained: system fonts only, no analytics, no external requests at load.
"""
import html
import json

SITE = "https://superlaja50.github.io/freelance-tax-tool"


def esc(s):
    return html.escape(str(s), quote=True)


def head(title, desc, path, jsonld, prefix, og_title=None, og_desc=None, noindex=False):
    """path: path from the site root, e.g. 'tools/1099-vs-w2.html' or '' for the home page."""
    url = SITE + "/" + path
    og_title = og_title or title
    og_desc = og_desc or desc
    ld = json.dumps(jsonld, ensure_ascii=False, separators=(",", ":"))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{'noindex,follow' if noindex else 'index,follow'}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Newwave Pick">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(og_desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og-cover.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(og_desc)}">
<meta name="twitter:image" content="{SITE}/assets/og-cover.png">
<meta name="theme-color" content="#16423C">
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{prefix}assets/style.css">
<script type="application/ld+json">{ld}</script>
</head>
"""


def header(prefix):
    return f"""<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{prefix}index.html" aria-label="Newwave Pick free tools">
      <span class="brand-mark" aria-hidden="true">NW</span>
      <span class="brand-text"><strong>Newwave Pick</strong><em>Free money tools · Seoul</em></span>
    </a>
    <nav class="site-nav" aria-label="Site">
      <a class="nav-opt" href="{prefix}index.html#tool">Calculator</a>
      <a href="{prefix}tools/index.html">Free tools</a>
      <a class="nav-opt" href="{prefix}index.html#states">States</a>
      <a href="https://payhip.com/newwavepick" target="_blank" rel="noopener">Templates <span aria-hidden="true">↗</span></a>
    </nav>
  </div>
</header>
"""


def breadcrumb(items):
    """items: list of (label, href or None)."""
    lis = []
    for i, (label, href) in enumerate(items):
        if href:
            lis.append(f'<li><a href="{href}">{esc(label)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{esc(label)}</li>')
    return ('<nav class="breadcrumb wrap" aria-label="Breadcrumb"><ol>' + "".join(lis) + "</ol></nav>\n")


PASS_CHECKOUT_URL = "https://payhip.com/b/z98Dc"

# Public Supabase project values only — safe to ship in the browser. The anon/publishable key can
# INSERT one email into public.tax_tool_leads (row level security) and can never read the table.
SUPABASE_URL = "https://jlppjolcwvpmwcygbvoh.supabase.co"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_B50ozibgHYkZtTrzGnCK_g_9mI6vlVI"
LEAD_MAGNET = "2027-1099-quick-checklist"


def lead_form(prefix, source_page):
    """Email capture card: free 1-page 2027 1099 quarterly deadline checklist -> $19 Pass upsell.

    The form posts straight to Supabase REST (assets/lead-form.js) with the publishable key;
    no request is made until the visitor submits.
    """
    return f"""<aside class="card lead-card" data-lead-form data-lead-source="{esc(source_page)}" aria-labelledby="leadTitle">
  <div class="lead-copy">
    <p class="cta-kicker">Free &middot; 1-page checklist &middot; no card required</p>
    <h2 class="cta-title" id="leadTitle">Free 2027 1099 Quarterly Deadline Checklist</h2>
    <p class="lead-lede">The four 2027 estimated tax dates, the receipts to keep, and the Schedule C checkpoints that cost freelancers the most money &mdash; one printable page.</p>
  </div>
  <form class="lead-form" novalidate>
    <label class="lead-label" for="leadEmail">Email address</label>
    <div class="lead-row">
      <input class="lead-input" id="leadEmail" name="email" type="email" inputmode="email" autocomplete="email" placeholder="you@example.com" maxlength="254" required aria-describedby="leadConsent">
      <button class="btn btn-primary lead-submit" type="submit">Send Free Checklist</button>
    </div>
    <input class="lead-hp" type="text" name="company_website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <p class="lead-consent" id="leadConsent">By submitting you agree to receive the checklist and occasional 2027 tax-deadline emails from Newwave Pick. No spam, and you can ask us to delete your email at any time. <a href="{prefix}privacy.html">Privacy Policy</a>.</p>
    <p class="lead-error" role="alert" hidden></p>
  </form>
  <div class="lead-success" hidden>
    <p class="lead-success-title">Done &mdash; your free checklist is ready.</p>
    <p class="lead-success-note" data-lead-note></p>
    <div class="cta-actions">
      <a class="btn btn-primary" data-lead-checklist href="{prefix}checklist-free.html">Open the free 2027 1099 Checklist &rarr;</a>
      <a class="btn btn-accent" data-pro-checkout="live" data-lead-upsell href="{PASS_CHECKOUT_URL}" target="_blank" rel="noopener">Upgrade to the Full 2027 Tax Season Pass &mdash; $19 <span aria-hidden="true">↗</span></a>
    </div>
    <p class="hint">The free page is the quick version. The $19 Pass adds the Excel tax &amp; invoice tracker, the printable Tax Reserve Report, the full 1099-NEC / W-9 / Schedule C year-end checklist and all four 2027 deadlines in your calendar (.ics) &mdash; one-time payment, 30-day refund.</p>
  </div>
</aside>
"""


def pass_cta(prefix):
    """Live 2027 Tax Season Pass card: $19 one-time checkout on Payhip (b/z98Dc)."""
    return f"""<aside class="card pass-card pass-compact" data-pro-checkout="live" aria-label="2027 Tax Season Pass">
  <p class="cta-kicker">2027 Tax Season Pass · $19 one-time · instant download</p>
  <h2 class="cta-title">You&rsquo;ve got your number. Keep the plan.</h2>
  <p class="cta-copy">The <strong>2027 Tax Season Pass ($19)</strong> adds the Excel tax &amp; invoice tracker, a printable Tax Reserve Report for your bookkeeper, the 1099 OS year-end checklist (1099-NEC, W-9, Schedule C, safe harbor) and all four 2027 quarterly deadlines in your calendar &mdash; one payment, no subscription, 30-day refund.</p>
  <div class="cta-actions">
    <a class="btn btn-accent" data-pro-checkout="live" href="{PASS_CHECKOUT_URL}" target="_blank" rel="noopener">Get the 2027 Tax Season Pass &mdash; $19 <span aria-hidden="true">↗</span></a>
    <a class="btn btn-outline" href="{prefix}index.html#pass">See what&rsquo;s in the Pass</a>
    <a class="cta-quiet" href="https://payhip.com/b/f4bN5" target="_blank" rel="noopener">Just the tracker: 2027 Freelancer Tax &amp; Invoice Tracker &mdash; $14.90</a>
  </div>
</aside>
"""


def faq_section(items, title="Frequently asked questions", kicker="Quick answers"):
    det = []
    for i, (q, a) in enumerate(items):
        det.append(f'<details{" open" if i == 0 else ""}><summary>{esc(q)}</summary><p>{a}</p></details>')
    return f"""<section class="faq wrap" aria-labelledby="faq-title">
  <p class="kicker">{esc(kicker)}</p>
  <h2 class="section-title" id="faq-title">{esc(title)}</h2>
  <div class="faq-list">
    {' '.join(det)}
  </div>
</section>
"""


def faq_ld(items, url):
    return {
        "@type": "FAQPage",
        "@id": url + "#faq",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a.replace("<strong>", "").replace("</strong>", "").replace("&rsquo;", "'").replace("&mdash;", "—").replace("&amp;", "&")}}
            for q, a in items
        ],
    }


def app_ld(name, url, description, features):
    return {
        "@type": "SoftwareApplication",
        "@id": url + "#app",
        "name": name,
        "url": url,
        "description": description,
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Any modern browser",
        "browserRequirements": "Requires JavaScript. Works offline once loaded.",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": "Newwave Pick", "url": "https://payhip.com/newwavepick"},
        "featureList": features,
    }


def link_ld(url, name, description):
    return {"@type": "WebApplication", "@id": url + "#app", "name": name, "url": url,
            "description": description, "applicationCategory": "FinanceApplication",
            "operatingSystem": "Any modern browser", "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}


def source_section(items, disclaimer):
    lis = "\n".join(
        f'      <li><a href="{href}" target="_blank" rel="noopener">{esc(label)}</a> <span class="soft">{esc(note)}</span></li>'
        for label, href, note in items
    )
    return f"""<section class="sources wrap" aria-labelledby="sources-title">
  <p class="kicker">Receipts</p>
  <h2 class="section-title" id="sources-title">Sources &amp; last checked</h2>
  <ul class="source-list">
{lis}
  </ul>
  <p class="disclaimer">{disclaimer}</p>
</section>
"""


def related_tools(prefix, current):
    tools = [
        ("1099-vs-w2", "1099 vs W-2 calculator", "Compare take-home on the same gross, and the salary each side has to match."),
        ("s-corp-salary", "S-corp salary calculator", "Payroll tax on a reasonable salary vs 15.3% self-employment tax on all profit."),
        ("late-fee-gross-up", "Late fee &amp; gross-up", "Add a late fee and pass the PayPal, Stripe, Wise, Upwork or Fiverr fee to the client."),
        ("safe-harbor", "Quarterly safe harbor + .ics", "Pay the smallest amount that avoids the 2027 underpayment penalty."),
    ]
    cards = []
    for slug, name, desc in tools:
        if slug == current:
            continue
        cards.append(f'      <a class="hub-card hub-card-sm" href="{prefix}tools/{slug}.html"><strong>{name}</strong><span>{desc}</span></a>')
    return f"""<section class="hub wrap" aria-labelledby="related-title">
  <p class="kicker">Keep going</p>
  <h2 class="section-title" id="related-title">Related free calculators</h2>
  <div class="hub-grid hub-grid-3">
{chr(10).join(cards)}
      <a class="hub-card hub-card-sm" href="{prefix}index.html#tool"><strong>2027 tax reserve calculator</strong><span>Federal + state tax, the 15.3% SE tax, monthly set-aside and the four quarterly dates.</span></a>
      <a class="hub-card hub-card-sm" href="{prefix}index.html#states"><strong>All 51 state guides</strong><span>Pre-filled 1099 calculator for every state and DC.</span></a>
  </div>
</section>
"""


def footer(prefix, note="Built for US freelancers and solo businesses. The calculators run in your browser — no account needed. Email is only collected through the optional free-checklist form."):
    return f"""<footer class="site-footer">
  <div class="wrap footer-inner">
    <div class="brand brand-footer">
      <span class="brand-mark" aria-hidden="true">NW</span>
      <span class="brand-text"><strong>Newwave Pick</strong><em>Free money tools · Seoul</em></span>
    </div>
    <p class="footer-note">{note} <a href="{prefix}tools/index.html">Free tools</a> · <a href="{prefix}index.html#states">State guides</a> · <a href="{prefix}privacy.html">Privacy</a> · <a href="https://payhip.com/newwavepick" target="_blank" rel="noopener">Templates</a></p>
  </div>
</footer>
"""
