// D112, pacchetto D (docs/migrazione/PIANO_D112.md §9.2): ogni variazione è un'abilità concessa da una fonte. La
// condizione d'uso è dell'abilità («Vale usando»), l'editor dei modificatori è uno solo per tutti, una specializzazione
// e uno status concedono abilità del catalogo, e l'interfaccia usa solo «abilità passiva», «abilità attiva» e
// «specializzazione».
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import type { AbilitaDef } from "../src/api/abilita.ts";
import type { SezStatus, StatusCat } from "../src/api/catalogo.ts";
import type { Spiegazione, VocabolarioMod } from "../src/api/modificatori.ts";
import type { AbilitaConosciuta, Particolarita } from "../src/api/pgAbilita.ts";
import type { Concedibili } from "../src/api/titoli.ts";
import {
  avvisoColpito, corpo, corpoNuova, dettaglio, moduloDaChiusura, moduloDi, moduloVuoto, possibiliCondizioni, sotto, testoAbilita, testoCondizione,
} from "../src/lib/abilita.ts";
import { comportamentiStatus, dettaglioStatus, numeriStatus, passiveConComportamento } from "../src/lib/catalogo.ts";
import {
  avvisiCondizione, bozzaDa, bozzaVuota, conBersaglio, erroreBozze, lettoInAzione, righeDa, righeSpiegazione, testoBozza, type Bozza,
} from "../src/lib/modificatori.ts";
import {
  abilitaConcessa, concedibiliDaSpecializzazione, dettaglioConosciuta, eDaSpecializzazione, provenienza, sottoRiga, specializzazioneDi,
  testoParticolarita, testoQuandoVale,
} from "../src/lib/pgAbilita.ts";
import { bozzaConcVuota, erroreConcessioni, righeConcDa } from "../src/lib/titoli.ts";

function ab(p: Partial<AbilitaDef> & { id: number; nome: string }): AbilitaDef {
  return {
    tipo: "skill", descrizione: "", stato: "definita", archiviata: false, x_ciclo: null, alias: [], dio_id: null, dio: null,
    potenza_a: null, potenza_b: null, potenza_c: null, mech: null, mech_nomi: null, mech_testo: "", mech_versione: 1, sfere: [], tipi_danno: [],
    flags: [], sfera_id: null, sfera: null, sfera_radice_id: null, deriva_da_id: null, deriva_da: null, rami: 0, categoria_id: null,
    categoria: null, livello_lancio: null, efficacia: null, ...p,
  };
}
function sua(p: Partial<AbilitaConosciuta> & { id: number; abilita_id: number; nome: string }): AbilitaConosciuta {
  return {
    parent_id: null, profondita: 0, tipo: "skill", descrizione: "", archiviata: false, categoria_id: null, categoria: null,
    sfere: [], dio: null, sfera: null, deriva_da_id: null, x: 10, grado: 1, pct: 0, cicli_chiusi: 0, usi: 0, acquisita_at: "",
    istanze: 1, istanza_n: 1, grado_abilita: p.grado ?? 1, a_x: false, ciclo_chiuso: false, padroneggiata: false, radice_id: p.id,
    complessivo: null, sfere_ids: [], dio_id: null, livello_lancio: null, efficacia: null,
    mech: null, mech_nomi: null, mech_testo: "", mech_base: false, varianti: [], specializzazioni: [], ...p,
  };
}

const DARDO = ab({ id: 50, nome: "Dardo Arcano", tipo: "incantesimo" });
const SPADA = ab({ id: 60, nome: "Spada" });
const IAIDO = ab({ id: 61, nome: "Spada: Iaido", deriva_da_id: 60, deriva_da: "Spada" });
const MANO = ab({ id: 70, nome: "Mano ferma", tipo: "passiva", vale_usando_id: 60, vale_usando: { id: 60, nome: "Spada" }, mech_testo: "Quando colpisci, +5 danni da fuoco.",
                  modificatori: [{ id: 1, bersaglio_tipo: "derivata", statistica_id: null, statistica: null, risorsa_id: null, risorsa: null, derivata: "critico",
                                   parametro: null, abilita_id: null, abilita: null, tipo: "somma", effetto: "permanente", valore: 5, testo: "Prob. critico +5" }] });
