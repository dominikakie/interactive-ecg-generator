import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Slider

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
        self.fig, self.ax = plt.subplots(figsize=(10, 5))
        self.fig.canvas.manager.set_window_title("IIS Project - Synthetic ECG Live Monitor")
        self.fig.patch.set_facecolor("black")
        self.ax.set_facecolor("black")
        self.fig.subplots_adjust(left=0.07, right=0.98, top=0.90, bottom=0.22)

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
        self.ax.set_ylim(-0.6, 1.4)
        self.ax.set_title("Synthetic ECG Monitor (Lead II)", fontsize=12, fontweight="bold", color=MONITOR_GREEN)
        self.ax.set_ylabel("Amplitude [mV]", color=MONITOR_GREEN)
        self.ax.tick_params(colors=MONITOR_GREEN)

        for sp in self.ax.spines.values():
            sp.set_color(SPINE_COLOR)
        self.ax.grid(True, color=GRID_COLOR, linestyle="-", alpha=0.9)

        slider_ax = self.fig.add_axes([0.15, 0.08, 0.70, 0.04], facecolor=GRID_COLOR)
        self.slider = Slider(
            slider_ax, "", 0.0, 1.0,
            valinit=self.engine.tone_target,
            color=MONITOR_GREEN,
        )
        self.fig.text(0.15, 0.025, "parasympathetic (slower)", color=MONITOR_GREEN, fontsize=10)
        self.fig.text(0.85, 0.025, "sympathetic (faster)", color=MONITOR_GREEN, fontsize=10, ha="right")
        self.slider.on_changed(self.engine.set_target_tone)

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