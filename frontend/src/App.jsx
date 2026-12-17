import { useEffect, useState } from "react";
import {
  checkHealth, listProjects, getProject, createProject, updateProject, deleteProject,
  analyzeProject, getMarketAnalysis, evaluateProject, getEvaluationResults,
  generateRecommendations, getRecommendations,
  generateMitigations, getMitigations,
  generateRoadmap, getRoadmap,
  runAgentAnalysis,
  getAssessmentInputs,
  runFailurePrediction, getFailurePredictions,
  runEarlyWarnings, getEarlyWarnings, getEarlyWarningHistory,
  runWhatIfAnalysis,
  generateReport, listReports, getReport, downloadReportPdf,
} from "./api";
import ProjectForm from "./components/ProjectForm";
import MarketAnalysis from "./components/MarketAnalysis";
import CompetitorList from "./components/CompetitorList";
import ProjectList from "./components/ProjectList";
import EvaluationForm from "./components/EvaluationForm";
import EvaluationResults from "./components/EvaluationResults";
import RecommendationsPanel from "./components/RecommendationsPanel";
import MitigationsPanel from "./components/MitigationsPanel";
import ExecutionRoadmap from "./components/ExecutionRoadmap";
import AgentWorkflow from "./components/AgentWorkflow";
import PredictionsWarningsPanel from "./components/PredictionsWarningsPanel";
import WhatIfSimulator from "./components/WhatIfSimulator";
import ReportsPanel from "./components/ReportsPanel";

const TABS = [
  "Project Input",
  "Risk Assessment",
  "Strategy & Mitigations",
  "Execution Roadmap",
  "AI Agent",
  "Predictions & Warnings",
  "What-If Simulator",
  "Reports",
];


