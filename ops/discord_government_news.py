"""Dispatch already collected public facts; no new collection or prediction."""
import json
import os
import re
import hashlib
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "data/discord_government_news/seen.json"

def route(doc, region):
    host = (urlsplit(doc.get("source_url") or "").hostname or "").lower()
    def domain(d):
        return host == d or host.endswith("." + d)
    if region == "jp" and domain("boj.or.jp"):
        return "BOJ"
    if domain("federalreserve.gov") or domain("newyorkfed.org"):
        return "FRB"
    if domain("treasury.gov") or domain("treasurydirect.gov"):
        return "BONDS" if "treasuries" in doc.get("topics", []) or re.search(r"国債|入札|買戻|買い戻", doc.get("title_ja", "")) else "TREASURY"
    return None

def payload(doc):
    facts = doc.get("facts_ja")
    if isinstance(facts, str):
        facts = facts.splitlines()
    lines = [re.sub(r"\s+", " ", x).strip() for x in (facts or []) if isinstance(x, str) and x.strip()]
    if not lines and isinstance(doc.get("summary_ja"), str):
        lines = [doc["summary_ja"]]
    if not lines:
        raise ValueError("Japanese facts missing")
    lines = lines[:3]
    lines += ["追加の確認済み要点なし"] * (3-len(lines))
    return {"allowed_mentions":{"parse":[]},"embeds":[{"title":str(doc.get("title_ja") or "公式発表")[:256],"url":doc["source_url"],"description":"\n".join("・"+x[:500] for x in lines),"footer":{"text":"FACT | 発表: "+str(doc.get("published_at") or "不明")+" | 証拠ID: "+str(doc.get("id") or "")[:100]}}]}

def save(seen):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(sorted(seen), ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE)

def main():
    seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    first = not STATE.exists()
    failed = False
    for region in ("us","jp"):
        for path in sorted((ROOT / "data/knowledge" / region).glob("*.json")):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
                dest = route(doc, region)
                if not dest or doc.get("notification_eligible") is False:
                    continue
                key = hashlib.sha256((dest+"|"+doc["source_url"]+"|"+str(doc.get("published_at"))+"|"+str(doc.get("id") or path.stem)).encode()).hexdigest()
                if key in seen:
                    continue
                if first:
                    seen.add(key)
                    continue
                url = os.environ["DISCORD_"+dest+"_WEBHOOK"]
                u = urlsplit(url)
                if u.scheme != "https" or u.hostname != "discord.com" or not u.path.startswith("/api/webhooks/"):
                    raise ValueError("Invalid webhook")
                req = urllib.request.Request(url, data=json.dumps(payload(doc),ensure_ascii=False).encode(), headers={"Content-Type":"application/json","User-Agent":"MIOS/1.0"}, method="POST")
                with urllib.request.urlopen(req, timeout=20) as response:
                    if response.status not in (200,204):
                        raise ValueError("Unexpected response")
                seen.add(key)
                save(seen)
            except Exception as exc:
                print(f"Dispatch failed: {path.name}: {type(exc).__name__}")
                failed = True
    if first and not failed:
        save(seen)
        print("Baseline initialized; historical records not posted")
    if failed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
