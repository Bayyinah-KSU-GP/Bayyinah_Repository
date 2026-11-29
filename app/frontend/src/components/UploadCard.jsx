import { useRef, useState } from 'react'
import { MAX_TEXT_CHARS, MAX_UPLOAD_MB } from '../lib/api.js'
import { decodeText, isPdf, isTxt } from '../lib/files.js'
import { fileSize } from '../lib/format.js'
import { Alert, Close } from './Icons.jsx'

const base = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round', 'aria-hidden': true }
const UploadIcon = () => <svg width="34" height="34" viewBox="0 0 24 24" {...base}><path d="M12 16V4M7 9l5-5 5 5M5 20h14" /></svg>

/** One input at a time: an attached PDF or TXT file (PBI-01) or pasted text (PBI-02).
 *  A TXT file is read here and sent to the server as text, the same way as pasted text. */
export default function UploadCard({ onSend }) {
  const [tab, setTab] = useState('file')
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [error, setError] = useState(null)
  const [drag, setDrag] = useState(false)
  const input = useRef(null)

  async function pick(f) {
    if (!f) return
    const txt = !isPdf(f) && isTxt(f)
    if (!isPdf(f) && !txt) {
      setError({ title: 'صيغة الملف غير مدعومة', body: `الملف «${f.name}» ليس PDF ولا TXT. احفظه بإحدى الصيغتين وأرفقه من جديد، أو انسخ نصه والصقه في «لصق نص».` })
      return
    }
    if (f.size > MAX_UPLOAD_MB * 1024 * 1024) {
      setError({ title: 'الملف كبير', body: `حجم الملف أكبر من ${MAX_UPLOAD_MB} ميجابايت.` })
      return
    }
    let content = null
    if (txt) {
      try {
        content = decodeText(await f.arrayBuffer()).replace(/\r\n?/g, '\n')
      } catch {
        setError({ title: 'تعذّرت قراءة الملف', body: `ما قدرنا نقرأ نص الملف «${f.name}». انسخ نصه والصقه في «لصق نص».` })
        return
      }
      if (!content.trim()) { setError({ title: 'الملف فارغ', body: `الملف «${f.name}» ما فيه نص. أرفق ملفًا فيه نص العقد.` }); return }
      if (content.length > MAX_TEXT_CHARS) { setError({ title: 'النص طويل', body: 'النص أطول من الحد المسموح.' }); return }
    }
    setError(null)
    setFile({ file: f, name: f.name, size: f.size, format: txt ? 'TXT' : 'PDF', text: content })
  }

  const clearFile = () => { setFile(null); if (input.current) input.current.value = '' }
  const canSend = tab === 'file' ? !!file : true

  function submit(e) {
    e.preventDefault()
    if (!canSend) return
    if (tab === 'text') {
      if (!text.trim()) { setError({ title: 'نص العقد مطلوب', body: 'يرجى إدخال نص العقد قبل بدء التحليل.' }); return }
      if (text.length > MAX_TEXT_CHARS) { setError({ title: 'النص طويل', body: `النص أطول من ${MAX_TEXT_CHARS.toLocaleString('ar-SA')} حرف. اختصره أو أرفقه كملف.` }); return }
      onSend({ text })
    } else if (file.format === 'TXT') onSend({ text: file.text, fileName: file.name, fileSize: file.size, format: 'TXT' })
    else onSend({ file: file.file })
  }

  return (
    <form className="upload-card card" onSubmit={submit}>
      <div className="upload-tabs" role="tablist" aria-label="طريقة إدخال العقد">
        <button type="button" role="tab" id="tab-file" aria-selected={tab === 'file'} aria-controls="panel-file" className={tab === 'file' ? 'active' : ''} onClick={() => { setTab('file'); setError(null) }}>رفع ملف</button>
        <button type="button" role="tab" id="tab-text" aria-selected={tab === 'text'} aria-controls="panel-text" className={tab === 'text' ? 'active' : ''} onClick={() => { setTab('text'); setError(null) }}>لصق نص</button>
      </div>

      {error && (
        <div className="notice notice-risk upload-error" role="alert">
          <Alert />
          <div><div className="notice-title">{error.title}</div><div>{error.body}</div></div>
          <button type="button" className="icon-btn" aria-label="إغلاق الرسالة" onClick={() => setError(null)}><Close /></button>
        </div>
      )}

      {tab === 'file' ? (
        <div role="tabpanel" id="panel-file" aria-labelledby="tab-file" className="upload-panel">
          <input ref={input} type="file" accept=".pdf,application/pdf,.txt,text/plain" hidden onChange={(e) => pick(e.target.files[0])} />
          {file ? (
            <div className="file-ready">
              <span className="pdf-icon" aria-hidden="true">{file.format}</span>
              <div className="file-ready-text"><strong>{file.name}</strong><span className="muted-sm">{file.format === 'TXT' ? 'ملف نصي' : 'ملف PDF'} · {fileSize(file.size)}</span></div>
              <button type="button" className="link-btn" onClick={() => input.current?.click()}>استبدال</button>
              <button type="button" className="icon-btn" aria-label="إزالة الملف" onClick={clearFile}><Close /></button>
            </div>
          ) : (
            <div className={`dropzone ${drag ? 'drag' : ''}`}
              onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]) }}>
              <UploadIcon />
              <strong>اسحب الملف هنا</strong>
              <span className="muted">أو</span>
              <button type="button" className="btn-outline" onClick={() => input.current?.click()}>اختر ملفًا من جهازك</button>
              <span className="muted-sm">PDF أو TXT · حتى {MAX_UPLOAD_MB} ميجابايت</span>
            </div>
          )}
        </div>
      ) : (
        <div role="tabpanel" id="panel-text" aria-labelledby="tab-text" className="upload-panel">
          <label htmlFor="contract-text" className="sr-only">نص العقد</label>
          <textarea id="contract-text" className="upload-text" rows={10} value={text} onChange={(e) => { setText(e.target.value); if (error?.title === 'نص العقد مطلوب' && e.target.value.trim()) setError(null) }} placeholder="الصق نص العقد هنا…" />
          <div className="upload-count muted-sm">{text.length.toLocaleString('ar-SA')} / {MAX_TEXT_CHARS.toLocaleString('ar-SA')} حرف</div>
        </div>
      )}

      <div className="upload-actions">
        <button type="submit" className="btn-primary btn-lg" disabled={!canSend}>ابدأ التحليل</button>
        <span className="muted-sm">عادةً ياخذ التحليل دقيقة أو دقيقتين</span>
      </div>
    </form>
  )
}
