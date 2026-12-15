import re
from typing import Any, Dict, List, Optional, Set, Tuple


PHASE_DEFINITIONS = [
    {
        "name": "Planning and Risk Control",
        "description": "Address critical risks and establish project execution priorities.",
        "timeframe": "Immediate"
    },
    {
        "name": "Preparation and Improvement",
        "description": "Resolve feasibility gaps and prepare project requirements.",
        "timeframe": "Short-term"
    },
    {
        "name": "Implementation and Growth",
        "description": "Execute project improvements and development activities.",
        "timeframe": "Medium-term"
    },
    {
        "name": "Validation and Monitoring",
        "description": "Evaluate completed activities and monitor project progress.",
        "timeframe": "Ongoing"
    },
    {
        "name": "Deployment and Review",
        "description": "Complete project delivery and review implementation outcomes.",
        "timeframe": "Final stage"
    }
]


STOP_WORDS = {
    "a", "an", "and", "the", "to", "of", "for", "in", "on",
    "with", "by", "from", "as", "is", "are", "be", "this",
    "that", "their", "your", "project", "required", "using"
}


# These groups help identify whether two tasks concern
# the same subject before creating a dependency.
TOPIC_GROUPS = {
    "competition": {
        "competitor", "competitors", "competition",
        "competitive", "differentiation"
    },
    "product": {
        "application", "app", "software", "system",
        "model", "platform", "prototype"
    },
    "funding": {
        "funding", "grant", "grants", "capital",
        "investor", "investors", "investment"
    },
    "budget": {
        "budget", "cost", "costs", "expense",
        "expenses", "expenditure", "burn", "financial"
    },
    "customers": {
        "farmer", "farmers", "customer", "customers",
        "user", "users", "adoption", "outreach"
    },
    "regulatory": {
        "regulation", "regulations", "regulatory",
        "compliance", "legal"
    },
    "team": {
        "team", "owner", "owners", "responsibility",
        "responsibilities", "staff"
    },
    "resources": {
        "resource", "resources", "infrastructure",
        "equipment", "capacity"
    },
    "operations": {
        "operational", "operations", "procedure",
        "procedures", "process", "processes"
    }
}


def normalize_priority(value: Any) -> str:
    priority = str(value or "Medium").strip().lower()

    if priority == "critical":
        return "Critical"
    if priority == "high":
        return "High"
    if priority == "low":
        return "Low"

    return "Medium"


def normalize_title(title: Any) -> str:
    title = str(title or "").lower()
    title = re.sub(r"[^a-z0-9\s]", " ", title)
    return " ".join(title.split())


def get_task_tokens(title: str) -> Set[str]:
    return {
        word
        for word in normalize_title(title).split()
        if word not in STOP_WORDS and len(word) > 2
    }


def is_duplicate_task(title: str, existing_titles: Set[str]) -> bool:
    """
    Remove exact duplicates after normalizing case,
    punctuation and whitespace.

    Similar but distinct actions are retained to avoid
    accidentally discarding useful project tasks.
    """
    normalized = normalize_title(title)
    return not normalized or normalized in existing_titles


def get_recommendation_phase(recommendation: Dict) -> int:
    priority = normalize_priority(recommendation.get("priority"))

    recommendation_type = str(
        recommendation.get("recommendation_type", "")
    ).lower()

    if priority == "Critical":
        return 0

    if priority == "High":
        if any(word in recommendation_type for word in (
            "risk", "threat", "feasibility", "assessment"
        )):
            return 0
        return 1

    if priority == "Medium":
        return 2

    return 3


