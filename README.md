# Multibuy Unit Price Receipt

Independent portfolio prototype inspired by BetterBasket’s competitive pricing and promotions products. Not affiliated or integrated. It uses entirely fictional offers and does not scrape, suggest prices, make purchases, or run a live marketplace.

“Two for $5” does not necessarily put $2.50 on a one-pack receipt. This offline comparison makes the assumed basket quantity and promotion conditions explicit before ranking supplied unit prices. It is a small audit receipt, not a claim that BetterBasket presently lacks quantity-aware pricing.

## Reproduce

Python 3.9+, standard library only:

```sh
python3 check.py demo.json
python3 check.py demo.json --pack-count 2
python3 -m unittest -v
```

- **One pack per offer:** Maple's multibuy is inactive, yielding $6.00/kg vs Cedar’s $5.60/kg. Cedar is lower.
- **Two packs per offer:** Maple's bundle activates, yielding $5.00/kg vs Cedar’s $5.60/kg. Maple is lower.

## Contract

Provide a UTF-8 JSON object with `pack_count` (positive whole packs, maximum 100) and `offers` (2–100 objects). Each offer names an `id`, a caller-certified matching `product`, `currency`, `unit`, positive integer `pack_amount`, positive integer `base_cents`, and `promo` (null or a valid discounted fixed bundle with `min_packs`, `bundle_cents`, and `eligibility`). The pack-count override models the same pack count at each market, not necessarily the same total mass: weights and checkout totals are printed explicitly. Public discount bundles repeat for every complete group; leftovers use the base price. Offers that do not meet that explicit assumption must not be represented as public bundles. Unsupported eligibility, currencies, units, and differing product IDs withhold the overall comparison. The caller certifies the offers are contemporaneous, repeatable and applicable to the same store/channel; this tool does not check timestamps, membership, offer caps, inventory, taxes, geographic validity, or product identity. Only USD and integer g/kg quantities are supported.

Receipts compare integer-cents/mass fractions before formatting to four decimal places; display rounding cannot decide a winner. Tied offers are all named. Exit 0 = comparable, 1 = review, 2 = invalid input.

## Research context

[BetterBasket](https://betterbasket.com/) describes grocery merchandising, promotion analysis, and competitive data; its [YC company page](https://www.ycombinator.com/companies/betterbasket) describes matching items across retailers. This prototype focuses on explaining a specific checkout assumption with a reproducible receipt, rather than matching real grocery items or estimating lift.
