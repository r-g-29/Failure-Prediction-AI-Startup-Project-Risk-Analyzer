import {
  LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
} from "recharts";

export default function MarketAnalysis({ project, onReanalyze, busy }) {
  if (!project) {
    return (
      <div className="card">
        <h2>Market Analysis</h2>
        <p className="muted">Submit a project or pick one from the list.</p>
      </div>
    );
  }

 
  const a = project.analysis;
  const m = a?.market ?? a;
  const hasMarket = m && (m.tam || m.sam || m.som || m.summary || m.trends);
  const trends = Array.isArray(m?.trends) ? m.trends : [];
  const xKey = trends[0] && "year" in trends[0] ? "year" : Object.keys(trends[0] || {})[0];
  const yKey = trends[0] && Object.keys(trends[0]).find((k) => k !== xKey);
  const insights = Array.isArray(m?.industry_insights) ? m.industry_insights : [];
  const meta = m?.source_metadata || {};
  const indicators = Array.isArray(meta.external_indicators) ? meta.external_indicators : [];

  const formatIndicatorVal = (v) => {
    const num = Number(v);
    if (Number.isNaN(num)) return String(v ?? "-");
    if (num >= 1_000_000_000) return `${(num / 1_000_000_000).toFixed(2)}B`;
    if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(2)}M`;
    return num.toLocaleString(undefined, { maximumFractionDigits: 2 });
  };

  return (
    <div className="card">
      <h2>Market Analysis</h2>
      <p className="muted">
        <strong>{project.project_name}</strong> · {project.project_type} · {project.target_market}
      </p>
      <p>{project.description}</p>

      {!a ? (
        <button type="button" className="primary" onClick={onReanalyze} disabled={busy}>
          {busy ? "Analyzing..." : "Generate analysis"}
        </button>
      ) : (
        <>
          {hasMarket && (
            <div className="metrics">
              <div className="metric"><span>TAM</span><b>{m.tam ?? "-"}</b>
                <small className="up">{m.growth_rate}</small></div>
              <div className="metric"><span>SAM</span><b>{m.sam ?? "-"}</b></div>
              <div className="metric"><span>SOM</span><b>{m.som ?? "-"}</b></div>
            </div>
          )}

          {trends.length > 0 && yKey && (
            <div className="chart">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey={xKey} />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey={yKey} stroke="#4338ca" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {m?.summary && <p>{m.summary}</p>}

          {insights.length > 0 && (
            <div className="m3-steps-box" style={{ marginTop: 12 }}>
              <span className="m3-sublabel">Industry Insights</span>
              <ul className="m3-steps">
                {insights.map((ins, i) => (
                  <li key={i}>{ins}</li>
                ))}
              </ul>
            </div>
          )}

          {indicators.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <h3>World Bank Market Indicators</h3>
              <div className="m4-ind-grid">
                {indicators.map((ind, i) => (
                  <div className="metric" key={i}>
                    <span>{ind.country} · {ind.year}</span>
                    <b>{formatIndicatorVal(ind.value)}</b>
                    <small className="muted">{ind.indicator}</small>
                  </div>
                ))}
              </div>
            </div>
          )}

          {meta?.disclaimer && (
            <p className="muted" style={{ fontSize: 11.5, marginTop: 10 }}>
              {meta.disclaimer}
            </p>
          )}

          <button type="button" onClick={onReanalyze} disabled={busy}>
            {busy ? "Analyzing..." : "Re-run analysis"}
          </button>
        </>
      )}
    </div>
  );
}