export default function App() {
  const [tab, setTab] = useState(TABS[0]);
  const [online, setOnline] = useState(null);
  const [projects, setProjects] = useState([]);
  const [project, setProject] = useState(null);     
  const [editing, setEditing] = useState(false);
  const [results, setResults] = useState(null);     
  const [resultsLoading, setResultsLoading] = useState(false);
  const [busy, setBusy] = useState(false);          
  const [evalBusy, setEvalBusy] = useState(false);      
  const [error, setError] = useState("");

  // Milestone 3 state
  const [recommendations, setRecommendations] = useState(null);
  const [mitigations, setMitigations] = useState(null);
  const [roadmap, setRoadmap] = useState(null);
  const [agentReport, setAgentReport] = useState(null);
  const [m3Loading, setM3Loading] = useState(false);
  const [recBusy, setRecBusy] = useState(false);
  const [mitBusy, setMitBusy] = useState(false);
  const [roadmapBusy, setRoadmapBusy] = useState(false);
  const [agentBusy, setAgentBusy] = useState(false);

  // Milestone 4 & Reports state
  const [assessmentInputs, setAssessmentInputs] = useState(null);
  const [latestPrediction, setLatestPrediction] = useState(null);
  const [predictionHistory, setPredictionHistory] = useState(null);
  const [earlyWarning, setEarlyWarning] = useState(null);
  const [warningHistory, setWarningHistory] = useState(null);
  const [whatIfResult, setWhatIfResult] = useState(null);
  const [reportsList, setReportsList] = useState([]);
  const [activeReport, setActiveReport] = useState(null);
  const [m4Loading, setM4Loading] = useState(false);
  const [predBusy, setPredBusy] = useState(false);
  const [warnBusy, setWarnBusy] = useState(false);
  const [whatIfBusy, setWhatIfBusy] = useState(false);
  const [reportBusy, setReportBusy] = useState(false);
  const [pdfBusyId, setPdfBusyId] = useState(null);

  const reportApiError = (context, err, uiMessage = "Something went wrong. Please try again.") => {
    console.error(`${context}:`, err?.message || err, err);
    setError(uiMessage);
  };

  const refreshList = async () => {
    try { setProjects(await listProjects()); }
    catch (e) { reportApiError("Failed to load projects", e); }
  };

  const fetchMilestone3 = async (pid) => {
    const ignore404 = (e) => (e.status === 404 ? null : Promise.reject(e));
    const [recs, mits, rm] = await Promise.all([
      getRecommendations(pid).catch(ignore404),
      getMitigations(pid).catch(ignore404),
      getRoadmap(pid).catch(ignore404),
    ]);
    return { recs, mits, rm };
  };

  const fetchMilestone4AndReports = async (pid) => {
    const ignore404 = (e) => (e.status === 404 ? null : Promise.reject(e));
    const [inputsRes, predHist, latestWarn, warnHist, reps] = await Promise.all([
      getAssessmentInputs(pid).catch(ignore404),
      getFailurePredictions(pid).catch(ignore404),
      getEarlyWarnings(pid).catch(ignore404),
      getEarlyWarningHistory(pid).catch(ignore404),
      listReports(pid).catch(ignore404),
    ]);
    return {
      inputs: inputsRes?.assessment_inputs ?? null,
      predHist,
      latestWarn,
      warnHist,
      reps: reps?.reports || [],
    };
  };

  
  useEffect(() => {
    const ping = () => checkHealth().then(() => setOnline(true)).catch(() => setOnline(false));
    ping();
    const timer = setInterval(ping, 30000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => { refreshList(); }, []);

  
  useEffect(() => {
    setResults(null);
    if (!project?.project_id) return;
    let cancelled = false;
    setResultsLoading(true);

    getEvaluationResults(project.project_id)
      .then((r) => { if (!cancelled) setResults(r); })
      .catch((e) => { if (!cancelled && e.status !== 404) reportApiError("Failed to load evaluation results", e); }) 
      .finally(() => { if (!cancelled) setResultsLoading(false); });

    Promise.resolve().then(() => {
      if (cancelled) return;
      setRecommendations(null);
      setMitigations(null);
      setRoadmap(null);
      setAgentReport(null);
      setM3Loading(true);
      setAssessmentInputs(null);
      setLatestPrediction(null);
      setPredictionHistory(null);
      setEarlyWarning(null);
      setWarningHistory(null);
      setWhatIfResult(null);
      setReportsList([]);
      setActiveReport(null);
      setM4Loading(true);
    });

    fetchMilestone3(project.project_id)
      .then(({ recs, mits, rm }) => {
        if (cancelled) return;
        setRecommendations(recs);
        setMitigations(mits);
        setRoadmap(rm);
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load Milestone 3 data", e); })
      .finally(() => { if (!cancelled) setM3Loading(false); });

    fetchMilestone4AndReports(project.project_id)
      .then(({ inputs, predHist, latestWarn, warnHist, reps }) => {
        if (cancelled) return;
        setAssessmentInputs(inputs);
        setPredictionHistory(predHist);
        setEarlyWarning(latestWarn);
        setWarningHistory(warnHist);
        setReportsList(reps);
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load Milestone 4 & reports", e); })
      .finally(() => { if (!cancelled) setM4Loading(false); });

    return () => { cancelled = true; };
  }, [project?.project_id]);

  
  const loadProject = async (id) => {
    const [saved, market] = await Promise.all([
      getProject(id),
      getMarketAnalysis(id).catch((e) => (e.status === 404 ? null : Promise.reject(e))),
    ]);
    const hasCompetitors = market && Array.isArray(market.competitors) && market.competitors.length > 0;
    return { ...saved, analysis: hasCompetitors ? market : null };
  };

  const handleSubmit = async (payload) => {
    setBusy(true); setError("");
    try {
      if (editing) {
        await updateProject(project.project_id, payload);
        setProject({ ...(await getProject(project.project_id)), analysis: project.analysis });
        setEditing(false);
        refreshList();
      } else {
        const { project_id } = await createProject(payload);
        const saved = await getProject(project_id);
        setProject({ ...saved, analysis: null });
        refreshList();
        const analysis = await analyzeProject(project_id);
        setProject({ ...saved, analysis });
      }
    } catch (e) {
      reportApiError("Project submit/analysis failed", e);
    } finally {
      setBusy(false);
    }
  };

  const handleReanalyze = async () => {
    setBusy(true); setError("");
    try {
      const analysis = await analyzeProject(project.project_id);
      setProject({ ...project, analysis });
    } catch (e) {
      reportApiError("Market analysis failed", e);
    } finally {
      setBusy(false);
    }
  };

  const handleSelect = async (id) => {
    setError(""); setEditing(false);
    try { setProject(await loadProject(id)); }
    catch (e) { reportApiError("Failed to load project", e); }
  };

  const handleEdit = async (id) => {
    setError("");
    try {
      if (project?.project_id !== id) setProject(await loadProject(id));
      setEditing(true);
      setTab("Project Input");
    } catch (e) { reportApiError("Failed to load project for editing", e); }
  };

  const handleDelete = async (id) => {
    const target = projects.find((p) => p.project_id === id);
    if (!window.confirm(`Delete "${target?.project_name ?? `project #${id}`}" and all its saved analysis? This cannot be undone.`)) return;
    setError("");
    try {
      await deleteProject(id);
      if (project?.project_id === id) {
        setProject(null);
        setEditing(false);
        setRecommendations(null);
        setMitigations(null);
        setRoadmap(null);
        setAgentReport(null);
        setAssessmentInputs(null);
        setLatestPrediction(null);
        setPredictionHistory(null);
        setEarlyWarning(null);
        setWarningHistory(null);
        setWhatIfResult(null);
        setReportsList([]);
        setActiveReport(null);
      }
      refreshList();
    } catch (e) { reportApiError("Delete failed", e); }
  };

  const handleEvaluate = async (payload) => {
    setEvalBusy(true); setError("");
    try {
      await evaluateProject(project.project_id, payload);
      setResults(await getEvaluationResults(project.project_id));
      const [{ recs, mits, rm }, m4] = await Promise.all([
        fetchMilestone3(project.project_id),
        fetchMilestone4AndReports(project.project_id),
      ]);
      setRecommendations(recs);
      setMitigations(mits);
      setRoadmap(rm);
      setAgentReport(null);
      setAssessmentInputs(m4.inputs);
      setPredictionHistory(m4.predHist);
      setEarlyWarning(m4.latestWarn);
      setWarningHistory(m4.warnHist);
      setLatestPrediction(null);
      setWhatIfResult(null);
    } catch (e) {
      reportApiError("Evaluation failed", e);
    } finally {
      setEvalBusy(false);
    }
  };

  const handleGenerateRecommendations = async (useGemini) => {
    if (!project?.project_id) return;
    setRecBusy(true); setError("");
    try {
      const res = await generateRecommendations(project.project_id, useGemini);
      setRecommendations(res);
    } catch (e) {
      reportApiError("Recommendation generation failed", e);
    } finally {
      setRecBusy(false);
    }
  };

  const handleGenerateMitigations = async (useGemini) => {
    if (!project?.project_id) return;
    setMitBusy(true); setError("");
    try {
      const res = await generateMitigations(project.project_id, useGemini);
      setMitigations(res);
    } catch (e) {
      reportApiError("Mitigation generation failed", e);
    } finally {
      setMitBusy(false);
    }
  };

  const handleGenerateRoadmap = async () => {
    if (!project?.project_id) return;
    setRoadmapBusy(true); setError("");
    try {
      const res = await generateRoadmap(project.project_id);
      setRoadmap(res);
    } catch (e) {
      reportApiError("Roadmap generation failed", e);
    } finally {
      setRoadmapBusy(false);
    }
  };

  const handleRunAgent = async (useGemini) => {
    if (!project?.project_id) return;
    setAgentBusy(true); setError("");
    try {
      const report = await runAgentAnalysis(project.project_id, useGemini);
      setAgentReport(report);
      const { recs, mits, rm } = await fetchMilestone3(project.project_id);
      setRecommendations(recs);
      setMitigations(mits);
      setRoadmap(rm);
    } catch (e) {
      reportApiError("AI Agent failed", e);
    } finally {
      setAgentBusy(false);
    }
  };

  const handleRunPrediction = async () => {
    if (!project?.project_id) return;
    setPredBusy(true); setError("");
    try {
      const res = await runFailurePrediction(project.project_id);
      setLatestPrediction(res);
      setPredictionHistory(await getFailurePredictions(project.project_id));
    } catch (e) {
      reportApiError("Failure prediction failed", e);
    } finally {
      setPredBusy(false);
    }
  };

  const handleRunWarnings = async () => {
    if (!project?.project_id) return;
    setWarnBusy(true); setError("");
    try {
      const res = await runEarlyWarnings(project.project_id);
      setEarlyWarning({ ...res, uses_current_ratings: true });
      setWarningHistory(await getEarlyWarningHistory(project.project_id));
    } catch (e) {
      reportApiError("Early warning generation failed", e);
    } finally {
      setWarnBusy(false);
    }
  };

  const handleSimulateWhatIf = async (changes) => {
    if (!project?.project_id) return;
    setWhatIfBusy(true); setError("");
    try {
      setWhatIfResult(await runWhatIfAnalysis(project.project_id, changes));
    } catch (e) {
      reportApiError("What-if analysis failed", e);
    } finally {
      setWhatIfBusy(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!project?.project_id) return;
    setReportBusy(true); setError("");
    try {
      const res = await generateReport(project.project_id);
      setActiveReport(res);
      const listRes = await listReports(project.project_id);
      setReportsList(listRes?.reports || []);
    } catch (e) {
      reportApiError("Report generation failed", e);
    } finally {
      setReportBusy(false);
    }
  };

  const handleSelectReport = async (reportId) => {
    if (!project?.project_id) return;
    setError("");
    try {
      setActiveReport(await getReport(project.project_id, reportId));
    } catch (e) {
      reportApiError("Failed to load report", e);
    }
  };

  const handleDownloadPdf = async (reportId) => {
    if (!project?.project_id) return;
    setPdfBusyId(reportId); setError("");
    try {
      await downloadReportPdf(project.project_id, reportId);
    } catch (e) {
      reportApiError("PDF download failed", e);
    } finally {
      setPdfBusyId(null);
    }
  };

  const listProps = {
    projects, selectedId: project?.project_id,
    onSelect: handleSelect, onEdit: handleEdit, onDelete: handleDelete,
  };

  return (
    <div className="app">
      <header className="top">
        <div>
          <h1>Failure Prediction AI</h1>
          <p className="muted">Startup &amp; Project Risk Analyzer </p>
        </div>
        <div className="health">
          <span className={`dot ${online === true ? "up" : online === false ? "down" : ""}`} />
          <span>{online === true ? "Backend Online" : online === false ? "Backend Offline" : "Checking..."}</span>
        </div>
      </header>

      {error && (
        <div className="alert">
          <span>{error}</span>
          <button className="mini" onClick={() => setError("")}>Dismiss</button>
        </div>
      )}

      <nav className="tabs">
        {TABS.map((t) => (
          <button key={t} className={t === tab ? "tab active" : "tab"} onClick={() => setTab(t)}>{t}</button>
        ))}
      </nav>

      {tab === "Project Input" && (
        <div className="layout">
          <ProjectList {...listProps} />
          <ProjectForm
            key={editing ? `edit-${project?.project_id}` : "new"}
            initial={editing ? project : null}
            onSubmit={handleSubmit}
            onCancel={() => setEditing(false)}
            busy={busy}
          />
          <MarketAnalysis project={project} onReanalyze={handleReanalyze} busy={busy} />
          <CompetitorList project={project} />
        </div>
      )}

      {tab === "Risk Assessment" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>Risk Assessment &amp; SWOT Analysis</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <>
                <EvaluationForm key={project.project_id} project={project} busy={evalBusy} onRun={handleEvaluate} />
                <EvaluationResults project={project} results={results} loading={resultsLoading} />
              </>
            )}
          </div>
        </div>
      )}

      {tab === "Strategy & Mitigations" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>Strategy &amp; Mitigations</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <>
                <RecommendationsPanel
                  project={project}
                  data={recommendations}
                  loading={m3Loading}
                  busy={recBusy}
                  onGenerate={handleGenerateRecommendations}
                  onGoToEvaluation={() => setTab("Risk Assessment")}
                />
                <MitigationsPanel
                  project={project}
                  evaluation={results}
                  data={mitigations}
                  loading={m3Loading}
                  busy={mitBusy}
                  onGenerate={handleGenerateMitigations}
                  onGoToEvaluation={() => setTab("Risk Assessment")}
                />
              </>
            )}
          </div>
        </div>
      )}

      {tab === "Execution Roadmap" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>Execution Roadmap</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <ExecutionRoadmap
                project={project}
                roadmap={roadmap}
                loading={m3Loading}
                busy={roadmapBusy}
                onGenerate={handleGenerateRoadmap}
                onGoToStrategy={() => setTab("Strategy & Mitigations")}
              />
            )}
          </div>
        </div>
      )}

      {tab === "AI Agent" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>LangGraph AI Agent</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <AgentWorkflow
                project={project}
                report={agentReport}
                busy={agentBusy}
                onRun={handleRunAgent}
                onNavigate={setTab}
              />
            )}
          </div>
        </div>
      )}

      {tab === "Predictions & Warnings" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>ML Failure Prediction &amp; Early Warnings</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <PredictionsWarningsPanel
                project={project}
                assessmentInputs={assessmentInputs}
                latestPrediction={latestPrediction}
                predictionHistory={predictionHistory}
                earlyWarning={earlyWarning}
                warningHistory={warningHistory}
                loading={m4Loading}
                predBusy={predBusy}
                warnBusy={warnBusy}
                onRunPrediction={handleRunPrediction}
                onRunWarnings={handleRunWarnings}
                onGoToEvaluation={() => setTab("Risk Assessment")}
              />
            )}
          </div>
        </div>
      )}

      {tab === "What-If Simulator" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>What-If Risk Simulator</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <WhatIfSimulator
                key={`${project.project_id}-${JSON.stringify(assessmentInputs)}`}
                project={project}
                assessmentInputs={assessmentInputs}
                result={whatIfResult}
                loading={m4Loading}
                busy={whatIfBusy}
                onSimulate={handleSimulateWhatIf}
                onGoToEvaluation={() => setTab("Risk Assessment")}
              />
            )}
          </div>
        </div>
      )}

      {tab === "Reports" && (
        <div className="layout-risk">
          <ProjectList {...listProps} />
          <div className="stack">
            {!project ? (
              <div className="card">
                <h2>Comprehensive Assessment Reports</h2>
                <p className="muted">Pick a project from the list first.</p>
              </div>
            ) : (
              <ReportsPanel
                project={project}
                reports={reportsList}
                activeReport={activeReport}
                loading={m4Loading}
                busy={reportBusy}
                pdfBusyId={pdfBusyId}
                onGenerate={handleGenerateReport}
                onSelectReport={handleSelectReport}
                onDownloadPdf={handleDownloadPdf}
              />
            )}
          </div>
        </div>
      )}
    </div>
  );
}