const TEMPRA = ab({ id: 71, nome: "Tempra", tipo: "passiva", vale_usando_id: null, vale_usando: null });
const COLPO = ab({ id: 72, nome: "Colpo doppio", tipo: "attiva" });
const VECCHIA = ab({ id: 73, nome: "Àbaco", tipo: "passiva", archiviata: true });
const CATALOGO = [DARDO, SPADA, IAIDO, MANO, TEMPRA, COLPO, VECCHIA];

const VOC: VocabolarioMod = {
  tipi: [{ v: "imposta", nome: "imposta" }, { v: "somma", nome: "somma" }, { v: "aumenta", nome: "aumenta di una percentuale" }],
  bersagli: [{ v: "statistica", nome: "Statistica" }, { v: "derivata", nome: "Valore derivato" }, { v: "risorsa_max", nome: "Massimo di una risorsa" },
             { v: "potenza", nome: "Potenza dei miracoli" }, { v: "usi_ricarica", nome: "Usi per ricarica di un'abilità" },
             { v: "costo", nome: "Costo dell'azione" }, { v: "intensita_status", nome: "Intensità di uno status applicato" }],
  derivate: [{ chiave: "critico", nome: "Prob. critico", parametri: [] }, { chiave: "blocco", nome: "Prob. blocco", parametri: [] },
             { chiave: "iniziativa", nome: "Iniziativa", parametri: [] },
             { chiave: "bonusFortuna", nome: "Bonus Fortuna sui tiri", parametri: [{ nome: "divisore", predefinito: 100 }] }],
  statistiche: [{ id: 1, codice: "STR", nome: "Forza", archiviata: false }],
  risorse: [{ id: 21, codice: "HP", nome: "Punti vita", archiviata: false }, { id: 22, codice: "MP", nome: "Mana", archiviata: false }],
  miracoli: [],
  abilita: [{ id: 50, nome: "Dardo Arcano", tipo: "incantesimo", archiviata: false }],
  status: [{ id: 90, nome: "Veleno", archiviata: false }],
  // ciò che il server dichiara letto da un'azione per chi agisce (D112_A, scelta 2313; D113 §7.1: il contributo di una
  // statistica, e il Bonus Fortuna, che entra nei tiri di chi agisce, D117)
  in_azione: { bersagli: ["statistica", "potenza", "usi_ricarica", "costo", "intensita_status", "contributo"],
               derivate: ["precisione", "critico", "moltFis", "moltMag", "bonusFortuna"] },
};
const bozza = (p: Partial<Bozza> = {}): Bozza => ({ ...bozzaVuota(VOC), valore: "5", ...p });

// ---------------------------------------------------------------- «Vale usando»

test("creando un'abilità dalla chiusura del ciclo di «Dardo Arcano» la bozza ha «Vale usando = Dardo Arcano»: si cambia e si toglie", () => {
  const nodo = sua({ id: 4, abilita_id: DARDO.id, nome: "Dardo Arcano", tipo: "incantesimo", grado: 10 });
  const m = { ...moduloDaChiusura(nodo.abilita_id), nome: "Dardo rapido" };
  assert.deepEqual([m.tipo, m.vale_usando_id], ["passiva", 50]);
  assert.equal(corpoNuova(m).vale_usando_id, 50);
  assert.deepEqual([corpoNuova(m).tipo, corpoNuova(m).nome], ["passiva", "Dardo rapido"]);
  // è un aiuto dell'interfaccia: si può cambiare…
  assert.equal(corpoNuova({ ...m, vale_usando_id: SPADA.id }).vale_usando_id, 60);
  // …e si può togliere: la bozza salvata lo manda vuoto (il campo c'è, ed è null: «vale sempre»)
  const senza = corpoNuova({ ...m, vale_usando_id: null });
  assert.equal("vale_usando_id" in senza, true);
  assert.equal(senza.vale_usando_id, null);
  // un'abilità attiva si usa: non ha una condizione d'uso, e il campo non si manda
  assert.equal("vale_usando_id" in corpoNuova({ ...m, tipo: "attiva" }), false);
  // modificatori e comportamenti sono di una passiva
  const riga = righeDa([bozza({ bersaglio_tipo: "costo", statistica_id: null, risorsa_id: 22, tipo: "somma", valore: "-10" })]);
  assert.deepEqual(corpoNuova(m, riga, ["incantatore"]).modificatori, [{ bersaglio_tipo: "costo", risorsa_id: 22, tipo: "somma", valore: -10 }]);
  assert.deepEqual(corpoNuova(m, riga, ["incantatore"]).flags, ["incantatore"]);
  assert.equal("modificatori" in corpoNuova({ ...m, tipo: "attiva" }, riga), false);
});

