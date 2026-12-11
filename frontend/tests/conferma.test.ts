// D513: la conferma nella pagina (lib/conferma.ts, mostrata da components/Conferme.tsx) al posto di window.confirm.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { ascolta, chiediTesto, conferma, domandaAperta, rispondi, tasto } from "../src/lib/conferma.ts";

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

test("D513: una domanda di testo risolve ciò che si scrive, anche vuoto; «Annulla», Esc e una domanda nuova danno null", async () => {
  const a = chiediTesto("Una nota (facoltativa):", "Elezioni");
  assert.deepEqual([domandaAperta()?.testo, domandaAperta()?.iniziale], ["Una nota (facoltativa):", "Elezioni"]);
  rispondi("Elezioni del consiglio");
  assert.equal(await a, "Elezioni del consiglio");
  const vuoto = chiediTesto("Nota:");
  assert.equal(domandaAperta()?.iniziale, "", "senza testo di partenza il campo è vuoto, ma è una domanda di testo");
  rispondi("");
  assert.equal(await vuoto, "", "vuoto non è annullato");
  const annullata = chiediTesto("Nota:");
  rispondi(false);
  assert.equal(await annullata, null);
  const esc = chiediTesto("Nota:");
  assert.equal(tasto("Escape"), true);
  assert.equal(await esc, null);
  const chiusa = chiediTesto("Nota:");
  const dopo = conferma("Sicuro?");
  assert.equal(await chiusa, null);
  assert.equal(domandaAperta()?.iniziale, undefined, "una conferma non ha un campo");
  rispondi(true);
  assert.equal(await dopo, true);
});

test("D513: nel frontend non restano conferme né domande del browser", () => {
  const src = fileURLToPath(new URL("../src", import.meta.url));
  const file = (d: string): string[] => readdirSync(d).flatMap((n) => {
    const p = join(d, n);
    return statSync(p).isDirectory() ? file(p) : /\.tsx?$/.test(n) ? [p] : [];
  });
  const native = file(src).filter((p) => /(window\.|[^\w.])(?:confirm|prompt)\(/.test(readFileSync(p, "utf-8").replace(/function confirm\(/g, "")));
  assert.deepEqual(native, []);
});
