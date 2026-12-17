
import json
import os
from typing import Any, Dict, Optional

import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from assessment_models import (
    ProjectEvaluationRequest,
    RiskAssessmentRequest,
    FeasibilityInput,
    WhatIfRequest,
)

from engines.project_evaluator import evaluate_project
from engines.risk_calculator import calculate_risk
from engines.swot_analyzer import generate_swot
from engines.feasibility_evaluator import evaluate_feasibility
from engines.recommendation_engine import generate_recommendations
from engines.roadmap_engine import generate_execution_roadmap
from engines.workflow_agent import run_agent
from engines.early_warning_engine import generate_early_warnings
from engines.what_if_engine import run_what_if_analysis
from engines.ml_prediction_engine import predict_failure_risk

from services.mitigation_service import generate_mitigation_plans
from database.milestone4_schema import (
    initialize_milestone4_schema,
    save_assessment_inputs,
    get_assessment_inputs,
    save_early_warning_assessment,
    get_latest_early_warning_assessment,
    get_early_warning_history,
)

from database.core_schema import initialize_core_schema
from services.market_intelligence_service import (
    build_market_analysis, save_market_analysis, get_latest_market_analysis,
)
from services.report_service import create_report, list_reports, get_report, get_report_pdf


# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = FastAPI(
    title="Failure Prediction AI - Project Risk Analyzer",
    description=(
        "Backend API for project management, market analysis, "
        "risk assessment, SWOT and feasibility evaluation."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


PROJECT_COLS = [
    "project_id",
    "project_name",
    "project_type",
    "budget",
    "target_market",
    "description",
]


def connect():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise HTTPException(
            status_code=500,
            detail="DATABASE_URL is not configured.",
        )

    return psycopg2.connect(database_url)


# =========================================================
# REQUEST MODELS
# =========================================================

class Project(BaseModel):
    name: str
    email: str
    project_name: str
    project_type: str
    budget: float
    target_market: str
    description: str


class SWOTAnalysisRequest(BaseModel):
    market_analysis: Optional[Dict[str, Any]] = None
    additional_context: Optional[Dict[str, Any]] = None
    risk_assessment: Optional[RiskAssessmentRequest] = None
    use_gemini: bool = False


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def fetch_project(pid: int):
    conn = connect()

    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT project_id, project_name, project_type,
                   budget, target_market, description
            FROM projects
            WHERE project_id = %s
            """,
            (pid,),
        )
        row = cur.fetchone()

    finally:
        conn.close()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    return dict(zip(PROJECT_COLS, row))


def to_dict(value):
    if isinstance(value, dict):
        return value

    if hasattr(value, "model_dump"):
        return value.model_dump()

    if hasattr(value, "dict"):
        return value.dict()

    return value


def json_text(value):
    if value is None:
        return None

    if isinstance(value, (dict, list)):
        return json.dumps(value, default=str)

    return str(value)


def parse_json(value):
    if value is None:
        return None

    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    return value


def get_score(risk_result, key):
    if not isinstance(risk_result, dict):
        return None

    value = risk_result.get(key)

    if value is not None:
        return value

    scores = risk_result.get("risk_scores", {})

    if isinstance(scores, dict):
        return scores.get(key)

    return None


def first_not_none(data, keys):
    """Return the first value that is not None, including zero or False."""
    for key in keys:
        value = data.get(key)
        if value is not None:
            return value

    return None


def generate_project_swot(
    project,
    market_analysis,
    additional_context,
    risk_result,
    use_gemini=False,
):
    return generate_swot(
        project=project,
        market_analysis=market_analysis,
        additional_context=additional_context,
        use_gemini=use_gemini,
        risk_assessment=risk_result,
    )


def invalidate_milestone3_outputs(cur, pid):
    """
    Invalidate recommendations and roadmaps when their source
    assessment data changes.

    Recommendations, mitigations and roadmaps are invalidated because
    their source assessment context may have changed.
    """

    ensure_recommendations_table(cur)
    ensure_mitigation_table(cur)
    ensure_roadmap_table(cur)

    cur.execute(
        "DELETE FROM project_recommendations WHERE project_id = %s",
        (pid,),
    )

    cur.execute(
        "DELETE FROM project_roadmaps WHERE project_id = %s",
        (pid,),
    )
    cur.execute(
        "DELETE FROM mitigation_plans WHERE project_id = %s",
        (pid,),
    )


# =========================================================
# DATABASE TABLE HELPERS
# =========================================================

def ensure_recommendations_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS project_recommendations (
            recommendation_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL
                REFERENCES projects(project_id) ON DELETE CASCADE,
            recommendation_type VARCHAR(50),
            title TEXT NOT NULL,
            description TEXT,
            priority VARCHAR(20),
            source_category VARCHAR(50),
            action_steps JSONB,
            generated_by VARCHAR(30),
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )


def ensure_mitigation_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mitigation_plans (
            mitigation_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL
                REFERENCES projects(project_id) ON DELETE CASCADE,
            risk_id INTEGER NOT NULL
                REFERENCES risk_assessments(risk_id) ON DELETE CASCADE,
            mitigation_strategy TEXT NOT NULL,
            action_steps JSONB NOT NULL DEFAULT '[]'::jsonb,
            expected_impact VARCHAR(20),
            suggested_timeline VARCHAR(30),
            generated_by VARCHAR(30),
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(project_id, risk_id)
        )
        """
    )


def ensure_roadmap_table(cur):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS project_roadmaps (
            roadmap_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL UNIQUE
                REFERENCES projects(project_id) ON DELETE CASCADE,
            roadmap_data JSONB NOT NULL,
            generated_by VARCHAR(30),
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )


# =========================================================
# RISK ASSESSMENT DATABASE OPERATIONS
# =========================================================

def get_risk_priority(score):
    if score is None:
        return "Not specified"

    score = float(score)

    if score < 35:
        return "Low"
    elif score < 65:
        return "Medium"

    return "High"


