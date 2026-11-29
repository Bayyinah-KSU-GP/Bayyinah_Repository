import { fileSize } from '../lib/format.js'

/** What was sent for analysis: a file (PDF or TXT) or pasted text. */
export default function Submission({ meta }) {
  if (!meta) return null
  return (
    <div className="submission">
      <span className="pdf-icon" aria-hidden="true">{meta.kind === 'file' ? meta.format || 'PDF' : 'TXT'}</span>
      <div className="submission-text">
        {meta.kind === 'file' ? (
          <>
            <strong>{meta.name}</strong>
            <span className="muted-sm">{meta.format === 'TXT' ? 'ملف نصي' : 'ملف PDF'} · {fileSize(meta.size)}</span>
          </>
        ) : (
          <>
            <strong>نص ملصوق</strong>
            <span className="muted-sm">{meta.length.toLocaleString('ar-SA')} حرف</span>
          </>
        )}
      </div>
    </div>
  )
}
