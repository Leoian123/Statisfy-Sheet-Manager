import { test } from "node:test";
import assert from "node:assert/strict";
import type { DioDef, DominioDef } from "../src/api/catalogo.ts";
import { dettaglioDio, originario, propostaArchivio } from "../src/lib/catalogo.ts";

const dom = (id: number, nome: string, genitore_id: number | null, dio: string, archiviata = false): DominioDef => ({
  id, nome, alias: [], archiviata, descrizione: "", genitore_id, genitore: "", dio_id: null, dio,
});
const dio = (id: number, nome: string, dominio_id: number, dominio: string, archiviata = false): DioDef => ({
  id, nome, alias: [], archiviata, chiave: nome.toLowerCase(), dominio_id, dominio, epiteto: "", tono: "", ambito: "",
  voti: [], affini: [], statistiche: [], concessioni: [], devoti: [],
});
const domini = [dom(1, "Luce", null, "Luxor"), dom(2, "Sole", 1, "Solaria")];
const luxor = dio(10, "Luxor", 1, "Luce"), solaria = dio(11, "Solaria", 2, "Sole");

test("D155: è originario il dio il cui dominio non deriva da nessuno, lo dice l'albero", () => {
  assert.equal(originario(luxor, domini), true);
  assert.equal(originario(solaria, domini), false);
  assert.match(dettaglioDio(luxor, {}, domini), /Dominio: Luce \(originario\)/);
  assert.doesNotMatch(dettaglioDio(solaria, {}, domini), /originario/);
});

test("D156: archiviando il dio si propone il suo dominio, e viceversa; nulla se l'altro è già così", () => {
  const p = propostaArchivio("dio", 11, true, [luxor, solaria], domini);
  assert.equal(p?.id, 2);
  assert.match(p!.testo, /Archivi il dio «Solaria»\. Archiviare anche il suo dominio «Sole»\?/);
  const q = propostaArchivio("dominio", 2, true, [luxor, solaria], domini);
  assert.equal(q?.id, 11);
  assert.match(q!.testo, /il suo dio «Solaria»/);
  // l'altro è già archiviato: nessuna proposta
  assert.equal(propostaArchivio("dio", 11, true, [luxor, solaria], [domini[0], dom(2, "Sole", 1, "Solaria", true)]), null);
  // ripristinando: si propone di ripristinare l'altro, se è archiviato
  const r = propostaArchivio("dominio", 2, false, [luxor, dio(11, "Solaria", 2, "Sole", true)], domini);
  assert.equal(r?.id, 11);
  assert.match(r!.testo, /Riporti nel catalogo il dominio «Sole»/);
  // un dominio senza dio
  assert.equal(propostaArchivio("dominio", 99, true, [luxor], domini), null);
});
