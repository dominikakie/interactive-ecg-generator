"""
Generate a labeled synthetic ECG dataset using our ECGSimulationEngine (ecg_project_v2).

Each sample is a 4-second Lead II ECG recording (250 Hz) with randomized physiological
parameters, random starting phase, realistic sensor noise, and respiratory baseline wander.
From each raw recording, we detect an R-peak from the signal slope and extract a
1-second beat-centered waveform window (250 samples) plus the measured RR interval (1 value),
giving 251 input features per sample for the neural network.
"""

import os
import sys
import numpy as np

# Import our existing simulation engine without modifying it
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "ecg_project_v2"))

from constants import FS, IF_REF, ICAL_REF, IK_REF, DEFAULT_TONE
from ecg_engine import ECGSimulationEngine


CLASS_NAMES = [
    "Normal Sinus",
    "Sinus Tachycardia",
    "Sinus Bradycardia",
    "AV Delay (Low I_CaL)",
    "Tall T (High I_K)",
    "T-Wave Inversion",
]


def simulate_ecg_clip(class_id: int, rng: np.random.Generator, noise_scale: float = 1.0) -> np.ndarray:
    """Simulate one 4-second synthetic ECG clip for a given physiological class."""
    eng = ECGSimulationEngine(initial_tone=DEFAULT_TONE)

    if class_id == 0:  # Normal Sinus Rhythm
        tone = rng.uniform(0.25, 0.50)
        eng.set_mode("currents")
        eng.tone = eng.tone_target = tone
        i_f, i_cal, i_k = eng.currents_from_tone(tone)
        eng.i_f = eng.i_f_target = i_f + rng.uniform(-0.05, 0.05)
        eng.i_cal = eng.i_cal_target = i_cal + rng.uniform(-0.05, 0.05)
        eng.i_k = eng.i_k_target = i_k + rng.uniform(-0.03, 0.03)

    elif class_id == 1:  # Sinus Tachycardia (high I_f / fast SA pacemaker)
        eng.set_mode("currents")
        eng.i_f = eng.i_f_target = rng.uniform(1.22, 1.75)
        eng.i_cal = eng.i_cal_target = ICAL_REF + rng.uniform(-0.06, 0.10)
        eng.i_k = eng.i_k_target = IK_REF + rng.uniform(-0.04, 0.04)

    elif class_id == 2:  # Sinus Bradycardia (low I_f / slow SA pacemaker)
        eng.set_mode("currents")
        eng.i_f = eng.i_f_target = rng.uniform(0.22, 0.52)
        eng.i_cal = eng.i_cal_target = ICAL_REF + rng.uniform(-0.05, 0.06)
        eng.i_k = eng.i_k_target = IK_REF + rng.uniform(-0.03, 0.05)

    elif class_id == 3:  # AV Conduction Delay (low I_CaL -> long PR, weaker QRS)
        eng.set_mode("currents")
        eng.i_f = eng.i_f_target = IF_REF + rng.uniform(0.05, 0.30)  # keep rate near normal
        eng.i_cal = eng.i_cal_target = rng.uniform(0.24, 0.48)
        eng.i_k = eng.i_k_target = IK_REF + rng.uniform(-0.04, 0.04)

    elif class_id == 4:  # Tall / Peaked T-Wave (high I_K -> hyperkalemia pattern)
        eng.set_mode("currents")
        eng.i_f = eng.i_f_target = IF_REF + rng.uniform(0.10, 0.35)
        eng.i_cal = eng.i_cal_target = ICAL_REF + rng.uniform(-0.05, 0.05)
        eng.i_k = eng.i_k_target = rng.uniform(0.62, 0.96)

    elif class_id == 5:  # T-Wave Inversion (negative T wave -> ischemia/strain pattern)
        eng.set_mode("waves")
        tone = rng.uniform(0.25, 0.55)
        eng.tone = eng.tone_target = tone
        i_f, i_cal, i_k = eng.currents_from_tone(tone)
        eng.i_f = eng.i_f_target = i_f
        eng.i_cal = eng.i_cal_target = i_cal
        eng.i_k = eng.i_k_target = i_k
        eng.set_p_amp(rng.uniform(0.11, 0.20))
        eng.set_q_amp(rng.uniform(-0.20, -0.10))
        eng.set_r_amp(rng.uniform(0.85, 1.15))
        eng.set_s_amp(rng.uniform(-0.30, -0.18))
        eng.set_t_amp(rng.uniform(-0.35, -0.10))

    # Random starting phase so beats do not align artificially
    eng.v_sa = float(rng.uniform(0.0, 0.99))

    # Warm up 1.8s to populate beat memory
    for _ in range(int(1.8 * FS)):
        eng.step()

    # Record 4.0 seconds (1000 samples)
    n_samples = int(4.0 * FS)
    signal = np.empty(n_samples, dtype=np.float32)
    for i in range(n_samples):
        signal[i] = eng.step()

    # Add realistic respiratory baseline wander and Gaussian sensor noise
    t = np.arange(n_samples, dtype=np.float32) / FS
    wander_amp = rng.uniform(0.01, 0.05) * noise_scale
    wander_freq = rng.uniform(0.12, 0.28)
    wander_phase = rng.uniform(0.0, 2.0 * np.pi)
    baseline = wander_amp * np.sin(2.0 * np.pi * wander_freq * t + wander_phase)

    noise_std = rng.uniform(0.008, 0.030) * noise_scale
    noise = rng.normal(0.0, noise_std, size=n_samples).astype(np.float32)

    return signal + baseline.astype(np.float32) + noise


