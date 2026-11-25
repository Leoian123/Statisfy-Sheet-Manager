// Modificatori: funzioni pure dell'editor (la riga in scrittura, che cosa le manca, che cosa si manda) e della
// spiegazione di un calcolo. Nessuna regola di gioco qui: l'ordine imposta → somma → aumenta lo applica il server.
// Testate in tests/modificatori.test.ts.
import type { BersaglioMod, Modificatore, RigaMod, Spiegazione, TipoMod, VocabolarioMod, VoceSpiegazione } from "../api/modificatori.ts";

/** Una riga mentre la si scrive: il valore è testo (si scrive «−10» o «0,5»). */
export interface Bozza {
  id: number | null; bersaglio_tipo: BersaglioMod;
  statistica_id: number | null; risorsa_id: number | null; derivata: string; parametro: string; abilita_id: number | null;
  tipo: TipoMod; valore: string;
  /** solo per uno status: il valore è l'intensità scelta da chi lo applica */
  istanza: boolean;
}
/** Che cosa l'editor lascia fare: dipende da chi concede il modificatore. */
export interface Limiti {
  /** uno status: una riga può prendere il valore dall'istanza applicata */
  valoreIstanza: boolean;
  /** "tutti" = uno status sceglie un miracolo o tutti; "proprio" = la specializzazione di un miracolo agisce solo sul
   *  suo; "no" = la specializzazione di un'abilità che non è un miracolo */
  potenza: "tutti" | "proprio" | "no";
  /** D105: chi concede è una specializzazione. Modifica solo ciò che un'azione legge per chi agisce con il suo nodo
   *  (precisione, critico, moltiplicatori del danno, potenza del suo miracolo, usi del suo nodo): niente statistiche,
   *  massimi di risorsa o difese. `nodo` = la definizione dell'abilità di cui è la passiva (null = non nota qui). */
  specializzazione?: { nodo: number | null };
}

/** D105: che cosa dire a chi prova a mettere su una specializzazione un bonus alla scheda. */
export const AVVISO_PASSIVA_GENERALE =
  "una specializzazione non porta bonus a statistiche, massimi di risorsa o difese. È un miglioramento generale: crea una passiva generale (un'abilità passiva del catalogo) e concedila al personaggio, anche alla chiusura del ciclo.";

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
    derivata: m.derivata ?? "", parametro: m.parametro ?? "", abilita_id: m.abilita_id ?? null, tipo: m.tipo,
    valore: m.valore == null ? "" : dec(m.valore).replace("−", "-"), istanza: m.valore == null,
  };
}

/** Una riga nuova: la prima statistica del catalogo, in percentuale. Per una specializzazione (D105) il primo valore
 *  che un'azione legge per chi agisce, come bonus fisso. */
export function bozzaVuota(voc: VocabolarioMod | null, limiti?: Limiti): Bozza {
  if (limiti?.specializzazione) {
    return { id: null, bersaglio_tipo: "derivata", statistica_id: null, risorsa_id: null,
             derivata: (voc ? derivateAmmesse(voc, limiti)[0]?.chiave : "") ?? "", parametro: "", abilita_id: null,
             tipo: "somma", valore: "", istanza: false };
  }
  return { id: null, bersaglio_tipo: "statistica", statistica_id: voc?.statistiche.find((s) => !s.archiviata)?.id ?? null,
           risorsa_id: null, derivata: "", parametro: "", abilita_id: null, tipo: "aumenta", valore: "", istanza: false };
}

/** Cambiando il tipo di bersaglio si svuotano i riferimenti degli altri: una riga ha un solo bersaglio. */
export function conBersaglio(b: Bozza, tipo: BersaglioMod, voc: VocabolarioMod | null, limiti?: Limiti): Bozza {
  const prima = (voc && limiti ? derivateAmmesse(voc, limiti)[0]?.chiave : voc?.derivate[0]?.chiave) || "";
  return { ...b, bersaglio_tipo: tipo,
           statistica_id: tipo === "statistica" ? b.statistica_id ?? voc?.statistiche.find((s) => !s.archiviata)?.id ?? null : null,
           risorsa_id: tipo === "risorsa_max" ? b.risorsa_id ?? voc?.risorse.find((r) => !r.archiviata)?.id ?? null : null,
           derivata: tipo === "derivata" ? b.derivata || prima : "", parametro: tipo === "derivata" ? b.parametro : "",
           abilita_id: tipo === "potenza" ? (b.bersaglio_tipo === "potenza" ? b.abilita_id : null)
             : tipo === "usi_ricarica" ? (b.bersaglio_tipo === "usi_ricarica" ? b.abilita_id : null) : null,
           // gli usi per ricarica sono un numero di usi: si parte da «somma», non da una percentuale
           tipo: tipo === "usi_ricarica" && b.bersaglio_tipo !== "usi_ricarica" ? "somma" : b.tipo };
}

