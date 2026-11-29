import { useEffect, useMemo, useRef, useState } from 'react'
import { category, CATEGORIES, ORDER } from '../lib/categories.js'
import { findingsByUnit, locate, segments } from '../lib/findings.js'
import { templateWarning } from '../lib/placeholder.js'
import { highlightPdf } from '../lib/api.js'

const SEV = { risk: 'خطر', alert: 'تنبيه', check: 'فحص' }
const topSeverity = (list) => (list.some((f) => f.cls === 'risk') ? 'risk' : list.some((f) => f.cls === 'alert') ? 'alert' : list.length ? 'check' : '')
const heading = (u) => (u.subtitle ? `${u.title} · ${u.subtitle}` : u.title)

function Highlighted({ text, finds }) {
  const parts = useMemo(() => segments(text, finds), [text, finds])
  return (
    <p className="contract-text">
      {parts.map((p, i) => (p.cls ? <mark key={i} className={`hl hl-${p.cls}`}>{p.text}</mark> : <span key={i}>{p.text}</span>))}
    </p>
  )
}

export default function ContractViewer({ units = [], analysis = [], unfilled = [], explanations = {}, classified = true, focus, originalPdf = null }) {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('all')
  const [cat, setCat] = useState('ALL')
  const [selectedId, setSelectedId] = useState(null)
  const [pdfOpen, setPdfOpen] = useState(false)
  const [pdfZoom, setPdfZoom] = useState(135)
  const [pdfState, setPdfState] = useState({ status: 'idle' })
  const listRef = useRef(null)
  const itemRef = useRef(null)
  const detailRef = useRef(null)

  const findings = useMemo(() => findingsByUnit(analysis), [analysis])
  const blank = useMemo(() => new Map(unfilled.map((b) => [String(b.unit_id), b])), [unfilled])
  const has = (u, cls) => (findings.get(String(u.unit_id)) || []).some((f) => f.cls === cls)

  const counts = {
    ambiguity: units.filter(u => u.ambiguity?.label === 'AMBIGUOUS').length,
    risk: units.filter((u) => has(u, 'risk')).length,
    alert: units.filter((u) => has(u, 'alert')).length,
    blank: units.filter((u) => blank.has(String(u.unit_id))).length,
  }

  const presentCats = ORDER.filter((c) => units.some((u) => (u.categories || []).includes(c)))

  const q = query.trim().toLowerCase()

  const shown = units.filter((u) => {
    if (filter === 'ambiguity' && u.ambiguity?.label !== 'AMBIGUOUS') return false
    if (filter === 'risk' && !has(u, 'risk')) return false
    if (filter === 'alert' && !has(u, 'alert')) return false
    if (filter === 'blank' && !blank.has(String(u.unit_id))) return false
    if (cat !== 'ALL' && !(u.categories || []).includes(cat)) return false
    return !q || `${u.title || ''} ${u.subtitle || ''} ${u.text || ''} ${u.unit_id}`.toLowerCase().includes(q)
  })

  const idx = Math.max(0, shown.findIndex((u) => String(u.unit_id) === String(selectedId)))
  const current = shown[idx]

  // PDF blobs are released when changing clauses or leaving the viewer.
  useEffect(() => {
    if (!pdfOpen || !originalPdf || !current) {
      setPdfState({ status: 'idle' })
      return
    }

    let cancelled = false
    let objectUrl = null

    setPdfState({ status: 'loading' })

    highlightPdf(originalPdf, current.text || '', Number(current.pages?.[0]) || 0)
      .then(({ blob, highlighted, page }) => {
        objectUrl = URL.createObjectURL(blob)

        if (cancelled) URL.revokeObjectURL(objectUrl)
        else setPdfState({
          status: 'ready',
          url: objectUrl,
          highlighted,
          page
        })
      })
      .catch((error) => {
        if (!cancelled) setPdfState({
          status: 'error',
          message: error.message
        })
      })

    return () => {
      cancelled = true
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [pdfOpen, originalPdf, current?.unit_id])

  // Select a clause from links elsewhere in the results.
  useEffect(() => {
    if (!focus?.id) return
    setFilter('all')
    setCat('ALL')
    setQuery('')
    setSelectedId(focus.id)
  }, [focus])

  // Keep the selected row visible.
  useEffect(() => {
    const box = listRef.current
    const el = itemRef.current

    if (box && el) {
      box.scrollTop = Math.max(
        0,
        el.offsetTop - box.clientHeight / 2 + el.clientHeight / 2
      )
    }
  }, [current?.unit_id])

  function pick(id) {
    setSelectedId(id)

    if (window.matchMedia('(max-width: 900px)').matches) {
      setTimeout(() => detailRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start'
      }), 0)
    }
  }

  const step = (d) => shown[idx + d] && setSelectedId(shown[idx + d].unit_id)

  const finds = current ? findings.get(String(current.unit_id)) || [] : []
  const note = current ? blank.get(String(current.unit_id)) : null
  const explanation = current ? explanations?.[current.unit_id] : null

  const chip = (key, label, n) => (
    <button
      type="button"
      key={key}
      className={`chip ${filter === key ? 'active' : ''}`}
      aria-pressed={filter === key}
      onClick={() => setFilter(key)}
    >
      {label} <span className="chip-n">{n}</span>
    </button>
  )

  return (
    <section
      className="card rv"
      id="sec-review"
      aria-label="مراجعة العقد ونتائج التحليل"
    >
      <div className="rv-head">
        <div>
          <span className="eyebrow">مراجعة العقد</span>
          <h2>العقد والتحليل في مكان واحد</h2>

          <p className="muted">
            اختر بندًا من القائمة لتشوف نصه الأصلي وشرحه المبسط وما رصدناه فيه. الجزء المظلل في النص هو الدليل الذي استندنا إليه.
          </p>
        </div>

        <span className="rv-count">{units.length} بند</span>
      </div>

      <div className="rv-grid">
        <div className="rv-pane rv-list-pane">
          <div className="rv-tools">
            <label className="sr-only" htmlFor="rv-search">
              ابحث في بنود العقد
            </label>

            <input
              id="rv-search"
              className="rv-search"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="ابحث في البنود بكلمة أو رقم…"
            />

            <div className="chips" role="group" aria-label="تصفية البنود">
              {chip('all', 'الكل', units.length)}
              {counts.risk > 0 && chip('risk', 'فيها خطر', counts.risk)}
              {counts.alert > 0 && chip('alert', 'فيها تنبيه', counts.alert)}
              {counts.ambiguity > 0 && chip('ambiguity', 'فيها غموض', counts.ambiguity)}
              {counts.blank > 0 && chip('blank', 'فيها فراغ', counts.blank)}
            </div>

            {classified && presentCats.length > 1 && (
              <label className="rv-select">
                <span className="sr-only">الفئة</span>

                <select value={cat} onChange={(e) => setCat(e.target.value)}>
                  <option value="ALL">كل الفئات</option>

                  {presentCats.map((c) => (
                    <option key={c} value={c}>
                      {CATEGORIES[c].name}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>

          <div className="rv-list" ref={listRef}>
            {shown.map((u) => {
              const f = findings.get(String(u.unit_id)) || []
              const sev = topSeverity(f) || (blank.has(String(u.unit_id)) ? 'blank' : '')
              const selected = current && String(current.unit_id) === String(u.unit_id)
              const nRisk = f.filter((x) => x.cls === 'risk').length
              const nAlert = f.filter((x) => x.cls === 'alert').length

              return (
                <button
                  type="button"
                  key={u.unit_id}
                  ref={selected ? itemRef : undefined}
                  aria-current={selected ? 'true' : undefined}
                  className={`rv-item ${sev ? `sev-${sev}` : ''} ${selected ? 'selected' : ''}`}
                  onClick={() => pick(u.unit_id)}
                >
                  <span className="rv-item-top">
                    <span className="id-tag" dir="ltr">
                      {u.unit_id}
                    </span>

                    <span className="rv-badges">
                      {u.ambiguity?.label === 'AMBIGUOUS' && (
                        <span className="tag-ambiguity">غموض</span>
                      )}

                      {nRisk > 0 && (
                        <span className="badge risk">{nRisk} خطر</span>
                      )}

                      {nAlert > 0 && (
                        <span className="badge alert">{nAlert} تنبيه</span>
                      )}

                      {blank.has(String(u.unit_id)) && (
                        <span className="tag-warn">
                          {nRisk ? 'خطر مرتبط بفراغ' : 'فراغ'}
                        </span>
                      )}
                    </span>
                  </span>

                  <strong>{heading(u)}</strong>
                  <span className="rv-snippet">{u.text}</span>
                </button>
              )
            })}

            {!shown.length && (
              <p className="rv-empty">
                ما فيه بنود تطابق البحث أو التصفية.
              </p>
            )}
          </div>
        </div>

        <div className="rv-pane rv-detail" ref={detailRef} aria-live="polite">
          {current ? (
            <div className="rv-detail-in">
              <div className="rv-detail-title">
                <span className="id-tag" dir="ltr">
                  {current.unit_id}
                </span>

                <h3>{heading(current)}</h3>

                {(current.pages || []).length > 0 && (
                  <span className="muted-sm">
                    صفحة {current.pages.join('، ')}
                  </span>
                )}
              </div>

              {originalPdf && (
                <div className="rv-pdf-panel no-print">
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-expanded={pdfOpen}
                    onClick={() => setPdfOpen((v) => !v)}
                  >
                    {pdfOpen
                      ? 'إخفاء ملف PDF الأصلي'
                      : 'عرض البند داخل PDF الأصلي'}
                  </button>

                  {pdfOpen && (
                    <div className="rv-pdf-body">
                      {pdfState.status === 'loading' && (
                        <p role="status" className="muted">
                          جارٍ تحديد موضع البند في صفحات العقد…
                        </p>
                      )}

                      {pdfState.status === 'error' && (
                        <p role="alert" className="muted">
                          {pdfState.message || 'تعذّر تجهيز PDF.'}
                          {' '}النص المستخرج متاح أدناه.
                        </p>
                      )}

                      {pdfState.status === 'ready' && (
                        <>
                          <p className="muted-sm" role="status">
                            {pdfState.highlighted
                              ? 'تم تحديد نص مطابق داخل PDF وتظليله.'
                              : 'لم نعثر على تطابق نصي موثوق داخل PDF؛ نعرض الصفحة الأصلية دون تظليل. راجع النص المستخرج أدناه.'}
                          </p>

                          <div
                            className="rv-pdf-zoom"
                            role="group"
                            aria-label="تكبير العقد الأصلي"
                          >
                            <button
                              type="button"
                              onClick={() => setPdfZoom((z) => Math.max(75, z - 25))}
                              disabled={pdfZoom <= 75}
                            >
                              − تصغير
                            </button>

                            <span>{pdfZoom}%</span>

                            <button
                              type="button"
                              onClick={() => setPdfZoom((z) => Math.min(200, z + 25))}
                              disabled={pdfZoom >= 200}
                            >
                              + تكبير
                            </button>

                            <button
                              type="button"
                              onClick={() => setPdfZoom(135)}
                            >
                              إعادة الضبط
                            </button>
                          </div>

                          <iframe
                            title="العقد الأصلي بصيغة PDF"
                            key={`${current.unit_id}-${pdfState.page}-${pdfState.url}-${pdfZoom}`}
                            src={`${pdfState.url}#page=${pdfState.page}&zoom=${pdfZoom}`}
                            className="rv-pdf-frame"
                          />

                          <a
                            className="link-btn"
                            href={pdfState.url}
                            target="_blank"
                            rel="noreferrer"
                          >
                            فتح ملف PDF في نافذة مستقلة
                          </a>
                        </>
                      )}
                    </div>
                  )}
                </div>
              )}

              <div className="rv-block">
                <span className="rv-label">النص الأصلي</span>
                <Highlighted text={current.text || ''} finds={finds} />
              </div>

              <div className="rv-explain">
                <div className="rv-explain-head">
                  <strong>شرح مبسط للبند</strong>
                </div>

                {explanation ? (
                  <p>{explanation}</p>
                ) : (
                  <p className="muted">
                    الشرح غير متوفر لهذا البند.
                  </p>
                )}

                {templateWarning(current.text) && (
                  <p className="template-warning" role="note">
                    {templateWarning(current.text)}
                  </p>
                )}

                <p className="muted-sm">
                  الشرح للتوضيح فقط، والمرجع هو النص الأصلي أعلاه.
                </p>
              </div>

              {current.ambiguity?.label === 'AMBIGUOUS' && (
                <div className="ambiguity-note">
                  <strong>غموض يحتاج مراجعة</strong>

                  <p>
                    {(current.ambiguity.types || [])
                      .map(t => t.name)
                      .join('، ') || 'نوع غير محدد'}
                  </p>

                  <p>
                    {(current.ambiguity.spans || [])
                      .map(s => `«${s.text}»`)
                      .join('، ') || 'رُصد الغموض على مستوى البند دون تحديد عبارة بعينها.'}
                  </p>

                  <p className="muted-sm">
                    يُفضّل توضيح المقصود قبل التوقيع.
                  </p>
                </div>
              )}

              {(current.categories || []).length > 0 && (
                <div className="rv-block">
                  <span className="rv-label">الفئة</span>

                  <div className="tags">
                    {current.categories.map((c) => (
                      <span key={c} className="cat-tag">
                        <span
                          className="dot"
                          style={{ background: category(c).color }}
                          aria-hidden="true"
                        />
                        {category(c).name}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="rv-block">
                <span className="rv-label">
                  المخاطر والتنبيهات في هذا البند
                </span>

                {finds.length ? finds.map((f) => {
                  const unmatched = f.quotes.filter(
                    (x) => !locate(current.text || '', x)
                  )

                  return (
                    <div key={f.id} className={`risk-card ${f.cls}`}>
                      <div className="risk-head">
                        <span className={`badge ${f.cls}`}>
                          {SEV[f.cls]}
                        </span>

                        <span className="risk-name">{f.name}</span>
                        <span className="cat-tag">{f.catName}</span>

                        {f.needsReview && (
                          <span className="tag-warn">يحتاج مراجعة</span>
                        )}
                      </div>

                      {unmatched.map((x, i) => (
                        <blockquote key={i} className="quote">
                          «{x}»
                        </blockquote>
                      ))}
                    </div>
                  )
                }) : (
                  <p className="muted">
                    ما رصدنا مخاطر أو تنبيهات في هذا البند.
                  </p>
                )}

                {note && (
                  <div className="notice notice-warn">
                    <div>
                      <div className="notice-title">
                        فيه حقل غير معبّأ
                      </div>

                      {note.excerpts.map((x, i) => (
                        <div key={i} className="contract-text sm">
                          {x}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="rv-step">
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => step(-1)}
                  disabled={idx <= 0}
                >
                  → البند السابق
                </button>

                <span className="muted-sm">
                  {idx + 1} من {shown.length}
                </span>

                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => step(1)}
                  disabled={idx >= shown.length - 1}
                >
                  البند التالي ←
                </button>
              </div>
            </div>
          ) : (
            <p className="rv-empty">
              اختر بندًا من القائمة لعرض تفاصيله.
            </p>
          )}
        </div>
      </div>

      <p className="rv-note">
        يمكن مراجعة النص المستخرج دائمًا؛ وعند رفع PDF يمكن عرض الصفحة الأصلية مع تظليل موضع النص إذا أمكن تحديد تطابق موثوق.
      </p>
    </section>
  )
}