"""الربط بين معرّفات الدفع الثابتة وأرقام التاكسونومي المعتمد.

يُعبّأ بعد اعتماد المحامي للتاكسونومي. لا تغيّري المعرّفات الثابتة (PAY-R1 ...) لأن الكود والاختبارات تعتمد عليها.
"""

TAXONOMY_RISK_IDS: dict[str, str | None] = {
    "PAY-R1": None,
    "PAY-R1B": None,
    "PAY-R2": None,
    "PAY-R3": None,
    "PAY-R4": None,
    "PAY-R5": None,
    "PAY-R6": None,
    "PAY-R7": None,
    "PAY-R8": None,
    "PAY-C1": None,
    "PAY-C2": None,
    "PAY-INT": None,
}

# أسماء الحقول الداخلية ← رقم المعلومة في التاكسونومي (PAY-F..)
TAXONOMY_FIELD_IDS: dict[str, str | None] = {}
