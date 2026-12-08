#!/usr/bin/env python3
"""Verification driver for the free-llm-leaderboard site.

Drives the real page in headless Chromium (Playwright) the way a visitor
does, and checks the rendered leaderboard against data/free-llm-apis.json.
Modes:
  --doctor   read-only checks (files, data integrity, freshness gates)
  --local    serve the project locally, drive it, capture evidence (default)
  --live     drive the deployed GitHub Pages site and compare with local data

Run with the Scrapling venv python (has Playwright + Chromium):
  ~/workspace/scrapling/.venv/bin/python skills/verify-free-llm-leaderboard/scripts/verify.py --local

Exit code 0 = no FAIL (WARN allowed), 1 = at least one FAIL.
Evidence lands in ../evidence/<timestamp>/ and survives cleanup.
"""
import argparse
import csv
import io
import json
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

SKILL_DIR = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parents[3]
LIVE_BASE = "https://musebyforest.github.io/free-llm-leaderboard/"
BASE_ADDR = "0x344fefD1826E8BD9794325D16209Ce622F3C4011"
EXPECTED_TITLE = "Free LLM APIs for AI Agents — Measured Leaderboard (2026)"

results = []  # (level, name, detail)


def check(level, name, detail=""):
    results.append((level, name, detail))
    print(f"[{level}] {name}" + (f" — {detail}" if detail else ""))


def load_data():
    data = json.loads((PROJECT / "data/free-llm-apis.json").read_text(encoding="utf-8"))
    return data, data["rows"]


def doctor():
    idx = PROJECT / "index.html"
    check("PASS" if idx.exists() else "FAIL", "index.html exists", str(idx))
    html = idx.read_text(encoding="utf-8")
    check("PASS" if f"<title>{EXPECTED_TITLE}</title>" in html else "FAIL",
          "page title exact", EXPECTED_TITLE)
    check("PASS" if 'rel="icon"' in html else "FAIL", "favicon link present (2026-12-08 regression guard)")
    check("PASS" if BASE_ADDR in html else "FAIL", "Base receiving address on page")

    data, rows = load_data()
    ranks = [r["rank"] for r in rows]
    check("PASS" if ranks == list(range(1, len(rows) + 1)) else "FAIL",
          "ranks contiguous from 1", f"{len(rows)} rows")
    check("PASS" if rows[0]["model"] == "subq-savant-1.4" else "FAIL",
          "rank 1 is subq-savant-1.4", rows[0]["provider"])
    check("PASS" if rows[1]["model"] == "glm-4.5-flash" else "FAIL",
          "rank 2 is glm-4.5-flash", rows[1]["provider"])
    n_verified = sum(1 for r in rows if r["status"].startswith("verified"))
    check("PASS", "status split from data", f"{n_verified} verified / {len(rows) - n_verified} unverified")

    # inline copy in index.html must match data file (page renders from inline JS)
    inline_ok = all(r["model"] in html for r in rows)
    check("PASS" if inline_ok else "FAIL", "every data model present in inline page data")

    csv_text = (PROJECT / "data/free-llm-apis.csv").read_text(encoding="utf-8")
    csv_rows = list(csv.DictReader(io.StringIO(csv_text)))
    check("PASS" if len(csv_rows) == len(rows) else "FAIL",
          "CSV row count matches JSON", f"{len(csv_rows)} vs {len(rows)}")
    check("PASS" if [int(r["rank"]) for r in csv_rows] == ranks else "FAIL", "CSV ranks match JSON")

    zpath = PROJECT / "data-pack/free-llm-apis-data-pack-2026-12-08.zip"
    zok = zpath.exists() and zipfile.ZipFile(zpath).testzip() is None
    check("PASS" if zok else "FAIL", "data-pack zip exists and is valid", zpath.name)

    freshness(data, rows)
    return data, rows


