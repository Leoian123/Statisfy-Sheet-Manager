import { test } from "node:test";
import assert from "node:assert/strict";
import { erroreModuloInvito, giorniValidi, linkInvito, scadenza } from "../src/lib/invito.ts";

test("D487: il link intero dall'indirizzo del sito e dal percorso", () => {
  assert.equal(linkInvito("https://statisfy.example", "/invito/abc"), "https://statisfy.example/invito/abc");
  assert.equal(linkInvito("http://localhost:5173/", "/invito/abc"), "http://localhost:5173/invito/abc");
  assert.equal(linkInvito("http://x", "invito/abc"), "http://x/invito/abc");
});

test("D487: i giorni di validità come il server (1–30, interi)", () => {
  assert.equal(giorniValidi("7"), 7);
  assert.equal(giorniValidi(" 30 "), 30);
  assert.equal(giorniValidi("1"), 1);
  for (const bad of ["0", "31", "-1", "2.5", "", "sette"]) assert.equal(giorniValidi(bad), null, bad);
});

test("D487: il modulo dell'invito usa le regole degli account e chiede la password due volte", () => {
  const ok = { username: "sara", password: "frecce-nel-vento", password2: "frecce-nel-vento" };
  assert.equal(erroreModuloInvito(ok), null);
  assert.match(erroreModuloInvito({ ...ok, username: "ab" }) ?? "", /^Nome utente:/);
  assert.match(erroreModuloInvito({ ...ok, password: "corta", password2: "corta" }) ?? "", /^Password: Almeno 8/);
  assert.match(erroreModuloInvito({ ...ok, username: "martina1", password: "martina1", password2: "martina1" }) ?? "", /uguale al nome utente/);
  assert.equal(erroreModuloInvito({ ...ok, password2: "frecce-nel-vent" }), "Le due password non coincidono.");
});

test("D487: la scadenza in parole", () => {
  const now = Date.parse("2026-12-07T12:00:00+00:00");
  assert.equal(scadenza("2026-12-14T12:00:00+00:00", now), "scade tra 7 g");
  assert.equal(scadenza("2026-12-07T17:30:00+00:00", now), "scade tra 5 h");
  assert.equal(scadenza("2026-12-07T12:10:00+00:00", now), "scade tra pochi minuti");
  assert.equal(scadenza("2026-12-07T11:00:00+00:00", now), "scaduto");
  assert.equal(scadenza("", now), "");
});
