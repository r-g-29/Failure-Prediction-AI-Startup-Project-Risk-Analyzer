
ASSESSMENT_FIELDS = (
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity",
)


def get_value(data, field):
    if isinstance(data, dict):
        return data.get(field)

    if hasattr(data, "model_dump"):
        data = data.model_dump()

    elif hasattr(data, "dict"):
        data = data.dict()

    if isinstance(data, dict):
        return data.get(field)

    return getattr(data, field, None)


def initialize_milestone4_schema(conn):
    """
    Initialize database structures required for Milestone 4.
    Safe to execute repeatedly. Does not delete existing records.
    """

    with conn.cursor() as cur:

        # Add the missing score_type column.
        cur.execute("""
            ALTER TABLE risk_assessments
            ADD COLUMN IF NOT EXISTS score_type VARCHAR(30);
        """)

        # Store the latest seven assessment ratings per project.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS project_assessment_inputs (
                input_id SERIAL PRIMARY KEY,
                project_id INTEGER NOT NULL UNIQUE
                    REFERENCES projects(project_id) ON DELETE CASCADE,

                budget_adequacy INTEGER NOT NULL
                    CHECK (budget_adequacy BETWEEN 1 AND 5),

                market_validation INTEGER NOT NULL
                    CHECK (market_validation BETWEEN 1 AND 5),

                technical_readiness INTEGER NOT NULL
                    CHECK (technical_readiness BETWEEN 1 AND 5),

                team_experience INTEGER NOT NULL
                    CHECK (team_experience BETWEEN 1 AND 5),

                resource_availability INTEGER NOT NULL
                    CHECK (resource_availability BETWEEN 1 AND 5),

                competition_intensity INTEGER NOT NULL
                    CHECK (competition_intensity BETWEEN 1 AND 5),

                regulatory_complexity INTEGER NOT NULL
                    CHECK (regulatory_complexity BETWEEN 1 AND 5),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Create feasibility table if it does not exist.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS feasibility_assessments (
                feasibility_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL
                    REFERENCES projects(project_id) ON DELETE CASCADE,

                feasibility_score NUMERIC(5,2),
                feasibility_level VARCHAR(100),
                completeness NUMERIC(5,2),
                assessment_details JSONB,

                assessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Safely add expected fields to an existing feasibility table.
        cur.execute("""
            ALTER TABLE feasibility_assessments
            ADD COLUMN IF NOT EXISTS feasibility_score NUMERIC(5,2),
            ADD COLUMN IF NOT EXISTS feasibility_level VARCHAR(100),
            ADD COLUMN IF NOT EXISTS completeness NUMERIC(5,2),
            ADD COLUMN IF NOT EXISTS assessment_details JSONB,
            ADD COLUMN IF NOT EXISTS assessed_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP;
        """)

        # Index for assessment inputs.
        cur.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_project_assessment_inputs_project
            ON project_assessment_inputs(project_id);
        """)

        # Index for feasibility assessments.
        cur.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_feasibility_assessments_project
            ON feasibility_assessments(project_id);
        """)

        # Store Random Forest prediction history.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS failure_predictions (
                prediction_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL
                    REFERENCES projects(project_id) ON DELETE CASCADE,

                predicted_risk_level VARCHAR(30) NOT NULL,
                model_confidence NUMERIC(5,2),
                class_probabilities JSONB NOT NULL,
                assessment_inputs JSONB NOT NULL,
                model_type VARCHAR(100),
                label_source VARCHAR(100),

                predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Index for Random Forest prediction history.
        cur.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_failure_predictions_project
            ON failure_predictions(project_id);
        """)

        # Store Early Warning assessment history.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS early_warning_assessments (
                warning_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL
                    REFERENCES projects(project_id) ON DELETE CASCADE,

                warning_report JSONB NOT NULL,

                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Index for Early Warning history.
        cur.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_early_warning_assessments_project
            ON early_warning_assessments(project_id);
        """)


def save_assessment_inputs(cursor, project_id, ratings):
    """Save or update the seven original project assessment ratings."""

    values = [
        get_value(ratings, field)
        for field in ASSESSMENT_FIELDS
    ]

    if any(value is None for value in values):
        raise ValueError(
            "All seven assessment ratings are required."
        )

    for field, value in zip(ASSESSMENT_FIELDS, values):

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"{field} must be an integer between 1 and 5."
            )

        if not 1 <= value <= 5:
            raise ValueError(
                f"{field} must be between 1 and 5."
            )

    cursor.execute("""
        INSERT INTO project_assessment_inputs (
            project_id,
            budget_adequacy,
            market_validation,
            technical_readiness,
            team_experience,
            resource_availability,
            competition_intensity,
            regulatory_complexity
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)

        ON CONFLICT (project_id)
        DO UPDATE SET
            budget_adequacy = EXCLUDED.budget_adequacy,
            market_validation = EXCLUDED.market_validation,
            technical_readiness = EXCLUDED.technical_readiness,
            team_experience = EXCLUDED.team_experience,
            resource_availability = EXCLUDED.resource_availability,
            competition_intensity = EXCLUDED.competition_intensity,
            regulatory_complexity = EXCLUDED.regulatory_complexity,
            updated_at = CURRENT_TIMESTAMP;
    """, (project_id, *values))


def get_assessment_inputs(cursor, project_id):
    """Retrieve the latest seven saved assessment ratings."""

    cursor.execute("""
        SELECT
            budget_adequacy,
            market_validation,
            technical_readiness,
            team_experience,
            resource_availability,
            competition_intensity,
            regulatory_complexity
        FROM project_assessment_inputs
        WHERE project_id = %s;
    """, (project_id,))

    row = cursor.fetchone()

    if row is None:
        return None

    return dict(zip(ASSESSMENT_FIELDS, row))


def save_early_warning_assessment(cursor, project_id, warning_report):
    """
    Save a generated Early Warning assessment.

    Each generated report is stored as a separate record
    to preserve assessment history.
    """

    import json

    cursor.execute("""
        INSERT INTO early_warning_assessments (
            project_id,
            warning_report
        )
        VALUES (%s, %s::jsonb)
        RETURNING warning_id, generated_at;
    """, (
        project_id,
        json.dumps(warning_report)
    ))

    return cursor.fetchone()


def get_latest_early_warning_assessment(cursor, project_id):
    """Retrieve the latest saved Early Warning assessment."""

    cursor.execute("""
        SELECT
            warning_id,
            project_id,
            warning_report,
            generated_at
        FROM early_warning_assessments
        WHERE project_id = %s
        ORDER BY generated_at DESC, warning_id DESC
        LIMIT 1;
    """, (project_id,))

    row = cursor.fetchone()

    if row is None:
        return None

    return {
        "warning_id": row[0],
        "project_id": row[1],
        "warning_report": row[2],
        "generated_at": row[3]
    }


def get_early_warning_history(cursor, project_id):
    """Retrieve all saved Early Warning assessments."""

    cursor.execute("""
        SELECT
            warning_id,
            project_id,
            warning_report,
            generated_at
        FROM early_warning_assessments
        WHERE project_id = %s
        ORDER BY generated_at DESC, warning_id DESC;
    """, (project_id,))

    rows = cursor.fetchall()

    return [
        {
            "warning_id": row[0],
            "project_id": row[1],
            "warning_report": row[2],
            "generated_at": row[3]
        }
        for row in rows
    ]
