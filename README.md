# Interactive ECG Signal Generator

## Project Description

An interactive Python-based simulator for generating
and visualizing synthetic electrocardiogram (ECG) signals.

The application allows users to modify physiological
parameters and observe their influence on ECG waveforms.

## Main Features

- Synthetic ECG signal generation
- Heart rate control
- P, QRS and T wave visualization
- Autonomic tone simulation
- AV conduction delay
- Noise generation
- Heart rate variability
- Arrhythmia simulation
- Interactive Streamlit interface

## Technologies

- Python
- NumPy
- SciPy
- Matplotlib
- Streamlit
- Plotly

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the Applications

### 1. Interactive Web Dashboard (Streamlit)
To launch the interactive dashboard with sliders and presets:
```bash
streamlit run run_streamlit_app.py
```


### 2. Live Scrolling Oscilloscope (Matplotlib)
To run the continuous real-time moving ECG monitor:
```bash
python run_ecg_live.py
```

### 3. Exploratory Jupyter Notebook
To review the foundational single-beat Gaussian formulation:
```bash
jupyter notebook model.ipynb
```

