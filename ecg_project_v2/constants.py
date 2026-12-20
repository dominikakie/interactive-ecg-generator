# Signal processing and time step
FS = 250
DT = 1.0 / FS

# Sinoatrial (SA) node parameters
V_THRESHOLD = 1.0
V_RESET = 0.0
R_SA = 0.10

DEFAULT_TONE = 0.35
TAU_TONE = 1.5
TAU_CURRENT = 1.2

# Ion current autonomic modulation coefficients:
#   I_f   = A_F * S - B_F * P + C_F
#   I_CaL = A_C * S - B_C * P + C_C
#   I_K   = A_K * P - B_K * S + C_K
A_F, B_F, C_F = 0.35, 0.20, 0.80
A_C, B_C, C_C = 0.25, 0.15, 0.85
A_K, B_K, C_K = 0.15, 0.15, 0.28

# Healthy reference currents at DEFAULT_TONE = 0.35 (~72 BPM)
IF_REF = A_F * DEFAULT_TONE - B_F * (1.0 - DEFAULT_TONE) + C_F
ICAL_REF = A_C * DEFAULT_TONE - B_C * (1.0 - DEFAULT_TONE) + C_C
IK_REF = A_K * (1.0 - DEFAULT_TONE) - B_K * DEFAULT_TONE + C_K

# Conduction and repolarization timings
AV_DELAY_BASE = 0.23
AV_SYMP_SHORTENING = 0.06
P_PEAK_OFFSET = 0.060
BAZETT_QT_COEFF = 0.40
T_PEAK_RATIO = 0.62
BEAT_MEMORY_SEC = 1.5

# Gaussian wave parameters (Lead II ECG)
P_WAVE = {"offset": 0.060, "width": 0.025, "amp": 0.15}
Q_WAVE = {"offset": -0.015, "width": 0.010, "amp": -0.15}
R_WAVE = {"offset": 0.000, "width": 0.012, "amp": 1.00}
S_WAVE = {"offset": 0.015, "width": 0.015, "amp": -0.25}
T_WAVE = {"base_width": 0.060, "ref_rr": 0.80, "amp": 0.30}

DEFAULT_P_AMP = P_WAVE["amp"]
DEFAULT_Q_AMP = Q_WAVE["amp"]
DEFAULT_R_AMP = R_WAVE["amp"]
DEFAULT_S_AMP = S_WAVE["amp"]
DEFAULT_T_AMP = T_WAVE["amp"]

# Monitor display settings
WINDOW_SEC = 6.0
BUFFER_SIZE = int(FS * WINDOW_SEC)
GAP_SAMPLES = int(0.35 * FS)

FPS = 50
SIM_SPEED = 0.55

MONITOR_GREEN = "#3df58a"
AMBER_COLOR = "#f5b93d"
RED_COLOR = "#ff5c6c"
MUTED_GREEN = "#86b39c"
BG_COLOR = "#090c0e"
PANEL_COLOR = "#11181c"
GRID_COLOR = "#15281f"
SPINE_COLOR = "#1f4231"