def save_risk_assessment(
    cur,
    pid,
    risk_result,
    identified_risks=None,
):
    risk_categories = {
        "Financial Risk": "financial_risk",
        "Market Risk": "market_risk",
        "Technical Risk": "technical_risk",
        "Operational Risk": "operational_risk",
        "Competition and Regulatory Risk": (
            "competition_regulatory_risk"
        ),
    }

    # Save category-level risk scores.
    for category_name, result_key in risk_categories.items():
        score = get_score(risk_result, result_key)

        if score is None:
            continue

        cur.execute(
            """
            INSERT INTO risk_assessments (
                project_id,
                risk_category,
                risk_score,
                risk_description,
                priority_level,
                score_type
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                pid,
                category_name,
                score,
                (
                    f"{category_name} score calculated "
                    "by the risk assessment engine."
                ),
                get_risk_priority(score),
                "category",
            ),
        )

    # Save individually identified risks.
    for item in identified_risks or []:
        item = to_dict(item)

        if not isinstance(item, dict):
            continue

        category = item.get("category", "Identified Risk")

        likelihood = item.get("likelihood")
        impact = item.get("impact")

        matrix_score = item.get("risk_matrix_score")

        if (
            matrix_score is None
            and likelihood is not None
            and impact is not None
        ):
            matrix_score = likelihood * impact

        priority = (
            item.get("risk_level")
            or item.get("severity")
            or item.get("priority")
        )

        if priority is None and matrix_score is not None:
            if matrix_score >= 17:
                priority = "Critical"
            elif matrix_score >= 10:
                priority = "High"
            elif matrix_score >= 5:
                priority = "Medium"
            else:
                priority = "Low"

        if priority is None:
            priority = "Not specified"

        description = (
            item.get("description")
            or item.get("risk_description")
            or item.get("title")
            or item.get("name")
            or "Identified project risk"
        )

        cur.execute(
            """
            INSERT INTO risk_assessments (
                project_id,
                risk_category,
                risk_score,
                risk_description,
                priority_level,
                score_type
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                pid,
                category,
                matrix_score,
                description,
                priority,
                "individual",
            ),
        )


def save_swot_analysis(cur, pid, swot_result):
    swot_result = to_dict(swot_result)

    cur.execute(
        """
        INSERT INTO swot_analysis (
            project_id,
            strengths,
            weaknesses,
            opportunities,
            threats
        )
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            pid,
            json_text(swot_result.get("strengths")),
            json_text(swot_result.get("weaknesses")),
            json_text(swot_result.get("opportunities")),
            json_text(swot_result.get("threats")),
        ),
    )


def save_success_prediction(cur, pid, risk_result):
    overall_risk = get_score(
        risk_result,
        "overall_risk_score",
    )

    success_indicator = get_score(
        risk_result,
        "success_potential_indicator",
    )

    if success_indicator is None and overall_risk is not None:
        success_indicator = 100 - float(overall_risk)

    cur.execute(
        """
        INSERT INTO success_predictions (
            project_id,
            success_probability,
            overall_risk_score
        )
        VALUES (%s, %s, %s)
        """,
        (
            pid,
            success_indicator,
            overall_risk,
        ),
    )


def save_feasibility_assessment(cur, pid, feasibility_result):
    feasibility_result = to_dict(feasibility_result)

    if not isinstance(feasibility_result, dict):
        raise ValueError(
            "Feasibility result must be a dictionary."
        )

    # Do not use `or` here. A valid score of 0 must be preserved.
    score = first_not_none(
        feasibility_result,
        [
            "overall_feasibility_score",
            "overall_score",
            "feasibility_score",
            "score",
        ],
    )

    level = first_not_none(
        feasibility_result,
        [
            "feasibility_level",
            "overall_feasibility",
            "feasibility_status",
            "status",
        ],
    )

    completeness = first_not_none(
        feasibility_result,
        [
            "assessment_completeness",
            "completeness",
        ],
    )

    cur.execute(
        """
        INSERT INTO feasibility_assessments (
            project_id,
            feasibility_score,
            feasibility_level,
            completeness,
            assessment_details
        )
        VALUES (%s, %s, %s, %s, %s::jsonb)
        """,
        (
            pid,
            score,
            level,
            completeness,
            json.dumps(feasibility_result, default=str),
        ),
    )


# =========================================================
# SAVE COMBINED EVALUATION
# =========================================================

def save_milestone2_results(
    pid,
    risk_result,
    swot_result,
    feasibility_result,
    ratings,
    identified_risks=None,
):
    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute("DELETE FROM mitigation_plans WHERE project_id = %s", (pid,))
        cur.execute(
            """
            DELETE FROM risk_assessments
            WHERE project_id = %s
            """,
            (pid,),
        )

        save_risk_assessment(
            cur,
            pid,
            risk_result,
            identified_risks,
        )

        save_assessment_inputs(cur, pid, ratings)
        save_swot_analysis(cur, pid, swot_result)
        save_success_prediction(cur, pid, risk_result)

        save_feasibility_assessment(
            cur,
            pid,
            feasibility_result,
        )

        invalidate_milestone3_outputs(cur, pid)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/")
def read_root():
    try:
        conn = connect()
        conn.close()

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to connect to the database.",
        )

    return {
        "message": "Welcome to Failure Prediction AI API",
        "database": "Connected",
        "status": "Running",
    }


# =========================================================
# PROJECT MANAGEMENT
# =========================================================

@app.post("/projects", status_code=201)
def add_project(p: Project, request: Request):
    if (
        p.budget <= 0
        or "@" not in p.email
        or len(p.description) < 10
    ):
        raise HTTPException(
            status_code=400,
            detail="Check email, budget and description.",
        )

    conn = connect()

    try:
        cur = conn.cursor()

        authenticated_user_id = getattr(request.state, "user_id", None)
        if authenticated_user_id is not None:
            user_id = authenticated_user_id
        else:
            # Backward-compatible development flow for the existing frontend.
            cur.execute(
                "INSERT INTO users (name, email) VALUES (%s, %s) ON CONFLICT DO NOTHING RETURNING user_id",
                (p.name.strip(), p.email.strip().lower()),
            )
            inserted = cur.fetchone()
            if inserted:
                user_id = inserted[0]
            else:
                cur.execute("SELECT user_id FROM users WHERE LOWER(email) = %s", (p.email.strip().lower(),))
                existing = cur.fetchone()
                if not existing:
                    raise RuntimeError("Unable to resolve the project owner account.")
                user_id = existing[0]

        cur.execute(
            """
            INSERT INTO projects (
                user_id,
                project_name,
                project_type,
                budget,
                target_market,
                description
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING project_id
            """,
            (
                user_id,
                p.project_name,
                p.project_type,
                p.budget,
                p.target_market,
                p.description,
            ),
        )

        project_id = cur.fetchone()[0]
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return {
        "message": "Project created successfully",
        "project_id": project_id,
    }


@app.get("/projects")
def list_projects(request: Request):
    conn = connect()

    try:
        cur = conn.cursor()

        user_id = getattr(request.state, "user_id", None)
        if user_id is None:
            cur.execute(
                """SELECT project_id, project_name, project_type, budget, target_market, description
                   FROM projects ORDER BY project_id DESC"""
            )
        else:
            cur.execute(
                """SELECT project_id, project_name, project_type, budget, target_market, description
                   FROM projects WHERE user_id = %s ORDER BY project_id DESC""",
                (user_id,),
            )

        rows = cur.fetchall()

    finally:
        conn.close()

    return [
        dict(zip(PROJECT_COLS, row))
        for row in rows
    ]


@app.get("/projects/{pid}")
def get_project(pid: int):
    return fetch_project(pid)


@app.put("/projects/{pid}")
def update_project(pid: int, p: Project, request: Request):
    if (
        p.budget <= 0
        or "@" not in p.email
        or len(p.description) < 10
    ):
        raise HTTPException(
            status_code=400,
            detail="Check email, budget and description.",
        )

    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            SELECT user_id
            FROM projects
            WHERE project_id = %s
            """,
            (pid,),
        )

        row = cur.fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        user_id = row[0]

        if getattr(request.state, "user_id", None) is None:
            cur.execute(
                "UPDATE users SET name = %s, email = %s WHERE user_id = %s",
                (p.name.strip(), p.email.strip().lower(), user_id),
            )

        cur.execute(
            """
            UPDATE projects
            SET project_name = %s,
                project_type = %s,
                budget = %s,
                target_market = %s,
                description = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE project_id = %s
            """,
            (
                p.project_name,
                p.project_type,
                p.budget,
                p.target_market,
                p.description,
                pid,
            ),
        )

        conn.commit()

    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(status_code=409, detail="That email address is already associated with another account.")
    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return {
        "message": "Project updated successfully",
        "project_id": pid,
    }


@app.delete("/projects/{pid}")
def delete_project(pid: int):
    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            "SELECT project_id FROM projects WHERE project_id = %s",
            (pid,),
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        # Explicit child cleanup also supports legacy databases whose foreign
        # keys were created without ON DELETE CASCADE.
        for table in (
            "mitigation_plans", "project_recommendations", "project_roadmaps",
            "assessment_reports", "market_analysis_reports", "early_warning_assessments",
            "failure_predictions", "project_assessment_inputs", "feasibility_assessments",
            "competitor_analysis", "swot_analysis", "success_predictions", "risk_assessments",
        ):
            cur.execute(f"DELETE FROM {table} WHERE project_id = %s", (pid,))
        cur.execute("DELETE FROM projects WHERE project_id = %s", (pid,))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return {
        "message": "Project deleted successfully",
        "project_id": pid,
    }


# =========================================================
# MARKET AND COMPETITOR ANALYSIS
# =========================================================

@app.post("/projects/{pid}/market-analysis")
def market_analysis(pid: int):
    project = fetch_project(pid)

    try:
        result = build_market_analysis(project)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Market analysis failed: {str(exc)}")

    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            "DELETE FROM competitor_analysis WHERE project_id = %s",
            (pid,),
        )

        for competitor in result["competitors"]:
            cur.execute(
                """
                INSERT INTO competitor_analysis (
                    project_id,
                    competitor_name,
                    market_position,
                    market_share,
                    revenue,
                    growth,
                    competitive_risk
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    pid,
                    competitor["name"],
                    competitor["type"],
                    competitor["market_share"],
                    competitor["revenue"],
                    competitor["growth"],
                    competitor["risk"],
                ),
            )

        save_market_analysis(cur, pid, result)
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return result


@app.get("/projects/{pid}/market-analysis")
def get_market_analysis(pid: int):
    fetch_project(pid)

    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            SELECT competitor_name,
                   market_position,
                   market_share,
                   revenue,
                   growth,
                   competitive_risk
            FROM competitor_analysis
            WHERE project_id = %s
            """,
            (pid,),
        )

        rows = cur.fetchall()

    finally:
        conn.close()

    conn2 = connect()
    try:
        saved = get_latest_market_analysis(conn2.cursor(), pid)
    finally:
        conn2.close()
    return {
        "project_id": pid,
        "tam": saved.get("tam") if saved else None,
        "sam": saved.get("sam") if saved else None,
        "som": saved.get("som") if saved else None,
        "trends": saved.get("trends", []) if saved else [],
        "industry_insights": saved.get("industry_insights", []) if saved else [],
        "source_metadata": saved.get("source_metadata", {}) if saved else {},
        "competitors": [
            {"name": row[0], "type": row[1], "market_share": row[2],
             "revenue": row[3], "growth": row[4], "risk": row[5]}
            for row in rows
        ],
    }


