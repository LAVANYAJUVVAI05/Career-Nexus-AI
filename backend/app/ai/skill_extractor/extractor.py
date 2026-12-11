import json
import re
from functools import lru_cache
from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings


@lru_cache(maxsize=1)
def load_skill_taxonomy() -> Dict[str, Any]:
    """Load the canonical skill taxonomy JSON."""
    tax_path = settings.DATA_DIR / "skill_taxonomy.json"
    with open(tax_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_skill_categories() -> List[str]:
    return load_skill_taxonomy().get("categories", [])


INVALID_SKILL_TOKENS = {
    "ui", "ux", "it", "na", "n/a", "none", "null", "test", "etc",
    "and", "or", "with", "the", "for", "from", "using", "other", "skill", "skills",
}


def is_valid_skill_name(raw_name: str) -> bool:
    """Validate that a skill name is a legitimate technical/soft skill and not a noise fragment."""
    cleaned = raw_name.strip().lower()
    if not cleaned:
        return False
    taxonomy = load_skill_taxonomy()
    for skill in taxonomy.get("skills", []):
        if skill["name"].lower() == cleaned or cleaned in [a.lower() for a in skill.get("aliases", [])]:
            return True
    if cleaned in INVALID_SKILL_TOKENS:
        return False
    if not re.search(r"[a-z]", cleaned):
        return False
    if len(cleaned) < 2 and cleaned not in ("c", "r"):
        return False
    if len(cleaned) == 2 and cleaned not in ("c#", "go", "r"):
        return False
    return True


def normalize_skill_name(raw_name: str) -> Dict[str, str]:
    """Normalize a user-entered or extracted skill name to the canonical taxonomy if possible."""
    taxonomy = load_skill_taxonomy()
    cleaned = raw_name.strip().lower()
    for skill in taxonomy.get("skills", []):
        if skill["name"].lower() == cleaned or cleaned in [a.lower() for a in skill.get("aliases", [])]:
            return {
                "skill_name": skill["name"],
                "category": skill["category"],
                "skill_type": skill.get("type", "technical"),
            }
    return {
        "skill_name": raw_name.strip(),
        "category": "Tools and Frameworks",
        "skill_type": "technical",
    }


def _alias_pattern(alias: str) -> str:
    escaped = re.escape(alias.lower())
    if "+" in alias or "." in alias or "/" in alias:
        return rf"(?<!\w){escaped}(?!\w)"
    return rf"\b{escaped}\b"


def extract_skills_from_text(cleaned_text: str) -> List[Dict[str, Any]]:
    """
    Extract normalized technical and soft skills from resume text using:
    1. Boundary-aware alias matching with exact line-level evidence & mention counts.
    2. Conservative TF-IDF semantic similarity fallback for multi-term concepts (>= 0.35).
    Note: Extracted skills are NEVER marked as verified.
    """
    if not cleaned_text or not cleaned_text.strip():
        return []

    taxonomy = load_skill_taxonomy()
    skills_catalog = taxonomy.get("skills", [])
    lines = [ln.strip() for ln in cleaned_text.split("\n") if ln.strip()]
    lower_text = cleaned_text.lower()

    found: Dict[str, Dict[str, Any]] = {}

    # Stage 1: Boundary-aware alias matching
    for skill in skills_catalog:
        canonical = skill["name"]
        aliases = skill.get("aliases", [canonical.lower()])
        matched_lines: List[str] = []

        for alias in aliases:
            pattern = _alias_pattern(alias)
            if re.search(pattern, lower_text):
                for line in lines:
                    if re.search(pattern, line.lower()) and line not in matched_lines:
                        matched_lines.append(line)

        if matched_lines:
            first_snippet = matched_lines[0][:200]
            mention_note = f" ({len(matched_lines)} mentions)" if len(matched_lines) > 1 else ""
            found[canonical] = {
                "skill_name": canonical,
                "category": skill["category"],
                "skill_type": skill.get("type", "technical"),
                "evidence_snippet": f"{first_snippet}{mention_note}",
            }

    # Stage 2: Conservative TF-IDF semantic similarity check for multi-word skills
    if lines:
        corpus_docs = [" ".join([s["name"]] + s.get("aliases", [])) for s in skills_catalog]
        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            tfidf_matrix = vectorizer.fit_transform([cleaned_text] + corpus_docs)
            resume_vec = tfidf_matrix[0:1]
            skill_vecs = tfidf_matrix[1:]
            sims = cosine_similarity(resume_vec, skill_vecs).flatten()
            for idx, sim in enumerate(sims):
                skill = skills_catalog[idx]
                canonical = skill["name"]
                if canonical not in found and sim >= 0.35 and len(canonical.split()) >= 2:
                    found[canonical] = {
                        "skill_name": canonical,
                        "category": skill["category"],
                        "skill_type": skill.get("type", "technical"),
                        "evidence_snippet": f"Contextually inferred via TF-IDF similarity ({sim:.2f})",
                    }
        except ValueError:
            pass

    return list(found.values())
