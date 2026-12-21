# AI-ECG clearance tracker

Public site: https://electrokarian.github.io/aiecg-tracker/ (GitHub Pages, branch `gh-pages`, deployed by `.github/workflows/pages.yml` on every push to main; `.github/workflows/refresh.yml` runs the weekly refresh on GitHub's cron).

Claude artifact copy: https://claude.ai/artifact/6LqskgmrjcftugRiuU6Ax9 (slug `2b42f1fc-1853-499c-93e9-b302e43241fa`, private to Mitchell; republish it from the same files after changes).

- `index.html` — the dashboard. Loads `data/clearances.json`, merges the artifact database collection `additions`, hides ids in `reviewed`, and on every visit queries openFDA for new 510(k)s under the ECG product codes since the ledger's last entry.
- `data/clearances.json` — curated baseline (FDA AI-enabled list ∩ ECG-signal cardiovascular codes, plus verified openFDA additions). Rebuilt by `scripts/build_dataset.py`, whose INCLUDE/EXCLUDE/OV dictionaries are the curation record.
- `data/fda_ai_list.json`, `data/openfda_510k.json` — raw source dumps used by the build.
- `scripts/refresh.py` — weekly: re-pulls both sources, rebuilds to a temp file, writes `data/candidates_<date>.json` with anything new. No LLM, network only.
- Scheduled task `aiecg-tracker-weekly` (Claude desktop app, Tuesdays 08:15) runs refresh.py, reviews candidates, writes confirmed AI-ECG clearances to the artifact db (`additions`), non-AI ones to `reviewed`, and stamps `meta/sync`.

Republish after editing: `publish_files` with slug above, `base_version` from `get_artifact`, files `index.html` and `data/clearances.json`.
