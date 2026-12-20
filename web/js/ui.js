// UI setup and render loop
const engine = new ECGSimulationEngine();
const analyzer = new ECGSignalAnalyzer();

const ecgBuffer = new Float64Array(BUFFER_SIZE).fill(NaN);
let writeIdx = 0;
let headIdx = 0;
let detectedPeakBufIndices = [];

const canvas = document.getElementById("ecgCanvas");
const ctx = canvas.getContext("2d");
const showPeaksChk = document.getElementById("showPeaksChk");

function resizeCanvas() {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
window.addEventListener("resize", resizeCanvas);
resizeCanvas();

function bindSlider(sliderId, valId, onChange) {
  const el = document.getElementById(sliderId);
  const valEl = document.getElementById(valId);
  el.addEventListener("input", () => {
    const v = parseFloat(el.value);
    valEl.textContent = v.toFixed(2);
    onChange(v);
  });
  return {
    el,
    valEl,
    set(v) {
      el.value = v.toFixed(2);
      valEl.textContent = v.toFixed(2);
    },
  };
}

// Ion current sliders
const ifCtrl   = bindSlider("ifSlider",   "ifVal",   (v) => { engine.i_f_target = v; });
const icalCtrl = bindSlider("icalSlider", "icalVal", (v) => { engine.i_cal_target = v; });
const ikCtrl   = bindSlider("ikSlider",   "ikVal",   (v) => { engine.i_k_target = v; });

// Tone slider updates autonomic balance and syncs baseline ion currents
const toneCtrl = bindSlider("toneSlider", "toneVal", (v) => {
  engine.setTone(v);
  ifCtrl.set(engine.i_f_target);
  icalCtrl.set(engine.i_cal_target);
  ikCtrl.set(engine.i_k_target);
});

// Direct P, Q, R, S, T sliders
const pCtrl = bindSlider("pSlider", "pVal", (v) => { engine.p_amp = v; });
const qCtrl = bindSlider("qSlider", "qVal", (v) => { engine.q_amp = v; });
const rCtrl = bindSlider("rSlider", "rVal", (v) => { engine.r_amp = v; });
const sCtrl = bindSlider("sSlider", "sVal", (v) => { engine.s_amp = v; });
const tCtrl = bindSlider("tSlider", "tVal", (v) => { engine.t_amp = v; });

// Tab switching
const tabCurrents = document.getElementById("tabCurrents");
const tabWaves = document.getElementById("tabWaves");
const panelCurrents = document.getElementById("panelCurrents");
const panelWaves = document.getElementById("panelWaves");

function setMode(mode) {
  engine.mode = mode;
  const isCurrents = mode === "currents";
  tabCurrents.classList.toggle("active", isCurrents);
  panelCurrents.classList.toggle("active", isCurrents);
  tabWaves.classList.toggle("active", !isCurrents);
  panelWaves.classList.toggle("active", !isCurrents);
}

tabCurrents.addEventListener("click", () => setMode("currents"));
tabWaves.addEventListener("click", () => setMode("waves"));

// Reset button restores both tone, ion currents, and direct waves
document.getElementById("resetBtn").addEventListener("click", () => {
  toneCtrl.set(DEFAULT_TONE);
  engine.setTone(DEFAULT_TONE);
  ifCtrl.set(IF_REF);
  icalCtrl.set(ICAL_REF);
  ikCtrl.set(IK_REF);

  pCtrl.set(P_WAVE.amp); engine.p_amp = P_WAVE.amp;
  qCtrl.set(Q_WAVE.amp); engine.q_amp = Q_WAVE.amp;
  rCtrl.set(R_WAVE.amp); engine.r_amp = R_WAVE.amp;
  sCtrl.set(S_WAVE.amp); engine.s_amp = S_WAVE.amp;
  tCtrl.set(T_WAVE.amp); engine.t_amp = T_WAVE.amp;
});

function updateAnalyzerUI(result) {
  const banner = document.getElementById("statusBanner");
  const label = document.getElementById("statusLabel");
  const sub = document.getElementById("statusSub");
  const strip = document.getElementById("measuredStrip");
  const list = document.getElementById("findingsList");

  if (!result.ready) return;

  detectedPeakBufIndices = result.peaks;
  const m = result.measured;
  strip.innerHTML =
    `<span>HR: <strong>${m.bpm.toFixed(0)} BPM</strong></span>` +
    `<span>RR: <strong>${m.rrMs.toFixed(0)} ms</strong></span>` +
    `<span>P: <strong>${m.p >= 0 ? "+" : ""}${m.p.toFixed(2)}</strong></span>` +
    `<span>Q: <strong>${m.q >= 0 ? "+" : ""}${m.q.toFixed(2)}</strong></span>` +
    `<span>R: <strong>${m.r >= 0 ? "+" : ""}${m.r.toFixed(2)}</strong></span>` +
    `<span>S: <strong>${m.s >= 0 ? "+" : ""}${m.s.toFixed(2)}</strong></span>` +
    `<span>T: <strong>${m.t >= 0 ? "+" : ""}${m.t.toFixed(2)} mV</strong></span>`;

  const topScore = result.findings.length > 0 ? result.findings[0].score : 0;

  banner.classList.remove("normal", "borderline", "abnormal");
  if (topScore < 0.20) {
    banner.classList.add("normal");
    label.textContent = "NORMAL SINUS RHYTHM";
    sub.textContent = "Measured heart rate and P-QRS-T waves are within normal range";
  } else if (topScore < 0.55) {
    banner.classList.add("borderline");
    label.textContent = "MILD DEVIATION DETECTED";
    sub.textContent = `${result.findings.length} mild change(s) observed in the live ECG`;
  } else {
    banner.classList.add("abnormal");
    label.textContent = "ECG ABNORMALITY DETECTED";
    sub.textContent = `Primary finding: ${result.findings[0].name}`;
  }

  if (result.findings.length === 0) {
    list.innerHTML =
      `<div class="normal-msg">No abnormalities detected. Adjust Ion Currents, Tone, or Direct Waves to observe live ECG changes.</div>`;
    return;
  }

  list.innerHTML = result.findings
    .map((f) => {
      const pct = Math.round(f.score * 100);
      let level = "Mild";
      if (f.score >= 0.72) level = "Marked";
      else if (f.score >= 0.40) level = "Moderate";

      const isAlert = f.score >= 0.55;
      const barCls = isAlert ? "bar-red" : "bar-amber";
      const itemCls = isAlert ? "active-alert" : "active-warn";
      const txtCol = isAlert ? "var(--red)" : "var(--amber)";
      return `
        <div class="finding-item ${itemCls}">
          <div class="finding-top">
            <span style="color:${txtCol}">${f.name}</span>
            <span style="color:${txtCol}">${level}</span>
          </div>
          <div class="finding-desc">${f.desc}</div>
          <div class="bar-track">
            <div class="bar-fill ${barCls}" style="width:${pct}%"></div>
          </div>
        </div>
      `;
    })
    .join("");
}

function drawFrame() {
  const W = canvas.getBoundingClientRect().width;
  const H = canvas.getBoundingClientRect().height;
  const padL = 56, padR = 16, padT = 14, padB = 28;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, W, H);

  ctx.strokeStyle = GRID_COLOR;
  ctx.lineWidth = 1;
  ctx.font = "11px sans-serif";
  ctx.fillStyle = MONITOR_GREEN;

  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  for (let sec = 0; sec <= WINDOW_SEC; sec += 1) {
    const x = padL + (sec / WINDOW_SEC) * plotW;
    ctx.beginPath();
    ctx.moveTo(x, padT);
    ctx.lineTo(x, padT + plotH);
    ctx.stroke();
    ctx.fillText(`${sec}s`, x, padT + plotH + 6);
  }

  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let mv = -0.5; mv <= 1.51; mv += 0.5) {
    const y = padT + plotH - ((mv - Y_MIN) / (Y_MAX - Y_MIN)) * plotH;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(padL + plotW, y);
    ctx.stroke();
    ctx.fillText(mv.toFixed(1), padL - 8, y);
  }

  ctx.save();
  ctx.translate(14, padT + plotH / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = "center";
  ctx.fillStyle = MONITOR_GREEN;
  ctx.font = "12px sans-serif";
  ctx.fillText("Amplitude [mV]", 0, 0);
  ctx.restore();

  ctx.strokeStyle = "#1f4231";
  ctx.strokeRect(padL, padT, plotW, plotH);

  // Draw ECG trace
  ctx.strokeStyle = MONITOR_GREEN;
  ctx.lineWidth = 2.0;
  ctx.beginPath();
  let penDown = false;
  for (let i = 0; i < BUFFER_SIZE; i++) {
    const v = ecgBuffer[i];
    if (Number.isNaN(v)) {
      penDown = false;
      continue;
    }
    const x = padL + (i / (BUFFER_SIZE - 1)) * plotW;
    const clamped = clamp(v, Y_MIN, Y_MAX);
    const y = padT + plotH - ((clamped - Y_MIN) / (Y_MAX - Y_MIN)) * plotH;
    if (!penDown) {
      ctx.moveTo(x, y);
      penDown = true;
    } else {
      ctx.lineTo(x, y);
    }
  }
  ctx.stroke();

  // Optional detected R-peak markers
  if (showPeaksChk.checked && detectedPeakBufIndices.length > 0) {
    ctx.fillStyle = "rgba(245, 185, 61, 0.9)";
    ctx.font = "bold 10px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    for (let k = 0; k < detectedPeakBufIndices.length; k++) {
      const idx = detectedPeakBufIndices[k];
      const v = ecgBuffer[idx];
      if (Number.isNaN(v)) continue;
      const x = padL + (idx / (BUFFER_SIZE - 1)) * plotW;
      const clamped = clamp(v, Y_MIN, Y_MAX);
      const y = padT + plotH - ((clamped - Y_MIN) / (Y_MAX - Y_MIN)) * plotH;
      ctx.beginPath();
      ctx.arc(x, y, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillText("R", x, Math.max(padT + 14, y - 6));
    }
  }

  // Sweeping white head dot
  const headV = ecgBuffer[headIdx];
  if (!Number.isNaN(headV)) {
    const hx = padL + (headIdx / (BUFFER_SIZE - 1)) * plotW;
    const clamped = clamp(headV, Y_MIN, Y_MAX);
    const hy = padT + plotH - ((clamped - Y_MIN) / (Y_MAX - Y_MIN)) * plotH;
    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.arc(hx, hy, 4, 0, Math.PI * 2);
    ctx.fill();
  }

  // HUD Text
  ctx.fillStyle = MONITOR_GREEN;
  ctx.textBaseline = "top";
  ctx.textAlign = "left";
  ctx.font = "bold 18px sans-serif";
  const bpmText = `${Math.round(engine.bpm)} BPM   PR ${(engine.last_pr * 1000).toFixed(0)} ms   QT ${(engine.last_qt * 1000).toFixed(0)} ms`;
  ctx.fillText(bpmText, padL + 14, padT + 14);

  ctx.textAlign = "right";
  ctx.font = "bold 12px sans-serif";
  const currText = `I_f=${engine.i_f.toFixed(2)}  I_CaL=${engine.i_cal.toFixed(2)}  I_K=${engine.i_k.toFixed(2)}  |  S=${engine.sympathetic.toFixed(2)} P=${engine.parasympathetic.toFixed(2)}`;
  ctx.fillText(currText, padL + plotW - 14, padT + 16);
}

let lastTs = performance.now();
let lastAnalyzeTs = 0;
let sampleAccumulator = 0;

function animate(now) {
  const dtSec = Math.min((now - lastTs) / 1000, 0.1);
  lastTs = now;
  sampleAccumulator += dtSec * FS * SIM_SPEED;

  const steps = Math.floor(sampleAccumulator);
  sampleAccumulator -= steps;

  for (let s = 0; s < steps; s++) {
    const voltage = engine.step();
    ecgBuffer[writeIdx] = voltage;
    ecgBuffer[(writeIdx + GAP_SAMPLES) % BUFFER_SIZE] = NaN;
    analyzer.pushSample(engine.current_time, voltage, writeIdx);
    headIdx = writeIdx;
    writeIdx = (writeIdx + 1) % BUFFER_SIZE;
  }

  if (now - lastAnalyzeTs > 280) {
    lastAnalyzeTs = now;
    const result = analyzer.analyze(engine.last_pr * 1000);
    updateAnalyzerUI(result);
  }

  drawFrame();
  requestAnimationFrame(animate);
}

requestAnimationFrame(animate);