# =========================================================
# MILESTONE 2: INDIVIDUAL ASSESSMENTS
# =========================================================

@app.post("/projects/{pid}/risk-assessment")
def run_risk_assessment(
    pid: int,
    request: RiskAssessmentRequest,
):
    project = fetch_project(pid)

    try:
        result = calculate_risk(request)

        conn = connect()

        try:
            cur = conn.cursor()

            cur.execute("DELETE FROM mitigation_plans WHERE project_id = %s", (pid,))
            cur.execute(
                "DELETE FROM risk_assessments WHERE project_id = %s",
                (pid,),
            )

            save_risk_assessment(
                cur,
                pid,
                result,
                request.identified_risks,
            )

            save_assessment_inputs(
                cur,
                pid,
                request.ratings,
            )

            save_success_prediction(cur, pid, result)
            invalidate_milestone3_outputs(cur, pid)

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "risk_assessment": result,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Risk assessment failed: {str(exc)}",
        )


@app.post("/projects/{pid}/swot-analysis")
def run_swot_analysis(
    pid: int,
    request: SWOTAnalysisRequest,
):
    project = fetch_project(pid)

    try:
        risk_result = None

        if request.risk_assessment:
            risk_result = calculate_risk(request.risk_assessment)

        result = generate_project_swot(
            project=project,
            market_analysis=request.market_analysis,
            additional_context=request.additional_context,
            risk_result=risk_result,
            use_gemini=request.use_gemini,
        )

        conn = connect()

        try:
            cur = conn.cursor()

            save_swot_analysis(cur, pid, result)
            invalidate_milestone3_outputs(cur, pid)

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "swot_analysis": result,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"SWOT analysis failed: {str(exc)}",
        )


@app.post("/projects/{pid}/feasibility")
def run_feasibility_assessment(
    pid: int,
    request: FeasibilityInput,
):
    project = fetch_project(pid)

    try:
        result = evaluate_feasibility(request)

        conn = connect()

        try:
            cur = conn.cursor()

            save_feasibility_assessment(cur, pid, result)
            invalidate_milestone3_outputs(cur, pid)

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "feasibility_assessment": result,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Feasibility assessment failed: {str(exc)}",
        )


# =========================================================
# MILESTONE 2: COMBINED PROJECT EVALUATION
# =========================================================

@app.post("/projects/{pid}/evaluate")
def run_project_evaluation(
    pid: int,
    request: ProjectEvaluationRequest,
):
    project = fetch_project(pid)

    try:
        risk_request = RiskAssessmentRequest(
            ratings=request.ratings,
            identified_risks=request.identified_risks,
        )

        risk_result = to_dict(calculate_risk(risk_request))

        swot_result = generate_project_swot(
            project=project,
            market_analysis=request.market_analysis,
            additional_context=request.additional_context,
            risk_result=risk_result,
            use_gemini=request.use_gemini,
        )

        swot_result = to_dict(swot_result)

        feasibility_result = to_dict(
            evaluate_feasibility(request.feasibility)
        )

        save_milestone2_results(
            pid=pid,
            risk_result=risk_result,
            swot_result=swot_result,
            feasibility_result=feasibility_result,
            ratings=request.ratings,
            identified_risks=request.identified_risks,
        )

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "risk_assessment": risk_result,
            "swot_analysis": swot_result,
            "feasibility_assessment": feasibility_result,
            "evaluation_status": "Completed",
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Project evaluation failed: {str(exc)}",
        )


