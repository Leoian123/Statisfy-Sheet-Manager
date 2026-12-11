/* Le porzioni del calendario (D387; studio del calendario, passo 6): i testi del riepilogo per entità e del
   confronto. Funzioni pure: i conti li fa il server (app/porzioni.py), qui solo come si dicono. */
import type { ContoGenere, EntitaVoce, GenereVoce, MisuraCalendario, Porzione, RigaRiepilogo, VoceCalendario } from "../api/calendario";
import { secondiGiorno } from "./vocabolari.ts";
import { NOMI_GENERE } from "./vistaCalendario.ts";

/** +3, −2, 0 */
export const segno = (n: number): string => (n > 0 ? `+${n}` : n < 0 ? `−${-n}` : "0");

/** «Reputazione verso Valeria», «Possedimenti: La Rocca» */
export function testoMisura(m: Pick<MisuraCalendario, "misura" | "verso">): string {
  const nome = m.verso?.nome ?? "";
  return m.misura === "reputazione" ? `Reputazione${nome ? ` verso ${nome}` : ""}` : `Possedimenti${nome ? `: ${nome}` : ""}`;
}

/** «Missione 3 (▸1 ◂2)»: le voci di un genere; cominciate (▸) e finite (◂) solo se dicono qualcosa (un intervallo);
 *  ciò che non comincia né finisce nella finestra è «in corso». */
export function testoGenere(g: GenereVoce, c: ContoGenere): string {
  if (c.cominciate === c.voci && c.finite === 0) return `${NOMI_GENERE[g]} ${c.voci}`;
  const parti = [c.cominciate ? `▸${c.cominciate}` : "", c.finite ? `◂${c.finite}` : ""].filter(Boolean);
  return `${NOMI_GENERE[g]} ${c.voci} (${parti.length ? parti.join(" ") : "in corso"})`;
}

/** I generi di una riga, nell'ordine dei generi. */
export function generiDi(r: RigaRiepilogo | null): [GenereVoce, ContoGenere][] {
  if (!r) return [];
  return (Object.keys(NOMI_GENERE) as GenereVoce[]).filter((g) => r.generi[g]).map((g) => [g, r.generi[g]!]);
}

export const nomeEntita = (e: EntitaVoce | null): string => (e ? e.nome || `${e.tipo} ${e.id}` : "Nessuno (il mondo)");

/** La finestra detta a parole: «dal … al …» o «gli ultimi 10 giorni e i prossimi 5». */
export function testoFinestra(p: Porzione): string {
  if (p.modo === "sessione") {
    const quale = p.sessione_ultima ? `l'ultima sessione (ora la ${p.sessione})` : `la sessione ${p.sessione}`;
    return p.data_da && p.data_a ? `${quale}: dal ${p.data_da.testo} al ${p.data_a.testo}` : `${quale}, senza ora d'inizio`;
  }
  if (!p.data_da || !p.data_a) return "";
  if (p.modo === "fissa") return `dal ${p.data_da.testo} al ${p.data_a.testo}`;
  const giorni = (s: number) => { const g = Math.round(s / secondiGiorno() * 10) / 10; return `${g} ${g === 1 ? "giorno" : "giorni"}`; };
  const parti = [p.prima_s ? `gli ultimi ${giorni(p.prima_s)}` : "", p.dopo_s ? `i prossimi ${giorni(p.dopo_s)}` : ""].filter(Boolean);
  return parti.length ? `${parti.join(" e ")} (adesso: ${p.data_da.testo} → ${p.data_a.testo})` : "solo l'adesso";
}

/** Un'entità che si può scegliere come filtro: ha un id (chi è nascosto a chi guarda non ce l'ha) e un nome. */
export type EntitaScelta = EntitaVoce & { id: number; nome: string };
export const sceglibili = (xs: EntitaVoce[]): EntitaScelta[] =>
  xs.flatMap((e) => (e.id == null ? [] : [{ ...e, id: e.id, nome: e.nome ?? "" }]));

/** Le entità che compaiono nelle voci (per scegliere il filtro di una porzione), una volta, per nome. */
export function entitaDelleVoci(voci: VoceCalendario[]): EntitaScelta[] {
  const viste = new Map<string, EntitaScelta>();
  for (const v of voci) for (const e of sceglibili(v.entita)) viste.set(`${e.tipo}:${e.id}`, e);
  return [...viste.values()].sort((a, b) => a.nome.localeCompare(b.nome));
}
