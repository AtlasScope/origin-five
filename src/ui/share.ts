/** Inside another page there is no address worth passing on, and browsers block printing and saving. Say so and offer the clipboard. */
const framed = window.self !== window.top
const copy = (text: string) => navigator.clipboard.writeText(text).then(() => true, () => false)

/** Share sheet on a phone, clipboard elsewhere. Returns what to tell the reader. */
export async function share(title: string, text: string, hash: string): Promise<string> {
  if (framed) return (await copy(`${title}. ${text}`)) ? 'Copied as text. Links work once the site has its own address.' : 'Links work once the site has its own address.'
  const url = location.origin + location.pathname + hash
  if (typeof navigator.share === 'function' && matchMedia('(pointer: coarse)').matches) {
    try { await navigator.share({ title, text, url }); return '' } catch (e) { if ((e as Error).name === 'AbortError') return '' }
  }
  if (await copy(url)) return 'Link copied'
  prompt('Copy this link', url); return ''
}
export async function download(name: string, text: string, type = 'text/csv;charset=utf-8'): Promise<string> {
  if (framed) return (await copy(text.replace(/^\uFEFF/, ''))) ? 'Copied. Paste it into a spreadsheet.' : 'This view cannot save files. Open the site in its own tab.'
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000)
  return `Saved as ${name}`
}
export function printPage(): string {
  if (framed) return 'This view cannot print. Open the site in its own tab.'
  print(); return ''
}
