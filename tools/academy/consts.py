"""Enumerations and fixed vocabularies (design D3, D6, D11)."""
from __future__ import annotations

import re

KNOWN_SCHEMAS = {1}

RECORD_TYPES = ["session", "assessment", "mock-interview", "maintenance"]
STATUSES = ["in-progress", "interrupted", "completed"]
CLOSED_STATUSES = ["interrupted", "completed"]
ACTIVITIES = ["lesson-check", "explanation", "exercise", "assessment-item", "mock", "retention-check"]
MODES = ["independent", "guided", "ai-assisted"]
NOVELTIES = ["unseen", "variant", "repeat"]
DIFFICULTIES = ["easy", "medium", "hard", "n/a"]
OUTCOMES = ["pass", "partial", "fail"]
ASSESSMENT_SUBTYPES = ["baseline", "weekly", "monthly", "final"]
MOCK_FORMATS = ["coding", "system-design", "practical", "pair", "agentic", "behavioral"]
WEAKNESS_ACTIONS = ["opened", "reinforced", "resolved"]
EXERCISE_KINDS = ["coding", "sql", "debugging", "code-review", "refactoring", "performance",
                  "incident", "conceptual", "design", "agentic"]
VERDICTS = ["strong-no-hire", "no-hire", "lean-hire", "hire", "strong-hire"]
DIMENSIONS = ["concept", "application", "correctness", "efficiency", "communication", "judgment"]
EXERCISE_PACKAGES = {"fastapi", "httpx", "pytest-asyncio", "psycopg", "pytest"}

MOCK_DIMENSIONS = {
    "coding": ["problem-solving", "correctness", "efficiency", "code-quality", "testing", "communication"],
    "system-design": ["requirements", "architecture", "data-model", "scaling-reliability", "judgment", "communication"],
    "practical": ["investigation", "correctness", "testing", "code-quality", "communication"],
    "pair": ["collaboration", "correctness", "incremental-delivery", "adaptability", "communication"],
    "agentic": ["decomposition", "agent-instructions", "verification", "judgment", "correctness", "communication"],
    "behavioral": ["star-structure", "ownership", "impact", "judgment", "communication"],
}
KEY_DIMENSION = {"coding": "correctness", "practical": "correctness", "pair": "correctness",
                 "system-design": "judgment", "agentic": "judgment", "behavioral": "judgment"}
AGENTIC_TRANSCRIPT_DIMENSIONS = ["decomposition", "agent-instructions", "verification"]

TRACK_PREFIX = {"python": "py", "algorithms": "algo", "databases": "db", "backend": "be",
                "distributed-systems": "ds", "system-design": "sd", "practical-engineering": "prac",
                "fintech": "fin", "infrastructure": "infra", "leadership": "lead",
                "pair-programming": "pair", "ai-assisted-coding": "ai"}
TRACKS = list(TRACK_PREFIX)

RE_DATE = r"\d{4}-\d{2}-\d{2}"
RE_RECORD_ID = re.compile(rf"^{RE_DATE}-\d{{2,}}$")
RE_EVIDENCE_ID = re.compile(rf"^({RE_DATE}-\d{{2,}})\.e(\d+)$")
RE_WEAKNESS_ID = re.compile(rf"^({RE_DATE}-\d{{2,}})\.w(\d+)$")
RE_EXERCISE_ID = re.compile(rf"^ex-{RE_DATE}-\d{{2,}}$")
RE_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$")
RE_COMPETENCY = re.compile(r"^[a-z]+\.[a-z0-9][a-z0-9-]*$")
