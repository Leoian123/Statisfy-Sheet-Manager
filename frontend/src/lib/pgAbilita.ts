// Le abilità di un personaggio: funzioni pure della scheda (testi delle righe, dettaglio al passaggio, cosa si può
// dare dal catalogo). Nessuna regola di gioco qui: ciò che è valido lo decide il server.
import type { AbilitaDef } from "../api/abilita.ts";
import type { Mech } from "../api/mech.ts";
import type { AbilitaConosciuta, Aggiunta, Avanzamento, Insight, Particolarita } from "../api/pgAbilita.ts";
import { tipoBreve, norm } from "./abilita.ts";
import { righeSpiegazione, testoModificatori } from "./modificatori.ts";
import { romano } from "./vocabolari.ts";

/** Numero romano (i gradi vanno da I a X, ma X può valere fino a 99): dal server (D524). */
export { romano };

const pct = (p: number) => p.toLocaleString("it-IT", { maximumFractionDigits: 2, useGrouping: false });

/** D100: il grado di un nodo è la somma dei gradi dei suoi percorsi (X + X = XX); per ogni altra voce è il suo. */
export const gradoNodo = (a: AbilitaConosciuta): number => a.grado_nodo ?? a.grado;
/** D100: i cicli chiusi di un nodo sono quelli di tutti i suoi percorsi. */
export const cicliNodo = (a: AbilitaConosciuta): number =>
  a.percorsi && a.percorsi.length > 1 ? a.percorsi.reduce((s, p) => s + p.cicli_chiusi, 0) : a.cicli_chiusi;
/** D100: quanti percorsi si sono fusi nel nodo (1 = nessuna fusione). */
export const quantiPercorsi = (a: AbilitaConosciuta): number => a.percorsi?.length ?? 1;
/** D100: l'istanza su cui nasce la specializzazione (il percorso a X che deve ancora chiudere il suo ciclo). */
export const idPerChiudere = (a: AbilitaConosciuta): number => a.chiudi_id ?? a.id;
/** D100: l'istanza che propone l'evoluzione (il percorso che ha ancora un ramo da aprire). */
export const idPerEvolvere = (a: AbilitaConosciuta): number => a.evolve_id ?? a.id;

/** «Grado IV · 37,5%», con i cicli chiusi quando ce ne sono. Un nodo fuso mostra il suo grado: «Grado XX». */
export function progresso(a: AbilitaConosciuta): string {
  const cicli = cicliNodo(a);
  return `Grado ${romano(gradoNodo(a))} · ${pct(a.pct)}%${cicli ? ` · ${cicli} ${cicli === 1 ? "ciclo chiuso" : "cicli chiusi"}` : ""}`;
}

/** Il nome di un'istanza quando il personaggio ne ha più d'una della stessa abilità (D62): «Spada (2ª)». Accanto al
 *  livello concesso da una fonte (D81) le istanze del personaggio si dicono personali: «Spada (personale)». */
export function nomeIstanza(a: AbilitaConosciuta): string {
  const quale = a.istanze > 1 ? `${a.istanza_n}ª` : "";
  if (a.concessa_id != null) return `${a.nome} (personale${quale ? `, ${quale}` : ""})`;
  return quale ? `${a.nome} (${quale})` : a.nome;
}

/** Questa riga è il livello concesso da una fonte, vincolato (D81)? */
export const eConcessa = (a: AbilitaConosciuta): boolean => a.concessione_id != null;

/** Su questa abilità un personaggio matura un progresso suo (D81)? Solo i tipi con i cicli; lo decide il server. */
export const maturaProgresso = (a: AbilitaConosciuta): boolean => haSpecializzazioni(a);

/** D81, in una riga: il livello concesso e, a parte, il progresso personale. "" se la riga non è un livello concesso
 *  o se l'abilità non matura progresso. */
export function testoConcesso(a: AbilitaConosciuta): string {
  if (!eConcessa(a) || !maturaProgresso(a)) return "";
  const p = a.personale;
  const suo = p
    ? `progresso personale: grado ${romano(p.grado)} · ${pct(p.pct)}% · ${p.usi} ${p.usi === 1 ? "uso" : "usi"}`
      + (p.provvisoria && p.grado <= 1 && p.pct <= 0 ? " (senza progresso: se ne va con la concessione)" : "")
    : "nessun progresso personale: nasce al primo uso";
  return `Livello concesso ${romano(a.grado)} · ${suo}`;
}

