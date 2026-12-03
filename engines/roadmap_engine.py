
from typing import Any, Dict, List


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


def normalize_priority(value: Any) -> str:
    priority = str(value or "Medium").strip().lower()

    if priority == "critical":
        return "Critical"
    if priority == "high":
        return "High"
    if priority == "low":
        return "Low"

    return "Medium"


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


def get_task_details(title: str, source_type: str) -> Dict:
    """
    Provide simple execution details for roadmap tasks.
    These are planning estimates, not fixed deadlines.
    """

    title_lower = title.lower()

    if source_type == "Mitigation":
        return {
            "estimated_duration": "1-2 weeks",
            "dependencies": [],
            "deliverable": "Risk mitigation actions completed",
            "success_criteria": "Identified risk is addressed or reduced"
        }

    if any(word in title_lower for word in (
        "research", "market", "analysis", "assessment",
        "validation", "evaluate"
    )):
        return {
            "estimated_duration": "1-2 weeks",
            "dependencies": [],
            "deliverable": "Analysis or assessment report",
            "success_criteria": "Required analysis completed and documented"
        }

    if any(word in title_lower for word in (
        "develop", "build", "implement", "create"
    )):
        return {
            "estimated_duration": "2-4 weeks",
            "dependencies": ["Complete required planning and preparation"],
            "deliverable": "Working implementation",
            "success_criteria": "Required functionality implemented and tested"
        }

    if any(word in title_lower for word in (
        "deploy", "launch", "release"
    )):
        return {
            "estimated_duration": "1-2 weeks",
            "dependencies": ["Complete implementation and validation"],
            "deliverable": "Deployment-ready project",
            "success_criteria": "Project successfully deployed"
        }

    return {
        "estimated_duration": "1-2 weeks",
        "dependencies": [],
        "deliverable": "Task completed with documented results",
        "success_criteria": "Expected task outcome achieved"
    }


def add_task(
    phases: List[Dict],
    task_counter: List[int],
    title: str,
    description: str,
    priority: str,
    source_type: str,
    source_id: Any
):
    title = str(title or "").strip()

    if not title:
        return

    normalized_title = title.lower()

    # Prevent duplicate tasks across phases.
    for phase in phases:
        if any(
            task["title"].lower() == normalized_title
            for task in phase["tasks"]
        ):
            return

    task_counter[0] += 1

    task_details = get_task_details(title, source_type)

    task = {
        "task_id": task_counter[0],
        "title": title,
        "description": str(description or "").strip(),
        "priority": normalize_priority(priority),

        "estimated_duration": task_details["estimated_duration"],
        "dependencies": task_details["dependencies"],
        "deliverable": task_details["deliverable"],
        "success_criteria": task_details["success_criteria"],

        "source_type": source_type,
        "source_id": source_id
    }

    phases[0]["tasks"].append(task)


def generate_execution_roadmap(
    project_context: Dict,
    recommendations: List[Dict],
    mitigation_plans: List[Dict]
) -> Dict:
    """
    Generate a simple project-specific execution roadmap
    using saved recommendations and mitigation plans.
    """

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

    task_counter = [0]

    # Add risk mitigation activities.
    for plan in mitigation_plans:

        priority = normalize_priority(
            plan.get("risk_priority")
            or plan.get("priority")
        )

        phase_index = 0 if priority in (
            "Critical", "High"
        ) else 1

        strategy = str(
            plan.get("mitigation_strategy", "")
        ).strip()

        if strategy:
            add_task(
                [phases[phase_index]],
                task_counter,
                strategy,
                "Execute the mitigation strategy for the identified project risk.",
                priority,
                "Mitigation",
                plan.get("mitigation_id")
            )

        steps = plan.get("action_steps", [])

        if not isinstance(steps, list):
            steps = []

        for step in steps:
            add_task(
                [phases[phase_index]],
                task_counter,
                str(step),
                "Action step from the saved risk mitigation plan.",
                priority,
                "Mitigation",
                plan.get("mitigation_id")
            )

    # Add strategic recommendations.
    for recommendation in recommendations:

        phase_index = get_recommendation_phase(recommendation)

        title = recommendation.get("title", "")
        description = recommendation.get("description", "")

        priority = normalize_priority(
            recommendation.get("priority")
        )

        add_task(
            [phases[phase_index]],
            task_counter,
            title,
            description,
            priority,
            "Recommendation",
            recommendation.get("recommendation_id")
        )

        steps = recommendation.get("action_steps", [])

        if not isinstance(steps, list):
            steps = []

        for step in steps:
            add_task(
                [phases[phase_index]],
                task_counter,
                str(step),
                "Action step from the saved project recommendation.",
                priority,
                "Recommendation",
                recommendation.get("recommendation_id")
            )

    # Remove empty phases and renumber remaining phases.
    populated_phases = [
        phase for phase in phases
        if phase["tasks"]
    ]

    for index, phase in enumerate(populated_phases):
        phase["phase_number"] = index + 1

    # Calculate total tasks.
    total_tasks = sum(
        len(phase["tasks"])
        for phase in populated_phases
    )

    # Calculate priority summary.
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
