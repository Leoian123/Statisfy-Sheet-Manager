import { test } from "node:test";
import assert from "node:assert/strict";
import {
  albero, altriPortatori, alternativeDa, antenati, chiavePortatore, daChiave, dettaglioIstanza, discendenti, genitoriPossibili,
  inCategoria, opzioniCategorie, percorso, quantita, requisitiTesto, slotTesto,
  occultaDa, testoOcculta,
} from "../src/lib/oggetti.ts";
import type { CategoriaOggetto, DefinizioneOggetto } from "../src/api/oggetti.ts";
import type { IstanzaOggetto } from "../src/api/types.ts";

const cat = (id: number, nome: string, genitori: number[] = []): CategoriaOggetto =>
  ({ id, nome, descrizione: "", alias: [], genitori, figli: 0, oggetti: 0, archiviata: false });
// Equipaggiamento → Armi → {Armi magiche}; Reliquie; «Armi leggendarie» sotto Armi e Reliquie (D160)
const C = [cat(1, "Equipaggiamento"), cat(2, "Armi", [1]), cat(3, "Armi magiche", [2]), cat(4, "Reliquie"), cat(5, "Armi leggendarie", [2, 4])];

test("una categoria con più genitori ha come antenati tutte le vie, contate una volta (D160)", () => {
  assert.deepEqual([...antenati(5, C)].sort(), [1, 2, 4]);
  assert.deepEqual([...antenati(1, C)], []);
});

test("fra i genitori possibili non ci sono la categoria stessa né le sue discendenti (niente cicli)", () => {
  assert.deepEqual(genitoriPossibili(2, C).map((c) => c.id), [1, 4]);
  assert.equal(genitoriPossibili(null, C).length, C.length);
});

test("il percorso segue il primo genitore fino alla radice", () => {
  assert.equal(percorso(3, C), "Equipaggiamento › Armi › Armi magiche");
  assert.equal(percorso(4, C), "Reliquie");
});

test("gli slot sono alternative di insiemi: due mani è un'alternativa di due slot, l'anello due alternative", () => {
  const defs = [{ key: "manoPrincipale" as const, label: "Mano principale", side: "bottom" as const },
    { key: "manoSecondaria" as const, label: "Mano secondaria", side: "bottom" as const }];
  assert.equal(slotTesto([["manoPrincipale", "manoSecondaria"]], defs), "Mano principale + Mano secondaria");
  assert.equal(slotTesto([["anello1"], ["anello2"]]), "anello1 oppure anello2");
  assert.deepEqual(alternativeDa([["testa"], [], ["collo"]]), [["testa"], ["collo"]]);
});

test("i requisiti si leggono per codice, col livello prima", () => {
  const o = { livello_richiesto: 70, requisiti: [{ statistica_id: 2, codice: "DEX", valore: 300 }] } as DefinizioneOggetto;
  assert.equal(requisitiTesto(o), "Livello 70 · DEX 300");
  assert.equal(requisitiTesto({ livello_richiesto: null, requisiti: [] } as unknown as DefinizioneOggetto), "");
});

// ---------------------------------------------------------------- pacchetto C

test("l'albero mette una categoria con più genitori sotto ciascuno, alla pari (D160)", () => {
  const righe = albero(C);
  assert.deepEqual(righe.map((r) => [r.cat.nome, r.livello]), [
    ["Equipaggiamento", 0], ["Armi", 1], ["Armi leggendarie", 2], ["Armi magiche", 2], ["Reliquie", 0], ["Armi leggendarie", 1],
  ]);
  assert.equal(new Set(righe.map((r) => r.chiave)).size, righe.length);  // la via distingue le due righe
  const sottoArmi = righe.find((r) => r.cat.id === 5 && r.livello === 2)!;
  assert.deepEqual(sottoArmi.anche, ["Reliquie"]);
  assert.equal(righe.find((r) => r.cat.id === 2)!.figli, 2);
});

