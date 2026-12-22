import { useEffect, useRef, useState } from "react";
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

const ICONS = {
  "Project Input": <><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" /><path d="M14 3v5h5M12 12v6M9 15h6" /></>,
  "Risk Assessment": <><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" /><path d="M12 8v5M12 16h.01" /></>,
  "Strategy & Mitigations": <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1" /></>,
  "Execution Roadmap": <path d="M5 21V4M5 4h11l-2 4 2 4H5" />,
  "AI Agent": <><rect x="4" y="8" width="16" height="11" rx="3" /><path d="M12 4v4M9 13h.01M15 13h.01M9 16.5h6" /></>,
  "Predictions & Warnings": <><path d="M3 17l6-6 4 4 8-8" /><path d="M15 7h6v6" /></>,
  "What-If Simulator": <><path d="M4 6h8M16 6h4M4 12h2M10 12h10M4 18h10M18 18h2" /><circle cx="14" cy="6" r="2" /><circle cx="8" cy="12" r="2" /><circle cx="16" cy="18" r="2" /></>,
  Reports: <><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" /><path d="M14 3v5h5M9 13h6M9 17h6" /></>,
};

const PAGE_INFO = {
  "Project Input": ["Project input", "Describe your idea and get an instant market analysis."],
  "Risk Assessment": ["Risk assessment", "Rate your risks, then review scores, feasibility and SWOT."],
  "Strategy & Mitigations": ["Strategy & mitigations", "Prioritised recommendations and plans to reduce each risk."],
  "Execution Roadmap": ["Execution roadmap", "A phase-by-phase plan with tasks, owners and success criteria."],
  "AI Agent": ["AI agent", "Run the multi-step agent that validates and generates your full plan."],
  "Predictions & Warnings": ["Predictions & warnings", "ML failure prediction and early-warning signals."],
  "What-If Simulator": ["What-if simulator", "Change your ratings and see how the risk score moves."],
  Reports: ["Reports", "Generate, review and download full assessment reports."],
};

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
  const [recLoading, setRecLoading] = useState(false);
  const [mitLoading, setMitLoading] = useState(false);
  const [roadmapLoading, setRoadmapLoading] = useState(false);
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
  const [reportsLoading, setReportsLoading] = useState(false);
  const [reportViewLoading, setReportViewLoading] = useState(false);
  const [predBusy, setPredBusy] = useState(false);
  const [warnBusy, setWarnBusy] = useState(false);
  const [whatIfBusy, setWhatIfBusy] = useState(false);
  const [reportBusy, setReportBusy] = useState(false);
  const [pdfBusyId, setPdfBusyId] = useState(null);
  const latestSelectRef = useRef(0);
  const reportCacheRef = useRef({});
  const projectCacheRef = useRef({});

  const patchProjectCache = (pid, patch) => {
    if (!pid) return;
    projectCacheRef.current[pid] = {
      ...(projectCacheRef.current[pid] || {}),
      ...patch,
    };
  };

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

  const fetchMilestone4 = async (pid) => {
    const ignore404 = (e) => (e.status === 404 ? null : Promise.reject(e));
    const [inputsRes, predHist, latestWarn, warnHist] = await Promise.all([
      getAssessmentInputs(pid).catch(ignore404),
      getFailurePredictions(pid).catch(ignore404),
      getEarlyWarnings(pid).catch(ignore404),
      getEarlyWarningHistory(pid).catch(ignore404),
    ]);
    return {
      inputs: inputsRes?.assessment_inputs ?? null,
      predHist,
      latestWarn,
      warnHist,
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
    if (!project?.project_id) {
      Promise.resolve().then(() => setResults(null));
      return;
    }
    const pid = project.project_id;
    let cancelled = false;
    const cached = projectCacheRef.current[pid];
    const ignore404 = (e) => (e.status === 404 ? null : Promise.reject(e));

    if (cached) {
      Promise.resolve().then(() => {
        if (cancelled) return;
        setResults(cached.results ?? null);
        setRecommendations(cached.recommendations ?? null);
        setMitigations(cached.mitigations ?? null);
        setRoadmap(cached.roadmap ?? null);
        setAgentReport(cached.agentReport ?? null);
        setAssessmentInputs(cached.assessmentInputs ?? null);
        setLatestPrediction(cached.latestPrediction ?? null);
        setPredictionHistory(cached.predictionHistory ?? null);
        setEarlyWarning(cached.earlyWarning ?? null);
        setWarningHistory(cached.warningHistory ?? null);
        setWhatIfResult(cached.whatIfResult ?? null);
        setReportsList(cached.reportsList ?? []);
        setActiveReport(cached.activeReport ?? null);
        setResultsLoading(false);
        setRecLoading(false);
        setMitLoading(false);
        setRoadmapLoading(false);
        setM4Loading(false);
        setReportsLoading(false);
        setReportViewLoading(false);
      });
    } else {
      Promise.resolve().then(() => {
        if (cancelled) return;
        setResults(null);
        setResultsLoading(true);
        setRecommendations(null);
        setMitigations(null);
        setRoadmap(null);
        setAgentReport(null);
        setRecLoading(true);
        setMitLoading(true);
        setRoadmapLoading(true);
        setAssessmentInputs(null);
        setLatestPrediction(null);
        setPredictionHistory(null);
        setEarlyWarning(null);
        setWarningHistory(null);
        setWhatIfResult(null);
        setReportsList([]);
        setActiveReport(null);
        setM4Loading(true);
        setReportsLoading(true);
        setReportViewLoading(false);
      });
    }

    // Fire each saved item independently so panels display as soon as their own data arrives
    getEvaluationResults(pid)
      .then((r) => {
        if (cancelled) return;
        setResults(r);
        patchProjectCache(pid, { results: r });
      })
      .catch((e) => {
        if (!cancelled && e.status === 404) patchProjectCache(pid, { results: null });
        else if (!cancelled) reportApiError("Failed to load evaluation results", e);
      })
      .finally(() => { if (!cancelled) setResultsLoading(false); });

    getRecommendations(pid)
      .catch(ignore404)
      .then((recs) => {
        if (cancelled) return;
        setRecommendations(recs);
        patchProjectCache(pid, { recommendations: recs });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load recommendations", e); })
      .finally(() => { if (!cancelled) setRecLoading(false); });

    getMitigations(pid)
      .catch(ignore404)
      .then((mits) => {
        if (cancelled) return;
        setMitigations(mits);
        patchProjectCache(pid, { mitigations: mits });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load mitigation plans", e); })
      .finally(() => { if (!cancelled) setMitLoading(false); });

    getRoadmap(pid)
      .catch(ignore404)
      .then((rm) => {
        if (cancelled) return;
        setRoadmap(rm);
        patchProjectCache(pid, { roadmap: rm });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load roadmap", e); })
      .finally(() => { if (!cancelled) setRoadmapLoading(false); });

    getAssessmentInputs(pid)
      .catch(ignore404)
      .then((inputsRes) => {
        if (cancelled) return;
        const inputs = inputsRes?.assessment_inputs ?? null;
        setAssessmentInputs(inputs);
        patchProjectCache(pid, { assessmentInputs: inputs });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load assessment inputs", e); })
      .finally(() => { if (!cancelled) setM4Loading(false); });

    getFailurePredictions(pid)
      .catch(ignore404)
      .then((predHist) => {
        if (cancelled) return;
        setPredictionHistory(predHist);
        patchProjectCache(pid, { predictionHistory: predHist });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load failure predictions", e); });

    getEarlyWarnings(pid)
      .catch(ignore404)
      .then((latestWarn) => {
        if (cancelled) return;
        setEarlyWarning(latestWarn);
        patchProjectCache(pid, { earlyWarning: latestWarn });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load early warnings", e); });

    getEarlyWarningHistory(pid)
      .catch(ignore404)
      .then((warnHist) => {
        if (cancelled) return;
        setWarningHistory(warnHist);
        patchProjectCache(pid, { warningHistory: warnHist });
      })
      .catch((e) => { if (!cancelled) reportApiError("Failed to load early warning history", e); });

    listReports(pid)
      .then((res) => {
        if (cancelled) return;
        const reps = res?.reports || [];
        setReportsList(reps);
        setReportsLoading(false);
        patchProjectCache(pid, { reportsList: reps });
        if (reps.length > 0) {
          const latestId = reps[0].report_id;
          const cacheKey = `${pid}:${latestId}`;
          if (reportCacheRef.current[cacheKey]) {
            const cachedRep = reportCacheRef.current[cacheKey];
            setActiveReport(cachedRep);
            patchProjectCache(pid, { activeReport: cachedRep });
            return;
          }
          if (!cached?.activeReport) setReportViewLoading(true);
          getReport(pid, latestId)
            .then((rep) => {
              if (cancelled || !rep) return;
              reportCacheRef.current[cacheKey] = rep;
              setActiveReport(rep);
              patchProjectCache(pid, { activeReport: rep });
            })
            .catch(() => null)
            .finally(() => { if (!cancelled) setReportViewLoading(false); });
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setReportsLoading(false);
          if (e.status !== 404) reportApiError("Failed to load saved reports", e);
        }
      });

    return () => { cancelled = true; };
  }, [project?.project_id]);

  
  const loadProject = async (id) => {
    const [saved, market] = await Promise.all([
      getProject(id),
      getMarketAnalysis(id).catch((e) => {
        if (e.status !== 404) console.error("Failed to load market analysis:", e?.message || e, e);
        return null;
      }),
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
      const updated = { ...project, analysis };
      setProject(updated);
      patchProjectCache(project.project_id, { project: updated });
    } catch (e) {
      reportApiError("Market analysis failed", e);
    } finally {
      setBusy(false);
    }
  };

  const handleSelect = async (id) => {
    setError(""); setEditing(false);
    latestSelectRef.current = id;
    const cachedProj = projectCacheRef.current[id]?.project;
    if (cachedProj) {
      setProject(cachedProj);
    } else {
      const localMatch = projects.find((p) => p.project_id === id);
      if (localMatch) {
        setProject((prev) =>
          prev?.project_id === id ? prev : { ...localMatch, analysis: null }
        );
      }
    }
    try {
      const full = await loadProject(id);
      patchProjectCache(id, { project: full });
      if (latestSelectRef.current === id) setProject(full);
    } catch (e) {
      if (latestSelectRef.current === id) reportApiError("Failed to load project", e);
    }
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
      delete projectCacheRef.current[id];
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
    const pid = project.project_id;
    try {
      await evaluateProject(pid, payload);
      const evalRes = await getEvaluationResults(pid);
      setResults(evalRes);
      const [{ recs, mits, rm }, m4] = await Promise.all([
        fetchMilestone3(pid),
        fetchMilestone4(pid),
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
      patchProjectCache(pid, {
        results: evalRes,
        recommendations: recs,
        mitigations: mits,
        roadmap: rm,
        agentReport: null,
        assessmentInputs: m4.inputs,
        predictionHistory: m4.predHist,
        earlyWarning: m4.latestWarn,
        warningHistory: m4.warnHist,
        latestPrediction: null,
        whatIfResult: null,
      });
    } catch (e) {
      reportApiError("Evaluation failed", e);
    } finally {
      setEvalBusy(false);
    }
  };

  const handleGenerateRecommendations = async (useGemini) => {
    if (!project?.project_id) return;
    setRecBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await generateRecommendations(pid, useGemini);
      setRecommendations(res);
      patchProjectCache(pid, { recommendations: res });
    } catch (e) {
      reportApiError("Recommendation generation failed", e);
    } finally {
      setRecBusy(false);
    }
  };

  const handleGenerateMitigations = async (useGemini) => {
    if (!project?.project_id) return;
    setMitBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await generateMitigations(pid, useGemini);
      setMitigations(res);
      patchProjectCache(pid, { mitigations: res });
    } catch (e) {
      reportApiError("Mitigation generation failed", e);
    } finally {
      setMitBusy(false);
    }
  };

  const handleGenerateRoadmap = async () => {
    if (!project?.project_id) return;
    setRoadmapBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await generateRoadmap(pid);
      setRoadmap(res);
      patchProjectCache(pid, { roadmap: res });
    } catch (e) {
      reportApiError("Roadmap generation failed", e);
    } finally {
      setRoadmapBusy(false);
    }
  };

  const handleRunAgent = async (useGemini) => {
    if (!project?.project_id) return;
    setAgentBusy(true); setError("");
    const pid = project.project_id;
    try {
      const report = await runAgentAnalysis(pid, useGemini);
      setAgentReport(report);
      const { recs, mits, rm } = await fetchMilestone3(pid);
      setRecommendations(recs);
      setMitigations(mits);
      setRoadmap(rm);
      patchProjectCache(pid, {
        agentReport: report,
        recommendations: recs,
        mitigations: mits,
        roadmap: rm,
      });
    } catch (e) {
      reportApiError("AI Agent failed", e);
    } finally {
      setAgentBusy(false);
    }
  };

  const handleRunPrediction = async () => {
    if (!project?.project_id) return;
    setPredBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await runFailurePrediction(pid);
      const hist = await getFailurePredictions(pid);
      setLatestPrediction(res);
      setPredictionHistory(hist);
      patchProjectCache(pid, { latestPrediction: res, predictionHistory: hist });
    } catch (e) {
      reportApiError("Failure prediction failed", e);
    } finally {
      setPredBusy(false);
    }
  };

  const handleRunWarnings = async () => {
    if (!project?.project_id) return;
    setWarnBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await runEarlyWarnings(pid);
      const latestWarn = { ...res, uses_current_ratings: true };
      const hist = await getEarlyWarningHistory(pid);
      setEarlyWarning(latestWarn);
      setWarningHistory(hist);
      patchProjectCache(pid, { earlyWarning: latestWarn, warningHistory: hist });
    } catch (e) {
      reportApiError("Early warning generation failed", e);
    } finally {
      setWarnBusy(false);
    }
  };

  const handleSimulateWhatIf = async (changes) => {
    if (!project?.project_id) return;
    setWhatIfBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await runWhatIfAnalysis(pid, changes);
      setWhatIfResult(res);
      patchProjectCache(pid, { whatIfResult: res });
    } catch (e) {
      reportApiError("What-if analysis failed", e);
    } finally {
      setWhatIfBusy(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!project?.project_id) return;
    setReportBusy(true); setError("");
    const pid = project.project_id;
    try {
      const res = await generateReport(pid);
      const cacheKey = `${pid}:${res.report_id}`;
      reportCacheRef.current[cacheKey] = res;
      setActiveReport(res);
      setReportsList((prev) => {
        const next = [
          {
            report_id: res.report_id,
            generated_at: res.generated_at,
            unavailable_sections: res.report?.metadata?.unavailable_sections || [],
          },
          ...prev.filter((r) => r.report_id !== res.report_id),
        ];
        patchProjectCache(pid, { activeReport: res, reportsList: next });
        return next;
      });
    } catch (e) {
      reportApiError("Report generation failed", e);
    } finally {
      setReportBusy(false);
    }
  };

  const handleSelectReport = async (reportId) => {
    if (!project?.project_id) return;
    setError("");
    const pid = project.project_id;
    const cacheKey = `${pid}:${reportId}`;
    if (reportCacheRef.current[cacheKey]) {
      const cachedRep = reportCacheRef.current[cacheKey];
      setActiveReport(cachedRep);
      patchProjectCache(pid, { activeReport: cachedRep });
      return;
    }
    setReportViewLoading(true);
    try {
      const rep = await getReport(pid, reportId);
      reportCacheRef.current[cacheKey] = rep;
      setActiveReport(rep);
      patchProjectCache(pid, { activeReport: rep });
    } catch (e) {
      reportApiError("Failed to load report", e);
    } finally {
      setReportViewLoading(false);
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

  const needProject = (title, content) =>
    !project ? (
      <div className="card empty-card">
        <h2>{title}</h2>
        <p className="muted">Pick a project from the list above, or create one in Project Input.</p>
        <button type="button" className="rerun" onClick={() => setTab("Project Input")}>Go to Project Input</button>
      </div>
    ) : content();

  const renderTab = () => {
    switch (tab) {
      case "Risk Assessment":
        return needProject("Risk Assessment & SWOT Analysis", () => (
          <>
            <EvaluationForm key={project.project_id} project={project} busy={evalBusy} onRun={handleEvaluate} />
            <EvaluationResults project={project} results={results} loading={resultsLoading} />
          </>
        ));
      case "Strategy & Mitigations":
        return needProject("Strategy & Mitigations", () => (
          <>
            <RecommendationsPanel
              project={project} data={recommendations} loading={recLoading} busy={recBusy}
              onGenerate={handleGenerateRecommendations}
              onGoToEvaluation={() => setTab("Risk Assessment")}
            />
            <MitigationsPanel
              project={project} evaluation={results} data={mitigations} loading={mitLoading} busy={mitBusy}
              onGenerate={handleGenerateMitigations}
              onGoToEvaluation={() => setTab("Risk Assessment")}
            />
          </>
        ));
      case "Execution Roadmap":
        return needProject("Execution Roadmap", () => (
          <ExecutionRoadmap
            project={project}
            roadmap={roadmap}
            recCount={recommendations?.recommendations?.length || 0}
            mitCount={mitigations?.mitigation_plans?.length || 0}
            loading={roadmapLoading}
            busy={roadmapBusy}
            onGenerate={handleGenerateRoadmap}
            onGoToStrategy={() => setTab("Strategy & Mitigations")}
          />
        ));
      case "AI Agent":
        return needProject("LangGraph AI Agent", () => (
          <AgentWorkflow project={project} report={agentReport} busy={agentBusy} onRun={handleRunAgent} onNavigate={setTab} />
        ));
      case "Predictions & Warnings":
        return needProject("ML Failure Prediction & Early Warnings", () => (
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
        ));
      case "What-If Simulator":
        return needProject("What-If Risk Simulator", () => (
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
        ));
      case "Reports":
        return needProject("Comprehensive Assessment Reports", () => (
          <ReportsPanel
            project={project}
            reports={reportsList}
            activeReport={activeReport}
            loading={reportsLoading}
            viewLoading={reportViewLoading}
            busy={reportBusy}
            pdfBusyId={pdfBusyId}
            onGenerate={handleGenerateReport}
            onSelectReport={handleSelectReport}
            onDownloadPdf={handleDownloadPdf}
          />
        ));
      default:
        return null;
    }
  };

  const [pageTitle, pageDesc] = PAGE_INFO[tab];

  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">
          
          <div className="brand-text">
            <b>Failure Prediction AI</b>
            <span>Risk Analyzer</span>
          </div>
        </div>

        
        <nav className="nav">
          {TABS.map((t) => (
            <button type="button" key={t} title={t} className={t === tab ? "tab active" : "tab"} onClick={() => setTab(t)}>
              <svg viewBox="0 0 24 24">{ICONS[t]}</svg>
              <span>{t}</span>
            </button>
          ))}
        </nav>

      </aside>

      <main className="main">
        <header className="page-head">
          <h1>{pageTitle}</h1>
          <p>{pageDesc}</p>
        </header>

        {error && (
          <div className="alert">
            <span>{error}</span>
            <button type="button" className="mini" onClick={() => setError("")}>Dismiss</button>
          </div>
        )}

        {tab === "Project Input" ? (
          <div className="layout">
            <ProjectForm
              key={editing ? `edit-${project?.project_id}` : "new"}
              initial={editing ? project : null}
              onSubmit={handleSubmit}
              onCancel={() => setEditing(false)}
              busy={busy}
            />
            <div className="col">
              <ProjectList {...listProps} />
              <div className="card info-card">
                <h3>What you get</h3>
                <ul>
                  <li>Market size, trends and competitor landscape</li>
                  <li>Risk score, feasibility and SWOT analysis</li>
                  <li>Strategy, roadmap and ML failure prediction</li>
                </ul>
              </div>
            </div>
            <div className="span-all col">
              <MarketAnalysis project={project} onReanalyze={handleReanalyze} busy={busy} />
              <CompetitorList project={project} />
            </div>
          </div>
        ) : (
          <div className="stack">
            <ProjectList compact {...listProps} />
            {renderTab()}
          </div>
        )}
      </main>
    </div>
  );
}
