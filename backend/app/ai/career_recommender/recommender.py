from typing import Any, Dict, List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.skill_extractor.extractor import is_valid_skill_name
from app.models.models import CareerRole, UserSkill

PROFICIENCY_LEVEL_MAP = {
    "Unverified": 0.0,
    "Beginner": 1.0,
    "Intermediate": 2.0,
    "Advanced": 3.0,
}


def compute_career_recommendations(
    careers: List[CareerRole],
    user_skills: List[UserSkill],
    resume_text: str = "",
) -> List[Dict[str, Any]]:
    """
    Two-stage explainable career recommendation engine:
    - Stage 'preliminary': when user has no fully verified skills yet (uses resume-listed/provisional skills).
    - Stage 'verified': when user has at least one verified skill (prioritizes demonstrated proficiency).
    Required skills carry higher effective weight than preferred skills, and provisional/unverified
    skills never receive full verified credit.
    """
    eligible_skills = [
        s for s in user_skills
        if (s.is_confirmed or s.verification_status in ("verified", "provisional"))
        and (s.verification_status != "unverified" or is_valid_skill_name(s.skill_name))
    ]
    skill_map: Dict[str, UserSkill] = {s.skill_name.lower(): s for s in eligible_skills}
    has_verified = any(s.verification_status == "verified" for s in eligible_skills)
    stage = "verified" if has_verified else "preliminary"

    results: List[Dict[str, Any]] = []

    for career in careers:
        reqs = career.requirements
        if not reqs:
            continue

        total_weight = 0.0
        earned_weight = 0.0
        matching_skills: List[str] = []
        partial_skills: List[str] = []
        missing_skills: List[str] = []
        required_total = 0
        required_present = 0

        for req in reqs:
            eff_weight = req.weight * (1.5 if req.requirement_type == "required" else 0.75)
            total_weight += eff_weight
            if req.requirement_type == "required":
                required_total += 1

            u_skill = skill_map.get(req.skill_name.lower())
            req_lvl = PROFICIENCY_LEVEL_MAP.get(req.expected_proficiency, 2.0)

            if not u_skill:
                missing_skills.append(req.skill_name)
                continue

            if req.requirement_type == "required":
                required_present += 1

            if u_skill.verification_status == "unverified":
                credit = 0.35 if stage == "preliminary" else 0.25
                partial_skills.append(f"{req.skill_name} (Unverified)")
            elif u_skill.verification_status == "provisional":
                user_lvl = PROFICIENCY_LEVEL_MAP.get(u_skill.proficiency_level, 1.0)
                raw_ratio = min(user_lvl / req_lvl, 1.0) if req_lvl > 0 else 1.0
                credit = raw_ratio * 0.70
                partial_skills.append(f"{req.skill_name} ({u_skill.proficiency_level} • Provisional)")
            else:
                user_lvl = PROFICIENCY_LEVEL_MAP.get(u_skill.proficiency_level, 1.0)
                credit = min(user_lvl / req_lvl, 1.0) if req_lvl > 0 else 1.0
                if credit >= 0.99:
                    matching_skills.append(req.skill_name)
                else:
                    partial_skills.append(
                        f"{req.skill_name} ({u_skill.proficiency_level} -> {req.expected_proficiency})"
                    )

            earned_weight += eff_weight * credit

        base_score = (earned_weight / total_weight) * 95.0 if total_weight > 0 else 0.0

        # Realism guard: if none of the required skills are present, cap score
        if required_total > 0 and required_present == 0:
            base_score = min(base_score, 22.0)

        # Optional semantic alignment bonus (up to 5 points) from resume text
        semantic_bonus = 0.0
        if resume_text and resume_text.strip() and required_present > 0:
            try:
                role_doc = f"{career.title} {career.description} {' '.join(career.relevant_tools or [])}"
                vec = TfidfVectorizer(stop_words="english")
                mat = vec.fit_transform([resume_text, role_doc])
                sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
                semantic_bonus = min(5.0, sim * 15.0)
            except ValueError:
                semantic_bonus = 0.0

        compatibility_score = round(min(100.0, base_score + semantic_bonus), 1)

        if stage == "preliminary":
            explanation = (
                f"Preliminary match based on {len(partial_skills)} unverified/provisional skill(s) "
                f"for {career.title}. Complete adaptive assessments to verify proficiency."
            )
        else:
            explanation = (
                f"Verified match: {len(matching_skills)} skill(s) meet target proficiency, "
                f"{len(partial_skills)} need verification or upskilling, and {len(missing_skills)} are missing."
            )

        next_steps: List[str] = []
        unverified_reqs = [
            r.skill_name
            for r in reqs
            if r.skill_name.lower() in skill_map
            and skill_map[r.skill_name.lower()].verification_status in ("unverified", "provisional")
        ]
        if unverified_reqs:
            next_steps.append(f"Verify via adaptive assessment: {', '.join(unverified_reqs[:3])}")
        if missing_skills:
            next_steps.append(f"Learn missing core skills: {', '.join(missing_skills[:3])}")
        if not next_steps:
            next_steps.append("Build a capstone project and generate your career readiness report.")

        results.append(
            {
                "career_id": career.id,
                "slug": career.slug,
                "title": career.title,
                "category": career.category,
                "description": career.description,
                "stage": stage,
                "compatibility_score": compatibility_score,
                "matching_skills": matching_skills,
                "partial_skills": partial_skills,
                "missing_skills": missing_skills,
                "explanation": explanation,
                "next_steps": next_steps,
            }
        )

    results.sort(key=lambda x: x["compatibility_score"], reverse=True)
    return results
