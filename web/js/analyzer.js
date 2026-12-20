class ECGSignalAnalyzer {
    constructor() {
        this.historyLen = Math.floor(4.5 * FS);
        this.samples = [];
    }

    pushSample(t, v, bufIdx) {
        this.samples.push({ t, v, bufIdx });
        if (this.samples.length > this.historyLen) {
            this.samples.shift();
        }
    }

    static rampUp(x, low, high) {
        if (x <= low) return 0.0;
        if (x >= high) return 1.0;
        const u = (x - low) / (high - low);
        return u * u * (3 - 2 * u);
    }

    static rampDown(x, low, high) {
        return 1.0 - ECGSignalAnalyzer.rampUp(x, low, high);
    }

    analyze(currentPrMs) {
        const n = this.samples.length;
        if (n < Math.floor(2.0 * FS)) {
            return { ready: false, peaks: [] };
        }

        // Locate sharp QRS complexes from signal slope
        const slope = new Float64Array(n);
        let maxSlope = 0;
        let maxAbsV = 0;
        for (let i = 1; i < n; i++) {
        const dv = Math.abs(this.samples[i].v - this.samples[i - 1].v);
        slope[i] = dv;
        if (dv > maxSlope) maxSlope = dv;
            const av = Math.abs(this.samples[i].v);
            if (av > maxAbsV) maxAbsV = av;
        }

        if (maxSlope < 0.012 || maxAbsV < 0.12) {
        return {
            ready: true,
            peaks: [],
            measured: { bpm: 0, rrMs: 0, p: 0, q: 0, r: maxAbsV, s: 0, t: 0 },
            findings: [
                {
                    name: "Very Low QRS Voltage / Flatline",
                    score: 0.95,
                    desc: "No clear QRS slope detected in the live ECG signal.",
                },
            ],
        };
        }

        const slopeThresh = Math.max(0.018, 0.42 * maxSlope);
        const refractory = Math.floor(0.28 * FS);
        const qrsIndices = [];
        let i = 2;
        while (i < n - 2) {
            if (slope[i] > slopeThresh) {
                const winStart = Math.max(0, i - 5);
                const winEnd = Math.min(n - 1, i + 8);
                let bestIdx = i;
                let bestVal = -Infinity;
                for (let k = winStart; k <= winEnd; k++) {
                    if (this.samples[k].v > bestVal) {
                        bestVal = this.samples[k].v;
                        bestIdx = k;
                    }
                }
                qrsIndices.push(bestIdx);
                i = bestIdx + refractory;
            } else {
                i++;
            }
        }

        if (qrsIndices.length < 2) {
            return { ready: false, peaks: qrsIndices.map((idx) => this.samples[idx].bufIdx) };
        }

        const rrList = [];
        for (let k = 1; k < qrsIndices.length; k++) {
            const dt = this.samples[qrsIndices[k]].t - this.samples[qrsIndices[k - 1]].t;
            if (dt > 0.25 && dt < 2.2) rrList.push(dt);
        }
        if (rrList.length === 0) {
            return { ready: false, peaks: [] };
        }

        const meanRR = rrList.reduce((a, b) => a + b, 0) / rrList.length;
        const measuredBPM = 60.0 / meanRR;

        const preWin = Math.floor(0.28 * FS);
        const postWin = Math.floor(0.45 * FS);
        let beatIdx = -1;
        for (let k = qrsIndices.length - 1; k >= 0; k--) {
            if (qrsIndices[k] >= preWin && qrsIndices[k] + postWin < n) {
                beatIdx = qrsIndices[k];
                break;
            }
        }
        if (beatIdx === -1) {
            beatIdx = qrsIndices[qrsIndices.length - 1];
        }

        const getRange = (offA, offB) => {
            const sA = Math.max(0, beatIdx + offA);
            const sB = Math.min(n - 1, beatIdx + offB);
            let minV = Infinity, maxV = -Infinity, extV = 0;
            for (let k = sA; k <= sB; k++) {
                const val = this.samples[k].v;
                if (val < minV) minV = val;
                if (val > maxV) maxV = val;
                if (Math.abs(val) > Math.abs(extV)) extV = val;
            }
            return { minV, maxV, extV };
        };

        const rVal = getRange(-4, 4).maxV;
        const qVal = getRange(-12, -2).minV;
        const sVal = getRange(2, 12).minV;
        const pVal = getRange(-65, -18).extV;
        const tVal = getRange(28, 110).extV;

        const rSafe = Math.max(rVal, 0.20);
        const qRatio = Math.abs(Math.min(0, qVal)) / rSafe;
        const tRatio = Math.max(0, tVal) / rSafe;

        const candidates = [
            {
                name: "Sinus Tachycardia",
                score: ECGSignalAnalyzer.rampUp(measuredBPM, 95, 112),
                desc: `Fast heart rate measured at ${measuredBPM.toFixed(0)} BPM (normal: 60–100 BPM).`,
            },
            {
                name: "Sinus Bradycardia",
                score: ECGSignalAnalyzer.rampDown(measuredBPM, 48, 62),
                desc: `Slow heart rate measured at ${measuredBPM.toFixed(0)} BPM (normal: 60–100 BPM).`,
            },
            {
                name: "Prolonged PR Interval (AV Delay)",
                score: ECGSignalAnalyzer.rampUp(currentPrMs, 200, 255),
                desc: `Extended AV conduction delay (${currentPrMs.toFixed(0)} ms; normal: 120–200 ms).`,
            },
            {
                name: "High R-Wave Voltage",
                score: ECGSignalAnalyzer.rampUp(rVal, 1.05, 1.50),
                desc: `Tall R peak (${rVal.toFixed(2)} mV), may be seen in left ventricular hypertrophy.`,
            },
            {
                name: "Low QRS Voltage",
                score: ECGSignalAnalyzer.rampDown(rVal, 0.18, 0.50),
                desc: `Small R peak (${rVal.toFixed(2)} mV), reduced ventricular amplitude.`,
            },
            {
                name: "Deep / Pathological Q Wave",
                score:
                0.55 * ECGSignalAnalyzer.rampUp(qRatio, 0.14, 0.30) +
                0.45 * ECGSignalAnalyzer.rampUp(Math.abs(Math.min(0, qVal)), 0.08, 0.24),
                desc: `Deep Q deflection (${qVal.toFixed(2)} mV, |Q|/R = ${(qRatio * 100).toFixed(0)}%), may indicate prior myocardial injury.`,
            },
            {
                name: "Deep S Wave",
                score: ECGSignalAnalyzer.rampUp(Math.abs(Math.min(0, sVal)), 0.22, 0.48),
                desc: `Prominent downward S wave (${sVal.toFixed(2)} mV), may be seen in conduction delay.`,
            },
            {
                name: "T-Wave Inversion / Flattening",
                score: ECGSignalAnalyzer.rampDown(tVal, -0.20, 0.06),
                desc: `Negative or flat T wave (${tVal.toFixed(2)} mV), abnormal ventricular repolarization.`,
            },
            {
                name: "Tall / Peaked T Wave",
                score:
                0.60 * ECGSignalAnalyzer.rampUp(tVal, 0.42, 0.70) +
                0.40 * ECGSignalAnalyzer.rampUp(tRatio, 0.50, 0.85),
                desc: `Elevated T wave (${tVal.toFixed(2)} mV, T/R = ${(tRatio * 100).toFixed(0)}%), may be seen in hyperkalemia.`,
            },
            {
                name: "Absent or Inverted P Wave",
                score: ECGSignalAnalyzer.rampDown(pVal, 0.01, 0.07),
                desc: `Missing or negative P wave (${pVal.toFixed(2)} mV), possible non-sinus / junctional rhythm.`,
            },
        ];

        const activeFindings = candidates.filter((c) => c.score >= 0.12).sort((a, b) => b.score - a.score);

        return {
            ready: true,
            peaks: qrsIndices.map((idx) => this.samples[idx].bufIdx),
            measured: {
                bpm: measuredBPM,
                rrMs: meanRR * 1000,
                p: pVal,
                q: qVal,
                r: rVal,
                s: sVal,
                t: tVal,
            },
            findings: activeFindings,
        };
    }
}