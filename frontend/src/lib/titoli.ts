// Titoli (passo 9): funzioni pure dell'editor delle concessioni (usato anche dai talenti, passo 10) e dei testi da leggere. Nessuna regola di gioco:
// che cosa un titolo fa ai numeri lo calcola il server. Testate in tests/titoli.test.ts.
import type { Modificatore, RigaMod } from "../api/modificatori.ts";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, TitoloDef, TitoloPosseduto } from "../api/titoli.ts";

/** Una concessione mentre la si scrive. `oggetto` = "a:<id>" (un'abilità) o "s:<id>" (uno status); i numeri sono testo. */
export interface BozzaConc {
  id: number | null; oggetto: string; vincolata: boolean; grado: string; stack: string; valore: string; durata: string;
  /** D90: il numero massimo di consegne per personaggio; vuoto = senza limite */
  limite?: string;
}

const testoNum = (n: number | undefined | null) => (n == null ? "" : String(n).replace(".", ","));

export function bozzaConcDa(c: Concessione): BozzaConc {
  const p = c.parametri ?? {};
  return { id: c.id, oggetto: `${c.oggetto_tipo === "status" ? "s" : "a"}:${c.oggetto_id}`, vincolata: c.vincolata,
           grado: testoNum(p.grado), stack: testoNum(p.stack), valore: testoNum(p.valore), durata: testoNum(p.durata_s),
           limite: testoNum(c.limite_consegne) };
}

export function bozzaConcVuota(): BozzaConc {
  return { id: null, oggetto: "", vincolata: false, grado: "", stack: "", valore: "", durata: "", limite: "" };  // predefinito: non vincolata (D80)
}

/** Il tipo e l'id dell'oggetto scelto; null se non è stato scelto. */
export function oggettoDi(b: BozzaConc): { tipo: "abilita" | "status"; id: number } | null {
  const m = /^([as]):(\d+)$/.exec(b.oggetto);
  return m ? { tipo: m[1] === "a" ? "abilita" : "status", id: Number(m[2]) } : null;
}

function num(s: string): number | null {
  const t = s.trim().replace("−", "-").replace(",", ".");
  if (!t) return null;
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
}

/** Che cosa manca alle concessioni per poterle mandare; "" se sono pronte. */
export function erroreConcessioni(righe: BozzaConc[], cat: Concedibili): string {
  const visti = new Set<string>();
  for (const [i, b] of righe.entries()) {
    const n = `Concessione ${i + 1}`;
    const o = oggettoDi(b);
    if (!o) return `${n}: scegli che cosa concede.`;
    if (visti.has(b.oggetto)) return `${n}: la stessa voce compare due volte. Tienine una sola.`;
    visti.add(b.oggetto);
    if (o.tipo === "abilita") {
      const g = num(b.grado);
      const x = cat.abilita.find((a) => a.id === o.id)?.x ?? 10;
      if (g != null && (!Number.isInteger(g) || g < 1 || g > x)) return `${n}: il grado di partenza è un intero da 1 a ${x}, oppure vuoto (I).`;
      if (Number.isNaN(num(b.valore))) return `${n}: l'intensità è un numero, oppure vuota.`;
    } else {
      const s = num(b.stack), v = num(b.valore), d = num(b.durata);
      if (s != null && (!Number.isInteger(s) || s < 1 || s > 99)) return `${n}: gli stack sono un intero da 1 a 99, oppure vuoti (1).`;
      if (v != null && Number.isNaN(v)) return `${n}: l'intensità è un numero.`;
      if (d != null && b.vincolata) return `${n}: uno status vincolato non ha durata: resta finché si ha ciò che lo concede.`;
      if (d != null && (!Number.isInteger(d) || d < 1)) return `${n}: la durata è un numero intero di secondi, oppure vuota.`;
    }
    const l = num(b.limite ?? "");
    if (l != null && (!Number.isInteger(l) || l < 1 || l > 999)) return `${n}: il limite di consegne è un intero da 1 a 999, oppure vuoto (senza limite).`;
  }
  return "";
}

