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
