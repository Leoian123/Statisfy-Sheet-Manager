/* Ricarica e usi di un'abilità, come si mostrano (D86, D96). Il conto lo fa il server: qui si legge soltanto.
   - La ricarica parte al primo uso fatto con tutti gli usi disponibili; gli altri restano disponibili mentre scorre,
     e alla fine tornano tutti.
   - Quindi un'abilità è ferma solo quando la ricarica scorre **e** gli usi sono finiti. Finché ne restano si usa, e
     la ricarica che resta si mostra lo stesso: tenere un uso fino a ridosso della fine è una scelta di chi gioca. */

/** Ciò che il server dice degli usi di un'abilità che ha una ricarica. Chi non lo porta ha un solo uso. */
export interface UsiRicarica {
  /** quante volte si usa per ricarica (1, salvo un modificatore che lo dichiari) */
  usi_per_ricarica?: number;
  /** quante ne restano adesso: tutte se la ricarica non scorre */
  usi_disponibili?: number;
}

/** L'abilità è ferma per la ricarica? Solo se scorre e non restano usi. Senza il conto del server, una ricarica che
 *  scorre ferma l'abilità (un solo uso). */
export function fermaPerRicarica(a: UsiRicarica, scorre: boolean): boolean {
  return scorre && (a.usi_disponibili ?? 0) <= 0;
}

/** Gli usi che restano mentre la ricarica scorre; 0 se non scorre o se è ferma. Serve a dire «si può ancora usare». */
export function usiInRicarica(a: UsiRicarica, scorre: boolean): number {
  return scorre ? Math.max(0, a.usi_disponibili ?? 0) : 0;
}

/** «2 usi», «1 uso». */
export const quantiUsi = (n: number): string => `${n} ${n === 1 ? "uso" : "usi"}`;

/** La riga che spiega gli usi di un'abilità con più di un uso per ricarica; "" per le altre. */
export function testoUsi(a: UsiRicarica, scorre: boolean): string {
  const per = a.usi_per_ricarica ?? 1;
  if (per <= 1) return "";
  if (!scorre) return `Usi per ricarica: ${per}. La ricarica parte dal primo uso; gli altri restano disponibili mentre scorre.`;
  const restano = usiInRicarica(a, scorre);
  return restano > 0 ? `${restano === 1 ? "Resta" : "Restano"} ${quantiUsi(restano)} di ${per} mentre la ricarica scorre.` : `Usi finiti (${per} di ${per}): tornano tutti a fine ricarica.`;
}