test("creando un'abilità da Mondo → Abilità «Vale usando» parte vuoto", () => {
  assert.equal(moduloVuoto().vale_usando_id, null);
  assert.equal(moduloVuoto("passiva").vale_usando_id, null);
  assert.equal(corpo({ ...moduloVuoto("passiva"), nome: "Tempra" }).vale_usando_id, null);
  // un'abilità salvata torna nel modulo con la sua condizione, e togliendola si manda null
  assert.equal(moduloDi(MANO).vale_usando_id, 60);
  assert.equal(corpo(moduloDi(MANO)).vale_usando_id, 60);
  assert.equal(corpo({ ...moduloDi(MANO), vale_usando_id: null }).vale_usando_id, null);
  assert.equal(moduloDi(TEMPRA).vale_usando_id, null);
  // solo una passiva ha il campo
  assert.equal("vale_usando_id" in corpo(moduloDi(SPADA)), false);
});

test("«Vale usando» si sceglie fra le abilità che si usano, mai sé stessa né un'altra passiva; e si legge", () => {
  assert.deepEqual(possibiliCondizioni(CATALOGO, MANO.id).map((a) => a.nome), ["Colpo doppio", "Dardo Arcano", "Spada", "Spada: Iaido"]);
  assert.equal(possibiliCondizioni(CATALOGO, COLPO.id).some((a) => a.id === COLPO.id), false);
  // un'abilità archiviata resta fra le scelte solo se è quella indicata adesso
  const vecchia = ab({ id: 80, nome: "Arco", archiviata: true });
  assert.equal(possibiliCondizioni([...CATALOGO, vecchia], null).some((a) => a.id === 80), false);
  assert.equal(possibiliCondizioni([...CATALOGO, vecchia], null, 80).some((a) => a.id === 80), true);
  assert.equal(testoCondizione(MANO), "Vale solo usando «Spada» o un suo discendente");
  assert.equal(testoCondizione(TEMPRA), "");
  assert.equal(sotto(MANO), "vale usando Spada");
  assert.equal(sotto(TEMPRA), "abilità passiva: vale sempre");
  assert.equal(sotto(COLPO), "abilità attiva");
  assert.equal(sotto(VECCHIA), "abilità passiva");  // il server non dice la condizione: non si afferma «sempre»
  assert.match(dettaglio(MANO), /Vale solo usando «Spada» o un suo discendente/);
  assert.match(dettaglio(MANO), /Ai numeri: Prob\. critico \+5/);
  assert.match(dettaglio(TEMPRA), /^Vale sempre$/m);
  assert.equal(testoAbilita(MANO), "Mano ferma (passiva): Quando colpisci, +5 danni da fuoco. · Prob. critico +5 · Vale solo usando «Spada» o un suo discendente");
  assert.equal(testoAbilita(COLPO), "Colpo doppio (attiva)");
});

// ---------------------------------------------------------------- i due bersagli nuovi

