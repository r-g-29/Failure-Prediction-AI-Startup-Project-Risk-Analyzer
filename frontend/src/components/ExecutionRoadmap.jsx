import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

const prioClass = (p) => {
  const v = String(p || "").toLowerCase();
  if (v === "critical" || v === "high") return "high";
  if (v === "medium") return "medium";
  if (v === "low") return "low";
  return "";
};

function formatTime(value) {
  if (!value) return "";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleString();
}

export default function ExecutionRoadmap({
  project,
  roadmap,
  recCount = 0,
  mitCount = 0,
  loading,
  busy,
  onGenerate,
  onGoToStrategy,
}) {
  const [sourceFilter, setSourceFilter] = useState("All");
  const [priorityFilter, setPriorityFilter] = useState("All");

  if (loading) {
    return (
      <div className="card">
        <h2>Execution Roadmap</h2>
        <p className="muted">Loading saved execution roadmap...</p>
      </div>
    );
  }

  const phases = roadmap?.phases || [];
  const hasRoadmap = roadmap && phases.length > 0;
  const hasPrerequisites = recCount > 0 || mitCount > 0;
  const summary = roadmap?.priority_summary || {};

  const chartData = phases.map((ph) => ({
    name: `Phase ${ph.phase_number}`,
    phase: ph.phase_name,
    tasks: (ph.tasks || []).length,
  }));

  return (
    <div className="stack">
      <div className="card">
        <div className="between m3-head">
          <div>
            <h2>Execution Roadmap</h2>
            <p className="muted small">
              Phased execution plan built from <strong>{project.project_name}</strong>
              &apos;s saved recommendations and risk mitigation plans.
            </p>
          </div>
          {roadmap?.generated_by && (
            <span className="badge">{roadmap.generated_by}</span>
          )}
        </div>

        <div className="m3-toolbar">
          <div>
            {roadmap?.generated_at ? (
              <small className="muted">
                Generated: {formatTime(roadmap.generated_at)}
              </small>
            ) : (
              <small className="muted">
                Sources ready: <b>{recCount}</b> recommendations · <b>{mitCount}</b> mitigation plans
              </small>
            )}
          </div>
          <div className="btn-row m3-actions">
            <button
              className="primary"
              type="button"
              onClick={onGenerate}
              disabled={busy || !hasPrerequisites}
              title={!hasPrerequisites ? "Generate recommendations or mitigation plans first" : ""}
            >
              {busy
                ? "Building Roadmap..."
                : hasRoadmap
                ? "Re-generate Roadmap"
                : "Generate Execution Roadmap"}
            </button>
          </div>
        </div>

        {!hasRoadmap ? (
          <div className="m3-empty">
            <p className="muted">
              {hasPrerequisites
                ? `Ready to build a phased roadmap for ${project.project_name} from ${recCount} recommendation(s) and ${mitCount} mitigation plan(s).`
                : `No saved recommendations or mitigation plans found for ${project.project_name}. Generate recommendations or mitigation plans first (or run the AI Agent) before building the roadmap.`}
            </p>
            {onGoToStrategy && (
              <button type="button" className="rerun" onClick={onGoToStrategy}>
                Go to Strategy &amp; Mitigations
              </button>
            )}
          </div>
        ) : (
          <>
            <div className="metrics m3-metrics-4">
              <div className="metric">
                <span>Phases</span>
                <b>{roadmap.total_phases ?? phases.length}</b>
              </div>
              <div className="metric">
                <span>Total Tasks</span>
                <b>{roadmap.total_tasks ?? 0}</b>
              </div>
              <div className="metric">
                <span>Critical / High</span>
                <b className="level high m3-num">
                  {(summary.Critical ?? 0) + (summary.High ?? 0)}
                </b>
              </div>
              <div className="metric">
                <span>Medium / Low</span>
                <b className="level medium m3-num">
                  {(summary.Medium ?? 0) + (summary.Low ?? 0)}
                </b>
              </div>
            </div>

            {chartData.length > 0 && (
              <div className="m3-roadmap-overview">
                <div className="m4-chart-card">
                  <div className="between" style={{ marginBottom: 10 }}>
                    <b>Tasks per Phase</b>
                    <span className="badge">{roadmap.total_tasks ?? 0} total</span>
                  </div>
                  <div className="m3-chart-wrap" style={{ margin: 0 }}>
                    <ResponsiveContainer width="100%" height={200}>
                      <BarChart
                        data={chartData}
                        margin={{ top: 8, right: 12, left: -12, bottom: 0 }}
                        barCategoryGap="28%"
                      >
                        <CartesianGrid strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" axisLine={false} tickLine={false} />
                        <YAxis allowDecimals={false} axisLine={false} tickLine={false} />
                        <Tooltip
                          cursor={{ fill: "rgba(67, 56, 202, 0.06)" }}
                          formatter={(value) => [`${value} tasks`, "Tasks"]}
                          labelFormatter={(label, payload) =>
                            payload?.[0]?.payload?.phase
                              ? `${label}: ${payload[0].payload.phase}`
                              : label
                          }
                        />
                        <Bar
                          dataKey="tasks"
                          fill="#4338ca"
                          barSize={40}
                          radius={[6, 6, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="m4-chart-card">
                  <b style={{ marginBottom: 10 }}>Phase Breakdown</b>
                  <div className="m3-phase-mini-list">
                    {phases.map((ph) => (
                      <div className="m3-phase-mini-row" key={ph.phase_number}>
                        <div style={{ minWidth: 0 }}>
                          <b>
                            Phase {ph.phase_number}: {ph.phase_name}
                          </b>
                          {ph.timeframe && (
                            <div className="muted small" style={{ margin: 0 }}>
                              {ph.timeframe}
                            </div>
                          )}
                        </div>
                        <span className="badge">
                          {(ph.tasks || []).length}{" "}
                          {(ph.tasks || []).length === 1 ? "task" : "tasks"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div className="m3-filters-bar">
              <div className="m3-filters">
                <span className="muted small">Source:</span>
                {["All", "Mitigation", "Recommendation"].map((src) => (
                  <button
                    key={src}
                    type="button"
                    className={`mini ${sourceFilter === src ? "m3-pill-active" : ""}`}
                    onClick={() => setSourceFilter(src)}
                  >
                    {src}
                  </button>
                ))}
              </div>
              <div className="m3-filters">
                <span className="muted small">Priority:</span>
                {["All", "Critical", "High", "Medium", "Low"].map((prio) => (
                  <button
                    key={prio}
                    type="button"
                    className={`mini ${priorityFilter === prio ? "m3-pill-active" : ""}`}
                    onClick={() => setPriorityFilter(prio)}
                  >
                    {prio}
                  </button>
                ))}
              </div>
            </div>
          </>
        )}
      </div>

      {hasRoadmap &&
        phases.map((phase) => {
          const tasks = (phase.tasks || []).filter((t) => {
            const matchSource =
              sourceFilter === "All" ||
              String(t.source_type || "").toLowerCase() ===
                sourceFilter.toLowerCase();
            const matchPrio =
              priorityFilter === "All" ||
              String(t.priority || "").toLowerCase() ===
                priorityFilter.toLowerCase();
            return matchSource && matchPrio;
          });

          return (
            <div className="card m3-phase" key={phase.phase_number}>
              <div className="between m3-phase-head">
                <div>
                  <span className="m3-phase-num">Phase {phase.phase_number}</span>
                  <h3>{phase.phase_name}</h3>
                </div>
                <div className="m3-badges">
                  {phase.timeframe && (
                    <span className="badge">{phase.timeframe}</span>
                  )}
                  <span className="badge">
                    {tasks.length} {tasks.length === 1 ? "task" : "tasks"}
                  </span>
                </div>
              </div>

              {phase.description && (
                <p className="muted small">{phase.description}</p>
              )}

              {tasks.length === 0 ? (
                <p className="muted small">No tasks match the current filter.</p>
              ) : (
                <div className="m3-task-list">
                  {tasks.map((task) => (
                    <div className="m3-task" key={task.task_id ?? task.title}>
                      <div className="between">
                        <b>
                          {task.task_id ? `#${task.task_id} ` : ""}
                          {task.title}
                        </b>
                        <div className="m3-badges">
                          {task.estimated_duration && (
                            <span className="badge">{task.estimated_duration}</span>
                          )}
                          {task.source_type && (
                            <span className="badge">{task.source_type}</span>
                          )}
                          <span className={`badge ${prioClass(task.priority)}`}>
                            {task.priority}
                          </span>
                        </div>
                      </div>

                      {task.description && (
                        <p className="m3-desc">{task.description}</p>
                      )}

                      <div className="m3-task-meta">
                        {task.deliverable && (
                          <div>
                            <span className="m3-sublabel">Deliverable:</span>{" "}
                            <span className="muted">{task.deliverable}</span>
                          </div>
                        )}
                        {task.success_criteria && (
                          <div>
                            <span className="m3-sublabel">Success Criteria:</span>{" "}
                            <span className="muted">{task.success_criteria}</span>
                          </div>
                        )}
                        {Array.isArray(task.dependencies) &&
                          task.dependencies.length > 0 && (
                            <div>
                              <span className="m3-sublabel">Dependencies:</span>{" "}
                              <span className="muted">
                                {task.dependencies.join("; ")}
                              </span>
                            </div>
                          )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
    </div>
  );
}