/** D90: uno status che consegna un'abilità (non vincolata) senza un limite di consegne va segnalato a chi lo scrive:
 *  ogni riapplicazione la consegna di nuovo, e chi la ha già riceve un insight. Solo un avviso, non un errore. */
export function avvisoSenzaLimite(b: BozzaConc, fonteStatus: boolean): string {
  const o = oggettoDi(b);
  if (!fonteStatus || !o || o.tipo !== "abilita" || b.vincolata || (b.limite ?? "").trim()) return "";
  return "Senza un limite di consegne: ogni volta che lo status viene riapplicato a chi non lo ha, l'abilità viene consegnata di nuovo, e chi la ha già riceve un insight.";
}

/** Le concessioni come si mandano al server (le bozze devono essere senza errori). */
export function righeConcDa(righe: BozzaConc[]): RigaConcessione[] {
  return righe.flatMap((b) => {
    const o = oggettoDi(b);
    if (!o) return [];
    const p: Record<string, number> = {};
    const put = (k: string, s: string) => { const v = num(s); if (v != null && !Number.isNaN(v)) p[k] = v; };
    // D112: un'abilità passiva concessa prende l'intensità dalla concessione (`valore`, accanto a `grado`)
    if (o.tipo === "abilita") { put("grado", b.grado); put("valore", b.valore); }
    else { put("stack", b.stack); put("valore", b.valore); if (!b.vincolata) put("durata_s", b.durata); }
    const l = num(b.limite ?? "");  // vuoto = senza limite: il campo non si manda
    return [{ ...(b.id != null ? { id: b.id } : {}), oggetto_id: o.id, vincolata: b.vincolata, parametri: Object.keys(p).length ? p : null,
              ...(l != null && !Number.isNaN(l) ? { limite_consegne: l } : {}) }];
  });
}

/** I bonus che una fonte dà ai numeri: le righe delle passive che concede (D82). */
export function bonusDi(concessioni: Concessione[]): Modificatore[] {
  return concessioni.flatMap((c) => c.modificatori ?? []);
}

/** Lo stesso, da leggere: «Amici dei Draghi: STR +5 · DEX +3». Dice il nome della passiva, com'è nella spiegazione dei numeri. */
export function bonusTesti(concessioni: Concessione[]): string[] {
  return concessioni.filter((c) => (c.modificatori ?? []).length > 0)
    .map((c) => `${c.oggetto ?? "passiva"}: ${c.modificatori.map((m) => m.testo).join(" · ")}${c.vincolata ? "" : " (resta)"}`);
}

/** Il bonus scritto nell'editor di una fonte, come si manda: nessuna riga = nessun bonus. */
export function bonusDa(righe: RigaMod[], nome: string, vincolata: boolean): BonusCorpo[] {
  if (!righe.length) return [];
  return [{ ...(nome.trim() ? { nome: nome.trim() } : {}), vincolata, modificatori: righe }];
}

/** Il dettaglio di un titolo, da leggere passandoci sopra. */
export function dettaglioTitolo(t: TitoloDef | TitoloPosseduto): string {
  const righe = [
    `${t.nome}${"archiviata" in t ? (t.archiviata ? " (archiviato)" : "") : t.archiviato ? " (archiviato)" : ""}`,
    t.descrizione,
    `Rarità: ${t.rarita_nome || "non definita"}${t.unico ? " · unico: un solo possessore" : ""}`,
    bonusDi(t.concessioni).length ? `Ai numeri: ${bonusTesti(t.concessioni).join(" · ")}` : "",
    t.concessioni.length ? `Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}` : "",
    "possessori" in t && t.possessori.length ? `Lo possiede: ${t.possessori.map((p) => p.nome).join(", ")}` : "",
  ];
  return righe.filter(Boolean).join("\n");
}

/** Perché un titolo non si può dare a quel personaggio; "" = si può. */
export function motivoNonDare(t: TitoloDef, charId: number): string {
  if (t.archiviata) return "Archiviato: riportalo nel catalogo prima di darlo.";
  if (t.possessori.some((p) => p.id === charId)) return "Lo possiede già.";
  if (t.unico && t.possessori.length) return `Titolo unico: lo possiede già ${t.possessori[0].nome}.`;
  return "";
}