# =========================================================
# RETRIEVE SAVED ASSESSMENT INPUTS
# =========================================================

@app.get("/projects/{pid}/assessment-inputs")
def retrieve_assessment_inputs(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ratings = get_assessment_inputs(cur, pid)

    finally:
        conn.close()

    if ratings is None:
        raise HTTPException(
            status_code=404,
            detail="No saved assessment inputs found for this project.",
        )

    return {
        "project_id": pid,
        "project_name": project["project_name"],
        "assessment_inputs": ratings,
    }


# =========================================================
# RETRIEVE SAVED PROJECT EVALUATION RESULTS
# =========================================================

@app.get(
    "/projects/{pid}/evaluation-results",
    summary="Get Project Evaluation Results",
    description=(
        "Retrieve saved risk assessment, SWOT analysis, "
        "success-potential indicator and feasibility assessment."
    ),
)
def get_evaluation_results(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            SELECT risk_category,
                   risk_score,
                   risk_description,
                   priority_level,
                   score_type
            FROM risk_assessments
            WHERE project_id = %s
            ORDER BY risk_id DESC
            """,
            (pid,),
        )
        risk_rows = cur.fetchall()

        cur.execute(
            """
            SELECT strengths,
                   weaknesses,
                   opportunities,
                   threats,
                   generated_at
            FROM swot_analysis
            WHERE project_id = %s
            ORDER BY generated_at DESC, swot_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        swot_row = cur.fetchone()

        cur.execute(
            """
            SELECT success_probability,
                   overall_risk_score,
                   prediction_date
            FROM success_predictions
            WHERE project_id = %s
            ORDER BY prediction_date DESC, prediction_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        prediction_row = cur.fetchone()

        cur.execute(
            """
            SELECT feasibility_score,
                   feasibility_level,
                   completeness,
                   assessment_details,
                   assessed_at
            FROM feasibility_assessments
            WHERE project_id = %s
            ORDER BY assessed_at DESC, feasibility_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        feasibility_row = cur.fetchone()

    finally:
        conn.close()

    if (
        not risk_rows
        and not swot_row
        and not prediction_row
        and not feasibility_row
    ):
        raise HTTPException(
            status_code=404,
            detail="No evaluation results found for this project.",
        )

    risk_results = [
        {
            "risk_category": row[0],
            "risk_score": float(row[1]) if row[1] is not None else None,
            "risk_description": row[2],
            "priority_level": row[3],
            "score_type": row[4],
        }
        for row in risk_rows
    ]

    swot_results = None

    if swot_row:
        swot_results = {
            "strengths": parse_json(swot_row[0]),
            "weaknesses": parse_json(swot_row[1]),
            "opportunities": parse_json(swot_row[2]),
            "threats": parse_json(swot_row[3]),
            "generated_at": swot_row[4],
        }

    success_prediction = None

    if prediction_row:
        success_prediction = {
            "success_potential_indicator": (
                float(prediction_row[0])
                if prediction_row[0] is not None
                else None
            ),
            "overall_risk_score": (
                float(prediction_row[1])
                if prediction_row[1] is not None
                else None
            ),
            "prediction_date": prediction_row[2],
            "note": (
                "The success-potential indicator is calculated "
                "from the risk score. It is not a trained ML probability."
            ),
        }

    feasibility_assessment = None

    if feasibility_row:
        feasibility_assessment = {
            "feasibility_score": (
                float(feasibility_row[0])
                if feasibility_row[0] is not None
                else None
            ),
            "feasibility_level": feasibility_row[1],
            "completeness": (
                float(feasibility_row[2])
                if feasibility_row[2] is not None
                else None
            ),
            "assessment_details": parse_json(feasibility_row[3]),
            "assessed_at": feasibility_row[4],
        }

    return {
        "project_id": pid,
        "project_name": project["project_name"],
        "risk_assessment": risk_results,
        "swot_analysis": swot_results,
        "success_prediction": success_prediction,
        "feasibility_assessment": feasibility_assessment,
    }


# =========================================================
# MILESTONE 3: PROJECT RECOMMENDATIONS
# =========================================================

@app.post("/projects/{pid}/recommendations")
def create_project_recommendations(
    pid: int,
    use_gemini: bool = True,
):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ensure_recommendations_table(cur)
        ensure_roadmap_table(cur)

        cur.execute(
            """
            SELECT risk_category, risk_score, risk_description,
                   priority_level, score_type
            FROM risk_assessments
            WHERE project_id = %s
            ORDER BY risk_id DESC
            """,
            (pid,),
        )
        risk_rows = cur.fetchall()

        category_mapping = {
            "Financial Risk": "financial_risk",
            "Market Risk": "market_risk",
            "Technical Risk": "technical_risk",
            "Operational Risk": "operational_risk",
            "Competition and Regulatory Risk": (
                "competition_regulatory_risk"
            ),
        }

        category_scores = {}
        identified_risks = []

        for category, score, description, priority, score_type in risk_rows:
            if score_type == "category":
                key = category_mapping.get(category)

                if key and score is not None:
                    category_scores[key] = float(score)

            elif score_type == "individual":
                identified_risks.append({
                    "title": description,
                    "description": description,
                    "category": category,
                    "risk_matrix_score": (
                        float(score) if score is not None else None
                    ),
                    "risk_level": priority,
                })

        cur.execute(
            """
            SELECT success_probability, overall_risk_score
            FROM success_predictions
            WHERE project_id = %s
            ORDER BY prediction_date DESC, prediction_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        prediction_row = cur.fetchone()

        overall_risk = (
            float(prediction_row[1])
            if prediction_row and prediction_row[1] is not None
            else None
        )

        success_indicator = (
            float(prediction_row[0])
            if prediction_row and prediction_row[0] is not None
            else None
        )

        risk_level = None

        if overall_risk is not None:
            if overall_risk < 35:
                risk_level = "Low"
            elif overall_risk < 65:
                risk_level = "Medium"
            else:
                risk_level = "High"

        risk_assessment = {
            "category_scores": category_scores,
            "overall_risk_score": overall_risk,
            "risk_level": risk_level,
            "success_potential_indicator": success_indicator,
            "identified_risks": identified_risks,
            "risk_contributors": [],
        }

        cur.execute(
            """
            SELECT strengths, weaknesses, opportunities, threats
            FROM swot_analysis
            WHERE project_id = %s
            ORDER BY generated_at DESC, swot_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        swot_row = cur.fetchone()

        swot_analysis = None

        if swot_row:
            swot_analysis = {
                "strengths": parse_json(swot_row[0]),
                "weaknesses": parse_json(swot_row[1]),
                "opportunities": parse_json(swot_row[2]),
                "threats": parse_json(swot_row[3]),
            }

        cur.execute(
            """
            SELECT assessment_details
            FROM feasibility_assessments
            WHERE project_id = %s
            ORDER BY assessed_at DESC, feasibility_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        feasibility_row = cur.fetchone()

        feasibility_assessment = (
            parse_json(feasibility_row[0])
            if feasibility_row
            else None
        )

        if (
            not risk_rows
            and not swot_analysis
            and not feasibility_assessment
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Complete at least one risk, SWOT, or feasibility "
                    "assessment before generating recommendations."
                ),
            )

        project_context = {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "project_type": project.get("project_type"),
            "budget": project.get("budget"),
            "target_market": project.get("target_market"),
            "description": project.get("description"),
        }

        result = generate_recommendations(
            project_context=project_context,
            risk_assessment=risk_assessment,
            swot_analysis=swot_analysis or {},
            feasibility_assessment=feasibility_assessment or {},
            use_gemini=use_gemini,
        )

        recommendations = result.get("recommendations", [])
        generated_by = result.get("generated_by", "Rule-based")

        cur.execute(
            "DELETE FROM project_recommendations WHERE project_id = %s",
            (pid,),
        )

        for item in recommendations:
            cur.execute(
                """
                INSERT INTO project_recommendations (
                    project_id,
                    recommendation_type,
                    title,
                    description,
                    priority,
                    source_category,
                    action_steps,
                    generated_by
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                """,
                (
                    pid,
                    item.get("recommendation_type"),
                    item.get("title", "Project recommendation"),
                    item.get("description", ""),
                    item.get("priority", "Medium"),
                    item.get("source_category"),
                    json.dumps(item.get("action_steps", []), default=str),
                    generated_by,
                ),
            )

        # The old roadmap may reference the previous recommendations.
        cur.execute(
            "DELETE FROM project_roadmaps WHERE project_id = %s",
            (pid,),
        )

        conn.commit()

        high_count = sum(
            1 for item in recommendations
            if str(item.get("priority", "")).lower() == "high"
        )

        medium_count = sum(
            1 for item in recommendations
            if str(item.get("priority", "")).lower() == "medium"
        )

        low_count = sum(
            1 for item in recommendations
            if str(item.get("priority", "")).lower() == "low"
        )

        return {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_recommendations": len(recommendations),
            "high_priority": high_count,
            "medium_priority": medium_count,
            "low_priority": low_count,
            "generated_by": generated_by,
            "recommendations": recommendations,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as exc:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Recommendation generation failed: {str(exc)}",
        )

    finally:
        conn.close()


@app.get("/projects/{pid}/recommendations")
def get_project_recommendations(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ensure_recommendations_table(cur)

        cur.execute(
            """
            SELECT recommendation_id,
                   recommendation_type,
                   title,
                   description,
                   priority,
                   source_category,
                   action_steps,
                   generated_by,
                   generated_at
            FROM project_recommendations
            WHERE project_id = %s
            ORDER BY
                CASE LOWER(priority)
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    ELSE 3
                END,
                recommendation_id
            """,
            (pid,),
        )

        rows = cur.fetchall()

        recommendations = [
            {
                "recommendation_id": row[0],
                "recommendation_type": row[1],
                "title": row[2],
                "description": row[3],
                "priority": row[4],
                "source_category": row[5],
                "action_steps": row[6],
                "generated_by": row[7],
                "generated_at": row[8],
            }
            for row in rows
        ]

        return {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_recommendations": len(recommendations),
            "recommendations": recommendations,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve recommendations: {str(exc)}",
        )

    finally:
        conn.close()


# =========================================================
# MILESTONE 3: RISK MITIGATION
# =========================================================

@app.post("/projects/{pid}/mitigations")
def create_project_mitigations(
    pid: int,
    use_gemini: bool = True,
):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ensure_mitigation_table(cur)
        ensure_roadmap_table(cur)

        cur.execute(
            """
            SELECT risk_id,
                   risk_category,
                   risk_score,
                   risk_description,
                   priority_level
            FROM risk_assessments
            WHERE project_id = %s
              AND score_type = 'individual'
            ORDER BY
                CASE LOWER(priority_level)
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                risk_id
            """,
            (pid,),
        )

        risk_rows = cur.fetchall()

        if not risk_rows:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No individually identified risks found. "
                    "Complete a risk assessment with identified risks first."
                ),
            )

        risks = []

        for risk_id, category, score, description, priority in risk_rows:
            risks.append({
                "risk_id": risk_id,
                "title": description,
                "description": description,
                "category": category,
                "risk_score": (
                    float(score) if score is not None else None
                ),
                "priority": priority,
            })

        project_context = {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "project_type": project.get("project_type"),
            "budget": project.get("budget"),
            "target_market": project.get("target_market"),
            "description": project.get("description"),
        }

        result = generate_mitigation_plans(
            project_context=project_context,
            risks=risks,
            use_gemini=use_gemini,
        )

        plans = result.get("mitigation_plans", [])

        cur.execute(
            "DELETE FROM mitigation_plans WHERE project_id = %s",
            (pid,),
        )

        for item in plans:
            cur.execute(
                """
                INSERT INTO mitigation_plans (
                    project_id,
                    risk_id,
                    mitigation_strategy,
                    action_steps,
                    expected_impact,
                    suggested_timeline,
                    generated_by
                )
                VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s)
                """,
                (
                    pid,
                    item.get("risk_id"),
                    item.get("mitigation_strategy"),
                    json.dumps(item.get("action_steps", []), default=str),
                    item.get("expected_impact"),
                    item.get("suggested_timeline"),
                    item.get("generated_by", "Rule-based"),
                ),
            )

        # The previous roadmap may contain tasks from old mitigation plans.
        cur.execute(
            "DELETE FROM project_roadmaps WHERE project_id = %s",
            (pid,),
        )

        conn.commit()

        return {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_risks": result["total_risks"],
            "total_mitigation_plans": result["total_mitigation_plans"],
            "gemini_generated": result["gemini_generated"],
            "fallback_generated": result["fallback_generated"],
            "generated_by": result["generated_by"],
            "mitigation_plans": plans,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as exc:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Mitigation plan generation failed: {str(exc)}",
        )

    finally:
        conn.close()


@app.get("/projects/{pid}/mitigations")
def get_project_mitigations(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ensure_mitigation_table(cur)

        cur.execute(
            """
            SELECT mitigation_id,
                   risk_id,
                   mitigation_strategy,
                   action_steps,
                   expected_impact,
                   suggested_timeline,
                   generated_by,
                   generated_at
            FROM mitigation_plans
            WHERE project_id = %s
            ORDER BY
                CASE LOWER(expected_impact)
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    ELSE 3
                END,
                mitigation_id
            """,
            (pid,),
        )

        rows = cur.fetchall()

        plans = [
            {
                "mitigation_id": row[0],
                "risk_id": row[1],
                "mitigation_strategy": row[2],
                "action_steps": row[3],
                "expected_impact": row[4],
                "suggested_timeline": row[5],
                "generated_by": row[6],
                "generated_at": row[7],
            }
            for row in rows
        ]

        return {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_mitigation_plans": len(plans),
            "mitigation_plans": plans,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve mitigation plans: {str(exc)}",
        )

    finally:
        conn.close()


# =========================================================
# MILESTONE 3: PROJECT EXECUTION ROADMAP
# =========================================================

@app.post("/projects/{pid}/roadmap")
def create_project_roadmap(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        ensure_recommendations_table(cur)
        ensure_mitigation_table(cur)
        ensure_roadmap_table(cur)

        cur.execute(
            """
            SELECT recommendation_id,
                   recommendation_type,
                   title,
                   description,
                   priority,
                   source_category,
                   action_steps
            FROM project_recommendations
            WHERE project_id = %s
            ORDER BY
                CASE LOWER(priority)
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                recommendation_id
            """,
            (pid,),
        )

        recommendation_rows = cur.fetchall()

        recommendations = [
            {
                "recommendation_id": row[0],
                "recommendation_type": row[1],
                "title": row[2],
                "description": row[3],
                "priority": row[4],
                "source_category": row[5],
                "action_steps": parse_json(row[6]) or [],
            }
            for row in recommendation_rows
        ]

        cur.execute(
            """
            SELECT mp.mitigation_id,
                   mp.risk_id,
                   mp.mitigation_strategy,
                   mp.action_steps,
                   ra.priority_level
            FROM mitigation_plans mp
            LEFT JOIN risk_assessments ra
                ON mp.risk_id = ra.risk_id
            WHERE mp.project_id = %s
            ORDER BY
                CASE LOWER(ra.priority_level)
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                mp.mitigation_id
            """,
            (pid,),
        )

        mitigation_rows = cur.fetchall()

        mitigation_plans = [
            {
                "mitigation_id": row[0],
                "risk_id": row[1],
                "mitigation_strategy": row[2],
                "action_steps": parse_json(row[3]) or [],
                "risk_priority": row[4],
            }
            for row in mitigation_rows
        ]

        if not recommendations and not mitigation_plans:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No saved recommendations or mitigation plans found. "
                    "Generate recommendations or mitigation plans first."
                ),
            )

        project_context = {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "project_type": project.get("project_type"),
            "budget": project.get("budget"),
            "target_market": project.get("target_market"),
            "description": project.get("description"),
        }

        roadmap = generate_execution_roadmap(
            project_context=project_context,
            recommendations=recommendations,
            mitigation_plans=mitigation_plans,
        )

        if roadmap["total_tasks"] == 0:
            raise HTTPException(
                status_code=400,
                detail="No actionable tasks could be generated for this project.",
            )

        cur.execute(
            """
            INSERT INTO project_roadmaps (
                project_id,
                roadmap_data,
                generated_by,
                generated_at,
                updated_at
            )
            VALUES (%s, %s::jsonb, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT (project_id)
            DO UPDATE SET
                roadmap_data = EXCLUDED.roadmap_data,
                generated_by = EXCLUDED.generated_by,
                generated_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            RETURNING roadmap_id, generated_at
            """,
            (
                pid,
                json.dumps(roadmap, default=str),
                roadmap["generated_by"],
            ),
        )

        saved_row = cur.fetchone()
        conn.commit()

        return {
            "roadmap_id": saved_row[0],
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_phases": roadmap["total_phases"],
            "total_tasks": roadmap["total_tasks"],
            "priority_summary": roadmap["priority_summary"],
            "generated_by": roadmap["generated_by"],
            "generated_at": saved_row[1],
            "phases": roadmap["phases"],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as exc:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Execution roadmap generation failed: {str(exc)}",
        )

    finally:
        conn.close()


@app.get("/projects/{pid}/roadmap")
def get_project_roadmap(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()
        ensure_roadmap_table(cur)

        cur.execute(
            """
            SELECT roadmap_id,
                   roadmap_data,
                   generated_by,
                   generated_at,
                   updated_at
            FROM project_roadmaps
            WHERE project_id = %s
            """,
            (pid,),
        )

        row = cur.fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="No execution roadmap found for this project.",
            )

        roadmap = parse_json(row[1]) or {}

        return {
            "roadmap_id": row[0],
            "project_id": pid,
            "project_name": project.get("project_name"),
            "total_phases": roadmap.get("total_phases", 0),
            "total_tasks": roadmap.get("total_tasks", 0),
            "priority_summary": roadmap.get("priority_summary", {}),
            "generated_by": row[2],
            "generated_at": row[3],
            "updated_at": row[4],
            "phases": roadmap.get("phases", []),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not retrieve execution roadmap: {str(exc)}",
        )

    finally:
        conn.close()


# =========================================================
# MILESTONE 3: LANGGRAPH AGENT WORKFLOW
# =========================================================

def load_agent_inputs(pid, project):
    category_mapping = {
        "Financial Risk": "financial_risk",
        "Market Risk": "market_risk",
        "Technical Risk": "technical_risk",
        "Operational Risk": "operational_risk",
        "Competition and Regulatory Risk": (
            "competition_regulatory_risk"
        ),
    }

    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            SELECT risk_id, risk_category, risk_score,
                   risk_description, priority_level, score_type
            FROM risk_assessments
            WHERE project_id = %s
            ORDER BY risk_id
            """,
            (pid,),
        )
        risk_rows = cur.fetchall()

        cur.execute(
            """
            SELECT success_probability, overall_risk_score
            FROM success_predictions
            WHERE project_id = %s
            ORDER BY prediction_date DESC, prediction_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        prediction_row = cur.fetchone()

        cur.execute(
            """
            SELECT strengths, weaknesses, opportunities, threats
            FROM swot_analysis
            WHERE project_id = %s
            ORDER BY generated_at DESC, swot_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        swot_row = cur.fetchone()

        cur.execute(
            """
            SELECT assessment_details
            FROM feasibility_assessments
            WHERE project_id = %s
            ORDER BY assessed_at DESC, feasibility_id DESC
            LIMIT 1
            """,
            (pid,),
        )
        feasibility_row = cur.fetchone()

        cur.execute(
            """
            SELECT competitor_name, market_position, market_share,
                   revenue, growth, competitive_risk
            FROM competitor_analysis
            WHERE project_id = %s
            """,
            (pid,),
        )
        competitor_rows = cur.fetchall()

        assessment_inputs = get_assessment_inputs(cur, pid)

    finally:
        conn.close()

    category_scores = {}
    identified_risks = []
    individual_risks = []

    for (
        risk_id,
        category,
        score,
        description,
        priority,
        score_type,
    ) in risk_rows:

        score = float(score) if score is not None else None

        if score_type == "category":
            key = category_mapping.get(category)

            if key and score is not None:
                category_scores[key] = score

        elif score_type == "individual":
            identified_risks.append({
                "title": description,
                "description": description,
                "category": category,
                "risk_matrix_score": score,
                "risk_level": priority,
            })

            individual_risks.append({
                "risk_id": risk_id,
                "title": description,
                "description": description,
                "category": category,
                "risk_score": score,
                "priority": priority,
            })

    overall_risk = (
        float(prediction_row[1])
        if prediction_row and prediction_row[1] is not None
        else None
    )

    success_indicator = (
        float(prediction_row[0])
        if prediction_row and prediction_row[0] is not None
        else None
    )

    risk_level = None

    if overall_risk is not None:
        if overall_risk < 35:
            risk_level = "Low"
        elif overall_risk < 65:
            risk_level = "Medium"
        else:
            risk_level = "High"

    swot_analysis = {}

    if swot_row:
        swot_analysis = {
            "strengths": parse_json(swot_row[0]),
            "weaknesses": parse_json(swot_row[1]),
            "opportunities": parse_json(swot_row[2]),
            "threats": parse_json(swot_row[3]),
        }

    return {
        "project_context": {
            "project_id": pid,
            "project_name": project.get("project_name"),
            "project_type": project.get("project_type"),
            "budget": project.get("budget"),
            "target_market": project.get("target_market"),
            "description": project.get("description"),
        },
        "assessment_inputs": assessment_inputs,
        "risk_assessment": {
            "category_scores": category_scores,
            "overall_risk_score": overall_risk,
            "risk_level": risk_level,
            "success_potential_indicator": success_indicator,
            "identified_risks": identified_risks,
            "risk_contributors": [],
        },
        "individual_risks": individual_risks,
        "swot_analysis": swot_analysis,
        "feasibility_assessment": (
            parse_json(feasibility_row[0])
            if feasibility_row
            else {}
        ) or {},
        "competitors": [
            {
                "name": row[0],
                "type": row[1],
                "market_share": row[2],
                "revenue": row[3],
                "growth": row[4],
                "risk": row[5],
            }
            for row in competitor_rows
        ],
    }


def save_agent_outputs(pid, report):
    conn = connect()

    try:
        cur = conn.cursor()

        ensure_recommendations_table(cur)
        ensure_mitigation_table(cur)
        ensure_roadmap_table(cur)

        cur.execute(
            "DELETE FROM project_recommendations WHERE project_id = %s",
            (pid,),
        )

        for item in report["recommendations"]:
            cur.execute(
                """
                INSERT INTO project_recommendations (
                    project_id, recommendation_type, title, description,
                    priority, source_category, action_steps, generated_by
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                """,
                (
                    pid,
                    item.get("recommendation_type"),
                    item.get("title", "Project recommendation"),
                    item.get("description", ""),
                    item.get("priority", "Medium"),
                    item.get("source_category"),
                    json.dumps(item.get("action_steps", []), default=str),
                    report["recommendation_source"],
                ),
            )

        cur.execute(
            "DELETE FROM mitigation_plans WHERE project_id = %s",
            (pid,),
        )

        for plan in report["mitigation_plans"]:
            cur.execute(
                """
                INSERT INTO mitigation_plans (
                    project_id, risk_id, mitigation_strategy, action_steps,
                    expected_impact, suggested_timeline, generated_by
                )
                VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s)
                """,
                (
                    pid,
                    plan.get("risk_id"),
                    plan.get("mitigation_strategy"),
                    json.dumps(plan.get("action_steps", []), default=str),
                    plan.get("expected_impact"),
                    plan.get("suggested_timeline"),
                    plan.get("generated_by", "Rule-based"),
                ),
            )

        roadmap = report["roadmap"]

        if roadmap["total_tasks"] > 0:
            cur.execute(
                """
                INSERT INTO project_roadmaps (
                    project_id, roadmap_data, generated_by,
                    generated_at, updated_at
                )
                VALUES (%s, %s::jsonb, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ON CONFLICT (project_id)
                DO UPDATE SET
                    roadmap_data = EXCLUDED.roadmap_data,
                    generated_by = EXCLUDED.generated_by,
                    generated_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    pid,
                    json.dumps(roadmap, default=str),
                    roadmap["generated_by"],
                ),
            )
        else:
            # Prevent an old roadmap from remaining after new agent output.
            cur.execute(
                "DELETE FROM project_roadmaps WHERE project_id = %s",
                (pid,),
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


@app.post("/projects/{pid}/agent-analysis")
def run_agent_analysis(
    pid: int,
    use_gemini: bool = True,
):
    project = fetch_project(pid)

    try:
        inputs = load_agent_inputs(pid, project)
        report = run_agent(inputs, use_gemini=use_gemini)
        save_agent_outputs(pid, report)

        return report

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Agent workflow failed: {str(exc)}",
        )


# =========================================================
# MILESTONE 4: DATABASE INITIALIZATION
# =========================================================

@app.on_event("startup")
def initialize_database():
    conn = connect()

    try:
        initialize_core_schema(conn)
        initialize_milestone4_schema(conn)
        with conn.cursor() as cur:
            ensure_recommendations_table(cur)
            ensure_mitigation_table(cur)
            ensure_roadmap_table(cur)
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =========================================================
# MILESTONE 4: ML FAILURE PREDICTION
# =========================================================

@app.post("/projects/{pid}/failure-prediction")
def generate_failure_prediction(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        assessment_inputs = get_assessment_inputs(cur, pid)

        if assessment_inputs is None:
            raise HTTPException(
                status_code=404,
                detail="No saved assessment inputs found for this project.",
            )

        prediction = predict_failure_risk(assessment_inputs)

        cur.execute(
            """
            INSERT INTO failure_predictions (
                project_id,
                predicted_risk_level,
                model_confidence,
                class_probabilities,
                assessment_inputs,
                model_type,
                label_source
            )
            VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s)
            RETURNING prediction_id, predicted_at
            """,
            (
                pid,
                prediction["predicted_risk_level"],
                prediction["model_confidence"],
                json.dumps(prediction["class_probabilities"]),
                json.dumps(assessment_inputs),
                prediction["model_type"],
                prediction["label_source"],
            ),
        )

        saved_prediction = cur.fetchone()
        conn.commit()

        return {
            "prediction_id": saved_prediction[0],
            "project_id": pid,
            "project_name": project["project_name"],
            "assessment_inputs": assessment_inputs,
            "prediction": prediction,
            "predicted_at": saved_prediction[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception:
        conn.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to generate or save the failure prediction.",
        )

    finally:
        conn.close()


@app.get("/projects/{pid}/failure-predictions")
def get_failure_prediction_history(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        cur.execute(
            """
            SELECT prediction_id,
                   predicted_risk_level,
                   model_confidence,
                   class_probabilities,
                   assessment_inputs,
                   model_type,
                   label_source,
                   predicted_at
            FROM failure_predictions
            WHERE project_id = %s
            ORDER BY predicted_at DESC, prediction_id DESC
            """,
            (pid,),
        )

        rows = cur.fetchall()
        current_inputs = get_assessment_inputs(cur, pid)

        history = [
            {
                "prediction_id": row[0],
                "predicted_risk_level": row[1],
                "model_confidence": (
                    float(row[2]) if row[2] is not None else None
                ),
                "class_probabilities": row[3],
                "assessment_inputs": row[4],
                "model_type": row[5],
                "label_source": row[6],
                "predicted_at": row[7],
                "uses_current_ratings": bool(current_inputs is not None and row[4] == current_inputs),
            }
            for row in rows
        ]

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "total_predictions": len(history),
            "prediction_history": history,
        }

    finally:
        conn.close()


# =========================================================
# MILESTONE 4: EARLY WARNING SYSTEM
# =========================================================

def generate_project_early_warning_report(cur, pid):
    """
    Generate Early Warning report using saved assessment inputs,
    identified risks, and the Random Forest prediction.
    """

    assessment_inputs = get_assessment_inputs(cur, pid)

    if assessment_inputs is None:
        raise HTTPException(
            status_code=404,
            detail="No saved assessment inputs found for this project.",
        )

    # Retrieve individually identified risks.
    cur.execute(
        """
        SELECT risk_id,
               risk_category,
               risk_score,
               risk_description,
               priority_level,
               score_type
        FROM risk_assessments
        WHERE project_id = %s
          AND score_type = 'individual'
        ORDER BY risk_id
        """,
        (pid,),
    )

    rows = cur.fetchall()

    identified_risks = [
        {
            "risk_id": row[0],
            "risk_category": row[1],
            "risk_score": (
                float(row[2]) if row[2] is not None else None
            ),
            "risk_description": row[3],
            "priority_level": row[4],
            "score_type": row[5],
        }
        for row in rows
    ]

    # Generate warnings using the existing engine.
    warning_report = generate_early_warnings(
        assessment_inputs=assessment_inputs,
        identified_risks=identified_risks,
    )
    # Store an immutable snapshot so later reports can flag stale warnings.
    warning_report["assessment_inputs"] = assessment_inputs

    return {
        "assessment_inputs": assessment_inputs,
        "identified_risks_analyzed": len(identified_risks),
        "early_warning_report": warning_report,
    }


# ---------------------------------------------------------
# GENERATE AND SAVE EARLY WARNINGS
# ---------------------------------------------------------

@app.post("/projects/{pid}/early-warnings")
def create_project_early_warnings(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        # Generate the report.
        result = generate_project_early_warning_report(cur, pid)

        warning_report = result["early_warning_report"]

        # Save the complete report in PostgreSQL.
        saved_row = save_early_warning_assessment(
            cur,
            pid,
            warning_report,
        )

        conn.commit()

        return {
            "message": "Early Warning assessment generated and saved successfully.",
            "warning_id": saved_row[0],
            "project_id": pid,
            "project_name": project["project_name"],
            "assessment_inputs": result["assessment_inputs"],
            "identified_risks_analyzed": result[
                "identified_risks_analyzed"
            ],
            "early_warning_report": warning_report,
            "generated_at": saved_row[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except ValueError as exc:
        conn.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        conn.rollback()
        print(f"Early Warning generation error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate and save the early warning report.",
        )

    finally:
        conn.close()


# ---------------------------------------------------------
# RETRIEVE LATEST SAVED EARLY WARNING REPORT
# ---------------------------------------------------------

@app.get("/projects/{pid}/early-warnings")
def get_project_early_warnings(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        saved_report = get_latest_early_warning_assessment(
            cur,
            pid,
        )

        if saved_report is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No saved Early Warning assessment found. "
                    "Generate one using the POST endpoint first."
                ),
            )

        current_inputs = get_assessment_inputs(cur, pid)
        warning_data = saved_report["warning_report"] or {}
        warning_inputs = warning_data.get("assessment_inputs") if isinstance(warning_data, dict) else None
        return {
            "warning_id": saved_report["warning_id"],
            "project_id": pid,
            "project_name": project["project_name"],
            "early_warning_report": warning_data,
            "uses_current_ratings": bool(current_inputs is not None and warning_inputs == current_inputs),
            "generated_at": saved_report["generated_at"],
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(f"Early Warning retrieval error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve the saved early warning report.",
        )

    finally:
        conn.close()


# MILESTONE 4: RETRIEVE EARLY WARNING ASSESSMENT HISTORY

@app.get("/projects/{pid}/early-warnings/history")
def get_project_early_warning_history(pid: int):
    project = fetch_project(pid)
    conn = connect()

    try:
        cur = conn.cursor()

        history = get_early_warning_history(cur, pid)

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "total_assessments": len(history),
            "warning_history": history,
        }

    except Exception as exc:
        print(f"Early Warning history error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve Early Warning assessment history.",
        )

    finally:
        conn.close()

# MILESTONE 4: WHAT-IF ANALYSIS

@app.post("/projects/{pid}/what-if-analysis")
def perform_what_if_analysis(
    pid: int,
    request: WhatIfRequest,
):
    project = fetch_project(pid)
    conn = None

    try:
        conn = connect()
        cur = conn.cursor()

        original_inputs = get_assessment_inputs(cur, pid)

        if not original_inputs:
            raise HTTPException(
                status_code=404,
                detail="Assessment inputs not found for this project.",
            )

        # Convert only supplied fields into a dictionary.
        changes = request.model_dump(exclude_unset=True, exclude_none=True)

        result = run_what_if_analysis(
            original_inputs=original_inputs,
            proposed_changes=changes,
        )

        return {
            "project_id": pid,
            "project_name": project["project_name"],
            "what_if_analysis": result,
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        print(f"What-if analysis error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="Unable to perform what-if analysis.",
        )

    finally:
        if conn:
            conn.close()

# =========================================================
# COMPREHENSIVE ASSESSMENT REPORTS
# =========================================================

@app.post("/projects/{pid}/reports", status_code=201)
def generate_assessment_report(pid: int):
    project = fetch_project(pid)
    conn = connect()
    try:
        result = create_report(conn, pid)
        return result
    except ValueError as exc:
        conn.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}")
    finally:
        conn.close()


@app.get("/projects/{pid}/reports")
def get_assessment_reports(pid: int):
    fetch_project(pid)
    conn = connect()
    try:
        return {"project_id": pid, "reports": list_reports(conn.cursor(), pid)}
    finally:
        conn.close()


@app.get("/projects/{pid}/reports/{report_id}")
def get_assessment_report(pid: int, report_id: int):
    fetch_project(pid)
    conn = connect()
    try:
        result = get_report(conn.cursor(), pid, report_id)
        if result is None:
            raise HTTPException(404, "Assessment report not found.")
        return result
    finally:
        conn.close()


@app.get("/projects/{pid}/reports/{report_id}/pdf")
def download_assessment_report_pdf(pid: int, report_id: int):
    fetch_project(pid)
    conn = connect()
    try:
        pdf = get_report_pdf(conn.cursor(), pid, report_id)
        if pdf is None:
            raise HTTPException(404, "PDF report not found.")
        return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="project-assessment-{pid}-{report_id}.pdf"'})
    finally:
        conn.close()
