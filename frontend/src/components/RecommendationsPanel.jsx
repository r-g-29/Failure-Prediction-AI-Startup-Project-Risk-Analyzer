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

export default function RecommendationsPanel({
  project,
  data,
  loading,
  busy,
  onGenerate,
  onGoToEvaluation,
}) {
  const [useGemini, setUseGemini] = useState(true);
  const [priorityFilter, setPriorityFilter] = useState("All");

  if (loading) {
    return (
      <div className="card">
        <h2>Strategic Recommendations</h2>
        <p className="muted">Loading saved recommendations...</p>
      </div>
    );
  }

  const items = data?.recommendations || [];
  const hasItems = items.length > 0;

  const highCount =
    data?.high_priority ??
    items.filter((r) => String(r.priority || "").toLowerCase() === "high").length;
  const mediumCount =
    data?.medium_priority ??
    items.filter((r) => String(r.priority || "").toLowerCase() === "medium").length;
  const lowCount =
    data?.low_priority ??
    items.filter((r) => String(r.priority || "").toLowerCase() === "low").length;

  const sourceLabel = data?.generated_by || items[0]?.generated_by || null;

  const filtered =
    priorityFilter === "All"
      ? items
      : items.filter(
          (r) => String(r.priority || "").toLowerCase() === priorityFilter.toLowerCase()
        );

  return (
    <div className="card">
      <div className="between m3-head">
        <div>
          <div className="m3-title-line">
            <h2>Strategic Recommendations</h2>
            {sourceLabel && <span className="badge">{sourceLabel}</span>}
          </div>
          <p className="muted small" style={{ margin: 0 }}>
            Actionable recommendations synthesized from{" "}
            <strong>{project.project_name}</strong>&apos;s risk, SWOT, and feasibility
            assessments.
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
              : hasItems
              ? "Re-generate Recommendations"
              : "Generate Recommendations"}
          </button>
        </div>
      </div>

      {!hasItems ? (
        <div className="m3-empty">
          <p className="muted">
            No recommendations generated yet for{" "}
            <strong>{project.project_name}</strong>. Complete at least one Risk,
            SWOT, or Feasibility assessment first, then generate recommendations.
          </p>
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
                Total <b>{items.length}</b>
              </span>
              <span className="m3-stat">
                High <b className="level high">{highCount}</b>
              </span>
              <span className="m3-stat">
                Medium <b className="level medium">{mediumCount}</b>
              </span>
              <span className="m3-stat">
                Low <b className="level low">{lowCount}</b>
              </span>
            </div>

            <div className="m3-filters" style={{ marginBottom: 0 }}>
              <span className="muted small">Priority:</span>
              {["All", "High", "Medium", "Low"].map((level) => (
                <button
                  key={level}
                  type="button"
                  className={`mini ${priorityFilter === level ? "m3-pill-active" : ""}`}
                  onClick={() => setPriorityFilter(level)}
                >
                  {level}
                </button>
              ))}
            </div>
          </div>

          {filtered.length === 0 ? (
            <p className="muted small">
              No {priorityFilter.toLowerCase()} priority recommendations.
            </p>
          ) : (
            <div className="m3-table">
              <div className="m3-row m3-row-head m3-rec-cols">
                <span>Recommendation</span>
                <span>Type &amp; Priority</span>
                <span>Action Steps</span>
              </div>

              {filtered.map((rec, idx) => {
                const steps = asList(rec.action_steps);
                return (
                  <div
                    className="m3-row m3-rec-cols"
                    key={rec.recommendation_id ?? `rec-${idx}`}
                  >
                    <div className="m3-col-main">
                      <b className="m3-row-title">{rec.title}</b>
                      {rec.source_category && (
                        <small className="muted">Source: {rec.source_category}</small>
                      )}
                      {rec.description && (
                        <p className="m3-row-desc">{rec.description}</p>
                      )}
                    </div>

                    <div className="m3-col-tags">
                      <span className={`badge ${prioClass(rec.priority)}`}>
                        {rec.priority || "Medium"}
                      </span>
                      {rec.recommendation_type && (
                        <span className="badge">{rec.recommendation_type}</span>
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
