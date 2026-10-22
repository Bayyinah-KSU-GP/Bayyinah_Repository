import { useState } from 'react'
import { category, kind } from '../lib/categories.js'
import CategoryCard from './CategoryCard.jsx'
import ClauseList from './ClauseList.jsx'
import ReviewList from './ReviewList.jsx'
import PartiesCard from './PartiesCard.jsx'
import { Check } from './Icons.jsx'
import { STEPS } from './LoadingCard.jsx'
import { duration } from '../lib/format.js'

const KIND_LABEL = { unfilled_field: 'حقل غير معبّأ', empty_clause: 'بند فاضي' }

function Tile({ value, label, tone }) {
  return (
    <div className="tile">
      <div className={`tile-value ${tone || ''}`}>{value}</div>
      <div className="tile-label">{label}</div>
    </div>
  )
}

function notices(c) {
  const out = []
  if (c.translation?.status && c.translation.status !== 'ok')
    out.push('الترجمة ما اشتغلت هالمرة، فما قدرنا نصنّف البنود.')
  else if (c.classification?.status && c.classification.status !== 'ok')
    out.push('التصنيف ما اشتغل هالمرة، فالبنود تظهر بدون فئات وبدون تحليل الفئات.')
  if (c.input_type === 'ocr') out.push('العقد صورة ممسوحة، فقرأناه بالقراءة الآلية (OCR). راجع النص لأن القراءة ممكن تخطئ في بعض الكلمات.')
  for (const w of c.warnings || []) out.push(w)
  return out
}

export default function Result({ contract: c, elapsed }) {
  const analysis = c.analysis || []
  const firstOk = analysis.find((a) => a.status === 'ok')
  const [open, setOpen] = useState(() => (firstOk ? { [firstOk.category]: true } : {}))

  const classified = c.classification?.status === 'ok'
  const unfilledIds = new Set((c.unfilled || []).map((b) => b.unit_id))
  const top = analysis
    .filter((a) => a.status === 'ok')
    .flatMap((a) => a.risks.filter((r) => r.found).map((r) => ({ ...r, cat: a.category, catName: a.name })))
    .sort((a, b) => kind(a.kind).rank - kind(b.kind).rank)
  const nRisk = top.filter((r) => r.kind === 'خطر').length
  const missing = c.missing
  const notes = notices(c)

  function go(code) {
    setOpen((o) => ({ ...o, [code]: true }))
    setTimeout(() => document.getElementById(`cat-${code}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 0)
  }

  return (
    <div className="result">
      <div className="card done-row">
        <span className="done"><Check /> اكتمل التحليل</span>
        {STEPS.map((s) => <span key={s} className="done-step"><span className="dot sm ok" aria-hidden="true" />{s}</span>)}
        {elapsed != null && <span className="muted-sm">المدة {duration(elapsed)}</span>}
      </div>

      {notes.map((n) => <div key={n} className="notice notice-warn">{n}</div>)}

      <div className="tiles">
        <Tile value={c.units.length} label="بند مقسّم" />
        <Tile value={c.analysis ? top.length : '—'} label="مخاطر وتنبيهات" tone="risk" />
        <Tile value={(c.unfilled || []).length} label="فراغات ما تعبّت" tone="warn" />
        <Tile value={missing ? `${4 - missing.length} / 4` : '—'} label="الفئات المهمة موجودة" tone={missing && missing.length ? 'warn' : 'ok'} />
      </div>

      <PartiesCard parties={c.parties} />

      {c.analysis && (
        <section className="card section">
          <h2>أهم المخاطر</h2>
          {top.length ? (
            <>
              <p className="muted">
                {nRisk} خطر و{top.length - nRisk} تنبيه من {analysis.filter((a) => a.status === 'ok').length} فئة محلّلة. اضغط على أي واحد عشان تشوف تفاصيله.
              </p>
              <div className="top-risks">
                {top.map((r) => (
                  <button key={r.risk_id} type="button" className="top-risk" onClick={() => go(r.cat)}>
                    <span className={`badge ${kind(r.kind).cls}`}>{r.kind}</span>
                    <span className="risk-name">{r.name}</span>
                    <span className="cat-tag">
                      <span className="dot" style={{ background: category(r.cat).color }} aria-hidden="true" />{r.catName}
                    </span>
                    <span className="top-where muted-sm">{r.clauses.length ? `البند ${r.clauses.join('، ')}` : 'غير مذكور في العقد'}</span>
                  </button>
                ))}
              </div>
            </>
          ) : (
            <p className="muted">ما رصدنا مخاطر في الفئات المحلّلة.</p>
          )}
        </section>
      )}

      {c.review && <ReviewList review={c.review} onCategory={go} />}

      <ClauseList units={c.units} unfilledIds={unfilledIds} classified={classified} />

      {c.analysis && analysis.length > 0 && (
        <section className="section-plain">
          <div className="section-head">
            <h2>تحليل الفئات</h2>
            <p className="muted">لكل فئة: المعلومات اللي استخرجناها من بنودها، والمخاطر اللي فحصناها. اضغط على الفئة عشان تفتحها.</p>
          </div>
          {analysis.map((a) => (
            <CategoryCard
              key={a.category}
              entry={a}
              open={!!open[a.category]}
              onToggle={() => setOpen((o) => ({ ...o, [a.category]: !o[a.category] }))}
            />
          ))}
        </section>
      )}

      <section className="card section">
        <h2>فراغات ما تعبّت</h2>
        {(c.unfilled || []).length ? (
          <>
            <p className="muted">لا توقّع العقد قبل ما تتعبّى هذي الأماكن.</p>
            {c.unfilled.map((b) => (
              <div key={b.unit_id} className="blank">
                <div className="blank-head">
                  <span className="tag-warn">{KIND_LABEL[b.kind] || b.kind}</span>
                  <span className="clause-title">{b.title}</span>
                  <span className="id-tag" dir="ltr">{b.unit_id}</span>
                </div>
                {b.excerpts.map((ex, i) => <p key={i} className="contract-text sm">{ex}</p>)}
              </div>
            ))}
          </>
        ) : (
          <p className="muted">ما لقينا فراغات غير معبّأة في العقد.</p>
        )}
      </section>

      {missing && (missing.length === 0 ? (
        <section className="notice notice-ok">
          <Check size={22} />
          <div>
            <div className="notice-title">الفئات المهمة كلها موجودة</div>
            <div>لقينا بنودًا لنطاق العمل، والدفع، والمدة والتسليم، وإنهاء العقد.</div>
          </div>
        </section>
      ) : (
        <section className="notice notice-warn">
          <div>
            <div className="notice-title">فئات مهمة ما لقيناها في العقد</div>
            <div>العقد ما فيه بنود عن: {missing.map((m) => m.name).join('، ')}. اطلب إضافتها قبل التوقيع.</div>
          </div>
        </section>
      ))}

      <p className="muted-sm">بيّنة أداة مساعدة لفهم العقد، ولا تغني عن الاستشارة القانونية.</p>
    </div>
  )
}
