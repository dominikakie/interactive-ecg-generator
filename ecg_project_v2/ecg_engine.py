import numpy as np
from constants import *


class ECGSimulationEngine:
    def __init__(self, initial_tone: float = DEFAULT_TONE):
        self.mode = "currents"  # "currents" or "waves"

        self.v_sa = V_RESET
        self.tone = initial_tone
        self.tone_target = initial_tone
        self.sympathetic = self.tone
        self.parasympathetic = 1.0 - self.tone

        # Three SA node ion currents
        self.i_f = IF_REF
        self.i_f_target = IF_REF
        self.i_cal = ICAL_REF
        self.i_cal_target = ICAL_REF
        self.i_k = IK_REF
        self.i_k_target = IK_REF

        # Direct wave amplitudes (used in "waves" mode)
        self.p_amp = DEFAULT_P_AMP
        self.q_amp = DEFAULT_Q_AMP
        self.r_amp = DEFAULT_R_AMP
        self.s_amp = DEFAULT_S_AMP
        self.t_amp = DEFAULT_T_AMP

        self.i_net = float(np.clip(self.i_f + self.i_cal - self.i_k - R_SA, 0.35, 3.0))
        self.bpm = 60.0 * self.i_net
        self.last_pr = 0.17
        self.last_qt = 0.36

        self.current_time = 0.0
        self.beats: list[dict] = []

    @staticmethod
    def currents_from_tone(tone_val: float) -> tuple[float, float, float]:
        s = float(np.clip(tone_val, 0.0, 1.0))
        p = 1.0 - s
        i_f = A_F * s - B_F * p + C_F
        i_cal = A_C * s - B_C * p + C_C
        i_k = A_K * p - B_K * s + C_K
        return i_f, i_cal, i_k

    def set_mode(self, mode: str) -> None:
        if mode in ("currents", "waves"):
            self.mode = mode

    def set_target_tone(self, value: float) -> None:
        self.tone_target = float(np.clip(value, 0.0, 1.0))
        self.i_f_target, self.i_cal_target, self.i_k_target = self.currents_from_tone(self.tone_target)

    def set_i_f(self, value: float) -> None:
        self.i_f_target = float(value)

    def set_i_cal(self, value: float) -> None:
        self.i_cal_target = float(value)

    def set_i_k(self, value: float) -> None:
        self.i_k_target = float(value)

    def set_p_amp(self, value: float) -> None:
        self.p_amp = float(value)

    def set_q_amp(self, value: float) -> None:
        self.q_amp = float(value)

    def set_r_amp(self, value: float) -> None:
        self.r_amp = float(value)

    def set_s_amp(self, value: float) -> None:
        self.s_amp = float(value)

    def set_t_amp(self, value: float) -> None:
        self.t_amp = float(value)

    @staticmethod
    def _gaussian(t: float, center: float, width: float, amplitude: float) -> float:
        return amplitude * np.exp(-((t - center) ** 2) / (2.0 * (width ** 2)))

    def _effective_amplitudes(self) -> tuple[float, float, float, float, float]:
        if self.mode == "waves":
            return self.p_amp, self.q_amp, self.r_amp, self.s_amp, self.t_amp

        # In ion currents mode, I_CaL scales depolarization and I_K shapes the T wave
        ca_scale = float(np.clip(0.45 + 0.55 * (self.i_cal / ICAL_REF), 0.35, 1.75))
        t_amp = float(np.clip(DEFAULT_T_AMP + 1.10 * (self.i_k - IK_REF), -0.25, 0.78))
        return (
            DEFAULT_P_AMP * ca_scale,
            DEFAULT_Q_AMP * ca_scale,
            DEFAULT_R_AMP * ca_scale,
            DEFAULT_S_AMP * ca_scale,
            t_amp,
        )

    def _register_beat(self) -> None:
        rr = 1.0 / max(self.i_net, 0.35)

        # AV delay shortens with higher I_CaL and lengthens with lower I_CaL
        ca_delta = self.i_cal - ICAL_REF
        tau_av = float(
            np.clip(AV_DELAY_BASE - AV_SYMP_SHORTENING * self.sympathetic - 0.14 * ca_delta, 0.12, 0.38)
        )

        # Repolarization duration (QT and T width) depends on I_K
        k_ratio = self.i_k / IK_REF
        qt_factor = float(np.clip(1.30 - 0.30 * k_ratio, 0.72, 1.40)) if self.mode == "currents" else 1.0
        tw_factor = float(np.clip(1.25 - 0.25 * k_ratio, 0.65, 1.45)) if self.mode == "currents" else 1.0

        qt = BAZETT_QT_COEFF * np.sqrt(rr) * qt_factor
        tw = T_WAVE["base_width"] * np.sqrt(rr / T_WAVE["ref_rr"]) * tw_factor

        self.beats.append({
            "ts": self.current_time,
            "tau_av": tau_av,
            "qt": qt,
            "tw": tw,
        })
        self.last_pr = tau_av - (P_PEAK_OFFSET - 0.02)
        self.last_qt = qt

    def _compute_voltage(self, t_now: float) -> float:
        p_a, q_a, r_a, s_a, t_a = self._effective_amplitudes()
        val = 0.0
        for b in self.beats:
            t_r = b["ts"] + b["tau_av"]
            val += self._gaussian(t_now, b["ts"] + P_WAVE["offset"], P_WAVE["width"], p_a)
            val += self._gaussian(t_now, t_r + Q_WAVE["offset"], Q_WAVE["width"], q_a)
            val += self._gaussian(t_now, t_r + R_WAVE["offset"], R_WAVE["width"], r_a)
            val += self._gaussian(t_now, t_r + S_WAVE["offset"], S_WAVE["width"], s_a)
            val += self._gaussian(t_now, t_r + T_PEAK_RATIO * b["qt"], b["tw"], t_a)
        return float(val)

    def step(self) -> float:
        self.current_time += DT

        self.tone += DT * (self.tone_target - self.tone) / TAU_TONE
        self.sympathetic = self.tone
        self.parasympathetic = 1.0 - self.tone

        self.i_f += DT * (self.i_f_target - self.i_f) / TAU_CURRENT
        self.i_cal += DT * (self.i_cal_target - self.i_cal) / TAU_CURRENT
        self.i_k += DT * (self.i_k_target - self.i_k) / TAU_CURRENT

        # SA node membrane potential dynamics: dV/dt = I_f + I_CaL - I_K - R_SA
        self.i_net = float(np.clip(self.i_f + self.i_cal - self.i_k - R_SA, 0.35, 3.0))
        self.bpm = 60.0 * self.i_net

        self.v_sa += DT * self.i_net
        if self.v_sa >= V_THRESHOLD:
            self.v_sa = V_RESET + (self.v_sa - V_THRESHOLD)
            self._register_beat()

        self.beats = [b for b in self.beats if self.current_time - b["ts"] < BEAT_MEMORY_SEC]
        return self._compute_voltage(self.current_time)
