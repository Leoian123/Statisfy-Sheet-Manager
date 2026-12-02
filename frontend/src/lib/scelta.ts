// Scelta con ricerca (studio sull'inserimento, piano A): funzioni pure del componente `SceltaRicerca`. Filtrano le
// opzioni per nome e altri nomi, nell'ordine dei gruppi, e dicono quando proporre «+ Crea "<testo>"». Nessuna regola
// di gioco: che cosa si può creare al volo lo decide chi usa il componente, e la voce la crea il server.
// Testate in tests/scelta.test.ts.
import { norm } from "./abilita.ts";

/** Un'opzione del menu: `value` è la chiave che il chiamante usa già (un id, «a:12», «npc:3»…). */
export interface Opzione {
  value: string; nome: string;
  /** il gruppo (optgroup): le opzioni restano nell'ordine dei gruppi come arrivano */
  gruppo?: string;
  alias?: string[];
  /** testo al passaggio del mouse */
  dettaglio?: string;
}

/** Le opzioni che corrispondono al testo, al più `max`. Senza testo: tutte, nell'ordine dato. Con il testo: per
 *  gruppo (nell'ordine in cui i gruppi compaiono), poi prima chi si chiama così, poi chi comincia così, poi il resto. */
export function filtraOpzioni(opzioni: Opzione[], testo: string, max = 200): Opzione[] {
  const t = norm(testo);
  if (!t) return opzioni.slice(0, max);
  const gruppi = new Map<string, number>();
  for (const o of opzioni) if (!gruppi.has(o.gruppo ?? "")) gruppi.set(o.gruppo ?? "", gruppi.size);
  const rango = (o: Opzione): number => {
    const testi = [o.nome, ...(o.alias ?? [])].map(norm);
    if (testi.some((x) => x === t)) return 0;
    if (testi.some((x) => x.startsWith(t))) return 1;
    if (testi.some((x) => x.includes(t))) return 2;
    return -1;
  };
  return opzioni
    .map((o, i) => ({ o, i, r: rango(o), g: gruppi.get(o.gruppo ?? "") ?? 0 }))
    .filter((x) => x.r >= 0)
    .sort((a, b) => a.g - b.g || a.r - b.r || a.i - b.i)
    .slice(0, max)
    .map((x) => x.o);
}

/** L'opzione che si chiama esattamente così (nome o altro nome, maiuscole e accenti a parte). `gruppo` restringe. */
export function opzioneEsatta(opzioni: Opzione[], testo: string, gruppo?: string): Opzione | undefined {
  const t = norm(testo);
  if (!t) return undefined;
  return opzioni.find((o) => (gruppo == null || o.gruppo === gruppo) && [o.nome, ...(o.alias ?? [])].some((x) => norm(x) === t));
}

/** Il nome da proporre per «+ Crea»: il testo ripulito, se non è vuoto e nessuna opzione (del `gruppo`, se indicato)
 *  si chiama già così; altrimenti null. Il server ricontrolla: un nome già usato è rifiutato. */
export function nomeDaCreare(opzioni: Opzione[], testo: string, gruppo?: string, maxLen = 120): string | null {
  const t = testo.replace(/\s+/g, " ").trim();
  if (!t || t.length > maxLen) return null;
  return opzioneEsatta(opzioni, t, gruppo) ? null : t;
}

/** Il passo della freccia nel menu: da -1 (nessuna evidenziata) giro fra 0 e n-1. */
export function passo(attuale: number, n: number, verso: 1 | -1): number {
  if (n <= 0) return -1;
  if (attuale < 0) return verso === 1 ? 0 : n - 1;
  return (attuale + verso + n) % n;
}
