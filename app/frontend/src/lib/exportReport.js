// Independent, data-driven print report. It reads the analysis data directly, so it never depends on
// which accordions or filters happen to be open on the results page.
import { category, kind } from './categories.js'
import { findingsByUnit, segments, topRisks } from './findings.js'
import { duration, formatDate, formatContractDate } from './format.js'
import { contractNotices } from './notices.js'
import { templateWarning } from './placeholder.js'
import { riskBasis, riskNotes } from './riskContext.js'

const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const safe = (v) => esc(v).replace(/\r?\n/g, '<br>')
const ltr = (v) => `<bdi dir="ltr">${esc(v)}</bdi>`
const list = (v) => (Array.isArray(v) ? v : [])

const SEV = { risk: 'خطر', alert: 'تنبيه', check: 'فحص' }
const CAT_STATUS = {
  pending: 'التحليل المفصّل غير متاح لهذه الفئة بعد.',
  no_clauses: 'لم نجد في العقد بنودًا من هذه الفئة.',
  unavailable: 'لم يعمل تحليل هذه الفئة هذه المرة (الخدمة غير مهيأة أو لم تردّ).',
  error: 'حدث خطأ أثناء استخراج هذه الفئة. النتيجة جزئية ولا ينبغي اعتبار الفئة محلّلة.',
}
const NOT_COMPLETE = ['error', 'unavailable', 'pending']

const heading = (u) => (u.subtitle ? `${u.title} · ${u.subtitle}` : u.title || 'بند')
const badge = (cls, text) => `<span class="badge ${cls}">${esc(text)}</span>`
const section = (id, title, body) => `<section id="${id}"><h2>${esc(title)}</h2>${body}</section>`
const field = (label, value, extra = '') => `<div class="field"><b>${esc(label)}</b><span>${safe(value)}${extra}</span></div>`

function quoteSource(r, i) {
  const clauses = list(r.clauses)
  if (clauses.length === list(r.quotes).length) return clauses[i]
  return clauses.length === 1 ? clauses[0] : null
}

function riskHtml(r, units) {
  const cls = kind(r.kind).cls
  const quotes = list(r.quotes)
  const clauses = list(r.clauses)
  const notes = riskNotes(r, units)
  return `<article class="finding ${cls}">
    <div class="finding-head">${badge(cls, r.kind || SEV[cls])}<strong>${esc(r.name || r.risk_id || 'ملاحظة')}</strong><span class="basis ${riskBasis(r).type}">${esc(riskBasis(r).label)}</span>${r.needs_review ? '<span class="tag">يحتاج مراجعة</span>' : ''}</div>
    <div class="meta">${esc(r.catName || '')}${clauses.length ? ` · البنود: ${ltr(clauses.join('، '))}` : ''}</div>
    ${quotes.map((q, i) => `<blockquote>«${safe(q)}»${quoteSource(r, i) ? `<small>من البند ${ltr(quoteSource(r, i))}</small>` : ''}</blockquote>`).join('')}
    ${notes.map((n) => `<p class="context">${esc(n)}</p>`).join('')}
    ${r.context_quote ? `<blockquote>«${safe(r.context_quote)}»<small>من البند ${ltr(r.context_clause)}</small></blockquote>` : ''}
    ${list(r.related_blanks).length ? `<p class="context">يرتبط بخانة غير معبأة في البند ${ltr(r.related_blanks.join('، '))}.</p>` : ''}
  </article>`
}

function partiesHtml(parties) {
  if (!parties || parties.status === 'not_configured') return '<p class="muted">لم تُفعَّل خدمة استخراج الأطراف في هذا التشغيل.</p>'
  if (parties.status !== 'ok' || !parties.fields) return '<p class="muted">تعذّر استخراج أطراف العقد هذه المرة؛ باقي النتائج سليمة.</p>'
  const f = parties.fields
  const rec = (label, r) => (r ? field(label, label === 'تاريخ إبرام العقد' && r.status === 'found' ? formatContractDate(r.value) : r.value, r.status !== 'found' ? ' <span class="tag">يحتاج تحققًا</span>' : '') : '')
  const provider = parties.provider_party?.status === 'found' ? parties.provider_party.value : null
  const party = (title, prefix) => `<div class="party"><h3>${title}${provider === title ? ' <span class="tag ok">مقدّم الخدمة</span>' : ''}</h3>${rec('الاسم', f[`${prefix}_name`])}${rec('الدور في العقد', f[`${prefix}_role`])}</div>`
  return `<p class="muted">${provider ? `مقدّم الخدمة في هذا العقد: ${esc(provider)}.` : 'لم يتضح من النص من هو مقدّم الخدمة؛ تأكد منه بنفسك.'}</p>
    <div class="parties">${party('الطرف الأول', 'first_party')}${party('الطرف الثاني', 'second_party')}</div>
    ${rec('عنوان العقد', f.contract_title)}${rec('تاريخ إبرام العقد', f.contract_date)}${rec('مدينة إبرام العقد', f.contract_city)}`
}

