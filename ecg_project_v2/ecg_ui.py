import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Slider, Button
from matplotlib.patches import Rectangle

from constants import *
from ecg_engine import ECGSimulationEngine
from ecg_analyzer import ECGSignalAnalyzer


class ECGMonitorUI:
    def __init__(self, engine: ECGSimulationEngine):
        self.engine = engine
        self.analyzer = ECGSignalAnalyzer()

        self.x_axis = np.arange(BUFFER_SIZE) / FS
        self.ecg_buffer = np.full(BUFFER_SIZE, np.nan)
        self.write_idx = 0
        self.last_ts = time.perf_counter()
        self.last_analyze_ts = 0.0
        self.sample_acc = 0.0
        self._last_analyzer_state = None
        self._syncing_sliders = False

        self._build_layout()

    def _build_layout(self) -> None:
        self.fig = plt.figure(figsize=(13, 8.2), facecolor="black")
        self.fig.canvas.manager.set_window_title("IIS Project - Synthetic ECG Live Monitor (v2)")

        # Top oscilloscope plot
        self.ax = self.fig.add_axes([0.07, 0.50, 0.89, 0.43], facecolor="black")
        self.line, = self.ax.plot(self.x_axis, self.ecg_buffer, color=MONITOR_GREEN, lw=2.0)
        self.peaks_plot, = self.ax.plot([], [], "o", color=AMBER_COLOR, ms=4, alpha=0.9)
        self.dot, = self.ax.plot([], [], "o", color="white", ms=5)

        self.hr_text = self.ax.text(
            0.02, 0.88, "", transform=self.ax.transAxes,
            fontsize=14, fontweight="bold", color=MONITOR_GREEN,
        )
        self.curr_text = self.ax.text(
            0.98, 0.89, "", transform=self.ax.transAxes,
            fontsize=10, fontweight="bold", color=MONITOR_GREEN, ha="right",
        )

        self.ax.set_xlim(0, WINDOW_SEC)
        self.ax.set_ylim(-0.8, 1.8)
        self.ax.set_title("Synthetic ECG Monitor (Lead II)", fontsize=12, fontweight="bold", color=MONITOR_GREEN)
        self.ax.set_ylabel("Amplitude [mV]", color=MONITOR_GREEN)
        self.ax.tick_params(colors=MONITOR_GREEN)
        for sp in self.ax.spines.values():
            sp.set_color(SPINE_COLOR)
        self.ax.grid(True, color=GRID_COLOR, linestyle="-", alpha=0.9)

        # Controls (left panel)
        self.fig.text(0.06, 0.425, "Autonomic Tone Control (SA Node):", color=MONITOR_GREEN, fontsize=9.5, fontweight="bold")
        tone_ax = self.fig.add_axes([0.15, 0.390, 0.34, 0.022], facecolor=GRID_COLOR)
        self.tone_slider = Slider(tone_ax, "Tone", 0.0, 1.0, valinit=self.engine.tone_target, color=MONITOR_GREEN)
        self.fig.text(0.15, 0.368, "Parasympathetic (slower)", color=MUTED_GREEN, fontsize=7.5)
        self.fig.text(0.49, 0.368, "Sympathetic (faster)", color=MUTED_GREEN, fontsize=7.5, ha="right")
        self.tone_slider.on_changed(self._on_tone_changed)

        # Mode switch buttons
        btn_curr_ax = self.fig.add_axes([0.06, 0.312, 0.21, 0.036], facecolor=PANEL_COLOR)
        self.btn_currents = Button(btn_curr_ax, "Ion Currents (If, ICaL, IK)", color=GRID_COLOR, hovercolor=SPINE_COLOR)
        self.btn_currents.label.set_color(MONITOR_GREEN)
        self.btn_currents.label.set_fontsize(8.5)
        self.btn_currents.label.set_fontweight("bold")
        self.btn_currents.on_clicked(lambda _e: self._set_mode("currents"))

        btn_waves_ax = self.fig.add_axes([0.28, 0.312, 0.21, 0.036], facecolor=PANEL_COLOR)
        self.btn_waves = Button(btn_waves_ax, "Direct Waves (P, Q, R, S, T)", color=PANEL_COLOR, hovercolor=SPINE_COLOR)
        self.btn_waves.label.set_color(MUTED_GREEN)
        self.btn_waves.label.set_fontsize(8.5)
        self.btn_waves.label.set_fontweight("bold")
        self.btn_waves.on_clicked(lambda _e: self._set_mode("waves"))

        # Panel A: 3 Ion Currents sliders (visible by default)
        if_ax = self.fig.add_axes([0.16, 0.245, 0.32, 0.022], facecolor=GRID_COLOR)
        self.if_slider = Slider(if_ax, "Funny (If)", 0.20, 1.80, valinit=IF_REF, color=MONITOR_GREEN)
        self.if_slider.on_changed(self._on_if_changed)

        ical_ax = self.fig.add_axes([0.16, 0.185, 0.32, 0.022], facecolor=GRID_COLOR)
        self.ical_slider = Slider(ical_ax, "Calcium (ICaL)", 0.20, 1.80, valinit=ICAL_REF, color=MONITOR_GREEN)
        self.ical_slider.on_changed(self._on_ical_changed)

        ik_ax = self.fig.add_axes([0.16, 0.125, 0.32, 0.022], facecolor=GRID_COLOR)
        self.ik_slider = Slider(ik_ax, "Potassium (IK)", 0.05, 1.00, valinit=IK_REF, color=MONITOR_GREEN)
        self.ik_slider.on_changed(self._on_ik_changed)

        self.current_axes = [if_ax, ical_ax, ik_ax]
        self.current_notes = [
            self.fig.text(0.16, 0.223, "Pacemaker current: mainly controls heart rate (BPM)", color=MUTED_GREEN, fontsize=7.5),
            self.fig.text(0.16, 0.163, "AV conduction & depolarization: PR interval and QRS", color=MUTED_GREEN, fontsize=7.5),
            self.fig.text(0.16, 0.103, "Repolarization: slows rate, shapes QT and T wave", color=MUTED_GREEN, fontsize=7.5),
        ]

        # Panel B: Direct P, Q, R, S, T sliders (hidden initially, toggled via button)
        p_ax = self.fig.add_axes([0.14, 0.245, 0.15, 0.022], facecolor=GRID_COLOR)
        self.p_slider = Slider(p_ax, "P Wave", -0.20, 0.60, valinit=DEFAULT_P_AMP, color=MONITOR_GREEN)
        self.p_slider.on_changed(self.engine.set_p_amp)

        q_ax = self.fig.add_axes([0.14, 0.185, 0.15, 0.022], facecolor=GRID_COLOR)
        self.q_slider = Slider(q_ax, "Q Wave", -0.60, 0.10, valinit=DEFAULT_Q_AMP, color=MONITOR_GREEN)
        self.q_slider.on_changed(self.engine.set_q_amp)

        r_ax = self.fig.add_axes([0.14, 0.125, 0.15, 0.022], facecolor=GRID_COLOR)
        self.r_slider = Slider(r_ax, "R Wave", 0.00, 2.00, valinit=DEFAULT_R_AMP, color=MONITOR_GREEN)
        self.r_slider.on_changed(self.engine.set_r_amp)

        s_ax = self.fig.add_axes([0.36, 0.245, 0.15, 0.022], facecolor=GRID_COLOR)
        self.s_slider = Slider(s_ax, "S Wave", -0.80, 0.10, valinit=DEFAULT_S_AMP, color=MONITOR_GREEN)
        self.s_slider.on_changed(self.engine.set_s_amp)

        t_ax = self.fig.add_axes([0.36, 0.185, 0.15, 0.022], facecolor=GRID_COLOR)
        self.t_slider = Slider(t_ax, "T Wave", -0.40, 0.80, valinit=DEFAULT_T_AMP, color=MONITOR_GREEN)
        self.t_slider.on_changed(self.engine.set_t_amp)

        self.wave_axes = [p_ax, q_ax, r_ax, s_ax, t_ax]
        for ax in self.wave_axes:
            ax.set_visible(False)

        # Reset button
        reset_ax = self.fig.add_axes([0.06, 0.040, 0.11, 0.036], facecolor=PANEL_COLOR)
        self.reset_button = Button(reset_ax, "Reset", color=PANEL_COLOR, hovercolor=GRID_COLOR)
        self.reset_button.label.set_color(MONITOR_GREEN)
        self.reset_button.label.set_fontsize(9)
        self.reset_button.label.set_fontweight("bold")
        self.reset_button.on_clicked(self._on_reset)
        self.fig.text(0.185, 0.050, "Restore healthy defaults", color=MUTED_GREEN, fontsize=8)

        # Style all sliders consistently
        all_sliders = [
            self.tone_slider,
            self.if_slider, self.ical_slider, self.ik_slider,
            self.p_slider, self.q_slider, self.r_slider, self.s_slider, self.t_slider,
        ]
        for s in all_sliders:
            s.label.set_color(MONITOR_GREEN)
            s.label.set_fontsize(8.5)
            s.valtext.set_color(MONITOR_GREEN)
            s.valtext.set_fontsize(8.5)

        # Live signal analyzer (right panel)
        self.analyzer_ax = self.fig.add_axes([0.56, 0.040, 0.40, 0.40], facecolor="#070b0d")
        self.analyzer_ax.set_xticks([])
        self.analyzer_ax.set_yticks([])
        for sp in self.analyzer_ax.spines.values():
            sp.set_color(SPINE_COLOR)

        self.analyzer_ax.text(
            0.04, 0.93, "Live ECG Signal Analyzer",
            transform=self.analyzer_ax.transAxes,
            fontsize=10.5, fontweight="bold", color=MONITOR_GREEN, va="top",
        )
        self.analyzer_bg = Rectangle(
            (0.02, 0.15), 0.96, 0.70,
            transform=self.analyzer_ax.transAxes,
            facecolor="#070b0d", edgecolor="none", zorder=1,
        )
        self.analyzer_ax.add_patch(self.analyzer_bg)
        self.status_text = self.analyzer_ax.text(
            0.04, 0.81, "ANALYZING SIGNAL...",
            transform=self.analyzer_ax.transAxes,
            fontsize=11, fontweight="bold", color=MONITOR_GREEN, va="top", zorder=2,
        )
        self.measured_text = self.analyzer_ax.text(
            0.04, 0.69, "Collecting beats from live ECG waveform...",
            transform=self.analyzer_ax.transAxes,
            fontsize=8.2, color=MUTED_GREEN, va="top", family="monospace", zorder=2,
        )
        self.findings_text = self.analyzer_ax.text(
            0.04, 0.56, "Waiting for 2 complete heartbeats...",
            transform=self.analyzer_ax.transAxes,
            fontsize=8.5, color=MONITOR_GREEN, va="top", linespacing=1.45, zorder=2,
        )
        self.analyzer_ax.text(
            0.04, 0.04,
            "Measured directly from live ECG waveform.\nFor educational & clinical review only, not a medical diagnosis.",
            transform=self.analyzer_ax.transAxes,
            fontsize=7.2, color="#698c7a", va="bottom",
        )

    def _set_mode(self, mode: str) -> None:
        self.engine.set_mode(mode)
        is_curr = mode == "currents"

        for ax in self.current_axes:
            ax.set_visible(is_curr)
        for txt in self.current_notes:
            txt.set_visible(is_curr)
        for ax in self.wave_axes:
            ax.set_visible(not is_curr)

        self.btn_currents.color = GRID_COLOR if is_curr else PANEL_COLOR
        self.btn_currents.ax.set_facecolor(self.btn_currents.color)
        self.btn_currents.label.set_color(MONITOR_GREEN if is_curr else MUTED_GREEN)

        self.btn_waves.color = GRID_COLOR if not is_curr else PANEL_COLOR
        self.btn_waves.ax.set_facecolor(self.btn_waves.color)
        self.btn_waves.label.set_color(MONITOR_GREEN if not is_curr else MUTED_GREEN)

        self.fig.canvas.draw()

    def _on_tone_changed(self, value: float) -> None:
        if self._syncing_sliders:
            return
        self.engine.set_target_tone(value)
        self._syncing_sliders = True
        for slider, target in (
            (self.if_slider, self.engine.i_f_target),
            (self.ical_slider, self.engine.i_cal_target),
            (self.ik_slider, self.engine.i_k_target),
        ):
            slider.drawon = False
            slider.set_val(target)
            slider.drawon = True
        self._syncing_sliders = False
        self.fig.canvas.draw_idle()

    def _on_if_changed(self, value: float) -> None:
        if not self._syncing_sliders:
            self.engine.set_i_f(value)

    def _on_ical_changed(self, value: float) -> None:
        if not self._syncing_sliders:
            self.engine.set_i_cal(value)

    def _on_ik_changed(self, value: float) -> None:
        if not self._syncing_sliders:
            self.engine.set_i_k(value)

    def _on_reset(self, _event) -> None:
        self._syncing_sliders = True
        self.engine.set_target_tone(DEFAULT_TONE)
        reset_pairs = (
            (self.tone_slider, DEFAULT_TONE),
            (self.if_slider, IF_REF),
            (self.ical_slider, ICAL_REF),
            (self.ik_slider, IK_REF),
            (self.p_slider, DEFAULT_P_AMP),
            (self.q_slider, DEFAULT_Q_AMP),
            (self.r_slider, DEFAULT_R_AMP),
            (self.s_slider, DEFAULT_S_AMP),
            (self.t_slider, DEFAULT_T_AMP),
        )
        for slider, val in reset_pairs:
            slider.drawon = False
            slider.set_val(val)
            slider.drawon = True
        self._syncing_sliders = False

        self.engine.set_p_amp(DEFAULT_P_AMP)
        self.engine.set_q_amp(DEFAULT_Q_AMP)
        self.engine.set_r_amp(DEFAULT_R_AMP)
        self.engine.set_s_amp(DEFAULT_S_AMP)
        self.engine.set_t_amp(DEFAULT_T_AMP)
        self.fig.canvas.draw_idle()

    def _update_analyzer_panel(self) -> None:
        res = self.analyzer.analyze(self.engine.last_pr * 1000.0)
        if not res["ready"]:
            return

        # Plot detected R peaks on trace
        peaks = res["peaks"]
        px = [self.x_axis[idx] for idx in peaks if not np.isnan(self.ecg_buffer[idx])]
        py = [self.ecg_buffer[idx] for idx in peaks if not np.isnan(self.ecg_buffer[idx])]
        self.peaks_plot.set_data(px, py)

        m = res["measured"]
        measured_str = (
            f"HR {m['bpm']:.0f} BPM | RR {m['rr_ms']:.0f} ms\n"
            f"P {m['p']:+.2f}  Q {m['q']:+.2f}  R {m['r']:+.2f}  S {m['s']:+.2f}  T {m['t']:+.2f} mV"
        )

        findings = res["findings"]
        top_score = findings[0]["score"] if findings else 0.0

        if top_score < 0.20:
            status_str = "NORMAL SINUS RHYTHM"
            status_col = MONITOR_GREEN
            findings_col = MUTED_GREEN
            findings_str = (
                "No abnormalities detected.\n"
                "Adjust Ion Currents, Tone, or Direct Waves\n"
                "to observe live ECG changes."
            )
        else:
            if top_score < 0.55:
                status_str = "MILD DEVIATION DETECTED"
                status_col = AMBER_COLOR
                findings_col = AMBER_COLOR
            else:
                status_str = "ECG ABNORMALITY DETECTED"
                status_col = RED_COLOR
                findings_col = RED_COLOR
            lines = [f"* {f['name']} [{f['level']}]\n  {f['desc']}" for f in findings[:4]]
            findings_str = "\n".join(lines)

        new_state = (status_str, status_col, measured_str, findings_str, findings_col)
        if new_state != self._last_analyzer_state:
            self._last_analyzer_state = new_state
            self.status_text.set_text(status_str)
            self.status_text.set_color(status_col)
            self.measured_text.set_text(measured_str)
            self.findings_text.set_text(findings_str)
            self.findings_text.set_color(findings_col)

    def _update_frame(self, _frame):
        now = time.perf_counter()
        dt_sec = min(now - self.last_ts, 0.1)
        self.last_ts = now
        self.sample_acc += dt_sec * FS * SIM_SPEED
        steps = min(int(self.sample_acc), 30)
        self.sample_acc -= steps

        head = self.write_idx
        for _ in range(steps):
            voltage = self.engine.step()
            self.ecg_buffer[self.write_idx] = voltage
            self.ecg_buffer[(self.write_idx + GAP_SAMPLES) % BUFFER_SIZE] = np.nan
            self.analyzer.push_sample(self.engine.current_time, voltage, self.write_idx)
            head = self.write_idx
            self.write_idx = (self.write_idx + 1) % BUFFER_SIZE

        self.line.set_ydata(self.ecg_buffer)
        self.dot.set_data([self.x_axis[head]], [self.ecg_buffer[head]])
        self.hr_text.set_text(
            f"{int(round(self.engine.bpm))} BPM   PR {self.engine.last_pr * 1000:.0f} ms   QT {self.engine.last_qt * 1000:.0f} ms"
        )
        self.curr_text.set_text(
            f"If={self.engine.i_f:.2f}  ICaL={self.engine.i_cal:.2f}  IK={self.engine.i_k:.2f}  |  S={self.engine.sympathetic:.2f} P={self.engine.parasympathetic:.2f}"
        )

        if now - self.last_analyze_ts > 0.35:
            self.last_analyze_ts = now
            self._update_analyzer_panel()

        return (
            self.line,
            self.dot,
            self.peaks_plot,
            self.hr_text,
            self.curr_text,
            self.analyzer_bg,
            self.status_text,
            self.measured_text,
            self.findings_text,
        )

    def show(self) -> None:
        self.ani = animation.FuncAnimation(
            self.fig,
            self._update_frame,
            interval=int(1000 / FPS),
            blit=True,
            cache_frame_data=False,
        )
        plt.show()