/** D112: l'istanza c'è perché una specializzazione concede l'abilità? */
export const eDaSpecializzazione = (a: AbilitaConosciuta): boolean => a.particolarita_id != null;

/** D112: la specializzazione che concede quell'istanza e il nodo di cui chiude il ciclo, cercati fra le abilità del
 *  personaggio. null se l'istanza non viene da una specializzazione, o se il nodo non è nell'elenco. */
export function specializzazioneDi(a: AbilitaConosciuta, lista: AbilitaConosciuta[]): { nodo: AbilitaConosciuta; part: Particolarita } | null {
  if (a.particolarita_id == null) return null;
  for (const nodo of lista) {
    const part = nodo.specializzazioni.find((p) => p.id === a.particolarita_id);
    if (part) return { nodo, part };
  }
  return null;
}

/** D112: da dove viene un'abilità, da leggere sotto il suo nome: «dalla specializzazione di Dardo Arcano, ciclo 1»,
 *  oppure «da Amici dei Draghi» per ogni altra fonte. "" se è solo del personaggio. */
export function provenienza(a: AbilitaConosciuta, lista: AbilitaConosciuta[] = []): string {
  if (a.concessa_da?.fonte_tipo === "variante") return `dalla ${a.concessa_da.fonte.charAt(0).toLowerCase()}${a.concessa_da.fonte.slice(1)}`;
  const s = specializzazioneDi(a, lista);
  if (s) return `dalla specializzazione di ${s.nodo.nome}, ciclo ${s.part.ciclo_nodo ?? s.part.ciclo}`;
  if (a.particolarita_id != null) return a.concessa_da?.fonte ? `dalla specializzazione di ${a.concessa_da.fonte}` : "da una specializzazione";
  return a.concessa_da ? `da ${a.concessa_da.fonte}` : "";
}

/** La seconda riga compatta: ciò che distingue l'abilità dentro il suo tipo. Un'abilità passiva o attiva dice da dove
 *  viene (D112); con `lista` (le abilità del personaggio) si riconosce quella concessa da una specializzazione. */
export function sottoRiga(a: AbilitaConosciuta, lista: AbilitaConosciuta[] = []): string {
  if (a.tipo === "incantesimo") return a.sfere.join(" + ") || "nessuna sfera";
  if (a.tipo === "miracolo") return a.dio ?? "—";
  if (a.tipo === "skill") return a.sfera ? `conoscenza di ${a.sfera}` : a.categoria ?? "";
  return provenienza(a, lista) || (a.tipo === "passiva" ? "abilità passiva" : "abilità attiva");
}

/** D112: quando vale un'abilità passiva, da leggere. "" per ogni altro tipo, e se il server non dice la condizione
 *  (campo assente: non si afferma «sempre» senza saperlo). */
export function testoQuandoVale(a: AbilitaConosciuta): string {
  if (a.tipo !== "passiva" || a.vale_usando === undefined) return "";
  return a.vale_usando ? `Vale solo usando «${a.vale_usando.nome}» o un suo discendente` : "Vale sempre";
}

/** Le letture del grado che non sono «il grado del nodo» (D10), in una riga: la padronanza e, sulle radici con rami,
 *  il grado complessivo dell'albero. Sono informazioni: non concedono e non vietano nulla. */
