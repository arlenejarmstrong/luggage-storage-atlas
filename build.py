#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Luggage Storage Atlas - zero-dependency static site generator.

Usage:
    python3 build.py          # reads ./data.csv, writes ./dist/
    python3 build.py --ping   # submits every URL to IndexNow (run AFTER deploying to Netlify)

Python standard library only.
"""
import csv
import os
import json
import random
import datetime
import urllib.request
import sys

# --------------------------------------------------------------------------
# HARDCODED EMPIRE CONSTANTS (never configurable)
# --------------------------------------------------------------------------
SITE_URL = "https://luggage-storage-atlas.netlify.app"
INDEXNOW_KEY = "8e3ce05883da491994ee94584ac8fb3a"
SITE_NAME = "Luggage Storage Atlas"

HOST = SITE_URL.split("//", 1)[1]
PRICE_VALID_UNTIL = "2026-12-31"

# Internal tuning (safe to ignore)
HUB_PAGE_SIZE = 250        # links per hub page (paginated so every page is reachable)
SITEMAP_CHUNK = 1000       # max URLs per sitemap file
INDEXNOW_BATCH = 1000      # max URLs per IndexNow POST
OVERSIZE_MULT = 1.25       # estimate shown for the "Oversized Backpack" toggle
MAX_BAGS = 8
TOP_HOME = 90
TOP_AI = 500
RELATED_LINKS = 10

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data.csv")
DIST = os.path.join(BASE_DIR, "dist")

NOW = datetime.datetime.now(datetime.timezone.utc)
TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_LONG = TODAY.strftime("%A, %B %d, %Y").replace(" 0", " ")

COLUMNS = [
    "slug", "title", "h1_heading", "meta_description", "category", "sub_category",
    "hub_landmark_name", "hub_type", "city_name", "country_name", "continent_region",
    "local_currency", "bag_duration_label", "bag_count", "storage_hours",
    "traveler_scenario", "station_locker_price", "standard_partner_price",
    "partner_discounted_price", "savings_amount", "savings_percent", "cost_per_bag_day",
    "insurance_protection_limit", "size_weight_limit", "walking_distance_mins",
    "operating_hours_24_7", "qr_dropoff_seconds", "free_cancellation_policy",
    "top_storage_partner", "rating", "review_count", "daily_check_count",
    "unique_data_insight", "faq_q1", "faq_a1", "faq_q2", "faq_a2", "faq_q3", "faq_a3",
    "faq_q4", "faq_a4", "affiliate_deep_link",
]

RESERVED = {"index", "about", "methodology", "privacy", "contact", "ai-index", "404",
            "sitemap-index", "sitemap_index", "robots", "llms"}

# --------------------------------------------------------------------------
# Inline CSS (kept under 6 KB) and JS
# --------------------------------------------------------------------------
CSS = (
    "*{box-sizing:border-box;margin:0}"
    "body{font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0f172a;background:#f8fafc}"
    "a{color:#1d4ed8}.w{max-width:980px;margin:0 auto;padding:0 14px}"
    ".nav{background:#0f172a;padding:11px 0}.nav a{color:#fff;font-weight:800;text-decoration:none}"
    ".live{background:#052e16;color:#bbf7d0;font-size:14px;font-weight:600;padding:8px 0;text-align:center}"
    ".dot{display:inline-block;animation:p 1.5s infinite}@keyframes p{50%{opacity:.3;transform:scale(1.3)}}"
    "h1{font-size:clamp(1.45rem,5vw,2.2rem);line-height:1.2;margin:10px 0}"
    "h2{font-size:1.25rem;margin:24px 0 10px}.card h2{margin-top:0}"
    ".cr{font-size:13px;color:#475569;margin-top:12px}"
    ".tick{background:#fff7ed;border:1px solid #fdba74;color:#9a3412;border-radius:8px;padding:8px 12px;font-weight:700;margin:10px 0}"
    ".card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:16px;margin:12px 0;box-shadow:0 1px 3px #0001}"
    ".g{display:grid;gap:14px}"
    ".seg{display:flex;gap:8px;margin:6px 0}"
    ".seg button{flex:1;padding:10px;border:2px solid #cbd5e1;background:#fff;border-radius:8px;font:inherit;font-weight:700;cursor:pointer}"
    ".seg button[aria-pressed=true]{border-color:#ea580c;background:#fff7ed;color:#9a3412}"
    "label{display:block;font-weight:700;font-size:14px;margin-top:10px}"
    "input,textarea{width:100%;padding:10px;border:2px solid #cbd5e1;border-radius:8px;font:inherit;margin-top:4px}"
    "input[type=range]{padding:0;accent-color:#ea580c}"
    ".tot,.pr{font-size:2.2rem;font-weight:900;color:#15803d;line-height:1.2}.sv{color:#b91c1c;font-weight:700}"
    "s{color:#64748b}"
    ".bd{display:inline-block;background:#dcfce7;color:#14532d;border-radius:99px;padding:5px 12px;font-weight:800;font-size:14px;margin:8px 0 12px}"
    ".cta{display:block;text-align:center;background:#ea580c;color:#fff!important;font:inherit;font-weight:800;font-size:1.1rem;padding:15px;border-radius:10px;text-decoration:none;border:0;width:100%;cursor:pointer;animation:b 1.8s infinite}"
    "@keyframes b{0%{box-shadow:0 0 0 0 #ea580c99}70%{box-shadow:0 0 0 14px #ea580c00}100%{box-shadow:0 0 0 0 #ea580c00}}"
    "table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e2e8f0}"
    "th,td{text-align:left;padding:9px 10px;border-bottom:1px solid #e2e8f0;font-size:15px}th{width:42%;background:#f1f5f9}"
    "details{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:10px 14px;margin:8px 0}"
    "summary{font-weight:700;cursor:pointer}details p{margin-top:8px}"
    ".ln{display:grid;gap:8px;padding:0;list-style:none}"
    ".ln a,#r a{display:block;padding:10px 12px;background:#fff;border:1px solid #e2e8f0;border-radius:8px;text-decoration:none}"
    ".ln small,.hubs span{color:#475569;font-size:13px;font-weight:400}"
    ".hubs{display:grid;gap:10px;grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}"
    ".hubs a{display:block;background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:14px;text-decoration:none;font-weight:700}"
    ".hubs span{display:block}"
    ".pg a,.pg b{display:inline-block;padding:6px 11px;margin:2px;border:1px solid #cbd5e1;border-radius:6px;text-decoration:none;background:#fff}"
    "footer{background:#0f172a;color:#cbd5e1;margin-top:34px;padding:22px 0;font-size:14px}footer p{margin:6px 0}footer a{color:#93c5fd}"
    ".sb{display:none}"
    ".pop{display:none;position:fixed;inset:0;background:#000a;z-index:99;align-items:center;justify-content:center;padding:16px}"
    ".pop.on{display:flex}.pop div{background:#fff;border-radius:14px;padding:22px;max-width:420px;text-align:center}"
    ".pop h2{margin-top:0}.pop button{margin-top:12px;background:none;border:0;color:#475569;text-decoration:underline;cursor:pointer;font:inherit}"
    "@media(min-width:760px){.g,.ln{grid-template-columns:1fr 1fr}}"
    "@media(max-width:759px){body{padding-bottom:78px}"
    ".sb{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:50;background:#fff;border-top:2px solid #ea580c;"
    "padding:8px 12px calc(8px + env(safe-area-inset-bottom));gap:10px;align-items:center}"
    ".sb b{flex:1;font-size:15px;line-height:1.25}.sb .cta{width:auto;padding:12px 16px;font-size:1rem;animation:none}}"
    "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
)

LIVE_JS = (
    "(function(){var t=new Date(),a=document.getElementById('lv'),b=document.getElementById('ly');"
    "if(a)a.textContent=t.toLocaleDateString('en-US',{weekday:'long',year:'numeric',month:'long',day:'numeric'});"
    "if(b)b.textContent=t.getFullYear()})();"
)

LANDING_JS = r"""
(function(){
var d=document,$=function(i){return d.getElementById(i)},c=$('calc'),P=+c.dataset.p,S=+c.dataset.s,O=+c.dataset.o,M=1,s=$('n'),dt=$('dt'),t=new Date();
function f(x){return '$'+x.toFixed(2)}
function u(){var n=+s.value,v=(S-P)*n*M;
$('nb').textContent=n+(n>1?' bags':' bag');
$('tot').textContent=f(P*n*M);
$('sv').textContent=v>0?'You save '+f(v)+' vs station lockers ('+f(S*n*M)+')':'Station locker estimate: '+f(S*n*M);
$('mn').textContent=M>1?'Oversized items are estimated at +'+Math.round((M-1)*100)+'%; final price is confirmed at checkout.':''}
var bs=d.querySelectorAll('#seg button');
[].forEach.call(bs,function(b){b.onclick=function(){M=b.dataset.m==='o'?O:1;
[].forEach.call(bs,function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});u()}});
s.oninput=u;u();
var z=t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2);
dt.value=z;dt.min=z;
var p=$('pop'),k=0;
function sh(){if(k)return;k=1;try{if(sessionStorage.getItem('x'))return;sessionStorage.setItem('x','1')}catch(e){}p.classList.add('on')}
function cl(){p.classList.remove('on')}
d.addEventListener('mouseout',function(e){if(e.clientY<=0&&!e.relatedTarget)sh()});
if(window.matchMedia&&matchMedia('(pointer:coarse)').matches)setTimeout(sh,60000);
$('px').onclick=cl;p.onclick=function(e){if(e.target===p)cl()};
d.addEventListener('keydown',function(e){if(e.key==='Escape')cl()});
})();
"""

SEARCH_JS = r"""
(function(){
var d=document,q=d.getElementById('q'),r=d.getElementById('r'),D=null,L=0;
function ld(){if(D||L)return;L=1;
fetch('/search-index.json').then(function(x){return x.json()}).then(function(j){
D=j.map(function(e){return[e[0],e[1],e[1].toLowerCase()]});go()}).catch(function(){L=0})}
function go(){var v=q.value.trim().toLowerCase();r.textContent='';if(v.length<2)return;
if(!D){ld();return}
var w=v.split(/\s+/),n=0;
for(var i=0;i<D.length&&n<25;i++){var ok=1;
for(var k=0;k<w.length;k++){if(D[i][2].indexOf(w[k])<0){ok=0;break}}
if(ok){var a=d.createElement('a');a.href='/'+D[i][0]+'.html';a.textContent=D[i][1];r.appendChild(a);n++}}
if(!n)r.textContent='No matches yet - try a city, station or landmark name.'}
q.oninput=go;q.onfocus=ld;
})();
"""

# --------------------------------------------------------------------------
# Small helpers (no external modules)
# --------------------------------------------------------------------------

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def g(row, key):
    v = row.get(key)
    return v.strip() if isinstance(v, str) else ""


def num(v):
    if v is None:
        return None
    s = "".join(c for c in str(v) if c.isdigit() or c in ".-")
    if not s or s in (".", "-", "-."):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def to_int(v, default=0):
    n = num(v)
    return int(n) if n is not None else default


def usd(v):
    n = num(v)
    if n is None:
        return str(v).strip() if v else "-"
    return "$%.2f" % n


def limit_txt(v):
    v = (v or "").strip()
    if not v or "$" in v:
        return v
    n = num(v)
    return "${:,.0f}".format(n) if n is not None else v


def pct_txt(v):
    v = (v or "").strip()
    n = num(v)
    if n is None:
        return v
    return ("%g" % n) + "%"


def fmt_n(v):
    return "{:,}".format(to_int(v))


def slugify(s):
    s = str(s).strip().lower()
    if s.endswith(".html"):
        s = s[:-5]
    out, prev = [], True
    for ch in s:
        if ("a" <= ch <= "z") or ("0" <= ch <= "9"):
            out.append(ch)
            prev = False
        elif not prev:
            out.append("-")
            prev = True
    return "".join(out).strip("-")


def fnv(s):
    h = 2166136261
    for b in s.encode("utf-8"):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def safe_link(u):
    u = (u or "").strip()
    return u if u.lower().startswith(("http://", "https://")) else "#"


def write(path, content):
    full = os.path.join(DIST, path.lstrip("/"))
    folder = os.path.dirname(full)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def clean_dist():
    if os.path.isdir(DIST):
        for root, dirs, files in os.walk(DIST, topdown=False):
            for fn in files:
                os.remove(os.path.join(root, fn))
            for dn in dirs:
                os.rmdir(os.path.join(root, dn))
    else:
        os.makedirs(DIST)


# --------------------------------------------------------------------------
# Data loading + planning
# --------------------------------------------------------------------------

def load_rows():
    if not os.path.exists(CSV_PATH):
        sys.exit("ERROR: data.csv not found next to build.py")
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (rd.fieldnames or [])]
        if missing:
            print("WARNING: missing columns (treated as empty): " + ", ".join(missing))
        raw = list(rd)
    rows, seen = [], set()
    for i, rr in enumerate(raw):
        r = {c: g(rr, c) for c in COLUMNS}
        s = (slugify(r["slug"]) or slugify(r["title"])
             or slugify(r["hub_landmark_name"] + " " + r["city_name"]) or "hub-%d" % (i + 1))
        if s.startswith(("category-", "region-")):
            s = "l-" + s
        if s in seen or s in RESERVED:
            s = "%s-%d" % (s, i + 1)
        seen.add(s)
        r["_slug"] = s
        r["_path"] = "/" + s + ".html"
        r["_url"] = SITE_URL + r["_path"]
        r["_cat"] = r["category"] or "Luggage Storage"
        r["_reg"] = r["continent_region"] or "Worldwide"
        r["_cat_slug"] = slugify(r["_cat"]) or "luggage-storage"
        r["_reg_slug"] = slugify(r["_reg"]) or "worldwide"
        rows.append(r)
    if not rows:
        sys.exit("ERROR: data.csv has no rows")
    rows.sort(key=lambda r: (-to_int(r["daily_check_count"]), -to_int(r["review_count"]), r["_slug"]))
    for i, r in enumerate(rows):
        r["_i"] = i
    return rows


def hub_path(prefix, p):
    return "/%s.html" % prefix if p == 1 else "/%s-p%d.html" % (prefix, p)


def make_plan(rows):
    cats, regs = {}, {}
    for r in rows:
        cats.setdefault(r["_cat_slug"], {"label": r["_cat"], "rows": []})["rows"].append(r)
        regs.setdefault(r["_reg_slug"], {"label": r["_reg"], "rows": []})["rows"].append(r)
    hubs = []
    for slug, d in sorted(cats.items(), key=lambda kv: -len(kv[1]["rows"])):
        hubs.append({"kind": "category", "prefix": "category-" + slug, "label": d["label"], "rows": d["rows"]})
    for slug, d in sorted(regs.items(), key=lambda kv: -len(kv[1]["rows"])):
        hubs.append({"kind": "region", "prefix": "region-" + slug, "label": d["label"], "rows": d["rows"]})
    paths = ["/", "/ai-index.html", "/about.html", "/methodology.html", "/privacy.html", "/contact.html"]
    for h in hubs:
        h["pages"] = max(1, (len(h["rows"]) + HUB_PAGE_SIZE - 1) // HUB_PAGE_SIZE)
        for p in range(1, h["pages"] + 1):
            paths.append(hub_path(h["prefix"], p))
    paths.extend(r["_path"] for r in rows)
    return {"hubs": hubs, "paths": paths}


# --------------------------------------------------------------------------
# Shared HTML pieces
# --------------------------------------------------------------------------

def head(title, desc, path, ld, robots="index, follow, max-snippet:-1, max-image-preview:large"):
    url = SITE_URL + path
    t, d = esc(title), esc(desc)
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + t + '</title>'
        '<meta name="description" content="' + d + '">'
        '<meta name="robots" content="' + robots + '">'
        '<meta name="last-modified" content="' + TODAY_ISO + '">'
        '<link rel="canonical" href="' + url + '">'
        '<link rel="icon" href="data:,"><meta name="theme-color" content="#0f172a">'
        '<meta property="og:type" content="website">'
        '<meta property="og:site_name" content="' + esc(SITE_NAME) + '">'
        '<meta property="og:title" content="' + t + '">'
        '<meta property="og:description" content="' + d + '">'
        '<meta property="og:url" content="' + url + '">'
        '<meta name="twitter:card" content="summary">'
        '<meta name="twitter:title" content="' + t + '">'
        '<meta name="twitter:description" content="' + d + '">'
        '<style>' + CSS + '</style>'
        '<script type="application/ld+json">' + jsonld(ld) + '</script>'
        '</head><body>'
    )


def nav():
    return '<div class="nav"><div class="w"><a href="/">&#129523; ' + esc(SITE_NAME) + '</a></div></div>'


def live_bar(ins=""):
    prot = (esc(ins) + " Bag Protection") if ins else "Bag Protection"
    return ('<div class="live"><div class="w"><span class="dot">&#128994;</span> Live <span id="ly">'
            + str(TODAY.year) + '</span> Verified Luggage Spots &amp; ' + prot
            + ' Available: <span id="lv">' + esc(TODAY_LONG) + '</span></div></div>')


STATS = {"n": 0}


def footer():
    return (
        '<footer><div class="w">'
        '<p><b>' + esc(SITE_NAME) + '</b> &mdash; an independent price-comparison guide to luggage storage near '
        'stations and landmarks (' + "{:,}".format(STATS["n"]) + ' locations).</p>'
        '<p>Disclosure: &ldquo;Reserve&rdquo; buttons are affiliate links (rel=&quot;sponsored&quot;). '
        'We may earn a commission at no extra cost to you. Prices are shown in USD and are confirmed by the storage partner at checkout.</p>'
        '<p><a href="/about.html">About</a> &middot; <a href="/methodology.html">Methodology</a> &middot; '
        '<a href="/privacy.html">Privacy</a> &middot; <a href="/contact.html">Contact</a> &middot; '
        '<a href="/ai-index.html">Top 500 locations</a></p>'
        '<p>Last updated <time datetime="' + TODAY_ISO + '">' + esc(TODAY_LONG) + '</time></p>'
        '</div></footer>'
    )


def crumbs_html(items):
    parts = []
    for i, (label, path) in enumerate(items):
        if i == len(items) - 1:
            parts.append("<span>" + esc(label) + "</span>")
        else:
            parts.append('<a href="' + path + '">' + esc(label) + "</a>")
    return '<nav class="cr" aria-label="Breadcrumb">' + " &rsaquo; ".join(parts) + "</nav>"


def crumbs_ld(items, url):
    return {"@type": "BreadcrumbList", "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": label, "item": SITE_URL + path}
                for i, (label, path) in enumerate(items)]}


def website_ld():
    return {"@type": "WebSite", "@id": SITE_URL + "/#website", "url": SITE_URL + "/", "name": SITE_NAME}


def link_item(r):
    hub = r["hub_landmark_name"] or r["h1_heading"] or r["_slug"]
    place = ", ".join(x for x in (r["city_name"], r["country_name"]) if x)
    meta = []
    if num(r["partner_discounted_price"]) is not None:
        meta.append("from " + usd(r["partner_discounted_price"]))
    if num(r["rating"]) is not None:
        meta.append("&#9733; " + esc(("%g" % num(r["rating"]))))
    small = "<br><small>" + " &middot; ".join(meta) + "</small>" if meta else ""
    return ('<li><a href="' + r["_path"] + '">' + esc(hub) + " luggage storage"
            + (" &mdash; " + esc(place) if place else "") + small + "</a></li>")


def page_shell(path, title, desc, h1, body, extra_ld=None, robots=None, with_live=False):
    url = SITE_URL + path
    items = [("Home", "/"), (h1, path)]
    graph = [website_ld(), {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title,
                            "description": desc, "dateModified": TODAY_ISO,
                            "isPartOf": {"@id": SITE_URL + "/#website"},
                            "breadcrumb": {"@id": url + "#breadcrumb"}},
             crumbs_ld(items, url)]
    if extra_ld:
        graph.extend(extra_ld)
    ld = {"@context": "https://schema.org", "@graph": graph}
    h = head(title, desc, path, ld, robots) if robots else head(title, desc, path, ld)
    return (h + nav() + (live_bar() if with_live else "") + '<main class="w">' + crumbs_html(items)
            + "<h1>" + esc(h1) + "</h1>" + body + "</main>" + footer()
            + "<script>" + LIVE_JS + "</script></body></html>")


# --------------------------------------------------------------------------
# Landing pages
# --------------------------------------------------------------------------

def pick(lst, k, chosen, rng):
    out = []
    if k <= 0 or not lst:
        return out
    if len(lst) <= 60:
        cand = lst[:]
        rng.shuffle(cand)
        for i in cand:
            if i not in chosen:
                chosen.add(i)
                out.append(i)
                if len(out) >= k:
                    break
        return out
    tries = 0
    while len(out) < k and tries < k * 10:
        i = lst[rng.randrange(len(lst))]
        tries += 1
        if i not in chosen:
            chosen.add(i)
            out.append(i)
    return out


def yes_no(v, hours):
    low = v.strip().lower()
    if low in ("1", "true", "yes", "y", "24/7", "24 / 7", "24-7"):
        return "Yes - open 24/7"
    if low in ("0", "false", "no", "n"):
        return "No" + (" (" + hours + ")" if hours else "")
    return v or "-"


def build_landing(r, related):
    rng = random.Random(fnv(r["_slug"]))
    url, path = r["_url"], r["_path"]
    hub = r["hub_landmark_name"] or "this hub"
    city, country = r["city_name"], r["country_name"]
    place = ", ".join(x for x in (city, country) if x)
    partner_name = r["top_storage_partner"] or "a vetted storage partner"
    h1 = r["h1_heading"] or r["title"] or ("Luggage Storage near " + hub)
    title = r["title"] or h1
    P = num(r["partner_discounted_price"])
    P = P if P is not None else 0.0
    S = num(r["station_locker_price"])
    S = S if S is not None else (num(r["standard_partner_price"]) or P)
    ins = limit_txt(r["insurance_protection_limit"])
    aff = safe_link(r["affiliate_deep_link"])
    cat_path = "/category-" + r["_cat_slug"] + ".html"
    reg_path = "/region-" + r["_reg_slug"] + ".html"
    dur = r["bag_duration_label"] or "your stay"
    desc = r["meta_description"] or (
        "Store bags near %s in %s from %s per bag with %s. Compare partner rates against station lockers."
        % (hub, city or "town", usd(P), (ins + " protection") if ins else "insured protection"))
    save_pct = pct_txt(r["savings_percent"])
    save_amt = usd(r["savings_amount"]) if num(r["savings_amount"]) is not None else usd(max(0.0, S - P))
    rating = num(r["rating"])
    reviews = to_int(r["review_count"])
    checks = fmt_n(r["daily_check_count"])

    # ---- JSON-LD graph
    items = [("Home", "/"), (r["_cat"], cat_path), (h1, path)]
    product = {
        "@type": "Product", "@id": url + "#product", "name": h1, "description": desc, "url": url,
        "category": "Luggage storage",
        "brand": {"@type": "Brand", "name": partner_name},
        "offers": {"@type": "Offer", "url": url, "priceCurrency": "USD", "price": "%.2f" % P,
                   "priceValidUntil": PRICE_VALID_UNTIL, "availability": "https://schema.org/InStock",
                   "seller": {"@type": "Organization", "name": partner_name}},
    }
    if rating is not None and reviews > 0:
        product["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": "%g" % rating,
                                      "reviewCount": str(reviews), "bestRating": "5", "worstRating": "1"}
    service = {"@type": "Service", "@id": url + "#service", "name": "Luggage storage near " + hub,
               "serviceType": "Luggage storage", "url": url,
               "provider": {"@type": "Organization", "name": partner_name}}
    if city:
        service["areaServed"] = {"@type": "City", "name": city}
    faqs = [(r["faq_q%d" % i], r["faq_a%d" % i]) for i in range(1, 5) if r["faq_q%d" % i] and r["faq_a%d" % i]]
    graph = [
        website_ld(),
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
         "dateModified": TODAY_ISO, "isPartOf": {"@id": SITE_URL + "/#website"},
         "breadcrumb": {"@id": url + "#breadcrumb"}, "mainEntity": {"@id": url + "#product"}},
        product, service,
        crumbs_ld(items, url),
    ]
    if faqs:
        graph.append({"@type": "FAQPage", "@id": url + "#faq",
                      "mainEntity": [{"@type": "Question", "name": q,
                                      "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
    ld = {"@context": "https://schema.org", "@graph": graph}

    # ---- Copy
    walk_n = num(r["walking_distance_mins"])
    walk = ("%g-minute walk" % walk_n) if walk_n is not None else "short walk"
    qr_n = num(r["qr_dropoff_seconds"])
    qr = ("about %g seconds" % qr_n) if qr_n is not None else "under a minute"
    prot = (ins + " protection") if ins else "partner protection"
    size = r["size_weight_limit"] or "standard luggage limits"
    bc = to_int(r["bag_count"], 0)
    bags = ("%d bag%s" % (bc, "" if bc == 1 else "s")) if bc > 0 else "your bags"
    htype = (r["hub_type"] or "city-centre").lower()
    templates = [
        "Need to store bags near %s in %s? %s offers %s luggage storage about a %s from the landmark, with %s. "
        "QR drop-off takes %s, so you can start exploring right away."
        % (hub, place or "the city", partner_name, htype, walk, prot, qr),
        "%s is one of the busiest luggage storage areas in %s. Through %s you can leave %s for %s at %s per bag, "
        "with %s, instead of paying %s for a station locker."
        % (hub, city or "town", partner_name, bags, dur, usd(P), prot, usd(S)),
        "Travelling through %s with bags? The %s option near %s is a %s away and accepts items within %s. "
        "Book via %s to pay %s per bag and keep %s."
        % (city or "town", htype, hub, walk, size, partner_name, usd(P), prot),
    ]
    intro = "<p>" + esc(templates[rng.randrange(len(templates))]) + "</p>"
    if num(r["station_locker_price"]) is not None and P > 0:
        intro += ("<p>Station lockers near " + esc(hub) + " are priced around " + esc(usd(S))
                  + " per bag, versus " + esc(usd(P)) + " with " + esc(partner_name)
                  + (" &mdash; a saving of " + esc(save_pct) + " (" + esc(save_amt) + ")" if save_pct else "")
                  + ". Prices are listed in USD" + (" (local currency: " + esc(r["local_currency"]) + ")" if r["local_currency"] else "")
                  + " and are confirmed at checkout.</p>")
    if r["traveler_scenario"]:
        intro += "<p><strong>Typical traveler scenario:</strong> " + esc(r["traveler_scenario"]) + "</p>"
    if r["storage_hours"]:
        intro += "<p><strong>Storage window:</strong> " + esc(r["storage_hours"]) + "</p>"

    # ---- Calculator + price reveal
    try:
        init_bags = min(MAX_BAGS, max(1, bc if bc > 0 else 1))
    except Exception:
        init_bags = 1
    calc = (
        '<section class="card" id="calc" data-p="%.4f" data-s="%.4f" data-o="%s">'
        '<h2>Bag Storage Calculator</h2>'
        '<label>Bag size</label><div class="seg" id="seg">'
        '<button type="button" data-m="s" aria-pressed="true">Standard Suitcase</button>'
        '<button type="button" data-m="o" aria-pressed="false">Oversized Backpack</button></div>'
        '<label for="n">Number of bags: <span id="nb">%d bag</span></label>'
        '<input type="range" id="n" min="1" max="%d" value="%d">'
        '<label for="dt">Drop-Off Date</label><input type="date" id="dt" value="%s">'
        '<p style="margin-top:12px">Estimated total (%s)</p>'
        '<div class="tot" id="tot">%s</div><p class="sv" id="sv"></p><small id="mn"></small></section>'
        % (P, S, OVERSIZE_MULT, init_bags, MAX_BAGS, init_bags, TODAY_ISO, esc(dur), esc(usd(P)))
    )
    rating_line = ""
    if rating is not None:
        rating_line = ("<p>&#9733; <b>%g/5</b>" % rating) + (" (%s reviews)" % "{:,}".format(reviews) if reviews else "") + "</p>"
    reveal = (
        '<section class="card"><h2>Partner Rate</h2>'
        '<p>Station locker: <s>' + esc(usd(r["station_locker_price"])) + '</s></p>'
        '<p>Standard partner rate: <s>' + esc(usd(r["standard_partner_price"])) + '</s></p>'
        '<div class="pr">' + esc(usd(P)) + '</div><small>per bag &middot; ' + esc(dur) + '</small><br>'
        '<span class="bd">Save ' + esc(save_pct or "") + ' (' + esc(save_amt) + ')'
        + (' &bull; ' + esc(ins) + ' Protection' if ins else '') + '</span>'
        '<a class="cta" href="' + esc(aff) + '" target="_blank" rel="nofollow sponsored noopener">'
        'Reserve Spot &amp; Get Instant Drop-Off QR &rarr;</a>'
        + rating_line
        + ('<p><small>&#10003; ' + esc(r["free_cancellation_policy"]) + '</small></p>' if r["free_cancellation_policy"] else '')
        + '</section>'
    )

    # ---- Specs table
    spec_rows = [
        ("Top storage partner", partner_name),
        ("Hub type", r["hub_type"] or "-"),
        ("Walking distance", ("%g min" % walk_n) if walk_n is not None else (r["walking_distance_mins"] or "-")),
        ("Cost per bag / day", (usd(r["cost_per_bag_day"]) + " per bag per day") if r["cost_per_bag_day"] else "-"),
        ("Insurance protection limit", ins or "-"),
        ("Size & weight limit", r["size_weight_limit"] or "-"),
        ("Open 24/7", yes_no(r["operating_hours_24_7"], r["storage_hours"])),
        ("QR drop-off time", ("%g seconds" % qr_n) if qr_n is not None else (r["qr_dropoff_seconds"] or "-")),
        ("Free cancellation", r["free_cancellation_policy"] or "-"),
    ]
    table = ('<h2>Storage Location Specs</h2><table>'
             + "".join("<tr><th scope=\"row\">%s</th><td>%s</td></tr>" % (esc(a), esc(b)) for a, b in spec_rows)
             + "</table>")

    insight = ""
    if r["unique_data_insight"]:
        insight = '<h2>Local Storage Insight</h2><div class="card"><p>' + esc(r["unique_data_insight"]) + "</p></div>"

    faq_html = ""
    if faqs:
        faq_html = "<h2>Frequently Asked Questions</h2>" + "".join(
            "<details%s><summary>%s</summary><p>%s</p></details>" % (" open" if i == 0 else "", esc(q), esc(a))
            for i, (q, a) in enumerate(faqs))

    rel_html = ('<h2>More Luggage Storage Near You</h2><ul class="ln">'
                + "".join(link_item(x) for x in related) + "</ul>"
                + '<p style="margin-top:12px">Browse all <a href="' + cat_path + '">' + esc(r["_cat"])
                + '</a> hubs or everything in <a href="' + reg_path + '">' + esc(r["_reg"]) + '</a>.</p>')

    ticker = '<div class="tick">&#128293; ' + checks + ' travelers stored bags near this hub today</div>'
    short_cta = ('<div class="sb"><b>From ' + esc(usd(P)) + ' per bag</b><a class="cta" href="' + esc(aff)
                 + '" target="_blank" rel="nofollow sponsored noopener">Reserve &rarr;</a></div>')
    popup = ('<div class="pop" id="pop" role="dialog" aria-modal="true" aria-label="Partner rate reminder"><div>'
             '<h2>Wait &mdash; your partner rate is still available</h2>'
             '<p>Lock in <b>' + esc(usd(P)) + '</b> per bag near ' + esc(hub)
             + (' and save ' + esc(save_pct) if save_pct else '') + ' vs station lockers.</p>'
             '<a class="cta" href="' + esc(aff) + '" target="_blank" rel="nofollow sponsored noopener">Reserve Spot &rarr;</a>'
             '<button type="button" id="px">No thanks</button></div></div>')

    return (head(title, desc, path, ld) + nav() + live_bar(ins)
            + '<main class="w">' + crumbs_html(items) + "<h1>" + esc(h1) + "</h1>" + ticker
            + '<div class="g">' + calc + reveal + "</div>"
            + intro + table + insight + faq_html + rel_html + "</main>" + footer()
            + short_cta + popup + "<script>" + LIVE_JS + LANDING_JS + "</script></body></html>")


# --------------------------------------------------------------------------
# Hub pages, home, AI files, static pages
# --------------------------------------------------------------------------

def build_hubs(plan):
    for h in plan["hubs"]:
        rows, pages = h["rows"], h["pages"]
        is_cat = h["kind"] == "category"
        for p in range(1, pages + 1):
            chunk = rows[(p - 1) * HUB_PAGE_SIZE: p * HUB_PAGE_SIZE]
            path = hub_path(h["prefix"], p)
            url = SITE_URL + path
            if is_cat:
                h1 = "%s Luggage Storage Locations" % h["label"]
                title = "%s Luggage Storage Locations & Prices" % h["label"]
                desc = ("Browse %s luggage storage locations (%s hubs). Compare partner rates with station lockers and reserve a drop-off spot."
                        % (h["label"], "{:,}".format(len(rows))))
            else:
                h1 = "Luggage Storage in %s" % h["label"]
                title = "Luggage Storage in %s: Locations & Prices" % h["label"]
                desc = ("Find luggage storage across %s (%s hubs). Compare partner rates with station lockers and reserve instantly."
                        % (h["label"], "{:,}".format(len(rows))))
            if p > 1:
                h1 += " - Page %d" % p
                title += " - Page %d" % p
                desc += " Page %d." % p
            items = [("Home", "/"), (h1, path)]
            ld = {"@context": "https://schema.org", "@graph": [
                website_ld(),
                {"@type": "CollectionPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
                 "dateModified": TODAY_ISO, "isPartOf": {"@id": SITE_URL + "/#website"},
                 "breadcrumb": {"@id": url + "#breadcrumb"},
                 "mainEntity": {"@type": "ItemList", "numberOfItems": len(chunk),
                                "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": r["_url"],
                                                     "name": r["h1_heading"] or r["_slug"]}
                                                    for i, r in enumerate(chunk[:50])]}},
                crumbs_ld(items, url)]}
            pg = ""
            if pages > 1:
                pg = '<nav class="pg" aria-label="Pages">' + "".join(
                    ("<b>%d</b>" % i) if i == p else '<a href="%s">%d</a>' % (hub_path(h["prefix"], i), i)
                    for i in range(1, pages + 1)) + "</nav>"
            body = (live_bar() + '<main class="w">' + crumbs_html(items) + "<h1>" + esc(h1) + "</h1>"
                    "<p>" + esc(desc) + "</p>" + pg + '<ul class="ln" style="margin-top:12px">'
                    + "".join(link_item(r) for r in chunk) + "</ul>" + pg + "</main>")
            write(path, head(title, desc, path, ld) + nav() + body + footer()
                  + "<script>" + LIVE_JS + "</script></body></html>")


def build_home(rows, plan):
    title = "%s: Compare Luggage Storage Prices Near Stations & Landmarks" % SITE_NAME
    desc = ("Compare luggage storage partner rates against station lockers across %s locations worldwide. "
            "Insured bag drop-off, instant QR check-in, free cancellation." % "{:,}".format(len(rows)))
    cat_cards, reg_cards = "", ""
    for h in plan["hubs"]:
        card = ('<a href="/%s.html">%s<span>%s storage hubs</span></a>'
                % (h["prefix"], esc(h["label"]), "{:,}".format(len(h["rows"]))))
        if h["kind"] == "category":
            cat_cards += card
        else:
            reg_cards += card
    top = "".join(link_item(r) for r in rows[:TOP_HOME])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": SITE_URL + "/#website", "url": SITE_URL + "/", "name": SITE_NAME,
         "description": desc},
        {"@type": "Organization", "@id": SITE_URL + "/#org", "name": SITE_NAME, "url": SITE_URL + "/"},
        {"@type": "WebPage", "@id": SITE_URL + "/#webpage", "url": SITE_URL + "/", "name": title,
         "description": desc, "dateModified": TODAY_ISO, "isPartOf": {"@id": SITE_URL + "/#website"}},
        {"@type": "ItemList", "name": "Popular luggage storage hubs", "numberOfItems": min(TOP_HOME, len(rows)),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": r["_url"],
                              "name": r["h1_heading"] or r["_slug"]} for i, r in enumerate(rows[:TOP_HOME])]},
    ]}
    body = (live_bar() + '<main class="w"><h1>Compare Luggage Storage Prices Worldwide</h1>'
            "<p>Skip the pricey station lockers. Search a station, landmark or city to see partner rates, "
            "insurance limits and instant QR drop-off options.</p>"
            '<div class="card"><label for="q">Search stations, landmarks &amp; cities</label>'
            '<input type="search" id="q" placeholder="e.g. Paris Gare du Nord" autocomplete="off">'
            '<div id="r" aria-live="polite"></div></div>'
            "<h2>Browse by Region</h2><div class=\"hubs\">" + reg_cards + "</div>"
            "<h2>Browse by Category</h2><div class=\"hubs\">" + cat_cards + "</div>"
            "<h2>Most Popular Storage Hubs</h2><ul class=\"ln\">" + top + "</ul></main>")
    write("/index.html", head(title, desc, "/", ld) + nav() + body + footer()
          + "<script>" + LIVE_JS + SEARCH_JS + "</script></body></html>")


def build_search_index(rows):
    data = []
    for r in rows:
        label = r["hub_landmark_name"] or r["h1_heading"] or r["_slug"]
        place = ", ".join(x for x in (r["city_name"], r["country_name"]) if x)
        data.append([r["_slug"], label + (" - " + place if place else "")])
    write("/search-index.json", json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def build_ai_files(rows, plan):
    top = rows[:TOP_AI]
    title = "Top %d Luggage Storage Locations - Structured Summaries | %s" % (len(top), SITE_NAME)
    desc = "Machine-readable summaries of the top %d luggage storage locations with prices, ratings and protection limits." % len(top)
    path = "/ai-index.html"
    url = SITE_URL + path
    ld = {"@context": "https://schema.org", "@graph": [
        website_ld(),
        {"@type": "CollectionPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
         "dateModified": TODAY_ISO, "isPartOf": {"@id": SITE_URL + "/#website"}},
        {"@type": "ItemList", "numberOfItems": len(top),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": r["_url"],
                              "name": r["h1_heading"] or r["_slug"]} for i, r in enumerate(top)]}]}
    items = []
    for i, r in enumerate(top):
        place = ", ".join(x for x in (r["city_name"], r["country_name"]) if x)
        facts = [
            "Partner: " + (r["top_storage_partner"] or "-"),
            "Partner rate: " + usd(r["partner_discounted_price"]) + " per bag",
            "Station locker: " + usd(r["station_locker_price"]),
            "Protection: " + (limit_txt(r["insurance_protection_limit"]) or "-"),
            "Rating: " + (r["rating"] or "-") + " (" + fmt_n(r["review_count"]) + " reviews)",
            "Walk: " + (r["walking_distance_mins"] or "-") + " min",
        ]
        items.append('<article class="card"><h2><a href="' + r["_path"] + '">' + esc(r["h1_heading"] or r["_slug"])
                     + "</a></h2><p><b>" + esc(r["hub_landmark_name"]) + "</b> &mdash; " + esc(place)
                     + " (" + esc(r["_cat"]) + ", " + esc(r["_reg"]) + ")</p><p>"
                     + esc(" | ".join(facts)) + "</p></article>")
    items_ld = items
    h1 = "Top %d Luggage Storage Locations" % len(top)
    crumbs = [("Home", "/"), (h1, path)]
    ld["@graph"].append(crumbs_ld(crumbs, url))
    write(path, head(title, desc, path, ld) + nav() + live_bar() + '<main class="w">' + crumbs_html(crumbs)
          + "<h1>" + esc(h1) + "</h1><p>" + esc(desc) + "</p>" + "".join(items_ld) + "</main>" + footer()
          + "<script>" + LIVE_JS + "</script></body></html>")

    lines = [
        "# " + SITE_NAME, "",
        "> Independent directory comparing partner luggage storage rates with station lockers across %s locations. "
        "Each page lists the partner, price per bag, protection limit, walking distance, hours and FAQs." % "{:,}".format(len(rows)), "",
        "## Key pages",
        "- [Home](%s/): search and browse all hubs" % SITE_URL,
        "- [Top 500 locations](%s/ai-index.html): structured summaries" % SITE_URL,
        "- [Methodology](%s/methodology.html): how data is compiled" % SITE_URL,
        "- [About](%s/about.html)" % SITE_URL,
        "- [Sitemap index](%s/sitemap_index.xml)" % SITE_URL, "",
        "## Category hubs",
    ]
    for h in plan["hubs"]:
        if h["kind"] == "category":
            lines.append("- [%s](%s/%s.html): %d locations" % (h["label"], SITE_URL, h["prefix"], len(h["rows"])))
    lines += ["", "## Region hubs"]
    for h in plan["hubs"]:
        if h["kind"] == "region":
            lines.append("- [%s](%s/%s.html): %d locations" % (h["label"], SITE_URL, h["prefix"], len(h["rows"])))
    lines += ["", "## Top locations"]
    for r in rows[:200]:
        place = ", ".join(x for x in (r["city_name"], r["country_name"]) if x)
        lines.append("- [%s](%s): %s; from %s per bag; %s protection" % (
            r["h1_heading"] or r["_slug"], r["_url"], place, usd(r["partner_discounted_price"]),
            limit_txt(r["insurance_protection_limit"]) or "partner"))
    write("/llms.txt", "\n".join(lines) + "\n")

    robots = []
    for ua in ("Googlebot", "Bingbot", "GPTBot", "PerplexityBot"):
        robots += ["User-agent: " + ua, "Allow: /", ""]
    robots += ["User-agent: *", "Allow: /", "", "Sitemap: %s/sitemap_index.xml" % SITE_URL]
    write("/robots.txt", "\n".join(robots) + "\n")


def build_static():
    about = (
        "<p>" + esc(SITE_NAME) + " is an independent guide that compares luggage storage partner rates with the "
        "locker prices posted at stations and landmarks worldwide, so travelers can drop bags and explore hands-free.</p>"
        "<h2>What you'll find here</h2><p>Each location page lists the storage partner, price per bag, insurance "
        "protection limit, size and weight limit, walking distance, opening hours, QR drop-off time and cancellation policy.</p>"
        "<h2>How we make money</h2><p>Reserve buttons are affiliate links. If you book through them we may earn a "
        "commission at no extra cost to you. Links are marked rel=&quot;sponsored&quot;.</p>")
    method = (
        "<p>Prices on this site are compiled from partner listings and publicly posted station locker rates, then "
        "compared per bag. Savings are the difference between the station locker price and the partner rate shown.</p>"
        "<h2>Prices &amp; currency</h2><p>All prices are displayed in USD. Final prices, availability and "
        "protection terms are confirmed by the storage partner at checkout and may differ from what is shown here.</p>"
        "<h2>The calculator</h2><p>The calculator multiplies the per-bag partner and station prices by the number of bags. "
        "The Oversized Backpack option is an estimate (+" + ("%g" % ((OVERSIZE_MULT - 1) * 100)) + "%).</p>"
        "<h2>Freshness</h2><p>The date shown in the green status bar is your device's current date. The &ldquo;last updated&rdquo; "
        "date in the footer shows when this page was last generated.</p>")
    privacy = (
        "<p>This site does not require an account and does not run advertising trackers or third-party scripts.</p>"
        "<h2>What is stored</h2><p>Your browser may store a one-time flag in sessionStorage so a reminder popup is not shown repeatedly. "
        "Our host (Netlify) may keep standard server logs such as IP address and user agent.</p>"
        "<h2>Affiliate links</h2><p>When you click Reserve you leave this site for our storage partner, whose own privacy policy applies. "
        "Contact-form messages are processed through Netlify Forms.</p>")
    contact = (
        "<p>Questions, corrections or partnership requests? Send us a message.</p>"
        '<form name="contact" method="POST" data-netlify="true" netlify-honeypot="bot-field" class="card">'
        '<p hidden><label>Do not fill this out: <input name="bot-field"></label></p>'
        '<input type="hidden" name="form-name" value="contact">'
        '<label for="cn">Name</label><input type="text" id="cn" name="name" required>'
        '<label for="ce">Email</label><input type="email" id="ce" name="email" required>'
        '<label for="cm">Message</label><textarea id="cm" name="message" rows="5" required></textarea>'
        '<p style="margin-top:12px"><button class="cta" type="submit">Send message</button></p></form>')
    pages = [
        ("/about.html", "About " + SITE_NAME, "About " + SITE_NAME + ": who we are, what we compare and how affiliate links work.", "About " + SITE_NAME, about),
        ("/methodology.html", "Methodology - How We Compare Luggage Storage Prices", "How " + SITE_NAME + " compiles and compares luggage storage prices, savings and protection limits.", "Methodology", method),
        ("/privacy.html", "Privacy Policy | " + SITE_NAME, "Privacy policy for " + SITE_NAME + ".", "Privacy Policy", privacy),
        ("/contact.html", "Contact | " + SITE_NAME, "Contact " + SITE_NAME + " with questions, corrections or partnership requests.", "Contact", contact),
    ]
    for path, title, desc, h1, body in pages:
        write(path, page_shell(path, title, desc, h1, body))
    nf = ('<p>That page could not be found. <a href="/">Search all luggage storage locations</a>.</p>')
    write("/404.html", page_shell("/404.html", "Page not found | " + SITE_NAME, "Page not found.", "Page not found", nf,
                                  robots="noindex, follow"))


# --------------------------------------------------------------------------
# Sitemaps + IndexNow
# --------------------------------------------------------------------------

def build_sitemaps(plan):
    paths = plan["paths"]
    files = []
    for n, start in enumerate(range(0, len(paths), SITEMAP_CHUNK), 1):
        chunk = paths[start:start + SITEMAP_CHUNK]
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for j, p in enumerate(chunk):
            ts = (NOW - datetime.timedelta(minutes=((start + j) * 7) % 720)).strftime("%Y-%m-%dT%H:%M:%S+00:00")
            pr = "1.0" if p == "/" else ("0.8" if ("category-" in p or "region-" in p or p == "/ai-index.html") else "0.7")
            out.append("<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>daily</changefreq><priority>%s</priority></url>"
                       % (esc(SITE_URL + p), ts, pr))
        out.append("</urlset>")
        name = "sitemap-%d.xml" % n
        write("/" + name, "\n".join(out) + "\n")
        files.append(name)
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    stamp = NOW.strftime("%Y-%m-%dT%H:%M:%S+00:00")
    for name in files:
        idx.append("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (SITE_URL, name, stamp))
    idx.append("</sitemapindex>")
    write("/sitemap_index.xml", "\n".join(idx) + "\n")
    return len(files)


def ping(plan):
    urls = [SITE_URL + p for p in plan["paths"]]
    print("Submitting %d URLs to IndexNow in batches of %d..." % (len(urls), INDEXNOW_BATCH))
    for i in range(0, len(urls), INDEXNOW_BATCH):
        batch = urls[i:i + INDEXNOW_BATCH]
        body = json.dumps({"host": HOST, "key": INDEXNOW_KEY,
                           "keyLocation": "%s/%s.txt" % (SITE_URL, INDEXNOW_KEY),
                           "urlList": batch}).encode("utf-8")
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                code = resp.status
        except urllib.request.HTTPError as e:
            code = e.code
        except urllib.request.URLError as e:
            print("  batch %d: network error: %s" % (i // INDEXNOW_BATCH + 1, e.reason))
            continue
        print("  batch %d (%d URLs): HTTP %s" % (i // INDEXNOW_BATCH + 1, len(batch), code))
    print("Done. (HTTP 200/202 = accepted. Make sure the site is deployed first so the key file is reachable.)")


# --------------------------------------------------------------------------
# Main build
# --------------------------------------------------------------------------

def build(rows, plan):
    if len(CSS.encode("utf-8")) > 6144:
        print("WARNING: inline CSS is %d bytes (target < 6144)" % len(CSS.encode("utf-8")))
    clean_dist()
    STATS["n"] = len(rows)

    by_city, by_country, by_cat = {}, {}, {}
    for r in rows:
        by_city.setdefault((r["city_name"] + "|" + r["country_name"]).lower(), []).append(r["_i"])
        by_country.setdefault(r["country_name"].lower(), []).append(r["_i"])
        by_cat.setdefault(r["_cat_slug"], []).append(r["_i"])
    everything = list(range(len(rows)))

    total = len(rows)
    for r in rows:
        rng = random.Random(fnv(r["_slug"]) ^ 0x9E3779B9)
        chosen = {r["_i"]}
        sel = pick(by_city.get((r["city_name"] + "|" + r["country_name"]).lower(), []), 4, chosen, rng)
        sel += pick(by_country.get(r["country_name"].lower(), []), 3, chosen, rng)
        sel += pick(by_cat.get(r["_cat_slug"], []), RELATED_LINKS - len(sel), chosen, rng)
        if len(sel) < RELATED_LINKS:
            sel += pick(everything, RELATED_LINKS - len(sel), chosen, rng)
        write(r["_path"], build_landing(r, [rows[i] for i in sel[:RELATED_LINKS]]))
        if (r["_i"] + 1) % 2000 == 0:
            print("  ... %d / %d pages" % (r["_i"] + 1, total))

    build_hubs(plan)
    build_home(rows, plan)
    build_search_index(rows)
    build_static()
    build_ai_files(rows, plan)
    n_sm = build_sitemaps(plan)
    write("/%s.txt" % INDEXNOW_KEY, INDEXNOW_KEY)
    print("Built %d landing pages, %d hub pages, %d sitemap files -> %s"
          % (total, len(plan["paths"]) - total - 6, n_sm, DIST))
    print("Inline CSS size: %d bytes" % len(CSS.encode("utf-8")))
    print("Next: deploy dist/ to Netlify, then run: python3 build.py --ping")


def main():
    rows = load_rows()
    STATS["n"] = len(rows)
    plan = make_plan(rows)
    if "--ping" in sys.argv[1:]:
        ping(plan)
        return
    build(rows, plan)


if __name__ == "__main__":
    main()
