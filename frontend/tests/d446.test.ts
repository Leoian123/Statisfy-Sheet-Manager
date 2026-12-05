// D447, D448 (l'autore, 05/12): il modulo del Master per un incantesimo dal grimorio (le sfere e il livello si
// scrivono qui) e la specializzazione proposta a parole, che resta nel contenuto deciso.
import { test } from "node:test";
import assert from "node:assert/strict";
import type { ContestoRichiesta } from "../src/api/richiesteAbilita.ts";
import { contenutoFinale, erroreModulo, moduloDa, testoRisultato } from "../src/lib/richiesteAbilita.ts";

const ctx = (p: Partial<ContestoRichiesta> = {}): ContestoRichiesta => ({ tipo: "incantesimo", righe: [], avviso: "", ...p });
const danno = { trigger: { evento: "al_lancio" as const }, bersaglio: { lato: "nemico" as const, forma: "singolo" as const },
                azione: { op: "danno" as const } };

test("D447: dal grimorio il Master scrive sfere, livello e meccanica", () => {
  const parole = { nome: "Lama di vento", descrizione: "Taglia le corde", sfere: [], pg_id: 1, oggetto_istanza_id: 9 };
  const m = moduloDa("incantesimo", parole, ctx({ grimorio: true, sfere: [{ id: 3, nome: "Aer" }] }));
  assert.deepEqual([m.grimorio, m.sfere, m.livello], [true, [], ""]);
  assert.match(erroreModulo("incantesimo", m), /almeno una sfera/);
  assert.match(erroreModulo("incantesimo", { ...m, sfere: [3] }), /livello/);
  const senzaEffetti = { ...m, sfere: [3], livello: "2", mech: { v: 1, tipo: "incantesimo", effetti: [] } as never };
  assert.match(erroreModulo("incantesimo", senzaEffetti), /almeno un effetto/);
  const pronto = { ...senzaEffetti, mech: { v: 1, tipo: "incantesimo", effetti: [danno] } as never };
  assert.equal(erroreModulo("incantesimo", pronto), "");
  const finale = contenutoFinale("incantesimo", parole, pronto);
  assert.deepEqual([finale.sfere, finale.livello_lancio, finale.oggetto_istanza_id], [[{ sfera_id: 3 }], 2, 9]);
  assert.match(testoRisultato("incantesimo", { istanza_id: 5, grimorio: 9 }), /slot del grimorio/);
});

test("D447: una proposta che non viene dal grimorio tiene sfere e livello della proposta", () => {
  const forgia = { nome: "Fiammata", sfere: [{ sfera_id: 1 }], livello_lancio: 3, pg_id: 1 };
  const m = moduloDa("incantesimo", forgia, ctx());
  assert.equal(m.grimorio, false);
  assert.equal(erroreModulo("incantesimo", m), "");
  assert.deepEqual(contenutoFinale("incantesimo", forgia, m).sfere, [{ sfera_id: 1 }]);
});

test("D448: le parole del giocatore restano nella specializzazione decisa", () => {
  const proposta = { istanza_id: 4, contesto_dio: null, proposta: "Colpi fra le maglie" };
  const m = { ...moduloDa("specializzazione", proposta, ctx({ tipo: "specializzazione", nodo_abilita_id: 7 })), abilita_id: 70 };
  assert.equal(contenutoFinale("specializzazione", proposta, m).proposta, "Colpi fra le maglie");
});