export function lettureGrado(a: AbilitaConosciuta): string {
  const parti: string[] = [];
  if (quantiPercorsi(a) > 1) parti.push(`nodo padroneggiato: ${quantiPercorsi(a)} percorsi al grado ${romano(a.x)} fusi in uno, con le specializzazioni e i rami di ognuno`);
  if (a.istanze > 1) parti.push(`${a.istanze} istanze di questa abilità: all'uso vale grado ${a.grado_abilita} (il nodo padroneggiato, altrimenti la più alta)`);
  if (a.livello_concesso != null && !eConcessa(a)) parti.push(`una fonte la concede al grado ${romano(a.livello_concesso)}: finché la concessione vale si usa al grado ${romano(a.grado_abilita)}`);
  if (a.provvisoria) parti.push("nata dal prestito dell'abilità concessa: con un qualsiasi progresso dato dal Master resta al personaggio anche quando la concessione finisce");
  const agito = testoAgito(a);
  if (agito) parti.push(agito);
  if (a.ciclo_chiuso) parti.push("ciclo chiuso: resta a questo grado, padroneggiata per sempre");
  if (a.padroneggiata) parti.push("padroneggiata: si può combinare con altri nodi padroneggiati del suo albero");
  if (a.complessivo != null && a.complessivo !== a.grado_abilita) parti.push(`grado complessivo dell'albero ${a.complessivo}`);
  return parti.join(" · ");
}

/** D89: ciò che la riga mostra a destra. Finché vale un prestito o un blocco la scheda mostra il grado a cui il
 *  personaggio agisce; la barra personale esiste e avanza, ma non si vede. */
export function rigaGrado(a: AbilitaConosciuta): string {
  if (a.barra_nascosta) return `agisce al ${romano(a.grado_abilita)}`;
  return `${romano(gradoNodo(a))} · ${Math.round(a.pct)}%${cicliNodo(a) ? ` · ⟳${cicliNodo(a)}` : ""}`;
}

/** D89, in una riga: perché il personaggio agisce a un grado che non è il suo, e che cosa succede al progresso.
 *  "" se non c'è né un prestito, né un blocco, né un ramo rallentato. */
export function testoAgito(a: AbilitaConosciuta): string {
  const parti: string[] = [];
  if (a.blocco?.attivo) {
    parti.push(`limitata al grado ${romano(a.blocco.grado)} da «${a.blocco.status}»: finché dura la usa a quel grado, e il progresso che riceve vale meno. Grado, percentuale e specializzazioni restano i suoi`);
  } else if (a.prestito && a.livello_concesso != null) {
    parti.push(`in prestito al grado ${romano(a.livello_concesso)}: finché la concessione vale agisce a quel grado, e il progresso che riceve vale di più`);
  }
  if (a.progresso_rami != null) {
    parti.push(a.progresso_rami <= 0 ? "ramo di un'abilità bloccata: il suo progresso è fermo finché dura il blocco"
      : `ramo di un'abilità bloccata: il progresso che riceve vale ${pct(a.progresso_rami * 100)}%`);
  }
  return parti.join(" · ");
}

/** D89, D93, D101: che cosa è successo dando un avanzamento, da dire al Master. Oltre il 100% dell'ultimo grado i
 *  punti passano uno a uno a un altro percorso: dove, lo dicono gli avvisi del server. */
export function testoAvanzamento(nome: string, e: Avanzamento): string[] {
  const fermo = e.grado === e.grado_prima && e.pct === e.pct_prima;
  const righe = [fermo && (e.flusso ?? []).length > 0
    ? `«${nome}»: +${pct(e.punti)}% dati, ma è già al grado ${romano(e.grado)}, ${pct(e.pct)}%: i punti passano oltre.`
    : fermo
    ? `«${nome}»: nessun avanzamento.`
    : `«${nome}»: +${pct(e.punti)}% dati → dal grado ${romano(e.grado_prima)}, ${pct(e.pct_prima)}% al grado ${romano(e.grado)}, ${pct(e.pct)}%`
      + (e.agito !== e.grado_prima ? ` (agiva al grado ${romano(e.agito)})` : "") + "."];
  return [...righe, ...e.avvisi];
}

/** D88, D103: che cosa può scegliere il giocatore al posto di un insight. `riapprendi` = l'abilità da zero, come
 *  nuova istanza al grado I (D88); `separa` = dopo una salita, tenere separate le due istanze: la sua com'era e
 *  quella consegnata al grado consegnato, 0% (D103). Nessuna scelta se l'insight è già su un percorso nato per lui. */
export function sceltaInsight(i: Insight): "riapprendi" | "separa" | null {
  if (i.verso === "percorso") return "separa";
  return i.istanza_nata ? null : "riapprendi";
}

