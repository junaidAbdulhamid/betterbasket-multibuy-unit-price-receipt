"""Compare supplied same-product pack prices and multibuy conditions offline."""
import argparse
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
OFFER_KEYS = {"id", "product", "currency", "unit", "pack_amount", "base_cents", "promo"}


def token(x):
    return isinstance(x, str) and ID.fullmatch(x) is not None


def bounded(x, minimum, maximum):
    return type(x) is int and minimum <= x <= maximum


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate JSON key: {k!r}")
        result[k] = v
    return result


def unit_price(cents_per_kg):
    # Convert exact fractional cents to display dollars only after comparison.
    return str((Decimal(cents_per_kg.numerator) /
                Decimal(cents_per_kg.denominator * 100)).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP))


def inspect(data):
    if not isinstance(data, dict) or set(data) != {"pack_count", "offers"}:
        raise ValueError("expected pack_count and offers")
    count, offers = data["pack_count"], data["offers"]
    if not bounded(count, 1, 100) or not isinstance(offers, list) or not 2 <= len(offers) <= 100:
        raise ValueError("expected 1–100 packs and 2–100 offers")
    ids, values, rows, reasons, products = set(), {}, [], set(), set()
    for row in offers:
        if (not isinstance(row, dict) or set(row) != OFFER_KEYS or not token(row["id"])
                or not token(row["product"]) or not token(row["currency"])
                or not token(row["unit"]) or not bounded(row["pack_amount"], 1, 1_000_000)
                or not bounded(row["base_cents"], 1, 1_000_000)):
            raise ValueError("malformed offer")
        rid = row["id"]
        if rid in ids:
            raise ValueError(f"duplicate offer id: {rid}")
        ids.add(rid)
        products.add(row["product"])
        p = row["promo"]
        if p is not None and (
            not isinstance(p, dict)
            or set(p) != {"min_packs", "bundle_cents", "eligibility"}
            or not bounded(p["min_packs"], 2, 100)
            or not bounded(p["bundle_cents"], 1, 100_000_000)
            or p["bundle_cents"] >= p["min_packs"] * row["base_cents"]
            or not token(p["eligibility"])
        ):
            raise ValueError("malformed or non-discount promotion")
        if row["currency"] != "USD":
            reasons.add(f"{rid}: unsupported currency")
        if row["unit"] not in ("g", "kg"):
            reasons.add(f"{rid}: unsupported unit")
        if p is not None and p["eligibility"] != "public":
            reasons.add(f"{rid}: promotion eligibility not modeled")
        if row["currency"] != "USD" or row["unit"] not in ("g", "kg") or (
            p is not None and p["eligibility"] != "public"
        ):
            rows.append({"id": rid, "status": "REVIEW"})
            continue
        amount_g = count * row["pack_amount"] * (1000 if row["unit"] == "kg" else 1)
        total = count * row["base_cents"]
        bundles = 0
        if p:
            bundles, remaining = divmod(count, p["min_packs"])
            total = bundles * p["bundle_cents"] + remaining * row["base_cents"]
        per_kg = Fraction(total * 1000, amount_g)
        values[rid] = per_kg
        rows.append({"id": rid, "status": "COMPUTED", "total_cents": total,
                     "mass_g": amount_g, "bundles_applied": bundles,
                     "usd_per_kg_display": unit_price(per_kg)})
    if len(products) != 1:
        reasons.add("different product IDs")
    lowest = []
    if not reasons:
        best = min(values.values())
        lowest = sorted(rid for rid, price in values.items() if price == best)
    return {"status": "REVIEW" if reasons else "COMPARABLE", "pack_count": count,
            "lowest_unit_price_ids": lowest, "reasons": sorted(reasons),
            "offers": sorted(rows, key=lambda x: x["id"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--pack-count", type=int)
    args = parser.parse_args()
    try:
        with args.fixture.open("rb") as handle:
            raw = handle.read(256_001)
        if len(raw) > 256_000:
            raise ValueError("fixture exceeds 256 kB")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if args.pack_count is not None:
            if not isinstance(data, dict) or "pack_count" not in data:
                raise ValueError("fixture must declare pack_count")
            data["pack_count"] = args.pack_count
        result = inspect(data)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(result["status"] == "REVIEW")


if __name__ == "__main__":
    sys.exit(main())