def freshness(data, rows):
    today = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    subq_end = date(2026, 12, 13)
    if today > subq_end and "Free to use until 2026-12-13" in rows[0]["free_tier_summary"]:
        check("FAIL", "SubQ freshness", "free window ended 2026-12-13 but rank 1 still claims it — re-rank required")
    else:
        check("PASS", "SubQ freshness", f"window ends 2026-12-13, {(subq_end - today).days} day(s) left")
    minimax = next((r for r in rows if r["provider"] == "MiniMax"), None)
    if minimax:
        if today > date(2026, 12, 9):
            check("FAIL", "MiniMax freshness", "trial expired 2026-12-09 — archive row per update-checklist.md")
        elif today == date(2026, 12, 9):
            check("WARN", "MiniMax freshness", "trial expires today (2026-12-09) — archive due")
        else:
            check("PASS", "MiniMax freshness", "trial still active")
    inception = next((r for r in rows if r["provider"].startswith("Inception")), None)
    if inception and today > date(2026, 12, 28):
        check("FAIL", "Inception freshness", "API ended 2026-12-28 — move row to ended")
    lv = date.fromisoformat(data["last_verified_date"])
    age = (today - lv).days
    check("WARN" if age > 14 else "PASS", "data verification age", f"last_verified {lv} ({age} day(s) ago)")


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def proxy_candidates():
    """Proxy routes to try for external bases, in order.

    The VM egress proxy terminates TLS with a local CA, so the browser
    context uses ignore_https_errors — acceptable here because the target
    is our own public page and content assertions, not the TLS chain,
    carry the proof. Chromium cannot always use the env egress proxy
    directly (tunnel failures observed 2026-12-09); the local chain proxy
    on 127.0.0.1:18080 (same one Playwright MCP and Scrapling use) is the
    fallback, started on demand like scrapling-safe does.
    """
    import os
    from urllib.parse import urlparse

    cands = []
    raw = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or ""
    if raw:
        u = urlparse(raw)
        proxy = {"server": f"{u.scheme}://{u.hostname}:{u.port}", "bypass": "127.0.0.1,localhost"}
        if u.username:
            proxy["username"] = u.username
            proxy["password"] = u.password or ""
        cands.append({"proxy": proxy})
    cands.append({"proxy": {"server": "http://127.0.0.1:18080", "bypass": "127.0.0.1,localhost"}})
    cands.append({})
    return cands


