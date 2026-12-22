import { useState } from "react";

export default function ProjectList({
  projects,
  selectedId,
  onSelect,
  onEdit,
  onDelete,
  compact = false,
}) {
  const [q, setQ] = useState("");
  const shown = projects.filter((p) =>
    `${p.project_id} ${p.project_name}`.toLowerCase().includes(q.trim().toLowerCase())
  );

  if (compact) {
    const current = projects.find((p) => p.project_id === selectedId);
    return (
      <div className="proj-bar">
        <span className="proj-bar-label">Projects</span>

        <div className="proj-pills">
          {projects.length === 0 ? (
            <span className="muted small" style={{ margin: 0 }}>
              No saved projects yet
            </span>
          ) : (
            projects.map((p) => (
              <button
                key={p.project_id}
                type="button"
                className={`proj-pill ${p.project_id === selectedId ? "active" : ""}`}
                onClick={() => onSelect(p.project_id)}
              >
                #{p.project_id} {p.project_name}
              </button>
            ))
          )}
        </div>

        {current && (
          <div className="row-actions" style={{ marginLeft: "auto" }}>
            <button
              type="button"
              className="mini"
              onClick={() => onEdit(current.project_id)}
            >
              Edit
            </button>
            <button
              type="button"
              className="mini danger"
              onClick={() => onDelete(current.project_id)}
            >
              Delete
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <aside className="sidebar">
      <h3>Saved projects</h3>
      <input
        className="search"
        placeholder="Search projects..."
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      {projects.length === 0 && <p className="muted">Nothing saved yet.</p>}
      {projects.length > 0 && shown.length === 0 && <p className="muted">No match.</p>}
      {shown.map((p) => (
        <div
          className={`list-row ${p.project_id === selectedId ? "active" : ""}`}
          key={p.project_id}
          onClick={() => onSelect(p.project_id)}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              onSelect(p.project_id);
            }
          }}
        >
          <button
            type="button"
            className={`list-item ${p.project_id === selectedId ? "active" : ""}`}
            onClick={(e) => {
              e.stopPropagation();
              onSelect(p.project_id);
            }}
          >
            #{p.project_id} {p.project_name}
          </button>
          <div className="row-actions" onClick={(e) => e.stopPropagation()}>
            <button
              type="button"
              className="mini"
              onClick={() => onEdit(p.project_id)}
            >
              Edit
            </button>
            <button
              type="button"
              className="mini danger"
              onClick={() => onDelete(p.project_id)}
            >
              Delete
            </button>
          </div>
        </div>
      ))}
    </aside>
  );
}
