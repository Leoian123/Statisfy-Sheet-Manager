// «Guarda come…» del Master (D354 passo 5): un solo PG scelto nella barra, che vale per ogni pagina che lo sa fare
// (scontro e gesto, legami, missioni, regni). Resta finché il Master non lo toglie (anche ricaricando la pagina, nella
// stessa scheda del browser). Per il giocatore non vale: guarda sempre con i suoi PG.
import { useSyncExternalStore } from "react";

const KEY = "statisfy-guarda-come";
const ascoltatori = new Set<() => void>();

function leggi(): number | null {
  try {
    const v = Number(sessionStorage.getItem(KEY));
    return Number.isFinite(v) && v > 0 ? v : null;
  } catch {
    return null;
  }
}

let attuale = leggi();

export function impostaGuardaCome(id: number | null): void {
  attuale = id;
  try {
    if (id == null) sessionStorage.removeItem(KEY);
    else sessionStorage.setItem(KEY, String(id));
  } catch { /* resta in memoria */ }
  ascoltatori.forEach((f) => f());
}

function iscrivi(f: () => void) {
  ascoltatori.add(f);
  return () => { ascoltatori.delete(f); };
}

/** L'id del PG con cui il Master guarda, o null (vede tutto). `attivo` = false per il giocatore: sempre null. */
export function useGuardaCome(attivo = true): number | null {
  const v = useSyncExternalStore(iscrivi, () => attuale, () => null);
  return attivo ? v : null;
}
