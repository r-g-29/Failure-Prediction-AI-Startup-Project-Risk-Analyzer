import { useEffect, useState } from "react";
import { getOpenApi } from "../api";
import {
  exampleFor,
  numberBounds,
  templateFromOpenApi,
  unwrap,
} from "../utils/schemaTemplate";

const SCHEMA_NAME = "ProjectEvaluationRequest";

const GROUP_LABELS = {
  ratings: "Risk Ratings",
  feasibility: "Feasibility (TELOS)",
  identified_risks: "Identified Risks",
  market_analysis: "Market Analysis",
  additional_context: "Additional Context",
};

const INVERSE_SCALE_FIELDS = new Set([
  "competition_intensity",
  "regulatory_complexity",
  "likelihood",
  "impact",
]);

const QUALITY_WORDS = ["", "Very Poor", "Poor", "Moderate", "Good", "Excellent"];
const INTENSITY_WORDS = ["", "Very Low", "Low", "Moderate", "High", "Very High"];

const pretty = (k) =>
  GROUP_LABELS[k] ||
  String(k)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

function cleanHint(text) {
  if (!text) return "";
  return text.replace(/\s*1\s*=\s*[^.]+\.?/gi, "").trim();
}

function matrixBadge(likelihood, impact) {
  const score = Number(likelihood || 0) * Number(impact || 0);
  if (!score) return null;
  if (score >= 17) return { score, label: "Critical", cls: "high" };
  if (score >= 10) return { score, label: "High", cls: "high" };
  if (score >= 5) return { score, label: "Medium", cls: "medium" };
  return { score, label: "Low", cls: "low" };
}

