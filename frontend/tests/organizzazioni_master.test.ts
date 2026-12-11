import { test } from "node:test";
import assert from "node:assert/strict";
import {
  bersaglioDa, bozzaRepMissione, chiaveBersaglio, conSegno, erroreMassimo, erroreRepMissione, erroreRequisiti, erroreRettifica,
  erroreScala, fasceDa, fasciaDi, intero, membroConTipo, ordinaMembri, perTipo, repMissioneDa, requisitiDa, testoEventoReputazione,
  testoFlag, testoPosti, testoRepMissione,
} from "../src/lib/organizzazioniMaster.ts";
import type { MembroOrg } from "../src/api/organizzazioni.ts";

test("D329: le organizzazioni si elencano per tipo, nell'ordine dei tipi; i tipi vuoti non compaiono", () => {
  const tipi = [{ id: 1, nome: "Regno" }, { id: 2, nome: "Party" }, { id: 3, nome: "Casato" }];
  const t = (id: number) => ({ id, nome: tipi.find((x) => x.id === id)?.nome ?? null, flag: [] });
  const orgs = [{ id: 10, tipo: t(2) }, { id: 11, tipo: t(1) }, { id: 12, tipo: t(2) }, { id: 13, tipo: { id: 9, nome: "Torre", flag: [] } }];
  const g = perTipo(orgs, tipi);
  assert.deepEqual(g.map((x) => x.tipo.nome), ["Regno", "Party", "Torre"]);
  assert.deepEqual(g[1].org.map((x) => x.id), [10, 12]);
  assert.equal(testoFlag([]), "nessun flag");
  assert.equal(testoFlag(["esclusiva", "viaggiano_insieme"]), "esclusiva · viaggiano insieme");
});

test("D331: massimo dei membri e requisiti d'ingresso si controllano prima di mandarli", () => {
  assert.equal(erroreMassimo(""), "");
  assert.equal(erroreMassimo("10"), "");
  assert.match(erroreMassimo("0"), /da 1 a 500/);
  assert.match(erroreMassimo("2.5"), /da 1 a 500/);
  assert.equal(erroreRequisiti([{ genere: "livello", voce_id: null, livello: "5" }, { genere: "razza", voce_id: 3, livello: "" }]), "");
  assert.match(erroreRequisiti([{ genere: "livello", voce_id: null, livello: "" }]), /Requisito 1: il livello/);
  assert.match(erroreRequisiti([{ genere: "classe", voce_id: null, livello: "" }]), /Requisito 1: scegli classe/);
  assert.deepEqual(requisitiDa([{ genere: "livello", voce_id: null, livello: "5" }, { genere: "titolo", voce_id: 7, livello: "" }]),
    [{ genere: "livello", livello: 5 }, { genere: "titolo", voce_id: 7 }]);
});

test("D330: i membri si leggono per rango (dal più alto, senza rango in fondo), poi per nome", () => {
  const m = (nome: string, rango: number | null, tipo: MembroOrg["tipo"] = "pg"): MembroOrg =>
    ({ tipo, id: nome.length, nome, rango: rango ? { id: rango, nome: `r${rango}` } : null, entrato_at: null });
  const ranghi = [{ id: 1, ordine: 0 }, { id: 2, ordine: 10 }];
  assert.deepEqual(ordinaMembri([m("Zed", null), m("Bea", 1), m("Ada", 2), m("Ugo", 1)], ranghi).map((x) => x.nome), ["Ada", "Bea", "Ugo", "Zed"]);
  assert.equal(membroConTipo(m("Aldric", null, "npc")), "Aldric (PNG)");
  assert.equal(testoPosti(3, 10), "3/10");
  assert.equal(testoPosti(3, null), "3");
});

