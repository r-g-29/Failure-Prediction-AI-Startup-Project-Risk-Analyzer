import { useState } from "react";

const TYPES = ["Startup", "Business Plan", "College Project", "Hackathon Idea", "Innovation Concept"];

const empty = {
  name: "", email: "", project_name: "", project_type: TYPES[0],
  target_market: "", budget: "", description: "",
};

export default function ProjectForm({ initial, onSubmit, onCancel, busy }) {
  const [form, setForm] = useState(() =>
    initial
      ? { ...empty, ...Object.fromEntries(Object.keys(empty).map((k) => [k, initial[k] ?? empty[k]])) }
      : empty
  );
  const [formError, setFormError] = useState("");

  const set = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!form.name.trim() || !form.email.includes("@")) {
      return setFormError("Enter your name and a valid email.");
    }
    if (form.project_name.trim().length < 2 || !form.target_market.trim()) {
      return setFormError("Project name and target market are required.");
    }
    if (!(Number(form.budget) > 0)) {
      return setFormError("Budget must be greater than 0.");
    }
    if (form.description.trim().length < 10) {
      return setFormError("Description must be at least 10 characters.");
    }
    setFormError("");
    onSubmit({
      name: form.name.trim(),
      email: form.email.trim(),
      project_name: form.project_name.trim(),
      project_type: form.project_type,
      target_market: form.target_market.trim(),
      budget: Number(form.budget),
      description: form.description.trim(),
    });
  };

  const isEdit = Boolean(initial);

  return (
    <form className="card form" onSubmit={handleSubmit}>
      <h2>{isEdit ? "Edit project" : "Project submission"}</h2>
      <p className="muted">Three short steps. Everything marked here is needed to run the analysis.</p>

      <section className="form-sec">
        <div className="form-sec-head"><span className="form-sec-num">1</span><h3>Your details</h3></div>
        <div className="row">
          <label>Your name
            <input name="name" value={form.name} onChange={set} placeholder="e.g., Priya Sharma" />
          </label>
          <label>Email
            <input name="email" type="email" value={form.email} onChange={set} placeholder="you@example.com" />
          </label>
        </div>
      </section>

      <section className="form-sec">
        <div className="form-sec-head"><span className="form-sec-num">2</span><h3>About the project</h3></div>
        <label>Startup / project name
          <input name="project_name" value={form.project_name} onChange={set} placeholder="e.g., TechVenture AI" />
        </label>

        <span className="field-label">Project type</span>
        <div className="chips" role="radiogroup" aria-label="Project type">
          {TYPES.map((t) => (
            <label className="chip" key={t}>
              <input type="radio" name="project_type" value={t} checked={form.project_type === t} onChange={set} />
              <span>{t}</span>
            </label>
          ))}
        </div>

        <div className="row">
          <label>Target market
            <input name="target_market" value={form.target_market} onChange={set} placeholder="e.g., SMBs" />
          </label>
          <label>Budget (USD)
            <input name="budget" type="number" min="1" value={form.budget} onChange={set} placeholder="e.g., 100000" />
          </label>
        </div>
      </section>

      <section className="form-sec">
        <div className="form-sec-head"><span className="form-sec-num">3</span><h3>Describe your idea</h3></div>
        <label>Project description
          <textarea name="description" rows="5" value={form.description} onChange={set}
                    placeholder="What problem does it solve, and for whom? (at least 10 characters)" />
        </label>
      </section>

      {formError && <p className="error">{formError}</p>}

      <div className="form-actions">
        <button className="primary" type="submit" disabled={busy}>
          {busy ? "Analyzing..." : isEdit ? "Save changes & re-analyze" : "Submit & analyze"}
        </button>
        {isEdit && <button type="button" className="link-btn" onClick={onCancel}>Cancel editing</button>}
      </div>
    </form>
  );
}
