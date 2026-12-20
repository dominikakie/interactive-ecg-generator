from collections import deque
import numpy as np
from constants import FS


class ECGSignalAnalyzer:
    def __init__(self, window_sec: float = 4.5):
        self.history_len = int(window_sec * FS)
        self.times = deque(maxlen=self.history_len)
        self.values = deque(maxlen=self.history_len)
        self.buf_indices = deque(maxlen=self.history_len)

    def push_sample(self, t: float, v: float, buf_idx: int) -> None:
        self.times.append(t)
        self.values.append(v)
        self.buf_indices.append(buf_idx)

    @staticmethod
    def _ramp_up(x: float, low: float, high: float) -> float:
        if x <= low:
            return 0.0
        if x >= high:
            return 1.0
        u = (x - low) / (high - low)
        return u * u * (3.0 - 2.0 * u)

    @staticmethod
    def _ramp_down(x: float, low: float, high: float) -> float:
        return 1.0 - ECGSignalAnalyzer._ramp_up(x, low, high)

    @staticmethod
    def _severity_label(score: float) -> str:
        if score >= 0.72:
            return "Marked"
        if score >= 0.40:
            return "Moderate"
        return "Mild"

    def analyze(self, current_pr_ms: float) -> dict:
        n = len(self.values)
        if n < int(2.0 * FS):
            return {"ready": False, "peaks": []}

        vals = np.fromiter(self.values, dtype=float, count=n)
        times = np.fromiter(self.times, dtype=float, count=n)
        b_idx = list(self.buf_indices)

        # Detect sharp QRS complexes using the signal slope
        slope = np.abs(np.diff(vals, prepend=vals[0]))
        max_slope = float(np.max(slope))
        max_abs_v = float(np.max(np.abs(vals)))

        if max_slope < 0.012 or max_abs_v < 0.12:
            return {
                "ready": True,
                "peaks": [],
                "measured": {"bpm": 0.0, "rr_ms": 0.0, "p": 0.0, "q": 0.0, "r": max_abs_v, "s": 0.0, "t": 0.0},
                "findings": [
                    {
                        "name": "Very Low QRS Voltage / Flatline",
                        "score": 0.95,
                        "level": "Marked",
                        "desc": "No clear QRS slope detected in the live signal.",
                    }
                ],
            }

        slope_thresh = max(0.018, 0.42 * max_slope)
        refractory = int(0.28 * FS)
        qrs_indices = []
        i = 2
        while i < n - 2:
            if slope[i] > slope_thresh:
                w0 = max(0, i - 5)
                w1 = min(n, i + 9)
                best_idx = w0 + int(np.argmax(vals[w0:w1]))
                qrs_indices.append(best_idx)
                i = best_idx + refractory
            else:
                i += 1

        if len(qrs_indices) < 2:
            return {"ready": False, "peaks": [b_idx[k] for k in qrs_indices]}

        rr_list = [
            times[qrs_indices[k]] - times[qrs_indices[k - 1]]
            for k in range(1, len(qrs_indices))
            if 0.25 < (times[qrs_indices[k]] - times[qrs_indices[k - 1]]) < 2.2
        ]
        if not rr_list:
            return {"ready": False, "peaks": []}

        mean_rr = float(np.mean(rr_list))
        measured_bpm = 60.0 / mean_rr

        # Pick the most recent complete beat with room for P before and T after
        pre_win = int(0.28 * FS)
        post_win = int(0.45 * FS)
        beat_idx = qrs_indices[-1]
        for k in reversed(qrs_indices):
            if k >= pre_win and k + post_win < n:
                beat_idx = k
                break

        def seg(off_a: int, off_b: int) -> np.ndarray:
            s0 = max(0, beat_idx + off_a)
            s1 = min(n, beat_idx + off_b + 1)
            return vals[s0:s1]

        r_val = float(np.max(seg(-4, 4)))
        q_val = float(np.min(seg(-12, -2)))
        s_val = float(np.min(seg(2, 12)))

        p_seg = seg(-65, -18)
        p_val = float(p_seg[int(np.argmax(np.abs(p_seg)))]) if len(p_seg) else 0.0

        t_seg = seg(28, 110)
        t_val = float(t_seg[int(np.argmax(np.abs(t_seg)))]) if len(t_seg) else 0.0

        r_safe = max(r_val, 0.20)
        q_ratio = abs(min(0.0, q_val)) / r_safe
        t_ratio = max(0.0, t_val) / r_safe

        candidates = [
            (
                "Sinus Tachycardia",
                self._ramp_up(measured_bpm, 95.0, 112.0),
                f"Fast rate: {measured_bpm:.0f} BPM (normal 60-100)",
            ),
            (
                "Sinus Bradycardia",
                self._ramp_down(measured_bpm, 48.0, 62.0),
                f"Slow rate: {measured_bpm:.0f} BPM (normal 60-100)",
            ),
            (
                "Prolonged PR (AV Delay)",
                self._ramp_up(current_pr_ms, 200.0, 255.0),
                f"Extended AV delay: {current_pr_ms:.0f} ms (normal 120-200)",
            ),
            (
                "High R-Wave Voltage",
                self._ramp_up(r_val, 1.05, 1.50),
                f"Tall R peak ({r_val:.2f} mV), possible LVH",
            ),
            (
                "Low QRS Voltage",
                self._ramp_down(r_val, 0.18, 0.50),
                f"Small R peak ({r_val:.2f} mV), reduced voltage",
            ),
            (
                "Deep / Pathological Q Wave",
                0.55 * self._ramp_up(q_ratio, 0.14, 0.30)
                + 0.45 * self._ramp_up(abs(min(0.0, q_val)), 0.08, 0.24),
                f"Deep Q ({q_val:.2f} mV, |Q|/R={q_ratio * 100:.0f}%)",
            ),
            (
                "Deep S Wave",
                self._ramp_up(abs(min(0.0, s_val)), 0.22, 0.48),
                f"Prominent S wave ({s_val:.2f} mV)",
            ),
            (
                "T-Wave Inversion / Flat",
                self._ramp_down(t_val, -0.20, 0.06),
                f"Negative/flat T ({t_val:.2f} mV), repolarization change",
            ),
            (
                "Tall / Peaked T Wave",
                0.60 * self._ramp_up(t_val, 0.42, 0.70)
                + 0.40 * self._ramp_up(t_ratio, 0.50, 0.85),
                f"Elevated T ({t_val:.2f} mV, T/R={t_ratio * 100:.0f}%)",
            ),
            (
                "Absent / Inverted P Wave",
                self._ramp_down(p_val, 0.01, 0.07),
                f"Weak/negative P ({p_val:.2f} mV), non-sinus rhythm",
            ),
        ]

        findings = [
            {"name": name, "score": score, "level": self._severity_label(score), "desc": desc}
            for name, score, desc in candidates
            if score >= 0.12
        ]
        findings.sort(key=lambda item: item["score"], reverse=True)

        return {
            "ready": True,
            "peaks": [b_idx[k] for k in qrs_indices],
            "measured": {
                "bpm": measured_bpm,
                "rr_ms": mean_rr * 1000.0,
                "p": p_val,
                "q": q_val,
                "r": r_val,
                "s": s_val,
                "t": t_val,
            },
            "findings": findings,
        }
