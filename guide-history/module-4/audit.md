# Audit Trail — Module 4 (FinnacleDesk)

## Finish (Deploy), 2026-12-06T09:58:35Z
**Student said:** "make the changes in FinnacleDesk as well"
**Done:** Applied identical `decide_claim()` body from starters/module-4 to `claim_rules.py`. Added `APP_NOW=2026-12-09T09:00:00+05:30` to `.env` (was missing). Verified end-to-end: `uv run ask.py --receipt receipts/RC-14.png --as E012` then `uv run ask.py "Yes, file it" --as E012` returned "Approved automatically (AUTO-001)". 43/43 tests pass.
**Decision:** Both files updated and working.

## Finish (Deploy) — commit, 2026-12-06T09:58:35Z
**Student said:** "Please make sure guide-docs/guide-state.md and audit.md are up to date for both directories. Then run git add -A and check the staged files for keys with this one command, which prints file names only: git grep --cached -lE \"AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_\". Never open or search .env. If the command lists no files, show me the staged files, then commit with the message \"Module 4: deciding a claim in code\"."
**Done:** guide-state.md and audit.md updated in both directories. Running key check and commit.
