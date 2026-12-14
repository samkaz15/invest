import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ops import discord_government_news as bot


def doc(id="release-1", url="https://www.federalreserve.gov/news/a.htm", **overrides):
    return {
        "id": id, "source_url": url, "title_ja": "金融政策の発表",
        "published_at": "2026-12-09T14:00:00-05:00",
        "received_at": "2026-12-10T05:00:00+09:00",
        "topics": ["monetary_policy"], "original_text": "Original facts.",
        "facts_ja": ["事実１", "事実２", "事実３", "事実４"],
        "inference_ja": ["配信禁止の推論"], "notification_eligible": True,
        **overrides,
    }


class DispatchTests(unittest.TestCase):
    def test_routing(self):
        self.assertEqual(bot.route(doc(), "us"), "FRB")
        self.assertEqual(bot.route(doc(url="https://home.treasury.gov/news/a"), "us"), "TREASURY")
        self.assertEqual(bot.route(doc(url="https://treasurydirect.gov/a", topics=["treasuries"]), "us"), "BONDS")
        self.assertEqual(bot.route(doc(url="https://www.boj.or.jp/a"), "jp"), "BOJ")
        self.assertEqual(bot.route(doc(url="https://content.govdelivery.com/accounts/USTREAS/bulletins/43263c4"), "us"), "TREASURY")
        for url in ("http://www.federalreserve.gov/a", "https://federalreserve.gov.evil.test/a", "https://content.govdelivery.com/accounts/OTHER/bulletins/123"):
            self.assertIsNone(bot.route(doc(url=url), "us"))

    def test_three_facts_and_time(self):
        data = bot.payload(doc(), "FRB")
        embed = data["embeds"][0]
        self.assertEqual(len(embed["description"].splitlines()), 3)
        self.assertNotIn("事実４", embed["description"])
        self.assertNotIn("推論", json.dumps(data, ensure_ascii=False))
        self.assertIn("2026-12-10 04:00 JST", embed["footer"]["text"])
        self.assertEqual(data["allowed_mentions"], {"parse": []})
        one = bot.payload(doc(facts_ja=["確認済み"], published_at=None, missing_parts=["table"]), "FRB")
        self.assertIn("不明", one["embeds"][0]["footer"]["text"])
        self.assertIn("未取得部分あり", one["embeds"][0]["footer"]["text"])
        self.assertEqual(len(one["embeds"][0]["description"].splitlines()), 3)
        with self.assertRaises(ValueError):
            bot.payload(doc(facts_ja=[]), "FRB")

    def test_boj_legacy_schema(self):
        data = doc(url="https://www.boj.or.jp/a", facts_ja=None,
                   facts=["公表した", "定義", "集計方法"],
                   published_at=None, published_date_jst="2026-12-10")
        embed = bot.payload(data, "BOJ")["embeds"][0]
        self.assertEqual(len(embed["description"].splitlines()), 3)
        self.assertIn("2026-12-10", embed["footer"]["text"])

    def test_duplicate_public_release(self):
        a = doc()
        b = doc(id="email-copy", url="https://www.federalreserve.gov/news/a.htm?utm_source=email", original_text="Original  facts.", published_at="2026-12-09T19:00:00Z")
        self.assertTrue(bot.keys(a, "FRB") & bot.keys(b, "FRB"))
        correction = doc(id="correction", original_text="Corrected facts.")
        self.assertFalse(bot.keys(a, "FRB") & bot.keys(correction, "FRB"))
        self.assertNotIn("utm_source", bot.canonical_url(b))

    def test_baseline_and_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "seen.json"
            a = doc()
            b = doc(id="new", original_text="New release.", published_at="2026-12-10T19:00:00Z")
            with patch.object(bot, "STATE", state), patch.object(bot, "webhook"), patch.object(bot, "send") as send:
                with patch.object(bot, "records", return_value=[(a, "FRB")]):
                    bot.main()
                self.assertEqual(send.call_count, 4)
                send.reset_mock()
                with patch.object(bot, "records", return_value=[(a, "FRB"), (b, "FRB")]):
                    bot.main()
                    self.assertEqual(send.call_count, 1)
                    bot.main()
                    self.assertEqual(send.call_count, 1)

    def test_failed_delivery_is_retried(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "seen.json"
            state.write_text(json.dumps(["webhook-verified:" + x for x in bot.CHANNELS]))
            a = doc()
            with patch.object(bot, "STATE", state), patch.object(bot, "webhook"), patch.object(bot, "records", return_value=[(a, "FRB")]), patch.object(bot, "send", side_effect=OSError("network")) as send:
                with self.assertRaises(SystemExit):
                    bot.main()
                self.assertFalse(set(json.loads(state.read_text())) & bot.keys(a, "FRB"))
                send.side_effect = None
                bot.main()
                self.assertTrue(set(json.loads(state.read_text())) & bot.keys(a, "FRB"))


if __name__ == "__main__":
    unittest.main()
