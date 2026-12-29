"""Offline checks: python test_bot.py"""
import unittest
from unittest import mock

import analysis
import bot
import config
import football_data


def fake_match(h_id, h_name, a_id, a_name, hg, ag, day):
    return {"utcDate": "2026-09-%02d" % day, "homeTeam": {"id": h_id, "name": h_name},
            "awayTeam": {"id": a_id, "name": a_name},
            "score": {"fullTime": {"home": hg, "away": ag}}}


class Tests(unittest.TestCase):
    def test_probabilities_add_up(self):
        r = analysis.probabilities(1.6, 1.1)
        self.assertAlmostEqual(r["home"] + r["draw"] + r["away"], 1.0, places=9)
        self.assertGreater(r["home"], r["away"])

    def test_parsing(self):
        r = bot.parse_request("ريال مدريد ضد برشلونة | داربي غياب1=٢")
        self.assertEqual((r["home"], r["home_absent"], r["derby"]), ("ريال مدريد", 2, True))
        self.assertIsNone(bot.parse_request("salam"))
        self.assertIsNone(bot.parse_request("A vs B | something unknown"))
        self.assertIsNone(bot.parse_request("A vs B | 1.0 1.0"))

    def test_manual_report_never_low_risk(self):
        for lang, word in (("ar", "منخفض"), ("dz", "قليل")):
            text = bot.analyse_request(
                bot.parse_request("MCA vs USMA | 3 0.2 | 0.3 2.5 | n=30"), lang)
            self.assertIn("MCA", text)
            self.assertNotIn("الريسك: 🟢 " + word, text)

    def test_automatic_report_with_fake_data(self):
        matches = [fake_match(1, "Arsenal FC", 2, "Chelsea FC", 2, 1, d) for d in range(1, 9)]
        with mock.patch.object(football_data, "_fetch_league",
                               lambda code: matches if code == "PL" else []):
            text = bot.analyse_request(bot.parse_request("أرسنال ضد Chelsea"), "ar")
            self.assertIn("Arsenal FC", text)
            self.assertIn("%", text)

    def test_ambiguous_name_is_refused(self):
        matches = [fake_match(1, "Manchester City FC", 2, "Manchester United FC", 1, 1, 1)]
        with mock.patch.object(football_data, "_fetch_league",
                               lambda code: matches if code == "PL" else []):
            self.assertIsNone(football_data.find_team("Manchester"))

    def test_barcelona_is_not_espanyol(self):
        matches = [fake_match(1, "FC Barcelona", 2, "RCD Espanyol de Barcelona", 1, 0, 1),
                   fake_match(3, "FC Internazionale Milano", 4, "AC Milan", 1, 0, 2)]
        matches[1]["homeTeam"]["shortName"] = "Inter"
        with mock.patch.object(football_data, "_fetch_league",
                               lambda code: matches if code == "PD" else []):
            self.assertEqual(football_data.find_team("البارصا")[0]["id"], 1)
            self.assertEqual(football_data.find_team("انتر")[0]["id"], 3)

    def test_secrets_are_redacted(self):
        with mock.patch.object(config, "TELEGRAM_TOKEN", "123:abc"):
            self.assertNotIn("123:abc", config.redact("url /bot123:abc/x"))

    def test_webhook_rejects_strangers(self):
        import webhook_app
        with mock.patch.object(config, "WEBHOOK_SECRET", "s3cret"), \
                mock.patch.object(bot, "handle_update") as handle:
            client = webhook_app.app.test_client()
            self.assertEqual(client.post("/webhook", json={}).status_code, 403)
            ok = client.post("/webhook", json={"update_id": 1},
                             headers={"X-Telegram-Bot-Api-Secret-Token": "s3cret"})
            self.assertEqual(ok.status_code, 200)
            handle.assert_called_once()


if __name__ == "__main__":
    unittest.main()
