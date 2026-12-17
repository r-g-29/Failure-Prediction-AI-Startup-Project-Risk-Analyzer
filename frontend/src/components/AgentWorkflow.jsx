import { useState } from "react";

const prioClass = (p) => {
  const v = String(p || "").toLowerCase();
  if (v === "critical" || v === "high") return "high";
  if (v === "medium") return "medium";
  if (v === "low") return "low";
  return "";
};

const riskTone = (s) => (s >= 65 ? "high" : s >= 35 ? "medium" : "low");
const goodTone = (v) => (v >= 60 ? "low" : v >= 40 ? "medium" : "high");
const num = (v) =>
  v === null || v === undefined || v === "" || Number.isNaN(Number(v))
    ? null
    : Number(v);
const round = (v) => (v === null ? "-" : Number.isInteger(v) ? v : v.toFixed(1));

const WORKFLOW_NODES = [
  "Data Ingestion",
  "Risk Analysis",
  "Strategic Reasoning",
  "Validation",
  "Report Generation",
];

export default function AgentWorkflow({
  project,
  report,
  busy,
  onRun,
  onNavigate,
}) {
  const [useGemini, setUseGemini] = useState(true);

  const summary = report?.summary || {};
  const overall = num(summary.overall_risk_score);
  const success = num(summary.success_potential_indicator);
  const feas = num(summary.feasibility_score);

  const validation = report?.validation;
  const steps = report?.steps || [];
  const keyRisks = report?.key_risks || [];

  return (
    <div className="stack">
      <div className="card">
        <div className="between m3-head">
          <div>
            <h2>LangGraph AI Agent</h2>
            <p className="muted small">
              Runs the end-to-end autonomous pipeline for{" "}
              <strong>{project.project_name}</strong>: ingests saved assessments,
              identifies key risks, generates recommendations &amp; mitigation plans,
              validates coverage (with automatic retry), and builds &amp; saves the
              execution roadmap.
            </p>
          </div>
          {report?.recommendation_source && (
            <span className="badge">{report.recommendation_source}</span>
          )}
        </div>

        <div className="m3-pipeline">
          {WORKFLOW_NODES.map((node, i) => {
            const matched = steps.filter((s) => s.step === node);
            const done = matched.length > 0;
            return (
              <div
                key={node}
                className={`m3-node ${done ? "done" : ""}`}
              >
                <span className="m3-node-num">{i + 1}</span>
                <span>{node}</span>
              </div>
            );
          })}
        </div>

        <div className="m3-toolbar">
          <label className="check">
            <input
              type="checkbox"
              checked={useGemini}
              onChange={(e) => setUseGemini(e.target.checked)}
              disabled={busy}
            />
            <span>Use Gemini AI on initial reasoning pass</span>
          </label>
          <div className="btn-row m3-actions">
            <button
              className="primary"
              type="button"
              onClick={() => onRun(useGemini)}
              disabled={busy}
            >
              {busy
                ? "Running AI Agent..."
                : report
                ? "Re-run AI Agent Analysis"
                : "Run AI Agent Analysis"}
            </button>
          </div>
        </div>
      </div>

      {report && (
        <>
          {validation && (
            <div
              className={`card m3-validation ${
                validation.passed ? "passed" : "warn"
              }`}
            >
              <div className="between">
                <div>
                  <b>
                    {validation.passed
                      ? "Validation Passed"
                      : "Validation Completed With Gaps"}
                  </b>
                  <p className="muted small">
                    Completed in {validation.attempts}{" "}
                    {validation.attempts === 1 ? "attempt" : "attempts"}. All
                    generated recommendations, mitigations, and roadmap tasks have
                    been saved.
                  </p>
                </div>
                <span
                  className={`badge ${validation.passed ? "low" : "medium"}`}
                >
                  {validation.passed ? "Verified" : `${validation.gaps?.length || 0} gaps`}
                </span>
              </div>
              {Array.isArray(validation.gaps) && validation.gaps.length > 0 && (
                <ul className="m3-steps">
                  {validation.gaps.map((g, i) => (
                    <li key={i}>{g}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <div className="m3-agent-grid">
            {/* Executive Summary */}
            <div className="card m3-agent-summary">
              <div className="m3-summary-section">
                <h2>Assessment Summary</h2>
                <div className="metrics m3-summary-metrics">
                  <div className="metric">
                    <span>Overall Risk</span>
                    <b className={overall !== null ? `level ${riskTone(overall)} m3-num` : ""}>
                      {round(overall)}
                    </b>
                    <div className="bar">
                      <div
                        className={`bar-fill ${overall !== null ? riskTone(overall) : ""}`}
                        style={{ width: `${Math.max(0, Math.min(100, overall ?? 0))}%` }}
                      />
                    </div>
                    <small className="muted">
                      {summary.risk_level ? `${summary.risk_level} Risk` : "Risk Score"}
                    </small>
                  </div>
                  <div className="metric">
                    <span>Success Potential</span>
                    <b className={success !== null ? `level ${goodTone(success)} m3-num` : ""}>
                      {success !== null ? `${round(success)}%` : "-"}
                    </b>
                    <div className="bar">
                      <div
                        className={`bar-fill ${success !== null ? goodTone(success) : ""}`}
                        style={{ width: `${Math.max(0, Math.min(100, success ?? 0))}%` }}
                      />
                    </div>
                    <small className="muted">Potential Indicator</small>
                  </div>
                  <div className="metric">
                    <span>Feasibility</span>
                    <b className={feas !== null ? `level ${goodTone(feas)} m3-num` : ""}>
                      {feas !== null ? `${round(feas)}%` : "-"}
                    </b>
                    <div className="bar">
                      <div
                        className={`bar-fill ${feas !== null ? goodTone(feas) : ""}`}
                        style={{ width: `${Math.max(0, Math.min(100, feas ?? 0))}%` }}
                      />
                    </div>
                    <small className="muted">
                      {summary.feasibility_level || "TELOS Score"}
                    </small>
                  </div>
                </div>
              </div>

              <div className="m3-summary-section">
                <h3 style={{ marginTop: 0 }}>Generated Outputs</h3>
                <div className="metrics m3-summary-metrics">
                  <div className="metric">
                    <span>Recommendations</span>
                    <b>{(report.recommendations || []).length}</b>
                    <small className="muted">Strategic actions</small>
                  </div>
                  <div className="metric">
                    <span>Mitigation Plans</span>
                    <b>{(report.mitigation_plans || []).length}</b>
                    <small className="muted">Risk responses</small>
                  </div>
                  <div className="metric">
                    <span>Roadmap Tasks</span>
                    <b>{report.roadmap?.total_tasks ?? 0}</b>
                    <small className="muted">Phased tasks</small>
                  </div>
                </div>
              </div>

              {onNavigate && (
                <div className="m3-btn-grid">
                  <button
                    type="button"
                    className="rerun"
                    onClick={() => onNavigate("Strategy & Mitigations")}
                  >
                    View Strategy &amp; Mitigations
                  </button>
                  <button
                    type="button"
                    className="rerun"
                    onClick={() => onNavigate("Execution Roadmap")}
                  >
                    View Execution Roadmap
                  </button>
                </div>
              )}
            </div>

            {/* Agent Execution Trace */}
            <div className="card">
              <h2>Agent Execution Trace</h2>
              {steps.length === 0 ? (
                <p className="muted small">No trace steps reported.</p>
              ) : (
                <div className="m3-trace">
                  {steps.map((s, i) => (
                    <div className="factor" key={i}>
                      <div className="between">
                        <b>
                          {i + 1}. {s.step}
                        </b>
                        <span className="badge low">{s.status || "completed"}</span>
                      </div>
                      <small className="muted">{s.detail}</small>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Key Risks Identified */}
          <div className="card">
            <div className="between">
              <h2>Key Risks Prioritized by Agent</h2>
              <span className="badge">{keyRisks.length} risks</span>
            </div>
            {keyRisks.length === 0 ? (
              <p className="muted small">
                No elevated category or high/critical individual risks were flagged.
              </p>
            ) : (
              <div className="m3-risks-grid">
                {keyRisks.map((r, i) => (
                  <div className="factor" key={i}>
                    <div className="between">
                      <b>{r.name}</b>
                      <span className={`badge ${prioClass(r.priority)}`}>
                        {r.priority}
                        {r.score != null ? ` · ${round(num(r.score))}` : ""}
                      </span>
                    </div>
                    <small className="muted">
                      Type: {r.kind === "individual" ? "Individual Risk" : "Category Score"}
                    </small>
                  </div>
                ))}
              </div>
            )}

            <details className="raw">
              <summary>View raw agent report JSON</summary>
              <pre>{JSON.stringify(report, null, 2)}</pre>
            </details>
          </div>
        </>
      )}
    </div>
  );
}

