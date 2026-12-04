import { test } from "node:test";
import assert from "node:assert/strict";
import type { VoceCalendario } from "../src/api/calendario.ts";
import { data, type Calendario } from "../src/lib/calendario.ts";
import {
  disponi, dopo, finestra, fraQuanto, giornoDi, giorniDi, griglia, limiti, nellaSettimana, settimana, sposta, titolo,
} from "../src/lib/vistaCalendario.ts";

const G = 86400;
// come Aethermoor: 12 mesi da 30 giorni, nessuna settimana; l'orologio a 0 è l'1 del Primo mese 1844
const mesi = ["Primo", "Secondo", "Terzo", "Quarto", "Quinto", "Sesto", "Settimo", "Ottavo", "Nono", "Decimo", "Undicesimo",
  "Dodicesimo"].map((nome, i) => ({ id: i + 1, nome: `${nome} mese`, giorni: 30 }));
const A: Calendario = { id: 1, nome: "Aethermoor", rapporto: { num: 1, den: 1 }, inizio: { anno: 1844, giorno: 0, secondi: 0 },
  settimana_scarto: 0, mesi, settimana: [], ere: [] };
// con una settimana di 7 giorni: l'1 del Primo mese 1844 (orologio 0) è un mercoledì
const nomi = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"];
const scarto = (7 - ((1844 * 360) % 7) + 2) % 7;
const W: Calendario = { ...A, id: 2, nome: "Con settimana", settimana: nomi.map((nome, i) => ({ id: 10 + i, nome })),
  settimana_scarto: scarto };

const voce = (o: Partial<VoceCalendario> & { ora: number }): VoceCalendario => ({
  chiave: `x:${o.ora}:${o.fine ?? ""}`, fine: null, genere: "evento", dato: { tipo: "innesco", id: 1 }, testo: "t", entita: [],
  stato: "", quando: "futuro", data: { secondi: o.ora, testo: "", date: [] }, data_fine: null, ...o,
});

test("passo 4: giorni, limiti e spostamenti nel calendario", () => {
  const g = giornoDi(A, 100 * G + 3600);
  assert.deepEqual(g, { anno: 1844, mese: 3, giorno: 11 });
  assert.deepEqual(limiti(A, g), { da: 100 * G, a: 101 * G });
  assert.deepEqual(dopo(A, { anno: 1844, mese: 11, giorno: 30 }), { anno: 1845, mese: 0, giorno: 1 });
  assert.deepEqual(dopo(A, { anno: 1844, mese: 0, giorno: 1 }, -1), { anno: 1843, mese: 11, giorno: 30 });
  assert.equal(limiti(A, { anno: 1843, mese: 11, giorno: 30 }), null);  // prima dell'apertura
  assert.deepEqual(sposta(A, "mese", g, 1), { anno: 1844, mese: 4, giorno: 11 });
  assert.deepEqual(sposta(A, "agenda", g, -1), dopo(A, g, -30));
  assert.equal(titolo(A, "mese", g), "Quarto mese 1844");
});

test("passo 4: senza settimana del calendario la settimana è di 7 giorni dal primo del mese", () => {
  const g = { anno: 1844, mese: 3, giorno: 11 };
  assert.equal(nellaSettimana(A, g), null);
  assert.deepEqual(settimana(A, g).map((x) => x.giorno), [8, 9, 10, 11, 12, 13, 14]);
  assert.deepEqual(settimana(A, { ...g, giorno: 30 }).map((x) => x.giorno), [29, 30]);  // l'ultima è più corta
  assert.deepEqual(sposta(A, "settimana", { ...g, giorno: 29 }, 1), { anno: 1844, mese: 4, giorno: 1 });
  assert.deepEqual(sposta(A, "settimana", { ...g, giorno: 3 }, -1), { anno: 1844, mese: 2, giorno: 30 });
  assert.equal(titolo(A, "settimana", g), "8–14 Quarto mese 1844");
  const righe = griglia(A, 1844, 3);
  assert.equal(righe.length, 5);
  assert.deepEqual(righe[0].map((c) => c?.giorno), [1, 2, 3, 4, 5, 6, 7]);
  assert.deepEqual(righe[4].map((c) => c?.giorno ?? null), [29, 30, null, null, null, null, null]);
});

test("passo 4: con la settimana del calendario il mese si allinea e la settimana passa i mesi", () => {
  // il giorno della settimana viene dalla stessa lettura di lib/calendario
  for (const ora of [0, 5 * G, 100 * G, 359 * G]) {
    const g = giornoDi(W, ora);
    assert.equal(W.settimana[nellaSettimana(W, g)!].nome, data(W, ora).settimana!.nome);
  }
  const righe = griglia(W, 1844, 0);
  const primo = nellaSettimana(W, { anno: 1844, mese: 0, giorno: 1 })!;
  assert.equal(righe[0].filter((c) => c == null).length, primo);
  assert.equal(righe[0][primo]?.giorno, 1);
  const s = settimana(W, { anno: 1844, mese: 1, giorno: 1 });
  assert.equal(s.length, 7);
  assert.ok(s.every((x) => nellaSettimana(W, x) === s.indexOf(x)));
  const nm = s.map((x) => x.mese);
  if (nellaSettimana(W, { anno: 1844, mese: 1, giorno: 1 })! > 0) assert.ok(nm.includes(0) && nm.includes(1));
});

test("passo 4: le voci nei giorni; chi dura sta all'inizio e alla fine, chi è cominciato prima sopra", () => {
  const g = { anno: 1844, mese: 3, giorno: 11 };
  const giorni = giorniDi(A, "settimana", g);  // 8–14 Quarto mese = orologio dal giorno 97 al 103
  assert.deepEqual(finestra(A, giorni), { da: 97 * G, a: 104 * G - 1 });
  const punto = voce({ ora: 100 * G + 7200 });
  const breve = voce({ ora: 98 * G, fine: 98 * G + 3600 });
  const lunga = voce({ ora: 99 * G, fine: 102 * G + 10 });
  const prima = voce({ ora: 50 * G, fine: 200 * G, quando: "in_corso" });
  const aperta = voce({ ora: 101 * G, quando: "in_corso" });
  const { perGiorno, in_corso } = disponi(A, giorni, [punto, breve, lunga, prima, aperta]);
  assert.deepEqual(in_corso, [prima]);
  assert.deepEqual(perGiorno.get("1844-3-11")!.map((x) => x.come), ["qui"]);
  assert.deepEqual(perGiorno.get("1844-3-9")!.map((x) => [x.voce, x.come]), [[breve, "qui"]]);
  assert.deepEqual(perGiorno.get("1844-3-10")!.map((x) => x.come), ["inizia"]);
  assert.deepEqual(perGiorno.get("1844-3-13")!.map((x) => [x.voce, x.come]), [[lunga, "finisce"]]);
  assert.deepEqual(perGiorno.get("1844-3-12")!.map((x) => [x.voce, x.come]), [[aperta, "inizia"]]);
});

test("passo 4: il conto alla rovescia in tempo di gioco", () => {
  assert.equal(fraQuanto(100 * G, 100 * G + 30), "adesso");
  assert.equal(fraQuanto(103 * G + 4 * 3600, 100 * G), "fra 3 giorni e 4 ore");
  assert.equal(fraQuanto(100 * G, 101 * G), "1 giorno fa");
  assert.equal(fraQuanto(100 * G + 2 * 360 * G + 5 * 3600, 100 * G), "fra 2 anni");
  assert.equal(fraQuanto(100 * G + 90 * 60, 100 * G), "fra 1 ora e 30 minuti");
});
