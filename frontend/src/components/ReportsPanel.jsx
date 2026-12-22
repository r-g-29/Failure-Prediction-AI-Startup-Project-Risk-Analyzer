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

const isAvail = (section) => section && section.available !== false;

export default function ReportsPanel({
  project,
  reports,
  activeReport,
  loading,
  viewLoading = false,
  busy,
  pdfBusyId,
  onGenerate,
  onSelectReport,
  onDownloadPdf,
}) {
  if (loading) {
    return (
      <div className="card">
        <h2>Comprehensive Assessment Reports</h2>
        <p className="muted">Loading saved reports...</p>
      </div>
    );
  }

  const list = reports || [];
  const doc = activeReport?.report || null;
  const meta = doc?.metadata || {};
  const staleWarnings = Array.isArray(meta.stale_data_warnings)
    ? meta.stale_data_warnings
    : [];
  const unavailable = Array.isArray(meta.unavailable_sections)
    ? meta.unavailable_sections
    : [];

  return (
    <div className="stack">
      <div className="card">
        <div className="between m3-head">
          <div>
            <h2>Comprehensive Assessment Reports</h2>
            <p className="muted small" style={{ margin: 0 }}>
              Compile all saved analysis for <strong>{project.project_name}</strong> into
              a versioned executive report and export as PDF.
            </p>
          </div>

          <div className="m3-inline-controls">
            <button
              className="primary m3-gen-btn"
              type="button"
              onClick={onGenerate}
              disabled={busy}
            >
              {busy ? "Generating Report..." : "Generate New Report"}
            </button>
          </div>
        </div>

        {list.length === 0 ? (
          <div className="m3-empty">
            <p className="muted">
              No assessment reports generated yet for{" "}
              <strong>{project.project_name}</strong>. Click{" "}
              <strong>Generate New Report</strong> above to compile your project
              analysis and unlock PDF export.
            </p>
          </div>
        ) : (
          <div className="m3-table">
            <div className="m3-row m3-row-head m4-rep-cols">
              <span>Report</span>
              <span>Generated At</span>
              <span>Coverage</span>
              <span>Actions</span>
            </div>

            {list.map((r) => {
              const missing = Array.isArray(r.unavailable_sections)
                ? r.unavailable_sections
                : [];
              const isSelected = activeReport?.report_id === r.report_id;
              return (
                <div
                  className={`m3-row m4-rep-cols ${isSelected ? "m4-row-selected" : ""}`}
                  key={r.report_id}
                >
                  <div>
                    <b>Report #{r.report_id}</b>
                  </div>
                  <div className="muted small">{formatTime(r.generated_at)}</div>
                  <div>
                    {missing.length === 0 ? (
                      <span className="badge low">Complete (All Sections)</span>
                    ) : (
                      <span className="badge medium">
                        {10 - missing.length}/10 sections
                      </span>
                    )}
                  </div>
                  <div className="row-actions">
                    <button
                      type="button"
                      className={`mini ${isSelected ? "m3-pill-active" : ""}`}
                      onClick={() => onSelectReport(r.report_id)}
                    >
                      {isSelected ? "Viewing" : "View Report"}
                    </button>
                    <button
                      type="button"
                      className="mini sf-btn-accent"
                      disabled={pdfBusyId === r.report_id}
                      onClick={() => onDownloadPdf(r.report_id)}
                    >
                      {pdfBusyId === r.report_id ? "Downloading..." : "Download PDF"}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {viewLoading ? (
        <div className="card">
          <p className="muted" style={{ margin: 0 }}>Loading report details...</p>
        </div>
      ) : doc && (
        <div className="card">
          <div className="between m3-head">
            <div>
              <div className="m3-title-line">
                <h2>Report #{activeReport.report_id}</h2>
                {meta.report_version && (
                  <span className="badge">v{meta.report_version}</span>
                )}
              </div>
              <p className="muted small" style={{ margin: 0 }}>
                Generated {formatTime(activeReport.generated_at || meta.generated_at)}
                {meta.assessment_date
                  ? ` · Assessment date: ${formatTime(meta.assessment_date)}`
                  : ""}
              </p>
            </div>

            <button
              type="button"
              className="primary m3-gen-btn"
              disabled={pdfBusyId === activeReport.report_id}
              onClick={() => onDownloadPdf(activeReport.report_id)}
            >
              {pdfBusyId === activeReport.report_id
                ? "Downloading PDF..."
                : "Download PDF"}
            </button>
          </div>

          {staleWarnings.length > 0 && (
            <div className="m4-warn-box">
              <b>Stale Data Warnings</b>
              <ul className="m3-steps">
                {staleWarnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            </div>
          )}

          {unavailable.length > 0 && (
            <div className="m4-inputs-strip" style={{ marginBottom: 14 }}>
              <span className="muted small">Sections not yet generated:</span>
              <div className="m3-stat-pills">
                {unavailable.map((sec) => (
                  <span className="badge" key={sec}>
                    {pretty(sec)}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="m4-report-grid">
            {/* Risk Assessment */}
            {isAvail(doc.risk_assessment) && (
              <div className="m3-item">
                <div className="between">
                  <b>Risk Assessment</b>
                  <span
                    className={`badge ${riskClass(doc.risk_assessment.risk_level)}`}
                  >
                    {doc.risk_assessment.risk_level || "-"} ·{" "}
                    {doc.risk_assessment.overall_risk_score ?? "-"}
                  </span>
                </div>
                <p className="muted small" style={{ margin: "6px 0" }}>
                  Success Potential Indicator:{" "}
                  <b>{doc.risk_assessment.success_potential_indicator ?? "-"}%</b>
                </p>
                {doc.risk_assessment.category_scores && (
                  <div className="m3-stat-pills">
                    {Object.entries(doc.risk_assessment.category_scores).map(
                      ([k, v]) => (
                        <span className="m3-stat" key={k}>
                          {pretty(k)} <b>{v}</b>
                        </span>
                      )
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Feasibility */}
            {isAvail(doc.feasibility_assessment) && (
              <div className="m3-item">
                <div className="between">
                  <b>TELOS Feasibility</b>
                  <span className="badge">
                    {doc.feasibility_assessment.overall_feasibility_score ??
                      doc.feasibility_assessment.feasibility_score ??
                      "-"}
                    %
                  </span>
                </div>
                <p className="muted small" style={{ margin: "6px 0 0" }}>
                  Level:{" "}
                  <b>{doc.feasibility_assessment.feasibility_level || "-"}</b>
                </p>
              </div>
            )}

            {/* ML Prediction */}
            {isAvail(doc.ml_prediction) && (
              <div className="m3-item">
                <div className="between">
                  <b>ML Failure Prediction</b>
                  <span
                    className={`badge ${riskClass(
                      doc.ml_prediction.predicted_risk_level
                    )}`}
                  >
                    {doc.ml_prediction.predicted_risk_level} (
                    {doc.ml_prediction.model_confidence}%)
                  </span>
                </div>
                <p className="muted small" style={{ margin: "6px 0 0" }}>
                  Model: {doc.ml_prediction.model_type} ·{" "}
                  {doc.ml_prediction.caveat}
                </p>
              </div>
            )}

            {/* Early Warning */}
            {isAvail(doc.early_warning) && (
              <div className="m3-item">
                <div className="between">
                  <b>Early Warning Status</b>
                  <span
                    className={`badge ${riskClass(
                      doc.early_warning.warning_report?.overall_status
                    )}`}
                  >
                    {doc.early_warning.warning_report?.overall_status || "-"}
                  </span>
                </div>
                <p className="muted small" style={{ margin: "6px 0 0" }}>
                  Total Warnings:{" "}
                  <b>{doc.early_warning.warning_report?.total_warnings ?? 0}</b>
                </p>
              </div>
            )}

            {/* Market Intelligence */}
            {isAvail(doc.market_intelligence) && (
              <div className="m3-item">
                <div className="between">
                  <b>Market Intelligence</b>
                  <span className="badge">
                    TAM: {doc.market_intelligence.tam || "-"}
                  </span>
                </div>
                <p className="muted small" style={{ margin: "6px 0 0" }}>
                  SAM: <b>{doc.market_intelligence.sam || "-"}</b> · SOM:{" "}
                  <b>{doc.market_intelligence.som || "-"}</b> · Competitors:{" "}
                  <b>
                    {Array.isArray(doc.market_intelligence.competitors)
                      ? doc.market_intelligence.competitors.length
                      : 0}
                  </b>
                </p>
              </div>
            )}

            {/* Strategy & Roadmap Counts */}
            <div className="m3-item">
              <b>Strategy &amp; Execution Summary</b>
              <div className="m3-stat-pills" style={{ marginTop: 8 }}>
                <span className="m3-stat">
                  Identified Risks{" "}
                  <b>
                    {Array.isArray(doc.identified_risks)
                      ? doc.identified_risks.length
                      : 0}
                  </b>
                </span>
                <span className="m3-stat">
                  Recommendations{" "}
                  <b>
                    {Array.isArray(doc.recommendations)
                      ? doc.recommendations.length
                      : 0}
                  </b>
                </span>
                <span className="m3-stat">
                  Mitigations{" "}
                  <b>
                    {Array.isArray(doc.mitigation_strategies)
                      ? doc.mitigation_strategies.length
                      : 0}
                  </b>
                </span>
                <span className="m3-stat">
                  Roadmap Tasks{" "}
                  <b>
                    {isAvail(doc.execution_roadmap)
                      ? doc.execution_roadmap.total_tasks ?? 0
                      : 0}
                  </b>
                </span>
              </div>
            </div>
          </div>

          <details className="raw" style={{ marginTop: 14 }}>
            <summary>View full report JSON</summary>
            <pre>{JSON.stringify(doc, null, 2)}</pre>
          </details>
        </div>
      )}
    </div>
  );
}
