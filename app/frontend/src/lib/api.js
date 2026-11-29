// Calls to the Bayyinah backend. In development Vite forwards these paths to port 8000 (vite.config.js).
const BASE = import.meta.env.VITE_API_URL || ''

export const MAX_UPLOAD_MB = 20 // same limit as the backend
export const MAX_TEXT_CHARS = 200_000 // same limit as the backend (pasted text and TXT files)

const NETWORK_ERROR = {
  code: 'network',
  message: 'تعذّر الاتصال بخادم بيّنة. تأكد أن الخادم يعمل، ثم حاول مرة ثانية.',
}

/** Sends exactly one of {file, text} (a TXT file arrives here as text). Returns the contract or throws {code, message}. */
export async function analyze({ file, text }) {
  const body = new FormData()
  if (file) body.append('file', file)
  else body.append('text', text)

  let res
  try {
    res = await fetch(`${BASE}/analyze`, { method: 'POST', body })
  } catch {
    throw NETWORK_ERROR
  }
  let data
  try {
    data = await res.json()
  } catch {
    throw res.status >= 500 ? NETWORK_ERROR : { code: 'bad_response', message: 'وصل رد غير متوقع من الخادم.' }
  }
  if (!data.ok) throw data.error || { code: 'server_error', message: 'حدث خطأ غير متوقع أثناء تحليل العقد.' }
  return data.contract
}

/** Backend status, or null when the backend cannot be reached. */
export async function health() {
  try {
    const res = await fetch(`${BASE}/health`)
    return res.ok ? await res.json() : null
  } catch {
    return null
  }
}

/** Returns an annotated PDF blob; original file is kept only in browser memory. */
export async function highlightPdf(file, clause, page) {
  const body = new FormData()
  body.append('file', file)
  body.append('clause', clause)
  body.append('page', String(page || 0))
  const response = await fetch(`${BASE}/pdf/highlight`, { method: 'POST', body })
  if (!response.ok) {
    if (response.status === 404) throw new Error('خادم التحليل لا يدعم مسار تظليل PDF في النسخة المشغّلة. أعد تشغيل Backend من هذه النسخة.')
    throw new Error('تعذّر تجهيز عرض PDF.')
  }
  return { blob: await response.blob(), highlighted: response.headers.get('X-Bayyinah-Highlighted') === 'true', page: Number(response.headers.get('X-Bayyinah-Page') || 1) }
}
