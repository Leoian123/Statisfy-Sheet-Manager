// I famigli (D344–D350): testi e controlli dei dati che manda il server. I numeri (statistiche al livello, risorse,
// controllo) li calcola solo il server; qui l'anteprima del bestiario ripete la stessa formula di D345 per mostrarla.
import type { AbilitaEsemplare, Esemplare, Famigli } from "../api/types";

const n = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");

/** D345: il valore di una statistica della specie al livello `livello` (mai sotto zero). */
export function valoreAlLivello(base: number, crescita: number, moltiplicatore: number, livello: number, riferimento: number): number {
  return Math.max(0, base + crescita * moltiplicatore * (livello - riferimento));
}

/** D350: quanti pet si possono ancora legare senza andare oltre il controllo (mai sotto zero). */
export function posti(f: Pick<Famigli, "controllo" | "legati">): number {
  return Math.max(0, Math.floor(f.controllo) - f.legati);
}

/** Il testo del controllo, sulla riga in cima alla tab: «2 / 1 · oltre il limite». */
export function testoControllo(f: Pick<Famigli, "controllo" | "legati">): string {
  return `${f.legati} / ${n(f.controllo)}${f.legati > f.controllo ? " · oltre il limite" : ""}`;
}

/** La riga compatta delle statistiche: «VIT 30 · STR 12» (il resto nel tooltip). */
export function rigaStatistiche(e: Pick<Esemplare, "statistiche">): string {
  return e.statistiche.map((s) => `${s.codice} ${n(s.valore)}`).join(" · ");
}

const abTesto = (a: AbilitaEsemplare) => `${a.nome} (${a.tipo}, grado ${a.grado}${a.da === "sua" ? `, ${n(a.pct)}%` : ""})`;

/** Il tooltip di un esemplare: specie, livello, descrizione, statistiche con la crescita, risorse, abilità della specie
 *  e sue. */
export function tipEsemplare(e: Esemplare): string {
  const sp = e.specie;
  return [
    `${e.nome} — ${sp.nome}${sp.rarita_nome ? ` (${sp.rarita_nome})` : ""}${sp.abbozzo ? " · specie abbozzo" : ""}`,
    `Livello ${e.livello} · esperienza ${n(e.exp_pct)}%${sp.cavalcabile ? " · cavalcabile" : ""}${e.viva ? "" : " · morto"}`,
    e.descrizione,
    e.statistiche.length
      ? `Statistiche: ${e.statistiche.map((s) => `${s.nome} ${n(s.valore)} (base ${n(s.base)} al livello ${sp.livello_riferimento}, +${n(s.crescita)}/livello)`).join("; ")}`
      : "La specie non ha ancora statistiche: valgono i numeri della scala del suo livello",
    e.risorse.length ? `Risorse: ${e.risorse.map((r) => `${r.nome} ${r.valore == null ? "—" : n(r.valore)}/${r.massimo == null ? "—" : n(r.massimo)}`).join("; ")}` : "",
    abilitaDa(e, "specie").length ? `Dalla specie: ${abilitaDa(e, "specie").map(abTesto).join("; ")}` : "",
    abilitaDa(e, "concessa").length ? `Concesse: ${abilitaDa(e, "concessa").map((a) => `${abTesto(a)} (da ${a.fonte})`).join("; ")}` : "",
    abilitaDa(e, "sua").length ? `Sue: ${abilitaDa(e, "sua").map(abTesto).join("; ")}` : "",
    e.maledizioni?.length ? `Maledizioni: ${e.maledizioni.map((m) => m.nome).join("; ")}` : "",
  ].filter(Boolean).join("\n");
}

export function abilitaDa(e: Pick<Esemplare, "abilita">, da: AbilitaEsemplare["da"]): AbilitaEsemplare[] {
  return e.abilita.filter((a) => a.da === da);
}

/** D366: il nome che il giocatore dà al suo pet, come si manda al server: senza spazi in testa e in coda, al più 80
 *  caratteri; vuoto = null (torna il nome della specie). */
export function nomePet(scritto: string): string | null {
  return scritto.trim().slice(0, 80) || null;
}

/** Una riga di statistica della specie nel bestiario, come la scrive il Master. */
export interface BozzaStatSpecie { statistica_id: number | null; base: string; crescita: string }

const num = (s: string) => (s.trim() === "" ? NaN : Number(s.replace(",", ".")));

/** Il primo errore delle righe di statistica della specie; "" se vanno bene. */
export function erroreStatSpecie(righe: BozzaStatSpecie[]): string {
  const viste = new Set<number>();
  for (const r of righe) {
    if (r.statistica_id == null) return "Scegli la statistica di ogni riga.";
    if (viste.has(r.statistica_id)) return "Una statistica compare due volte.";
    viste.add(r.statistica_id);
    const b = num(r.base), c = r.crescita.trim() === "" ? 0 : num(r.crescita);
    if (!Number.isFinite(b) || b < 0) return "Il valore di base è un numero da 0 in su.";
    if (!Number.isFinite(c)) return "La crescita per livello è un numero (anche negativo).";
  }
  return "";
}

/** Le righe da mandare al server (dopo `erroreStatSpecie`). */
export function righeStatSpecie(righe: BozzaStatSpecie[]): { statistica_id: number; base: number; crescita: number }[] {
  return righe.map((r) => ({ statistica_id: r.statistica_id as number, base: num(r.base), crescita: r.crescita.trim() === "" ? 0 : num(r.crescita) }));
}
