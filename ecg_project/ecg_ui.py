import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Slider, Button

from constants import *
from ecg_engine import ECGSimulationEngine


class ECGMonitorUI:
    def __init__(self, engine: ECGSimulationEngine):
        self.engine = engine

        self.x_axis = np.arange(BUFFER_SIZE) / FS
        self.ecg_buffer = np.full(BUFFER_SIZE, np.nan)
        self.write_idx = 0

        self._build_layout()

    def _build_layout(self) -> None:
        self.fig, self.ax = plt.subplots(figsize=(11, 7.5))
        self.fig.canvas.manager.set_window_title("IIS Project - Synthetic ECG Live Monitor")
        self.fig.patch.set_facecolor("black")
        self.ax.set_facecolor("black")
        self.fig.subplots_adjust(left=0.08, right=0.95, top=0.92, bottom=0.38)

        self.line, = self.ax.plot(self.x_axis, self.ecg_buffer, color=MONITOR_GREEN, lw=2.0)
        self.dot, = self.ax.plot([], [], "o", color="white", ms=5)

        self.hr_text = self.ax.text(
            0.02, 0.88, "", transform=self.ax.transAxes,
            fontsize=15, fontweight="bold", color=MONITOR_GREEN,
        )
        self.autonomic_text = self.ax.text(
            0.98, 0.88, "", transform=self.ax.transAxes,
            fontsize=11, fontweight="bold", color=MONITOR_GREEN, ha="right",
        )

        self.ax.set_xlim(0, WINDOW_SEC)
        self.ax.set_ylim(-0.8, 1.8)
        self.ax.set_title("Synthetic ECG Monitor (Lead II)", fontsize=12, fontweight="bold", color=MONITOR_GREEN)
        self.ax.set_ylabel("Amplitude [mV]", color=MONITOR_GREEN)
        self.ax.tick_params(colors=MONITOR_GREEN)

        for sp in self.ax.spines.values():
            sp.set_color(SPINE_COLOR)
        self.ax.grid(True, color=GRID_COLOR, linestyle="-", alpha=0.9)

        # ------------------ CONTROLS AREA ------------------
        # Section 1: Autonomic Tone (SA Node)
        self.fig.text(0.08, 0.325, "Autonomic Tone Control (SA Node):", color=MONITOR_GREEN, fontsize=10, fontweight="bold")
        tone_ax = self.fig.add_axes([0.16, 0.285, 0.68, 0.025], facecolor=GRID_COLOR)
        self.tone_slider = Slider(
            tone_ax, "Tone", 0.0, 1.0,
            valinit=self.engine.tone_target,
            color=MONITOR_GREEN,
        )
        self.fig.text(0.16, 0.260, "← Parasympathetic (slower)", color=MONITOR_GREEN, fontsize=8, alpha=0.8)
        self.fig.text(0.84, 0.260, "Sympathetic (faster) →", color=MONITOR_GREEN, fontsize=8, ha="right", alpha=0.8)
        self.tone_slider.on_changed(self.engine.set_target_tone)

        # Section 2: ECG Morphology (Diagram 11 - Wave Amplitudes)
        self.fig.text(0.08, 0.210, "ECG Morphology (Diagram 11 - P, Q, R, S, T Amplitudes [mV]):", color=MONITOR_GREEN, fontsize=10, fontweight="bold")

        # Left Column: P, Q, R
        p_ax = self.fig.add_axes([0.16, 0.155, 0.28, 0.022], facecolor=GRID_COLOR)
        self.p_slider = Slider(p_ax, "P Wave", -0.20, 0.60, valinit=self.engine.p_amp, color=MONITOR_GREEN)
        self.p_slider.on_changed(self.engine.set_p_amp)

        q_ax = self.fig.add_axes([0.16, 0.105, 0.28, 0.022], facecolor=GRID_COLOR)
        self.q_slider = Slider(q_ax, "Q Wave", -0.60, 0.10, valinit=self.engine.q_amp, color=MONITOR_GREEN)
        self.q_slider.on_changed(self.engine.set_q_amp)

        r_ax = self.fig.add_axes([0.16, 0.055, 0.28, 0.022], facecolor=GRID_COLOR)
        self.r_slider = Slider(r_ax, "R Wave", 0.00, 2.00, valinit=self.engine.r_amp, color=MONITOR_GREEN)
        self.r_slider.on_changed(self.engine.set_r_amp)

        # Right Column: S, T, Reset
        s_ax = self.fig.add_axes([0.62, 0.155, 0.28, 0.022], facecolor=GRID_COLOR)
        self.s_slider = Slider(s_ax, "S Wave", -0.80, 0.10, valinit=self.engine.s_amp, color=MONITOR_GREEN)
        self.s_slider.on_changed(self.engine.set_s_amp)

        t_ax = self.fig.add_axes([0.62, 0.105, 0.28, 0.022], facecolor=GRID_COLOR)
        self.t_slider = Slider(t_ax, "T Wave", -0.40, 0.80, valinit=self.engine.t_amp, color=MONITOR_GREEN)
        self.t_slider.on_changed(self.engine.set_t_amp)

        reset_ax = self.fig.add_axes([0.62, 0.048, 0.11, 0.030], facecolor=GRID_COLOR)
        self.reset_button = Button(reset_ax, "Reset", color=PANEL_COLOR, hovercolor=GRID_COLOR)
        self.reset_button.label.set_color(MONITOR_GREEN)
        self.reset_button.label.set_fontsize(9)
        self.reset_button.label.set_fontweight("bold")
        self.fig.text(0.75, 0.055, "Restore defaults", color=MONITOR_GREEN, fontsize=8, alpha=0.7)

        def _on_reset(_event):
            self.tone_slider.reset()
            self.p_slider.reset()
            self.q_slider.reset()
            self.r_slider.reset()
            self.s_slider.reset()
            self.t_slider.reset()

        self.reset_button.on_clicked(_on_reset)

        # Format slider labels and values styling
        for s in [self.tone_slider, self.p_slider, self.q_slider, self.r_slider, self.s_slider, self.t_slider]:
            s.label.set_color(MONITOR_GREEN)
            s.label.set_fontsize(9)
            s.valtext.set_color(MONITOR_GREEN)
            s.valtext.set_fontsize(9)

    def _update_frame(self, _frame):
        head = self.write_idx
        for _ in range(SAMPLES_PER_FRAME):
            voltage = self.engine.step()
            self.ecg_buffer[self.write_idx] = voltage
            self.ecg_buffer[(self.write_idx + GAP_SAMPLES) % BUFFER_SIZE] = np.nan
            head = self.write_idx
            self.write_idx = (self.write_idx + 1) % BUFFER_SIZE

        self.line.set_ydata(self.ecg_buffer)
        self.dot.set_data([self.x_axis[head]], [self.ecg_buffer[head]])
        self.hr_text.set_text(
            f"{int(round(self.engine.bpm))} BPM   PR {self.engine.last_pr * 1000:.0f} ms   QT {self.engine.last_qt * 1000:.0f} ms"
        )
        self.autonomic_text.set_text(
            f"S = {self.engine.sympathetic:.2f}  |  P = {self.engine.parasympathetic:.2f}"
        )

        return self.line, self.dot, self.hr_text, self.autonomic_text

    def show(self) -> None:
        self.ani = animation.FuncAnimation(
            self.fig,
            self._update_frame,
            interval=int(1000 / FPS),
            blit=True,
            cache_frame_data=False,
        )
        plt.show()