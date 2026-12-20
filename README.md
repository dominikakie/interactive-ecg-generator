# Interactive Synthetic ECG Signal Generator

## Project Description

An interactive, biologically grounded **Lead II Electrocardiogram (ECG) monitor**, developed as part of the **Intelligent Information Services (IIS)** course.

The application simulates the Sinoatrial (SA) node pacemaker under autonomic nervous system control, incorporating the balance between sympathetic and parasympathetic activity. The generated cardiac activity is projected onto a real-time Lead II ECG waveform using the **Gaussian Superposition Model**.

The project includes an interactive web-based ECG monitor and Python-based simulation components for exploring cardiac signal generation and physiological parameter modulation.

## Main Features

- **Real-Time Lead II ECG Oscilloscope** — live visualization of the synthetic ECG waveform with a 250 Hz sampling frequency.
- **Autonomic Tone Control (SA Node)** — adjust sympathetic and parasympathetic activity and observe its effects on heart rate (BPM), PR interval, and QT interval.
- **Ion Currents Control** — independently adjust the funny current (I_f), L-type calcium current (I_CaL), and potassium current (I_K) to explore their influence on the generated ECG signal.
- **Dynamic P, Q, R, S, T Wave Controls** — independently modify individual ECG wave amplitudes in Direct Waves mode.
- **Live ECG Signal Analyzer** — extract waveform measurements, detect R-peaks, calculate heart rate and RR intervals, and display potential signal abnormalities based on predefined thresholds.
- **Interactive Web Interface** — browser-based monitor with real-time visualization and controls, accessible without installing Python.

## Project Structure

```text
interactive-ecg-generator/
│
├── ecg_project_v2/                 # Python ECG simulation project
│   ├── constants.py                # Sampling rate, SA node, ion current coefficients & UI colors
│   ├── ecg_engine.py               # ECGSimulationEngine (Ion Currents & Direct Waves modes)
│   ├── ecg_analyzer.py             # ECGSignalAnalyzer (R-peak detection & clinical status)
│   ├── ecg_ui.py                   # Real-time dark monitor, mode switches, sliders & analyzer panel
│   └── main.py                     # Application entry point
│
├── base_signal_representation/
│   └── model.ipynb                 # Single-heartbeat Gaussian exploration notebook
│
├── web/                            # Web monitor assets & JavaScript modules
│   ├── style.css                   # Dark hospital monitor styling & layout
│   └── js/
│       ├── constants.js            # Sampling rate, SA node, ion current coefficients & defaults
│       ├── engine.js               # ECG simulation engine (Ion Currents & Direct Waves modes)
│       ├── analyzer.js             # Live R-peak detection & clinical status analyzer
│       └── ui.js                   # Canvas rendering, mode switches, sliders & analyzer UI
│
├── index.html                      # Offline application entry point
│
├── ECG_Project_Report.docx         # Project report
│
├── requirements.txt                # Python dependencies
└── README.md
```

## Running the Application

### 1. Web Version (Recommended)

The web application can be accessed directly through a browser without installing Python or additional dependencies.

**Online (GitHub Pages):**

https://dominikakie.github.io/interactive-ecg-generator/

**Offline:**

Download `index.html` and open in Chrome, Edge, Firefox, or Safari.

### 2. Python ECG Simulation

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

Navigate to the Python project directory:

```bash
cd ecg_project_v2
```

Run the application:

```bash
python main.py
```

*Note: The Python entry point and module structure should match the files available in `ecg_project_v2/`.*

### 3. Exploratory Jupyter Notebook

To explore the foundational Gaussian ECG waveform representation, launch Jupyter Notebook:

```bash
jupyter notebook base_signal_representation/model.ipynb
```

## Technologies

- **Python** — simulation and computational components.
- **NumPy** — numerical computations.
- **Matplotlib** — Python-based signal visualization.
- **HTML5** — web application structure.
- **CSS3** — web interface styling.
- **JavaScript** — real-time ECG simulation, visualization, and signal analysis.

## Disclaimer

This project is intended for educational and research purposes. The generated ECG signals and automated analysis are synthetic and should not be used for clinical diagnosis or medical decision-making.