test("senza archiviate chi stava solo sotto un'archiviata sale fra le radici; un ciclo non blocca", () => {
  const arch = C.map((c) => (c.id === 1 ? { ...c, archiviata: true } : c));
  assert.deepEqual(albero(arch).filter((r) => r.livello === 0).map((r) => r.cat.nome), ["Armi", "Reliquie"]);
  assert.equal(albero(arch, true)[0].cat.nome, "Equipaggiamento");
  const ciclo = [cat(1, "A", [2]), cat(2, "B", [1]), cat(3, "C")];
  assert.deepEqual(albero(ciclo).map((r) => r.cat.nome), ["C"]);  // nessuna radice nel ciclo: nessuna riga, nessun giro infinito
});

test("la tendina delle categorie è rientrata e ciascuna compare una volta", () => {
  const o = opzioniCategorie(C);
  assert.deepEqual(o.map((x) => x.id), [1, 2, 5, 3, 4]);
  assert.equal(o.find((x) => x.id === 5)!.label, "    Armi leggendarie");
});

test("filtrare per categoria comprende le sotto categorie, per ogni via", () => {
  assert.deepEqual([...discendenti(2, C)].sort(), [2, 3, 5]);
  const def = (id: number, categorie: number[]) => ({ id, categorie });
  const tutti = [def(10, [3]), def(11, [5]), def(12, [4]), def(13, [])];
  assert.deepEqual(inCategoria(tutti, 1, C).map((o) => o.id), [10, 11]);
  assert.deepEqual(inCategoria(tutti, 4, C).map((o) => o.id), [11, 12]);  // la leggendaria sta anche sotto Reliquie
  assert.equal(inCategoria(tutti, null, C).length, 4);
});

test("una quantità è un intero da 1 al massimo", () => {
  assert.equal(quantita(" 3 ", 10), 3);
  assert.equal(quantita("0", 10), null);
  assert.equal(quantita("11", 10), null);
  assert.equal(quantita("2,5", 10), null);
  assert.equal(quantita("", 10), null);
});

test("i portatori: per tipo, senza quello di partenza; la chiave va e torna", () => {
  const tutti = { pg: [{ id: 1, nome: "Kelvin" }], npc: [{ id: 1, nome: "Marta" }], creatura: [{ id: 7, nome: "Lupo #1" }] };
  assert.deepEqual(altriPortatori(tutti, { tipo: "pg", id: 1 }).map(chiavePortatore), ["npc:1", "creatura:7"]);
  assert.deepEqual(daChiave("creatura:7"), { tipo: "creatura", id: 7 });
  assert.equal(daChiave("pg:x"), null);
  assert.equal(daChiave("mostro:1"), null);
});

test("il dettaglio di una copia dice quantità, dati e id", () => {
  const x = { id: 9, oggetto_id: 2, nome: "Freccia", descrizione: "", quantita: 30, durabilita: null, durabilita_max: null, alternativa: null,
    indossata: [], impilabile: true, peso: 0.1, valore: null, categorie: [], archiviato: false } as IstanzaOggetto;
  const t = dettaglioIstanza(x);
  assert.match(t, /^Freccia ×30/);
  assert.match(t, /Peso 0,1 kg/);
  assert.match(t, /Copia n\. 9/);
  assert.doesNotMatch(t, /Valore|Durabilità/);  // vuoto = non definito: non si mostra
});

test("D714: quanto è nascosto uno status su una copia", () => {
  assert.equal(occultaDa("tutti", ""), 0);
  assert.equal(occultaDa("nessuno", "20"), null);
  assert.equal(occultaDa("lettura", " 20 "), 20);
  for (const n of ["", "0", "1,5", "venti"]) assert.equal(occultaDa("lettura", n), undefined);
  assert.match(testoOcculta({ occulta: 20, vista: false }), /Lettura 20 · chi ce l'ha non lo sa/);
  assert.match(testoOcculta({ occulta: null, vista: true }), /nessuno · chi ce l'ha lo vede/);  // chi ce l'ha messo
});
