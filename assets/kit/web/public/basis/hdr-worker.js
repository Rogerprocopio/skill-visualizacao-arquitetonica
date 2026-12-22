/* Transcodifica KTX2 HDR 6x6 (Basis Universal) para o formato nativo da GPU, fora da thread principal. */
importScripts('basis_transcoder.js')
let pronto = BASIS({ locateFile: (f) => f }).then((M) => { M.initializeBasis(); return M })
self.onmessage = async (e) => {
  const { id, url, fmt } = e.data
  try {
    const M = await pronto, r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status)
    const f = new M.KTX2File(new Uint8Array(await r.arrayBuffer()))
    if (!f.isValid() || !f.startTranscoding()) throw new Error('ktx2 invalido: ' + url)
    const niveis = []
    for (let i = 0; i < f.getLevels(); i++) { const n = f.getImageLevelInfo(i, 0, 0), d = new Uint8Array(f.getImageTranscodedSizeInBytes(i, 0, 0, fmt)); if (!f.transcodeImage(d, i, 0, 0, fmt, 0, -1, -1)) throw new Error('falha ao transcodificar ' + url); niveis.push({ data: d, width: n.origWidth, height: n.origHeight }) }
    const w = f.getWidth(), h = f.getHeight(); f.close(); f.delete(); self.postMessage({ id, w, h, niveis }, niveis.map((n) => n.data.buffer))
  } catch (err) { self.postMessage({ id, erro: String(err && err.message || err) }) }
}
