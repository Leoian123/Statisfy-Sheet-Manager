// D524: i vocabolari del motore arrivano dal server; nei test se ne usa la copia di `tests/vocabolari.json`, che un
// test del server (backend/tests/test_d524_vocabolari.py) tiene uguale a `app/vocabolari.py`.
import { readFileSync } from "node:fs";
import { impostaVocabolari, type Vocabolari } from "../src/lib/vocabolari.ts";

impostaVocabolari(JSON.parse(readFileSync(new URL("./vocabolari.json", import.meta.url), "utf-8")) as Vocabolari);
