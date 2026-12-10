# The app (card browser, deck builder, game viewer, optimiser dashboard)

    pip install -r requirements.txt          # only needed for training the learned evaluator and running tests
    set PYTHONPATH=src                       # or: pip install -e .
    python -m ctcg.ui                        # opens http://127.0.0.1:8765     (Windows: double-click scripts\\run_app.bat)

It is a small local web server plus a page in your browser: nothing is installed beyond Python, nothing leaves your PC (it only listens on 127.0.0.1).

| Page | What you can do |
|---|---|
| **Cards** | Browse all 150 cards with their images; search names, rules text and traits; filter by type, colour, sellable; click a card for details. |
| **Deck Builder** | Pick 3 Legends, add cards to the main deck and sideboard (hover for the card image), move cards between them, see a live legality check (RAM limits per colour, copies, sizes, cost curve, sellable count). Save, load, delete, random deck (keeping your Legends), import/export JSON. Decks are saved in `data/decks/`. |
| **Game Viewer** | Pick two decks (saved or random) and two players (random, greedy, Monte Carlo, learned/tuned models), seed and who goes first; play a game and step through it: both boards (Gigs, Legends, Units with power, hands, Eddies), the full log, and with *explain decisions* the options the greedy agent weighed and their scores. |
| **Optimiser** | Start, stop and watch optimisation runs (format, agent, population, generations, gauntlet, matches, holdout, workers). Live chart of best/mean/holdout win rate, champion deck, report and log; **Open in Deck Builder** loads the champion. Runs are saved in `results/optim/<name>/` and can be resumed. |

Card images are read from `data/card_images/` (file names from the CSV's `image_file`; 733x1024 PNG). A card without an image shows a placeholder.

## Testing
`tests/test_ui.py` tests the server (cards, decks, games, optimiser start, error handling, path safety). `tests/ui/ui_smoke.js` drives the real page in a simulated browser (jsdom) - cards, deck builder, game viewer, optimiser - and is run by pytest when Node and jsdom are available (`cd tests/ui && npm install`). It does not replace looking at the page yourself: layout and appearance are untested.