/** D103: che cosa succede tenendo separate le istanze, da leggere prima di confermare. */
export function testoSepara(i: Insight): string {
  return `Tenere separate le due istanze di «${i.abilita}»?
Quella che avevi torna al grado ${romano(i.grado_prima)}, ${pct(i.pct_prima)}%, `
    + `e quella ricevuta resta un'istanza a sé, al grado ${romano(i.grado_concesso)}, 0%. Nessun insight.`;
}

/** D88, D91, D92: un insight in una riga. */
export function testoInsight(i: Insight): string {
  const da = i.fonte ? ` da ${i.fonte}` : "";
  const come = `Dal grado ${romano(i.grado_prima)}, ${pct(i.pct_prima)}% al grado ${romano(i.grado_dopo)}, ${pct(i.pct_dopo)}%.`;
  if (i.verso === "percorso")  // D91: consegnata più in alto, sale; il suo percorso diventa avanzamento
    return `Insight su «${i.abilita}»: l'ha ricevuta al grado ${romano(i.grado_concesso)}${da} e la aveva più in basso. `
      + `Sale al grado ricevuto, e il percorso che aveva fatto conta come avanzamento. ${come}`;
  if (i.istanza_nata)  // D92: la aveva solo al grado massimo, l'insight apre un nuovo percorso
    return `Insight su «${i.abilita}»: l'ha ricevuta di nuovo al grado ${romano(i.grado_concesso)}${da} e la aveva già al grado massimo. `
      + `L'insight è andato su un nuovo percorso, nato adesso: al grado ${romano(i.grado_dopo)}, ${pct(i.pct_dopo)}%.`;
  return `Insight su «${i.abilita}»: l'ha ricevuta di nuovo al grado ${romano(i.grado_concesso)}${da} `
    + `e la aveva già. ${come}`;
}

const dec = (n: number) => n.toLocaleString("it-IT", { maximumFractionDigits: 4, useGrouping: false });
/** «(50 + 0,1 × Fede 120) × 10 (grado X) = 620»: la potenza di un miracolo per chi lo conosce (D67); "" se non è
 *  definita. Al grado I, o con `c = 0`, il fattore del grado non si scrive: «50 + 0,1 × Fede 120 = 62». */
export function testoPotenza(a: AbilitaConosciuta): string {
  const p = a.potenza;
  if (!p) return "";
  const fattore = 1 + (p.c ?? 1) * Math.max(0, (p.grado ?? 1) - 1);
  const fede = `${dec(p.a)} + ${dec(p.b)} × Fede ${dec(p.fede)}`;
  const base = fattore === 1 ? fede : `(${fede}) × ${dec(fattore)} (grado ${romano(p.grado)})`;
  // con dei modificatori (le abilità passive che possiede: D27, D112) si legge anche da dove parte e che cosa l'ha cambiata
  const mod = righeSpiegazione(p.modificatori);
  return mod.length ? `${base} = ${dec(p.modificatori!.base)} → ${dec(p.valore)} (${mod.map((r) => r.testo).join("; ")})` : `${base} = ${dec(p.valore)}`;
}

/** D557: con la Fede a 0 la potenza di un miracolo resta quella di base. La Fede la sblocca il dio (statistica
 *  emergente, D16): il Master la dà sulla scheda. Stringa vuota se la Fede c'è o se il miracolo non ne dipende. */
export function avvisoFede(a: AbilitaConosciuta): string {
  const p = a.potenza;
  if (!p || !p.b || Number(p.fede) > 0) return "";
  return "Fede 0: la potenza resta quella di base. La Fede la sblocca il dio, e il Master la dà sulla scheda.";
}

/** D112: l'abilità che una specializzazione concede, con ciò che di lei si sa: dal server (`abilita`), oppure
 *  dall'istanza che il personaggio ne ha (`lista`). null per una variante o se l'abilità non è indicata. */
