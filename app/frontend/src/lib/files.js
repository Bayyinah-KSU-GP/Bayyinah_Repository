export const isPdf = (f) => f.name.toLowerCase().endsWith('.pdf') || f.type === 'application/pdf'
export const isTxt = (f) => f.name.toLowerCase().endsWith('.txt') || f.type === 'text/plain'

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
