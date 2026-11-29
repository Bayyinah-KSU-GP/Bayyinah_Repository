import { useEffect, useState } from 'react'
import { analyze, health, MAX_UPLOAD_MB } from './lib/api.js'
import { useRoute } from './lib/route.js'
import About from './components/About.jsx'
import ErrorCard from './components/ErrorCard.jsx'
import Home from './components/Home.jsx'
import LoadingCard from './components/LoadingCard.jsx'
import Result from './components/Result.jsx'
import SiteFooter from './components/SiteFooter.jsx'
import SiteHeader from './components/SiteHeader.jsx'
import Submission from './components/Submission.jsx'
import UploadCard from './components/UploadCard.jsx'

const metaOf = (input) =>
  input.file
    ? { kind: 'file', format: 'PDF', name: input.file.name, size: input.file.size }
    : input.fileName
    ? { kind: 'file', format: input.format, name: input.fileName, size: input.fileSize }
    : { kind: 'text', length: input.text.length }

export default function App() {
  const [route, go] = useRoute()
  const [job, setJob] = useState({ status: 'idle' }) // idle | loading | done | error
  const [offline, setOffline] = useState(false)

  useEffect(() => { health().then((h) => setOffline(h === null)) }, [])

  async function send(input) {
    const meta = metaOf(input)
    const startedAt = Date.now()
    setJob({ status: 'loading', meta, startedAt })
    window.scrollTo({ top: 0 })
    try {
      const analyzed = await analyze(input)
      const contract = input.fileName ? { ...analyzed, file_name: input.fileName } : analyzed
      setOffline(false)
      setJob({ status: 'done', meta, contract, originalPdf: input.file || null, elapsed: Date.now() - startedAt })
    } catch (error) {
      if (error.code === 'network') setOffline(true)
      setJob({ status: 'error', meta, error })
    }
  }
  const reset = () => { setJob({ status: 'idle' }); go('/analyze'); window.scrollTo({ top: 0 }) }

  const state = job.status === 'loading' ? 'busy' : job.status === 'done' && route !== '/analyze' ? 'ready' : null
  const canReset = route === '/analyze' && (job.status === 'done' || job.status === 'error')

  return (
    <div className="app">
      <a className="skip-link" href="#main">تخطَّ إلى المحتوى</a>
      <SiteHeader route={route} state={state} canReset={canReset} onNew={reset} />
      <main id="main" className="page">
        {route === '/' && <Home offline={offline} />}
        {route === '/about' && <About />}
        {route === '/analyze' && (
          job.status === 'idle' ? (
            <section className="page-narrow">
              <div className="input-intro">
                <span className="section-kicker">ابدأ من هنا</span>
                <h1>حلّل عقدك بوضوح.</h1>
                <p>ارفع ملف العقد أو أدخل نصه، وراجع البنود والمخاطر وشرحها.</p>
              </div>
              {offline && <div className="notice notice-warn" role="status">خادم التحليل غير متصل حاليًا. شغّل الـ Backend ثم حدّث الصفحة.</div>}
              <UploadCard onSend={send} />
              <ul className="upload-notes">
                <li><strong>الصيغ المدعومة</strong><span>PDF أو TXT حتى {MAX_UPLOAD_MB} ميجابايت عند رفع ملف. ويمكن إدخال نص العقد مباشرة.</span></li>
                <li><strong>الخصوصية</strong><span>يُرسل نص العقد لخدمات خارجية لإتمام التحليل، ولا يُحفظ في قاعدة بيانات.</span></li>
                <li><strong>تنبيه</strong><span>النتائج مساعدة على الفهم ولا تغني عن الاستشارة القانونية.</span></li>
              </ul>
            </section>
          ) : (
            <section className="page-wide">
              {job.status === 'loading' && (<><Submission meta={job.meta} /><LoadingCard startedAt={job.startedAt} /></>)}
              {job.status === 'error' && (
                <>
                  <Submission meta={job.meta} />
                  <ErrorCard error={job.error} />
                  <div className="result-end"><button type="button" className="btn-primary" onClick={reset}>حاول مرة ثانية</button></div>
                </>
              )}
              {job.status === 'done' && <Result contract={job.contract} originalPdf={job.originalPdf} elapsed={job.elapsed} onNew={reset} />}
            </section>
          )
        )}
      </main>
      <SiteFooter />
    </div>
  )
}