function SchemaNode({
  openapi,
  node,
  name,
  value,
  onChange,
  required = false,
  depth = 0,
}) {
  const { schema, nullable } = unwrap(openapi, node);
  const label = GROUP_LABELS[name] || schema.title || pretty(name);

  // Boolean -> checkbox
  if (schema.type === "boolean") {
    return (
      <label className="check sf-bool">
        <input
          type="checkbox"
          checked={Boolean(value)}
          onChange={(e) => onChange(e.target.checked)}
        />
        <span>{label}</span>
        {schema.description && (
          <small className="muted">({schema.description})</small>
        )}
      </label>
    );
  }

  // Enum -> select
  if (Array.isArray(schema.enum)) {
    return (
      <label className="sf-field">
        <span>
          {label}
          {required && <em className="req"> *</em>}
        </span>
        <select
          value={value ?? schema.enum[0] ?? ""}
          onChange={(e) => onChange(e.target.value)}
        >
          {schema.enum.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>
      </label>
    );
  }

  // Integer / Number -> segmented 1..5 pill selector when bounded integer, else number input
  if (schema.type === "integer" || schema.type === "number") {
    const { lo, hi } = numberBounds(schema);
    const isDiscreteScale =
      schema.type === "integer" &&
      lo !== undefined &&
      hi !== undefined &&
      hi - lo <= 6;

    if (isDiscreteScale) {
      const isUnset = value === null || value === undefined;
      const steps = Array.from({ length: hi - lo + 1 }, (_, i) => lo + i);
      const words = INVERSE_SCALE_FIELDS.has(name)
        ? INTENSITY_WORDS
        : QUALITY_WORDS;
      const hint = cleanHint(schema.description);
      const activeWord = !isUnset && words[value] ? words[value] : null;

      return (
        <div className={`sf-rating-row ${isUnset ? "skipped" : ""}`}>
          <div className="sf-rating-info">
            <span className="sf-label-text">
              {label}
              {required && <em className="req"> *</em>}
            </span>
            {hint && <small className="muted sf-hint">{hint}</small>}
          </div>

          <div className="sf-rating-controls">
            <div className="sf-seg" role="group" aria-label={label}>
              {steps.map((n) => (
                <button
                  key={n}
                  type="button"
                  className={`sf-seg-btn ${!isUnset && value === n ? "active" : ""}`}
                  onClick={() => onChange(n)}
                  title={words[n] ? `${n} - ${words[n]}` : String(n)}
                >
                  {n}
                </button>
              ))}
            </div>
            <span className="sf-scale-word">
              {isUnset ? "Skipped" : activeWord || `${value}/${hi}`}
            </span>
            {nullable && (
              <button
                type="button"
                className="mini"
                onClick={() => onChange(isUnset ? Math.ceil((lo + hi) / 2) : null)}
              >
                {isUnset ? "Set" : "Skip"}
              </button>
            )}
          </div>
        </div>
      );
    }

    return (
      <label className="sf-field">
        <span>
          {label}
          {required && <em className="req"> *</em>}
        </span>
        <input
          type="number"
          min={lo}
          max={hi}
          value={value ?? ""}
          onChange={(e) => {
            const v = e.target.value;
            if (v === "") return onChange(nullable ? null : 0);
            onChange(
              schema.type === "integer" ? parseInt(v, 10) : parseFloat(v)
            );
          }}
        />
      </label>
    );
  }

  // Array -> list of items with Add / Remove
  if (schema.type === "array") {
    const items = Array.isArray(value) ? value : [];
    const sampleFromSchema = (nodeRef) => {
      const { schema: itemSchema } = unwrap(openapi, nodeRef);
      if (itemSchema.properties) {
        const out = {};
        for (const [k, prop] of Object.entries(itemSchema.properties)) {
          const { schema: ps } = unwrap(openapi, prop);
          out[k] =
            Array.isArray(ps.examples) && ps.examples.length > 0
              ? ps.examples[0]
              : exampleFor(openapi, prop);
        }
        return out;
      }
      return exampleFor(openapi, nodeRef);
    };

    const addItem = () => {
      const fresh = schema.items ? exampleFor(openapi, schema.items) : "";
      onChange([...items, fresh]);
    };
    const addSampleItem = () => {
      const sample = schema.items ? sampleFromSchema(schema.items) : "";
      onChange([...items, sample]);
    };
    const updateItem = (idx, next) => {
      const copy = [...items];
      copy[idx] = next;
      onChange(copy);
    };
    const removeItem = (idx) => {
      onChange(items.filter((_, i) => i !== idx));
    };

    return (
      <fieldset className="sf-group sf-risks-group">
        <legend>{label}</legend>
        <div className="between sf-group-bar">
          <p className="muted small" style={{ margin: 0 }}>
            {name === "identified_risks"
              ? "Add specific project risks to enable Risk Mitigation Plans."
              : schema.description}
          </p>
          <div className="row-actions">
            <button type="button" className="mini" onClick={addItem}>
              + Add {label.replace(/s$/, "")}
            </button>
            {name === "identified_risks" && (
              <button type="button" className="mini sf-btn-accent" onClick={addSampleItem}>
                + Add Sample Risk
              </button>
            )}
          </div>
        </div>

        {items.length === 0 ? (
          <div className="sf-empty-risks">
            <span className="muted small">
              No identified risks added yet. Click <strong>+ Add Sample Risk</strong> for a quick template or <strong>+ Add Identified Risk</strong> to enter your own.
            </span>
          </div>
        ) : (
          <div className="sf-array-list">
            {items.map((item, idx) => {
              const badge =
                item && typeof item === "object"
                  ? matrixBadge(item.likelihood, item.impact)
                  : null;
              return (
                <div className="sf-array-item" key={idx}>
                  <div className="between sf-array-head">
                    <div className="m3-badges">
                      <b>
                        {label.replace(/s$/, "")} #{idx + 1}
                      </b>
                      {badge && (
                        <span className={`badge ${badge.cls}`}>
                          {badge.label} · Score {badge.score}
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      className="mini danger"
                      onClick={() => removeItem(idx)}
                    >
                      Remove
                    </button>
                  </div>
                  <div className="sf-risk-item-grid">
                    <SchemaNode
                      openapi={openapi}
                      node={schema.items || { type: "string" }}
                      name={`${name}_${idx}`}
                      value={item}
                      onChange={(next) => updateItem(idx, next)}
                      depth={depth + 1}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </fieldset>
    );
  }

  // Object with named properties
  if (schema.properties) {
    const props = schema.properties;
    const reqSet = new Set(schema.required || []);
    const obj = value && typeof value === "object" ? value : {};

    if (depth === 0 && "ratings" in props && "feasibility" in props) {
      const renderProp = (k) =>
        props[k] ? (
          <SchemaNode
            key={k}
            openapi={openapi}
            node={props[k]}
            name={k}
            value={obj[k]}
            required={reqSet.has(k)}
            onChange={(next) => onChange({ ...obj, [k]: next })}
            depth={depth + 1}
          />
        ) : null;

      const handled = new Set([
        "ratings",
        "feasibility",
        "identified_risks",
        "market_analysis",
        "additional_context",
        "use_gemini",
      ]);
      const extras = Object.keys(props).filter((k) => !handled.has(k));

      return (
        <div className="sf-root">
          <div className="sf-two-col">
            {renderProp("ratings")}
            {renderProp("feasibility")}
          </div>

          {renderProp("identified_risks")}

          {(props.market_analysis || props.additional_context) && (
            <div className="sf-two-col">
              {renderProp("market_analysis")}
              {renderProp("additional_context")}
            </div>
          )}

          {extras.map(renderProp)}
        </div>
      );
    }

    const body = Object.entries(props).map(([k, propNode]) => (
      <SchemaNode
        key={k}
        openapi={openapi}
        node={propNode}
        name={k}
        value={obj[k]}
        required={reqSet.has(k)}
        onChange={(next) => onChange({ ...obj, [k]: next })}
        depth={depth + 1}
      />
    ));

    // Inside array items (e.g. IdentifiedRisk), lay out children directly in parent grid
    if (depth >= 2) return <>{body}</>;

    return (
      <fieldset className="sf-group">
        <legend>{label}</legend>
        <div className="between sf-group-desc">
          <small className="muted">{schema.description}</small>
          <small className="muted">1 = Low/Poor · 5 = High/Excellent</small>
        </div>
        <div className="sf-rating-list">{body}</div>
      </fieldset>
    );
  }

  // Free-form Dict[str, Any] -> collapsible key-value map editor
  if (schema.type === "object") {
    const obj =
      value && typeof value === "object" && !Array.isArray(value) ? value : {};
    const entries = Object.entries(obj);

    const setEntry = (oldKey, newKey, newVal) => {
      const copy = {};
      for (const [k, v] of Object.entries(obj)) {
        copy[k === oldKey ? newKey : k] = k === oldKey ? newVal : v;
      }
      onChange(copy);
    };

    const removeEntry = (key) => {
      const copy = { ...obj };
      delete copy[key];
      onChange(Object.keys(copy).length ? copy : null);
    };

    const addEntry = () => {
      let idx = entries.length + 1;
      let key = `key_${idx}`;
      while (key in obj) key = `key_${++idx}`;
      onChange({ ...obj, [key]: "" });
    };

    return (
      <details className="sf-adv">
        <summary>
          {label} ({entries.length} {entries.length === 1 ? "entry" : "entries"})
        </summary>
        {schema.description && (
          <p className="muted small">{schema.description}</p>
        )}
        {entries.map(([k, v], i) => (
          <div className="sf-map-row" key={i}>
            <input
              type="text"
              placeholder="Key"
              value={k}
              onChange={(e) => setEntry(k, e.target.value, v)}
            />
            <input
              type="text"
              placeholder="Value"
              value={
                typeof v === "object" ? JSON.stringify(v) : String(v ?? "")
              }
              onChange={(e) => setEntry(k, k, e.target.value)}
            />
            <button
              type="button"
              className="mini danger"
              onClick={() => removeEntry(k)}
            >
              ×
            </button>
          </div>
        ))}
        <button type="button" className="mini add-btn" onClick={addEntry}>
          + Add entry
        </button>
      </details>
    );
  }

  // String -> textarea for longer text (description / mitigation), else input
  const isLong =
    name.includes("description") ||
    name.includes("mitigation") ||
    (schema.minLength && schema.minLength >= 5 && !schema.maxLength);

  return (
    <label className={`sf-field ${isLong ? "sf-span-full" : ""}`}>
      <span>
        {label}
        {required && <em className="req"> *</em>}
      </span>
      {isLong ? (
        <textarea
          rows={2}
          value={value ?? ""}
          placeholder={schema.description || ""}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : (
        <input
          type="text"
          value={value ?? ""}
          placeholder={schema.description || ""}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </label>
  );
}

export default function EvaluationForm({ project, busy, onRun }) {
  const [spec, setSpec] = useState(null);
  const [data, setData] = useState(null);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    let cancelled = false;
    getOpenApi()
      .then((s) => {
        if (cancelled) return;
        const start = templateFromOpenApi(s, SCHEMA_NAME);
        if (!start) {
          console.error(`${SCHEMA_NAME} was not found in the API schema.`);
          setLoadError("Something went wrong. Please try again.");
          return;
        }
        setSpec(s);
        setData(start);
        setLoadError("");
      })
      .catch((e) => {
        if (!cancelled) {
          console.error("Failed to load evaluation schema:", e?.message || e, e);
          setLoadError("Something went wrong. Please try again.");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const rootSchema = spec?.components?.schemas?.[SCHEMA_NAME];

  const withoutBlankRows = (payload) => {
    const out = { ...payload };
    for (const [key, value] of Object.entries(out)) {
      if (!Array.isArray(value)) continue;
      out[key] = value.filter((item) => {
        if (!item || typeof item !== "object") return true;
        // For IdentifiedRisk objects, skip untouched blank entries (category defaults to "Financial")
        if ("title" in item && "description" in item && "mitigation" in item) {
          return (
            String(item.title || "").trim() !== "" ||
            String(item.description || "").trim() !== "" ||
            String(item.mitigation || "").trim() !== ""
          );
        }
        const texts = Object.values(item).filter((v) => typeof v === "string");
        return !(texts.length > 0 && texts.every((t) => t.trim() === ""));
      });
    }
    return out;
  };

  const submit = (e) => {
    e.preventDefault();
    onRun(withoutBlankRows(data));
  };

  return (
    <form className="card" onSubmit={submit}>
      <div className="between sf-form-head">
        <div>
          <h2>Evaluation Input</h2>
          <p className="muted small" style={{ margin: 0 }}>
            Rate <strong>{project.project_name}</strong>, add any identified risks,
            then run. Risk, SWOT, and feasibility are calculated and saved together.
          </p>
        </div>
      </div>

      {loadError && <p className="error">{loadError}</p>}

      {rootSchema && data && (
        <>
          <SchemaNode
            openapi={spec}
            node={rootSchema}
            name={SCHEMA_NAME}
            value={data}
            onChange={setData}
            depth={0}
          />

          <div className="sf-footer">
            {rootSchema.properties?.use_gemini && (
              <SchemaNode
                openapi={spec}
                node={rootSchema.properties.use_gemini}
                name="use_gemini"
                value={data.use_gemini}
                onChange={(next) => setData({ ...data, use_gemini: next })}
                depth={1}
              />
            )}
            <button className="primary" type="submit" disabled={busy}>
              {busy ? "Evaluating..." : "Run evaluation"}
            </button>
          </div>
        </>
      )}
    </form>
  );
}
