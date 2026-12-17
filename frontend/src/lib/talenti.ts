// Talenti (passo 10): funzioni pure dei testi da leggere. Nessuna regola di gioco: che cosa un talento fa ai numeri lo
// calcola il server, e nessun talento si riconosce dal nome. Testate in tests/talenti.test.ts.
import { segnoPossessore } from "./portatori.ts";
import type { RaritaDef } from "../api/catalogo.ts";
import type { PossessoreTalento, TalentoDef, TalentoPosseduto } from "../api/talenti.ts";
import { bonusDi, bonusTesti } from "./titoli.ts";

/** Il dettaglio di un talento, da leggere passandoci sopra. */
export function dettaglioTalento(t: TalentoDef | TalentoPosseduto): string {
  const archiviato = "archiviata" in t ? t.archiviata : t.archiviato;
  const righe = [
    `${t.nome}${archiviato ? " (archiviato)" : ""}`,
    `Rarità: ${t.rarita_nome || "non definita"}`,
    t.descrizione,
    bonusDi(t.concessioni).length ? `Ai numeri: ${bonusTesti(t.concessioni).join(" · ")}` : "",
    t.concessioni.length ? `Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}` : "",
    "possessori" in t && t.possessori.length ? `Lo possiede: ${possessoriTesto(t)}` : "",
  ];
  return righe.filter(Boolean).join("\n");
}

/** Chi possiede il talento, con la rarità a cui lo possiede quando è diversa da quella della definizione. */
export function possessoriTesto(t: TalentoDef): string {
  return t.possessori.map((p) => `${p.nome}${segnoPossessore(p.tipo)}${p.rarita !== t.rarita ? ` (${p.rarita_nome || "rarità non definita"})` : ""}`).join(", ");
}

/** Perché un talento non si può dare a quel personaggio, PG o PNG (D143); "" = si può. */
export function motivoNonDare(t: TalentoDef, tipo: PossessoreTalento["tipo"], id: number): string {
  if (t.archiviata) return "Archiviato: riportalo nel catalogo prima di darlo.";
  if (t.possessori.some((p) => p.tipo === tipo && p.id === id)) return "Lo possiede già.";
  return "";
}

/** Le rarità a cui un talento si può possedere (D76): da quella della definizione in su; tutte se non ne ha una. */
export function raritaAmmesse(scala: RaritaDef[], minima: string | null): RaritaDef[] {
  const i = minima ? scala.findIndex((r) => r.chiave === minima) : 0;
  return i < 0 ? scala : scala.slice(i);
}

/* D548, D549: ciò che il Master aggiunge a una fonte dalla scheda è in lib/titoli.ts, comune a ogni fonte */
export { NESSUNA_AGGIUNTA, corpoAggiunte, erroreAggiunte, vuote, type Aggiunte } from "./titoli.ts";
