// Il lancio in scontro (D433, D437): il grado scelto da chi ha il frazionamento e la canalizzazione del tempo di
// lancio. Qui c'è solo ciò che serve a scegliere e a mostrare: le regole le verifica il server (app/uso.py,
// app/engine.py).
import type { CombatAbility, Combatant, Waiting } from "../api/scontri";

/** D437: chi ha il frazionamento (una capacità concessa) sceglie il grado a cui lanciare un incantesimo. */
export function puoFrazionare(c: Combatant, a: CombatAbility | null): boolean {
  return !!c.frazionamento && a?.tipo === "incantesimo";
}

/** Il grado di lancio scritto, se vale (intero ≥ 1) e si può scegliere; null = il proprio grado pieno. */
export function gradoScelto(c: Combatant, a: CombatAbility | null, testo: string): number | null {
  if (!puoFrazionare(c, a) || testo.trim() === "") return null;
  const n = Number(testo);
  return Number.isInteger(n) && n >= 1 ? n : null;
}

/** Il titolo di una voce in attesa. D433: un lancio lungo è una canalizzazione con l'effetto alla fine. */
export function titoloAttesa(w: Waiting): string {
  if (w.tipo === "canalizzazione") {
    return w.lancio ? `Sta lanciando (${w.tempo_lancio ?? "?"} turni): l'effetto arriva alla fine, si può interrompere`
      : "Canalizzazione: si può interrompere";
  }
  return w.tipo === "bomba" ? "Esplode quando scade" : "Scatta quando un nemico agisce";
}
