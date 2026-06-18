"""Lenient parsing of the Mediator's structured output.

The Mediator is asked to emit four sections: FINAL_CODE, VERDICT, SUMMARY,
RESIDUAL_RISKS. Smaller local models won't always follow this perfectly, so the
parser is forgiving: if a section is missing, its field is empty and the raw
text is always retained, so nothing is ever lost.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .util import extract_last_code_block

_SECTION_NAMES = ("FINAL_CODE", "VERDICT", "SUMMARY", "RESIDUAL_RISKS")
_HEADER_RE = re.compile(
    r"^[#>*\-\s]*(FINAL_CODE|VERDICT|SUMMARY|RESIDUAL_RISKS)[:*\s]*$",
    re.MULTILINE | re.IGNORECASE,
)


@dataclass
class MediatorVerdictSchema:
    agreement: float
    open_issues: int
    verdicts: list[dict]

@dataclass
class MediatorResult:
    final_code: str | None
    security_verdict: str  # "PASS" / "FAIL" / "" if unknown
    requirement_verdict: str  # "MET" / "NOT MET" / "" if unknown
    verdict_text: str
    summary: str
    residual_risks: str
    raw: str
    verdict_data: MediatorVerdictSchema | None = None

    @property
    def shipped(self) -> bool:
        """True only if both verdicts are explicitly positive."""
        return self.security_verdict == "PASS" and self.requirement_verdict == "MET"


def _split_sections(text: str) -> dict[str, str]:
    matches = list(_HEADER_RE.finditer(text))
    sections: dict[str, str] = {}
    for i, m in enumerate(matches):
        name = m.group(1).upper()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def _read_verdict_json(verdict_text: str) -> tuple[str, str, MediatorVerdictSchema | None]:
    import json
    
    security, requirement = "", ""
    verdict_data = None
    
    json_str = extract_last_code_block(verdict_text) or verdict_text
    json_str = json_str.strip()
    if json_str.startswith("```json"):
        json_str = json_str[7:]
    if json_str.endswith("```"):
        json_str = json_str[:-3]
    json_str = json_str.strip()
    
    try:
        data = json.loads(json_str)
        verdict_data = MediatorVerdictSchema(
            agreement=float(data.get("agreement", 0.0)),
            open_issues=int(data.get("open_issues", 0)),
            verdicts=data.get("verdicts", [])
        )
        
        has_sec_fail = any(v.get("finding_type") == "security" and v.get("resolution") != "fixed" for v in verdict_data.verdicts)
        security = "FAIL" if has_sec_fail else "PASS"
        
        has_spec_fail = any(v.get("finding_type") == "spec" and v.get("resolution") != "fixed" for v in verdict_data.verdicts)
        requirement = "NOT MET" if has_spec_fail else "MET"
        
    except Exception:
        # Fallback to old text parsing
        sec = re.search(r"security\s*[:\-]\s*(PASS|FAIL)", verdict_text, re.IGNORECASE)
        if sec:
            security = sec.group(1).upper()
        req = re.search(r"requirement\s*[:\-]\s*(NOT\s*MET|MET)", verdict_text, re.IGNORECASE)
        if req:
            requirement = "NOT MET" if "NOT" in req.group(1).upper() else "MET"
            
    return security, requirement, verdict_data


def parse_mediator(text: str) -> MediatorResult:
    sections = _split_sections(text)

    final_block = sections.get("FINAL_CODE", "")
    # Prefer a fenced block inside FINAL_CODE; fall back to any code block in the reply.
    final_code = extract_last_code_block(final_block) or extract_last_code_block(text)

    verdict_text = sections.get("VERDICT", "")
    security, requirement, verdict_data = _read_verdict_json(verdict_text or text)

    return MediatorResult(
        final_code=final_code,
        security_verdict=security,
        requirement_verdict=requirement,
        verdict_text=verdict_text,
        summary=sections.get("SUMMARY", ""),
        residual_risks=sections.get("RESIDUAL_RISKS", ""),
        raw=text,
        verdict_data=verdict_data,
    )
