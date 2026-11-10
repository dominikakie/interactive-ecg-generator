"""
Course: Intelligent Information Services
Project: Interactive ECG Signal Generator
Authors: Filippo Bascetta, Monika Mazella, Dominika Kiejdo

Milestone 1 MVP:
- Real-time continuous ECG waveform generation
- Extends the baseline Gaussian formulation (P, Q, R, S, T)
- Integrates Sinoatrial (SA) node membrane potential dynamics
- Live scrolling oscilloscope animation (moving graph at 25 mm/s)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation

# ==========================================
# 1. PHYSIOLOGICAL MODEL PARAMETERS
# ==========================================
FS = 250               # Sampling frequency (Hz): 250 samples/second
WINDOW_SEC = 4.0       # Visible time window on screen (seconds)
BUFFER_SIZE = int(FS * WINDOW_SEC)

# Sinoatrial (SA) Node Pacemaker State
V_sa = 0.0             # Membrane potential
V_threshold = 1.0      # Action potential threshold
V_reset = 0.0          # Reset potential following depolarization

# Autonomic Tone: tone in [0.0, 1.0]
# 0.0 = Parasympathetic dominance (Bradycardia, ~50 BPM)
# 1.0 = Sympathetic dominance (Tachycardia, ~115 BPM)
TONE = 0.50            # Baseline normal sinus rhythm (~72 BPM)

# Signal buffers for the scrolling display
time_buffer = np.linspace(-WINDOW_SEC, 0, BUFFER_SIZE)
ecg_buffer = np.zeros(BUFFER_SIZE)

# Depolarization spike timestamps
spike_history = []
current_time = 0.0
dt = 1.0 / FS

# ==========================================
# 2. GAUSSIAN MORPHOLOGY DEFINITION
# ==========================================
def gaussian_wave(t, center, width, amplitude):
    """Generates a Gaussian bell curve representing an ECG wave component."""
    return amplitude * np.exp(-((t - center) ** 2) / (2 * (width ** 2)))

def calculate_ecg_sample(t_now, spikes):
    """
    Computes the composite Lead II ECG potential at timestamp t_now
    by summing P, Q, R, S, and T deflections triggered by active heartbeats.
    """
    val = 0.0
    for t_spike in spikes:
        # P wave (Atrial Depolarization)
        val += gaussian_wave(t_now, center=t_spike + 0.06, width=0.025, amplitude=0.15)
        
        # QRS complex (Ventricular Depolarization)
        t_qrs = t_spike + 0.16  # AV nodal delay: PR interval ~ 160 ms
        val += gaussian_wave(t_now, center=t_qrs - 0.015, width=0.010, amplitude=-0.15) # Q wave
        val += gaussian_wave(t_now, center=t_qrs,         width=0.012, amplitude=1.00)  # R peak
        val += gaussian_wave(t_now, center=t_qrs + 0.015, width=0.015, amplitude=-0.25) # S wave
        
        # T wave (Ventricular Repolarization)
        val += gaussian_wave(t_now, center=t_spike + 0.38, width=0.060, amplitude=0.30)
        
    return val

# ==========================================
# 3. REAL-TIME ANIMATED DISPLAY SETUP
# ==========================================
fig, ax = plt.subplots(figsize=(10, 4.5))
fig.canvas.manager.set_window_title("IIS Project - Synthetic ECG Live Monitor")

line, = ax.plot(time_buffer, ecg_buffer, color="#00ba38", lw=1.8, label="Lead II ECG")
hr_text = ax.text(0.02, 0.90, "", transform=ax.transAxes, fontsize=11,
                  fontweight='bold', bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))

ax.set_xlim(-WINDOW_SEC, 0)
ax.set_ylim(-0.6, 1.4)
ax.set_title("Biophysically-Inspired Synthetic ECG Monitor (Lead II)", fontsize=12, fontweight='bold')
ax.set_xlabel("Time Window [seconds]")
ax.set_ylabel("Amplitude [mV]")
ax.grid(True, linestyle="--", alpha=0.5)
ax.legend(loc="upper right")

# ==========================================
# 4. REAL-TIME UPDATE LOOP
# ==========================================
def update(frame):
    global current_time, V_sa, ecg_buffer, spike_history
    
    # Process 5 discrete time samples per animation frame for smooth 50 FPS motion
    samples_per_frame = 5
    for _ in range(samples_per_frame):
        current_time += dt
        
        # Autonomic modulation of SA pacemaker rate
        S = TONE
        P = 1.0 - TONE
        I_net = 0.8 + 1.2 * S - 0.5 * P   # Net depolarization current
        
        # Integrate SA membrane potential
        V_sa += dt * I_net
        if V_sa >= V_threshold:
            spike_history.append(current_time)
            V_sa = V_reset
            
        # Prune expired spikes beyond the visible window to bound memory usage
        spike_history = [s for s in spike_history if current_time - s < WINDOW_SEC + 1.0]
        
        # Synthesize fresh ECG voltage sample
        new_sample = calculate_ecg_sample(current_time, spike_history)
        
        # Shift circular buffer leftward (scrolling paper effect)
        ecg_buffer = np.roll(ecg_buffer, -1)
        ecg_buffer[-1] = new_sample
        
    line.set_ydata(ecg_buffer)
    
    # Estimate instantaneous heart rate
    bpm = int(I_net * 60)
    hr_text.set_text(f"Autonomic Tone: {TONE:.2f} | Heart Rate: ~{bpm} BPM")
    
    return line, hr_text

ani = animation.FuncAnimation(fig, update, interval=20, blit=True)

if __name__ == "__main__":
    print("=" * 65)
    print("Starting Synthetic ECG Live Monitor (Milestone 1)...")
    print(f"Sampling Rate: {FS} Hz | Current Autonomic Tone: {TONE}")
    print("Close the display window to exit.")
    print("=" * 65)
    plt.tight_layout()
    plt.show()
