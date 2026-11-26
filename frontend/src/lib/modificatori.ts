// Modificatori: funzioni pure dell'editor (la riga in scrittura, che cosa le manca, che cosa si manda) e della
// spiegazione di un calcolo. Nessuna regola di gioco qui: l'ordine imposta → somma → aumenta lo applica il server.
// D112: le righe stanno solo sulle abilità passive, e l'editor è lo stesso per tutte: nessuna regola dipende da chi
// concede l'abilità (un titolo, uno status, una specializzazione). Testate in tests/modificatori.test.ts e d112.test.ts.
import type { BersaglioMod, Modificatore, RigaMod, Spiegazione, TipoMod, VocabolarioMod, VoceSpiegazione } from "../api/modificatori.ts";

/** Una riga mentre la si scrive: il valore è testo (si scrive «−10» o «0,5»). */
export interface Bozza {
  id: number | null; bersaglio_tipo: BersaglioMod;
  statistica_id: number | null; risorsa_id: number | null; derivata: string; parametro: string; abilita_id: number | null;
  /** solo per `intensita_status` (D112): lo status di cui cambia l'intensità */
  status_id: number | null;
  tipo: TipoMod; valore: string;
  /** il valore non è scritto: è l'intensità della fonte che concede l'abilità (lo status applicato, o il valore
   *  scritto nella concessione di un titolo) */
  istanza: boolean;
}

const dec = (n: number) => n.toLocaleString("it-IT", { maximumFractionDigits: 4, useGrouping: false }).replace("-", "−");
/** Numero scritto all'italiana, anche con il meno tipografico; null se vuoto, NaN se non è un numero. */
export function numero(s: string): number | null {
  const t = s.trim().replace("−", "-").replace(",", ".").replace(/^\+/, "");
  if (!t) return null;
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
}

export function bozzaDa(m: Modificatore | RigaMod): Bozza {
  return {
    id: m.id ?? null, bersaglio_tipo: m.bersaglio_tipo, statistica_id: m.statistica_id ?? null, risorsa_id: m.risorsa_id ?? null,
    derivata: m.derivata ?? "", parametro: m.parametro ?? "", abilita_id: m.abilita_id ?? null, status_id: m.status_id ?? null, tipo: m.tipo,
    valore: m.valore == null ? "" : dec(m.valore).replace("−", "-"), istanza: m.valore == null,
  };
}

/** Una riga nuova: la prima statistica del catalogo, in percentuale. Uguale per ogni abilità (D112). */
export function bozzaVuota(voc: VocabolarioMod | null): Bozza {
  return { id: null, bersaglio_tipo: "statistica", statistica_id: voc?.statistiche.find((s) => !s.archiviata)?.id ?? null,
           risorsa_id: null, derivata: "", parametro: "", abilita_id: null, status_id: null, tipo: "aumenta", valore: "", istanza: false };
}

/** I bersagli che indicano un'abilità: la potenza (un miracolo, o tutti) e gli usi per ricarica. */
const CON_ABILITA: BersaglioMod[] = ["potenza", "usi_ricarica"];
/** I bersagli che partono da un bonus fisso e non da una percentuale: sono numeri di usi o di punti. */
const DA_SOMMA: BersaglioMod[] = ["usi_ricarica", "costo"];

/** Cambiando il tipo di bersaglio si svuotano i riferimenti degli altri: una riga ha un solo bersaglio. Il costo
 *  dell'azione parte senza risorsa: vale per ogni costo (D112). */
export function conBersaglio(b: Bozza, tipo: BersaglioMod, voc: VocabolarioMod | null): Bozza {
  const stesso = b.bersaglio_tipo === tipo;
  return { ...b, bersaglio_tipo: tipo,
           statistica_id: tipo === "statistica" ? b.statistica_id ?? voc?.statistiche.find((s) => !s.archiviata)?.id ?? null : null,
           risorsa_id: tipo === "risorsa_max" ? (stesso ? b.risorsa_id : null) ?? voc?.risorse.find((r) => !r.archiviata)?.id ?? null
             : tipo === "costo" && stesso ? b.risorsa_id : null,
           derivata: tipo === "derivata" ? b.derivata || voc?.derivate[0]?.chiave || "" : "", parametro: tipo === "derivata" ? b.parametro : "",
           abilita_id: CON_ABILITA.includes(tipo) && stesso ? b.abilita_id : null,
           status_id: tipo === "intensita_status" && stesso ? b.status_id : null,
           // usi e costo sono numeri: si parte da «somma», non da una percentuale
           tipo: DA_SOMMA.includes(tipo) && !stesso ? "somma" : b.tipo };
}

/** I parametri che la formula di quella derivata dichiara. */
export function parametriDi(voc: VocabolarioMod | null, derivata: string): { nome: string; predefinito: number }[] {
  return voc?.derivate.find((d) => d.chiave === derivata)?.parametri ?? [];
}

