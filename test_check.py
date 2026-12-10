import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from check import inspect, unique


class PriceTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("demo.json").read_text())

    def test_demo_rank_reversal(self):
        self.assertEqual(inspect(self.data)["lowest_unit_price_ids"], ["cedar-market"])
        self.data["pack_count"] = 2
        self.assertEqual(inspect(self.data)["lowest_unit_price_ids"], ["maple-market"])

    def test_three_packs_apply_bundle_and_base(self):
        self.data["pack_count"] = 3
        self.assertEqual(inspect(self.data)["offers"][1]["total_cents"], 800)

    def test_four_packs_repeat_bundle(self):
        self.data["pack_count"] = 4
        self.assertEqual(inspect(self.data)["offers"][1]["bundles_applied"], 2)

    def test_kg_conversion_and_tie(self):
        for row in self.data["offers"]:
            row.update(unit="kg", pack_amount=2, base_cents=300, promo=None)
        result = inspect(self.data)
        self.assertEqual(result["lowest_unit_price_ids"], ["cedar-market", "maple-market"])
        self.assertEqual(result["offers"][0]["mass_g"], 2000)
        self.assertEqual(result["offers"][0]["usd_per_kg_display"], "1.5000")

    def test_exact_fraction_not_display_precision(self):
        a, b = self.data["offers"]
        a.update(pack_amount=999999, base_cents=10, promo=None)
        b.update(pack_amount=1000000, base_cents=10)
        result = inspect(self.data)
        self.assertEqual(result["lowest_unit_price_ids"], ["cedar-market"])
        self.assertEqual(*(o["usd_per_kg_display"] for o in result["offers"]))

    def test_unmodeled_eligibility_holds_all_ranking(self):
        self.data["offers"][0]["promo"]["eligibility"] = "membership"
        result = inspect(self.data)
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(result["lowest_unit_price_ids"], [])
        self.assertEqual(result["offers"][1], {"id": "maple-market", "status": "REVIEW"})

    def test_currency_and_unit(self):
        self.data["offers"][0]["currency"] = "EUR"
        self.data["offers"][0]["unit"] = "l"
        self.assertEqual(len(inspect(self.data)["reasons"]), 2)

    def test_product_mismatch(self):
        self.data["offers"][0]["product"] = "steel-cut-oats"
        self.assertEqual(inspect(self.data)["lowest_unit_price_ids"], [])

    def test_duplicate_offer_id(self):
        self.data["offers"].append(copy.deepcopy(self.data["offers"][0]))
        with self.assertRaises(ValueError):
            inspect(self.data)

    def test_order_independent(self):
        report = inspect(self.data)
        self.data["offers"].reverse()
        self.assertEqual(report, inspect(self.data))

    def test_boolean_rejected(self):
        self.data["pack_count"] = True
        with self.assertRaises(ValueError):
            inspect(self.data)

    def test_invalid_promotion(self):
        self.data["offers"][0]["promo"]["bundle_cents"] = 600
        with self.assertRaises(ValueError):
            inspect(self.data)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"p": 0, "p": 1}', object_pairs_hook=unique)

    def test_cli_quantity_override(self):
        p = subprocess.run([sys.executable, "check.py", "demo.json", "--pack-count", "2"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["lowest_unit_price_ids"], ["maple-market"])

    def test_cli_bad_quantity(self):
        p = subprocess.run([sys.executable, "check.py", "demo.json", "--pack-count", "0"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(p.stdout)


if __name__ == "__main__":
    unittest.main()
