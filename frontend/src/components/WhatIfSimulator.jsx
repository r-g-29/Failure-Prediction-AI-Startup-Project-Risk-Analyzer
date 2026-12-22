import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

const FIELDS = [
  { key: "budget_adequacy", label: "Budget Adequacy", inverse: false },
  { key: "market_validation", label: "Market Validation", inverse: false },
  { key: "technical_readiness", label: "Technical Readiness", inverse: false },
  { key: "team_experience", label: "Team Experience", inverse: false },
  { key: "resource_availability", label: "Resource Availability", inverse: false },
  { key: "competition_intensity", label: "Competition Intensity", inverse: true },
  { key: "regulatory_complexity", label: "Regulatory Complexity", inverse: true },
];

const pretty = (k) =>
  String(k || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

const riskClass = (lvl) => {
  const v = String(lvl || "").toLowerCase();
  if (v === "high") return "high";
  if (v === "medium") return "medium";
  if (v === "low") return "low";
  return "";
};

export default function WhatIfSimulator({
  project,
  assessmentInputs,
  result,
  loading,
  busy,
  onSimulate,
  onGoToEvaluation,
}) {
  const [draft, setDraft] = useState(null);

  if (loading) {
    return (
      <div className="card">
        <h2>What-If Risk Simulator</h2>
        <p className="muted">Loading baseline assessment ratings...</p>
      </div>
    );
  }

  if (!assessmentInputs) {
    return (
      <div className="card">
        <h2>What-If Risk Simulator</h2>
        <div className="m3-empty">
          <p className="muted">
            No saved assessment ratings found for{" "}
            <strong>{project.project_name}</strong>. Complete a Risk Assessment first
            to simulate rating improvements.
          </p>
          {onGoToEvaluation && (
            <button type="button" className="rerun" onClick={onGoToEvaluation}>
              Go to Risk Assessment
            </button>
          )}
        </div>
      </div>
    );
  }

  const simulatedValues = draft || assessmentInputs;

  const changedPayload = {};
  for (const { key } of FIELDS) {
    if (simulatedValues[key] !== assessmentInputs[key]) {
      changedPayload[key] = simulatedValues[key];
    }
  }
  const hasChanges = Object.keys(changedPayload).length > 0;

  const applyBestCase = () => {
    const next = {};
    for (const { key, inverse } of FIELDS) {
      next[key] = inverse ? 1 : 5;
    }
    setDraft(next);
    onSimulate(next);
  };

  const handleSimulate = () => {
    const payload = hasChanges ? changedPayload : simulatedValues;
    onSimulate(payload);
  };

  const sim = result?.what_if_analysis || null;
  const comp = sim?.comparison || null;
  const origMl = sim?.original_assessment?.ml_prediction || null;
  const simMl = sim?.simulated_assessment?.ml_prediction || null;

  const chartData = comp?.category_comparison
    ? Object.entries(comp.category_comparison).map(([cat, vals]) => ({
        category: pretty(cat).replace(" Risk", "").replace("Competition Regulatory", "Comp. & Reg."),
        Original: vals.original_score,
        Simulated: vals.simulated_score,
      }))
    : [];

  const delta = comp?.risk_score_change ?? 0;
  const deltaTone = delta < 0 ? "low" : delta > 0 ? "high" : "";

  return (
    <div className="stack">
      <div className="card">
        <div className="between m3-head">
          <div>
            <div className="m3-title-line">
              <h2>What-If Risk Simulator</h2>
              <span className="badge">Read-only simulation</span>
            </div>
            <p className="muted small" style={{ margin: 0 }}>
              Adjust ratings for <strong>{project.project_name}</strong> to preview how
              improvements change category scores and Random Forest risk predictions
              without modifying saved data.
            </p>
          </div>

          <div className="m3-inline-controls">
            <button
              type="button"
              className="mini"
              onClick={() => setDraft({ ...assessmentInputs })}
              disabled={!hasChanges || busy}
            >
              Reset to Baseline
            </button>
            <button
              type="button"
              className="mini sf-btn-accent"
              onClick={applyBestCase}
              disabled={busy}
            >
              Best-Case Preset
            </button>
            <button
              className="primary m3-gen-btn"
              type="button"
              onClick={handleSimulate}
              disabled={busy}
            >
              {busy ? "Simulating..." : "Run What-If Simulation"}
            </button>
          </div>
        </div>

        <div className="m4-whatif-grid">
          {FIELDS.map(({ key, label, inverse }) => {
            const origVal = assessmentInputs[key];
            const curVal = simulatedValues[key];
            const changed = curVal !== origVal;
            return (
              <div
                className={`sf-rating-row ${changed ? "m4-modified-row" : ""}`}
                key={key}
              >
                <div className="sf-rating-info">
                  <span className="sf-label-text">{label}</span>
                  <small className="muted sf-hint">
                    Baseline: {origVal}/5{" "}
                    {changed ? `→ Simulated: ${curVal}/5` : `(${inverse ? "1=Low, 5=High" : "1=Poor, 5=Best"})`}
                  </small>
                </div>

                <div className="sf-rating-controls">
                  {changed && <span className="badge medium">Modified</span>}
                  <div className="sf-seg" role="group" aria-label={label}>
                    {[1, 2, 3, 4, 5].map((n) => (
                      <button
                        key={n}
                        type="button"
                        className={`sf-seg-btn ${curVal === n ? "active" : ""}`}
                        onClick={() => setDraft({ ...simulatedValues, [key]: n })}
                      >
                        {n}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {sim && comp && (
        <>
          <div className="card">
            <div className="between m3-head">
              <div>
                <div className="m3-title-line">
                  <h2>Simulation Results</h2>
                  <span className={`badge ${deltaTone}`}>{sim.assessment}</span>
                </div>
                <p className="muted small" style={{ margin: 0 }}>
                  Original assessment in database remains unchanged.
                </p>
              </div>
            </div>

            <div className="m4-compare-cards">
              <div className="metric">
                <span>Original Overall Risk</span>
                <b className={`level ${riskClass(comp.original_risk_level)} m3-num`}>
                  {comp.original_risk_score}
                </b>
                <small className="muted">{comp.original_risk_level} Risk</small>
              </div>

              <div className="metric">
                <span>Simulated Overall Risk</span>
                <b className={`level ${riskClass(comp.simulated_risk_level)} m3-num`}>
                  {comp.simulated_risk_score}
                </b>
                <small className="muted">{comp.simulated_risk_level} Risk</small>
              </div>

              <div className="metric">
                <span>Net Score Change</span>
                <b className={`level ${deltaTone} m3-num`}>
                  {delta > 0 ? `+${delta}` : delta}
                </b>
                <small className="muted">
                  {comp.risk_improvement > 0
                    ? `${comp.risk_improvement} pts risk reduction`
                    : comp.risk_improvement < 0
                    ? `${Math.abs(comp.risk_improvement)} pts risk increase`
                    : "No net change"}
                </small>
              </div>

              <div className="metric">
                <span>ML Risk Prediction Shift</span>
                <b style={{ fontSize: 16 }}>
                  {origMl?.predicted_risk_level || "-"} →{" "}
                  <span className={`level ${riskClass(simMl?.predicted_risk_level)}`}>
                    {simMl?.predicted_risk_level || "-"}
                  </span>
                </b>
                <small className="muted">
                  Confidence: {origMl?.model_confidence ?? "-"}% →{" "}
                  {simMl?.model_confidence ?? "-"}%
                </small>
              </div>
            </div>

            {chartData.length > 0 && (
              <div className="m4-chart-card" style={{ marginTop: 16 }}>
                <b style={{ marginBottom: 8 }}>Category Risk Comparison</b>
                <div className="m3-chart-wrap" style={{ margin: 0 }}>
                  <ResponsiveContainer width="100%" height={220}>
                    <BarChart
                      data={chartData}
                      margin={{ top: 8, right: 12, left: -12, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="category" axisLine={false} tickLine={false} />
                      <YAxis domain={[0, 100]} axisLine={false} tickLine={false} />
                      <Tooltip cursor={{ fill: "rgba(67, 56, 202, 0.06)" }} />
                      <Legend />
                      <Bar dataKey="Original" fill="#cbd5e1" maxBarSize={32} radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Simulated" fill="#4338ca" maxBarSize={32} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            <div className="m3-table" style={{ marginTop: 14 }}>
              <div className="m3-row m3-row-head m4-delta-cols">
                <span>Risk Category</span>
                <span>Original Score</span>
                <span>Simulated Score</span>
                <span>Change (Δ)</span>
              </div>

              {Object.entries(comp.category_comparison || {}).map(([cat, vals]) => {
                const c = vals.change ?? 0;
                const cCls = c < 0 ? "low" : c > 0 ? "high" : "";
                return (
                  <div className="m3-row m4-delta-cols" key={cat}>
                    <b>{pretty(cat)}</b>
                    <span>{vals.original_score}</span>
                    <b>{vals.simulated_score}</b>
                    <span>
                      <span className={`badge ${cCls}`}>
                        {c > 0 ? `+${c}` : c}
                      </span>
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