/** Che cosa manca alle righe per poterle mandare; "" se sono pronte. Nessuna regola su chi concede l'abilità: ciò
 *  che una riga può cambiare è uguale per tutte (D112). */
export function erroreBozze(righe: Bozza[]): string {
  const viste = new Set<string>();
  for (const [i, b] of righe.entries()) {
    const n = `Modificatore ${i + 1}`;
    if (b.bersaglio_tipo === "statistica" && b.statistica_id == null) return `${n}: scegli la statistica.`;
    if (b.bersaglio_tipo === "risorsa_max" && b.risorsa_id == null) return `${n}: scegli la risorsa.`;
    if (b.bersaglio_tipo === "derivata" && !b.derivata) return `${n}: scegli il valore derivato.`;
    if (b.bersaglio_tipo === "usi_ricarica" && b.abilita_id == null) return `${n}: scegli l'abilità.`;
    if (b.bersaglio_tipo === "intensita_status" && b.status_id == null) return `${n}: scegli lo status.`;
    if (!b.istanza) {
      const v = numero(b.valore);
      if (v == null) return `${n}: scrivi il valore.`;
      if (Number.isNaN(v)) return `${n}: il valore è un numero.`;
      if (b.tipo === "imposta" && b.parametro === "divisore" && v === 0) return `${n}: un divisore non può essere 0.`;
      if (b.tipo === "imposta" && b.bersaglio_tipo === "usi_ricarica" && v < 1) return `${n}: gli usi per ricarica sono almeno 1.`;
    }
    const chiave = [b.bersaglio_tipo, b.statistica_id, b.risorsa_id, b.derivata, b.parametro, b.abilita_id, b.status_id, b.tipo].join("|");
    if (viste.has(chiave)) return `${n}: è uguale a un altro per bersaglio e tipo. Tienine uno solo.`;
    viste.add(chiave);
  }
  return "";
}

/** Le righe come si mandano al server: un solo bersaglio per riga, il valore come numero (null = dalla fonte). */
export function righeDa(righe: Bozza[]): RigaMod[] {
  return righe.map((b) => ({
    ...(b.id != null ? { id: b.id } : {}), bersaglio_tipo: b.bersaglio_tipo,
    ...(b.bersaglio_tipo === "statistica" ? { statistica_id: b.statistica_id } : {}),
    ...(b.bersaglio_tipo === "risorsa_max" || b.bersaglio_tipo === "costo" ? { risorsa_id: b.risorsa_id } : {}),
    ...(b.bersaglio_tipo === "derivata" ? { derivata: b.derivata, parametro: b.parametro || null } : {}),
    ...(CON_ABILITA.includes(b.bersaglio_tipo) ? { abilita_id: b.abilita_id } : {}),
    ...(b.bersaglio_tipo === "intensita_status" ? { status_id: b.status_id } : {}),
    tipo: b.tipo, valore: b.istanza ? null : numero(b.valore),
  }));
}

/** Che cosa cambia la riga, senza il valore: «STR», «Costo dell'azione (MP)», «Intensità di «Veleno» applicato». */
export function cosaBozza(b: Bozza, voc: VocabolarioMod | null): string {
  if (b.bersaglio_tipo === "statistica") return voc?.statistiche.find((s) => s.id === b.statistica_id)?.codice ?? "statistica";
  if (b.bersaglio_tipo === "risorsa_max") return `${voc?.risorse.find((r) => r.id === b.risorsa_id)?.codice ?? "risorsa"} max`;
  if (b.bersaglio_tipo === "derivata") return (voc?.derivate.find((d) => d.chiave === b.derivata)?.nome ?? (b.derivata || "valore derivato")) + (b.parametro ? `: ${b.parametro}` : "");
  if (b.bersaglio_tipo === "usi_ricarica") {
    const nome = voc?.abilita?.find((a) => a.id === b.abilita_id)?.nome;
    return nome ? `Usi per ricarica di «${nome}»` : "Usi per ricarica";
  }
  if (b.bersaglio_tipo === "costo") {
    const risorsa = voc?.risorse.find((r) => r.id === b.risorsa_id)?.codice;
    return risorsa ? `Costo dell'azione (${risorsa})` : "Costo dell'azione";
  }
  if (b.bersaglio_tipo === "intensita_status") {
    const nome = voc?.status?.find((s) => s.id === b.status_id)?.nome;
    return nome ? `Intensità di «${nome}» applicato` : "Intensità di uno status applicato";
  }
  const nome = voc?.miracoli.find((m) => m.id === b.abilita_id)?.nome;
  return nome ? `Potenza di «${nome}»` : "Potenza dei miracoli";
}

/** «STR −10%», «Bonus Fortuna sui tiri: divisore = 50», «Costo dell'azione (MP) −10»: la riga che si sta scrivendo,
 *  da leggere. È lo stesso testo che il server dà alle righe salvate. */
