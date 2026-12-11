# Prices shown on the website

Update the "Price now" column when something changes and tell Claude "update the prices on the site". The "Where" column says which page each one lives on.

## Bespoke Binding (bespoke-binding.html)

| Service | Price now | Note shown under the price |
|---|---|---|
| Heritage Editions: Wedding and Family Albums | Starting from 3,300 kr. | Each project is quoted individually based on scope and materials. |
| Fine Bindings: Exclusive Editions | Starting from 4,300 kr. | Each project is quoted individually based on scope and materials. |
| Contemporary Rebinding: Cover Replacement | Starting from 3,000 kr. | Each project is quoted individually based on scope and materials. |
| Restorations: Preservation of Antique Books | Pricing on consultation. | (none) |

Also on this page (not a price, but money-related): 50% deposit to begin the work, balance due on completion.

## Bespoke Boxes (bespoke-boxes.html)

| Service | Price now | Note shown under the price |
|---|---|---|
| Portfolios | Starting from 1,600 kr. | Each project is quoted individually based on scope and materials. |
| Slipcases | Starting from 2,300 kr. | Each project is quoted individually based on scope and materials. |
| Clamshell Boxes | Starting from 2,800 kr. | Each project is quoted individually based on scope and materials. |

## Personalise journey (personalise.html)

The brief at the end of the journey repeats the "starting from" figures above (albums 3,300 kr; portfolios 1,600 kr, slipcases 2,300 kr, clamshell boxes 2,800 kr). They live in `PJ_GUIDE` in build.py: change them there too when a price changes.

## Checked: these figures appear only on the pages above
The Shop ("From 75 kr", "From 90 kr") and Studio ("From 1,200 SEK", "From 1,500 SEK") pages have their own, separate prices.
