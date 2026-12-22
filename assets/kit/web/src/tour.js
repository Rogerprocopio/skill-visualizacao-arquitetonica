/** Paradas do tour guiado. Vem prontas de projeto/apresentacao.json (modelo/exportar.py calcula os trajetos): p = [inicio, fim] da camera, a = [inicio, fim] do alvo, h = horario, voz = fala. */
export function PARADAS(cena, retrato) {
  const c = cena.casa, y0 = cena.horizonte.rua ? cena.horizonte.rua[0] - cena.horizonte.rua[1] - 1.2 : -1e9
  const longe = (p, a) => { if (!retrato) return p; const q = p.map((v, i) => a[i] + (v - a[i]) * 1.45); if (p[1] > y0 && q[1] < y0) { q[1] = y0; q[2] = Math.max(q[2], c[2] + 2.2) } return q }   // celular em pe: afasta, sem entrar nas casas do outro lado da rua
  return cena.tour.map((q) => q.fora ? { ...q, p: q.p.map((p) => longe(p, q.a[0])) } : { ...q, int: !!q.int })
}
