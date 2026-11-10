"""
University Course: Intelligent Information Services
Project: Synthetic Electrocardiogram (ECG) Signal Generator
Authors: Filippo Bascetta, Monika Mazella, Dominika Kiejdo

Milestone 1 Laboratory Prototype:
Clean, essential, and biologically grounded ECG waveform synthesis.
"""

import streamlit as st
import numpy as np
import plotly.graph_objects as go
import pandas as pd

# Page Configuration
st.set_page_config(
    page_title="ECG Signal Simulator | IIS Project",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Clean, professional styling - fixing dark/light contrast bugs
st.markdown("""
<style>
    /* Clean typography */
    .main-title {
        font-size: 1.6rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin-bottom: 2px;
    }
    .header-sub {
        font-size: 0.88rem;
        color: #8892b0;
        margin-bottom: 20px;
    }
    /* Stat cards */
    .stat-card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 8px;
        padding: 12px 16px;
        text-align: center;
    }
    .stat-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #8892b0;
        margin-bottom: 4px;
    }
    .stat-val {
        font-size: 1.4rem;
        font-weight: 700;
        color: #64ffda;
    }
    .stat-desc {
        font-size: 0.72rem;
        color: #a8b2d1;
    }
</style>
""", unsafe_allow_html=True)

# App Header
st.markdown('<div class="main-title">Interactive ECG Signal Generator</div>', unsafe_allow_html=True)
st.markdown('<div class="header-sub"><b>Intelligent Information Services</b> &bull; Milestone 1 &bull; Filippo Bascetta, Monika Mazella, Dominika Kiejdo</div>', unsafe_allow_html=True)

# -----------------------------------------------------------------
# 1. PRESETS BAR (Click & Show instantly)
# -----------------------------------------------------------------
st.write("**Quick Presets:**")
p_col1, p_col2, p_col3, p_col4 = st.columns(4)

preset = "custom"
if "tone_val" not in st.session_state:
    st.session_state.tone_val = 0.50
if "av_val" not in st.session_state:
    st.session_state.av_val = 160
if "noise_val" not in st.session_state:
    st.session_state.noise_val = 0.01

if p_col1.button("Normal Sinus (72 BPM)"):
    st.session_state.tone_val = 0.50
    st.session_state.av_val = 160
    st.session_state.noise_val = 0.01

if p_col2.button("Bradycardia (52 BPM)"):
    st.session_state.tone_val = 0.15
    st.session_state.av_val = 160
    st.session_state.noise_val = 0.01

if p_col3.button("Tachycardia (110 BPM)"):
    st.session_state.tone_val = 0.85
    st.session_state.av_val = 150
    st.session_state.noise_val = 0.01

if p_col4.button("1st Degree AV Block"):
    st.session_state.tone_val = 0.50
    st.session_state.av_val = 250
    st.session_state.noise_val = 0.01

# -----------------------------------------------------------------
# 2. ESSENTIAL PARAMETERS SIDEBAR (ONLY 3 SLIDERS!)
# -----------------------------------------------------------------
st.sidebar.header("Key Controls")

tone = st.sidebar.slider(
    "Autonomic Tone (tone)",
    min_value=0.0,
    max_value=1.0,
    value=float(st.session_state.tone_val),
    step=0.05,
    help="Controls heart rate: 0.0 = Parasympathetic (Slow / Vagal), 1.0 = Sympathetic (Fast / Stress)"
)

av_delay_ms = st.sidebar.slider(
    "AV Nodal Delay (ms)",
    min_value=110,
    max_value=280,
    value=int(st.session_state.av_val),
    step=10,
    help="Conduction time between atria (P wave) and ventricles (QRS). Normal is 120-200 ms; >200 ms is AV Block."
)

noise = st.sidebar.slider(
    "Electrode / Muscle Noise",
    min_value=0.0,
    max_value=0.10,
    value=float(st.session_state.noise_val),
    step=0.01,
    help="Adds slight physiological baseline fluctuation"
)

grid_theme = st.sidebar.radio(
    "Monitor Style",
    ["Hospital Bedside (Dark)", "Clinical ECG Paper (Pink)"],
    index=0
)

# -----------------------------------------------------------------
# 3. MATHEMATICAL SIMULATION ENGINE
# -----------------------------------------------------------------
duration_sec = 4.0
fs = 250
dt = 1.0 / fs
n_samples = int(duration_sec * fs)
t = np.linspace(0, duration_sec, n_samples)

# Autonomic division
S = tone
P = 1.0 - tone

# Net SA current & heart rate
I_net = 0.8 + 1.2 * S - 0.5 * P
estimated_hr = int(I_net * 60)

# Pacemaker integrate-and-fire
v_sa = 0.0
spikes = []
for cur_t in t:
    v_sa += dt * I_net
    if v_sa >= 1.0:
        spikes.append(cur_t)
        v_sa = 0.0

# Gaussian superposition (P, QRS, T)
def gaussian(time_array, center, width, amp):
    return amp * np.exp(-((time_array - center) ** 2) / (2.0 * (width ** 2)))

ecg = np.zeros(n_samples)
delay_qrs_sec = av_delay_ms / 1000.0

for s in spikes:
    # P wave
    ecg += gaussian(t, center=s + 0.06, width=0.025, amp=0.15)
    # QRS complex
    t_qrs = s + delay_qrs_sec
    ecg += gaussian(t, center=t_qrs - 0.015, width=0.010, amp=-0.15)
    ecg += gaussian(t, center=t_qrs,         width=0.012, amp=1.00)
    ecg += gaussian(t, center=t_qrs + 0.015, width=0.015, amp=-0.25)
    # T wave
    ecg += gaussian(t, center=s + 0.38, width=0.060, amp=0.30)

if noise > 0:
    np.random.seed(123)
    ecg += np.random.normal(0, noise, n_samples)

# -----------------------------------------------------------------
# 4. POLISHED STAT CARDS (NO WHITE-BOX BUG)
# -----------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Heart Rate</div>
        <div class="stat-val">{estimated_hr} BPM</div>
        <div class="stat-desc">{'Bradycardia' if estimated_hr < 60 else 'Tachycardia' if estimated_hr > 100 else 'Normal Sinus'}</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Autonomic Balance</div>
        <div class="stat-val">S:{S:.2f} | P:{P:.2f}</div>
        <div class="stat-desc">Tone: {tone:.2f}</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    status_pr = "Normal" if av_delay_ms <= 200 else "1st Deg Block!"
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">PR Interval (AV Delay)</div>
        <div class="stat-val">{av_delay_ms} ms</div>
        <div class="stat-desc">{status_pr}</div>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Sampling Standard</div>
        <div class="stat-val">{fs} Hz</div>
        <div class="stat-desc">25 mm/s Calibrated</div>
    </div>
    """, unsafe_allow_html=True)

st.write("") # spacing

# -----------------------------------------------------------------
# 5. GORGEOUS CALIBRATED ECG PLOT
# -----------------------------------------------------------------
fig = go.Figure()

if grid_theme == "Hospital Bedside (Dark)":
    bg_color = "#050d0a"
    line_color = "#00e676"
    major_grid = "rgba(0, 230, 118, 0.20)"
    minor_grid = "rgba(0, 230, 118, 0.06)"
    text_c = "#a8b2d1"
else:
    bg_color = "#fff5f5"
    line_color = "#b71c1c"
    major_grid = "rgba(229, 57, 53, 0.25)"
    minor_grid = "rgba(229, 57, 53, 0.10)"
    text_c = "#37474f"

# 1 mV calibration pulse at start
fig.add_shape(
    type="line", x0=0.05, y0=0.0, x1=0.05, y1=1.0,
    line=dict(color=line_color, width=1.8, dash="dot")
)
fig.add_shape(
    type="line", x0=0.05, y0=1.0, x1=0.15, y1=1.0,
    line=dict(color=line_color, width=1.8, dash="dot")
)
fig.add_shape(
    type="line", x0=0.15, y0=1.0, x1=0.15, y1=0.0,
    line=dict(color=line_color, width=1.8, dash="dot")
)

# ECG Trace
fig.add_trace(go.Scatter(
    x=t,
    y=ecg,
    mode='lines',
    line=dict(color=line_color, width=2.0),
    name='Lead II ECG'
))

fig.update_layout(
    title=dict(
        text=f"Lead II ECG Monitor &mdash; {estimated_hr} BPM &bull; Standard Calibration (25 mm/s, 10 mm/mV)",
        font=dict(size=14, color=text_c)
    ),
    xaxis=dict(
        title="Time (seconds)",
        range=[0, duration_sec],
        dtick=0.20,          # 0.20 s = 5mm large box
        gridcolor=major_grid,
        zerolinecolor=major_grid,
        showgrid=True
    ),
    yaxis=dict(
        title="Amplitude (mV)",
        range=[-0.6, 1.5],
        dtick=0.50,          # 0.50 mV = 5mm large box
        gridcolor=major_grid,
        zerolinecolor=major_grid,
        showgrid=True
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor=bg_color,
    height=440,
    margin=dict(l=40, r=30, t=50, b=40)
)

st.plotly_chart(fig, use_container_width=True)

# -----------------------------------------------------------------
# 6. MINIMAL EXPORT & LAB NOTE
# -----------------------------------------------------------------
exp_col1, exp_col2 = st.columns([3, 1])

with exp_col1:
    st.caption("Theoretical model: Single-compartment pacemaker integration coupled to linear Gaussian wave superposition: $ECG(t) = P(t) + QRS(t) + T(t)$.")

with exp_col2:
    df_export = pd.DataFrame({"time_sec": np.round(t, 4), "lead_II_mV": np.round(ecg, 4)})
    st.download_button(
        label="Export Signal (CSV)",
        data=df_export.to_csv(index=False).encode('utf-8'),
        file_name=f"ecg_lead_II_{estimated_hr}bpm.csv",
        mime="text/csv",
        use_container_width=True
    )
