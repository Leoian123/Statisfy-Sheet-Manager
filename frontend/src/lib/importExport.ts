// D355: testi dell'anteprima dell'import (prova a secco) e nome del file dell'export. Il rapporto lo calcola il server;
// qui solo l'ordine delle righe, i contatori e i tooltip.
import type { Esito, Mancante, Rapporto, RigaVoce } from "../api/catalogoJson";

const TIPI: Record<string, string> = {
  statistica: "Statistica", risorsa: "Risorsa", contesto: "Contesto", sfera: "Sfera", dio: "Dio", dominio: "Dominio",
  abilita: "Abilità", status: "Status", talento: "Talento", classe: "Classe", razza: "Razza", titolo: "Titolo",
  creatura: "Specie", categoria_skill: "Categoria skill", categoria_oggetto: "Categoria oggetti", oggetto: "Oggetto",
  regno: "Organizzazione", forma_governo: "Forma di governo", tipo_possedimento: "Tipo di possedimento",
  tipo_relazione: "Tipo di relazione", legge_successione: "Legge di successione", misura: "Misura", piano: "Piano",
  tipo_organizzazione: "Tipo di organizzazione", scala_reputazione: "Scala di reputazione",
  tipo_legame: "Tipo di legame",
};

/** Il nome mostrato di un tipo di voce, con il sottotipo delle abilità: «Abilità (attiva)». */
export function nomeTipo(tipo: string | null | undefined, sottotipo?: string): string {
  const t = tipo ? TIPI[tipo] ?? tipo : "?";
  return sottotipo ? `${t} (${sottotipo})` : t;
}

export const ESITI: Record<Esito, string> = {
  errore: "Errore", crea: "Nuova", aggiorna: "Cambia", salta: "Saltata", invariata: "Uguale",
};
const ORDINE: Esito[] = ["errore", "crea", "aggiorna", "salta", "invariata"];

/** I contatori in cima all'anteprima, solo quelli diversi da zero (gli errori sempre). */
export function contatori(r: Rapporto): { chiave: string; testo: string; n: number; grave?: boolean }[] {
  const c = r.contatori;
  const out = [
    { chiave: "crea", testo: "nuove", n: c.crea },
    { chiave: "aggiorna", testo: "cambiano", n: c.aggiorna },
    { chiave: "invariata", testo: "uguali", n: c.invariata },
    { chiave: "salta", testo: "saltate", n: c.salta },
    { chiave: "abbozzi", testo: "abbozzi", n: c.abbozzi },
    { chiave: "non_trovate", testo: "non trovate", n: c.non_trovate },
    { chiave: "regole", testo: "regole cambiate", n: c.regole },
    { chiave: "combinazioni", testo: "combinazioni nuove", n: c.combinazioni },
    { chiave: "solo_nel_db", testo: "solo nel DB", n: c.solo_nel_db ?? 0 },
  ].filter((x) => x.n > 0);
  return [...out, { chiave: "errori", testo: c.errori === 1 ? "errore" : "errori", n: c.errori, grave: c.errori > 0 }];
}

export interface RigaAnteprima { chiave: string; esito: Esito | "abbozzo" | "solo"; etichetta: string; testo: string; tip: string }

/** B5: come si chiama nell'anteprima una sezione del file che viaggia per chiave. */
const SEZIONI: Record<string, string> = { rarita: "Rarità", derivate: "Derivata", tabelle: "Tabella di nomi" };

const nomeVoce = (v: { tipo: string | null; sottotipo?: string; nome: string | null }) => `${nomeTipo(v.tipo, v.sottotipo)} · ${v.nome ?? "?"}`;

/** Le righe dell'elenco: prima gli errori, poi le voci nuove, quelle che cambiano, gli abbozzi; le uguali solo se
 *  richieste (`tutte`). Il dettaglio (campi cambiati, errori, chi rimanda all'abbozzo) va nel tooltip. */
export function righe(r: Rapporto, tutte = false): RigaAnteprima[] {
  const voci = r.voci
    .map((v, i) => ({ v, i }))
    .filter(({ v }) => tutte || v.esito !== "invariata")
    .sort((a, b) => ORDINE.indexOf(a.v.esito) - ORDINE.indexOf(b.v.esito) || a.i - b.i);
  const out: RigaAnteprima[] = voci.map(({ v, i }) => ({
    chiave: `v${i}`, esito: v.esito, etichetta: ESITI[v.esito], testo: nomeVoce(v), tip: tipVoce(v),
  }));
  const abb = r.abbozzi.map((a, i) => ({
    chiave: `a${i}`, esito: "abbozzo" as const, etichetta: "Abbozzo", testo: nomeVoce(a), tip: tipMancante(a, true),
  }));
  const non = r.non_trovate.map((a, i) => ({
    chiave: `n${i}`, esito: "errore" as const, etichetta: "Non trovata", testo: nomeVoce(a), tip: tipMancante(a, false),
  }));
  const solo = Object.entries(r.solo_nel_db ?? {}).flatMap(([sez, xs]) => xs.map((x, i) => ({
    chiave: `s-${sez}-${i}`, esito: "solo" as const, etichetta: "Solo nel DB",
    testo: `${SEZIONI[sez] ?? sez} · ${x.nome || x.chiave}`,
    tip: "Nel file non c'è: l'import non la toglie. Se non serve più, toglila a mano.",
  })));
  const err = out.filter((x) => x.esito === "errore");
  return [...err, ...non, ...out.filter((x) => x.esito !== "errore"), ...abb, ...solo];
}

export function tipVoce(v: RigaVoce): string {
  if (v.errori.length) return v.errori.join("\n");
  if (v.esito === "aggiorna") return `Cambia: ${v.cambia.join(", ")}`;
  if (v.esito === "crea") return "Nasce dal file.";
  if (v.esito === "salta") return "C'è già: non si tocca (modo «salta»).";
  return "Uguale a quella che c'è.";
}

function tipMancante(a: Mancante, abbozzo: boolean): string {
  return abbozzo
    ? `Non c'è: nasce abbozzo con il solo nome, da completare nel catalogo.\nLa indica: ${a.da}`
    : `Non c'è e non può nascere come abbozzo.\nLa indica: ${a.da}`;
}

/** Il testo del pulsante che applica: dice che cosa succede. */
export function testoApplica(r: Rapporto): string {
  const c = r.contatori;
  const n = c.crea + c.aggiorna + c.abbozzi + c.regole + c.combinazioni;
  return n ? `Applica (${n} ${n === 1 ? "modifica" : "modifiche"})` : "Niente da applicare";
}

/** Il nome del file dell'export: catalogo-AAAA-MM-GG.json. */
export function nomeFile(oggi: Date = new Date()): string {
  const p = (x: number) => String(x).padStart(2, "0");
  return `catalogo-${oggi.getFullYear()}-${p(oggi.getMonth() + 1)}-${p(oggi.getDate())}.json`;
}
