// Notices shown above the results and repeated in the exported report (single source of truth).
export function contractNotices(c) {
  const out = []
  if (c.translation?.status && c.translation.status !== 'ok') {
    const reasons = {
      missing_azure_key: 'مفتاح Azure Translator غير مضبوط في ملف app/backend/.env. أضيفي AZURE_TRANSLATOR_KEY وأعيدي تشغيل الخادم.',
      invalid_azure_settings: 'إعدادات Azure Translator غير صحيحة. راجعي المفتاح والمنطقة AZURE_TRANSLATOR_REGION.',
      azure_auth: 'رفض Azure Translator بيانات الدخول (401/403). تحققي من المفتاح والمنطقة وصلاحية المورد.',
      azure_rate_limit: 'تجاوز Azure Translator حد الطلبات (429). انتظري قليلًا ثم أعيدي المحاولة.',
      azure_bad_request: 'رفض Azure Translator طلب الترجمة (400). راجعي سجل الخادم لمعرفة التفاصيل.',
      azure_service: 'خدمة Azure Translator غير متاحة مؤقتًا. أعيدي المحاولة لاحقًا.',
      azure_network: 'تعذر الاتصال بخدمة Azure Translator. تحققي من الإنترنت والشبكة.',
      translation_error: 'فشلت الترجمة لسبب غير محدد. راجعي سجل الخادم.'
    }
    out.push(`تعذرت الترجمة، ولذلك قد لا يعمل التصنيف أو تحليل الفئات. ${reasons[c.translation.error_code] || 'راجعي إعدادات Azure Translator وسجل الخادم.'}`)
  }
  else if (c.classification?.status && c.classification.status !== 'ok')
    out.push('التصنيف ما اشتغل هالمرة، فالبنود تظهر بدون فئات وبدون تحليل الفئات.')
  if (c.input_type === 'ocr') out.push('العقد صورة ممسوحة، فقرأناه بالقراءة الآلية (OCR). راجع النص لأن القراءة ممكن تخطئ في بعض الكلمات.')
  for (const w of c.warnings || []) out.push(w)
  return out
}
