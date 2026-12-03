# Current Zero vs. Voltage Zero — Phase Angle & X/R Explainer

A small Streamlit app with sliders for load type (resistive / inductive /
capacitive), X/R ratio, and frequency. It shows:

- Voltage and current sine waves, with current-zero and voltage-zero
  crossings marked separately
- Phase angle and power factor, live
- A worst-case DC-offset fault current overlay, with the X/R-derived decay
  time constant
- A capacitor-bank trapped-voltage plot showing why the open gap sees
  roughly 2x peak system voltage after interruption

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

It'll open in your browser at `http://localhost:8501`. Everything updates
live as you move the sliders — no need to rerun anything.

## Companion write-up

[`ARTICLE.md`](ARTICLE.md) is the short write-up this app accompanies —
phase angle and power factor, why breakers always interrupt at current
zero, X/R and DC offset, and the capacitor-bank trapped-voltage mechanics.