/** I tipi di bersaglio che l'editor propone a chi concede. Gli usi per ricarica li può dichiarare chiunque porti
 *  modificatori: una passiva, uno status, una specializzazione (D98). Una specializzazione (D105) non propone
 *  statistiche né massimi di risorsa: solo ciò che un'azione legge per chi agisce (lo dice il server). */
export function bersagliAmmessi(voc: VocabolarioMod, limiti: Limiti): VocabolarioMod["bersagli"] {
  const soli = limiti.specializzazione ? voc.specializzazione?.bersagli : undefined;
  return voc.bersagli.filter((b) => (b.v !== "potenza" || limiti.potenza !== "no") && (!soli || soli.includes(b.v)));
}

/** I valori derivati fra cui l'editor fa scegliere: tutti, oppure, per una specializzazione (D105), solo quelli che
 *  un'azione legge per chi agisce (precisione, critico, moltiplicatori del danno). */
export function derivateAmmesse(voc: VocabolarioMod, limiti: Limiti): VocabolarioMod["derivate"] {
  const sole = limiti.specializzazione ? voc.specializzazione?.derivate : undefined;
  return sole ? voc.derivate.filter((d) => sole.includes(d.chiave)) : voc.derivate;
}

/** Quell'abilità sta sotto il nodo della specializzazione (è il nodo o un suo ramo)? Senza nodo noto, o senza gli
 *  antenati dal server, non si esclude nulla: decide il server. */
export function sottoIlNodo(voc: VocabolarioMod | null, limiti: Limiti, abilitaId: number | null): boolean {
  const nodo = limiti.specializzazione?.nodo;
  if (nodo == null || abilitaId == null) return true;
  const a = voc?.abilita?.find((x) => x.id === abilitaId);
  return !a?.antenati || a.id === nodo || a.antenati.includes(nodo);
}

/** Le abilità fra cui scegliere di quale cambiano gli usi per ricarica: per una specializzazione (D105) solo il suo
 *  nodo e i suoi rami. */
export function abilitaAmmesse(voc: VocabolarioMod, limiti: Limiti): NonNullable<VocabolarioMod["abilita"]> {
  return (voc.abilita ?? []).filter((a) => sottoIlNodo(voc, limiti, a.id));
}

/** I parametri che la formula di quella derivata dichiara. */
export function parametriDi(voc: VocabolarioMod | null, derivata: string): { nome: string; predefinito: number }[] {
  return voc?.derivate.find((d) => d.chiave === derivata)?.parametri ?? [];
}

/** Che cosa manca alle righe per poterle mandare; "" se sono pronte. Con `voc` controlla anche ciò che una
 *  specializzazione non può portare fra i valori derivati e gli usi (D105); senza, lo dice il server. */
export function erroreBozze(righe: Bozza[], limiti: Limiti, voc?: VocabolarioMod | null): string {
  const viste = new Set<string>();
  for (const [i, b] of righe.entries()) {
    const n = `Modificatore ${i + 1}`;
    if (limiti.specializzazione) {
      const derivate = voc?.specializzazione?.derivate;
      if (b.bersaglio_tipo === "statistica" || b.bersaglio_tipo === "risorsa_max"
          || (b.bersaglio_tipo === "derivata" && !!b.derivata && !!derivate && !derivate.includes(b.derivata))) {
        return `${n}: ${AVVISO_PASSIVA_GENERALE}`;
      }
      if (b.bersaglio_tipo === "usi_ricarica" && !sottoIlNodo(voc ?? null, limiti, b.abilita_id)) {
        return `${n}: una specializzazione cambia gli usi solo del suo nodo o di un suo ramo. Per un'altra abilità usa una passiva generale o uno status.`;
      }
    }
    if (b.bersaglio_tipo === "statistica" && b.statistica_id == null) return `${n}: scegli la statistica.`;
    if (b.bersaglio_tipo === "risorsa_max" && b.risorsa_id == null) return `${n}: scegli la risorsa.`;
    if (b.bersaglio_tipo === "derivata" && !b.derivata) return `${n}: scegli il valore derivato.`;
    if (b.bersaglio_tipo === "potenza" && limiti.potenza === "no") return `${n}: solo la specializzazione di un miracolo agisce sulla potenza.`;
    if (b.bersaglio_tipo === "usi_ricarica" && b.abilita_id == null) return `${n}: scegli l'abilità.`;
    if (!(b.istanza && limiti.valoreIstanza)) {
      const v = numero(b.valore);
      if (v == null) return `${n}: scrivi il valore.`;
      if (Number.isNaN(v)) return `${n}: il valore è un numero.`;
      if (b.tipo === "imposta" && b.parametro === "divisore" && v === 0) return `${n}: un divisore non può essere 0.`;
      if (b.tipo === "imposta" && b.bersaglio_tipo === "usi_ricarica" && v < 1) return `${n}: gli usi per ricarica sono almeno 1.`;
    }
    const chiave = [b.bersaglio_tipo, b.statistica_id, b.risorsa_id, b.derivata, b.parametro, b.abilita_id, b.tipo].join("|");
    if (viste.has(chiave)) return `${n}: è uguale a un altro per bersaglio e tipo. Tienine uno solo.`;
    viste.add(chiave);
  }
  return "";
}