test("il testo di una riga `costo` e di una `intensita_status`", () => {
  // «Dardo Arcano costa 10 MP in meno»: scegliendo il bersaglio la riga parte da «somma» e senza risorsa (ogni costo)
  const nuovo = conBersaglio(bozza({ valore: "-10" }), "costo", VOC);
  assert.deepEqual([nuovo.tipo, nuovo.risorsa_id, nuovo.statistica_id], ["somma", null, null]);
  assert.equal(erroreBozze([nuovo]), "");
  assert.equal(testoBozza(nuovo, VOC), "Costo dell'azione −10");
  const mp = { ...nuovo, risorsa_id: 22 };
  assert.equal(testoBozza(mp, VOC), "Costo dell'azione (MP) −10");
  assert.deepEqual(righeDa([mp]), [{ bersaglio_tipo: "costo", risorsa_id: 22, tipo: "somma", valore: -10 }]);
  assert.deepEqual(righeDa([nuovo]), [{ bersaglio_tipo: "costo", risorsa_id: null, tipo: "somma", valore: -10 }]);
  assert.equal(testoBozza({ ...mp, tipo: "imposta", valore: "0" }, VOC), "Costo dell'azione (MP) = 0");
  // «il Veleno che applichi vale il 20% in più»: lo status va scelto
  const st = conBersaglio(bozza({ valore: "20" }), "intensita_status", VOC);
  assert.deepEqual([st.tipo, st.status_id, st.risorsa_id], ["aumenta", null, null]);
  assert.match(erroreBozze([st]), /scegli lo status/);
  assert.equal(testoBozza(st, VOC), "Intensità di uno status applicato +20%");
  const veleno = { ...st, status_id: 90 };
  assert.equal(erroreBozze([veleno]), "");
  assert.equal(testoBozza(veleno, VOC), "Intensità di «Veleno» applicato +20%");
  assert.deepEqual(righeDa([veleno]), [{ bersaglio_tipo: "intensita_status", status_id: 90, tipo: "aumenta", valore: 20 }]);
  // la risorsa del costo non resta attaccata alla riga quando diventa un massimo, né lo status quando cambia bersaglio
  assert.equal(conBersaglio(mp, "risorsa_max", VOC).risorsa_id, 21);
  assert.equal(conBersaglio(veleno, "costo", VOC).status_id, null);
  // una riga salvata torna una bozza con il suo status, e torna la stessa riga
  const salvata = bozzaDa({ id: 8, bersaglio_tipo: "intensita_status", statistica_id: null, statistica: null, risorsa_id: null, risorsa: null,
                            derivata: null, parametro: null, abilita_id: null, abilita: null, status_id: 90, status: "Veleno", tipo: "aumenta",
                            effetto: "permanente", valore: 20, testo: "Intensità di «Veleno» applicato +20%" });
  assert.equal(salvata.status_id, 90);
  assert.deepEqual(righeDa([salvata]), [{ id: 8, bersaglio_tipo: "intensita_status", status_id: 90, tipo: "aumenta", valore: 20 }]);
  // due righe sul costo di risorse diverse non sono un doppione; sulla stessa sì
  assert.equal(erroreBozze([mp, nuovo]), "");
  assert.match(erroreBozze([mp, { ...mp, valore: "-5" }]), /uguale a un altro/);
});

// ---------------------------------------------------------------- l'avviso