def classify_task(title: str) -> str:
    """
    Classify tasks based on the action and intended outcome.

    Planning language is checked before general implementation
    verbs so that 'Prepare a budget' is not classified as
    implementation.
    """
    title = normalize_title(title)

    # Monitoring must be an actual monitoring action.
    if re.match(
        r"^(monitor|track|measure|review progress|"
        r"evaluate progress|conduct ongoing review)\b",
        title
    ):
        return "monitoring"

    if re.match(
        r"^(deploy|launch|release|publish|roll out)\b",
        title
    ):
        return "deployment"

    # These are planning/documentation outcomes, even when
    # the title starts with "prepare", "develop" or "build".
    planning_patterns = (
        r"\b(plan|planning|strategy|roadmap|budget|"
        r"action plan|implementation plan|procedures|"
        r"policy|policies|responsibilities|pricing strategy)\b",
    )

    if any(re.search(pattern, title) for pattern in planning_patterns):
        return "planning"

    if re.match(
        r"^(assign|prioritize|define|prepare|plan|"
        r"organize|schedule|allocate)\b",
        title
    ):
        return "planning"

    if re.match(
        r"^(research|analyze|analyse|assess|evaluate|validate|"
        r"identify|compare|audit|inspect|survey|investigate|"
        r"review|gather|conduct|examine)\b",
        title
    ):
        return "analysis"

    if re.match(
        r"^(develop|build|implement|create|establish|"
        r"apply|configure|integrate|execute|improve|"
        r"strengthen|design|configure)\b",
        title
    ):
        return "implementation"

    return "planning"


def get_task_details(title: str, source_type: str) -> Dict[str, str]:
    stage = classify_task(title)

    if stage == "analysis":
        return {
            "estimated_duration": "1-2 weeks",
            "deliverable": "Analysis or assessment report",
            "success_criteria": "Required analysis completed and documented",
            "task_stage": stage
        }

    if stage == "planning":
        return {
            "estimated_duration": "1-2 weeks",
            "deliverable": "Documented plan, budget or decision",
            "success_criteria": "Required plan or decision documented and reviewed",
            "task_stage": stage
        }

    if stage == "deployment":
        return {
            "estimated_duration": "1-2 weeks",
            "deliverable": "Deployment-ready project",
            "success_criteria": "Project successfully deployed and verified",
            "task_stage": stage
        }

    if stage == "monitoring":
        return {
            "estimated_duration": "Ongoing",
            "deliverable": "Progress monitoring report",
            "success_criteria": "Progress measured and corrective actions documented",
            "task_stage": stage
        }

    if source_type == "Mitigation":
        return {
            "estimated_duration": "1-2 weeks",
            "deliverable": "Risk mitigation actions completed",
            "success_criteria": "Identified risk is addressed or reduced",
            "task_stage": stage
        }

    return {
        "estimated_duration": "2-4 weeks",
        "deliverable": "Working implementation",
        "success_criteria": "Required functionality or process implemented and tested",
        "task_stage": stage
    }


def get_topic_groups(title: str) -> Set[str]:
    tokens = get_task_tokens(title)
    matched_groups = set()

    for group_name, group_words in TOPIC_GROUPS.items():
        if tokens.intersection(group_words):
            matched_groups.add(group_name)

    return matched_groups


def tasks_share_topic(first_title: str, second_title: str) -> bool:
    """
    Return True only when tasks share a recognized subject.
    This prevents unrelated tasks in the same recommendation
    from becoming artificial prerequisites.
    """
    first_groups = get_topic_groups(first_title)
    second_groups = get_topic_groups(second_title)

    return bool(first_groups.intersection(second_groups))


def get_source_id(record: Dict, source_type: str) -> Any:
    if source_type == "Mitigation":
        return (
            record.get("mitigation_id")
            or record.get("plan_id")
            or record.get("id")
        )

    return (
        record.get("recommendation_id")
        or record.get("id")
    )


def get_action_step(step: Any) -> Tuple[str, str]:
    """
    Accept either a plain string or a dictionary action step.
    """
    if isinstance(step, str):
        return step.strip(), ""

    if isinstance(step, dict):
        title = (
            step.get("title")
            or step.get("action")
            or step.get("task")
            or ""
        )

        description = str(step.get("description") or "").strip()

        return str(title).strip(), description

    return "", ""


