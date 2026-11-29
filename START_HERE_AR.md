# بيّنة R1: ابدأ من هنا

المتطلبات: Windows، Python 3.13، Node.js LTS، مجلد المصنف `model_planB`، ومفاتيح OpenAI وAzure.

## 1) الخادم (Terminal الأول)
```powershell
cd app\backend
py -3.13 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python fonts.py
python -m uvicorn main:app --reload --port 8000
```
- افتح `.env` واملأ المفاتيح و`BAYYINAH_MODEL_DIR` (مسار مجلد `model_planB`). لا ترفعه إلى Git.
- `python fonts.py` لازم يطبع `fonts: 9/9`.
- تأكد من `http://127.0.0.1:8000/health`.

## 2) الواجهة (Terminal الثاني)
```powershell
cd app\frontend
npm.cmd install
npm.cmd run dev
```
افتح `http://localhost:5173`.

## 3) الاختبارات (من جذر المشروع)
```powershell
pip install -r requirements.txt
python -m pytest -q
```
اختبار التقرير: `cd app\frontend` ثم `npm.cmd run test:report`.

## الصفحات
`#/` الرئيسية · `#/analyze` رفع العقد أو لصق نصه · `#/about` عن بيّنة.

## الحالة
اقرأ `STATUS_AR.md`. الملاحظات القديمة للنسخ السابقة في `docs/release_notes_archive/`.