export function abilitaConcessa(p: Particolarita, lista: AbilitaConosciuta[] = []): { id: number | null; nome: string; tipo: string; testo: string } | null {
  if (p.tipo !== "specializzazione") return null;
  const sua = lista.find((a) => a.particolarita_id === p.id) ?? null;
  const dal = p.abilita && typeof p.abilita === "object" ? p.abilita : null;
  const id = p.abilita_id ?? dal?.id ?? sua?.abilita_id ?? null;
  const nome = (typeof p.abilita === "string" ? p.abilita : dal?.nome) || sua?.nome || "";
  if (id == null && !nome) return null;
  const tipo = dal?.tipo ?? sua?.tipo;
  const testo = dal?.testo || dal?.mech_testo
    || (sua ? [sua.mech_testo, testoModificatori(sua.modificatori), sua.vale_usando ? testoQuandoVale(sua) : ""].filter(Boolean).join(" · ") : "");
  return { id, nome: nome || "un'abilità del catalogo", tipo: tipo ? tipoBreve(tipo).toLowerCase() : "", testo };
}

/** Ciò che una particolarità fa, in una riga. Una variante: ciò che aggiunge alla meccanica. Una specializzazione
 *  (D112): l'abilità che concede, con il suo testo: «concede «Mano ferma» (passiva): +5% critico · Vale solo usando
 *  «Spada» o un suo discendente». */
export function testoParticolarita(p: Particolarita, lista: AbilitaConosciuta[] = []): string {
  if (p.tipo === "variante") return p.mech_testo;
  const a = abilitaConcessa(p, lista);
  if (!a) return p.mech_testo;  // una specializzazione di prima, non ancora convertita: si legge ciò che c'è
  return `concede «${a.nome}»${a.tipo ? ` (${a.tipo})` : ""}${a.testo ? `: ${a.testo}` : ""}`;
}

/** Il ciclo si può chiudere: l'abilità è al grado X (o oltre). È il momento della specializzazione. */
export const alGradoX = (a: AbilitaConosciuta) => a.grado >= a.x;

/** D112: le abilità del catalogo che una specializzazione può concedere: le abilità passive e le abilità attive.
 *  Nessun altro filtro: ciò che l'abilità fa non dipende da chi la concede. */
export function concedibiliDaSpecializzazione(catalogo: AbilitaDef[], ramoDi: number | null = null): AbilitaDef[] {
  // D396: anche un nodo dell'albero dell'abilità del ciclo (una skill che ne deriva, la teoria di una sfera, D392)
  return catalogo.filter((d) => !d.archiviata && (d.tipo === "passiva" || d.tipo === "attiva"
    || (ramoDi != null && d.tipo === "skill" && d.deriva_da_id === ramoDi)))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}
/** D1: solo incantesimi e miracoli hanno varianti. */
export const haVarianti = (a: AbilitaConosciuta) => a.tipo === "incantesimo" || a.tipo === "miracolo";
/** D2: i tre tipi che salgono di grado a cicli. */
export const haSpecializzazioni = (a: AbilitaConosciuta) => a.tipo === "incantesimo" || a.tipo === "miracolo" || a.tipo === "skill";

export function rigaParticolarita(p: Particolarita, lista: AbilitaConosciuta[] = []): string {
  const chi = p.concessa_da_nome ? ` · concessa da ${p.concessa_da_nome}` : "";
  return `${p.tipo === "variante" ? "Variante" : "Specializzazione"} (grado ${romano(p.grado_nascita)}, ciclo ${p.ciclo}${chi}): ${testoParticolarita(p, lista) || "senza effetti leggibili"}`
    + (p.contesto_dio ? `\n   Il dio: ${p.contesto_dio}` : "");
}

/** Il dettaglio che compare passando sopra a una riga. `lista` = le abilità del personaggio: serve a dire da quale
 *  specializzazione viene un'abilità e quale abilità concede una specializzazione (D112). */
