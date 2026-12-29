// D727: l'app installabile. public/sw.js gira qui in un contesto finto, senza browser.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const pubblico = new URL("../public/", import.meta.url);
const leggi = (f: string) => readFileSync(new URL(f, pubblico), "utf-8");
const SITO = "https://tavolo.example";

function avvia(rete: () => Promise<unknown>) {
  const ascolta: Record<string, (e: unknown) => void> = {};
  const self = { addEventListener: (n: string, f: (e: unknown) => void) => { ascolta[n] = f; }, location: { origin: SITO } };
  runInNewContext(leggi("sw.js"), { self, fetch: rete, URL, caches: { match: async (f: string) => `conservato ${f}` } });
  return async (percorso: string, mode: string) => {
    let risposta: Promise<unknown> | undefined;
    ascolta.fetch({ request: { url: SITO + percorso, mode }, respondWith: (r: Promise<unknown>) => { risposta = r; } });
    return risposta;
  };
}

test("server spento: una pagina mostra la schermata offline", async () => {
  assert.equal(await avvia(() => Promise.reject(new Error("rete")))("/diario", "navigate"), "conservato /offline.html");
  for (const status of [502, 503, 504, 530]) {
    assert.equal(await avvia(async () => ({ status }))("/", "navigate"), "conservato /offline.html");
  }
});

test("server acceso: passa la sua risposta, anche se è un errore suo", async () => {
  for (const status of [200, 404, 500]) {
    const r = { status };
    assert.equal(await avvia(async () => r)("/", "navigate"), r);
  }
});

test("le API e i file dell'app non passano dal service worker", async () => {
  const chiedi = avvia(() => Promise.reject(new Error("rete")));
  assert.equal(await chiedi("/api/characters", "cors"), undefined);
  assert.equal(await chiedi("/assets/index.js", "cors"), undefined);
});

test("la descrizione dell'app indica icone che ci sono", () => {
  const m = JSON.parse(leggi("manifest.webmanifest"));
  assert.ok(m.icons.some((i: { purpose?: string }) => i.purpose === "maskable"));
  for (const i of m.icons) {
    const f = new URL(i.src.slice(1), pubblico);
    assert.ok(existsSync(f), i.src);
    const png = readFileSync(f);
    assert.equal(`${png.readUInt32BE(16)}x${png.readUInt32BE(20)}`, i.sizes);
  }
});
