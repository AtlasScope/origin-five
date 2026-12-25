/** Share sheet on a phone, clipboard elsewhere. Returns what to tell the reader. */
export async function share(title: string, text: string, hash: string): Promise<string> {
  const url = location.origin + location.pathname + hash
  if (typeof navigator.share === 'function' && matchMedia('(pointer: coarse)').matches) {
    try { await navigator.share({ title, text, url }); return '' } catch (e) { if ((e as Error).name === 'AbortError') return '' }
  }
  try { await navigator.clipboard.writeText(url); return 'Link copied' } catch { prompt('Copy this link', url); return '' }
}
export function download(name: string, text: string, type = 'text/csv;charset=utf-8') {
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000)
}
