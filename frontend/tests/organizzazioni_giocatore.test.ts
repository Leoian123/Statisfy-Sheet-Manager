import { test } from "node:test";
import assert from "node:assert/strict";
import type { OrganizzazionePg, ReputazionePg } from "../src/api/organizzazioniGiocatore.ts";
import {
  barraReputazione, dettaglioOrganizzazione, dettaglioReputazione, gruppiReputazione, haDettagli, ordinaOrganizzazioni,
  testoMembro, testoOrganizzazioniCompatto, testoValore,
} from "../src/lib/organizzazioniGiocatore.ts";

const rep = (id: string, tipo: ReputazionePg["bersaglio"]["tipo"], nome: string, extra: Partial<ReputazionePg> = {}): ReputazionePg => ({
  id, bersaglio: { tipo, id: Number(id), nome }, valore: 0, portata: 10, fascia: "Neutrale", prossima_fascia: null,
  scope: tipo === "npc" ? "PNG" : tipo === "dio" ? "Dio" : "Associazione", ...extra,
});

const org = (id: number, nome: string, tipo: string, flag: string[] = [], extra: Partial<OrganizzazionePg> = {}): OrganizzazionePg => ({
  id, nome, tipo: { id: id * 10, nome: tipo, flag }, archiviata: false, rango: null, ...extra,
});

test("il valore con il segno", () => {
  assert.equal(testoValore(7), "+7");
  assert.equal(testoValore(-3), "−3");
  assert.equal(testoValore(0), "0");
  assert.equal(testoValore(12000), "+12.000");
});

test("la reputazione si raggruppa per tipo di bersaglio (organizzazioni, PNG, dei) e per nome", () => {
  const g = gruppiReputazione([
    rep("1", "dio", "Luxor"), rep("2", "npc", "Marta"), rep("3", "organizzazione", "Valeria"),
    rep("4", "organizzazione", "Gilda dei Conciatori"), rep("5", "npc", "Ålvaro"), rep("6", "", "Sconosciuto"),
  ]);
  assert.deepEqual(g.map((x) => x.titolo), ["Organizzazioni", "PNG", "Dei", "Altro"]);
  assert.deepEqual(g[0].righe.map((r) => r.bersaglio.nome), ["Gilda dei Conciatori", "Valeria"]);
  assert.deepEqual(g[1].righe.map((r) => r.bersaglio.nome), ["Ålvaro", "Marta"]);
  assert.deepEqual(gruppiReputazione([rep("1", "npc", "Marta")]).map((x) => x.titolo), ["PNG"]);
});

test("la barra centrata sullo zero resta dentro la scala", () => {
  assert.deepEqual(barraReputazione(5, 10), { left: 50, width: 25, positiva: true });
  assert.deepEqual(barraReputazione(-20, 10), { left: 0, width: 50, positiva: false });
  assert.equal(barraReputazione(3, 0), null);
});

test("il dettaglio dice la portata e la fascia successiva (scelta 4260)", () => {
  const t = dettaglioReputazione(rep("1", "npc", "Marta", { valore: -7, fascia: "Ostile", prossima_fascia: { nome: "Diffidente", da: -6 } }));
  assert.match(t, /Marta \(PNG\)/);
  assert.match(t, /Ostile · −7/);
  assert.match(t, /Scala da −10 a \+10/);
  assert.match(t, /Prossima fascia: Diffidente da −6 \(manca 1\)/);
  assert.match(dettaglioReputazione(rep("1", "npc", "Marta", { valore: 2, fascia: "Amico", prossima_fascia: { nome: "Venerato", da: 6 } })), /mancano 4/);
  assert.match(dettaglioReputazione(rep("1", "npc", "Marta", { valore: 10, fascia: "Venerato" })), /fascia più alta/);
  assert.match(dettaglioReputazione(rep("1", "npc", "Marta", { portata: 0 })), /Nessuna scala/);
});

test("le organizzazioni: il party prima, i regni dopo, le archiviate in fondo", () => {
  const list = [
    org(1, "Valeria", "Regno", ["cittadinanza"]), org(2, "Archiviata", "Associazione", [], { archiviata: true }),
    org(3, "Casa Orsini", "Casato"), org(4, "I Lupi", "Party", ["esclusiva", "viaggiano_insieme"]),
    org(5, "Lanterne di Valeria", "Gilda di giocatori", ["esclusiva"], { rango: { id: 1, nome: "Diplomatico" } }),
  ];
  assert.deepEqual(ordinaOrganizzazioni(list).map((o) => o.id), [4, 3, 5, 1, 2]);
  const { testo, altre } = testoOrganizzazioniCompatto(list);
  assert.equal(testo, "I Lupi · Casa Orsini");
  assert.equal(altre, 3);
  assert.equal(testoOrganizzazioniCompatto([list[4]]).testo, "Lanterne di Valeria (Diplomatico)");
  assert.equal(testoOrganizzazioniCompatto([]).altre, 0);
});

test("il dettaglio di un'organizzazione: tipo e rango, niente storia né inneschi (ipotesi 7)", () => {
  assert.equal(dettaglioOrganizzazione(org(5, "Lanterne", "Gilda di giocatori", [], { rango: { id: 1, nome: "Diplomatico" } })),
    "Lanterne\nTipo: Gilda di giocatori\nRango: Diplomatico");
  assert.equal(dettaglioOrganizzazione(org(2, "Vecchia", "Associazione", [], { archiviata: true })),
    "Vecchia (archiviata)\nTipo: Associazione\nSenza rango");
});

test("scelta 4280: il capo e gli altri membri nel dettaglio; il regno non li elenca", () => {
  const marta = { tipo: "npc" as const, id: 7, nome: "Marta", rango: { id: 1, nome: "Arcialchimista" } };
  const eric = { tipo: "pg" as const, id: 2, nome: "Eric", rango: null };
  assert.equal(testoMembro(marta), "Marta (Arcialchimista, PNG)");
  assert.equal(testoMembro(eric), "Eric");
  const torre = org(3, "Torre", "Associazione", [], { descrizione: "", capo: marta, membri: [marta, eric] });
  assert.equal(dettaglioOrganizzazione(torre), "Torre\nTipo: Associazione\nSenza rango\nCapo: Marta (Arcialchimista, PNG)\nAltri membri: 2");
  assert.equal(haDettagli(torre), true);
  const regno = org(1, "Valeria", "Regno", ["cittadinanza"], { descrizione: "", capo: null, membri: null });
  assert.equal(haDettagli(regno), false);
  assert.equal(dettaglioOrganizzazione(regno), "Valeria\nTipo: Regno\nSenza rango");
  assert.equal(haDettagli({ ...regno, descrizione: "Il regno del sud" }), true);
  assert.equal(dettaglioOrganizzazione(org(4, "Sola", "Associazione", [], { membri: [] })), "Sola\nTipo: Associazione\nSenza rango\nNessun altro membro");
});
