"""Dispatch public knowledge facts only; no model calls or new collection."""
import hashlib
import json
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data/discord_government_news/seen.json"
CHANNELS = ("TREASURY", "BONDS", "FRB", "BOJ")
LABELS = {"TREASURY": "米国財務省", "BONDS": "米国債", "FRB": "FRB", "BOJ": "日本銀行"}
JST = timezone(timedelta(hours=9))

def route(doc, region):
    source = urlsplit(doc.get("source_url") or "")
    host = (source.hostname or "").lower()
    if source.scheme != "https" or source.username or source.password:
        return None
    def domain(d):
        return host == d or host.endswith("." + d)
    if region == "jp" and domain("boj.or.jp"):
        return "BOJ"
    if region != "us":
        return None
    if domain("federalreserve.gov") or domain("newyorkfed.org"):
        return "FRB"
    if (domain("treasury.gov") or domain("treasurydirect.gov")
        or (host == "content.govdelivery.com" and re.fullmatch(r"/accounts/USTREAS/bulletins/[0-9a-f]+/?", source.path))):
        return "BONDS" if "treasuries" in (doc.get("topics") or []) or re.search(r"国債|入札|買戻|買い戻", doc.get("title_ja") or "") else "TREASURY"
    return None

def canonical_url(doc):
    u = urlsplit(doc["source_url"])
    # Only known public data query parameters; remove tracking and personalization.
    public = {"type", "field_tdr_date_value", "field_tdr_date_value_month", "field_tdr_date_value_year", "date", "format"}
    query = urlencode(sorted((k, v) for k, v in parse_qsl(u.query) if k in public))
    return urlunsplit(("https", u.hostname.lower(), u.path.rstrip("/") or "/", query, ""))

def stamp(value):
    if not value:
        return None
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return t if t.tzinfo is not None else None
    except (ValueError, AttributeError, TypeError):
        return None

def keys(doc, dest):
    def digest(s):
        return hashlib.sha256(s.encode()).hexdigest()
    ident = doc.get("id")
    if not isinstance(ident, str) or not ident:
        raise ValueError("missing evidence id")
    out = {digest("id|" + ident)}
    # Same public release from web/email: shared URL + time + original body hash.
    # Repeated updates with unknown publication time retain the observation day.
    t = stamp(doc.get("published_at"))
    received = stamp(doc.get("received_at") or doc.get("retrieved_at"))
    event = t.astimezone(timezone.utc).isoformat() if t else str((doc.get("published_date_jst") or doc.get("published_date")) or (received.astimezone(JST).date() if received else "unknown"))
    original = doc.get("original_text")
    if isinstance(original, str) and original.strip():
        out.add(digest("source|" + canonical_url(doc) + "|" + event + "|" + re.sub(r"\s+", " ", original).strip()))
    return out

def payload(doc, dest):
    facts = doc.get("facts_ja")
    if facts is None and dest == "BOJ":
        facts = doc.get("facts")
    if isinstance(facts, str):
        facts = facts.splitlines()
    if not isinstance(facts, list):
        facts = []
    lines = [re.sub(r"\s+", " ", x).strip() for x in facts if isinstance(x, str) and x.strip()]
    lines = list(dict.fromkeys(lines))[:3]
    if not lines:
        raise ValueError("Japanese facts missing")
    if len(lines) < 3:
        lines += ["追加の確認済み要点なし"] * (3-len(lines))
    if doc.get("missing_parts"):
        note = " | 未取得部分あり"
    else:
        note = ""
    t = stamp(doc.get("published_at"))
    published = t.astimezone(JST).strftime("%Y-%m-%d %H:%M JST") if t else (str((doc.get("published_date_jst") or doc.get("published_date"))) + "（時刻不明）" if (doc.get("published_date_jst") or doc.get("published_date")) else "不明")
    return {"allowed_mentions":{"parse":[]},"embeds":[{"title":str(doc.get("title_ja") or "公式発表")[:256],"url":canonical_url(doc),"description":"\n".join("・"+(x if len(x)<=500 else x[:499]+"…") for x in lines),"footer":{"text":LABELS[dest]+" | FACT | 発表: "+published+" | 証拠ID: "+doc["id"][:100]+note}}]}

def save(seen):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(seen), ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE)

def webhook(dest):
    url = os.environ["DISCORD_"+dest+"_WEBHOOK"]
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != "discord.com" or not re.fullmatch(r"/api/webhooks/[0-9]+/[A-Za-z0-9._-]+", u.path) or u.query or u.fragment:
        raise ValueError("Invalid webhook")
    return url

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def send(dest, data):
    req = urllib.request.Request(webhook(dest)+"?wait=true", data=json.dumps(data,ensure_ascii=False).encode(), headers={"Content-Type":"application/json","User-Agent":"MIOS/1.0"}, method="POST")
    with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as response:
        if response.status != 200 or not json.load(response).get("id"):
            raise ValueError("Delivery not confirmed")

def records():
    for region in ("us","jp"):
        for path in sorted((ROOT / "data/knowledge" / region).glob("*.json")):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
                dest = route(doc, region)
            except Exception as exc:
                print("Unreadable knowledge record:", path.name, type(exc).__name__)
                raise
            if not dest or doc.get("notification_eligible") is not True:
                continue
            yield doc, dest

def main(check=False):
    seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    first = not STATE.exists()
    docs = list(records())
    if check:
        counts = dict.fromkeys(CHANNELS, 0)
        invalid = 0
        for doc, dest in docs:
            try:
                keys(doc, dest)
                payload(doc, dest)
                counts[dest] += 1
            except Exception as exc:
                print("Invalid eligible record:", dest, str(doc.get("id") or "missing-id")[:100], type(exc).__name__, "facts_type:", type(doc.get("facts_ja")).__name__)
                invalid += 1
        print("Validated eligible records by destination:", counts, "invalid:", invalid)
        if invalid or not all(counts.values()):
            raise SystemExit(1)
        return
    for dest in CHANNELS:
        webhook(dest)
    if first:
        for doc, dest in docs:
            seen.update(keys(doc, dest))
        save(seen)
        print("Baseline initialized; historical records not posted")
    failed = False
    # A clearly labelled, non-news test is sent once to each channel.
    for dest in CHANNELS:
        key = "webhook-verified:" + dest
        if key in seen:
            continue
        try:
            send(dest, {"allowed_mentions":{"parse":[]},"content":"【接続テスト・ニュースではありません】"+LABELS[dest]+"の公式ニュース配信Botの接続確認です。"})
            seen.add(key)
            save(seen)
            print("Webhook confirmed:", dest)
        except Exception as exc:
            print("Webhook test failed:", dest, type(exc).__name__)
            failed = True
    for doc, dest in docs:
        try:
            identifiers = keys(doc, dest)
            if seen.intersection(identifiers):
                continue
            send(dest, payload(doc, dest))
            seen.update(identifiers)
            save(seen)
            print("Delivered:", dest)
        except Exception as exc:
            print("Dispatch failed:", dest, type(exc).__name__)
            failed = True
    if failed:
        raise SystemExit(1)

if __name__ == "__main__":
    import sys
    try:
        main(check=sys.argv[1:] == ["--check"])
    except Exception as exc:
        # Never emit request exceptions, URLs, or document text in CI logs.
        print("Government news error:", type(exc).__name__)
        raise SystemExit(1) from None
