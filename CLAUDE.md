# CapView: project notes for Claude Code

## What this is
CapView is a startup cap table, term sheet and exit simulator for Indian users. People enter a startup's data and get results on screen plus a downloadable PDF report and an Excel workbook. Its main selling point is the comparison of two term sheets.

## Structure
- The whole site lives in one self-contained file: `index.html` (HTML, CSS and JavaScript inline). No build step, no framework.
- `preview.jpg` is the 1200 × 630 picture shown when the link is shared. It has to be a separate file, because social networks do not read pictures inside the page.
- `tests/` holds the checks (see How to test). The site does not use it.
- Hosted on GitHub Pages (Settings → Pages → Deploy from a branch → main → /(root)).
- External scripts load only from cdnjs, on the first click of a download button (`need()`): ExcelJS for Excel, html2pdf.js for the PDF report.

## Inputs
- Company at founding: name, founders and their shares, ESOP pool %, liquidation seniority.
- Mentors/advisors: stake % and when granted.
- SAFEs and convertible notes: amount, valuation cap (post-money or pre-money), discount, interest and months for a note, and the round they convert in (it may be a round that is not added yet).
- Funding rounds: pre-money, ESOP pool target %, one or more investors with amounts, liquidation preference multiple, participating.
- Exit value slider and "ESOP pool given out" (options never given out are cancelled).
- Two offers for the next round (or in place of an existing round), and the valuation planner (raise, founders keep, ESOP pool).

## Outputs
- Summary cards, Ownership, Round Economics, Exit Waterfall, How It Works.
- Two Offers: a one-line verdict, what the founders get by sale price (chart and table), the terms side by side, warnings for each offer, and a button that adds an offer as a round.
- What Valuation Do You Need: the lowest pre-money at which the founders keep a chosen %.
- Hero donut and "pizza story" at the top update live; hovering or tapping a slice shows name, stake, shares and value.
- PDF: 3 pages for an ordinary company, plus a page for the offers. `reportPager` carries anything longer on to extra pages and never splits a small table. Each page is drawn on its own.
- Excel: live formulas everywhere (Inputs, Cap table, Rounds, Exit, Offers, SAFE math). Blue cells are inputs. `sheetCalc` works the formulas out in the browser, so the file also shows its numbers in previews.

## How the numbers work
- `compute(state)` is the one model. It takes any state, so the offers and the planner run it on copies.
- `solveRound` finds the price when SAFEs and notes convert and the pool is topped up together. It starts from a high price and switches each holder between cap and discount until nothing changes; that is the exact answer, not an estimate. The Excel file repeats the same steps.
- The new investor always gets investment ÷ post-money. SAFEs, notes and the pool top-up dilute only the existing owners.
- A post-money cap is divided by the shares before the round plus all SAFE and note shares; a pre-money cap by the shares before the round plus the new pool shares.
- The same investor name in two places is the same shareholder. Shares from each round stay separate blocks ("lots") in the exit, because each round decides on its own whether to convert.
- `waterfall`: blocks convert in order of preference per share, the smallest first.
- SAFEs and notes get the terms of the round they convert in. Their preference is the money put in (plus interest on a note).

## Decisions already made (keep these)
- Opens with a worked example (Example SaaS startup), or with the user's own numbers if they typed some before. "Clear & Enter My Own" empties it; "Reset to Example" restores it. Both ask first when there are user numbers to lose. Example vs user data is labelled.
- The example keeps its numbers: founders own 41.7% after Series B. Its two offers show a higher valuation with a 2x preference losing to a lower one with 1x below a ₹1,212 crore sale.
- "Get My Results" scrolls to the top and highlights the donut.
- Light and dark mode via a toggle in the nav; theme remembered in localStorage.
- The user's numbers are saved in their own browser only (localStorage `capview-numbers-v1`, read back field by field through `clean()`). Nothing is uploaded; the example is never saved.
- Limits (20% for a mentor, 60% for an ESOP pool, 80% for a discount) are always said on screen, never applied silently.
- Tables fit the screen: rounds run across the top, and phones drop the less important columns. On phones a bar keeps "Founders own x%" in view while typing.
- Sticky nav: section links scroll with an offset so headings aren't hidden on phones; "Open Simulator" shortens to "Simulator" on small screens.
- "Learn the Concepts" uses fixed round numbers and is not linked to the simulator.
- Footer line: "No founders were harmed in the making of this website. Diluted, maybe."
- Plain, simple English in all UI text. Indian number formatting (₹, crore, lakh).
- The comparison states what the numbers say. It never tells the user which offer to sign, and it points to board seats, veto rights and a lawyer.

## Roadmap (agreed next steps)
1. A better link: `capview` in place of `cap-table-test`, with the old link forwarding to the new one.
2. Real cap tables of famous Indian startups (Zomato, Nykaa, Swiggy, Lenskart…) rebuilt from their DRHPs' "history of share capital", with sources and a "reconstructed from public data" label, plus a "build from any DRHP" upload.
3. "What are my ESOPs worth?" calculator for employees (reuses the exit waterfall; Indian tax at exercise and sale).

## How to test
Run `python3 tests/run.py` before every release. It needs Playwright for Python, openpyxl, LibreOffice, and the two libraries plus the fonts from npm in one folder:
`npm install exceljs@4.4.0 html2pdf.js@0.10.1 @fontsource/instrument-sans @fontsource/instrument-serif`, then `CAPVIEW_LIBS=/path/to/node_modules`.
- `model`: random companies against a separate calculation (`tests/independent.py`, prices by bisection, exits by trying each choice).
- `offers`: the verdict and the planner against the same separate calculation.
- `page`: uses the page like a person: clearing, typing, SAFEs, adding an offer, saving, reloading, names that look like code.
- `report`: PDFs with 0 to 12 rounds; nothing may touch the footer or leave the page.
- `excel`: every formula recalculated by LibreOffice, before and after changing the blue cells.
Then look at it yourself: light and dark mode, and a phone width of about 390px with no sideways scrolling.
When a mistake is found, add a check for it here first, then fix it.
After a change, raise `capview-version` in the page head, so it is easy to see which version is live.
