/* D499: il tiro che mostra la sua matematica, in una riga:
   «d100 68 + Kit da Scasso 2 = 70 → soglia 45: riuscito di 25». Le rettifiche del Master seguono il calcolo di allora.
   Solo funzioni pure: testate in tests/calcoloTiro.test.ts. */
import type { Roll, RollEsito } from "../api/types";

const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");
const op = (x: number) => (x >= 0 ? "+ " : "− ") ;

/** «riuscito di 25», «fallito di 3», «riuscito esatto» (margine 0). */
export function esitoTesto(e: RollEsito): string {
  if (e.margine === 0) return e.riuscito ? "riuscito esatto" : "fallito";
  return `${e.riuscito ? "riuscito" : "fallito"} di ${nf(e.margine)}`;
}

type R = Pick<Roll, "natural" | "mods" | "total" | "soglia" | "rettifiche" | "totale_finale" | "soglia_finale" | "esito">;

/** La riga del calcolo. Senza soglia: «→ decide il Master». */
export function rigaCalcolo(r: R): string {
  let s = `d100 ${r.natural}`;
  for (const m of r.mods) s += ` ${op(m.mod)}${m.name} ${nf(Math.abs(m.mod))}`;
  if (r.mods.length) s += ` = ${nf(r.total)}`;
  const rett = r.rettifiche ?? [];
  for (const x of rett) {
    if (x.mod) s += ` ${op(x.mod)}Master ${nf(Math.abs(x.mod))}`;
  }
  if (rett.some((x) => x.mod)) s += ` = ${nf(r.totale_finale)}`;
  const soglia = r.soglia_finale ?? r.soglia;
  if (soglia == null || !r.esito) return `${s} → decide il Master`;
  const cambiata = r.soglia != null && soglia !== r.soglia ? ` (era ${nf(r.soglia)})` : r.soglia == null ? " (dal Master)" : "";
  return `${s} → soglia ${nf(soglia)}${cambiata}: ${esitoTesto(r.esito)}`;
}
