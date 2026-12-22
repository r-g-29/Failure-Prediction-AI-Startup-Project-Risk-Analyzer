import { useState } from "react";
import {
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

const riskClass = (lvl) => {
  const v = String(lvl || "").toLowerCase();
  if (v.includes("high") || v.includes("critical") || v.includes("immediate")) return "high";
  if (v.includes("medium") || v.includes("action")) return "medium";
  if (v.includes("low") || v.includes("no significant")) return "low";
  return "";
};

const pretty = (k) =>
  String(k || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

function formatTime(value) {
  if (!value) return "";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleString();
}

const PROB_COLORS = {
  Low: "#16a34a",
  Medium: "#f59e0b",
  High: "#dc2626",
};

export default function PredictionsWarningsPanel({
  project,
  assessmentInputs,
  latestPrediction,
  predictionHistory,
  earlyWarning,
  warningHistory,
  loading,
  predBusy,
  warnBusy,
  onRunPrediction,
  onRunWarnings,
  onGoToEvaluation,
}) {
  const [severityFilter, setSeverityFilter] = useState("All");
  const [selectedWarning, setSelectedWarning] = useState(null);

  if (loading) {
    return (
      <div className="card">
        <h2>ML Failure Prediction &amp; Early Warnings</h2>
        <p className="muted">Loading saved predictions and early warnings...</p>
      </div>
    );
  }

  const predList = predictionHistory?.prediction_history || [];
  const activePred = latestPrediction
    ? {
        ...latestPrediction.prediction,
        prediction_id: latestPrediction.prediction_id,
        predicted_at: latestPrediction.predicted_at,
        assessment_inputs: latestPrediction.assessment_inputs,
        uses_current_ratings: true,
      }
    : predList[0] || null;

  const probData = activePred?.class_probabilities
    ? ["Low", "Medium", "High"]
        .filter((k) => activePred.class_probabilities[k] !== undefined)
        .map((k) => ({
          level: k,
          probability: Number(activePred.class_probabilities[k] ?? 0),
        }))
    : [];

  const activeWarningRecord = selectedWarning || earlyWarning;
  const warningReport = activeWarningRecord?.early_warning_report || null;
  const warnings = warningReport?.warnings || [];
  const warnSummary = warningReport?.warning_summary || {};
  const warnHistoryList = warningHistory?.warning_history || [];

  const filteredWarnings =
    severityFilter === "All"
      ? warnings
      : warnings.filter(
          (w) => String(w.severity || "").toLowerCase() === severityFilter.toLowerCase()
        );

  const missingInputs = !assessmentInputs;

  return (
    <div className="stack">
      {/* ==================== ML FAILURE PREDICTION ==================== */}
      <div className="card">
        <div className="between m3-head">
          <div>
            <div className="m3-title-line">
              <h2>ML Failure Risk Prediction</h2>
              {activePred?.model_type && (
                <span className="badge">{activePred.model_type}</span>
              )}
              {activePred && activePred.uses_current_ratings === false && (
                <span className="badge medium">Outdated Ratings</span>
              )}
            </div>
            <p className="muted small" style={{ margin: 0 }}>
              Random Forest risk classification for{" "}
              <strong>{project.project_name}</strong> based on saved assessment ratings.
            </p>
          </div>

          <div className="m3-inline-controls">
            <button
              className="primary m3-gen-btn"
              type="button"
              onClick={onRunPrediction}
              disabled={predBusy || missingInputs}
            >
              {predBusy
                ? "Predicting..."
                : activePred
                ? "Re-run ML Prediction"
                : "Run ML Prediction"}
            </button>
          </div>
        </div>

        {missingInputs ? (
          <div className="m3-empty">
            <p className="muted">
              No saved Risk Assessment ratings found for{" "}
              <strong>{project.project_name}</strong>. Complete a Risk Assessment first
              to run the Random Forest model.
            </p>
            {onGoToEvaluation && (
              <button type="button" className="rerun" onClick={onGoToEvaluation}>
                Go to Risk Assessment
              </button>
            )}
          </div>
        ) : !activePred ? (
          <div className="m3-empty">
            <p className="muted">
              Assessment ratings are ready. Click <strong>Run ML Prediction</strong> to
              generate a Random Forest risk classification.
            </p>
          </div>
        ) : (
          <>
            <div className="m4-pred-grid">
              <div className="score-box" style={{ marginBottom: 0 }}>
                <span className="muted">Predicted Risk Level</span>
                <div
                  className={`big-score m4-pred-level ${riskClass(
                    activePred.predicted_risk_level
                  )}`}
                >
                  {String(activePred.predicted_risk_level || "-").toUpperCase()}
                </div>
                <b className={`level ${riskClass(activePred.predicted_risk_level)}`}>
                  {activePred.model_confidence ?? "-"}% Model Confidence
                </b>
                {activePred.predicted_at && (
                  <small className="muted" style={{ marginTop: 4 }}>
                    {formatTime(activePred.predicted_at)}
                  </small>
                )}
              </div>

              <div className="m4-chart-card">
                <div className="between" style={{ marginBottom: 6 }}>
                  <b>Class Probability Distribution</b>
                  {activePred.label_source && (
                    <span className="badge">{pretty(activePred.label_source)}</span>
                  )}
                </div>
                {probData.length > 0 && (
                  <ResponsiveContainer width="100%" height={150}>
                    <BarChart data={probData} layout="vertical" margin={{ left: 10, right: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" domain={[0, 100]} unit="%" axisLine={false} tickLine={false} />
                      <YAxis type="category" dataKey="level" width={64} axisLine={false} tickLine={false} />
                      <Tooltip cursor={{ fill: "rgba(67, 56, 202, 0.06)" }} formatter={(v) => [`${v}%`, "Probability"]} />
                      <Bar dataKey="probability" barSize={22} radius={[0, 6, 6, 0]}>
                        {probData.map((entry) => (
                          <Cell
                            key={entry.level}
                            fill={PROB_COLORS[entry.level] || "#4338ca"}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                )}
                <p className="muted" style={{ fontSize: 11.5, margin: "6px 0 0" }}>
                  {activePred.interpretation ||
                    "Demonstration prediction trained on synthetic rule-generated labels, not a real-world failure probability."}
                </p>
              </div>
            </div>

            {activePred.assessment_inputs && (
              <div className="m4-inputs-strip">
                <span className="m3-sublabel">Input Ratings Used:</span>
                <div className="m3-stat-pills">
                  {Object.entries(activePred.assessment_inputs).map(([k, v]) => (
                    <span className="m3-stat" key={k}>
                      {pretty(k)} <b>{v}/5</b>
                    </span>
                  ))}
                </div>
              </div>
            )}

            {predList.length > 0 && (
              <details className="raw" style={{ marginTop: 14 }}>
                <summary>Prediction History ({predList.length})</summary>
                <div className="m3-table" style={{ marginTop: 8 }}>
                  <div className="m3-row m3-row-head m4-pred-hist-cols">
                    <span>Prediction</span>
                    <span>Predicted Level</span>
                    <span>Confidence</span>
                    <span>Probabilities (L / M / H)</span>
                    <span>Status</span>
                  </div>
                  {predList.map((item) => {
                    const p = item.class_probabilities || {};
                    return (
                      <div
                        className="m3-row m4-pred-hist-cols"
                        key={item.prediction_id}
                      >
                        <div>
                          <b>#{item.prediction_id}</b>
                          <div className="muted small">
                            {formatTime(item.predicted_at)}
                          </div>
                        </div>
                        <div>
                          <span
                            className={`badge ${riskClass(item.predicted_risk_level)}`}
                          >
                            {item.predicted_risk_level}
                          </span>
                        </div>
                        <div>
                          <b>{item.model_confidence ?? "-"}%</b>
                        </div>
                        <div className="muted small">
                          {p.Low ?? "-"}% / {p.Medium ?? "-"}% / {p.High ?? "-"}%
                        </div>
                        <div>
                          <span
                            className={`badge ${
                              item.uses_current_ratings ? "low" : "medium"
                            }`}
                          >
                            {item.uses_current_ratings ? "Current" : "Outdated"}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </details>
            )}
          </>
        )}
      </div>

      {/* ==================== EARLY WARNING SYSTEM ==================== */}
      <div className="card">
        <div className="between m3-head">
          <div>
            <div className="m3-title-line">
              <h2>Early Warning System</h2>
              {warningReport?.overall_status && (
                <span className={`badge ${riskClass(warningReport.overall_status)}`}>
                  {warningReport.overall_status}
                </span>
              )}
              {activeWarningRecord &&
                activeWarningRecord.uses_current_ratings === false && (
                  <span className="badge medium">Outdated Ratings</span>
                )}
            </div>
            <p className="muted small" style={{ margin: 0 }}>
              Hybrid early warning monitor combining rule-based thresholds, identified
              project risks, and Random Forest signals.
            </p>
          </div>

          <div className="m3-inline-controls">
            {selectedWarning && (
              <button
                type="button"
                className="mini"
                onClick={() => setSelectedWarning(null)}
              >
                Back to Latest
              </button>
            )}
            <button
              className="primary m3-gen-btn"
              type="button"
              onClick={() => {
                setSelectedWarning(null);
                onRunWarnings();
              }}
              disabled={warnBusy || missingInputs}
            >
              {warnBusy
                ? "Scanning..."
                : warningReport
                ? "Re-run Early Warnings"
                : "Run Early Warning Check"}
            </button>
          </div>
        </div>

        {missingInputs ? (
          <div className="m3-empty">
            <p className="muted">
              Complete a Risk Assessment first to enable Early Warning monitoring.
            </p>
          </div>
        ) : !warningReport ? (
          <div className="m3-empty">
            <p className="muted">
              No early warning report saved yet for{" "}
              <strong>{project.project_name}</strong>. Click{" "}
              <strong>Run Early Warning Check</strong> to scan for risks.
            </p>
          </div>
        ) : (
          <>
            <div className="between m3-summary-bar">
              <div className="m3-stat-pills">
                <span className="m3-stat">
                  Total <b>{warningReport.total_warnings ?? warnings.length}</b>
                </span>
                <span className="m3-stat">
                  High <b className="level high">{warnSummary.high ?? 0}</b>
                </span>
                <span className="m3-stat">
                  Medium <b className="level medium">{warnSummary.medium ?? 0}</b>
                </span>
                <span className="m3-stat">
                  Low <b className="level low">{warnSummary.low ?? 0}</b>
                </span>
              </div>

              <div className="m3-filters" style={{ marginBottom: 0 }}>
                <span className="muted small">Severity:</span>
                {["All", "High", "Medium", "Low"].map((sev) => (
                  <button
                    key={sev}
                    type="button"
                    className={`mini ${severityFilter === sev ? "m3-pill-active" : ""}`}
                    onClick={() => setSeverityFilter(sev)}
                  >
                    {sev}
                  </button>
                ))}
              </div>
            </div>

            {filteredWarnings.length === 0 ? (
              <p className="muted small">
                No {severityFilter.toLowerCase()} severity warnings.
              </p>
            ) : (
              <div className="m3-table">
                <div className="m3-row m3-row-head m3-rec-cols">
                  <span>Warning &amp; Description</span>
                  <span>Severity &amp; Score</span>
                  <span>Recommended Actions</span>
                </div>

                {filteredWarnings.map((w, idx) => (
                  <div className="m3-row m3-rec-cols" key={`warn-${idx}`}>
                    <div className="m3-col-main">
                      <b className="m3-row-title">{w.title}</b>
                      <small className="muted">
                        {pretty(w.warning_type)} · {pretty(w.category)}
                      </small>
                      {w.description && (
                        <p className="m3-row-desc">{w.description}</p>
                      )}
                    </div>

                    <div className="m3-col-tags">
                      <span className={`badge ${riskClass(w.severity)}`}>
                        {w.severity}
                      </span>
                      {w.risk_score != null && (
                        <span className="badge">Score: {w.risk_score}</span>
                      )}
                    </div>

                    <div className="m3-col-steps">
                      {Array.isArray(w.recommended_actions) &&
                      w.recommended_actions.length > 0 ? (
                        <ol className="m3-row-steps">
                          {w.recommended_actions.map((act, aIdx) => (
                            <li key={aIdx}>{act}</li>
                          ))}
                        </ol>
                      ) : (
                        <span className="muted small">—</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {warnHistoryList.length > 1 && (
              <details className="raw" style={{ marginTop: 14 }}>
                <summary>Early Warning History ({warnHistoryList.length})</summary>
                <div className="m3-table" style={{ marginTop: 8 }}>
                  <div className="m3-row m3-row-head m4-warn-hist-cols">
                    <span>Assessment</span>
                    <span>Overall Status</span>
                    <span>Warnings (H / M / L)</span>
                    <span>Action</span>
                  </div>
                  {warnHistoryList.map((item) => {
                    const rep = item.warning_report || {};
                    const sum = rep.warning_summary || {};
                    return (
                      <div
                        className="m3-row m4-warn-hist-cols"
                        key={item.warning_id}
                      >
                        <div>
                          <b>Warning #{item.warning_id}</b>
                          <div className="muted small">
                            {formatTime(item.generated_at)}
                          </div>
                        </div>
                        <div>
                          <span className={`badge ${riskClass(rep.overall_status)}`}>
                            {rep.overall_status || "-"}
                          </span>
                        </div>
                        <div className="muted small">
                          {sum.high ?? 0} / {sum.medium ?? 0} / {sum.low ?? 0}
                        </div>
                        <div>
                          <button
                            type="button"
                            className="mini"
                            onClick={() => setSelectedWarning(item)}
                          >
                            View
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </details>
            )}
          </>
        )}
      </div>
    </div>
  );
}
