from app.ai.adaptive_assessment.engine import (
    initialize_adaptive_state,
    update_adaptive_state_on_answer,
)
from app.ai.proficiency_engine.calculator import calculate_skill_proficiency_and_confidence
from app.models.models import Question


def test_adaptive_hysteresis_and_multi_skill_independence():
    # Scenario D: Independent question sequences per skill
    state = initialize_adaptive_state(["Python", "SQL"])
    assert state["skills"]["Python"]["current_difficulty"] == "Beginner"
    assert state["skills"]["SQL"]["current_difficulty"] == "Beginner"

    # Hysteresis: 1 correct answer does NOT jump difficulty immediately
    q_py1 = Question(id=1, skill_name="Python", topic="Fundamentals", difficulty="Beginner")
    state = update_adaptive_state_on_answer(state, q_py1, is_correct=True)
    assert state["skills"]["Python"]["current_difficulty"] == "Beginner"

    # 2nd consecutive correct answer steps Python up to Intermediate, while SQL remains Beginner
    q_py2 = Question(id=2, skill_name="Python", topic="Data Types", difficulty="Beginner")
    state = update_adaptive_state_on_answer(state, q_py2, is_correct=True)
    assert state["skills"]["Python"]["current_difficulty"] == "Intermediate"
    assert state["skills"]["SQL"]["current_difficulty"] == "Beginner"


def test_scenario_a_basic_correct_intermediate_poor_not_advanced():
    # Scenario A: All basic correct, intermediate poor -> MUST NOT be Advanced
    answers = [
        {"difficulty": "Beginner", "topic": "Fundamentals", "is_correct": True},
        {"difficulty": "Beginner", "topic": "Data Types", "is_correct": True},
        {"difficulty": "Beginner", "topic": "Functions", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "OOP", "is_correct": False},
        {"difficulty": "Intermediate", "topic": "Exception Handling", "is_correct": False},
    ]
    res = calculate_skill_proficiency_and_confidence(answers)
    assert res["proficiency_level"] != "Advanced"
    assert res["proficiency_level"] == "Beginner"


def test_scenario_b_full_evidence_grants_advanced():
    # Scenario B: Beginner, Intermediate, and >=2 Advanced across >=3 topics -> Advanced + High confidence
    answers = [
        {"difficulty": "Beginner", "topic": "Fundamentals", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "Data Structures", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "OOP", "is_correct": True},
        {"difficulty": "Advanced", "topic": "Practical Programming", "is_correct": True},
        {"difficulty": "Advanced", "topic": "Functions", "is_correct": True},
        {"difficulty": "Advanced", "topic": "Exception Handling", "is_correct": True},
    ]
    res = calculate_skill_proficiency_and_confidence(answers)
    assert res["proficiency_level"] == "Advanced"
    assert res["confidence_label"] == "High confidence"
    assert res["verification_status"] == "verified"


def test_scenario_c_inconsistent_or_insufficient_evidence():
    # Scenario C: Only 2 questions -> Insufficient evidence
    short = [
        {"difficulty": "Beginner", "topic": "Fundamentals", "is_correct": True},
        {"difficulty": "Intermediate", "topic": "OOP", "is_correct": False},
    ]
    res = calculate_skill_proficiency_and_confidence(short)
    assert res["confidence_label"] == "Low confidence"
    assert res["verification_status"] == "provisional"
    assert "Insufficient evidence" in res["recommendation"]

    # Adaptive engine requests follow-up on mixed 5-question performance
    state = initialize_adaptive_state(["Python"])
    for idx, ok in enumerate([True, True, False, True, False], start=1):
        q = Question(id=idx, skill_name="Python", topic=f"Topic{idx}", difficulty="Intermediate")
        state = update_adaptive_state_on_answer(state, q, is_correct=ok)
    assert state["skills"]["Python"]["needs_followup"] is True
