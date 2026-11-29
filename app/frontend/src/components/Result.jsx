import { useState } from 'react'
import { category, kind } from '../lib/categories.js'
import { topRisks } from '../lib/findings.js'
import { duration, formatDate } from '../lib/format.js'
import CategoryCard from './CategoryCard.jsx'
import ContractViewer from './ContractViewer.jsx'
import ReviewList from './ReviewList.jsx'
import PartiesCard from './PartiesCard.jsx'
import { Check, Plus } from './Icons.jsx'
import { STEPS } from './LoadingCard.jsx'
import { riskBasis, riskNotes } from '../lib/riskContext.js'
import { exportContractReport } from '../lib/exportReport.js'
import { contractNotices } from '../lib/notices.js'

const KIND_LABEL = {
  unfilled_field: 'حقل غير معبّأ',
  empty_clause: 'بند فاضي'
}

function Tile({ value, label, tone }) {
  return (
    <div className={`tile ${tone || ''}`}>
      <div className={`tile-value ${tone || ''}`}>
        {value}
      </div>
      <div className="tile-label">{label}</div>
    </div>
  )
}

const jump = (id) =>
  document.getElementById(id)?.scrollIntoView({
    behavior: 'smooth',
    block: 'start'
  })

export default function Result({
  contract: c,
  originalPdf,
  elapsed,
  onNew
}) {
  const analysis = c.analysis || []
  const firstOk = analysis.find((a) => a.status === 'ok')

  const [open, setOpen] = useState(() =>
    firstOk ? { [firstOk.category]: true } : {}
  )

  const [focus, setFocus] = useState(null)

  const classified = c.classification?.status === 'ok'
  const unfilled = c.unfilled || []
  const top = topRisks(analysis)
  const nRisk = top.filter((r) => r.kind === 'خطر').length
  const nAlert = top.length - nRisk
  const missing = c.missing

  const failedCategories = analysis.filter((a) =>
    ['error', 'unavailable', 'pending'].includes(a.status)
  )

  const notes = contractNotices(c)
  const allUnits = c.units || []

  const ambiguous = allUnits.filter(
    (u) => u.ambiguity?.label === 'AMBIGUOUS'
  )

  const ambiguityOk = c.ambiguity?.status === 'ok'

  function go(code) {
    setOpen((o) => ({
      ...o,
      [code]: true
    }))

    setTimeout(() => jump(`cat-${code}`), 0)
  }

  function viewClause(id) {
    setFocus({
      id,
      n: Date.now()
    })

    setTimeout(() => jump('sec-review'), 0)
  }

  const nav = [
    ['sec-summary', 'الملخص'],
    c.analysis && ['sec-risks', 'أهم المخاطر'],
    c.ambiguity && ['sec-ambiguity', 'البنود الغامضة'],
    c.review && ['sec-vague', 'صياغة تحتاج مراجعة'],
    ['sec-parties', 'الأطراف'],
    ['sec-review', 'مراجعة العقد'],
    c.analysis &&
      analysis.length > 0 &&
      ['sec-cats', 'تحليل الفئات'],
    ['sec-blanks', 'الفراغات']
  ].filter(Boolean)

  return (
    <div className="result">

      <header
        className="report-print-heading"
        aria-hidden="true"
      >
        <strong>بيّنة | تقرير تحليل العقد</strong>
        <span>
          ملخص النتائج والملاحظات المستخرجة من النص
        </span>
      </header>

      {/* Analysis summary */}

      <section
        className="card rv-summary"
        id="sec-summary"
      >
        <div className="rv-summary-main">
          <span className="done">
            <Check />
            {failedCategories.length
              ? 'اكتمل التحليل جزئيًا'
              : 'اكتمل التحليل'}
          </span>

          <h2 className="rv-file">
            {c.file_name || 'نص ملصوق'}
          </h2>

          <p className="muted-sm">
            {[
              formatDate(c.created_at),
              elapsed != null &&
                `المدة ${duration(elapsed)}`
            ]
              .filter(Boolean)
              .join(' · ')}
          </p>

          <div className="rv-steps">
            {STEPS.map((s) => (
              <span key={s} className="done-step">
                <span
                  className="dot sm ok"
                  aria-hidden="true"
                />
                {s}
              </span>
            ))}
          </div>
        </div>

        <button
          type="button"
          className="ghost-btn no-print"
          onClick={() => exportContractReport(c, elapsed)}
        >
          فتح تقرير PDF للطباعة
        </button>
      </section>

      {/* Partial analysis notices */}

      {failedCategories.length > 0 && (
        <div
          className="notice notice-warn"
          role="alert"
        >
          لم يكتمل استخراج {failedCategories.length} من
          فئات العقد (
          {failedCategories.map((a) => a.name).join('، ')}
          ). النتائج المعروضة جزئية، ويُفضّل إعادة التحليل
          عند توفر الخدمة.
        </div>
      )}

      {notes.map((n) => (
        <div key={n} className="notice notice-warn">
          {n}
        </div>
      ))}

      {/* Result statistics */}

      <div className="tiles">

        <Tile
          value={allUnits.length}
          label="بند محلَّل"
        />

        <Tile
          value={c.analysis ? nRisk : '—'}
          label="مخاطر"
          tone="risk"
        />

        <Tile
          value={c.analysis ? nAlert : '—'}
          label="تنبيهات"
          tone="warn"
        />

        <Tile
          value={ambiguityOk ? ambiguous.length : '—'}
          label="البنود الغامضة"
        />

        <Tile
          value={unfilled.length}
          label="الفراغات التي لم تُملأ"
          tone={unfilled.length ? 'warn' : 'ok'}
        />

        <Tile
          value={missing ? `${4 - missing.length} / 4` : '—'}
          label="الفئات المهمة موجودة"
          tone={missing && missing.length ? 'warn' : 'ok'}
        />

      </div>

      {/* Section navigation */}

      <nav
        className="rv-nav no-print"
        aria-label="أقسام النتيجة"
      >
        {nav.map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => jump(id)}
          >
            {label}
          </button>
        ))}
      </nav>

      {/* Risks and alerts */}

      {c.analysis && (
        <section
          className="card section"
          id="sec-risks"
        >
          <h2>أهم المخاطر</h2>

          {top.length ? (
            <>
              <p className="muted">
                {nRisk} خطر و{nAlert} تنبيه من{' '}
                {analysis.filter((a) => a.status === 'ok').length}
                {' '}فئة محلّلة. اضغط على أي واحد لتشوف
                تفاصيله، أو «عرض في العقد» لتقرأ البند نفسه.
              </p>

              <div className="top-risks">

                {top.map((r) => (
                  <div
                    key={r.risk_id}
                    className={`top-risk-row ${kind(r.kind).cls}`}
                  >
                    <button
                      type="button"
                      className="top-risk"
                      onClick={() => go(r.cat)}
                    >
                      <span
                        className={`badge ${kind(r.kind).cls}`}
                      >
                        {r.kind}
                      </span>

                      <span className="risk-name">
                        {r.name}
                      </span>

                      <span
                        className={`basis ${riskBasis(r).type}`}
                      >
                        {riskBasis(r).label}
                      </span>

                      <span className="cat-tag">
                        <span
                          className="dot"
                          style={{
                            background: category(r.cat).color
                          }}
                          aria-hidden="true"
                        />

                        {r.catName}
                      </span>

                      <span className="top-where muted-sm">
                        {r.clauses.length
                          ? `البند ${r.clauses.join('، ')}`
                          : 'غياب شرط ذي صلة'}
                      </span>
                    </button>

                    {r.clauses.length > 0 && (
                      <button
                        type="button"
                        className="link-btn no-print"
                        onClick={() => viewClause(r.clauses[0])}
                      >
                        عرض في العقد
                      </button>
                    )}

                    {riskNotes(r, allUnits).map((n, i) => (
                      <p
                        key={i}
                        className="risk-context"
                      >
                        {n}
                      </p>
                    ))}

                    {r.context_quote && (
                      <blockquote className="quote risk-context-quote">
                        «{r.context_quote}»

                        <div className="quote-src">
                          من البند{' '}
                          <span dir="ltr">
                            {r.context_clause}
                          </span>
                        </div>
                      </blockquote>
                    )}
                  </div>
                ))}

              </div>
            </>
          ) : (
            <p className="muted">
              ما رصدنا مخاطر في الفئات المحلّلة.
            </p>
          )}
        </section>
      )}

      {/* Ambiguity detection */}

      {c.ambiguity && (
        <section
          className="card section"
          id="sec-ambiguity"
        >
          <div className="ambiguity-section-head">
            <h2>البنود الغامضة</h2>

            <p className="muted">
              الغموض مؤشر يستدعي المراجعة، ولا يعني
              بالضرورة وجود خطر.
            </p>

            {!ambiguityOk ? (
              <p className="muted-sm">
                لم يكتمل فحص الغموض.
              </p>
            ) : (
              <p className="muted-sm">
                تم فحص {c.ambiguity.checked} من{' '}
                {allUnits.length} بند.
              </p>
            )}
          </div>

          {ambiguityOk && !ambiguous.length && (
            <p className="muted">
              لم يُرصد غموض في البنود المفحوصة.
            </p>
          )}

          <div className="ambiguity-list">

            {ambiguous.map((u) => (
              <article
                className="ambiguity-note ambiguity-row"
                key={u.unit_id}
              >
                <div className="ambiguity-content">

                  <div className="ambiguity-heading">
                    <strong>
                      {u.title}
                      {u.subtitle ? ` · ${u.subtitle}` : ''}
                    </strong>

                    <span
                      className="id-tag"
                      dir="ltr"
                    >
                      {u.unit_id}
                    </span>
                  </div>

                  <div className="ambiguity-types">
                    {(u.ambiguity.types || []).length ? (
                      u.ambiguity.types.map((t, i) => (
                        <span
                          className="tag-ambiguity"
                          key={i}
                        >
                          {t.name}
                        </span>
                      ))
                    ) : (
                      <span className="tag-ambiguity">
                        نوع غير محدد
                      </span>
                    )}
                  </div>

                  <p className="ambiguity-phrase">
                    {(u.ambiguity.spans || [])
                      .map((s) => `«${s.text}»`)
                      .join('، ') ||
                      'رُصد الغموض على مستوى البند دون تحديد عبارة بعينها.'}
                  </p>

                </div>

                <button
                  type="button"
                  className="ambiguity-view no-print"
                  onClick={() => viewClause(u.unit_id)}
                >
                  عرض في العقد
                  <span aria-hidden="true"> ←</span>
                </button>

              </article>
            ))}

          </div>
        </section>
      )}

      {/* Essential categories */}

      {missing && (
        missing.length === 0 ? (
          <section className="notice notice-ok">
            <Check size={22} />

            <div>
              <div className="notice-title">
                الفئات المهمة كلها موجودة
              </div>

              <div>
                لقينا بنودًا لنطاق العمل، والدفع،
                والمدة والتسليم، وإنهاء العقد.
              </div>
            </div>
          </section>
        ) : (
          <section className="notice notice-warn">
            <div>
              <div className="notice-title">
                فئات مهمة ما لقيناها في العقد
              </div>

              <div>
                العقد ما فيه بنود عن:{' '}
                {missing.map((m) => m.name).join('، ')}.
                اطلب إضافتها قبل التوقيع.
              </div>
            </div>
          </section>
        )
      )}

      {/* Optional wording review */}

      {c.review && (
        <div id="sec-vague">
          <ReviewList
            review={c.review}
            onCategory={go}
          />
        </div>
      )}

      {/* Contract parties */}

      <div id="sec-parties">
        <PartiesCard parties={c.parties} />
      </div>

      {/* Contract viewer */}

      <ContractViewer
        units={allUnits}
        analysis={analysis}
        unfilled={unfilled}
        explanations={c.explanations || {}}
        classified={classified}
        focus={focus}
        originalPdf={originalPdf}
      />

      {/* Category analysis */}

      {c.analysis && analysis.length > 0 && (
        <section
          className="section-plain"
          id="sec-cats"
        >
          <div className="section-head">
            <h2>تحليل الفئات</h2>

            <p className="muted">
              لكل فئة: المعلومات اللي استخرجناها من
              بنودها، والمخاطر اللي فحصناها. اضغط على
              الفئة لتفتحها.
            </p>
          </div>

          {analysis.map((a) => (
            <CategoryCard
              key={a.category}
              entry={a}
              units={allUnits}
              open={!!open[a.category]}
              onToggle={() =>
                setOpen((o) => ({
                  ...o,
                  [a.category]: !o[a.category]
                }))
              }
            />
          ))}
        </section>
      )}

      {/* Unfilled fields */}

      <section
        className="card section"
        id="sec-blanks"
      >
        <h2>الفراغات التي لم تُملأ</h2>

        {unfilled.length ? (
          <>
            <p className="muted">
              لا توقّع العقد قبل ما تتعبّى هذي الأماكن.
            </p>

            {unfilled.map((b) => (
              <div
                key={b.unit_id}
                className="blank"
              >
                <div className="blank-head">

                  <span className="tag-warn">
                    {KIND_LABEL[b.kind] || b.kind}
                  </span>

                  <span className="clause-title">
                    {b.title}
                  </span>

                  <span
                    className="id-tag"
                    dir="ltr"
                  >
                    {b.unit_id}
                  </span>

                </div>

                {b.description && (
                  <p className="muted">
                    {b.description}
                  </p>
                )}

                {(b.excerpts || []).map((ex, i) => (
                  <p
                    key={i}
                    className="contract-text sm"
                  >
                    {ex}
                  </p>
                ))}

                {(b.related_risks || []).length > 0 && (
                  <p className="risk-context">
                    يتعلق بهذه الخانة:{' '}
                    {b.related_risks
                      .map((r) => r.name)
                      .join('، ')}.
                    عبّئها أولًا ثم أعد التحليل.
                  </p>
                )}

              </div>
            ))}
          </>
        ) : (
          <p className="muted">
            لم نكتشف فراغات لم تُملأ في العقد.
          </p>
        )}
      </section>

      {/* Final actions */}

      <div className="result-end no-print">

        <button
          type="button"
          className="btn-primary"
          onClick={onNew}
        >
          <Plus /> تحليل عقد آخر
        </button>

        <button
          type="button"
          className="ghost-btn"
          onClick={() => exportContractReport(c, elapsed)}
        >
          فتح تقرير PDF للطباعة
        </button>

      </div>

      <p className="muted-sm">
        بيّنة أداة مساعدة لفهم العقد، ولا تغني عن
        الاستشارة القانونية.
      </p>

    </div>
  )
}