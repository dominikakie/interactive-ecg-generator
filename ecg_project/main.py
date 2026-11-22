from constants import FS, DEFAULT_TONE
from ecg_engine import ECGSimulationEngine
from ecg_ui import ECGMonitorUI


def main() -> None:
    print("=" * 65)
    print("Starting Synthetic ECG Live Monitor...")
    print(f"Sampling Rate: {FS} Hz | Initial Autonomic Tone: {DEFAULT_TONE}")
    print("Move the slider to change sympathetic / parasympathetic balance.")
    print("Close the display window to exit.")
    print("=" * 65)

    engine = ECGSimulationEngine(initial_tone=DEFAULT_TONE)
    ui = ECGMonitorUI(engine=engine)
    ui.show()


if __name__ == "__main__":
    main()