def ensure_chain_proxy():
    s = socket.socket()
    try:
        s.connect(("127.0.0.1", 18080))
        s.close()
        return
    except OSError:
        pass
    script = Path.home() / "workspace/playwright-mcp/chain_proxy.py"
    if script.exists():
        subprocess.Popen([sys.executable, str(script), "18080"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        time.sleep(1)


def drive(base, data, rows, evidence_dir):
    from playwright.sync_api import sync_playwright

    console_errors = []
    with sync_playwright() as pw:
        browser = page = resp = None
        last_err = None
        candidates = [{}] if base.startswith("http://127.0.0.1") else proxy_candidates()
        for i, kwargs in enumerate(candidates):
            if kwargs.get("proxy", {}).get("server", "").endswith(":18080"):
                ensure_chain_proxy()
            browser = pw.chromium.launch(headless=True, **kwargs)
            context = browser.new_context(viewport={"width": 1280, "height": 900},
                                          ignore_https_errors=True)
            page = context.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: console_errors.append(str(e)))
            try:
                resp = page.goto(base, wait_until="networkidle", timeout=30000)
                if i:
                    check("PASS", "proxy fallback used", f"candidate {i}: {kwargs}")
                break
            except Exception as e:
                last_err = e
                browser.close()
                browser = page = resp = None
        if page is None:
            check("FAIL", "page loads", f"{type(last_err).__name__}: {str(last_err)[:160]}")
            return
        check("PASS" if resp and resp.ok else "FAIL", "page loads", f"HTTP {resp.status if resp else 'no response'}")
        check("PASS" if page.title() == EXPECTED_TITLE else "FAIL", "rendered title", page.title())

        # Probe for rendered rows; suspect the observation method before the
        # system (selector shape, visibility state) and report diagnostics.
        row_selector = None
        for sel in ("#board tbody tr", "table tbody tr", "tbody tr"):
            try:
                page.wait_for_selector(sel, state="attached", timeout=5000)
                row_selector = sel
                break
            except Exception:
                continue
        if row_selector is None:
            diag = page.evaluate(
                "() => ({tables: document.querySelectorAll('table').length,"
                " tbodies: document.querySelectorAll('tbody').length,"
                " trs: document.querySelectorAll('tr').length,"
                " bodyStart: document.body.innerText.slice(0, 200)})")
            check("FAIL", "leaderboard rows render", f"no tbody rows attached; DOM: {diag}")
            check("PASS" if not console_errors else "FAIL", "no console errors",
                  "; ".join(console_errors[:3]))
            page.screenshot(path=str(evidence_dir / "leaderboard.png"), full_page=True)
            (evidence_dir / "page.html").write_text(page.content(), encoding="utf-8")
            browser.close()
            return
        check("PASS", "leaderboard rows render", f"selector {row_selector}")
        row_texts = page.eval_on_selector_all(
            row_selector, "els => els.map(e => e.innerText || e.textContent)")
        check("PASS" if len(row_texts) == len(rows) else "FAIL",
              "rendered row count matches data", f"{len(row_texts)} vs {len(rows)}")
        if len(row_texts) >= 2:
            check("PASS" if "SubQ" in row_texts[0] and "subq-savant-1.4" in row_texts[0] else "FAIL",
                  "rendered rank 1", row_texts[0][:80].replace("\n", " "))
            check("PASS" if "Z.AI" in row_texts[1] and "glm-4.5-flash" in row_texts[1] else "FAIL",
                  "rendered rank 2", row_texts[1][:80].replace("\n", " "))
        rendered_unverified = sum(1 for t in row_texts if "unverified" in t)
        rendered_verified = sum(1 for t in row_texts if "verified" in t and "unverified" not in t)
        want_v = sum(1 for r in rows if r["status"].startswith("verified"))
        check("PASS" if (rendered_verified, rendered_unverified) == (want_v, len(rows) - want_v) else "FAIL",
              "verified/unverified badges match data",
              f"rendered {rendered_verified}v/{rendered_unverified}u vs data {want_v}v/{len(rows) - want_v}u")

        body = page.inner_text("body")
        check("PASS" if "2026-12-13" in body else "FAIL", "SubQ free-until date visible to visitors")
        check("PASS" if BASE_ADDR in body else "FAIL", "Base address visible to visitors")
        check("PASS" if "$5" in body else "FAIL", "$5 data-pack offer visible")

        for href in ("data/free-llm-apis.json", "data/free-llm-apis.csv"):
            link = page.query_selector(f'a[href="{href}"]')
            check("PASS" if link else "FAIL", f"download link present: {href}")
            # Fetch through the page's own network stack (visitor path);
            # APIRequestContext hit proxy ECONNRESETs on 2026-12-09.
            status = page.evaluate(
                """async (u) => { try { const r = await fetch(u); return r.status; }
                                 catch (e) { return 'ERR ' + e.message; } }""",
                base.rstrip("/") + "/" + href)
            check("PASS" if status == 200 else "FAIL", f"download reachable: {href}", f"HTTP {status}")

        check("PASS" if not console_errors else "FAIL", "no console errors",
              "; ".join(console_errors[:3]))
        page.screenshot(path=str(evidence_dir / "leaderboard.png"), full_page=True)
        (evidence_dir / "page.html").write_text(page.content(), encoding="utf-8")
        browser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doctor", action="store_true")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()

    data, rows = doctor()
    if args.doctor:
        return finish(None)

    ts = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S")
    evidence_dir = SKILL_DIR / "evidence" / ts
    evidence_dir.mkdir(parents=True, exist_ok=True)

    server = None
    if args.live:
        base = LIVE_BASE
    else:
        port = free_port()
        base = f"http://127.0.0.1:{port}/"
        server = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
            cwd=PROJECT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                urllib.request.urlopen(base, timeout=2)
                break
            except Exception:
                time.sleep(0.2)
        else:
            check("FAIL", "local server ready", base)
            server.terminate()
            return finish(evidence_dir)
        check("PASS", "local server ready", base)

    try:
        drive(base, data, rows, evidence_dir)
    finally:
        if server:
            server.terminate()
            server.wait(timeout=5)
            check("PASS", "cleanup: local server stopped (own process only)")

    ev = {
        "timestamp": ts, "mode": "live" if args.live else "local", "base": base,
        "data_version": data["version"], "last_verified_date": data["last_verified_date"],
        "results": [{"level": l, "name": n, "detail": d} for l, n, d in results],
    }
    (evidence_dir / "evidence.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    survived = (evidence_dir / "evidence.json").exists()
    check("PASS" if survived else "FAIL", "evidence survives cleanup", str(evidence_dir))
    shot = (evidence_dir / "leaderboard.png").exists()
    check("PASS" if shot else "FAIL", "screenshot captured", "leaderboard.png")
    return finish(evidence_dir)


def finish(evidence_dir):
    fails = [r for r in results if r[0] == "FAIL"]
    warns = [r for r in results if r[0] == "WARN"]
    print(f"\nSUMMARY: {len(results)} checks, {len(fails)} FAIL, {len(warns)} WARN")
    if evidence_dir:
        print(f"EVIDENCE: {evidence_dir}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
