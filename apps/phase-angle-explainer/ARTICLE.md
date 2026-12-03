# Current Zero vs. Voltage Zero: Phase Angle, X/R, and Capacitor Switching

*2026-12-03*

Circuit breakers interrupt current when it crosses zero — not when voltage does. The two line up perfectly only for a purely resistive load; for anything inductive or capacitive, they diverge, and that gap is exactly what makes capacitor-bank switching the hardest duty a breaker standard tests. The companion Streamlit app (`app.py` in this folder) lets you drag sliders for X/R ratio and load type and watch the gap move in real time.

## Two Sine Waves and a Phase Angle

Voltage and current are both sine waves at the same frequency but not necessarily at the same point in their cycle. The gap between them, measured in degrees, is the phase angle (θ). Power factor is simply cos(θ): 1.0 when the waves overlap perfectly, 0 when they're 90° apart.

- θ = 0°: purely resistive load, power factor = 1
- θ > 0°, current lagging: inductive load (motors, transformers, most of the grid)
- θ < 0°, current leading: capacitive load (capacitor banks, lightly loaded cables)

The standard memory aid is ELI the ICE man: in an inductor (L), voltage (E) leads current (I); in a capacitor (C), current (I) leads voltage (E).

## Why the Breaker Always Waits for Current Zero

A vacuum interrupter opens mechanically whenever it's told to, but the arc between the contacts doesn't actually clear until current reaches zero — there's no plasma left for the arc to feed on at that instant, so it extinguishes and the gap starts recovering its insulating strength within microseconds.

Where that current zero lands relative to the voltage waveform depends entirely on the load:

- **Resistive load:** current and voltage cross zero together, so interruption happens right as voltage is also near zero — the easiest case.
- **Inductive load:** current lags voltage, so current zero lands close to a voltage peak. The arc extinguishes while the system is still "leaning in," but inductance also slows the DC offset's decay, which is section 3's subject.
- **Capacitive load:** current leads voltage by close to 90°, so current zero also lands almost exactly at a voltage peak — except now the capacitor is left holding that peak voltage as a trapped charge. That's the setup for section 4.

The one thing current-zero interruption never does is wait for the voltage to be convenient. The arc doesn't know or care what the voltage is doing — it only cares whether it has current to sustain it.

## X/R Ratio and the DC Offset

X/R is the ratio of a circuit's inductive reactance to its resistance. It sets the steady-state phase angle (θ = arctan(X/R)) between voltage and current, but it has a second, separate effect that matters even more during a fault: it controls how much DC offset rides on top of the fault current, and how fast that offset decays.

When a fault starts, current can't jump instantly to match where a purely sinusoidal AC current "should" be — physics demands continuity. The mismatch shows up as a decaying DC component added onto the AC waveform, with decay time constant:

```
τ = (X/R) / ω
```

A higher X/R means a longer time constant, so the DC offset lingers for more cycles, which can:

- Push the first clean current-zero crossing out further than the breaker's rated interrupting time assumes
- Raise the peak and asymmetrical RMS current the breaker sees at contact parting above the symmetrical rating

That's why IEEE C37.04 (and IEC 62271-100) use a standard reference time constant of 45 ms, corresponding to an X/R of 17 — a general baseline, not a generation-specific value. Applications electrically closer to generators typically run a materially higher X/R, which is why generator circuit breakers are tested separately under IEEE C37.013 against a longer time constant (up to 133 ms); a system with a higher X/R than the breaker was tested for still needs a derating review.

## Capacitor Bank Switching: The Worst Case

Capacitor banks are the hardest switching duty for exactly the reason section 1 set up: current leads voltage by close to 90°, so current zero lands right at a voltage peak.

1. The contacts part and draw an arc.
2. As current falls toward zero, the arc extinguishes — same mechanism as any other interruption.
3. Because current leads voltage by ~90°, that current zero coincides with the source voltage at its peak. The capacitor is left holding that peak voltage as a trapped DC charge, with nowhere to discharge to.
4. Over the next half-cycle, source voltage swings from +peak to −peak while the capacitor side stays parked at +peak. Voltage across the open gap grows from zero toward roughly 2× peak system voltage.
5. If the contacts have opened far enough by then to withstand that stress, the bank stays safely disconnected. If not, the gap breaks down — a restrike — which can drive a high-frequency inrush and, in the worst case, escalate into even higher voltages on successive restrikes.

This is why C37.09 and IEC 62271-100 define dedicated capacitive-switching test duties and restrike-performance classes, separate from the general interrupting-duty tests.

## Takeaway and the Companion App

The short version: interruption is always at current zero; what differs by load type is where that current zero lands relative to voltage, and capacitive loads land it in the worst possible place. The companion Streamlit app in this folder lets you set the X/R ratio and load type with sliders and watch the voltage/current waveforms, the phase angle, the DC offset decay, and the capacitor-bank trapped-voltage buildup update live.