test("l'avviso per un modificatore con condizione d'uso su un valore non letto in azione", () => {
  const pf = bozza({ bersaglio_tipo: "risorsa_max", statistica_id: null, risorsa_id: 21, tipo: "somma", valore: "20" });
  const iniziativa = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "iniziativa", tipo: "somma" });
  const fortuna = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "bonusFortuna", parametro: "divisore", tipo: "imposta", valore: "50" });
  const critico = bozza({ bersaglio_tipo: "derivata", statistica_id: null, derivata: "critico", tipo: "somma" });
  const costo = bozza({ bersaglio_tipo: "costo", statistica_id: null, risorsa_id: 22, tipo: "somma", valore: "-10" });
  // senza condizione d'uso l'abilità vale sempre: nulla da dire, nemmeno per i PF massimi
  assert.deepEqual(avvisiCondizione([pf, iniziativa, fortuna, critico, costo], VOC, null), []);
  // con «Vale usando Spada»: PF massimi e iniziativa non avrebbero mai effetto. Il Bonus Fortuna sì (D117: entra nei
  // tiri di chi agisce), e il contributo di una statistica pure (entra nelle formule che l'azione legge, D113 §7.1)
  const contributo = bozza({ bersaglio_tipo: "contributo", statistica_id: 1, parametro: "fattore", tipo: "imposta", valore: "2" });
  const avvisi = avvisiCondizione([pf, critico, iniziativa, costo, fortuna, bozza(), contributo], VOC, "Spada");
  assert.equal(avvisi.length, 2);
  assert.match(avvisi[0], /^Modificatore 1: «HP max» non è un valore che un'azione legge\. Con «Vale usando Spada» non avrebbe mai effetto/);
  assert.match(avvisi[1], /^Modificatore 3: «Iniziativa»/);
  assert.deepEqual([fortuna, contributo].map((b) => lettoInAzione(b, VOC)), [true, true]);
  // è un avviso, non un errore: le righe si salvano lo stesso
  assert.equal(erroreBozze([pf, iniziativa, fortuna]), "");
  assert.deepEqual([pf, critico, costo, bozza()].map((b) => lettoInAzione(b, VOC)), [false, true, true, true]);
  // se il server non dice che cosa un'azione legge, qui non si sa: nessun avviso
  assert.deepEqual(avvisiCondizione([pf], { ...VOC, in_azione: undefined }, "Spada"), []);
  // un effetto «quando vieni colpito» con una condizione d'uso è raro: lo si dice; senza condizione è il contrattacco
  const colpito = { v: 1 as const, tipo: "passiva" as const, effetti: [{ trigger: { evento: "quando_colpito" as const },
    bersaglio: { lato: "nemico" as const, forma: "singolo" as const }, azione: { op: "danno" as const } }] };
  assert.match(avvisoColpito(colpito, "Scherma"), /scatta solo se vieni colpito durante una tua azione/);
  assert.equal(avvisoColpito(colpito, null), "");
  assert.equal(avvisoColpito({ ...colpito, effetti: [{ ...colpito.effetti[0], trigger: { evento: "quando_colpisce" as const } }] }, "Scherma"), "");
});

test("la spiegazione di un numero: una riga che tace per la condizione d'uso dice il motivo", () => {
  const sp: Spiegazione = {
    base: 10, valore: 10, applicati: [],
    scartati: [{ nome: "Mano ferma", tipo: "somma", effetto_tipo: "permanente", valore: 5, effetto: "+5", origine: "abilita", origine_id: 70,
                 condizione: { abilita_id: 60, nome: "Spada" }, motivo: "vale solo usando «Spada» o un suo discendente" }],
  };
  assert.deepEqual(righeSpiegazione(sp), [{ testo: "Mano ferma +5 — adesso non vale: vale solo usando «Spada» o un suo discendente", scartato: true }]);
  // l'abilità concessa da uno status si legge con il suo nome, sotto lo status
  const debolezza: Spiegazione = { base: 20, valore: 16, scartati: [], applicati: [
    { nome: "Corpo provato dalla morte", tipo: "aumenta", effetto_tipo: "in_corso", valore: -20, effetto: "−20%", origine: "status", origine_id: 3,
      concessa_da: "Debolezza post-mortem ×2", concessa_da_tipo: "status" }] };
  assert.deepEqual(righeSpiegazione(debolezza), [{ testo: "Corpo provato dalla morte (status Debolezza post-mortem ×2) −20%", scartato: false }]);
});

// ---------------------------------------------------------------- la specializzazione concede un'abilità

