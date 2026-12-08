// D504: i difetti del tavolo del 7 dicembre, la parte di lib (Prossimamente, l'ora mostrata da novità e registri).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { VoceCalendario } from "../src/api/calendario.ts";
import { impostaCalendari, oraDelMondo, oraMostrata, testoBreve, type Calendario } from "../src/lib/calendario.ts";
import { inVista } from "../src/lib/vistaCalendario.ts";

const casi = JSON.parse(readFileSync(new URL("./calendario.casi.json", import.meta.url), "utf-8")) as { calendari: Calendario[] };

const voce = (chiave: string, genere: string, stato: string, quando: VoceCalendario["quando"] = "futuro") =>
  ({ chiave, genere, stato, quando, ora: 0, fine: null, dato: { tipo: "x", id: 1 }, testo: chiave, entita: [],
     data: { secondi: 0, testo: "", date: [] }, data_fine: null }) as unknown as VoceCalendario;

test("D504: «Prossimamente» lascia fuori le scadenze di un finale raggiunto o scaduto, e il passato", () => {
  const voci = [voce("a", "scadenza", "raggiunto"), voce("b", "scadenza", ""), voce("c", "scadenza", "scaduto"),
    voce("d", "missione", "aperta"), voce("e", "evento", "", "passato"), voce("f", "innesco", "scaduto")];
  assert.deepEqual(inVista(voci, 6).map((v) => v.chiave), ["b", "d", "f"]);
  assert.deepEqual(inVista(voci, 1).map((v) => v.chiave), ["b"]);
});

test("D504: l'ora del mondo in breve e l'ora vera al passaggio; senza ora del mondo, l'ora vera", () => {
  impostaCalendari(casi.calendari.slice(0, 2));
  const ora = 100 * 86400 + 12 * 3600 + 2 * 60;
  assert.equal(testoBreve(ora), "11 Quarto mese · 12:02");
  assert.equal(oraDelMondo(ora), "12:02");
  const iso = "2026-12-08T10:15:00+00:00";
  const o = oraMostrata(ora, iso);
  assert.equal(o.testo, "11 Quarto mese · 12:02");
  assert.match(o.title, /^Ora vera: /);
  const stretta = oraMostrata(ora, iso, undefined, true);
  assert.equal(stretta.testo, "12:02");
  assert.match(stretta.title, /^11 Quarto mese · 12:02 · Ora vera: /);
  assert.equal(oraMostrata(null, iso, () => "VERA").testo, "VERA");
  impostaCalendari([]);
  assert.equal(testoBreve(ora), "Giorno 100 · 12:02");
  assert.equal(oraDelMondo(ora), "12:02");
});
