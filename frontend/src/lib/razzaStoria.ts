/* D554: la storia della razza di un personaggio (`razza_storia` della scheda, dal più recente), con i nomi di allora. */
export interface CambioRazza { prima: string; dopo: string; sessione: number | null }

/** «Umano → Elfo · sessione 3»; vuoto = senza razza */
export function cambioRazzaTesto(e: CambioRazza): string {
  return `${e.prima || "nessuna"} → ${e.dopo || "nessuna"}${e.sessione != null ? ` · sessione ${e.sessione}` : ""}`;
}