test("la scheda mostra l'abilità concessa da una specializzazione con la sua provenienza", () => {
  const spec: Particolarita = { id: 31, tipo: "specializzazione", mech: {}, mech_nomi: {}, mech_testo: "", mech_versione: 1, grado_nascita: 10, ciclo: 1,
                                concessa_da: 1, concessa_da_nome: "Il Narratore", contesto_dio: null, ticket_id: null, abilita_id: 70 };
  const dardo = sua({ id: 4, abilita_id: 50, nome: "Dardo Arcano", tipo: "incantesimo", grado: 10, ciclo_chiuso: true, specializzazioni: [spec] });
  const mano = sua({ id: 9, abilita_id: 70, nome: "Mano ferma", tipo: "passiva", particolarita_id: 31, mech_testo: "Quando colpisci, +5 danni da fuoco.",
                     vale_usando: { id: 50, nome: "Dardo Arcano" } });
  const titolo = sua({ id: 10, abilita_id: 71, nome: "Tempra", tipo: "passiva", vale_usando: null,
                       concessa_da: { concessione_id: 2, fonte_id: 5, fonte: "Amici dei Draghi", fonte_tipo: "titolo", vincolata: true } });
  const lista = [dardo, mano, titolo];
  assert.equal(eDaSpecializzazione(mano), true);
  assert.equal(eDaSpecializzazione(titolo), false);
  assert.equal(specializzazioneDi(mano, lista)?.nodo.id, 4);
  assert.equal(provenienza(mano, lista), "dalla specializzazione di Dardo Arcano, ciclo 1");
  assert.equal(sottoRiga(mano, lista), "dalla specializzazione di Dardo Arcano, ciclo 1");
  // D100: su un nodo fuso il ciclo è quello del nodo
  assert.equal(provenienza(mano, [{ ...dardo, specializzazioni: [{ ...spec, ciclo_nodo: 2 }] }, mano]), "dalla specializzazione di Dardo Arcano, ciclo 2");
  // ogni altra fonte si legge come prima; un'abilità solo sua non dice nulla
  assert.equal(provenienza(titolo, lista), "da Amici dei Draghi");
  assert.equal(sottoRiga(titolo, lista), "da Amici dei Draghi");
  assert.equal(sottoRiga(sua({ id: 11, abilita_id: 72, nome: "Colpo doppio", tipo: "attiva" }), lista), "abilità attiva");
  assert.equal(provenienza(dardo, lista), "");
  // quando vale: lo dice l'abilità, non chi la concede
  assert.equal(testoQuandoVale(mano), "Vale solo usando «Dardo Arcano» o un suo discendente");
  assert.equal(testoQuandoVale(titolo), "Vale sempre");
  assert.equal(testoQuandoVale(dardo), "");
  assert.equal(testoQuandoVale({ ...titolo, vale_usando: undefined }), "");  // il server non lo dice: non si afferma «sempre»
  // il dettaglio di tutte e due le righe: l'abilità dice da dove viene, il nodo dice che cosa concede
  assert.match(dettaglioConosciuta(mano, lista), /dalla specializzazione di Dardo Arcano, ciclo 1/);
  assert.match(dettaglioConosciuta(dardo, lista), /Specializzazione \(grado X, ciclo 1 · concessa da Il Narratore\): concede «Mano ferma» \(passiva\)/);
  assert.deepEqual(abilitaConcessa(spec, lista), { id: 70, nome: "Mano ferma", tipo: "passiva",
    testo: "Quando colpisci, +5 danni da fuoco. · Vale solo usando «Dardo Arcano» o un suo discendente" });
  assert.equal(abilitaConcessa({ ...spec, tipo: "variante" }, lista), null);
  // una specializzazione di prima, non convertita, si legge con ciò che ha
  assert.equal(testoParticolarita({ ...spec, abilita_id: null, mech_testo: "Applica Veleno." }), "Applica Veleno.");
});

test("chiudendo un ciclo si sceglie fra le abilità passive e attive del catalogo, senza altri filtri", () => {
  assert.deepEqual(concedibiliDaSpecializzazione(CATALOGO).map((a) => a.nome), ["Colpo doppio", "Mano ferma", "Tempra"]);
  // nessun rifiuto per ciò che l'abilità porta: PF massimi, una statistica, una difesa, un effetto sempre attivo
  const generale = ab({ id: 74, nome: "Vigore", tipo: "passiva", modificatori: [{ id: 2, bersaglio_tipo: "risorsa_max", statistica_id: null, statistica: null,
    risorsa_id: 21, risorsa: "HP", derivata: null, parametro: null, abilita_id: null, abilita: null, tipo: "somma", effetto: "permanente", valore: 20, testo: "HP max +20" }] });
  assert.equal(concedibiliDaSpecializzazione([...CATALOGO, generale]).some((a) => a.id === 74), true);
  assert.equal(testoAbilita(generale), "Vigore (passiva): HP max +20");
});