test("D334: una scala ha una portata e fasce con nome e inizio distinti, dentro la portata; la fascia emerge dal valore", () => {
  const fasce = [{ nome: "Neutrale", da: "-20" }, { nome: "Ostile", da: "-100" }, { nome: "Amico", da: "20" }];
  assert.equal(erroreScala("100", fasce), "");
  assert.match(erroreScala("0", fasce), /portata/);
  assert.match(erroreScala("100", []), /almeno una fascia/);
  assert.match(erroreScala("10", fasce), /fuori dalla scala \(±10\)/);
  assert.match(erroreScala("100", [...fasce, { nome: "amico", da: "50" }]), /stesso nome/);
  assert.match(erroreScala("100", [{ nome: "", da: "1" }]), /Fascia 1: dalle un nome/);
  const fs = fasceDa(fasce);
  assert.deepEqual(fs.map((f) => f.nome), ["Ostile", "Neutrale", "Amico"]);
  assert.equal(fasciaDi(fs, 0), "Neutrale");
  assert.equal(fasciaDi(fs, 20), "Amico");
  assert.equal(fasciaDi(fs, -500), "Ostile");  // sotto a tutte vale la prima
});

test("D335: la rettifica è di quanto (non zero) o a quale valore; la storia si legge al tavolo", () => {
  assert.equal(intero("+5"), 5);
  assert.equal(intero("−3"), -3);
  assert.equal(intero(""), null);
  assert.equal(intero("1,5"), undefined);
  assert.equal(erroreRettifica("delta", "5"), "");
  assert.match(erroreRettifica("delta", "0"), /zero/);
  assert.equal(erroreRettifica("valore", "0"), "");
  assert.match(erroreRettifica("valore", "x"), /intero/);
  assert.equal(conSegno(5), "+5");
  assert.equal(conSegno(-3), "−3");
  assert.equal(testoEventoReputazione({ bersaglio: { tipo: "npc", id: 1, nome: "Valeria" }, delta: 5, valore: 12, motivo: "salvata la figlia", origine: "missione" }),
    "Valeria: +5 → 12 (missione) — salvata la figlia");
  assert.equal(testoEventoReputazione({ bersaglio: { tipo: "dio", id: 2, nome: "Luxor" }, delta: -2, valore: -2, motivo: "", origine: "master" }), "Luxor: −2 → -2 (rettifica)");
});

test("D333: un bersaglio si indica per id (npc, dio, organizzazione), mai per nome", () => {
  assert.equal(chiaveBersaglio("npc", 3), "npc:3");
  assert.deepEqual(bersaglioDa("organizzazione:7"), { tipo: "organizzazione", id: 7 });
  assert.equal(bersaglioDa("Valeria"), null);
  assert.equal(bersaglioDa("pg:3"), null);
  assert.equal(bersaglioDa(""), null);
});

test("D335: la reputazione di obiettivi e finali va al committente o a un'entità per id, con un valore non zero", () => {
  const b = [{ verso: "committente", valore: "5" }, { verso: "organizzazione:7", valore: "-3" }];
  assert.equal(erroreRepMissione(b), "");
  assert.deepEqual(repMissioneDa(b), [{ verso: "committente", valore: 5 }, { verso: "organizzazione", id: 7, valore: -3 }]);
  assert.match(erroreRepMissione([{ verso: "", valore: "5" }]), /verso chi/);
  assert.match(erroreRepMissione([{ verso: "committente", valore: "0" }]), /diverso da zero/);
  // dal server alla bozza: «regno» e «gruppo» valgono «organizzazione»
  assert.deepEqual(bozzaRepMissione({ verso: "regno", bersaglio: { id: 4, nome: "Valeria" }, valore: 2 }), { verso: "organizzazione:4", valore: "2" });
  assert.deepEqual(bozzaRepMissione({ verso: "committente", bersaglio: null, valore: -1 }), { verso: "committente", valore: "-1" });
  assert.deepEqual(bozzaRepMissione(), { verso: "committente", valore: "" });
  assert.equal(testoRepMissione({ verso: "committente", valore: 5 }), "+5 reputazione verso il committente");
  assert.equal(testoRepMissione({ verso: "npc", bersaglio: { id: 1, nome: "Marta" }, valore: -2 }), "−2 reputazione verso Marta");
});
