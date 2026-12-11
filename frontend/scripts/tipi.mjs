// Genera `src/api/generated/tipi.ts` dai modelli di risposta del backend (D530): `npm run tipi`.
// Legge `openapi.json`, che scrive il backend: `.venv\Scripts\python -m scripts.openapi_json` da `backend/`.
// Il file generato non si scrive a mano; tests/tipi_generati.test.ts fallisce se resta indietro.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import openapiTS, { astToString } from "openapi-typescript";

const qui = (f) => new URL(`../${f}`, import.meta.url);
export const TIPI = qui("src/api/generated/tipi.ts");

const INTESTAZIONE = `// Generato da \`npm run tipi\` (frontend/scripts/tipi.mjs) dai modelli di backend/app/risposte (D530).
// Non si scrive a mano: si cambia il modello, si lancia \`python -m scripts.openapi_json\` da backend/ e poi \`npm run tipi\`.
/** Ciò che il server manda, per nome del modello: \`Risposte["Character"]\`. */
export type Risposte = components["schemas"];
`;

export async function genera() {
  const contratto = JSON.parse(readFileSync(qui("openapi.json"), "utf8"));
  // solo i modelli: quale rotta ne manda quale lo dicono le chiamate di src/api
  const ast = await openapiTS({ ...contratto, paths: {} }, { defaultNonNullable: false });
  const testo = astToString(ast).replace(/^export (type paths|type webhooks|type \$defs|type operations) = [^;]+;\n/gm, "");
  return `${INTESTAZIONE}${testo}`;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  writeFileSync(TIPI, await genera());
  console.log(`Scritto ${fileURLToPath(TIPI)}`);
}
