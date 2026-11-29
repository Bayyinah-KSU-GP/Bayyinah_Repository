import { useEffect, useState } from 'react'
import { duration } from '../lib/format.js'

export const STEPS = ['قراءة محتوى العقد', 'تحليل البنود ورصد الملاحظات', 'إعداد وعرض النتائج']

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
        <span className="loading-title">جارٍ تحليل عقدك</span>
        <span className="muted-sm timer">مضى {duration(now - startedAt)}</span>
      </div>
      <div className="indeterminate" aria-hidden="true"><span /></div>
      <p className="muted">نعمل على تحليل محتوى عقدك وإعداد النتائج.</p>
      {now - startedAt > 240000 && <p className="notice notice-warn">التحليل أطول من المعتاد. ممكن تنتظر شوي، وإذا طوّل أكثر حاول مرة ثانية.</p>}
      <ol className="steps">
        {STEPS.map((s) => <li key={s}>{s}</li>)}
      </ol>
    </div>
  )
}
