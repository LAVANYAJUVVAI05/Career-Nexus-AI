from typing import Any, Dict, List

from app.core.config import settings

DIFFICULTY_WEIGHTS = {
    "Beginner": 1.0,
    "Intermediate": 1.5,
    "Advanced": 2.0,
}


def calculate_skill_proficiency_and_confidence(
    answers: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Transparent, explainable proficiency and evidence confidence calculation.

    Strictly separates:
    1. Assessment score (raw_accuracy & difficulty-weighted proficiency_score)
    2. Estimated proficiency (Beginner | Intermediate | Advanced | Unverified)
    3. Confidence in that proficiency (Low | Medium | High confidence + confidence_score)
    4. Evidence sufficiency (Insufficient | Limited | Sufficient)

    Critical Proficiency Protection Rules:
    - Beginner: Basic concepts demonstrated, limited intermediate, or no sufficient advanced evidence.
    - Intermediate: Consistent intermediate performance (>=1 Intermediate/Advanced correct, >=2 topics).
    - Advanced: Requires >=2 Advanced questions answered correctly, >=3 topics covered, and score >= 78.
    - Insufficient Evidence: <3 questions or <2 topics -> labelled provisional with recommendation.
    """
    n = len(answers)
    if n == 0:
        return {
            "questions_asked": 0,
            "correct_count": 0,
            "raw_accuracy": 0.0,
            "proficiency_score": 0.0,
            "proficiency_level": "Unverified",
            "confidence_score": 0.0,
            "confidence_label": "Low confidence",
            "evidence_sufficiency": "Insufficient",
            "verification_status": "unverified",
            "topic_breakdown": {},
            "strengths": [],
            "improvements": [],
            "recommendation": "Insufficient evidence – additional assessment recommended.",
        }

    correct_count = sum(1 for a in answers if a["is_correct"])
    raw_accuracy = round((correct_count / n) * 100.0, 1)

    total_weight = sum(DIFFICULTY_WEIGHTS.get(a["difficulty"], 1.0) for a in answers)
    earned_weight = sum(
        DIFFICULTY_WEIGHTS.get(a["difficulty"], 1.0) for a in answers if a["is_correct"]
    )
    weighted_score = (earned_weight / total_weight) * 100.0 if total_weight > 0 else 0.0

    # Topic breakdown
    topic_breakdown: Dict[str, Dict[str, Any]] = {}
    for a in answers:
        t = a["topic"]
        if t not in topic_breakdown:
            topic_breakdown[t] = {"correct": 0, "total": 0, "accuracy": 0.0}
        topic_breakdown[t]["total"] += 1
        if a["is_correct"]:
            topic_breakdown[t]["correct"] += 1
    for t, stats in topic_breakdown.items():
        stats["accuracy"] = round((stats["correct"] / stats["total"]) * 100.0, 1)

    unique_topics = len(topic_breakdown)
    adv_correct = sum(1 for a in answers if a["is_correct"] and a["difficulty"] == "Advanced")
    int_or_adv_correct = sum(
        1 for a in answers if a["is_correct"] and a["difficulty"] in ("Intermediate", "Advanced")
    )
    beg_wrong = any(not a["is_correct"] and a["difficulty"] == "Beginner" for a in answers)
    inconsistent_pattern = beg_wrong and int_or_adv_correct > 0

    # Critical Proficiency Protection Rules (Ceiling Guards)
    if int_or_adv_correct == 0:
        # Only Beginner questions answered correctly -> cap at Beginner
        weighted_score = min(weighted_score, 52.0)
    elif adv_correct < 2 or unique_topics < 3:
        # Missing multiple Advanced evidence or insufficient topic breadth -> cap at Intermediate
        weighted_score = min(weighted_score, 76.0)

    proficiency_score = round(weighted_score, 1)

    if (
        proficiency_score >= settings.PROFICIENCY_ADVANCED_THRESHOLD
        and adv_correct >= 2
        and unique_topics >= 3
    ):
        proficiency_level = "Advanced"
    elif (
        proficiency_score >= settings.PROFICIENCY_INTERMEDIATE_THRESHOLD
        and int_or_adv_correct >= 1
        and unique_topics >= 2
    ):
        proficiency_level = "Intermediate"
    else:
        proficiency_level = "Beginner"

    strengths = [t for t, s in topic_breakdown.items() if s["accuracy"] >= 70.0]
    improvements = [t for t, s in topic_breakdown.items() if s["accuracy"] < 70.0]

    # Evidence Confidence (strictly separate from proficiency!)
    sample_factor = min(n / 6.0, 1.0) * 35.0
    topic_factor = min(unique_topics / 4.0, 1.0) * 25.0
    unique_diffs = len({a["difficulty"] for a in answers})
    diff_factor = min(unique_diffs / 3.0, 1.0) * 20.0

    p = correct_count / n
    variance_norm = 4.0 * p * (1.0 - p)
    consistency_penalty = 8.0 if inconsistent_pattern else 0.0
    consistency_factor = max(0.0, (1.0 - 0.5 * variance_norm) * 20.0 - consistency_penalty)

    raw_confidence = min(100.0, sample_factor + topic_factor + diff_factor + consistency_factor)

    # Evidence sufficiency & confidence cap when sample/topics are insufficient
    if n < 3 or unique_topics < 2:
        evidence_sufficiency = "Insufficient"
        confidence_score = round(min(raw_confidence, 42.0), 1)
        confidence_label = "Low confidence"
        verification_status = "provisional"
        recommendation = (
            "Insufficient evidence – fewer than 3 questions or 2 topics assessed; "
            "proficiency is provisional and additional assessment is recommended."
        )
    elif raw_confidence < 45.0 or (n < 5 and inconsistent_pattern):
        evidence_sufficiency = "Limited"
        confidence_score = round(raw_confidence, 1)
        confidence_label = "Low confidence"
        verification_status = "provisional"
        recommendation = (
            "Provisional estimate due to limited or inconsistent evidence – "
            "additional assessment recommended."
        )
    elif raw_confidence < 72.0:
        evidence_sufficiency = "Limited" if n < 5 else "Sufficient"
        confidence_score = round(raw_confidence, 1)
        confidence_label = "Medium confidence"
        verification_status = "verified"
        if inconsistent_pattern:
            recommendation = (
                f"Solid {proficiency_level} estimate, though mixed foundational/advanced answers "
                "lowered confidence. Review weak topics."
            )
        else:
            recommendation = (
                f"Solid {proficiency_level} evidence. Assess advanced topics to reach High confidence."
                if proficiency_level != "Advanced"
                else "Strong verified proficiency across multiple topics."
            )
    else:
        evidence_sufficiency = "Sufficient"
        confidence_score = round(raw_confidence, 1)
        confidence_label = "High confidence"
        verification_status = "verified"
        recommendation = (
            f"High-confidence {proficiency_level} proficiency verified across {unique_topics} topics."
        )

    return {
        "questions_asked": n,
        "correct_count": correct_count,
        "raw_accuracy": raw_accuracy,
        "proficiency_score": proficiency_score,
        "proficiency_level": proficiency_level,
        "confidence_score": confidence_score,
        "confidence_label": confidence_label,
        "evidence_sufficiency": evidence_sufficiency,
        "verification_status": verification_status,
        "topic_breakdown": topic_breakdown,
        "strengths": strengths,
        "improvements": improvements,
        "recommendation": recommendation,
    }
