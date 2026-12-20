class ECGSimulationEngine {
    constructor() {
        this.mode = "currents"; // "currents" or "waves"

        this.v_sa = V_RESET;
        this.tone = DEFAULT_TONE;
        this.tone_target = DEFAULT_TONE;
        this.sympathetic = this.tone;
        this.parasympathetic = 1.0 - this.tone;

        // Three SA node ion currents (smoothed toward targets)
        this.i_f = IF_REF;
        this.i_f_target = IF_REF;
        this.i_cal = ICAL_REF;
        this.i_cal_target = ICAL_REF;
        this.i_k = IK_REF;
        this.i_k_target = IK_REF;

        // Direct wave amplitudes (used in "waves" mode)
        this.p_amp = P_WAVE.amp;
        this.q_amp = Q_WAVE.amp;
        this.r_amp = R_WAVE.amp;
        this.s_amp = S_WAVE.amp;
        this.t_amp = T_WAVE.amp;

        this.i_net = Math.max(this.i_f + this.i_cal - this.i_k - R_SA, 0.35);
        this.bpm = 60.0 * this.i_net;
        this.last_pr = 0.17;
        this.last_qt = 0.36;

        this.current_time = 0.0;
        this.beats = [];
    }

    static currentsFromTone(toneVal) {
        const s = clamp(toneVal, 0.0, 1.0);
        const p = 1.0 - s;
        return {
            i_f:   A_F * s - B_F * p + C_F,
            i_cal: A_C * s - B_C * p + C_C,
            i_k:   A_K * p - B_K * s + C_K,
        };
    }

    setTone(toneVal) {
        this.tone_target = clamp(toneVal, 0.0, 1.0);
        const c = ECGSimulationEngine.currentsFromTone(this.tone_target);
        this.i_f_target = c.i_f;
        this.i_cal_target = c.i_cal;
        this.i_k_target = c.i_k;
    }

    static gaussian(t, center, width, amplitude) {
        const diff = t - center;
        return amplitude * Math.exp(-(diff * diff) / (2.0 * width * width));
    }

    // Compute effective P, Q, R, S, T amplitudes for current mode
    getEffectiveAmplitudes() {
        if (this.mode === "waves") {
            return {
                p: this.p_amp,
                q: this.q_amp,
                r: this.r_amp,
                s: this.s_amp,
                t: this.t_amp,
            };
        }
        // In ion currents mode, I_CaL scales depolarization and I_K shapes the T wave
        const caScale = clamp(0.45 + 0.55 * (this.i_cal / ICAL_REF), 0.35, 1.75);
        const tAmp = clamp(T_WAVE.amp + 1.10 * (this.i_k - IK_REF), -0.25, 0.78);
        return {
            p: P_WAVE.amp * caScale,
            q: Q_WAVE.amp * caScale,
            r: R_WAVE.amp * caScale,
            s: S_WAVE.amp * caScale,
            t: tAmp,
        };
    }

    registerBeat() {
        const rr = 1.0 / Math.max(this.i_net, 0.35);

        // AV delay shortens with higher I_CaL and lengthens with lower I_CaL
        const caDelta = this.i_cal - ICAL_REF;
        const tau_av = clamp(
            AV_DELAY_BASE - AV_SYMP_SHORTENING * this.sympathetic - 0.14 * caDelta,
            0.12,
            0.38
        );

        // Repolarization duration (QT and T width) depends on I_K
        const kRatio = this.i_k / IK_REF;
        const qtFactor = this.mode === "currents" ? clamp(1.30 - 0.30 * kRatio, 0.72, 1.40) : 1.0;
        const twFactor = this.mode === "currents" ? clamp(1.25 - 0.25 * kRatio, 0.65, 1.45) : 1.0;

        const qt = BAZETT_QT_COEFF * Math.sqrt(rr) * qtFactor;
        const tw = T_WAVE.base_width * Math.sqrt(rr / T_WAVE.ref_rr) * twFactor;

        this.beats.push({
            ts: this.current_time,
            tau_av: tau_av,
            qt: qt,
            tw: tw,
        });
        this.last_pr = tau_av - (P_PEAK_OFFSET - 0.02);
        this.last_qt = qt;
    }

    computeVoltage(t_now) {
        const amps = this.getEffectiveAmplitudes();
        let val = 0.0;
        for (let i = 0; i < this.beats.length; i++) {
            const b = this.beats[i];
            const t_r = b.ts + b.tau_av;
            val += ECGSimulationEngine.gaussian(t_now, b.ts + P_WAVE.offset, P_WAVE.width, amps.p);
            val += ECGSimulationEngine.gaussian(t_now, t_r + Q_WAVE.offset,  Q_WAVE.width, amps.q);
            val += ECGSimulationEngine.gaussian(t_now, t_r + R_WAVE.offset,  R_WAVE.width, amps.r);
            val += ECGSimulationEngine.gaussian(t_now, t_r + S_WAVE.offset,  S_WAVE.width, amps.s);
            val += ECGSimulationEngine.gaussian(t_now, t_r + T_PEAK_RATIO * b.qt, b.tw,    amps.t);
        }
        return val;
    }

    step() {
        this.current_time += DT;

        // Smooth transitions for tone and ion currents
        this.tone += DT * (this.tone_target - this.tone) / TAU_TONE;
        this.sympathetic = this.tone;
        this.parasympathetic = 1.0 - this.tone;

        const tauCurr = 1.2;
        this.i_f   += DT * (this.i_f_target   - this.i_f)   / tauCurr;
        this.i_cal += DT * (this.i_cal_target - this.i_cal) / tauCurr;
        this.i_k   += DT * (this.i_k_target   - this.i_k)   / tauCurr;

        // SA node membrane potential dynamics: dV/dt = I_f + I_CaL - I_K - R_SA
        this.i_net = clamp(this.i_f + this.i_cal - this.i_k - R_SA, 0.35, 3.0);
        this.bpm = 60.0 * this.i_net;

        this.v_sa += DT * this.i_net;
        if (this.v_sa >= V_THRESHOLD) {
            this.v_sa = V_RESET + (this.v_sa - V_THRESHOLD);
            this.registerBeat();
        }

        this.beats = this.beats.filter((b) => this.current_time - b.ts < BEAT_MEMORY_SEC);
        return this.computeVoltage(this.current_time);
    }
}