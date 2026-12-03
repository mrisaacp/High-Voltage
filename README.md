# High-Voltage

Work-related Python/Streamlit apps and tools.

## Structure

Each app lives in its own folder under `apps/`, with its own
`requirements.txt` and `README.md` so it can be run independently:

```
apps/
  phase-angle-explainer/   # X/R ratio, phase angle, current-zero vs. voltage-zero,
                            # capacitor-bank trapped-voltage visualization
    app.py
    requirements.txt
    README.md
```

To run any app:

```bash
cd apps/<app-name>
pip install -r requirements.txt
streamlit run app.py
```

## Adding a new app

1. Create a new folder under `apps/` named for the app.
2. Give it its own `app.py`, `requirements.txt`, and a short `README.md`.
3. Keep dependencies scoped to that folder's `requirements.txt` rather than
   a shared one, since different apps may need different package versions.
