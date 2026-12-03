import { test } from "node:test";
import assert from "node:assert/strict";
import type { Esemplare } from "../src/api/types.ts";
import { erroreStatSpecie, nomePet, posti, righeStatSpecie, rigaStatistiche, testoControllo, tipEsemplare, valoreAlLivello } from "../src/lib/famigli.ts";

const es = (extra: Partial<Esemplare> = {}): Esemplare => ({
  id: 1, nome: "Celsius", nome_proprio: "Celsius",
  specie: { id: 9, nome: "Topo dei Ghiacci", rarita: "raro", rarita_nome: "Raro", cavalcabile: false, livello_riferimento: 1, abbozzo: true },
  livello: 56, exp_pct: 0, viva: true, descrizione: "Passiva: Aura di gelo",
  statistiche: [{ statistica_id: 3, codice: "VIT", nome: "Vitalità", base: 20, crescita: 4, valore: 350 }],
  risorse: [{ codice: "hp", nome: "Vita", colore: "", valore: 80, massimo: 100 }],
  abilita: [
    { id: null, abilita_id: 5, nome: "Morso glaciale", tipo: "skill", descrizione: "", grado: 1, pct: 0, x: 10, da: "specie" },
    { id: 7, abilita_id: 6, nome: "Mimetismo nella neve", tipo: "skill", descrizione: "", grado: 4, pct: 10, x: 10, da: "sua" },
  ],
  legame_id: 1, maledizioni: [], ...extra,
});

test("D345: base al livello di riferimento più crescita × rarità per ogni livello, mai sotto zero", () => {
  assert.equal(valoreAlLivello(20, 4, 1.5, 5, 1), 44);
  assert.equal(valoreAlLivello(20, 4, 1.5, 1, 1), 20);
  assert.equal(valoreAlLivello(5, -10, 1, 3, 1), 0);
});

test("D350: i posti che restano e il testo del controllo, anche oltre il limite", () => {
  assert.equal(posti({ controllo: 3, legati: 1 }), 2);
  assert.equal(posti({ controllo: 1, legati: 2 }), 0);
  assert.equal(testoControllo({ controllo: 3, legati: 1 }), "1 / 3");
  assert.equal(testoControllo({ controllo: 1, legati: 2 }), "2 / 1 · oltre il limite");
});

test("D344, D346: sulla riga le statistiche, nel tooltip specie, crescita, risorse e abilità della specie e sue", () => {
  const e = es();
  assert.equal(rigaStatistiche(e), "VIT 350");
  const t = tipEsemplare(e);
  assert.match(t, /Topo dei Ghiacci \(Raro\) · specie abbozzo/);
  assert.match(t, /Vitalità 350 \(base 20 al livello 1, \+4\/livello\)/);
  assert.match(t, /Risorse: Vita 80\/100/);
  assert.match(t, /Dalla specie: Morso glaciale/);
  assert.match(t, /Sue: Mimetismo nella neve \(skill, grado 4, 10%\)/);
  assert.match(tipEsemplare(es({ statistiche: [] })), /scala del suo livello/);
});

test("D345: le righe di statistica della specie si controllano prima di mandarle", () => {
  assert.equal(erroreStatSpecie([{ statistica_id: null, base: "1", crescita: "" }]), "Scegli la statistica di ogni riga.");
  assert.equal(erroreStatSpecie([{ statistica_id: 1, base: "1", crescita: "" }, { statistica_id: 1, base: "2", crescita: "" }]), "Una statistica compare due volte.");
  assert.equal(erroreStatSpecie([{ statistica_id: 1, base: "-1", crescita: "" }]), "Il valore di base è un numero da 0 in su.");
  assert.equal(erroreStatSpecie([{ statistica_id: 1, base: "2,5", crescita: "-1" }]), "");
  assert.deepEqual(righeStatSpecie([{ statistica_id: 1, base: "2,5", crescita: "" }]), [{ statistica_id: 1, base: 2.5, crescita: 0 }]);
});

test("D366: il nome che il giocatore dà al suo pet; vuoto torna quello della specie", () => {
  assert.equal(nomePet("  Brina  "), "Brina");
  assert.equal(nomePet("   "), null);
  assert.equal(nomePet("x".repeat(100))?.length, 80);
});

test("D362: le maledizioni del pet nel tooltip, per nome", () => {
  const m = { id: 1, status_id: 3, nome: "Iattura", polarita: "cattivo" as const, durata_s: null, turni: 0, stack: 1, valore: 0,
    descrizione: "", chiave: "", origine_voce_id: null, applicata_at: "", visibile: true, flags: [], effetti: [], concede: [] };
  assert.match(tipEsemplare(es({ maledizioni: [m] })), /Maledizioni: Iattura/);
  assert.doesNotMatch(tipEsemplare(es()), /Maledizioni/);
});