// ---------------------------------------------------------------- lo status concede abilità

test("status: comportamenti e numeri si leggono, ricomposti dalle abilità concesse; i gesti rapidi", () => {
  const flags = [{ key: "salta_turno", testo: "Salta il turno", modificatore: true }, { key: "tick_danno", testo: "Subisce danni a inizio turno", modificatore: true },
                 { key: "rimosso_dal_riposo", testo: "Il riposo lo toglie", modificatore: false }];
  const stordito = { comportamenti: ["salta_turno"], flags: ["rimosso_dal_riposo"] } as Pick<StatusCat, "comportamenti" | "flags">;
  assert.deepEqual(comportamentiStatus(stordito, { flags }), ["Salta il turno"]);
  // il server può dire anche quale abilità porta il comportamento
  assert.deepEqual(comportamentiStatus({ comportamenti: [{ v: "salta_turno", nome: "Salta il turno", abilita: "Turno saltato" }], flags: [] }, { flags }),
                   ["Salta il turno («Turno saltato»)"]);
  // un server che non li ricompone ancora: si leggono dai flag di comportamento dello status
  assert.deepEqual(comportamentiStatus({ flags: ["tick_danno", "rimosso_dal_riposo"] }, { flags }), ["Subisce danni a inizio turno"]);
  const riga = { id: 1, bersaglio_tipo: "statistica" as const, statistica_id: 1, statistica: "STR", risorsa_id: null, risorsa: null, derivata: null,
                 parametro: null, abilita_id: null, abilita: null, tipo: "aumenta" as const, effetto: "in_corso" as const, valore: -10, testo: "STR −10%" };
  assert.deepEqual(numeriStatus({ modificatori: [riga], modificatori_ereditati: [{ ...riga, id: 2, testo: "VIT −10%" }] }).map((m) => m.testo), ["VIT −10%", "STR −10%"]);
  assert.deepEqual(numeriStatus({}), []);
  // «aggiungi un comportamento»: le abilità passive che portano un comportamento, tranne quelle già concesse
  const turno = ab({ id: 81, nome: "Turno saltato", tipo: "passiva", flags: ["salta_turno"] });
  const veleno = ab({ id: 82, nome: "Danno a ogni turno", tipo: "passiva", flags: ["tick_danno"] });
  const nomi = { salta_turno: "Salta il turno", tick_danno: "Subisce danni a inizio turno" };
  assert.deepEqual(passiveConComportamento([...CATALOGO, turno, veleno], nomi), [
    { id: 81, nome: "Turno saltato", comportamenti: "Salta il turno" }, { id: 82, nome: "Danno a ogni turno", comportamenti: "Subisce danni a inizio turno" }]);
  assert.deepEqual(passiveConComportamento([turno, veleno], nomi, [81]).map((a) => a.id), [82]);
  // il gesto aggiunge una concessione vincolata di quell'abilità: è una riga come le altre
  assert.deepEqual(righeConcDa([{ ...bozzaConcVuota(), oggetto: "a:81", vincolata: true }]), [{ oggetto_id: 81, vincolata: true, parametri: null }]);
  // il dettaglio dello status dice che cosa concede e che cosa ne viene
  const cat = { status: [], combinazioni: [], turno_secondi: 6, flags, categorie: [], tipi_danno: [], basi: {}, forma: null,
                concedibili: { abilita: [], status: [] } } as SezStatus;
  const s = { id: 3, nome: "Stordito", alias: [], archiviata: false, descrizione: null, parent_id: null, polarita: "cattivo", dispellabile: true,
              categoria: null, durata_suggerita_s: 6, stack_max: null, soglia: null, diventa_id: null, tipo_danno: null, flags: ["rimosso_dal_riposo"],
              flags_propri: ["rimosso_dal_riposo"], propri: {}, comportamenti: ["salta_turno"], modificatori: [riga], modificatori_ereditati: [],
              concessioni: [{ id: 1, fonte_id: 3, oggetto_id: 81, oggetto: "Turno saltato", oggetto_tipo: "abilita", oggetto_sottotipo: "passiva",
                              archiviato: false, vincolata: true, parametri: null, modificatori: [], testo: "Turno saltato (vincolata)" }],
              concessioni_ereditate: [] } as unknown as StatusCat;
  const d = dettaglioStatus(s, cat);
  assert.match(d, /^Concede: Turno saltato$/m);
  assert.match(d, /^• Salta il turno$/m);
  assert.match(d, /^Ai numeri: STR −10%$/m);
  assert.match(d, /^• Il riposo lo toglie$/m);
});

