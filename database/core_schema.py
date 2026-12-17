"""Idempotent base-schema bootstrap and additive migrations for PostgreSQL."""


def initialize_core_schema(conn):
    """Create the project's base tables before milestone-specific migrations.

    Existing data is preserved. This is intentionally additive; it does not
    attempt destructive type changes or silently rewrite existing records.
    """
    statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id SERIAL PRIMARY KEY,
            name VARCHAR(200) NOT NULL,
            email VARCHAR(320) NOT NULL,
            organization TEXT,
            bio TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS organization TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (LOWER(email))",
        """
        CREATE TABLE IF NOT EXISTS projects (
            project_id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
            project_name VARCHAR(250) NOT NULL,
            project_type VARCHAR(100) NOT NULL DEFAULT 'startup',
            budget NUMERIC(16,2),
            target_market TEXT,
            description TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
        "CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id)",
        """
        CREATE TABLE IF NOT EXISTS competitor_analysis (
            competitor_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            competitor_name TEXT NOT NULL,
            market_position TEXT,
            market_share TEXT,
            revenue TEXT,
            growth TEXT,
            competitive_risk TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE competitor_analysis ADD COLUMN IF NOT EXISTS market_position TEXT",
        "ALTER TABLE competitor_analysis ADD COLUMN IF NOT EXISTS market_share TEXT",
        "ALTER TABLE competitor_analysis ADD COLUMN IF NOT EXISTS revenue TEXT",
        "ALTER TABLE competitor_analysis ADD COLUMN IF NOT EXISTS growth TEXT",
        "ALTER TABLE competitor_analysis ADD COLUMN IF NOT EXISTS competitive_risk TEXT",
        """
        CREATE TABLE IF NOT EXISTS risk_assessments (
            risk_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            risk_category TEXT NOT NULL,
            risk_score NUMERIC(7,2),
            risk_description TEXT,
            priority_level VARCHAR(30),
            score_type VARCHAR(30)
        )
        """,
        "ALTER TABLE risk_assessments ADD COLUMN IF NOT EXISTS score_type VARCHAR(30)",
        """
        CREATE TABLE IF NOT EXISTS swot_analysis (
            swot_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            strengths JSONB,
            weaknesses JSONB,
            opportunities JSONB,
            threats JSONB,
            generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE swot_analysis ADD COLUMN IF NOT EXISTS strengths JSONB",
        "ALTER TABLE swot_analysis ADD COLUMN IF NOT EXISTS weaknesses JSONB",
        "ALTER TABLE swot_analysis ADD COLUMN IF NOT EXISTS opportunities JSONB",
        "ALTER TABLE swot_analysis ADD COLUMN IF NOT EXISTS threats JSONB",
        "ALTER TABLE swot_analysis ADD COLUMN IF NOT EXISTS generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
        """
        CREATE TABLE IF NOT EXISTS success_predictions (
            prediction_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            success_probability NUMERIC(7,2),
            overall_risk_score NUMERIC(7,2),
            prediction_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE success_predictions ADD COLUMN IF NOT EXISTS success_probability NUMERIC(7,2)",
        "ALTER TABLE success_predictions ADD COLUMN IF NOT EXISTS overall_risk_score NUMERIC(7,2)",
        "ALTER TABLE success_predictions ADD COLUMN IF NOT EXISTS prediction_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
        """
        CREATE TABLE IF NOT EXISTS market_analysis_reports (
            report_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            tam TEXT, sam TEXT, som TEXT,
            market_trends JSONB NOT NULL DEFAULT '[]'::jsonb,
            competitor_details JSONB NOT NULL DEFAULT '[]'::jsonb,
            industry_insights JSONB NOT NULL DEFAULT '[]'::jsonb,
            source_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
            generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS tam TEXT",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS sam TEXT",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS som TEXT",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS market_trends JSONB NOT NULL DEFAULT '[]'::jsonb",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS competitor_details JSONB NOT NULL DEFAULT '[]'::jsonb",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS industry_insights JSONB NOT NULL DEFAULT '[]'::jsonb",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS source_metadata JSONB NOT NULL DEFAULT '{}'::jsonb",
        "ALTER TABLE market_analysis_reports ADD COLUMN IF NOT EXISTS generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
        "CREATE INDEX IF NOT EXISTS idx_market_reports_project_time ON market_analysis_reports(project_id, generated_at DESC)",
        """
        CREATE TABLE IF NOT EXISTS assessment_reports (
            report_id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
            report_path TEXT,
            report_data JSONB,
            pdf_data BYTEA,
            generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE assessment_reports ADD COLUMN IF NOT EXISTS report_path TEXT",
        "ALTER TABLE assessment_reports ADD COLUMN IF NOT EXISTS report_data JSONB",
        "ALTER TABLE assessment_reports ADD COLUMN IF NOT EXISTS pdf_data BYTEA",
        "ALTER TABLE assessment_reports ADD COLUMN IF NOT EXISTS generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
    ]
    with conn.cursor() as cur:
        for statement in statements:
            cur.execute(statement)
