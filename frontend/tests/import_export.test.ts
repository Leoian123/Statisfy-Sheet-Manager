import { test } from "node:test";
import assert from "node:assert/strict";
import type { Rapporto } from "../src/api/catalogoJson.ts";
import { contatori, nomeFile, nomeTipo, righe, testoApplica } from "../src/lib/importExport.ts";

const rapporto = (extra: Partial<Rapporto> = {}): Rapporto => ({
  applicato: false, modo: "aggiorna",
  contatori: { crea: 1, aggiorna: 1, invariata: 2, salta: 0, errore: 1, abbozzi: 1, non_trovate: 0, regole: 0, combinazioni: 0, errori: 1 },
  voci: [
    { tipo: "status", nome: "Veleno", esito: "invariata", cambia: [], errori: [] },
    { tipo: "classe", nome: "Lama del vespro", esito: "crea", cambia: [], errori: [] },
    { tipo: "talento", nome: "Buono", esito: "errore", cambia: [], errori: ["«rarita»: un testo."] },
    { tipo: "status", nome: "Bruciatura", esito: "aggiorna", cambia: ["descrizione", "righe.voce_flag"], errori: [] },
    { tipo: "razza", nome: "Elfo", esito: "invariata", cambia: [], errori: [] },
  ],
  abbozzi: [{ tipo: "abilita", sottotipo: "attiva", nome: "Passo d'ombra", da: "classe «Lama del vespro»" }],
  non_trovate: [], regole: [], errori: ["talento «Buono»: «rarita»: un testo."],
  ...extra,
});

test("D355: l'anteprima mette prima gli errori, poi le nuove, quelle che cambiano e gli abbozzi; le uguali solo a richiesta", () => {
  const r = righe(rapporto());
  assert.deepEqual(r.map((x) => [x.etichetta, x.testo]), [
    ["Errore", "Talento · Buono"], ["Nuova", "Classe · Lama del vespro"], ["Cambia", "Status · Bruciatura"],
    ["Abbozzo", "Abilità (attiva) · Passo d'ombra"],
  ]);
  assert.equal(righe(rapporto(), true).length, 6);
});

test("D355: il dettaglio sta nel tooltip: errori, campi cambiati, chi rimanda all'abbozzo", () => {
  const r = righe(rapporto());
  assert.equal(r[0].tip, "«rarita»: un testo.");
  assert.equal(r[2].tip, "Cambia: descrizione, righe.voce_flag");
  assert.match(r[3].tip, /nasce abbozzo/);
  assert.match(r[3].tip, /La indica: classe «Lama del vespro»/);
});

test("D355: i contatori mostrano solo ciò che c'è, gli errori sempre", () => {
  assert.deepEqual(contatori(rapporto()).map((c) => `${c.n} ${c.testo}`), ["1 nuove", "1 cambiano", "2 uguali", "1 abbozzi", "1 errore"]);
  const senza = rapporto({ contatori: { ...rapporto().contatori, errori: 0 } });
  assert.equal(contatori(senza).at(-1)?.grave, false);
});

test("D355: il pulsante dice quante modifiche applica; senza nulla da fare lo dice", () => {
  assert.equal(testoApplica(rapporto()), "Applica (3 modifiche)");
  const vuoto = rapporto({ contatori: { crea: 0, aggiorna: 0, invariata: 4, salta: 0, errore: 0, abbozzi: 0, non_trovate: 0, regole: 0, combinazioni: 0, errori: 0 } });
  assert.equal(testoApplica(vuoto), "Niente da applicare");
});

test("D355: il file dell'export si chiama con la data; i tipi hanno il loro nome", () => {
  assert.equal(nomeFile(new Date(2026, 11, 2)), "catalogo-2026-12-02.json");
  assert.equal(nomeTipo("creatura"), "Specie");
  assert.equal(nomeTipo("ignoto"), "ignoto");
});

test("B5: le rarità, derivate e tabelle che ci sono solo nel DB si vedono in fondo, con il loro contatore", () => {
  const r = rapporto({
    contatori: { ...rapporto().contatori, solo_nel_db: 2 },
    solo_nel_db: { rarita: [{ chiave: "mitica", nome: "Mitica" }], tabelle: [{ chiave: "zone_magiche", nome: null }] },
  });
  const rs = righe(r);
  assert.deepEqual(rs.slice(-2).map((x) => [x.esito, x.etichetta, x.testo]), [
    ["solo", "Solo nel DB", "Rarità · Mitica"], ["solo", "Solo nel DB", "Tabella di nomi · zone_magiche"],
  ]);
  assert.ok(contatori(r).some((c) => c.chiave === "solo_nel_db" && c.n === 2));
  assert.ok(!contatori(rapporto()).some((c) => c.chiave === "solo_nel_db"));
});