def extract_beat_and_rr(signal: np.ndarray) -> np.ndarray | None:
    """
    Detect R-peaks from signal slope and extract:
      - 250 raw waveform samples centered on one complete beat [-0.35s, +0.65s]
      - 1 measured RR interval (seconds)
    Returns a 251-element float32 vector (or None if no valid beat is found).
    """
    n = len(signal)
    slope = np.abs(np.diff(signal, prepend=signal[0]))
    max_slope = float(np.max(slope))
    if max_slope < 0.015:
        return None

    thresh = max(0.02, 0.42 * max_slope)
    refractory = int(0.28 * FS)

    peaks = []
    i = 2
    while i < n - 2:
        if slope[i] > thresh:
            w0 = max(0, i - 5)
            w1 = min(n, i + 9)
            best = w0 + int(np.argmax(signal[w0:w1]))
            peaks.append(best)
            i = best + refractory
        else:
            i += 1

    if len(peaks) < 2:
        return None

    rr_list = [(peaks[k] - peaks[k - 1]) / FS for k in range(1, len(peaks))]
    mean_rr = float(np.mean(rr_list))

    # Pick a beat with full [-0.35s, +0.65s] window inside the 4-second clip
    pre = int(0.35 * FS)   # 87 samples
    post = int(0.65 * FS)  # 163 samples (87 + 163 = 250 samples = 1.0s)
    chosen = None
    for p in peaks:
        if p >= pre and p + post <= n:
            chosen = p
            break
    if chosen is None:
        return None

    beat_window = signal[chosen - pre : chosen + post].copy()
    # Subtract local baseline median to remove DC offset
    beat_window -= np.median(beat_window)

    return np.concatenate([beat_window, np.array([mean_rr], dtype=np.float32)])


def build_dataset(samples_per_class: int = 300, seed: int = 42, noise_scale: float = 1.0):
    rng = np.random.default_rng(seed)
    X_list, y_list = [], []

    for cls_id, cls_name in enumerate(CLASS_NAMES):
        collected = 0
        while collected < samples_per_class:
            clip = simulate_ecg_clip(cls_id, rng, noise_scale=noise_scale)
            feat = extract_beat_and_rr(clip)
            if feat is not None:
                X_list.append(feat)
                y_list.append(cls_id)
                collected += 1
        print(f"  Generated {collected:3d} samples for class {cls_id}: {cls_name}")

    X = np.vstack(X_list).astype(np.float32)
    y = np.array(y_list, dtype=np.int64)
    return X, y


def main():
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecg_dataset.npz")
    print("Generating synthetic ECG dataset from ecg_project_v2/ECGSimulationEngine...")
    X, y = build_dataset(samples_per_class=300, seed=42, noise_scale=1.0)
    np.savez_compressed(out_path, X=X, y=y, class_names=np.array(CLASS_NAMES))
    print(f"\nSaved dataset to: {out_path}")
    print(f"Dataset shape: X={X.shape}, y={y.shape} ({len(CLASS_NAMES)} classes)")


if __name__ == "__main__":
    main()
