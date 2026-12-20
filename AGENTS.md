# Working in quantlab

Research repo for a long-only XAUUSD 5-minute trend strategy, sized for one broker account:
$1,000, IC Markets Raw Spread, 0.01 lot = 1 oz, up to 2 oz, 1:20 margin. **Fixed-lot sizing is
intentional**; don't switch to %-of-equity sizing.

## Research protocol
- Before an experiment, state the hypothesis, what would disprove it and which decision the result
  could change. If no decision changes, reconsider whether the experiment is worth running.
- Prefer independent evidence over further tuning on familiar data. Consider execution realism,
  account survivability and whether the strategy's behaviour has a plausible economic explanation.
- Tune and decide on **2020–22 and 2023–25 only** (2023–25 weighs more).
- **Holdouts: 2019 and 2026.** `quantlab-rnd` skips them; don't run them (`--with-holdout NAME`) or
  quote their results unless the user asks. When one is run, update "Current holdouts" in
  [JOURNAL.md](JOURNAL.md), with the date. The explorer (the webapp) always shows them.
- [JOURNAL.md](JOURNAL.md) is for research only. Every experiment or strategy decision gets a short entry:
  the question, numbers, what they mean, decision, code commit, and the command to rerun it. Under the title
  goes the model that wrote it, e.g. `*Author: Opus 5.5*`: use your own name, and leave older labels as they
  are. Keep "Current results", "Configuration", "Current holdouts" (one row per version, no Explorer-refresh
  changelog prose) and "Open questions" (still-open items only; prune closed ones) up to date.
- Written study reports and raw CSV/JSON outputs go in `reports/studies/` (`reports/studies/raw/`). Leave
  `reports/baselines/` and `reports/research/` strictly for Explorer HTML/JSON outputs. Reproduction scripts
  in studies should load a frozen baseline stamp rather than `current.yaml`.
- Code changes (fixes, tests, tooling, docs) go in the commit message, not the journal. If one moves the
  results, add a row to the journal's "How the total got here".
- `configs/research/current.yaml` is the editable working config. All other YAML files in that folder
  are stamps. Never edit a stamp. Only stamp a new version when the user asks, with its hash in
  `tests/test_research_configs.py` and a journal entry.
- [GATES.md](GATES.md) describes each gate; keep it current when a gate or the config changes.

## Code rules
- Keep `quantlab-rnd` lean. Use existing commands or Python APIs for one-off studies and document
  how to rerun them in the report. Extend the CLI only for recurring needs shared across strategies.
- Timing: a decision at a bar's close fills at the next bar's close. Gates add no delay of their own
  and use no data after the bar's close.
  A new gate needs `configs/schema.py`, a case in `tests/test_gate_truncation.py` (which checks the second
  part), and a case in `tests/regression/test_golden.py`; keep `"canonical"` in `test_gate_truncation.py`
  aligned when `current.yaml` changes.
- Costs come from the config (`costs:`): commission, spread, overnight swap. Don't hard-code them.
- Run `./check.sh` before committing. The pre-commit hook runs it when code is staged (enable once per clone:
  `git config core.hooksPath .githooks`). Never bypass it with `--no-verify`.
  Update the golden file (`python tests/regression/test_golden.py --update`) only for an intended behaviour change,
  and say which one in the commit message.

Backtests use the config's OHLC `roots` (relative to the repo). Check warnings for missing weekdays
and intraday gaps. They can include market closures.

## Git
- Commit straight to `main` (no branches), and only when the user asks.
- No AI co-author or attribution lines in commit messages.

## Commands (repo root, venv active)
```
quantlab-rnd run --config src/quantlab/configs/research/current.yaml      # tuning periods
quantlab-rnd sweep --sweep my_sweep.yaml
quantlab-ui --port 8080                                                     # the explorer
quantlab-download --symbols XAUUSD --start 2026-12-14                        # new data
./check.sh
```