export function dettaglioConosciuta(a: AbilitaConosciuta, lista: AbilitaConosciuta[] = []): string {
  const righe = [`${nomeIstanza(a)} — ${tipoBreve(a.tipo)}${a.archiviata ? " (archiviata nel catalogo)" : ""}`];
  if (a.descrizione) righe.push(a.descrizione);
  righe.push(`${progresso(a)} · il ciclo si chiude al grado ${romano(a.x)}`);
  const letture = lettureGrado(a);
  if (letture) righe.push(letture);
  const sotto = sottoRiga(a, lista);
  if (sotto) righe.push(a.tipo === "incantesimo" ? `Sfere: ${sotto}` : a.tipo === "miracolo" ? `Dio: ${sotto}` : sotto);
  righe.push(a.mech ? `Meccanica: ${a.mech_testo || "definita"}` : "Meccanica non ancora definita");
  if (a.modificatori?.length) righe.push(`Ai numeri: ${testoModificatori(a.modificatori)}`);
  if (testoQuandoVale(a)) righe.push(testoQuandoVale(a));
  // la potenza non scritta è un buco del catalogo, che il Master vede nel catalogo: sulla scheda non si dice
  if (a.tipo === "miracolo" && a.potenza) righe.push(`Potenza: ${testoPotenza(a)}`);
  for (const p of [...a.varianti, ...a.specializzazioni]) righe.push(rigaParticolarita(p, lista));
  if (a.usi) righe.push(`Usata ${a.usi} ${a.usi === 1 ? "volta" : "volte"}`);
  return righe.join("\n");
}

/** Le abilità del catalogo che si possono proporre per quel personaggio, con il motivo quando non si possono dare. */
export interface Proposta { def: AbilitaDef; motivo: string }
export function proposte(catalogo: AbilitaDef[], conosciute: AbilitaConosciuta[]): Proposta[] {
  const sue = new Set(conosciute.map((a) => a.abilita_id));
  const nomi = new Map(catalogo.map((a) => [a.id, a.nome]));
  return catalogo.filter((d) => !d.archiviata).map((def) => ({
    def,
    motivo: sue.has(def.id) ? "la conosce già"
      : def.deriva_da_id != null && !sue.has(def.deriva_da_id) ? `ramo di ${nomi.get(def.deriva_da_id) ?? "un'altra skill"}: prima serve quella`
        : "",
  })).sort((a, b) => norm(a.def.nome).localeCompare(norm(b.def.nome), "it"));
}

/** I rami che si possono aprire sotto quel nodo: le skill del catalogo che derivano dalla sua e che non conosce ancora. */
export function ramiApribili(catalogo: AbilitaDef[], conosciute: AbilitaConosciuta[], nodo: AbilitaConosciuta): AbilitaDef[] {
  const sue = new Set(conosciute.map((a) => a.abilita_id));
  return catalogo.filter((d) => !d.archiviata && d.deriva_da_id === nodo.abilita_id && !sue.has(d.id));
}

/** Quanti rami ha sotto di sé, a ogni profondità: per chiedere conferma prima di toglierla. */
export function discendenti(conosciute: AbilitaConosciuta[], id: number): number {
  const sotto = new Set<number>([id]);
  for (let cambiato = true; cambiato;) {
    cambiato = false;
    for (const a of conosciute) if (a.parent_id != null && sotto.has(a.parent_id) && !sotto.has(a.id)) { sotto.add(a.id); cambiato = true; }
  }
  return sotto.size - 1;
}

/** Una meccanica vuota per l'editor quando si scrive una particolarità: solo ciò che si può aggiungere conta. */
export function aggiuntaComeMech(a: Aggiunta | null): Mech {
  return { v: 1, tipo: "passiva", effetti: a?.effetti ?? [], ...(a?.etichette?.length ? { etichette: a.etichette } : {}),
           ...(a?.interazioni?.length ? { interazioni: a.interazioni } : {}), ...(a?.rider?.length ? { rider: a.rider } : {}) };
}

/** Ciò che dell'editor va al server: solo effetti, interazioni, rider ed etichette. Tutto il resto è della base. */
export function soloAggiunta(m: Mech | null): Aggiunta {
  return { v: 1, effetti: m?.effetti ?? [], interazioni: m?.interazioni ?? [], rider: m?.rider ?? [], etichette: m?.etichette ?? [] };
}
export const aggiungeQualcosa = (a: Aggiunta) =>
  Boolean(a.effetti?.length || a.interazioni?.length || a.rider?.length || a.etichette?.length);
