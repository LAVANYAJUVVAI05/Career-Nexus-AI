import re
from pathlib import Path
from typing import Any, Dict, List

import docx
import fitz  # PyMuPDF


SECTION_PATTERNS = {
    "summary": r"^(summary|professional summary|objective|about me|profile)\b",
    "skills": r"^(skills|technical skills|core competencies|technologies|tech stack|tools)\b",
    "education": r"^(education|academic background|academics|qualifications)\b",
    "projects": r"^(projects|academic projects|personal projects|key projects)\b",
    "experience": r"^(experience|work experience|internships|employment|professional experience)\b",
    "certifications": r"^(certifications|certificates|licenses|courses|achievements)\b",
}


def extract_text_from_file(file_path: str, file_type: str) -> str:
    """Extract raw text from a PDF or DOCX resume file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {file_path}")

    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        try:
            doc = fitz.open(str(path))
        except Exception as exc:
            raise ValueError(f"Could not open PDF file (it may be corrupted or invalid): {exc}") from exc
        try:
            if doc.is_encrypted:
                raise ValueError("Password-protected or encrypted PDFs are not supported. Please upload an unlocked PDF.")
            pages = [page.get_text("text") for page in doc]
        finally:
            doc.close()
        return "\n".join(pages)
    elif ext == "docx":
        try:
            document = docx.Document(str(path))
        except Exception as exc:
            raise ValueError(f"Could not open DOCX file (it may be corrupted or invalid): {exc}") from exc
        parts: List[str] = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def preprocess_text(raw_text: str) -> str:
    """Normalize line breaks and whitespace while preserving section structure."""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for line in text.split("\n"):
        cleaned = re.sub(r"[ \t]+", " ", line).strip()
        if cleaned:
            lines.append(cleaned)
    return "\n".join(lines)


def extract_sections(cleaned_text: str) -> Dict[str, str]:
    """Segment resume text into logical sections based on heading heuristics."""
    sections: Dict[str, List[str]] = {k: [] for k in SECTION_PATTERNS}
    sections["other"] = []
    current_section = "other"

    for line in cleaned_text.split("\n"):
        normalized_line = re.sub(r"[:\-_|]+$", "", line.strip()).lower()
        matched_section = None
        if len(normalized_line.split()) <= 5:
            for sec_name, pattern in SECTION_PATTERNS.items():
                if re.match(pattern, normalized_line, flags=re.IGNORECASE):
                    matched_section = sec_name
                    break
        if matched_section:
            current_section = matched_section
        else:
            sections[current_section].append(line)

    return {k: "\n".join(v).strip() for k, v in sections.items() if v}


def parse_education(section_text: str) -> List[Dict[str, Any]]:
    """Extract structured education entries from the education section."""
    if not section_text:
        return []
    entries: List[Dict[str, Any]] = []
    lines = [ln.strip() for ln in section_text.split("\n") if ln.strip()]
    year_re = re.compile(r"(19|20)\d{2}\s*(?:[-–to]+\s*(?:(19|20)\d{2}|present|expected))?", re.IGNORECASE)
    degree_re = re.compile(
        r"\b(b\.?tech|b\.?e\.?|m\.?tech|b\.?sc|m\.?sc|bca|mca|bachelor|master|diploma|high school|intermediate)\b",
        re.IGNORECASE,
    )

    buffer: List[str] = []
    for line in lines:
        buffer.append(line)
        if len(buffer) >= 2 or year_re.search(line):
            combined = " — ".join(buffer)
            yr_match = year_re.search(combined)
            deg_match = degree_re.search(combined)
            entries.append(
                {
                    "institution": buffer[0][:250],
                    "degree": deg_match.group(0) if deg_match else None,
                    "field_of_study": None,
                    "year_range": yr_match.group(0) if yr_match else None,
                    "details": combined[:500],
                }
            )
            buffer = []
    if buffer:
        combined = " — ".join(buffer)
        entries.append(
            {
                "institution": buffer[0][:250],
                "degree": None,
                "field_of_study": None,
                "year_range": None,
                "details": combined[:500],
            }
        )
    return entries[:6]


def parse_projects(section_text: str, known_skills: List[str]) -> List[Dict[str, Any]]:
    """Extract project titles, descriptions, and mentioned technologies."""
    if not section_text:
        return []
    lines = [ln.strip() for ln in section_text.split("\n") if ln.strip()]
    projects: List[Dict[str, Any]] = []
    current_title: str | None = None
    current_desc: List[str] = []

    for line in lines:
        is_bullet = line.startswith(("-", "•", "*", "▪"))
        if not is_bullet and len(line.split()) <= 10 and current_title is None:
            current_title = line.lstrip("-•*▪ ").strip()
        elif not is_bullet and len(line.split()) <= 8 and current_desc:
            projects.append(
                _build_project_dict(current_title or "Project", current_desc, known_skills)
            )
            current_title = line.lstrip("-•*▪ ").strip()
            current_desc = []
        else:
            current_desc.append(line.lstrip("-•*▪ ").strip())

    if current_title or current_desc:
        projects.append(
            _build_project_dict(current_title or "Academic Project", current_desc, known_skills)
        )
    return projects[:8]


def _build_project_dict(title: str, desc_lines: List[str], known_skills: List[str]) -> Dict[str, Any]:
    desc = " ".join(desc_lines).strip()
    full = f"{title} {desc}".lower()
    techs = [s for s in known_skills if re.search(rf"(?<!\w){re.escape(s.lower())}(?!\w)", full)]
    return {
        "title": title[:250],
        "description": desc[:800] if desc else title[:250],
        "technologies": techs[:10],
    }


def parse_experience(section_text: str) -> List[Dict[str, Any]]:
    """Extract work/internship experience items."""
    if not section_text:
        return []
    lines = [ln.strip() for ln in section_text.split("\n") if ln.strip()]
    items: List[Dict[str, Any]] = []
    dur_re = re.compile(
        r"((jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*\d{4}|\d{4}\s*[-–]\s*(\d{4}|present))",
        re.IGNORECASE,
    )
    current_role: str | None = None
    current_desc: List[str] = []
    current_dur: str | None = None

    for line in lines:
        is_bullet = line.startswith(("-", "•", "*", "▪"))
        if not is_bullet and len(line.split()) <= 12:
            if current_role:
                items.append(
                    {
                        "role": current_role[:250],
                        "organization": None,
                        "duration": current_dur,
                        "description": " ".join(current_desc)[:800],
                    }
                )
                current_desc = []
                current_dur = None
            current_role = line
            m = dur_re.search(line)
            if m:
                current_dur = m.group(0)
        else:
            current_desc.append(line.lstrip("-•*▪ ").strip())
            if not current_dur:
                m = dur_re.search(line)
                if m:
                    current_dur = m.group(0)

    if current_role or current_desc:
        items.append(
            {
                "role": (current_role or "Experience")[:250],
                "organization": None,
                "duration": current_dur,
                "description": " ".join(current_desc)[:800],
            }
        )
    return items[:6]


def parse_certifications(section_text: str) -> List[Dict[str, Any]]:
    """Extract certifications list."""
    if not section_text:
        return []
    certs: List[Dict[str, Any]] = []
    for line in section_text.split("\n"):
        cleaned = line.lstrip("-•*▪ ").strip()
        if len(cleaned) >= 4:
            parts = re.split(r"\s*[-–|]\s*", cleaned, maxsplit=1)
            certs.append(
                {
                    "name": parts[0][:250],
                    "issuer": parts[1][:250] if len(parts) > 1 else None,
                }
            )
    return certs[:10]
