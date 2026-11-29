import { kind } from './categories.js'

/** Findings the analysis attaches to clauses: Map<unit_id, [{id, name, kind, cls, quotes, needsReview, cat, catName}]>
 *  A risk points to its clauses with the same ids as the units (risk.clauses). */
export function findingsByUnit(analysis = []) {
  const map = new Map()
  for (const a of analysis) {
    if (a.status !== 'ok') continue
    for (const r of a.risks || []) {
      if (!r.found) continue
      for (const id of r.clauses || []) {
        const key = String(id)
        map.set(key, [
          ...(map.get(key) || []),
          { id: r.risk_id, name: r.name, kind: r.kind, cls: kind(r.kind).cls, quotes: r.quotes || [], needsReview: !!r.needs_review, cat: a.category, catName: a.name },
        ])
      }
    }
  }
  for (const list of map.values()) list.sort((a, b) => kind(a.kind).rank - kind(b.kind).rank)
  return map
}

/** Risks and alerts found anywhere in the contract, most severe first. */
export function topRisks(analysis = []) {
  return analysis
    .filter((a) => a.status === 'ok')
    .flatMap((a) => (a.risks || []).filter((r) => r.found).map((r) => ({ ...r, cat: a.category, catName: a.name })))
    .sort((a, b) => kind(a.kind).rank - kind(b.kind).rank)
}

/** Position of a supporting quote inside the clause text (tolerant to different spaces), or null. */
export function locate(text, quote) {
  const q = String(quote || '').trim()
  if (q.length < 4) return null
  try {
    const m = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+')).exec(text)
    return m ? { start: m.index, end: m.index + m[0].length } : null
  } catch {
    return null
  }
}

const RANK = { risk: 0, alert: 1, check: 2 }

/** Splits a clause into plain and highlighted segments: [{text, cls|null}]. Overlaps are merged, the more severe class wins. */
export function segments(text, finds) {
  const marks = []
  for (const f of finds) for (const q of f.quotes) {
    const p = locate(text, q)
    if (p) marks.push({ ...p, cls: f.cls })
  }
  marks.sort((a, b) => a.start - b.start || b.end - a.end)
  const merged = []
  for (const m of marks) {
    const last = merged[merged.length - 1]
    if (last && m.start < last.end) {
      last.end = Math.max(last.end, m.end)
      if (RANK[m.cls] < RANK[last.cls]) last.cls = m.cls
    } else merged.push({ ...m })
  }
  const out = []
  let at = 0
  for (const m of merged) {
    if (m.start > at) out.push({ text: text.slice(at, m.start), cls: null })
    out.push({ text: text.slice(m.start, m.end), cls: m.cls })
    at = m.end
  }
  if (at < text.length) out.push({ text: text.slice(at), cls: null })
  return out
}
