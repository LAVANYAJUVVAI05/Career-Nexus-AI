from typing import Any, Dict, List

from app.ai.career_recommender.recommender import PROFICIENCY_LEVEL_MAP
from app.ai.skill_extractor.extractor import is_valid_skill_name
from app.models.models import CareerRole, UserSkill


def analyze_skill_gaps(career: CareerRole, user_skills: List[UserSkill]) -> Dict[str, Any]:
    """
    Compare a user's skill profile against a target CareerRole's requirements.
    Strictly distinguishes:
    - matched (verified & meets/exceeds required proficiency)
    - partial (verified but below required proficiency)
    - provisional (assessed with insufficient/limited evidence; not yet verified)
    - unverified (resume-listed or manual only; never treated as verified)
    - missing (not present in user's confirmed skills)
    """
    skill_map: Dict[str, UserSkill] = {
        s.skill_name.lower(): s
        for s in user_skills
        if (s.is_confirmed or s.verification_status in ("verified", "provisional"))
        and (s.verification_status != "unverified" or is_valid_skill_name(s.skill_name))
    }

    gaps: List[Dict[str, Any]] = []
    seen_req_skills = set()
    counts = {
        "matched": 0,
        "partial": 0,
        "provisional": 0,
        "unverified": 0,
        "missing": 0,
    }

    for req in career.requirements:
        sk_key = req.skill_name.strip().lower()
        if sk_key in seen_req_skills:
            continue
        seen_req_skills.add(sk_key)
        req_lvl_num = PROFICIENCY_LEVEL_MAP.get(req.expected_proficiency, 2.0)
        u_skill = skill_map.get(req.skill_name.lower())

        if not u_skill:
            gap_cat = "missing"
            curr_prof = "None"
            verification_status = "missing"
            confidence_label = "None"
            gap_mag = req_lvl_num
            priority = "High" if req.requirement_type == "required" else "Medium"
            status_reason = (
                f"{req.skill_name} is a {req.requirement_type} skill for {career.title}, "
                "but it was not found in your confirmed skills or assessment history."
            )
            improvement_needed = (
                f"Learn {req.skill_name} fundamentals and build practical experience up to {req.expected_proficiency} level, then verify via assessment."
            )
        elif u_skill.verification_status == "unverified":
            gap_cat = "unverified"
            curr_prof = "Unverified (Resume)"
            verification_status = "unverified"
            confidence_label = u_skill.confidence_label
            gap_mag = round(req_lvl_num * 0.75, 1)
            priority = "High" if req.requirement_type == "required" else "Medium"
            status_reason = (
                f"{req.skill_name} is listed in your profile/resume, but has not been verified through an adaptive assessment."
            )
            improvement_needed = (
                f"Take an adaptive assessment for {req.skill_name} to verify whether you meet the {req.expected_proficiency} requirement."
            )
        elif u_skill.verification_status == "provisional":
            gap_cat = "provisional"
            curr_lvl_num = PROFICIENCY_LEVEL_MAP.get(u_skill.proficiency_level, 1.0)
            curr_prof = f"{u_skill.proficiency_level} (Provisional)"
            verification_status = "provisional"
            confidence_label = u_skill.confidence_label
            gap_mag = round(max(0.5, req_lvl_num - curr_lvl_num * 0.7), 1)
            priority = "High" if req.requirement_type == "required" else "Medium"
            status_reason = (
                f"{req.skill_name} was assessed at {u_skill.proficiency_level}, but evidence confidence is {u_skill.confidence_label} (insufficient/limited sample)."
            )
            improvement_needed = (
                f"Complete additional adaptive questions in {req.skill_name} to confirm {req.expected_proficiency} proficiency with higher confidence."
            )
        else:
            curr_prof = u_skill.proficiency_level
            verification_status = "verified"
            confidence_label = u_skill.confidence_label
            curr_lvl_num = PROFICIENCY_LEVEL_MAP.get(curr_prof, 1.0)
            diff = max(0.0, req_lvl_num - curr_lvl_num)
            gap_mag = round(diff, 1)
            if diff == 0.0:
                gap_cat = "matched"
                priority = "None"
                status_reason = (
                    f"Verified {curr_prof} proficiency ({u_skill.confidence_label}) meets or exceeds the {req.expected_proficiency} requirement."
                )
                improvement_needed = "No gap — maintain proficiency through applied projects."
            else:
                gap_cat = "partial"
                priority = (
                    "High"
                    if (req.requirement_type == "required" and diff >= 1.5)
                    else "Medium"
                )
                status_reason = (
                    f"Verified at {curr_prof} ({u_skill.confidence_label}), which is below the {req.expected_proficiency} level expected for {career.title}."
                )
                improvement_needed = (
                    f"Bridge the gap from {curr_prof} to {req.expected_proficiency} via targeted practice and re-assessment."
                )

        counts[gap_cat] += 1
        gaps.append(
            {
                "skill_name": req.skill_name,
                "requirement_type": req.requirement_type,
                "gap_category": gap_cat,
                "verification_status": verification_status,
                "confidence_label": confidence_label,
                "required_proficiency": req.expected_proficiency,
                "current_proficiency": curr_prof,
                "gap_magnitude": gap_mag,
                "learning_priority": priority,
                "status_reason": status_reason,
                "improvement_needed": improvement_needed,
            }
        )

    prio_order = {"High": 0, "Medium": 1, "Low": 2, "None": 3}
    gaps.sort(key=lambda g: (prio_order.get(g["learning_priority"], 3), -g["gap_magnitude"]))

    req_gaps = [g for g in gaps if g["requirement_type"] == "required"]
    req_matched = sum(1 for g in req_gaps if g["gap_category"] == "matched")
    pref_gaps = [g for g in gaps if g["requirement_type"] == "preferred"]
    pref_matched = sum(1 for g in pref_gaps if g["gap_category"] == "matched")

    return {
        "career_id": career.id,
        "career_title": career.title,
        "summary": counts,
        "readiness_summary": {
            "required_matched": req_matched,
            "required_total": len(req_gaps),
            "preferred_matched": pref_matched,
            "preferred_total": len(pref_gaps),
            "explanation": (
                f"You have verified {req_matched} of {len(req_gaps)} required skills "
                f"and {pref_matched} of {len(pref_gaps)} preferred skills for {career.title}. "
                f"{counts['unverified'] + counts['provisional']} skill(s) need assessment verification, "
                f"and {counts['missing']} skill(s) are missing."
            ),
        },
        "gaps": gaps,
    }
