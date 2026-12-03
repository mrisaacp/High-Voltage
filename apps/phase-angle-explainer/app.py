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

ARTICLE_URL = (
    "https://github.com/mrisaacp/High-Voltage/blob/main/"
    "apps/phase-angle-explainer/ARTICLE.md"
)
ref_col, _ = st.columns([1, 3])
with ref_col:
    st.link_button(
        "📄 Reference: read the companion write-up",
        ARTICLE_URL,
        use_container_width=True,
    )

# ----------------------------------------------------------------------
# Sidebar controls
# ----------------------------------------------------------------------
st.sidebar.link_button(
    "📄 Reference write-up", ARTICLE_URL, use_container_width=True
)
st.sidebar.divider()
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

parting_cycles = st.sidebar.slider(
    "Contact parting time (cycles after fault starts)",
    min_value=0.5,
    max_value=2.5,
    value=2.0,
    step=0.25,
    help="How many AC cycles after the fault begins the contacts actually "
    "start to part — sensing + relay + mechanism travel time. Real "
    "breakers typically need 1.5-3 cycles.",
    disabled=not (load_type.startswith("Inductive") and show_dc_offset and xr_ratio > 0),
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

# Asymmetry at the moment of interruption (inductive faults only) — computed
# once here and reused by both the phasor diagram and the breaker-impact
# write-up below.
asym_factor = None
dc_remaining = None
if load_type.startswith("Inductive") and xr_ratio > 0 and show_dc_offset:
    t_open = parting_cycles / freq
    zero_times = t[sign_changes]
    later = zero_times[zero_times >= t_open]
    t_interrupt = later[0] if len(later) else zero_times[-1]
    i_dc0 = -I_steady[0]
    dc_remaining = abs(i_dc0 * np.exp(-t_interrupt / tau_s))
    asym_factor = np.sqrt(1 + 2 * dc_remaining**2)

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
# Phasor (vector) diagram
# ----------------------------------------------------------------------
st.subheader("Voltage and current as vectors")

angle_v = 0.0
angle_i = -theta_deg  # lagging (inductive) rotates behind V; leading ahead

phasor_fig = go.Figure()
phasor_fig.add_trace(
    go.Scatterpolar(
        r=[0, 1],
        theta=[angle_v, angle_v],
        mode="lines+markers",
        marker=dict(size=[0, 10], symbol="circle"),
        line=dict(color="#e07b39", width=4),
        name="Voltage (V)",
    )
)
phasor_fig.add_trace(
    go.Scatterpolar(
        r=[0, 1],
        theta=[angle_i, angle_i],
        mode="lines+markers",
        marker=dict(size=[0, 10], symbol="circle"),
        line=dict(color="#3b7de0", width=4),
        name="Current, steady-state (I)",
    )
)
# Small arc sweeping the phase angle between the two vectors
arc_theta = np.linspace(angle_v, angle_i, 30)
phasor_fig.add_trace(
    go.Scatterpolar(
        r=[0.3] * len(arc_theta),
        theta=arc_theta,
        mode="lines",
        line=dict(color="#888888", width=1, dash="dot"),
        name=f"Phase angle ({theta_deg:+.1f} deg)",
    )
)

peak_gap_est = None
if load_type.startswith("Capacitive") and xr_ratio > 0:
    # Trapped voltage at the current-zero nearest interruption is
    # sin(theta_rad); the gap's worst-case stress is the distance from
    # that trapped value to the far side of the source's swing (+/-1).
    peak_gap_est = 1.0 + abs(np.sin(theta_rad))

if asym_factor is not None:
    phasor_fig.add_trace(
        go.Scatterpolar(
            r=[0, asym_factor],
            theta=[angle_i, angle_i],
            mode="lines+markers",
            marker=dict(size=[0, 12], symbol="circle"),
            line=dict(color="#c0392b", width=4, dash="dot"),
            name="Current the VI must clear (incl. DC offset)",
        )
    )
elif peak_gap_est is not None:
    phasor_fig.add_trace(
        go.Scatterpolar(
            r=[0, peak_gap_est],
            theta=[angle_v, angle_v],
            mode="lines+markers",
            marker=dict(size=[0, 12], symbol="circle"),
            line=dict(color="#8e44ad", width=4, dash="dot"),
            name="Peak voltage across the gap (trapped charge)",
        )
    )

max_r = max(asym_factor or 0, peak_gap_est or 0, 1.0)
phasor_fig.update_layout(
    polar=dict(
        radialaxis=dict(range=[0, max(1.2, max_r * 1.15)], showticklabels=True),
        angularaxis=dict(direction="counterclockwise", rotation=0),
    ),
    height=450,
    legend=dict(orientation="h", y=-0.15),
    margin=dict(t=20),
)
st.plotly_chart(phasor_fig, use_container_width=True)

if asym_factor is not None:
    st.caption(
        "Orange = voltage, blue = steady-state current, separated by the "
        f"phase angle (dotted arc). The dashed red vector is the "
        f"**same current, lengthened to {asym_factor:.2f}x** by the DC "
        "offset still present when the contacts actually part — that "
        "extra length is current the vacuum interrupter has to clear on "
        "top of the symmetrical duty it was sized for from the phase "
        "angle alone. A bigger X/R ratio or a faster parting time stretch "
        "this vector further."
    )
elif peak_gap_est is not None:
    st.caption(
        "Orange = voltage, blue = current, separated by the phase angle "
        "(dotted arc). Capacitive switching doesn't add extra *current* — "
        "the dashed purple vector instead shows the **peak voltage across "
        f"the open gap, {peak_gap_est:.2f}x system peak**, from the charge "
        "trapped on the capacitor at the current zero. That's the "
        "equivalent 'offset' stress for this load type: it lands on the "
        "voltage the gap has to withstand, not on the current the VI "
        "clears. The closer the phase angle gets to 90°, the closer this "
        "stretches toward 2x."
    )
else:
    st.caption(
        "Orange = voltage, blue = current, separated by the phase angle "
        "(dotted arc). For resistive loads the two overlap completely. "
        "Switch to an inductive load with DC offset on, or a capacitive "
        "load, to see a third vector showing where the extra stress "
        "lands."
    )

# ----------------------------------------------------------------------
# What this actually means for the breaker
# ----------------------------------------------------------------------
st.subheader("What this means for the breaker")

if load_type == "Resistive":
    st.info(
        "Voltage and current cross zero together, so there's no separation "
        "to worry about. The breaker opens right at a current (and "
        "voltage) zero, there's no DC offset to size an asymmetrical "
        "rating around, and the gap's recovery voltage just follows the "
        "source — no trapped charge, no escalation. This is the easy case."
    )
elif load_type.startswith("Inductive") and xr_ratio > 0:
    if show_dc_offset:
        st.warning(
            f"At X/R = {xr_ratio:.1f}, the DC offset decays with a "
            f"{tau_ms:.1f} ms time constant. If contacts don't start to "
            f"part until {parting_cycles:.2f} cycles "
            f"({parting_cycles / freq * 1000:.1f} ms) after the fault "
            f"begins, the breaker still has to clear about "
            f"**{dc_remaining * 100:.0f}% of peak AC** as leftover DC on "
            f"top of the AC component at the moment it actually "
            f"interrupts — roughly a **{asym_factor:.2f}x asymmetry "
            f"factor** over the symmetrical current. That's the whole "
            f"reason breakers carry a separate asymmetrical interrupting "
            f"rating (ANSI/IEEE C37.04 / C37.010): a unit sized only for "
            f"the symmetrical fault current can fail to clear a fast, "
            f"high-X/R fault even though the symmetrical rms current looks "
            f"fine on paper. Higher X/R (bigger transformers/generators, "
            f"stiffer sources) and faster contact parting both push this "
            f"number up."
        )
    else:
        st.info(
            "Turn on **Show DC offset / fault current decay** to see how "
            "this X/R ratio translates into asymmetrical interrupting duty "
            "— the number that actually drives breaker sizing."
        )
else:  # Capacitive
    st.warning(
        "With a leading-current load, the breaker interrupts near a "
        "current zero and leaves the capacitor holding whatever the "
        "source voltage was at that instant (see the plot below). If the "
        "contact gap hasn't opened far enough to withstand the resulting "
        "recovery voltage, it restrikes — and each restrike re-traps an "
        "even higher voltage, classically escalating roughly 1x -> 3x -> "
        "5x system peak across successive half-cycles. That's why "
        "capacitor-bank switching gets its own duty rating (IEEE C37.04 "
        "'C1'/'C2' definite-purpose ratings) instead of being treated like "
        "a generic load."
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

    st.markdown("**If the gap can't hold that — restrike voltage escalation**")
    esc_cols = st.columns(3)
    for col, label, mult in zip(
        esc_cols, ["1st restrike", "2nd restrike", "3rd restrike"], [1, 3, 5]
    ):
        col.metric(label, f"~{mult}x peak")
    st.caption(
        "Classic capacitor-bank restrike escalation: each failed "
        "interruption re-traps a higher voltage, roughly stepping up by "
        "2x peak each time. This is the textbook pattern, not a "
        "simulation of your specific bank — actual escalation depends on "
        "contact travel speed, system damping, and any surge-arrester "
        "clamping — but it's why capacitive switching duty (restrikes "
        "assumed not to happen, by design margin) matters so much more "
        "than it would for a resistive or inductive load of the same "
        "current."
    )

st.divider()
st.caption(
    f"Companion to the short write-up on current-zero interruption, phase "
    f"angle, X/R ratio, and capacitor-bank switching: [{ARTICLE_URL}]"
    f"({ARTICLE_URL})"
)
