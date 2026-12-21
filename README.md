# DiffLens

Pre-commit & PR safety check: parses unified Git diffs, flags risky edits (SQL injection, async errors, null/loop risks), suggests targeted tests, and logs audit runs to SQLite.

## Links

- **Live Demo:** https://difflens-xfvn8nc7xd6clapp4zbjatz.streamlit.app/
- **GitHub Repository:** https://github.com/Pradhan-34/difflens

## Features

- Parses unified `git diff` inputs (paste custom diffs or choose from sample fixtures in `examples/`)
- Rule-based risk scoring (`HIGH` / findings breakdown) with suggested test cases
- SQLite audit log tracking run ID, diff hash, risk score, finding count, mode, and timestamp
- Automated smoke tests with `pytest`

## Note on Persistence

On free Streamlit Community Cloud hosting, the SQLite audit history (`difflens.db`) is ephemeral and may reset when the app sleeps or restarts.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run Tests

```bash
python -m pytest -v
```