/** Le righe come si mandano al server: un solo bersaglio per riga, il valore come numero (null = dell'istanza). */
export function righeDa(righe: Bozza[], limiti: Limiti): RigaMod[] {
  return righe.map((b) => ({
    ...(b.id != null ? { id: b.id } : {}), bersaglio_tipo: b.bersaglio_tipo,
    ...(b.bersaglio_tipo === "statistica" ? { statistica_id: b.statistica_id } : {}),
    ...(b.bersaglio_tipo === "risorsa_max" ? { risorsa_id: b.risorsa_id } : {}),
    ...(b.bersaglio_tipo === "derivata" ? { derivata: b.derivata, parametro: b.parametro || null } : {}),
    ...(b.bersaglio_tipo === "potenza" && limiti.potenza === "tutti" ? { abilita_id: b.abilita_id } : {}),
    ...(b.bersaglio_tipo === "usi_ricarica" ? { abilita_id: b.abilita_id } : {}),
    tipo: b.tipo, valore: b.istanza && limiti.valoreIstanza ? null : numero(b.valore),
  }));
}

/** «STR −10%», «Bonus Fortuna sui tiri: divisore = 50»: la riga che si sta scrivendo, da leggere. */
export function testoBozza(b: Bozza, voc: VocabolarioMod | null): string {
  let cosa: string;
  if (b.bersaglio_tipo === "statistica") cosa = voc?.statistiche.find((s) => s.id === b.statistica_id)?.codice ?? "statistica";
  else if (b.bersaglio_tipo === "risorsa_max") cosa = `${voc?.risorse.find((r) => r.id === b.risorsa_id)?.codice ?? "risorsa"} max`;
  else if (b.bersaglio_tipo === "derivata") cosa = (voc?.derivate.find((d) => d.chiave === b.derivata)?.nome ?? (b.derivata || "valore derivato")) + (b.parametro ? `: ${b.parametro}` : "");
  else if (b.bersaglio_tipo === "usi_ricarica") {
    const nome = voc?.abilita?.find((a) => a.id === b.abilita_id)?.nome;
    cosa = nome ? `Usi per ricarica di «${nome}»` : "Usi per ricarica";
  } else {
    const nome = voc?.miracoli.find((m) => m.id === b.abilita_id)?.nome;
    cosa = nome ? `Potenza di «${nome}»` : "Potenza dei miracoli";
  }
  const v = b.istanza ? null : numero(b.valore);
  const quanto = v == null || Number.isNaN(v) ? "valore" : dec(Math.abs(v));
  const segno = v != null && !Number.isNaN(v) && v < 0 ? "−" : "+";
  return `${cosa} ${b.tipo === "imposta" ? `= ${v != null && !Number.isNaN(v) && v < 0 ? "−" : ""}${quanto}` : b.tipo === "somma" ? `${segno}${quanto}` : `${segno}${quanto}%`}`;
}

/** Le righe salvate da leggere in una frase: «STR −10% · VIT −10%». */
export const testoModificatori = (righe: Modificatore[] | undefined | null) => (righe ?? []).map((r) => r.testo).join(" · ");

/** Una voce della spiegazione: «Debolezza post-mortem ×2 −20%», «All In: divisore = 1». Una passiva concessa da una
 *  fonte si legge con il suo nome, sotto la fonte che la dà (D82): «Amici dei Draghi (titolo Amici dei Draghi) +5». */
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
 *  che è stato scartato, con il motivo. */
export function righeSpiegazione(sp: Spiegazione | null | undefined): { testo: string; scartato: boolean }[] {
  if (!sp) return [];
  return [
    ...sp.applicati.filter((v) => v.origine !== "scheda").map((v) => ({ testo: rigaSpiegazione(v), scartato: false })),
    ...sp.scartati.map((v) => ({ testo: `${rigaSpiegazione(v)} — scartato: ${v.motivo ?? "non si applica"}`, scartato: true })),
  ];
}

/** Il valore è cambiato per un modificatore vero (non per i soli bonus di oggetti e titoli)? */
export const eModificato = (sp: Spiegazione | null | undefined): boolean =>
  !!sp && (sp.applicati.some((v) => v.origine !== "scheda") || sp.scartati.length > 0);
