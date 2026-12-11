// D530: i tipi generati dai modelli di risposta del backend sono quelli del contratto (`openapi.json`).
import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { genera, TIPI } from "../scripts/tipi.mjs";

const righe = (s: string) => s.replace(/\r\n/g, "\n");

test("src/api/generated/tipi.ts è aggiornato con openapi.json (npm run tipi)", async () => {
  assert.ok(righe(readFileSync(TIPI, "utf8")) === righe(await genera()), "I tipi generati sono vecchi: lancia `npm run tipi` da frontend/.");
});
