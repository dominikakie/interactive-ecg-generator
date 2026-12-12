# Interactive Synthetic ECG Signal Generator

## Project Description

An interactive, biologically grounded **Lead II Electrocardiogram (ECG)** live monitor developed for the **Intelligent Information Services (IIS)** course.

The application simulates the Sinoatrial (SA) node pacemaker under autonomic nervous system control (Sympathetic / Parasympathetic balance) and projects the electrical activity onto a real-time Lead II ECG waveform using the **Gaussian Superposition Model (Diagram 11)**.

## Main Features

- **Real-Time Lead II ECG Oscilloscope** — smooth, hospital-style live scrolling monitor (250 Hz sampling rate)
- **Autonomic Tone Control (Block 1 — SA Node)** — adjust heart rate (BPM), PR interval, and QT interval dynamically
- **Dynamic P, Q, R, S, T Wave Controls (Block 11)** — real-time sliders for individual wave amplitudes (`P`, `Q`, `R`, `S`, `T`) plus a one-click `Reset` button
- **Zero-Install Web Version** — standalone browser monitor (`web_monitor/index.html`) that works on any device (Windows, macOS, tablet, phone) without installing Python

## Project Structure

```text
interactive-ecg-generator/
├── ecg_project/                  # Python Live Monitor (Matplotlib)
│   ├── constants.py              # Physiological constants, defaults & UI colors
│   ├── ecg_engine.py             # SA node pacemaker & Gaussian ECG engine
│   ├── ecg_ui.py                 # Real-time oscilloscope & interactive sliders
│   └── main.py                   # Application entry point
├── web_monitor/                  # Standalone Web Version (no install needed)
│   └── index.html                # 1-to-1 browser port of the live ECG monitor
└── base_signal_representation/
    └── model.ipynb               # Single-heartbeat Gaussian exploration notebook
```

## Running the Application

### 1. Web Version (Recommended for Doctors / Non-Technical Users)
No installation or downloads required — open directly in any browser:
- **Online (GitHub Pages):** `https://dominikakie.github.io/interactive-ecg-generator/web_monitor/`
- **Offline:** Double-click `web_monitor/index.html` to open it locally in Chrome, Edge, or Safari.

### 2. Desktop Live Monitor (Python / Matplotlib)
Install the required libraries (`numpy`, `matplotlib`) and run `main.py`:

```bash
pip install numpy matplotlib
cd ecg_project
python main.py
```

### 3. Exploratory Jupyter Notebook
To inspect the foundational single-beat Gaussian waveform model:

```bash
jupyter notebook base_signal_representation/model.ipynb
```

