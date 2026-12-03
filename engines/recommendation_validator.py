import re


ALLOWED_PRIORITIES = {"High", "Medium", "Low"}

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "to", "of", "in",
    "on", "for", "with", "by", "from", "as", "at", "is",
    "are", "be", "been", "being", "this", "that", "these",
    "those", "it", "its", "into", "through", "their", "they",
    "them", "your", "our", "we", "you", "can", "could",
    "should", "would", "will", "may", "might", "must",
    "project", "recommendation", "recommendations",
    "action", "actions", "steps", "improve", "improvement",
    "address", "strengthen", "develop", "ensure", "establish"
}


def normalize_source(value):
    return " ".join(
        str(value or "").strip().lower().replace("_", " ").split()
    )


def extract_keywords(value):
    words = re.findall(r"[a-zA-Z0-9]+", str(value or "").lower())

    return {
        word
        for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def recommendation_text(item):
    steps = item.get("action_steps", [])

    if not isinstance(steps, list):
        steps = []

    return " ".join([
        str(item.get("title", "")),
        str(item.get("description", "")),
        " ".join(str(step) for step in steps)
    ])


def find_matching_original(candidate, originals, used_indices):
    """
    Find one specific rule-based recommendation that supports
    the generated Gemini recommendation.
    """

    candidate_source = normalize_source(
        candidate.get("source_category")
    )

    candidate_type = str(
        candidate.get("recommendation_type", "")
    ).strip().lower()

    candidate_keywords = extract_keywords(
        recommendation_text(candidate)
    )

    if not candidate_keywords:
        return None

    best_index = None
    best_score = 0

    for index, original in enumerate(originals):

        if index in used_indices or not isinstance(original, dict):
            continue

        original_source = normalize_source(
            original.get("source_category")
        )

        original_type = str(
            original.get("recommendation_type", "")
        ).strip().lower()

        if candidate_source != original_source:
            continue

        if candidate_type != original_type:
            continue

        original_keywords = extract_keywords(
            recommendation_text(original)
        )

        if not original_keywords:
            continue

        overlap = candidate_keywords.intersection(original_keywords)

        if len(overlap) < 2:
            continue

        union = candidate_keywords.union(original_keywords)
        similarity = len(overlap) / len(union)

        if similarity < 0.15:
            continue

        if similarity > best_score:
            best_score = similarity
            best_index = index

    return best_index


def validate_gemini_recommendations(
    generated_recommendations,
    rule_based_recommendations
):
    """
    Validate Gemini recommendations against individual
    rule-based recommendations generated from assessments.
    """

    if not isinstance(generated_recommendations, list):
        raise ValueError("Gemini recommendations must be a list.")

    if not isinstance(rule_based_recommendations, list):
        raise ValueError("Rule-based recommendations must be a list.")

    accepted = []
    rejected = 0
    used_original_indices = set()
    seen_titles = set()

    for item in generated_recommendations[:15]:

        if not isinstance(item, dict):
            rejected += 1
            continue

        string_fields = [
            "recommendation_type",
            "title",
            "description",
            "priority",
            "source_category"
        ]

        if not all(
            isinstance(item.get(field), str)
            and item[field].strip()
            for field in string_fields
        ):
            rejected += 1
            continue

        priority = item["priority"].strip()

        if priority not in ALLOWED_PRIORITIES:
            rejected += 1
            continue

        action_steps = item.get("action_steps")

        if (
            not isinstance(action_steps, list)
            or not action_steps
            or len(action_steps) > 8
            or not all(
                isinstance(step, str) and step.strip()
                for step in action_steps
            )
        ):
            rejected += 1
            continue

        title = " ".join(
            item["title"].strip().lower().split()
        )

        if title in seen_titles:
            rejected += 1
            continue

        matching_index = find_matching_original(
            item,
            rule_based_recommendations,
            used_original_indices
        )

        if matching_index is None:
            rejected += 1
            continue

        used_original_indices.add(matching_index)
        seen_titles.add(title)

        accepted.append({
            "recommendation_type": item["recommendation_type"].strip(),
            "title": item["title"].strip(),
            "description": item["description"].strip(),
            "priority": priority,
            "source_category": item["source_category"].strip(),
            "action_steps": [
                step.strip()
                for step in action_steps
            ],
            "matched_original_index": matching_index
        })

    return {
        "recommendations": accepted,
        "accepted_count": len(accepted),
        "rejected_count": rejected,
        "matched_original_indices": sorted(
            used_original_indices
        )
    }
