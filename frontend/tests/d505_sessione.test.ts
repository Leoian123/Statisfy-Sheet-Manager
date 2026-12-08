import { test } from "node:test";
import assert from "node:assert/strict";
import {
  AVVISO_PRIMA_S, RINNOVO_DOPO_S, claimDi, daRinnovare, erroreModuloRientro, minutiAllaScadenza, stessoUtente,
} from "../src/lib/sessione.ts";

const b64url = (o: unknown) => Buffer.from(JSON.stringify(o)).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const tok = (p: Record<string, unknown>) => `${b64url({ alg: "HS256", typ: "JWT" })}.${b64url(p)}.firma`;

test("D505: i claim del token si leggono, un token rotto no", () => {
  const c = claimDi(tok({ sub: "3", iat: 100, exp: 700, sid: "s1", jti: "j" }));
  assert.deepEqual(c, { sub: "3", iat: 100, exp: 700, sid: "s1" });
  assert.equal(claimDi(tok({ sub: "3", iat: 100, exp: 700, jti: "j" }))?.sid, "j"); // token di prima di D505
  for (const bad of [null, "", "a.b", "a.%%%.c", tok({ sub: "1" })]) assert.equal(claimDi(bad), null, String(bad));
});

test("D505: si rinnova dopo un'ora, solo se l'utente ha fatto qualcosa dopo il token, mai se è scaduto", () => {
  const c = { sub: "1", iat: 1000, exp: 1000 + 7 * 86400, sid: "s" };
  assert.equal(daRinnovare(c, 1000 + RINNOVO_DOPO_S - 1, 2000), false); // troppo presto
  assert.equal(daRinnovare(c, 1000 + RINNOVO_DOPO_S, 2000), true);
  assert.equal(daRinnovare(c, 1000 + RINNOVO_DOPO_S, 900), false); // nessun gesto dopo il token: il polling non conta
  assert.equal(daRinnovare(c, c.exp, c.exp), false); // scaduto: decide il login
  assert.equal(daRinnovare(null, 5000, 5000), false);
});

test("D505: l'avviso compare negli ultimi 10 minuti, con i minuti che restano", () => {
  const c = { sub: "1", iat: 0, exp: 10_000, sid: "s" };
  assert.equal(minutiAllaScadenza(c, 10_000 - AVVISO_PRIMA_S - 1), null);
  assert.equal(minutiAllaScadenza(c, 10_000 - AVVISO_PRIMA_S), 10);
  assert.equal(minutiAllaScadenza(c, 10_000 - 61), 2);
  assert.equal(minutiAllaScadenza(c, 10_000 - 5), 1);
  assert.equal(minutiAllaScadenza(c, 10_000), null);
});

test("D505: un rinnovo dello stesso utente in un'altra scheda non ricarica, un altro utente sì", () => {
  const a = tok({ sub: "4", iat: 1, exp: 2 }), a2 = tok({ sub: "4", iat: 5, exp: 9 }), b = tok({ sub: "5", iat: 1, exp: 2 });
  assert.equal(stessoUtente(a, a2), true);
  assert.equal(stessoUtente(a, b), false);
  assert.equal(stessoUtente(a, null), false);
});

test("D505: il modulo di rientro usa le regole delle password e la chiede due volte", () => {
  assert.equal(erroreModuloRientro("luca", "una-frase-nuova", "una-frase-nuova"), null);
  assert.match(erroreModuloRientro("luca", "corta", "corta") ?? "", /^Password:/);
  assert.match(erroreModuloRientro("luca12345", "luca12345", "luca12345") ?? "", /nome utente/);
  assert.equal(erroreModuloRientro("luca", "una-frase-nuova", "altra-frase-x"), "Le due password non coincidono.");
});
