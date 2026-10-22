import { fileSize } from '../lib/format.js'

export default function UserMessage({ msg }) {
  return (
    <div className="row-user">
      <div className="bubble-user">
        {msg.kind === 'file' ? (
          <>
            <div className="pdf-icon" aria-hidden="true">{msg.format || 'PDF'}</div>
            <div className="bubble-file">
              <span className="bubble-name">{msg.name}</span>
              <span className="muted-sm">{msg.format === 'TXT' ? 'ملف نصي' : 'ملف PDF'} · {fileSize(msg.size)}</span>
            </div>
          </>
        ) : (
          <div className="bubble-file">
            <span className="muted-sm">نص ملصوق · {msg.length.toLocaleString('ar-SA')} حرف</span>
            <span className="bubble-preview">{msg.preview}</span>
          </div>
        )}
      </div>
    </div>
  )
}
