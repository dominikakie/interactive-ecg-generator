const FS = 250;
const DT = 1.0 / FS;

const V_THRESHOLD = 1.0;
const V_RESET = 0.0;
const R_SA = 0.10;

const DEFAULT_TONE = 0.35;
const TAU_TONE = 1.5;

// Ion current autonomic modulation coefficients:
//   If   = a_f * S - b_f * P + c_f
//   ICaL = a_c * S - b_c * P + c_c
//   IK   = a_k * P - b_k * S + c_k
const A_F = 0.35, B_F = 0.20, C_F = 0.80;
const A_C = 0.25, B_C = 0.15, C_C = 0.85;
const A_K = 0.15, B_K = 0.15, C_K = 0.28;

// Healthy reference currents at DEFAULT_TONE = 0.35 (gives ~72 BPM)
const IF_REF   = A_F * DEFAULT_TONE - B_F * (1.0 - DEFAULT_TONE) + C_F; // 0.7925
const ICAL_REF = A_C * DEFAULT_TONE - B_C * (1.0 - DEFAULT_TONE) + C_C; // 0.8400
const IK_REF   = A_K * (1.0 - DEFAULT_TONE) - B_K * DEFAULT_TONE + C_K; // 0.3250

const AV_DELAY_BASE = 0.23;
const AV_SYMP_SHORTENING = 0.06;
const P_PEAK_OFFSET = 0.060;
const BAZETT_QT_COEFF = 0.40;
const T_PEAK_RATIO = 0.62;
const BEAT_MEMORY_SEC = 1.5;

const P_WAVE = { offset: 0.060,  width: 0.025, amp: 0.15 };
const Q_WAVE = { offset: -0.015, width: 0.010, amp: -0.15 };
const R_WAVE = { offset: 0.000,  width: 0.012, amp: 1.00 };
const S_WAVE = { offset: 0.015,  width: 0.015, amp: -0.25 };
const T_WAVE = { base_width: 0.060, ref_rr: 0.80, amp: 0.30 };

const WINDOW_SEC = 6.0;
const BUFFER_SIZE = Math.floor(FS * WINDOW_SEC);
const GAP_SAMPLES = Math.floor(0.35 * FS);
const SIM_SPEED = 0.55;

const Y_MIN = -0.8;
const Y_MAX = 1.8;

const MONITOR_GREEN = "#3df58a";
const GRID_COLOR = "#15281f";

function clamp(x, lo, hi) {
  return Math.max(lo, Math.min(hi, x));
}