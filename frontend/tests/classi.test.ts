import { test } from "node:test";
import assert from "node:assert/strict";
import type { ClasseDef, ContenutoVoce, ContestoVoce } from "../src/api/classi.ts";
import { contenutoVoceFinale, dettaglioClasse, ereditatiTesto, erroreModuloVoce, moduloVoceDa, motivoNonDareClasse, possibiliMadri,
         riconosci, testoRisultatoVoce } from "../src/lib/classi.ts";

const k = (id: number, nome: string, parent_id: number | null = null, extra: Partial<ClasseDef> = {}): ClasseDef => ({
  id, nome, descrizione: "", parent_id, madre: null, rarita: null, rarita_nome: "", scelta_creazione: false, alias: [], stato: "definita",
  abbozzo: false, archiviata: false, equip_iniziale: [], concessioni: [],
  ereditati: { concessioni: [] }, possessori: [], ...extra,
});
const LISTA = [k(1, "Guerriero"), k(2, "Berserker", 1), k(3, "Furioso", 2), k(4, "Mago"), k(5, "Vecchia", null, { archiviata: true })];

test("la madre di una classe non è lei né una sua specializzazione, e le archiviate non si propongono", () => {
  assert.deepEqual(possibiliMadri(LISTA, 1).map((x) => x.nome), ["Mago"]);
  assert.deepEqual(possibiliMadri(LISTA, 2).map((x) => x.nome), ["Guerriero", "Mago"]);
  assert.deepEqual(possibiliMadri(LISTA, null).map((x) => x.nome), ["Guerriero", "Berserker", "Furioso", "Mago"]);
  assert.deepEqual(possibiliMadri(LISTA, 4, 5).map((x) => x.nome), ["Guerriero", "Berserker", "Furioso", "Vecchia"]);
});

test("un testo scritto è una voce che c'è già (anche con un altro nome) oppure una voce nuova", () => {
  const scelte = [{ id: 7, nome: "Umano", alias: ["Umana", "Umani"] }, { id: 8, nome: "Faro della Civiltà" }];
  assert.deepEqual(riconosci("  UMANA ", scelte), { id: 7, nome: "Umano" });
  assert.deepEqual(riconosci("faro della civilta", scelte), { id: 8, nome: "Faro della Civiltà" });
  assert.deepEqual(riconosci(" Mezzo   elfo ", scelte), { nuovo: "Mezzo elfo" });
  assert.equal(riconosci("   ", scelte), null);
});

test("il dettaglio di una classe dice la madre, se si sceglie alla creazione e ciò che eredita", () => {
  const tempra = { id: 9, oggetto_id: 3, oggetto: "Tempra", oggetto_tipo: "abilita", vincolata: true, parametri: null,
                   testo: "Tempra (finché ha la fonte)", modificatori: [] } as unknown as ClasseDef["concessioni"][number];
  const c = k(2, "Berserker", 1, { madre: "Guerriero", scelta_creazione: true, abbozzo: true, ereditati: { concessioni: [tempra] } });
  const t = dettaglioClasse(c);
  assert.match(t, /abbozzo/);
  assert.match(t, /Specializzazione di Guerriero/);
  assert.match(t, /Si può scegliere creando un personaggio/);
  assert.doesNotMatch(dettaglioClasse(k(1, "Guerriero")), /creando un personaggio/);
  // D83: una classe non ha flag; dalle madri vengono solo le concessioni vincolate
  assert.equal(ereditatiTesto(c), "Dalle classi madri: Tempra (finché ha la fonte)");
  assert.equal(ereditatiTesto(k(1, "Guerriero")), "");
});

test("una classe già acquisita o archiviata non si dà", () => {
  assert.equal(motivoNonDareClasse({ id: 1 }, [{ classe_id: 2 }]), "");
  assert.match(motivoNonDareClasse({ id: 2 }, [{ classe_id: 2 }]), /già/);
  assert.match(motivoNonDareClasse({ id: 5, archiviata: true }, []), /Archiviata/);
});

test("la richiesta si ritocca collegandola a una voce che c'è già o cambiando la voce nuova", () => {
  const proposta: ContenutoVoce = { tipo: "classe", nome: "Uomo-drago", descrizione: "", pg_id: 3, livello: 40 };
  const ctx: ContestoVoce = { tipo: "classe", righe: [], avviso: "", voci: [{ id: 9, nome: "Dragonide" }], classi: [] };
  const m = moduloVoceDa(proposta);
  assert.deepEqual(m, { via: "nuova", voceId: null, nome: "Uomo-drago", descrizione: "", parentId: null });
  assert.equal(erroreModuloVoce(m, proposta, ctx), "");
  assert.match(erroreModuloVoce({ ...m, nome: "dragonide" }, proposta, ctx), /c'è già/);
  assert.match(erroreModuloVoce({ ...m, via: "esistente" }, proposta, ctx), /Scegli/);
  assert.match(erroreModuloVoce({ ...m, via: "esistente", voceId: 9 }, { ...proposta, pg_id: null }, ctx), /rifiuta/);
  // collegata: solo l'id della voce, lo stesso personaggio e lo stesso livello; nessun nome
  assert.deepEqual(contenutoVoceFinale(proposta, { ...m, via: "esistente", voceId: 9 }), { tipo: "classe", pg_id: 3, livello: 40, voce_id: 9 });
  assert.deepEqual(contenutoVoceFinale(proposta, { ...m, nome: " Uomo  drago ", descrizione: " x ", parentId: 1 }),
                   { tipo: "classe", pg_id: 3, livello: 40, nome: "Uomo drago", descrizione: "x", parent_id: 1 });
  // una razza non ha né livello né madre
  assert.deepEqual(contenutoVoceFinale({ tipo: "razza", nome: "X", pg_id: 3 }, { ...m, nome: "Y" }), { tipo: "razza", pg_id: 3, nome: "Y", descrizione: "" });
});

test("il risultato di una richiesta accettata si legge", () => {
  assert.equal(testoRisultatoVoce({ tipo: "razza", nome: "Gnomo", creata: true, pg: null, note: [] }), "Nasce nel catalogo la razza «Gnomo».");
  assert.equal(testoRisultatoVoce({ tipo: "classe", nome: "Mago", creata: false, pg: "Kelvin", note: ["Kelvin riceve «Dardo»."] }),
               "Vale la classe «Mago»: Kelvin la riceve. Kelvin riceve «Dardo».");
  assert.equal(testoRisultatoVoce(null), "");
});
