import os
import sys

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from engines.roadmap_engine import (
    generate_execution_roadmap,
    classify_task
)


recommendations = [
    {
        "recommendation_id": 1,
        "recommendation_type": "Risk Mitigation",
        "title": "Mitigate funding constraints",
        "description": "Address project funding limitations.",
        "priority": "High",
        "action_steps": [
            "Prepare a detailed budget",
            "Identify additional funding sources",
            "Establish a strict expense tracking system",
            "Monitor financial burn rate regularly"
        ]
    },
    {
        "recommendation_id": 2,
        "recommendation_type": "Threat Management",
        "title": "Address market competition",
        "description": "Develop a competitive response.",
        "priority": "High",
        "action_steps": [
            "Assess competitor offerings",
            "Develop preventive differentiation measures",
            "Monitor changes in the competitive landscape"
        ]
    },
    {
        "recommendation_id": 3,
        "recommendation_type": "Strategic Growth",
        "title": "Prepare the deployment strategy",
        "description": "Prepare for application deployment.",
        "priority": "Medium",
        "action_steps": [
            "Develop the application",
            "Deploy the application",
            "Monitor project progress"
        ]
    },
    {
        "recommendation_id": 4,
        "recommendation_type": "Improvement",
        "title": "Prepare a technical implementation plan",
        "description": "Document the technical implementation approach.",
        "priority": "Medium",
        "action_steps": [
            "Identify technical requirements",
            "Prepare a technical implementation plan"
        ]
    }
]


mitigation_plans = [
    {
        "mitigation_id": 10,
        "risk_priority": "Critical",
        "risk_title": "Insufficient project funding",
        "mitigation_strategy": "Implement a phased MVP approach.",
        "action_steps": [
            "Review and prioritize core project features",
            "Identify additional funding sources",
            "Establish a strict expense tracking system"
        ]
    }
]


roadmap = generate_execution_roadmap(
    project_context={
        "project_id": 2,
        "project_name": "AI based crop disease detection system"
    },
    recommendations=recommendations,
    mitigation_plans=mitigation_plans
)


all_tasks = [
    task
    for phase in roadmap["phases"]
    for task in phase["tasks"]
]


task_lookup = {
    task["task_id"]: task
    for task in all_tasks
}


# 1. Task IDs must be unique.
assert len(task_lookup) == len(all_tasks)


# 2. Every dependency must refer to an existing earlier task.
for task in all_tasks:
    for dependency in task["dependencies"]:
        assert dependency in task_lookup
        assert dependency < task["task_id"]


# 3. Dependencies must remain within the same source.
for task in all_tasks:
    for dependency in task["dependencies"]:
        dependency_task = task_lookup[dependency]

        assert task["source_type"] == dependency_task["source_type"]
        assert task["source_id"] == dependency_task["source_id"]


# 4. No exact duplicate task titles.
normalized_titles = [
    task["title"].strip().lower()
    for task in all_tasks
]

assert len(normalized_titles) == len(set(normalized_titles))


# 5. Planning and analysis classifications.
assert classify_task("Prepare a detailed budget") == "planning"

assert classify_task(
    "Prepare a technical implementation plan"
) == "planning"

assert classify_task(
    "Identify technical requirements"
) == "analysis"

assert classify_task(
    "Assess competitor offerings"
) == "analysis"


# 6. Implementation, deployment and monitoring classifications.
assert classify_task(
    "Develop the application"
) == "implementation"

assert classify_task(
    "Deploy the application"
) == "deployment"

assert classify_task(
    "Monitor project progress"
) == "monitoring"


# 7. Words appearing inside a sentence must not cause
# incorrect deployment classification.
assert classify_task(
    "Identify funding gaps for development and deployment"
) != "deployment"


# 8. An expense tracking task must not automatically depend
# on an unrelated funding-grant identification task.
expense_task = next(
    task for task in all_tasks
    if task["title"] == "Establish a strict expense tracking system"
    and task["source_type"] == "Mitigation"
)

assert expense_task["dependencies"] == []


# 9. Competitive differentiation should depend on competitor
# assessment when both belong to the same recommendation.
competitor_assessment = next(
    task for task in all_tasks
    if task["title"] == "Assess competitor offerings"
)

differentiation_task = next(
    task for task in all_tasks
    if task["title"] == "Develop preventive differentiation measures"
)

assert competitor_assessment["task_id"] in (
    differentiation_task["dependencies"]
)


# 10. Competitive monitoring should depend on the
# preceding related implementation task.
competition_monitoring = next(
    task for task in all_tasks
    if task["title"] == "Monitor changes in the competitive landscape"
)

assert differentiation_task["task_id"] in (
    competition_monitoring["dependencies"]
)


# 11. Deployment should depend on application development.
application_development = next(
    task for task in all_tasks
    if task["title"] == "Develop the application"
)

application_deployment = next(
    task for task in all_tasks
    if task["title"] == "Deploy the application"
)

assert application_development["task_id"] in (
    application_deployment["dependencies"]
)


# 12. Generic project monitoring must not acquire
# an unrelated application deployment dependency.
project_monitoring = next(
    task for task in all_tasks
    if task["title"] == "Monitor project progress"
)

assert project_monitoring["dependencies"] == []


# 13. Planning tasks must have planning-related deliverables.
budget_task = next(
    task for task in all_tasks
    if task["title"] == "Prepare a detailed budget"
)

assert budget_task["deliverable"] == (
    "Documented plan, budget or decision"
)


# 14. Action-step descriptions must include their parent context.
contextual_task = next(
    task for task in all_tasks
    if task["title"] == "Prepare a detailed budget"
)

assert "Mitigate funding constraints" in contextual_task["description"]

# 15. All tasks must have source traceability.
for task in all_tasks:
    assert task["source_type"] in (
        "Mitigation",
        "Recommendation"
    )

    assert task["source_id"] is not None


# 16. Every phase must have tasks and sequential numbering.
for index, phase in enumerate(roadmap["phases"], start=1):
    assert phase["phase_number"] == index
    assert len(phase["tasks"]) > 0


# 17. Phase and task totals must match.
assert roadmap["total_tasks"] == len(all_tasks)
assert roadmap["total_phases"] == len(roadmap["phases"])


# 18. Priority totals must match total tasks.
assert sum(
    roadmap["priority_summary"].values()
) == roadmap["total_tasks"]


# 19. Verify empty input handling.
empty_roadmap = generate_execution_roadmap(
    project_context={
        "project_id": 99,
        "project_name": "Empty Test Project"
    },
    recommendations=[],
    mitigation_plans=[]
)

assert empty_roadmap["total_phases"] == 0
assert empty_roadmap["total_tasks"] == 0
assert empty_roadmap["phases"] == []


print("TOTAL PHASES:", roadmap["total_phases"])
print("TOTAL TASKS:", roadmap["total_tasks"])
print("PRIORITIES:", roadmap["priority_summary"])

print("\nGENERATED TASKS")

for phase in roadmap["phases"]:
    print("\n", phase["phase_name"])

    for task in phase["tasks"]:
        print(
            task["task_id"],
            task["title"],
            "| Stage:", classify_task(task["title"]),
            "| Priority:", task["priority"],
            "| Dependencies:", task["dependencies"],
            "| Source:", task["source_type"], task["source_id"]
        )

print("\nALL ROADMAP ENGINE TESTS PASSED")