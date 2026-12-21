# Interactive Synthetic ECG Signal Generator

## Project Description

An interactive, biologically grounded **Lead II Electrocardiogram (ECG) monitor**, developed as part of the **Intelligent Information Services (IIS)** course.

The application simulates the Sinoatrial (SA) node pacemaker under autonomic nervous system control, incorporating the balance between sympathetic and parasympathetic activity. The resulting cardiac activity is projected onto a real-time Lead II ECG waveform using the **Gaussian Superposition Model**.

The project combines an interactive web-based ECG monitor with Python-based simulation components, providing an environment for exploring cardiac signal generation and physiological parameter modulation.

## Main Features

- **Real-Time Lead II ECG Oscilloscope** — live visualization of the synthetic ECG waveform with a sampling frequency of 250 Hz.
- **Autonomic Tone Control (SA Node)** — adjust sympathetic and parasympathetic activity and observe their effects on heart rate (BPM), PR interval, and QT interval.
- **Ion Currents Control** — independently adjust the funny current (I_f), L-type calcium current (I_CaL), and potassium current (I_K) to explore their influence on the generated ECG signal.
- **Dynamic P, Q, R, S, T Wave Controls** — independently modify individual ECG wave amplitudes in Direct Waves mode.
- **Live ECG Signal Analyzer** — extract waveform measurements, detect R-peaks, calculate heart rate and RR intervals, and identify potential signal abnormalities based on predefined thresholds.
- **Interactive Web Interface** — browser-based monitor with real-time visualization and interactive controls.
- **Standalone Offline Version** — a self-contained HTML file that allows the web application to run locally without an internet connection or Python installation.

## Project Structure

```text
interactive-ecg-generator/
│
├── index.html                      # Main online web application
├── offline-ecg-generator.html      # Standalone offline web application
│
├── web/
│   ├── style.css                   # Application styling
│   └── js/
│       ├── constants.js            # Simulation constants and default values
│       ├── engine.js               # ECG simulation engine
│       ├── analyzer.js             # ECG signal analysis and peak detection
│       └── ui.js                   # User interface and visualization logic
│
├── base_signal_representation/
│   └── model.ipynb                 # Single-heartbeat Gaussian exploration notebook
│
├── ecg_project_v2/                 # Python ECG simulation project
│
├── ECG_Project_Report.docx         # Project report
├── Possible_Research_Paths.docx    # Potential research directions
├── requirements.txt                # Python dependencies
├── .gitignore
└── README.md
```

## Running the Application

### 1. Web Application

The project provides two ways to run the interactive ECG monitor.

**Online version (GitHub Pages)**

Access the application directly through a web browser:

https://dominikakie.github.io/interactive-ecg-generator/

The online version requires an internet connection to access the hosted application.

**Offline version**

The project also includes a standalone HTML version.

1. Download `offline-ecg-generator.html`.
2. Open the file in Chrome, Edge, Firefox, or Safari.
3. Use the application directly in your browser without installing Python or additional dependencies.
s
The offline version is intended to work independently of the other project files.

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

*Note: The Python entry point and module structure should correspond to the files available in `ecg_project_v2/`.*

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
- **CSS3** — user interface styling.
- **JavaScript** — real-time ECG simulation, visualization, and signal analysis.

## Disclaimer

This project is intended for educational and research purposes. The generated ECG signals and automated analysis are synthetic and should not be used for clinical diagnosis or medical decision-making.
