import { kind } from '../lib/categories.js'

// Clause text with the vague expressions highlighted (offsets come from the server, on the same text)
function Highlighted({ text, marks }) {
  const parts = []
  let at = 0
  marks.forEach((m, i) => {
    if (m.start > at) parts.push(text.slice(at, m.start))
    parts.push(<mark key={i} className="vague">{text.slice(m.start, m.end)}</mark>)
    at = m.end
  })
  if (at < text.length) parts.push(text.slice(at))
  return <p className="contract-text sm">{parts}</p>
}

// PBI-06: clauses with unclear wording (vague expressions) or concerning wording (a risk was found in them)
export default function ReviewList({ review, onCategory }) {
  const items = review.clauses || []
  const nUnclear = items.filter((c) => c.unclear.length).length
  const nConcerning = items.filter((c) => c.concerning.length).length

  return (
    <section className="card section">
      <h2>بنود تحتاج مراجعة</h2>
      {items.length ? (
        <>
          <p className="muted">
            بنود صياغتها غامضة: {nUnclear} · بنود صياغتها مقلقة لأن فيها خطرًا أو تنبيهًا: {nConcerning}. راجعها أو اسأل العميل عنها قبل التوقيع.
          </p>
          <div className="review-items">
            {items.map((c) => (
              <article key={c.unit_id} className="review-item">
                <div className="clause-head">
                  <span className="id-tag" dir="ltr">{c.unit_id}</span>
                  <span className="clause-title">{c.subtitle ? `${c.title} · ${c.subtitle}` : c.title}</span>
                  {c.unclear.length > 0 && <span className="tag-warn">صياغة غامضة</span>}
                  {c.concerning.length > 0 && <span className="tag-risk">صياغة مقلقة</span>}
                </div>
                <Highlighted text={c.text} marks={c.unclear} />
                {c.unclear.map((m, i) => (
                  <div key={i} className="vague-note">
                    <div className="vague-head">
                      <span className="vague-word">«{m.text}»</span>
                      <span className="muted-sm">{m.kind_name}</span>
                    </div>
                    <div>{m.why}</div>
                    <div className="vague-q">سؤال تقدر تسأله للعميل: {m.question}</div>
                  </div>
                ))}
                {c.concerning.length > 0 && (
                  <div className="tags">
                    {c.concerning.map((r) => (
                      <button key={r.risk_id} type="button" className="cat-tag tag-btn" onClick={() => onCategory(r.category)}>
                        <span className={`badge ${kind(r.kind).cls}`}>{r.kind}</span>
                        {r.name}
                        <span className="muted-sm">{r.category_name}</span>
                      </button>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>
        </>
      ) : (
        <p className="muted">ما لقينا بنودًا صياغتها غامضة أو مقلقة.</p>
      )}
    </section>
  )
}