def add_task(
    phases: List[Dict],
    phase_index: int,
    title: Any,
    description: str,
    priority: str,
    source_type: str,
    source_id: Any,
    existing_titles: Set[str]
) -> Optional[Dict]:

    title = str(title or "").strip()

    if not title:
        return None

    normalized = normalize_title(title)

    if is_duplicate_task(title, existing_titles):
        return None

    existing_titles.add(normalized)

    details = get_task_details(title, source_type)

    task = {
        "title": title,
        "description": str(description or "").strip(),
        "priority": normalize_priority(priority),
        "estimated_duration": details["estimated_duration"],
        "dependencies": [],
        "deliverable": details["deliverable"],
        "success_criteria": details["success_criteria"],
        "source_type": source_type,
        "source_id": source_id,

        # Internal fields removed before returning the roadmap.
        "_task_stage": details["task_stage"],
        "_source_key": (source_type, str(source_id))
    }

    phases[phase_index]["tasks"].append(task)

    return task


def assign_task_dependencies(phases: List[Dict]) -> None:
    """
    Infer dependencies conservatively and only within the
    same source item.

    Rules:
    - Implementation can depend on earlier analysis/planning
      when both tasks concern the same recognized topic.
    - Deployment can depend on earlier implementation
      concerning the same topic.
    - Monitoring can depend on earlier implementation or
      deployment concerning the same topic.
    - No unrelated or cross-source dependencies are created.
    """

    all_tasks = [
        task
        for phase in phases
        for task in phase["tasks"]
    ]

    for index, task in enumerate(all_tasks, start=1):
        task["task_id"] = index

    previous_by_source: Dict[Tuple[str, str], List[Dict]] = {}

    for task in all_tasks:
        source_key = task["_source_key"]
        stage = task["_task_stage"]

        previous_tasks = previous_by_source.get(source_key, [])

        eligible_stages = {
            "implementation": {"analysis", "planning"},
            "deployment": {"implementation"},
            "monitoring": {"implementation", "deployment"}
        }

        allowed_stages = eligible_stages.get(stage, set())

        candidates = [
            previous
            for previous in previous_tasks
            if previous["_task_stage"] in allowed_stages
            and tasks_share_topic(
                task["title"],
                previous["title"]
            )
        ]

        if candidates:
            # Use the most recent relevant prerequisite.
            task["dependencies"] = [
                candidates[-1]["task_id"]
            ]

        previous_by_source.setdefault(source_key, []).append(task)

    # Remove internal generation fields.
    for task in all_tasks:
        task.pop("_task_stage", None)
        task.pop("_source_key", None)


def add_source_tasks(
    phases: List[Dict],
    phase_index: int,
    source_type: str,
    source_id: Any,
    priority: str,
    parent_title: str,
    parent_description: str,
    action_steps: Any,
    existing_titles: Set[str]
) -> None:

    if not isinstance(action_steps, list):
        action_steps = []

    for step in action_steps:
        step_title, step_description = get_action_step(step)

        if not step_title:
            continue

        if step_description:
            description = step_description
        else:
            description = (
                f"Action step supporting {source_type.lower()}: "
                f"{parent_title}."
            )

            if parent_description:
                description += f" Context: {parent_description}"

        add_task(
            phases=phases,
            phase_index=phase_index,
            title=step_title,
            description=description,
            priority=priority,
            source_type=source_type,
            source_id=source_id,
            existing_titles=existing_titles
        )


