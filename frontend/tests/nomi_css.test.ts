// I nomi delle classi non devono sembrare pubblicità: gli ad blocker nascondono per nome (`.ad-root`, `.ad-main`…), e
// il 29/12/2026 la pagina Amministrazione spariva un secondo dopo essersi mostrata.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const SRC = new URL("../src", import.meta.url);

test("nessuna classe ha un nome che un ad blocker nasconde", () => {
  const trovati: string[] = [];
  for (const f of readdirSync(SRC, { recursive: true, encoding: "utf8" })) {
    if (!/\.(tsx|css)$/.test(f)) continue;
    const testo = readFileSync(new URL(join("src", f).replaceAll("\\", "/"), new URL("../", import.meta.url)), "utf8");
    for (const m of testo.matchAll(/(?<![\w-])(ads?|advert|adv|banner|sponsor)[-_][a-z][\w-]*/gi)) trovati.push(`${f}: ${m[0]}`);
  }
  assert.deepEqual(trovati, []);
});
