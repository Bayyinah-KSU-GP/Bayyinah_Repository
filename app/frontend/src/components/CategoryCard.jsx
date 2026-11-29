import { useState } from 'react'
import { category, kind } from '../lib/categories.js'
import { clausesText } from '../lib/format.js'
import { Chevron } from './Icons.jsx'
import { templateWarning } from '../lib/placeholder.js'
import { riskBasis, riskNotes } from '../lib/riskContext.js'

const STATUS = {
  pending: { text: 'التحليل المفصّل قريبًا', cls: 'neutral', msg: 'استخراج هذي الفئة ما انضاف بعد. بنودها موجودة في قسم «البنود حسب الفئة».' },
  no_clauses: { text: 'ما فيه بنود', cls: 'warn', msg: 'ما لقينا في العقد بنودًا من هذي الفئة.' },
  unavailable: { text: 'غير متاح', cls: 'neutral', msg: 'تحليل الفئات ما اشتغل هالمرة (خدمة الذكاء الاصطناعي التوليدي غير مهيأة أو ما ردت). باقي النتيجة سليمة.' },
  error: { text: 'تعذّر التحليل', cls: 'risk', msg: 'حدث خطأ أثناء استخراج هذه الفئة. نتيجة العقد جزئية، ولا ينبغي اعتبار هذه الفئة محللة.' },
}

// Source clause of each quote: one per quote, or the single clause for all quotes
function quoteSource(r, i) {
  if (r.clauses.length === r.quotes.length) return r.clauses[i]
  return r.clauses.length === 1 ? r.clauses[0] : null
}

function RiskItem({ r, units }) {
  return (
    <div className={`risk-card ${kind(r.kind).cls}`}>
      <div className="risk-head">
        <span className={`badge ${kind(r.kind).cls}`}>{r.kind}</span>
        <span className="risk-name">{r.name}</span>
        <span className={`basis ${riskBasis(r).type}`}>{riskBasis(r).label}</span>
        {r.needs_review && <span className="tag-warn">يحتاج مراجعة</span>}
      </div>
      {r.quotes.length > 0 ? (
        r.quotes.map((q, i) => (
          <blockquote key={i} className="quote">
            «{q}»
            {quoteSource(r, i) && <div className="quote-src">من البند <span dir="ltr">{quoteSource(r, i)}</span></div>}
          </blockquote>
        ))
      ) : (
        <div className="muted-sm">ما فيه نص في العقد يعالج هذي النقطة.</div>
      )}
      {riskNotes(r, units).map((n, i) => <p key={i} className="risk-context">{n}</p>)}
      {r.context_quote && <blockquote className="quote">«{r.context_quote}»<div className="quote-src">من البند <span dir="ltr">{r.context_clause}</span></div></blockquote>}
      {(r.related_blanks || []).length > 0 && <p className="risk-context">يرتبط بخانة غير معبأة في البند <span dir="ltr">{r.related_blanks.join('، ')}</span>.</p>}
      {r.quotes.length > 0 && r.clauses.length > 1 && r.clauses.length !== r.quotes.length && (
        <div className="muted-sm">البنود: <span dir="ltr">{r.clauses.join('، ')}</span></div>
      )}
    </div>
  )
}

export default function CategoryCard({ entry, units = [], open, onToggle }) {
  const [checkedOpen, setCheckedOpen] = useState(false)
  const st = entry.status === 'ok' ? null : STATUS[entry.status] || STATUS.error
  const found = entry.risks.filter((r) => r.found).sort((a, b) => kind(a.kind).rank - kind(b.kind).rank)
  const notFound = entry.risks.filter((r) => !r.found)
  const nRisk = found.filter((r) => r.kind === 'خطر').length
  const nAlert = found.length - nRisk
  const bodyId = `cat-body-${entry.category}`

  return (
    <div id={`cat-${entry.category}`} className={entry.status === 'error' ? 'card cat-card err' : 'card cat-card'}>
      <button type="button" className="cat-toggle" aria-expanded={open} aria-controls={bodyId} onClick={onToggle}>
        <span className="dot lg" style={{ background: category(entry.category).color }} aria-hidden="true" />
        <span className="cat-name">{entry.name}</span>
        {entry.status !== 'no_clauses' && <span className="muted-sm">{clausesText(entry.unit_ids.length)}</span>}
        <span className="cat-badges">
          {nRisk > 0 && <span className="badge risk">{nRisk} خطر</span>}
          {nAlert > 0 && <span className="badge alert">{nAlert} تنبيه</span>}
          {st && <span className={`status ${st.cls}`}>{st.text}</span>}
          <Chevron open={open} />
        </span>
      </button>

      {open && (
        <div className="cat-body" id={bodyId}>
          {st && <p className={`status-msg ${st.cls}`}>{st.msg}</p>}
          {entry.status === 'ok' && entry.unit_ids.length > 0 && (
            <div className="muted-sm">البنود: <span dir="ltr" className="mono">{entry.unit_ids.join('، ')}</span></div>
          )}

          {entry.fields.length > 0 && (
            <div className="fields">
              {entry.fields.map((f) => (
                <div key={f.key} className={f.warn ? 'field warn' : 'field'} title={f.evidence ? `«${f.evidence}»` : undefined}>
                  <div className="field-label">{f.label}</div>
                  <div className="field-value">{f.value}</div>
                  {templateWarning(f.value) && <div className="template-warning">{templateWarning(f.value)}</div>}
                  {f.clause && <div className="muted-sm">المصدر: <span dir="ltr" className="mono">{f.clause}</span></div>}
                </div>
              ))}
            </div>
          )}

          {entry.lists.map((l) => (
            <div key={l.key} className="list-block">
              <h3>{l.title}</h3>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>{l.columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr>
                  </thead>
                  <tbody>
                    {l.rows.map((row, i) => (
                      <tr key={i}>
                        {row.map((v, j) => (
                          <td key={j} className={v === null ? 'empty' : undefined} dir={/^C\d/.test(v || '') ? 'ltr' : undefined}>
                            {v === null ? 'غير محدد' : v}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}

          {entry.risks.length > 0 && (
            <div className="risks">
              <h3>المخاطر: فحصنا {entry.risks.length} ورصدنا {found.length}</h3>
              {found.map((r) => <RiskItem key={r.risk_id} r={r} units={units} />)}
              {notFound.length > 0 && (
                <>
                  <button type="button" className="ghost-btn" aria-expanded={checkedOpen} onClick={() => setCheckedOpen(!checkedOpen)}>
                    {checkedOpen ? 'إخفاء الفحوصات اللي ما انرصدت' : `عرض ${notFound.length} فحوصات ما انرصدت`}
                  </button>
                  {checkedOpen && (
                    <ul className="not-found">
                      {notFound.map((r) => <li key={r.risk_id}>{r.name}</li>)}
                    </ul>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
