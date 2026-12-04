import { useState } from "react";

const prioClass = (p) => {
  const v = String(p || "").toLowerCase();
  if (v === "critical" || v === "high") return "high";
  if (v === "medium") return "medium";
  if (v === "low") return "low";
  return "";
};

function asList(val) {
  if (Array.isArray(val)) return val.filter(Boolean);
  if (typeof val === "string") {
    try {
      const parsed = JSON.parse(val);
      if (Array.isArray(parsed)) return parsed.filter(Boolean);
    } catch {
      return val.trim() ? [val] : [];
    }
  }
  return [];
}

export default function MitigationsPanel({
  project,
  evaluation,
  data,
  loading,
  busy,
  onGenerate,
  onGoToEvaluation,
}) {
  const [useGemini, setUseGemini] = useState(true);
  const [impactFilter, setImpactFilter] = useState("All");

  if (loading) {
    return (
      <div className="card">
        <h2>Risk Mitigation Plans</h2>
        <p className="muted">Loading saved mitigation plans...</p>
      </div>
    );
  }

  const plans = data?.mitigation_plans || [];
  const hasPlans = plans.length > 0;
  const individualCount = (evaluation?.risk_assessment || []).filter(
    (r) => r.score_type !== "category"
  ).length;
  const missingIndividualRisks = Boolean(evaluation) && individualCount === 0;

  const highImpactCount = plans.filter(
    (p) => String(p.expected_impact || "").toLowerCase() === "high"
  ).length;
  const immediateCount = plans.filter(
    (p) => String(p.suggested_timeline || "").toLowerCase() === "immediate"
  ).length;

  const sourceLabel = data?.generated_by || plans[0]?.generated_by || null;

  const filtered =
    impactFilter === "All"
      ? plans
      : plans.filter(
          (p) =>
            String(p.expected_impact || "").toLowerCase() ===
            impactFilter.toLowerCase()
        );

  return (
    <div className="card">
      <div className="between m3-head">
        <div>
          <div className="m3-title-line">
            <h2>Risk Mitigation Plans</h2>
            {sourceLabel && <span className="badge">{sourceLabel}</span>}
          </div>
          <p className="muted small" style={{ margin: 0 }}>
            Targeted mitigation strategies and timelines for individually identified
            risks in <strong>{project.project_name}</strong>.
          </p>
        </div>

        <div className="m3-inline-controls">
          <label className="check">
            <input
              type="checkbox"
              checked={useGemini}
              onChange={(e) => setUseGemini(e.target.checked)}
              disabled={busy}
            />
            <span>Use Gemini AI</span>
          </label>
          <button
            className="primary m3-gen-btn"
            type="button"
            onClick={() => onGenerate(useGemini)}
            disabled={busy}
          >
            {busy
              ? "Generating..."
              : hasPlans
              ? "Re-generate Mitigation Plans"
              : "Generate Mitigation Plans"}
          </button>
        </div>
      </div>

      {!hasPlans ? (
        <div className="m3-empty">
          {missingIndividualRisks ? (
            <p className="error" style={{ marginTop: 0 }}>
              <strong>{project.project_name}</strong>&apos;s saved Risk Assessment has{" "}
              <strong>0 individually identified risks</strong> (only category scores).
              Open <strong>Risk Assessment</strong>, click{" "}
              <strong>+ Add Identified Risk</strong> (or <strong>+ Add Sample Risk</strong>),
              and click <strong>Run evaluation</strong> first.
            </p>
          ) : (
            <p className="muted">
              {individualCount > 0
                ? `${individualCount} individually identified risk(s) ready. Click Generate Mitigation Plans above.`
                : "No mitigation plans saved yet. Add individually identified risks in the Risk Assessment evaluation first, then generate mitigation plans."}
            </p>
          )}
          {onGoToEvaluation && (
            <button type="button" className="rerun" onClick={onGoToEvaluation}>
              Go to Risk Assessment
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="between m3-summary-bar">
            <div className="m3-stat-pills">
              <span className="m3-stat">
                Plans <b>{plans.length}</b>
              </span>
              <span className="m3-stat">
                High Impact <b className="level high">{highImpactCount}</b>
              </span>
              <span className="m3-stat">
                Immediate <b className="level medium">{immediateCount}</b>
              </span>
            </div>

            <div className="m3-filters" style={{ marginBottom: 0 }}>
              <span className="muted small">Expected impact:</span>
              {["All", "High", "Medium", "Low"].map((lvl) => (
                <button
                  key={lvl}
                  type="button"
                  className={`mini ${impactFilter === lvl ? "m3-pill-active" : ""}`}
                  onClick={() => setImpactFilter(lvl)}
                >
                  {lvl}
                </button>
              ))}
            </div>
          </div>

          {filtered.length === 0 ? (
            <p className="muted small">
              No mitigation plans with {impactFilter.toLowerCase()} expected impact.
            </p>
          ) : (
            <div className="m3-table">
              <div className="m3-row m3-row-head m3-mit-cols">
                <span>Identified Risk</span>
                <span>Mitigation Strategy</span>
                <span>Impact &amp; Timeline</span>
                <span>Action Steps</span>
              </div>

              {filtered.map((plan, idx) => {
                const steps = asList(plan.action_steps);
                const heading =
                  plan.risk_title ||
                  (plan.risk_id != null
                    ? `Identified Risk #${plan.risk_id}`
                    : `Mitigation #${idx + 1}`);

                return (
                  <div
                    className="m3-row m3-mit-cols"
                    key={plan.mitigation_id ?? `mit-${idx}`}
                  >
                    <div className="m3-col-main">
                      <b className="m3-row-title">{heading}</b>
                      {plan.risk_category && (
                        <small className="muted">Category: {plan.risk_category}</small>
                      )}
                      {plan.risk_level && (
                        <div style={{ marginTop: 4 }}>
                          <span className={`badge ${prioClass(plan.risk_level)}`}>
                            Risk: {plan.risk_level}
                            {plan.risk_score != null ? ` (${plan.risk_score})` : ""}
                          </span>
                        </div>
                      )}
                    </div>

                    <div className="m3-col-main">
                      <p className="m3-row-desc" style={{ margin: 0 }}>
                        {plan.mitigation_strategy}
                      </p>
                      {plan.generated_by && (
                        <small className="muted">By: {plan.generated_by}</small>
                      )}
                    </div>

                    <div className="m3-col-tags">
                      {plan.expected_impact && (
                        <span className={`badge ${prioClass(plan.expected_impact)}`}>
                          Impact: {plan.expected_impact}
                        </span>
                      )}
                      {plan.suggested_timeline && (
                        <span className="badge">{plan.suggested_timeline}</span>
                      )}
                    </div>

                    <div className="m3-col-steps">
                      {steps.length > 0 ? (
                        <ol className="m3-row-steps">
                          {steps.map((step, sIdx) => (
                            <li key={sIdx}>{step}</li>
                          ))}
                        </ol>
                      ) : (
                        <span className="muted small">—</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
