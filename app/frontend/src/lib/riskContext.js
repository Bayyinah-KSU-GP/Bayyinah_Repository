// Display-only context; never changes the model's findings or their severity.
const norm = value => String(value ?? '').replace(/[\u064B-\u065F\u0640]/g, '').replace(/\s+/g, ' ')
export function writtenChangeClause(units = []) {
  return units.find(u => {
    const text = norm(u.text_ar || u.text || u.original_text || '')
    return /(?:مراسل|كتاب|خطاب|مكتوب|خطي|تحرير)/.test(text) && /(?:اتفاق|موافق|تعديل|تغيير|اضاف)/.test(text)
  })
}
export function scopeRiskContext(risk, units = []) {
  if (!/^(?:SCOPE-R05|SCOPE-5)$/.test(String(risk?.risk_id ?? ''))) return ''
  const clause = writtenChangeClause(units)
  if (clause) return `ملاحظة سياقية: يوجد أيضًا بند ${clause.unit_id || clause.id || 'آخر'} يشير إلى الاتفاق أو المراسلات المكتوبة. لذلك لا يعني بند توسيع النطاق بالضرورة أن أحد الأطراف يستطيع تغييره منفردًا؛ راجع البندين معًا وحدود التغيير وتكلفته.`
  return 'راجع شروط الموافقة على التغييرات في بقية العقد قبل اعتبار توسيع النطاق حقًا منفردًا لأحد الطرفين.'
}
export function absenceLabel(risk) {
  return !(risk?.clauses || []).length && !(risk?.quotes || []).length
    ? 'ملاحظة ناتجة عن عدم العثور على شرط يعالج هذه النقطة في البنود المحللة، وليست اقتباسًا من العقد.' : ''
}

// What a finding rests on: a clause that exists, a clause that is too vague, or a condition the contract lacks.
// The backend sets `basis`; older results without it fall back to «has a quote or not».
export function riskBasis(risk) {
  const basis = risk?.basis || ((risk?.clauses || []).length > 0 || (risk?.quotes || []).length > 0 ? 'clause' : 'absent')
  return {
    clause: { type: 'clause', label: 'مستند إلى بند موجود' },
    unclear: { type: 'unclear', label: 'موجود لكنه غير واضح' },
    absent: { type: 'absence', label: 'شرط غير موجود في العقد' },
  }[basis]
}

// Lines that explain a finding: why it was raised, why it needs review, and the clause that qualifies it.
export function riskNotes(risk, units = []) {
  const notes = []
  if (risk?.why) notes.push(risk.why)
  if (risk?.needs_review && risk.review_reason && risk.review_reason !== risk.context_note) notes.push(`سبب طلب المراجعة: ${risk.review_reason}`)
  if (risk?.context_note) notes.push(risk.context_note)
  if (!notes.length) {                              // results saved before the backend produced explanations
    const old = scopeRiskContext(risk, units) || absenceLabel(risk)
    if (old) notes.push(old)
  }
  return notes
}
