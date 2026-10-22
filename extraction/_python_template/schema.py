"""يبني الـ schema والتعليمات من spec.py — غالبًا ما تحتاجين تعدلين هنا."""
from __future__ import annotations

from extraction._python_template.spec import CATEGORY, NOTES, RULES_TXT, SPEC
from extraction.common.schema_utils import field_schema, object_schema, question_line

SCHEMA_NAME = f"{CATEGORY.lower()}_v1"
PROMPT_VERSION = f"{CATEGORY.lower()}-v1.0"
GENERAL = SPEC


def build_schema() -> dict:
    return object_schema({k: field_schema(t, o) for k, q, t, o in GENERAL})


def build_system() -> str:
    return RULES_TXT + "\nالأسئلة (لكل واحد value و evidence و clause):\n" + "\n".join(
        question_line(k, q, o, NOTES.get(k, "")) for k, q, t, o in GENERAL)


SCHEMA = build_schema()
SYSTEM = build_system()
USER_PREFIX = "البنود:\n<<<\n"
USER_SUFFIX = "\n>>>"