def generate_execution_roadmap(
    project_context: Optional[Dict],
    recommendations: Optional[List[Dict]],
    mitigation_plans: Optional[List[Dict]]
) -> Dict:
    """
    Generate a project-specific execution roadmap from
    saved recommendations and mitigation plans.

    The returned structure remains compatible with the
    existing roadmap persistence and API response.
    """

    if not isinstance(project_context, dict):
        project_context = {}

    if not isinstance(recommendations, list):
        recommendations = []

    if not isinstance(mitigation_plans, list):
        mitigation_plans = []

    phases = [
        {
            "phase_number": index + 1,
            "phase_name": definition["name"],
            "description": definition["description"],
            "timeframe": definition["timeframe"],
            "tasks": []
        }
        for index, definition in enumerate(PHASE_DEFINITIONS)
    ]

    existing_titles: Set[str] = set()

    # -------------------------------------------------
    # 1. Add mitigation activities.
    # -------------------------------------------------

    for plan in mitigation_plans:
        if not isinstance(plan, dict):
            continue

        priority = normalize_priority(
            plan.get("risk_priority")
            or plan.get("risk_level")
            or plan.get("priority")
        )

        phase_index = (
            0 if priority in ("Critical", "High") else 1
        )

        strategy = str(
            plan.get("mitigation_strategy") or ""
        ).strip()

        source_id = get_source_id(plan, "Mitigation")

        if strategy:
            add_task(
                phases=phases,
                phase_index=phase_index,
                title=strategy,
                description=(
                    "Execute the mitigation strategy for the "
                    "identified project risk."
                ),
                priority=priority,
                source_type="Mitigation",
                source_id=source_id,
                existing_titles=existing_titles
            )

        add_source_tasks(
            phases=phases,
            phase_index=phase_index,
            source_type="Mitigation",
            source_id=source_id,
            priority=priority,
            parent_title=strategy or "Risk mitigation activities",
            parent_description=str(
                plan.get("risk_title")
                or plan.get("risk_description")
                or ""
            ),
            action_steps=plan.get("action_steps", []),
            existing_titles=existing_titles
        )

    # -------------------------------------------------
    # 2. Add strategic recommendations.
    # -------------------------------------------------

    for recommendation in recommendations:
        if not isinstance(recommendation, dict):
            continue

        phase_index = get_recommendation_phase(recommendation)

        priority = normalize_priority(
            recommendation.get("priority")
        )

        recommendation_id = get_source_id(
            recommendation,
            "Recommendation"
        )

        title = str(recommendation.get("title") or "").strip()
        description = str(
            recommendation.get("description") or ""
        ).strip()

        if title:
            add_task(
                phases=phases,
                phase_index=phase_index,
                title=title,
                description=description,
                priority=priority,
                source_type="Recommendation",
                source_id=recommendation_id,
                existing_titles=existing_titles
            )

        add_source_tasks(
            phases=phases,
            phase_index=phase_index,
            source_type="Recommendation",
            source_id=recommendation_id,
            priority=priority,
            parent_title=title or "Project recommendation",
            parent_description=description,
            action_steps=recommendation.get("action_steps", []),
            existing_titles=existing_titles
        )

    # -------------------------------------------------
    # 3. Remove empty phases and renumber.
    # -------------------------------------------------

    populated_phases = [
        phase for phase in phases
        if phase["tasks"]
    ]

    for index, phase in enumerate(populated_phases):
        phase["phase_number"] = index + 1

    # -------------------------------------------------
    # 4. Assign task IDs and dependencies.
    # -------------------------------------------------

    assign_task_dependencies(populated_phases)

    # -------------------------------------------------
    # 5. Calculate roadmap summary.
    # -------------------------------------------------

    total_tasks = sum(
        len(phase["tasks"])
        for phase in populated_phases
    )

    priority_counts = {
        priority: sum(
            1
            for phase in populated_phases
            for task in phase["tasks"]
            if task["priority"] == priority
        )
        for priority in ("Critical", "High", "Medium", "Low")
    }

    return {
        "project_id": project_context.get("project_id"),
        "project_name": project_context.get("project_name"),
        "total_phases": len(populated_phases),
        "total_tasks": total_tasks,
        "priority_summary": priority_counts,
        "generated_by": "Rule-based",
        "phases": populated_phases
    }