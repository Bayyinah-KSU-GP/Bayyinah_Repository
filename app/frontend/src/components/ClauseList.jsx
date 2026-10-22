import { useState } from 'react'
import { category, ORDER } from '../lib/categories.js'

const LONG = 320

function Clause({ u, hasBlank }) {
  const [full, setFull] = useState(false)
  const long = u.text.length > LONG
  const cats = u.categories || []
  return (
    <article className="clause">
      <div className="clause-head">
        <span className="id-tag" dir="ltr">{u.unit_id}</span>
        <span className="clause-title">{u.subtitle ? `${u.title} · ${u.subtitle}` : u.title}</span>
        {hasBlank && <span className="tag-warn">فيه فراغ</span>}
      </div>
      <p className={long && !full ? 'contract-text clamp' : 'contract-text'}>{u.text}</p>
      {long && (
        <button type="button" className="link-btn" aria-expanded={full} onClick={() => setFull(!full)}>
          {full ? 'عرض أقل' : 'عرض النص كاملًا'}
        </button>
      )}
      {cats.length > 0 && (
        <div className="tags">
          {cats.map((code) => (
            <span key={code} className="cat-tag">
              <span className="dot" style={{ background: category(code).color }} aria-hidden="true" />
              {category(code).name}
              {code !== 'OTHER' && u.scores && (
                <span className="muted-sm">ثقة <span dir="ltr">{Math.round((u.scores[code] || 0) * 100)}%</span></span>
              )}
            </span>
          ))}
          {cats[0] === 'OTHER' && <span className="muted-sm">ما يخص أي فئة من الفئات الثلاث عشرة</span>}
        </div>
      )}
    </article>
  )
}

export default function ClauseList({ units, unfilledIds, classified }) {
  const [filter, setFilter] = useState('ALL')
  const count = (code) => units.filter((u) => (u.categories || []).includes(code)).length
  const chips = [{ code: 'ALL', name: 'الكل', color: '#3a312e', n: units.length }]
    .concat(ORDER.map((code) => ({ code, ...category(code), n: count(code) })).filter((c) => c.n > 0))
  const shown = filter === 'ALL' ? units : units.filter((u) => (u.categories || []).includes(filter))

  return (
    <section className="card section">
      <div className="section-head">
        <h2>البنود حسب الفئة</h2>
        <p className="muted">
          {classified
            ? `قسّمنا العقد إلى ${units.length} بندًا وصنّفنا كل بند. البند ممكن ينتمي لأكثر من فئة، والبند اللي ما يخص أي فئة يظهر تحت «أخرى».`
            : `قسّمنا العقد إلى ${units.length} بندًا، لكن التصنيف ما اشتغل هالمرة، فالبنود تظهر بدون فئات.`}
        </p>
        {classified && (
          <div className="chips" role="group" aria-label="تصفية البنود حسب الفئة">
            {chips.map((c) => (
              <button
                key={c.code}
                type="button"
                className={filter === c.code ? 'chip active' : 'chip'}
                aria-pressed={filter === c.code}
                onClick={() => setFilter(c.code)}
              >
                <span className="dot" style={{ background: c.color }} aria-hidden="true" />
                {c.name}
                <span className="chip-n">{c.n}</span>
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="clauses">
        {shown.map((u) => <Clause key={u.unit_id} u={u} hasBlank={unfilledIds.has(u.unit_id)} />)}
      </div>
    </section>
  )
}
