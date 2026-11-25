// Talenti (passo 10): funzioni pure dei testi da leggere. Nessuna regola di gioco: che cosa un talento fa ai numeri lo
// calcola il server, e nessun talento si riconosce dal nome. Testate in tests/talenti.test.ts.
import type { TalentoDef, TalentoPosseduto } from "../api/talenti.ts";

/** Il dettaglio di un talento, da leggere passandoci sopra. */
export function dettaglioTalento(t: TalentoDef | TalentoPosseduto): string {
  const archiviato = "archiviata" in t ? t.archiviata : t.archiviato;
  const righe = [
    `${t.nome}${archiviato ? " (archiviato)" : ""}`,
    `Rarità: ${t.rarita_nome || "non definita"}`,
    t.descrizione,
    t.modificatori.length ? `Ai numeri: ${t.modificatori.map((m) => m.testo).join(" · ")}` : "",
    t.concessioni.length ? `Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}` : "",
    "possessori" in t && t.possessori.length ? `Lo possiede: ${possessoriTesto(t)}` : "",
  ];
  return righe.filter(Boolean).join("\n");
}

/** Chi possiede il talento, con la rarità a cui lo possiede quando è diversa da quella della definizione. */
export function possessoriTesto(t: TalentoDef): string {
  return t.possessori.map((p) => `${p.nome}${p.tipo === "png" ? " (PNG)" : ""}${p.rarita !== t.rarita ? ` (${p.rarita_nome || "rarità non definita"})` : ""}`).join(", ");
}

/** Perché un talento non si può dare a quel personaggio; "" = si può. */
export function motivoNonDare(t: TalentoDef, charId: number): string {
  if (t.archiviata) return "Archiviato: riportalo nel catalogo prima di darlo.";
  if (t.possessori.some((p) => p.tipo === "pg" && p.id === charId)) return "Lo possiede già.";
  return "";
}
