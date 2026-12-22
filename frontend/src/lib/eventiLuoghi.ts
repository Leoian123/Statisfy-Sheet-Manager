// Ciò che un evento concede ai luoghi mentre dura (D641): le bozze dell'editor del Master e il corpo che ne nasce.
// Le regole (quali luoghi tocca, quanto vale) le applica il server (`app/eventi_luoghi.py`): qui solo i campi.
import type { EventoAiLuoghi, LuoghiCorpo } from "../api/inneschi";

export type Verso = EventoAiLuoghi["mercato"][number]["verso"];
export type TipoMisura = EventoAiLuoghi["misure"][number]["tipo"];

/** `cosa`: «c:12» una categoria, «o:5» un oggetto, vuota = da scegliere. `percentuale` vuota = la regola del verso. */
export interface BozzaMercato { verso: Verso; cosa: string; percentuale: string }
export interface BozzaMisura { misura: number | null; tipo: TipoMisura; valore: string }

const numero = (s: string): number | null => {
  const t = s.trim().replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
};

export function bozzeDa(ai: EventoAiLuoghi | undefined): { mercato: BozzaMercato[]; misure: BozzaMisura[] } {
  return {
    mercato: (ai?.mercato ?? []).map((m) => ({ verso: m.verso, cosa: m.oggetto ? `o:${m.oggetto.id}` : `c:${m.categoria?.id}`,
      percentuale: m.percentuale != null ? String(m.percentuale) : "" })),
    misure: (ai?.misure ?? []).map((m) => ({ misura: m.misura.id, tipo: m.tipo, valore: String(m.valore) })),
  };
}

/** Che cosa non va nelle bozze, in parole; vuota = si possono salvare. */
export function erroreLuoghi(mercato: BozzaMercato[], misure: BozzaMisura[]): string {
  for (const [i, m] of mercato.entries()) {
    if (!m.cosa) return `Voce ${i + 1}: scegli un oggetto o una categoria.`;
    const p = numero(m.percentuale);
    if (m.percentuale.trim() && (p == null || p <= 0)) return `Voce ${i + 1}: la percentuale è un numero maggiore di zero (o vuota).`;
    if (mercato.findIndex((x) => x.verso === m.verso && x.cosa === m.cosa) !== i) return `Voce ${i + 1}: è scritta due volte.`;
  }
  for (const [i, m] of misure.entries()) {
    if (m.misura == null) return `Misura ${i + 1}: scegli la misura.`;
    if (numero(m.valore) == null) return `Misura ${i + 1}: scrivi di quanto.`;
    if (misure.findIndex((x) => x.misura === m.misura && x.tipo === m.tipo) !== i) return `Misura ${i + 1}: ha già un modificatore di quel tipo.`;
  }
  return "";
}

export function corpoLuoghi(mercato: BozzaMercato[], misure: BozzaMisura[]): LuoghiCorpo {
  return {
    mercato: mercato.map((m) => ({ verso: m.verso, oggetto_id: m.cosa.startsWith("o:") ? Number(m.cosa.slice(2)) : null,
      categoria_id: m.cosa.startsWith("c:") ? Number(m.cosa.slice(2)) : null, percentuale: numero(m.percentuale) })),
    misure: misure.map((m) => ({ misura_id: m.misura as number, tipo: m.tipo, valore: numero(m.valore) as number })),
  };
}

/** «+25%», «−12,5%»: di quanto una riga sposta il prezzo. */
export const testoVale = (vale: number): string => `${vale >= 0 ? "+" : "−"}${Math.abs(vale).toLocaleString("it-IT")}%`;

/** Di chi è l'evento nuovo che un'altra pagina chiede al calendario (`?nuovo=`): «mondo», «luogo:3»… Vuoto se non vale. */
export function chiDaParametro(x: string | null | undefined): string | null {
  return x != null && /^(mondo|(luogo|organizzazione|pg):[1-9]\d*)$/.test(x) ? x : null;
}
