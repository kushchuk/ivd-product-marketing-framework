# Scripts

> All data these scripts produce or read in this repository is synthetic.

Python 3.9+, standard library only (`python3` on Mac/Linux, `python` on Windows).

| Script | What it does |
|---|---|
| `generate_sample_data.py` | Writes the synthetic sample store in `data/sample/` (deterministic) |
| `snapshot.py` | Period maths, store read and write, aggregation (sum, re-derive, refuse distinct) |
| `detect_resends.py` | Email export → newsletter block, with resend and batch-split detection |
| `product_match.py` | Links published content to product pages; interest per product area per period |
| `build_dashboard.py` | Snapshot store → one self-contained HTML dashboard, including the promotion-impact scorecard (`impact()`) |

```bash
python3 scripts/generate_sample_data.py
python3 scripts/snapshot.py aggregate data/sample 2026-01 2026-02 2026-03   # distinct counts come back null + needs_repull
python3 scripts/product_match.py data/sample 2026-01 2026-02 2026-03
python3 scripts/build_dashboard.py data/sample dashboard/index.html
```

In real use, the capture step (connectors, exports, manual inputs) replaces `generate_sample_data.py`. See [docs/08-ai-workflow.md](../docs/08-ai-workflow.md).