function categoryHtml(a) {
  const found = list(a.risks).filter((r) => r.found)
  const status = a.status === 'ok' ? '' : `<p class="status ${a.status === 'error' ? 'bad' : 'warn'}">${esc(CAT_STATUS[a.status] || CAT_STATUS.error)}</p>`
  const fields = list(a.fields).map((f) => {
    const warn = templateWarning(f.value) || templateWarning(f.evidence)
    return field(f.label || f.key, f.value, `${warn ? `<em class="tpl">${esc(warn)}</em>` : ''}${f.clause ? `<small>المصدر: ${ltr(f.clause)}</small>` : ''}`)
  }).join('')
  const tables = list(a.lists).map((l) => `<h4>${esc(l.title)}</h4><table><thead><tr>${list(l.columns).map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${list(l.rows).map((row) => `<tr>${list(row).map((v) => `<td>${v === null ? '<i>غير محدد</i>' : safe(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`).join('')
  const nRisk = found.filter((r) => r.kind === 'خطر').length
  return `<article class="category">
    <h3><span class="dot" style="background:${esc(category(a.category).color)}"></span>${esc(a.name || a.category)}
      <small>${a.unit_ids?.length ? `${a.unit_ids.length} بند` : ''}${nRisk ? ` · ${nRisk} خطر` : ''}${found.length - nRisk ? ` · ${found.length - nRisk} تنبيه` : ''}</small></h3>
    ${status}${a.unit_ids?.length ? `<div class="meta">البنود: ${ltr(a.unit_ids.join('، '))}</div>` : ''}
    ${fields}${tables}
    ${list(a.risks).length ? `<div class="meta">فحصنا ${list(a.risks).length} نقطة ورصدنا ${found.length}.</div>` : ''}
  </article>`
}

function reviewHtml(review) {
  const items = list(review?.clauses)
  if (!items.length) return '<p class="muted">لم نجد بنودًا صياغتها غامضة أو مقلقة.</p>'
  return items.map((c) => `<article class="clause-note">
    <h3>${ltr(c.unit_id)} ${esc(c.subtitle ? `${c.title} · ${c.subtitle}` : c.title)}</h3>
    ${list(c.unclear).map((m) => `<div class="vague"><strong>«${esc(m.text)}»</strong> <small>${esc(m.kind_name)}</small><div>${esc(m.why)}</div><div class="q">سؤال للعميل: ${esc(m.question)}</div></div>`).join('')}
    ${list(c.concerning).length ? `<div class="meta">صياغة مقلقة: ${list(c.concerning).map((r) => esc(r.name)).join('، ')}</div>` : ''}
  </article>`).join('')
}

function ambiguityHtml(u) {
  const a = u.ambiguity
  if (a?.label !== 'AMBIGUOUS') return ''
  return `<div class="vague"><b>غموض يحتاج مراجعة:</b> ${esc(list(a.types).map(t => t.name).join('، ') || 'نوع غير محدد')}<p>${esc(list(a.spans).map(s => `«${s.text}»`).join('، ') || 'رُصد الغموض على مستوى البند دون تحديد عبارة بعينها.')}</p></div>`
}

function clauseHtml(u, finds, blank, explanation) {
  const parts = segments(u.text || '', finds)
  const text = parts.map((p) => (p.cls ? `<mark class="hl-${p.cls}">${safe(p.text)}</mark>` : safe(p.text))).join('')
  const cats = list(u.categories).map((c) => category(c).name).join('، ')
  const tpl = templateWarning(u.text)
  return `<article class="clause">
    <h3>${ltr(u.unit_id)} ${esc(heading(u))}</h3>
    <div class="meta">${list(u.pages).length ? `الصفحات: ${esc(list(u.pages).join('، '))}` : ''}${cats ? ` · الفئة: ${esc(cats)}` : ''}</div>
    <p class="clause-text">${text}</p>
    ${finds.length ? `<div class="tags">${finds.map((f) => `${badge(f.cls, SEV[f.cls])} ${esc(f.name)}`).join(' &nbsp; ')}</div>` : ''}
    ${blank ? '<p class="status warn">في هذا البند حقل غير معبّأ.</p>' : ''}
    ${tpl ? `<p class="status warn">${esc(tpl)}</p>` : ''}
    ${ambiguityHtml(u)}
    ${explanation ? `<p class="explain"><b>شرح مبسط:</b> ${esc(explanation)}</p>` : ''}
  </article>`
}

const CSS = `
@page{size:A4;margin:16mm 15mm 18mm;@bottom-center{content:counter(page) " / " counter(pages);direction:ltr;font:9pt Tahoma,Arial,sans-serif;color:#75636c}}
*{box-sizing:border-box}
body{font-family:"Segoe UI",Tahoma,Arial,sans-serif;color:#2b1a23;font-size:10.5pt;line-height:1.75;margin:0;padding:0 4px;direction:rtl}
h1{font-size:24pt;color:#5c1835;margin:6px 0}
h2{font-size:15pt;color:#681e3d;border-bottom:2px solid #d8b9c6;padding-bottom:6px;margin:26px 0 12px;break-after:avoid}
h3{font-size:11.5pt;margin:0 0 6px;break-after:avoid}
h4{font-size:10.5pt;margin:12px 0 6px;color:#68324b}
small{font-size:8.5pt;color:#75636c;margin-inline-start:8px;font-weight:400}
.cover{border-top:7px solid #681e3d;padding-top:22px;margin-bottom:18px}
.subtitle,.muted,.meta{color:#75636c}.meta{font-size:9pt;margin:2px 0 6px}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
.stat{border:1px solid #dfccd4;border-radius:8px;padding:8px 14px;min-width:110px}
.stat strong{display:block;font-size:17pt;line-height:1.3}
.stat.risk strong{color:#a12a3c}.stat.alert strong,.stat.warn strong{color:#9a5a00}
.banner{border:1px solid #e4c9a4;background:#fdf6ea;border-radius:8px;padding:9px 13px;margin:8px 0;break-inside:avoid}
.banner.bad{border-color:#e2b3b8;background:#fbf0f1}
.note{background:#f8f2f4;border:1px solid #e4d1d8;border-radius:8px;padding:10px 13px;margin:12px 0}
.field{padding:5px 0;border-bottom:1px solid #eee6e9;display:flex;gap:14px;overflow-wrap:anywhere;break-inside:avoid}
.field b{min-width:120px;max-width:120px;color:#68324b}.field span{flex:1}
.finding,.category,.clause,.clause-note,.party{border:1px solid #e5d9de;border-radius:8px;padding:10px 14px;margin:9px 0;overflow-wrap:anywhere}
.clause,.clause-note,.party,tr{break-inside:avoid}
.finding{break-inside:auto}
p{orphans:3;widows:3}
.finding{border-inline-start:5px solid #9c9298}.finding.risk{border-inline-start-color:#a12a3c}.finding.alert{border-inline-start-color:#d08a1e}
.finding-head{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.badge{display:inline-block;font-size:8.5pt;font-weight:700;border-radius:20px;padding:1px 10px;color:#fff;background:#7a7076}
.badge.risk{background:#a12a3c}.badge.alert{background:#c07a12}
.tag{font-size:8.5pt;border-radius:20px;padding:1px 9px;border:1px solid #d9b46a;color:#8a5a00;background:#fff7e6;margin-inline-start:6px}
.basis{font-size:8pt;border:1px solid #d6c6cd;border-radius:20px;padding:0 8px;color:#6b5360}.basis.unclear{border-style:solid;border-color:#d9a24a;color:#8a4b00;background:#fff1de}.basis.absence{border-style:dashed;border-color:#d9b46a;color:#8a5a00;background:#fff8e8}
.tag.ok{border-color:#9bc7b0;color:#1a6a49;background:#effaf4}
blockquote{margin:8px 0;padding:6px 12px;background:#f8f2f4;border-inline-start:3px solid #c9a3b4;border-radius:4px;break-inside:avoid}
blockquote small{display:block;margin:2px 0 0}
.context,.status{font-size:9.5pt;margin:6px 0;padding:6px 10px;border-radius:6px;background:#f4f1f2}
.status.warn,.context{background:#fdf6ea}.status.bad{background:#fbf0f1;color:#8d2433}
.tpl{display:block;color:#8a5a00;font-size:9pt;font-style:normal}
.parties{display:flex;gap:10px}.party{flex:1}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-inline-end:7px}
table{width:100%;border-collapse:collapse;font-size:9.5pt;margin:4px 0 8px}
th,td{border:1px solid #e1d4da;padding:4px 8px;text-align:right;vertical-align:top}th{background:#f5eef1}
.clause-text{margin:6px 0;text-align:justify}
mark{padding:0 2px;border-radius:3px;color:inherit;-webkit-print-color-adjust:exact;print-color-adjust:exact}
mark.hl-risk{background:#f7c9cf}mark.hl-alert{background:#fbe2ae}mark.hl-check{background:#e5e1e3}
.explain{font-size:9.5pt;background:#f1f6fb;border-radius:6px;padding:6px 10px;margin:6px 0}
.vague{margin:6px 0;padding:6px 10px;background:#fdf6ea;border-radius:6px}.vague .q{color:#68324b}
.toolbar{position:sticky;top:0;background:#fff;padding:8px 0;margin-bottom:6px;border-bottom:1px solid #eadde3;z-index:2}
.toolbar button{font:inherit;background:#681e3d;color:#fff;border:0;border-radius:8px;padding:8px 18px;cursor:pointer}
section:last-of-type>*:last-child{break-after:avoid}
footer{break-before:avoid;break-inside:avoid;font-size:9pt;color:#6f6068;margin-top:22px;border-top:1px solid #d8c8cf;padding-top:8px}
@media print{.toolbar{display:none}body{padding:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}a{color:inherit}}
`

/** Builds the full report page (a self-contained HTML string). Pure: same data in, same page out. */
export function buildReportHtml(c, elapsed) {
  const analysis = list(c.analysis)
  const units = list(c.units)
  const ambiguous = units.filter(u => u.ambiguity?.label === 'AMBIGUOUS')
  const ambiguityOk = c.ambiguity?.status === 'ok'
  const unfilled = list(c.unfilled)
  const top = topRisks(analysis)
  const nRisk = top.filter((r) => r.kind === 'خطر').length
  const nAlert = top.length - nRisk
  const okCats = analysis.filter((a) => a.status === 'ok')
  const failed = analysis.filter((a) => NOT_COMPLETE.includes(a.status))
  const missing = list(c.missing)
  const findings = findingsByUnit(analysis)
  const blankIds = new Set(unfilled.map((b) => String(b.unit_id)))
  const explanations = c.explanations || {}
  const notes = contractNotices(c)

  const banners = [
    failed.length ? `<div class="banner bad"><b>التحليل جزئي:</b> لم يكتمل استخراج ${failed.length} من فئات العقد (${esc(failed.map((a) => a.name).join('، '))}). لا تعتمد على هذا التقرير وحده، ويُفضّل إعادة التحليل.</div>` : '',
    ...notes.map((n) => `<div class="banner">${esc(n)}</div>`),
    missing.length ? `<div class="banner"><b>فئات مهمة غير موجودة في العقد:</b> ${esc(missing.map((m) => m.name).join('، '))}. يُنصح بطلب إضافتها قبل التوقيع.</div>` : '',
  ].join('')

  const summary = c.analysis
    ? `<p>رصدنا <b>${nRisk}</b> خطرًا و<b>${nAlert}</b> تنبيهًا في <b>${okCats.length}</b> فئة محلّلة من أصل <b>${analysis.length}</b>.${unfilled.length ? ` وفي العقد <b>${unfilled.length}</b> موضع غير معبّأ يجب استكماله قبل التوقيع.` : ''}</p>`
    : '<p class="muted">لم يُجرَ تحليل الفئات والمخاطر لهذا العقد.</p>'

  const topList = top.length
    ? top.map((r) => riskHtml(r, units)).join('')
    : `<p class="muted">${c.analysis ? 'لم نرصد مخاطر في الفئات المحلّلة.' : 'لا توجد نتائج مخاطر في البيانات المعادة.'}</p>`

  // The complete source excerpts already appear under original clauses; avoid printing them twice.
  const blanks = unfilled.map((b) => `<article class="clause-note"><h3>${ltr(b.unit_id)} ${esc(b.title || 'حقل ناقص')}</h3><p class="muted">${esc(b.description || 'يُرجى مراجعة المقتطف واستكمال البيانات الناقصة.')}</p>${list(b.excerpts).map((ex) => `<p class="context">${esc(ex)}</p>`).join('')}${list(b.related_risks).length ? `<p class="context">يتعلق بهذه الخانة: ${esc(list(b.related_risks).map((r) => r.name).join('، '))}.</p>` : ''}</article>`).join('')

  const body = [
    section('summary', 'الملخص', `${summary}<div class="note">النتائج مساعدة للمراجعة وليست حكمًا قانونيًا. ارجع إلى النص الأصلي وتحقّق من المبالغ والتواريخ وأدوار الأطراف.</div>`),
    section('risks', 'المخاطر والتنبيهات', topList),
    c.ambiguity ? section('ambiguity', 'البنود الغامضة', `<p>الغموض مؤشر يستدعي المراجعة، ولا يعني بالضرورة وجود خطر.</p>${ambiguityOk ? `<p>تم فحص ${esc(c.ambiguity.checked)} من ${units.length} بند.</p>` : '<p>لم يكتمل فحص الغموض.</p>'}${ambiguous.map(u => `<article class="clause-note"><h3>${ltr(u.unit_id)} ${esc(heading(u))}</h3>${ambiguityHtml(u)}</article>`).join('') || (ambiguityOk ? '<p>لم يُرصد غموض في البنود المفحوصة.</p>' : '')}`) : '',
    c.review ? section('vague', 'صياغة تحتاج مراجعة', reviewHtml(c.review)) : '',
    section('parties', 'أطراف العقد', partiesHtml(c.parties)),
    analysis.length ? section('cats', 'تفاصيل تحليل الفئات', analysis.map(categoryHtml).join('')) : '',
    section('blanks', 'الفراغات التي لم تُملأ', blanks || '<p class="muted">لم نكتشف فراغات لم تُملأ.</p>'),
    section('clauses', 'البنود الأصلية', units.length
      ? `<p class="muted">الألوان تظلّل الدليل النصي للمخاطر (أحمر: خطر، أصفر: تنبيه) داخل النص المستخرج من العقد.</p>${units.map((u) => clauseHtml(u, findings.get(String(u.unit_id)) || [], blankIds.has(String(u.unit_id)), explanations[u.unit_id])).join('')}`
      : '<p class="muted">لا توجد بنود مستخرجة.</p>'),
  ].join('')

  const stat = (value, label, tone = '') => `<div class="stat ${tone}"><strong>${value}</strong>${label}</div>`
  const date = formatDate(c.created_at)

  return `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>تقرير بيّنة - ${esc(c.file_name || 'عقد')}</title><style>${CSS}</style></head><body>
<div class="toolbar"><button type="button" onclick="window.print()">طباعة / حفظ PDF</button></div>
<header class="cover"><div class="subtitle">بيّنة | Bayyinah</div><h1>تقرير تحليل العقد</h1><p>${esc(c.file_name || 'نص عقد')}</p><p class="subtitle">${esc([date, elapsed != null && `مدة التحليل ${duration(elapsed)}`].filter(Boolean).join(' · '))}</p></header>
${banners}
<div class="stats">${stat(units.length, 'بند محلَّل')}${stat(c.analysis ? nRisk : '—', 'خطر', 'risk')}${stat(c.analysis ? nAlert : '—', 'تنبيه', 'alert')}${stat(ambiguityOk ? ambiguous.length : '—', 'بند غامض', 'warn')}${stat(unfilled.length, 'موضع غير معبّأ', unfilled.length ? 'warn' : '')}${stat(analysis.length ? `${okCats.length}/${analysis.length}` : '—', 'فئة مكتملة')}</div>
${body}
<footer>بيّنة أداة مساعدة لفهم العقد، ولا تغني عن الاستشارة القانونية. يرجى مطابقة النتائج مع العقد الأصلي.</footer>
</body></html>`
}

function download(html, name) {
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}

export function exportContractReport(c, elapsed) {
  const html = buildReportHtml(c, elapsed)
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html;charset=utf-8' }))
  const w = window.open(url, '_blank')
  if (!w) {
    // Pop-up blocked: hand the report over as a file instead of failing.
    URL.revokeObjectURL(url)
    download(html, `bayyinah-report-${String(c.contract_id || Date.now()).replace(/[^\w-]/g, '')}.html`)
    return
  }
  // Never auto-print: the person prints from the dedicated tab once fonts have loaded.
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}