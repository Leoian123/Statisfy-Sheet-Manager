// D513: la conferma nella pagina (lib/conferma.ts, mostrata da components/Conferme.tsx) al posto di window.confirm.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { ascolta, conferma, domandaAperta, rispondi, tasto } from "../src/lib/conferma.ts";

test("D513: «Sì» risolve vero, «No» falso, e la domanda si chiude", async () => {
  const visti: (string | null)[] = [];
  const smetti = ascolta(() => visti.push(domandaAperta()?.testo ?? null));
  const p = conferma("Eliminare «Spada»?\nNon si annulla.");
  assert.equal(domandaAperta()?.testo, "Eliminare «Spada»?\nNon si annulla.", "il testo resta com'è, a capo compreso");
  rispondi(true);
  assert.equal(await p, true);
  assert.equal(domandaAperta(), null);
  const q = conferma("Togliere?");
  rispondi(false);
  assert.equal(await q, false);
  smetti();
  assert.deepEqual(visti, ["Eliminare «Spada»?\nNon si annulla.", null, "Togliere?", null]);
});

test("D513: Esc vale «No»; gli altri tasti e Esc senza domanda non fanno niente", async () => {
  assert.equal(tasto("Escape"), false, "nessuna domanda aperta");
  const p = conferma("Archiviare?");
  assert.equal(tasto("Enter"), false);
  assert.ok(domandaAperta());
  assert.equal(tasto("Escape"), true);
  assert.equal(await p, false);
  assert.equal(domandaAperta(), null);
});

test("D513: una domanda nuova chiude quella aperta con «No»", async () => {
  const prima = conferma("Prima?");
  const seconda = conferma("Seconda?");
  assert.equal(await prima, false);
  assert.equal(domandaAperta()?.testo, "Seconda?");
  rispondi(true);
  assert.equal(await seconda, true);
  rispondi(true);  // nessuna domanda: niente
});

test("D513: nel frontend non restano conferme del browser", () => {
  const src = fileURLToPath(new URL("../src", import.meta.url));
  const file = (d: string): string[] => readdirSync(d).flatMap((n) => {
    const p = join(d, n);
    return statSync(p).isDirectory() ? file(p) : /\.tsx?$/.test(n) ? [p] : [];
  });
  const native = file(src).filter((p) => /(window\.|[^\w.])confirm\(/.test(readFileSync(p, "utf-8").replace(/function confirm\(/g, "")));
  assert.deepEqual(native, []);
});
