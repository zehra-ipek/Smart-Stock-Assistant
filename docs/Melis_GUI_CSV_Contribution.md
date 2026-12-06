# Melis — Tkinter GUI and CSV Reporting Contribution

This contribution adds a Tkinter desktop interface and CSV report export to the existing STOKITO repository.

## Files added

- `desktop_app.py` — Tkinter GUI. It calls the existing `create_app(..., use_memory=False)` service/repository layer and uses the shared repository's `seed_initial_data` helper to create demo rows only when the owner account is absent.
- `csv_exporter.py` — Inventory and sales CSV export helpers (UTF-8 with BOM; semicolon delimiter).
- `tests/test_csv_exporter.py` — Focused unit tests for inventory CSV, sales CSV, and empty exports.
- `docs/melis_gui_csv_evidence/` — screenshots and fixture-based sample CSV outputs supporting the GUI/reporting contribution.

## Run from the repository root

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python desktop_app.py
```

The desktop app uses the existing MySQL configuration (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_NAME`). It prompts for the MySQL password if `DB_PASSWORD` is not set. Run the repository's `schema.sql` first and make sure MySQL Server is running.

Demo login seeded on an empty database:

- Email: `owner@stokito.local`
- Password: `1234`

## Run CSV exporter tests

```bash
python -m pytest -q tests/test_csv_exporter.py
```

The tests check the inventory CSV headers and sample values, the sales CSV receipt/line-item fields, UTF-8 BOM, semicolon delimiter, and header-only output when the input is empty.

## Integration boundary

Do not replace the repository's existing `app.py`, `config.py`, `schema.sql`, `requirements.txt`, service modules, or repository modules with copies from a separate archive. The desktop GUI imports and reuses those existing project modules. The only code files introduced by this contribution are `desktop_app.py`, `csv_exporter.py`, and `tests/test_csv_exporter.py`.

The screenshots are user-provided application evidence. CSV sample files are fixture-based test artifacts, not exports claimed to have been downloaded from the live MySQL database.
