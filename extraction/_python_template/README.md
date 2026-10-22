# Python module template

Module structure for an integrated category; `extraction/pay/` is the reference implementation.

| File | Contents |
|---|---|
| `spec.py` | Questions, options and general prompt rules; interface labels (`LABELS`, optional `WARN` and `LISTS`) |
| `schema.py` | JSON schema and prompt built from `spec.py` |
| `risks.py` | Risk rules and evidence check |
| `extract.py` | Unified interface `extract(contract)` |
| `ids.py` | Mapping of internal codes to taxonomy IDs |
| `gold/` | Reference answers in JSON (format in `gold/README.md`) |

Interface labels are read by `extraction/common/display.py`, which gives every category the same layout; `tests/test_app_analysis.py` checks that every label refers to a defined question.
