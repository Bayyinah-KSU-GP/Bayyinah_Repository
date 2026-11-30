"""Builds the PAY JSON schema and system prompt from spec.py.

The same construction as the v2 experiment, with the shared helpers. The schema has not changed since v2; later
versions changed notes in the prompt only.
"""
from __future__ import annotations

from extraction.common.schema_utils import field_schema, list_of, object_schema, question_line, value_schema
from extraction.pay.code.spec import NOTES, RULES_TXT, SPEC

SCHEMA_NAME = "pay_v2"
# v2.1: notes on extra services, period versus maximum deadline, and expenses (decision 24)
# v2.2: notes on the account number and on deductions at termination
# v2.3: notes on the currency, periodic installments, and the client's approval response period
PROMPT_VERSION = "pay-v2.3"

# General questions (one answer per contract) and the questions asked for each installment
GENERAL = [s for s in SPEC if not s[0].startswith("inst.") and s[0] != "other_terms"]
INSTALLMENT = [s for s in SPEC if s[0].startswith("inst.") and s[0] != "inst.clause"]


def _value(key: str, kind: str, options):
    # late_effects is a list of options
    if key == "late_effects":
        return {"type": "array", "items": {"type": "string", "enum": options}}
    return value_schema(kind, options)


def build_schema() -> dict:
    props = {}
    for k, q, t, o in GENERAL:
        fs = field_schema(t, o)
        fs["properties"]["value"] = _value(k, t, o)
        props[k] = fs
    inst_props = {"clause": {"type": "string"}, "evidence": {"type": "string"}}
    for k, q, t, o in INSTALLMENT:
        inst_props[k.split(".")[1]] = _value(k, t, o)
    props["installments"] = list_of(inst_props)
    props["other_terms"] = list_of({"text": {"type": "string"}, "clause": {"type": "string"}})
    return object_schema(props)


def build_system() -> str:
    return (
        RULES_TXT
        + "\nالأسئلة العامة (لكل واحد value و evidence و clause):\n"
        + "\n".join(question_line(k, q, o, NOTES.get(k, "")) for k, q, t, o in GENERAL)
        + "\n\nلكل دفعة في installments:\n"
        + "\n".join(question_line(k, q, o, NOTES.get(k, "")) for k, q, t, o in INSTALLMENT)
        + "\n- clause و evidence: رقم البند والعبارة اللي فيها الدفعة.\n\nother_terms: "
        + NOTES.get("other_terms", "أي شرط دفع ثاني مع رقم بنده.")
    )


SCHEMA = build_schema()
SYSTEM = build_system()
USER_PREFIX = "بنود الدفع:\n<<<\n"
USER_SUFFIX = "\n>>>"


if __name__ == "__main__":  # writes prompt.md: python -m extraction.pay.code.schema > extraction/pay/code/prompt.md
    print(f"# PAY system prompt ({PROMPT_VERSION})\n")
    print("> Generated from spec.py and schema.py; do not edit by hand. After changing spec.py run:")
    print("> `python -m extraction.pay.code.schema > extraction/pay/code/prompt.md`\n")
    print("```text\n" + SYSTEM + "\n```")
