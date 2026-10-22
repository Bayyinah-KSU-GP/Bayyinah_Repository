import { useRef, useState } from 'react'
import { MAX_TEXT_CHARS, MAX_UPLOAD_MB } from '../lib/api.js'
import { fileSize } from '../lib/format.js'
import { Alert, Clip, Close, Send } from './Icons.jsx'

const isPdf = (f) => f.name.toLowerCase().endsWith('.pdf') || f.type === 'application/pdf'
const isTxt = (f) => f.name.toLowerCase().endsWith('.txt') || f.type === 'text/plain'

/** Text of a .txt file: UTF-16 when it starts with its mark, else UTF-8, else the Windows Arabic encoding
 *  (cp1256), the encoding many Arabic files saved on Windows use. Same order as the preamble notebook. */
export function decodeText(buffer) {
  const b = new Uint8Array(buffer)
  if (b[0] === 0xff && b[1] === 0xfe) return new TextDecoder('utf-16le').decode(buffer)
  if (b[0] === 0xfe && b[1] === 0xff) return new TextDecoder('utf-16be').decode(buffer)
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(buffer)
  } catch {
    return new TextDecoder('windows-1256').decode(buffer)
  }
}

/** One input at a time: an attached PDF or TXT file (PBI-01) or pasted text (PBI-02).
 *  A TXT file is read here and sent to the server as text, the same way as pasted text. */
export default function Composer({ onSend, busy }) {
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [error, setError] = useState(null)
  const [drag, setDrag] = useState(false)
  const input = useRef(null)

  async function pick(f) {
    if (!f) return
    const txt = !isPdf(f) && isTxt(f)
    if (!isPdf(f) && !txt) {
      setError({ title: 'صيغة الملف غير مدعومة', body: `الملف «${f.name}» مو PDF ولا TXT. احفظه بإحدى الصيغتين وأرفقه مرة ثانية، أو انسخ نصه والصقه هنا.` })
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
        setError({ title: 'تعذّرت قراءة الملف', body: `ما قدرنا نقرأ نص الملف «${f.name}». انسخ نصه والصقه هنا.` })
        return
      }
      if (!content.trim()) {
        setError({ title: 'الملف فاضي', body: `الملف «${f.name}» ما فيه نص. أرفق ملف فيه نص العقد.` })
        return
      }
      if (content.length > MAX_TEXT_CHARS) {
        setError({ title: 'النص طويل', body: 'النص أطول من الحد المسموح.' })
        return
      }
    }
    setError(null)
    setFile({ file: f, name: f.name, size: f.size, format: txt ? 'TXT' : 'PDF', text: content })
  }

  const canSend = !busy && (file || text.trim())

  function submit(e) {
    e.preventDefault()
    if (!canSend) return
    if (!file) onSend({ text })
    else if (file.format === 'TXT') onSend({ text: file.text, fileName: file.name, fileSize: file.size, format: 'TXT' })
    else onSend({ file: file.file })
    setFile(null)
    setText('')
    setError(null)
    if (input.current) input.current.value = ''
  }

  return (
    <div className="composer-wrap">
      {error && (
        <div className="notice notice-risk composer-error" role="alert">
          <Alert />
          <div>
            <div className="notice-title">{error.title}</div>
            <div>{error.body}</div>
          </div>
          <button type="button" className="icon-btn" aria-label="إغلاق الرسالة" onClick={() => setError(null)}>
            <Close />
          </button>
        </div>
      )}
      <form
        className={drag ? 'composer drag' : 'composer'}
        onSubmit={submit}
        onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]) }}
      >
        <input
          ref={input}
          type="file"
          accept=".pdf,application/pdf,.txt,text/plain"
          hidden
          onChange={(e) => pick(e.target.files[0])}
        />
        <button type="button" className="attach" aria-label="إرفاق ملف PDF أو TXT" onClick={() => input.current?.click()} disabled={busy}>
          <Clip />
        </button>
        <div className="composer-main">
          {file && (
            <div className="file-chip">
              <span className="pdf-mini" aria-hidden="true">{file.format}</span>
              <span className="file-chip-name">{file.name}</span>
              <span className="muted-sm">{fileSize(file.size)}</span>
              <button type="button" className="icon-btn" aria-label="إزالة الملف" onClick={() => { setFile(null); if (input.current) input.current.value = '' }}>
                <Close />
              </button>
            </div>
          )}
          <label htmlFor="composer" className="sr-only">نص العقد</label>
          <textarea
            id="composer"
            rows={file ? 1 : 2}
            value={text}
            disabled={!!file || busy}
            placeholder={file ? 'بيتحلل الملف المرفق. أزله إذا تبي تلصق نص بدلًا منه.' : 'الصق نص العقد هنا، أو أرفق ملف PDF أو TXT'}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) submit(e) }}
          />
        </div>
        <button type="submit" className="send" aria-label="إرسال للتحليل" disabled={!canSend}>
          <Send />
        </button>
      </form>
      <p className="composer-hint">يقبل ملفات PDF أو TXT · بيّنة أداة مساعدة ولا تغني عن الاستشارة القانونية</p>
    </div>
  )
}
