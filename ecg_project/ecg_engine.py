import numpy as np
from constants import *


class ECGSimulationEngine:
    def __init__(self, initial_tone: float = DEFAULT_TONE):
        self.v_sa = V_RESET
        self.tone = initial_tone
        self.tone_target = initial_tone
        self.sympathetic = self.tone
        self.parasympathetic = 1.0 - self.tone

        self.i_net = I_BASE
        self.bpm = 60.0 * self.i_net
        self.last_pr = 0.17
        self.last_qt = 0.36

        self.current_time = 0.0
        self.beats: list[dict] = []

    def set_target_tone(self, value: float) -> None:
        self.tone_target = float(np.clip(value, 0.0, 1.0))

    @staticmethod
    def _gaussian(t: float, center: float, width: float, amplitude: float) -> float:
        return amplitude * np.exp(-((t - center) ** 2) / (2.0 * (width ** 2)))

    def _register_beat(self) -> None:
        rr = 1.0 / max(self.i_net, 0.1)
        tau_av = AV_DELAY_BASE - AV_SYMP_SHORTENING * self.sympathetic
        qt = BAZETT_QT_COEFF * np.sqrt(rr)
        tw = T_WAVE["base_width"] * np.sqrt(rr / T_WAVE["ref_rr"])

        self.beats.append({
            "ts": self.current_time,
            "tau_av": tau_av,
            "qt": qt,
            "tw": tw,
        })
        self.last_pr = tau_av - (P_PEAK_OFFSET - 0.02)
        self.last_qt = qt

    def _compute_voltage(self, t_now: float) -> float:
        val = 0.0
        for b in self.beats:
            t_r = b["ts"] + b["tau_av"]
            val += self._gaussian(t_now, b["ts"] + P_WAVE["offset"], P_WAVE["width"], P_WAVE["amp"])
            val += self._gaussian(t_now, t_r + Q_WAVE["offset"],     Q_WAVE["width"], Q_WAVE["amp"])
            val += self._gaussian(t_now, t_r + R_WAVE["offset"],     R_WAVE["width"], R_WAVE["amp"])
            val += self._gaussian(t_now, t_r + S_WAVE["offset"],     S_WAVE["width"], S_WAVE["amp"])
            val += self._gaussian(t_now, t_r + T_PEAK_RATIO * b["qt"], b["tw"],       T_WAVE["amp"])
        return val

    def step(self) -> float:
        self.current_time += DT

        self.tone += DT * (self.tone_target - self.tone) / TAU_TONE
        self.sympathetic = self.tone
        self.parasympathetic = 1.0 - self.tone

        self.i_net = (
            I_BASE
            + K_SYMPATHETIC * self.sympathetic
            - K_PARASYMPATHETIC * self.parasympathetic
        )
        self.bpm = 60.0 * self.i_net

        self.v_sa += DT * self.i_net
        if self.v_sa >= V_THRESHOLD:
            self.v_sa = V_RESET + (self.v_sa - V_THRESHOLD)
            self._register_beat()

        self.beats = [b for b in self.beats if self.current_time - b["ts"] < BEAT_MEMORY_SEC]
        return self._compute_voltage(self.current_time)