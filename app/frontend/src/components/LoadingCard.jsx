import { useEffect, useState } from 'react'
import { duration } from '../lib/format.js'

export const STEPS = ['استخراج النص', 'تقسيم البنود', 'الترجمة', 'التصنيف', 'تحليل الفئات والمخاطر']

export default function LoadingCard({ startedAt }) {
  const [now, setNow] = useState(Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [])

  return (
    <div className="card loading" role="status" aria-live="polite">
      <div className="loading-head">
        <span className="spinner" aria-hidden="true" />
        <span className="loading-title">جاري تحليل العقد…</span>
        <span className="muted-sm timer">مضى {duration(now - startedAt)}</span>
      </div>
      <p className="muted">نمر على هذي الخطوات بالترتيب، وعادةً ياخذ التحليل دقيقة أو دقيقتين.</p>
      <ol className="steps">
        {STEPS.map((s) => <li key={s}>{s}</li>)}
      </ol>
    </div>
  )
}