test("una passiva concessa da una fonte che non è uno status prende l'intensità dalla concessione", () => {
  const cat: Concedibili = { abilita: [{ id: 71, nome: "Tempra", tipo: "passiva", x: 10, archiviata: false }], status: [] };
  const b = { ...bozzaConcVuota(), oggetto: "a:71", vincolata: true, valore: "20" };
  assert.equal(erroreConcessioni([b], cat), "");
  assert.deepEqual(righeConcDa([b]), [{ oggetto_id: 71, vincolata: true, parametri: { valore: 20 } }]);
  assert.deepEqual(righeConcDa([{ ...b, grado: "2" }])[0].parametri, { grado: 2, valore: 20 });
  assert.match(erroreConcessioni([{ ...b, valore: "tanto" }], cat), /l'intensità è un numero/);
  // senza intensità il campo non si manda: una riga «dalla fonte» non dà nulla, e la spiegazione lo dice (lo fa il server)
  assert.deepEqual(righeConcDa([{ ...b, valore: "" }]), [{ oggetto_id: 71, vincolata: true, parametri: null }]);
});

// ---------------------------------------------------------------- le parole

test("nessuna stringa dell'interfaccia contiene «passiva generale», «passiva di nodo», «passiva di fine ciclo»", () => {
  const radice = join(dirname(fileURLToPath(import.meta.url)), "..");
  const file: string[] = [join(radice, "index.html")];
  const visita = (dir: string) => {
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const p = join(dir, e.name);
      if (e.isDirectory()) visita(p);
      else if (/\.(tsx?|css|html|json)$/.test(e.name)) file.push(p);
    }
  };
  visita(join(radice, "src"));
  assert.ok(file.length > 50, "i sorgenti dell'interfaccia non si trovano");
  // singolare e plurale, con «di», «del» o «di questo» davanti a «nodo»: nessuna delle tre parole deve tornare,
  // nemmeno in un commento (i commenti diventano suggerimenti e messaggi alla prossima modifica)
  // D113 §2: per un modificatore non si dice «effetto attivo/passivo» né «fonte attiva/passiva», ma «in corso» e
  // «permanente» (le abilità «attive» e «passive» restano parole valide)
  const vietate = /passiv[ae]\s+general[ei]|passiv[ae]\s+d(?:i|el|i\s+questo)\s+nod[oi]|passiv[ae]\s+di\s+fine\s+ciclo|effett[oi]\s+(?:attiv|passiv)[oi]|font[ei]\s+(?:attiv|passiv)[ae]/i;
  const trovate: string[] = [];
  for (const p of file) {
    readFileSync(p, "utf8").split(/\r?\n/).forEach((riga, i) => {
      const m = vietate.exec(riga);
      if (m) trovate.push(`${relative(radice, p)}:${i + 1}: «${m[0]}»`);
    });
  }
  assert.deepEqual(trovate, []);
  // la regola trova davvero ciò che cerca
  for (const frase of ["crea una passiva generale", "La passiva di nodo", "la passiva del nodo per questo ciclo", "Passive di fine ciclo", "passive generali",
                       "un effetto attivo prevale", "Effetti passivi", "fonte attiva", "fonti passive"]) {
    assert.match(frase, vietate);
  }
  for (const frase of ["abilità passiva", "abilità attiva", "Specializzazione di fine ciclo", "passiva: vale sempre", "effetto in corso",
                       "effetto permanente", "Effetto dell'abilità attiva", "la fonte, attiva"]) assert.doesNotMatch(frase, vietate);
});
