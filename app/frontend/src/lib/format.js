export function plural(n, one, two, many) {
  if (n === 1) return one
  if (n === 2) return two
  return `${n} ${many}`
}

export const clausesText = (n) => plural(n, 'بند واحد', 'بندان', 'بنود')

export function fileSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} ك.ب`
  return `${(bytes / 1024 / 1024).toFixed(1)} م.ب`
}

export function duration(ms) {
  const s = Math.floor(ms / 1000)
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export function formatDate(iso) {
  try {
    const d = new Date(iso)
    if (Number.isNaN(d.getTime())) return ''
    return d.toLocaleString('ar-SA', { dateStyle: 'medium', timeStyle: 'short' })
  } catch {
    return ''
  }
}

// Display only: split unambiguous compact DDMMYYYY dates with explicit calendar markers.
export function formatContractDate(value) {
  if (typeof value !== 'string') return value
  return value.replace(/\u061c|[\u200e\u200f\u202a-\u202e\u2066-\u2069]/gu, '').replace(/(?<![\d٠-٩۰-۹])([0-9٠-٩۰-۹]{2})([0-9٠-٩۰-۹]{2})([0-9٠-٩۰-۹]{4})(?![\d٠-٩۰-۹])\/?(?=\s*(?:هـ?|م)(?:\s|[،,.]|$))/gu, (all, day, month, year) => {
    const num = s => Number(s.replace(/[٠-٩۰-۹]/g, c => String(c.charCodeAt(0) - (c.charCodeAt(0) >= 1776 ? 1776 : 1632))))
    if (num(day) < 1 || num(day) > 31 || num(month) < 1 || num(month) > 12 || num(year) < 1000 || num(year) > 2999) return all
    return `${day}/${month}/${year}`
  }).replace(/([0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{4})\s*\/+\s*(?=(?:هـ?|م)(?:\s|[،,.]|$))/gu, '$1 ')
    .replace(/([0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{4}\s*(?:هـ?|م))\s*\/+\s*(?=[،,.]|$)/gu, '$1')
    .replace(/\/+\s*(?=[0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{4}(?![0-9٠-٩۰-۹]))/gu, '')
    .replace(/([0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{2}\/[0-9٠-٩۰-۹]{4})\s*\/+/gu, '$1')
}
