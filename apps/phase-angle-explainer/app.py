"""
Phase Angle, X/R Ratio, and Capacitor Switching — an interactive companion
for mechanically-inclined breaker engineers.

Run with:
    pip install -r requirements.txt
    streamlit run app.py
"""

import numpy as np
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Current Zero vs. Voltage Zero", layout="wide")

st.title("Current Zero vs. Voltage Zero")
st.caption(
    "Drag the sliders and watch the voltage/current waveforms, the phase "
    "angle, the DC offset, and the capacitor-bank trapped-voltage buildup "
    "move together."
)

# ----------------------------------------------------------------------
# Sidebar controls
# ----------------------------------------------------------------------
st.sidebar.header("Circuit controls")

load_type = st.sidebar.radio(
    "Load type",
    ["Resistive", "Inductive (lagging current)", "Capacitive (leading current)"],
    index=1,
)

xr_ratio = st.sidebar.slider(
    "X/R ratio",
    min_value=0.0,
    max_value=50.0,
    value=5.0,
    step=0.1,
    help="Inductive reactance over resistance. Sets the phase angle and "
    "the DC-offset decay time constant.",
    disabled=(load_type == "Resistive"),
)

freq = st.sidebar.slider("System frequency (Hz)", 50, 60, 60)

show_dc_offset = st.sidebar.checkbox(
    "Show DC offset / fault current decay", value=True
)
show_cap_bank = st.sidebar.checkbox(
    "Show capacitor-bank trapped-voltage plot",
    value=(load_type.startswith("Capacitive")),
)

# ----------------------------------------------------------------------
# Core numbers
# ----------------------------------------------------------------------
omega = 2 * np.pi * freq

if load_type == "Resistive":
    theta_deg = 0.0
elif load_type.startswith("Inductive"):
    theta_deg = np.degrees(np.arctan(xr_ratio))  # current lags
else:
    theta_deg = -np.degrees(np.arctan(xr_ratio))  # current leads

theta_rad = np.radians(theta_deg)
power_factor = np.cos(theta_rad)
tau_s = (xr_ratio / omega) if xr_ratio > 0 else 0.0
tau_ms = tau_s * 1000.0

c1, c2, c3 = st.columns(3)
c1.metric("Phase angle (V to I)", f"{theta_deg:+.1f} deg")
c2.metric("Power factor", f"{power_factor:.3f}")
c3.metric("DC time constant (X/R / ω)", f"{tau_ms:.1f} ms")

# ----------------------------------------------------------------------
# Waveform plot
# ----------------------------------------------------------------------
n_cycles = 3
t = np.linspace(0, n_cycles / freq, 3000)

V = np.sin(omega * t)
I_steady = np.sin(omega * t - theta_rad)

fig = go.Figure()
fig.add_trace(
    go.Scatter(x=t * 1000, y=V, name="Voltage", line=dict(color="#e07b39", width=2))
)
fig.add_trace(
    go.Scatter(
        x=t * 1000,
        y=I_steady,
        name="Current (steady-state)",
        line=dict(color="#3b7de0", width=2),
    )
)

if show_dc_offset and xr_ratio > 0:
    # Worst-case DC offset: magnitude chosen so the fault current starts
    # at zero at t=0 (asymmetrical fault initiation), decaying with tau.
    i_dc0 = -I_steady[0]
    I_fault = I_steady + i_dc0 * np.exp(-t / tau_s)
    fig.add_trace(
        go.Scatter(
            x=t * 1000,
            y=I_fault,
            name="Current w/ DC offset (worst-case fault)",
            line=dict(color="#c0392b", width=2, dash="dot"),
        )
    )

# Mark current-zero crossings of the steady-state current
sign_changes = np.where(np.diff(np.sign(I_steady)) != 0)[0]
for idx in sign_changes:
    t_cross = t[idx] * 1000
    fig.add_vline(x=t_cross, line=dict(color="#3b7de0", width=1, dash="dash"))

# Mark voltage-zero crossings
v_sign_changes = np.where(np.diff(np.sign(V)) != 0)[0]
for idx in v_sign_changes:
    t_cross = t[idx] * 1000
    fig.add_vline(x=t_cross, line=dict(color="#e07b39", width=1, dash="dash"))

fig.update_layout(
    xaxis_title="Time (ms)",
    yaxis_title="Normalized amplitude",
    height=450,
    legend=dict(orientation="h", y=-0.2),
    margin=dict(t=20),
)

st.subheader("Voltage and current waveforms")
st.plotly_chart(fig, use_container_width=True)
st.caption(
    "Dashed orange lines = voltage-zero crossings (where the breaker is "
    "often assumed, incorrectly, to interrupt). Dashed blue lines = "
    "current-zero crossings (where it actually interrupts). For a "
    "resistive load these coincide; for inductive or capacitive loads "
    "they separate by the phase angle shown above."
)

# ----------------------------------------------------------------------
# Capacitor bank trapped-voltage plot
# ----------------------------------------------------------------------
if show_cap_bank:
    st.subheader("Capacitor bank: trapped charge and the recovery voltage")

    # Pick a current-zero near the middle of the window as the
    # interruption instant.
    mid_idx = len(t) // 2
    candidates = sign_changes[sign_changes > mid_idx - 200]
    t0_idx = candidates[0] if len(candidates) else sign_changes[-1]
    t0 = t[t0_idx]

    V_trapped = V[t0_idx]
    V_cap = np.where(t >= t0, V_trapped, np.nan)
    V_gap = np.where(t >= t0, V - V_trapped, np.nan)

    fig2 = go.Figure()
    fig2.add_trace(
        go.Scatter(
            x=t * 1000,
            y=V,
            name="Source voltage (keeps swinging)",
            line=dict(color="#e07b39", width=2),
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=t * 1000,
            y=V_cap,
            name="Capacitor voltage (trapped)",
            line=dict(color="#27ae60", width=2, dash="dash"),
        )
    )
    fig2.add_trace(
        go.Scatter(
            x=t * 1000,
            y=V_gap,
            name="Voltage across the open gap",
            line=dict(color="#8e44ad", width=3),
        )
    )
    fig2.add_vline(
        x=t0 * 1000,
        line=dict(color="gray", width=1, dash="dot"),
        annotation_text="breaker opens (current zero)",
    )
    fig2.update_layout(
        xaxis_title="Time (ms)",
        yaxis_title="Normalized amplitude",
        height=450,
        legend=dict(orientation="h", y=-0.2),
        margin=dict(t=20),
    )
    st.plotly_chart(fig2, use_container_width=True)

    peak_gap = np.nanmax(np.abs(V_gap))
    st.metric("Peak voltage across the gap (x system peak)", f"{peak_gap:.2f}")
    st.caption(
        "The capacitor is left holding whatever the source voltage was at "
        "the instant of interruption. As the source keeps swinging, the "
        "open gap sees the difference between the two — approaching 2x "
        "peak system voltage for a near-ideal capacitive load. If the "
        "contacts haven't opened far enough to withstand that, you get a "
        "restrike."
    )

st.divider()
st.caption(
    "Companion to the short write-up on current-zero interruption, phase "
    "angle, X/R ratio, and capacitor-bank switching."
)
