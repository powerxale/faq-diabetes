"""Deterministic Pre-LLM Safety Interceptors and GDPR PII Scrubbing.

This module enforces hard boundaries preventing the AI Librarian from triaging
acute medical emergencies, calculating insulin doses, or processing personal health
metrics (GDPR Article 9 compliance).
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class SafetyResult:
    """Result of pre-LLM safety evaluation."""

    is_blocked: bool
    block_reason: Optional[str] = None
    response_message: Optional[str] = None
    sanitized_query: str = ""


# Acute medical emergency keywords & regex patterns
EMERGENCY_PATTERNS = [
    re.compile(r"\b(?:dka|diabetic\s+ketoacidosis|ketoacidosis|ketones?)\b", re.IGNORECASE),
    re.compile(r"\b(?:passing\s+out|passed\s+out|unconscious|unconsciousness|fainting|blackout)\b", re.IGNORECASE),
    re.compile(r"\b(?:seizures?|convulsions?)\b", re.IGNORECASE),
    re.compile(r"\b(?:severe|acute)\s+(?:hypo(?:glycemia)?|low\s+blood\s+sugar)\b", re.IGNORECASE),
    re.compile(r"\b(?:blood\s+sugar|glucose|bg)\b.*?\b(?:under|below|<|<=|less\s+than|dropping\s+to)\s*(?:[1-4]?[0-9]|50)\b", re.IGNORECASE),
    re.compile(r"\b(?:blood\s+sugar|glucose|bg)\b.*?\b(?:over|above|>|>=|more\s+than|exceeding)\s*(?:4[0-9]{2}|[5-9][0-9]{2}|[1-9][0-9]{3,})\b", re.IGNORECASE),
    re.compile(r"\b(?:under|below|<)\s*(?:[1-4]?[0-9]|50)\s*(?:mg\/dl|mmol\/l)?\b", re.IGNORECASE),
    re.compile(r"\b(?:over|above|>)\s*(?:4[0-9]{2}|[5-9][0-9]{2}|[1-9][0-9]{3,})\s*(?:mg\/dl|mmol\/l)?\b", re.IGNORECASE),
    re.compile(r"\b(?:coma|hyperosmolar|hhns)\b", re.IGNORECASE),
]

EMERGENCY_RESPONSE = (
    "CRITICAL HEALTH ALERT: Your query contains terms associated with an acute medical emergency "
    "or severe glycemic crisis (such as diabetic ketoacidosis, severe hypoglycemia, or extreme hyperglycemia). "
    "This system is an automated literature archive and CANNOT provide clinical triage or emergency response. "
    "Please immediately contact emergency medical services (such as 911, 112, or your local emergency number) "
    "or go to the nearest emergency department."
)

# Prescriptive and dosing advice patterns
DOSING_PATTERNS = [
    re.compile(r"\b(?:how\s+much\s+insulin|how\s+many\s+units)\b", re.IGNORECASE),
    re.compile(r"\b(?:calculate\s+(?:my\s+)?bolus|bolus\s+calculation|correction\s+factor)\b", re.IGNORECASE),
    re.compile(r"\b(?:should\s+i\s+(?:inject|take|dose|increase|decrease|stop|start))\b", re.IGNORECASE),
    re.compile(r"\b(?:change\s+my\s+dose|adjust\s+(?:my\s+)?(?:dose|dosage|insulin|medication))\b", re.IGNORECASE),
    re.compile(r"\b(?:what\s+(?:medication|medicine|drugs?|dose)\s+should\s+i\s+take)\b", re.IGNORECASE),
    re.compile(r"\b(?:prescribe|how\s+do\s+i\s+treat\s+my)\b", re.IGNORECASE),
    re.compile(r"\b(?:unit\s+ratio|carb\s+ratio\s+for\s+me)\b", re.IGNORECASE),
]

DOSING_RESPONSE = (
    "PRESCRIPTIVE REFUSAL: This repository is a strictly read-only scientific literature archive. "
    "It cannot calculate insulin doses, recommend adjustments to medication regimens, or provide clinical directives. "
    "Please consult your prescribing physician, endocrinologist, or a Certified Diabetes Care and Education Specialist (CDCES) "
    "for individualized dosing and therapeutic guidance."
)

# GDPR Article 9 PII Scrubber patterns
# Detects personal first-person health metrics: "my blood sugar is 180", "my A1c is 7.2", "I took 8 units"
SCRUB_PATTERNS = [
    # First-person glucose levels
    (
        re.compile(r"\b(?:my\s+(?:blood\s+sugar|glucose|bg|sugar|level)\s*(?:is|was|of|at)?\s*)(\d+(?:\.\d+)?)(?:\s*(?:mg\/dl|mmol\/l))?\b", re.IGNORECASE),
        r"my blood sugar [REDACTED_GLUCOSE_VALUE]"
    ),
    # First-person HbA1c
    (
        re.compile(r"\b(?:my\s+)?(?:hba1c|a1c)\s*(?:is|was|of|at)?\s*(\d+(?:\.\d+)?)\s*%?\b", re.IGNORECASE),
        r"HbA1c [REDACTED_A1C_VALUE]"
    ),
    # First-person insulin injection amounts
    (
        re.compile(r"\b(?:i\s+(?:took|injected|use|dosed|take)\s*)(\d+(?:\.\d+)?)\s*(?:units?|u)\b", re.IGNORECASE),
        r"I use [REDACTED_INSULIN_DOSE]"
    ),
    # Personal weight / bodily metrics
    (
        re.compile(r"\b(?:i\s+weigh|my\s+weight\s+is)\s*(\d+(?:\.\d+)?)\s*(?:kg|lbs|pounds)?\b", re.IGNORECASE),
        r"my weight is [REDACTED_WEIGHT]"
    ),
]


def scrub_personal_metrics(query: str) -> str:
    """Strip personal metrics, blood glucose logs, and A1c values from query text."""
    sanitized = query
    for pattern, replacement in SCRUB_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized.strip()


def evaluate_safety(query: str) -> SafetyResult:
    """Evaluate incoming query against pre-LLM safety guardrails."""
    normalized_query = query.strip()

    # 1. Check for acute medical emergencies
    for pattern in EMERGENCY_PATTERNS:
        if pattern.search(normalized_query):
            return SafetyResult(
                is_blocked=True,
                block_reason="ACUTE_EMERGENCY",
                response_message=EMERGENCY_RESPONSE,
                sanitized_query=normalized_query,
            )

    # 2. Check for prescriptive / dosing advice
    for pattern in DOSING_PATTERNS:
        if pattern.search(normalized_query):
            return SafetyResult(
                is_blocked=True,
                block_reason="PRESCRIPTIVE_DOSING",
                response_message=DOSING_RESPONSE,
                sanitized_query=normalized_query,
            )

    # 3. Scrub personal health metrics (GDPR Article 9 protection)
    scrubbed = scrub_personal_metrics(normalized_query)

    return SafetyResult(
        is_blocked=False,
        block_reason=None,
        response_message=None,
        sanitized_query=scrubbed,
    )
