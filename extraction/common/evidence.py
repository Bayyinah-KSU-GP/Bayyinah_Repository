"""حماية الدليل: نتأكد إن العبارة اللي نقلها النموذج موجودة فعلًا في نص البنود.

إذا خطر يعتمد على «وجود شي في النص» وطلع دليله مو موجود، الخطر يصير «يحتاج مراجعة» بدل «موجود».
"""
from __future__ import annotations

import re
import unicodedata


def norm(s: str) -> str:
    """توحيد الكتابة: يشيل التشكيل والتطويل، يوحّد الألف والياء والتاء المربوطة، ويشيل الرموز."""
    s = unicodedata.normalize("NFKC", str(s))
    s = re.sub(r"[ً-ْـ]", "", s)
    s = re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[^\w]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# فواصل ممكن النموذج يستخدمها لما يجمع عبارات من أكثر من مكان (سطر جديد، «…»، «...»، «|»)
_PARTS = re.compile(r"\n+|…|\.\.\.+|\|")
_MIN_PART = 3  # أجزاء أقصر من كذا (بعد التوحيد) ما تُفحص لحالها، مثل «1-»


def found(evidence: str, source_text: str) -> bool:
    """True إذا الدليل غير فاضي وموجود حرفيًا (بعد التوحيد) في النص.

    إذا النموذج جمع عبارات من أكثر من بند (مفصولة بسطر جديد أو «…»)، الدليل يُقبل
    إذا كل جزء منه موجود حرفيًا في النص. ولازم يكون فيه جزء واحد على الأقل يُفحص.
    """
    if not str(evidence).strip():
        return False
    src = norm(source_text)
    if norm(evidence) in src:
        return True
    parts = [norm(x) for x in _PARTS.split(str(evidence))]
    parts = [x for x in parts if len(x) >= _MIN_PART]
    return bool(parts) and all(x in src for x in parts)