export function testoBozza(b: Bozza, voc: VocabolarioMod | null): string {
  const v = b.istanza ? null : numero(b.valore);
  const quanto = v == null || Number.isNaN(v) ? "valore" : dec(Math.abs(v));
  const segno = v != null && !Number.isNaN(v) && v < 0 ? "−" : "+";
  return `${cosaBozza(b, voc)} ${b.tipo === "imposta" ? `= ${v != null && !Number.isNaN(v) && v < 0 ? "−" : ""}${quanto}` : b.tipo === "somma" ? `${segno}${quanto}` : `${segno}${quanto}%`}`;
}

/** D112: quel bersaglio è fra i valori che un'azione legge per chi agisce? Lo dice il server (`in_azione`); se non
 *  lo dice, qui non si sa e non si avvisa. */
export function lettoInAzione(b: Pick<Bozza, "bersaglio_tipo" | "derivata">, voc: VocabolarioMod | null): boolean {
  const az = voc?.in_azione;
  if (!az) return true;
  return az.bersagli.includes(b.bersaglio_tipo) || (b.bersaglio_tipo === "derivata" && az.derivate.includes(b.derivata));
}

/** D112 (piano §6.3): gli avvisi, non errori, per i modificatori di un'abilità che ha una condizione d'uso. Una riga
 *  su un valore che nessuna azione legge (PF massimi, iniziativa, Bonus Fortuna, una difesa) non avrebbe mai
 *  effetto: si può salvare, ma chi scrive lo deve sapere. `valeUsando` = il nome dell'abilità della condizione;
 *  vuoto = nessuna condizione, e nulla da dire. */
export function avvisiCondizione(righe: Bozza[], voc: VocabolarioMod | null, valeUsando: string | null | undefined): string[] {
  if (!valeUsando) return [];
  return righe.flatMap((b, i) => (lettoInAzione(b, voc) ? []
    : [`Modificatore ${i + 1}: «${cosaBozza(b, voc)}» non è un valore che un'azione legge. Con «Vale usando ${valeUsando}» non avrebbe mai effetto: togli la condizione d'uso perché valga sempre, oppure cambia bersaglio.`]));
}

/** Le righe salvate da leggere in una frase: «STR −10% · VIT −10%». */
export const testoModificatori = (righe: Modificatore[] | undefined | null) => (righe ?? []).map((r) => r.testo).join(" · ");

/** Una voce della spiegazione: «Re dei Giochi: divisore = 50». Un'abilità passiva concessa da una fonte si legge con
 *  il suo nome, sotto la fonte che la dà (D82, D112): «Amici dei Draghi (titolo Amici dei Draghi) +5», «Corpo provato
 *  dalla morte (status Debolezza post-mortem ×2) −20%». */
export function rigaSpiegazione(v: VoceSpiegazione): string {
  const da = v.concessa_da ? ` (${v.concessa_da_tipo ? `${v.concessa_da_tipo} ` : ""}${v.concessa_da})` : "";
  return `${v.nome}${da}${v.parametro ? `: ${v.parametro}` : ""} ${v.effetto}`;
}

/** Il tetto di una derivata (D69), da leggere: quanto vale, se ha tagliato il valore, e quale talento lo ha cambiato. */
export function rigaTetto(t: { predefinito: number; valore: number; tagliato: boolean; prima: number; cambiato_da: { nome: string | null; passiva: string | null }[] },
                          f: (n: number) => string): string {
  const chi = t.cambiato_da.map((x) => `${x.nome ?? "un talento"}${x.passiva ? ` («${x.passiva}»)` : ""}`).join(", ");
  return `Tetto: ${f(t.valore)}`
    + (t.cambiato_da.length ? ` (di norma ${f(t.predefinito)}; lo cambia il talento ${chi})` : "")
    + (t.tagliato ? ` · il valore sarebbe ${f(t.prima)}: ciò che eccede si perde` : "");
}

/** La spiegazione di un calcolo come elenco di righe da leggere (tooltip, registro): prima ciò che ha agito, poi ciò
 *  che non ha agito, con il motivo. D112: una riga che tace per la condizione d'uso della sua abilità non è stata
 *  battuta da un'altra: «adesso non vale», con il motivo che dà il server («vale solo usando «Spada» o un suo
 *  discendente»). */
export function righeSpiegazione(sp: Spiegazione | null | undefined): { testo: string; scartato: boolean }[] {
  if (!sp) return [];
  return [
    ...sp.applicati.filter((v) => v.origine !== "scheda").map((v) => ({ testo: rigaSpiegazione(v), scartato: false })),
    ...sp.scartati.map((v) => ({ testo: `${rigaSpiegazione(v)} — ${v.condizione ? "adesso non vale" : "scartato"}: ${v.motivo ?? "non si applica"}`, scartato: true })),
  ];
}

/** Il valore è cambiato per un modificatore vero (non per i soli bonus di oggetti e titoli)? */
export const eModificato = (sp: Spiegazione | null | undefined): boolean =>
  !!sp && (sp.applicati.some((v) => v.origine !== "scheda") || sp.scartati.length > 0);
