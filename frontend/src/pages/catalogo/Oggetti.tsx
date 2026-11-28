/* Catalogo → Oggetti e Categorie degli oggetti (solo Master; pacchetto A degli oggetti, revisione 0049).
   Una categoria classifica soltanto (D159) e può stare sotto più categorie (D160). Una definizione di oggetto è una
   voce del catalogo (D163): categorie, slot che occupa (alternative di insiemi di slot), requisiti per id, valore in
   corone (contratto, D161), peso, durabilità massima, se si impila. Da qui il Master dà un oggetto a un PG (D168).
   Editor minimo: le schermate degli oggetti le rifà il pacchetto C. */
import { useState } from "react";
import { errorText } from "../../api/client";
import { oggettiApi, type CategoriaOggetto, type DefinizioneOggetto, type SezOggetti } from "../../api/oggetti";
import type { SlotKey } from "../../api/types";
import { useAppData } from "../../auth/AppData";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scelte, Scheda, altezza, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { OggettoComportamenti } from "../../components/catalogo/OggettoComportamenti";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias, numero } from "../../lib/catalogo";
import { alternativeDa, dettaglioOggetto, genitoriPossibili, percorso, requisitiTesto, slotTesto } from "../../lib/oggetti";

// ---------------------------------------------------------------- categorie

export function CategorieOggetti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(oggettiApi.sezione);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo="Categorie degli oggetti" errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.categorie.find((c) => c.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo="Categorie degli oggetti" voci={dati.categorie} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova categoria"
              vuoto="Nessuna categoria." altro={(c) => [c.descrizione, percorso(c.id, dati.categorie)]}
              riga={(c) => ({
                sotto: [c.genitori.length ? c.genitori.map((g) => dati.categorie.find((x) => x.id === g)?.nome ?? g).join(", ") : "macro categoria",
                  c.figli ? `${c.figli} sotto` : "", c.oggetti ? `${c.oggetti} oggetti` : ""].filter(Boolean).join(" · "),
                dettaglio: [percorso(c.id, dati.categorie), c.descrizione].filter(Boolean).join("\n"),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <ModuloCategoria key={aperta ? `c${aperta.id}-${aperta.archiviata}` : "nuova"} dati={dati} cat={aperta} busy={busy} errore={error} fai={fai}
                             chiudi={() => setScelta(null)} creata={setScelta} />
          : (
            <Win title="Scheda della categoria">
              <p className="small muted">Le categorie classificano soltanto: nessun comportamento dipende da una categoria (D159). Una categoria può stare sotto più categorie (D160).</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function ModuloCategoria({ dati, cat, busy, errore, fai, chiudi, creata }: {
  dati: SezOggetti; cat: CategoriaOggetto | null; busy: boolean; errore: string | null; fai: Fai<SezOggetti>;
  chiudi: () => void; creata: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: cat?.nome ?? "", descrizione: cat?.descrizione ?? "", genitori: (cat?.genitori ?? []).map(String), alias: (cat?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const guasto = !m.nome.trim() ? "Dai un nome alla categoria." : "";
  const possibili = genitoriPossibili(cat?.id ?? null, dati.categorie);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, genitori: m.genitori.map(Number), alias: elencoAlias(m.alias) };
    const r = await fai(() => (cat ? oggettiApi.modificaCategoria(cat.id, corpo) : oggettiApi.creaCategoria(corpo)));
    if (!r) return;
    toast("CATALOGO", [cat ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è fra le categorie degli oggetti.`], { gold: !cat });
    if (!cat && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={cat ? `Scheda · ${cat.nome}` : "Nuova categoria"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" largo>
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <div className="ab-largo scroll-y" style={altezza("220px")}>
          <Scelte legenda="Sta sotto" title="Nessuna = macro categoria. Una categoria può stare sotto più categorie (D160)"
                  opzioni={possibili.map((c) => ({ key: String(c.id), label: c.nome, title: percorso(c.id, dati.categorie) }))}
                  scelte={m.genitori} onChange={(genitori) => set({ genitori })} />
        </div>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!cat} archiviata={!!cat?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => cat && fai(() => oggettiApi.archiviaCategoria(cat.id, !cat.archiviata))} />
      </form>
    </Scheda>
  );
}

// ---------------------------------------------------------------- definizioni

export function Oggetti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(oggettiApi.sezione);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo="Oggetti" errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.oggetti.find((o) => o.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo="Oggetti" voci={dati.oggetti} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuovo oggetto"
              vuoto="Il catalogo degli oggetti è vuoto: crea il primo oggetto."
              altro={(o) => [o.descrizione, ...o.categorie.map((c) => percorso(c, dati.categorie))]}
              riga={(o) => ({
                sotto: [o.categorie.map((c) => dati.categorie.find((x) => x.id === c)?.nome ?? c).join(", "), requisitiTesto(o),
                  o.impilabile ? "si impila" : "", `${o.copie} ${o.copie === 1 ? "copia" : "copie"}`].filter(Boolean).join(" · "),
                dettaglio: dettaglioOggetto(o, dati.categorie, dati.slot),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <ModuloOggetto key={aperto ? `o${aperto.id}-${aperto.archiviata}` : "nuovo"} dati={dati} ogg={aperto} busy={busy} errore={error} fai={fai}
                           chiudi={() => setScelta(null)} creato={setScelta} />
          : (
            <Win title="Scheda dell'oggetto">
              <p className="small muted">Un oggetto è una definizione del catalogo: le copie dei personaggi la indicano per id e la seguono. Bastano id e nome: un campo vuoto vuol dire «non definito».</p>
              <p className="hint">Il valore è in corone ed è solo scritto: il programma non lo legge ancora (D161).</p>
            </Win>
          )}
      </div>
    </div>
  );
}

type Req = { statistica_id: string; valore: string };

function ModuloOggetto({ dati, ogg, busy, errore, fai, chiudi, creato }: {
  dati: SezOggetti; ogg: DefinizioneOggetto | null; busy: boolean; errore: string | null; fai: Fai<SezOggetti>;
  chiudi: () => void; creato: (id: number) => void;
}) {
  const toast = useToast();
  const testoNum = (v: number | null | undefined) => (v == null ? "" : String(v));
  const [m, setM] = useState(() => ({
    nome: ogg?.nome ?? "", descrizione: ogg?.descrizione ?? "", categorie: (ogg?.categorie ?? []).map(String),
    slot: (ogg?.slot ?? []) as SlotKey[][], requisiti: (ogg?.requisiti ?? []).map((r) => ({ statistica_id: String(r.statistica_id), valore: String(r.valore) })) as Req[],
    livello: testoNum(ogg?.livello_richiesto), valore: testoNum(ogg?.valore), peso: testoNum(ogg?.peso), durabilita: testoNum(ogg?.durabilita_max),
    impilabile: ogg?.impilabile ?? false, alias: (ogg?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const num = (v: string) => numero(v);
  const [livello, valore, peso, durabilita] = [num(m.livello), num(m.valore), num(m.peso), num(m.durabilita)];
  const guasto = !m.nome.trim() ? "Dai un nome all'oggetto."
    : [valore, peso].some((x) => x != null && (Number.isNaN(x) || x < 0)) ? "Valore e peso sono numeri da 0 in su, oppure vuoti."
    : [livello, durabilita].some((x) => x != null && (!Number.isInteger(x) || x < 1)) ? "Livello richiesto e durabilità massima sono interi da 1 in su, oppure vuoti."
    : m.requisiti.some((r) => !r.statistica_id || !((numero(r.valore) ?? 0) > 0)) ? "Ogni requisito ha una statistica e un valore maggiore di 0."
    : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, categorie: m.categorie.map(Number), slot: alternativeDa(m.slot),
      requisiti: m.requisiti.map((r) => ({ statistica_id: Number(r.statistica_id), valore: numero(r.valore) ?? 0 })),
      livello_richiesto: livello, valore, peso, durabilita_max: durabilita, impilabile: m.impilabile, alias: elencoAlias(m.alias),
    };
    const r = await fai(() => (ogg ? oggettiApi.modificaOggetto(ogg.id, corpo) : oggettiApi.creaOggetto(corpo)));
    if (!r) return;
    toast("CATALOGO", [ogg ? `«${corpo.nome}» aggiornato: vale subito per chi ne ha una copia.` : `«${corpo.nome}» è nel catalogo.`], { gold: !ogg });
    if (!ogg && r.id != null) creato(r.id);
  }

  const slotOpz = dati.slot.map((s) => ({ key: s.key, label: s.label, title: s.key }));
  return (
    <Scheda titolo={ogg ? `Scheda · ${ogg.nome}` : "Nuovo oggetto"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" largo title="Se lo cambi, le copie lo seguono: l'oggetto è indicato per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <div className="ab-largo scroll-y" style={altezza("200px")}>
          <Scelte legenda="Categorie" title="Classificano soltanto (D159); anche più d'una (D160)"
                  opzioni={dati.categorie.filter((c) => !c.archiviata || m.categorie.includes(String(c.id)))
                    .map((c) => ({ key: String(c.id), label: c.nome, title: percorso(c.id, dati.categorie) }))}
                  scelte={m.categorie} onChange={(categorie) => set({ categorie })} />
        </div>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Ogni alternativa è l'insieme di slot che l'oggetto occupa tutti insieme: un anello ha due alternative di uno slot, un'arma a due mani un'alternativa di due slot">
            Slot · {m.slot.length ? slotTesto(alternativeDa(m.slot), dati.slot) || "—" : "non si indossa"}
          </legend>
          {m.slot.map((alt, i) => (
            <div key={i} className="row">
              <Scelte legenda={`Alternativa ${i + 1}`} opzioni={slotOpz} scelte={alt}
                      onChange={(v) => set({ slot: m.slot.map((a, j) => (j === i ? (v as SlotKey[]) : a)) })} />
              <button type="button" className="btn ghost icon" aria-label={`Togli l'alternativa ${i + 1}`} onClick={() => set({ slot: m.slot.filter((_, j) => j !== i) })}>✕</button>
            </div>
          ))}
          <button type="button" className="btn" onClick={() => set({ slot: [...m.slot, []] })}>＋ Alternativa di slot</button>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Si calcolano e si mostrano; non vietano (D10, D30)">Requisiti</legend>
          <Campo label="Livello" title="Vuoto = nessun requisito di livello">
            <input className="input num" inputMode="numeric" value={m.livello} placeholder="—" onChange={(e) => set({ livello: e.target.value })} />
          </Campo>
          {m.requisiti.map((r, i) => (
            <div key={i} className="row">
              <select className="input" value={r.statistica_id} aria-label="Statistica"
                      onChange={(e) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, statistica_id: e.target.value } : x)) })}>
                <option value="">— statistica —</option>
                {dati.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
              </select>
              <input className="input num" inputMode="decimal" value={r.valore} aria-label="Valore minimo"
                     onChange={(e) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, valore: e.target.value } : x)) })} />
              <button type="button" className="btn ghost icon" aria-label="Togli il requisito" onClick={() => set({ requisiti: m.requisiti.filter((_, j) => j !== i) })}>✕</button>
            </div>
          ))}
          <button type="button" className="btn" onClick={() => set({ requisiti: [...m.requisiti, { statistica_id: "", valore: "" }] })}>＋ Requisito</button>
        </fieldset>
        <Campo label="Valore (corone)" title="Contratto: si scrive ma il programma non lo legge (D161). Vuoto = non definito">
          <input className="input num" inputMode="decimal" value={m.valore} placeholder="non definito" onChange={(e) => set({ valore: e.target.value })} />
        </Campo>
        <Campo label="Peso (kg)" title="Dato mostrato; la regola del carico arriva dopo (D167)">
          <input className="input num" inputMode="decimal" value={m.peso} placeholder="non definito" onChange={(e) => set({ peso: e.target.value })} />
        </Campo>
        <Campo label="Durabilità massima" title="Dato mostrato; quando scende si decide con riparazione e crafting (D167)">
          <input className="input num" inputMode="numeric" value={m.durabilita} placeholder="non definita" onChange={(e) => set({ durabilita: e.target.value })} />
        </Campo>
        <label className="field" title="Le copie dello stesso portatore stanno in una sola istanza con la quantità">
          <span className="label">Si impila</span>
          <input type="checkbox" checked={m.impilabile} onChange={(e) => set({ impilabile: e.target.checked })} />
        </label>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!ogg} archiviata={!!ogg?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => ogg && fai(() => oggettiApi.archiviaOggetto(ogg.id, !ogg.archiviata))} />
      </form>
      {ogg && <OggettoComportamenti key={`b${ogg.id}`} dati={dati} ogg={ogg} busy={busy} fai={fai} />}
      {ogg && !ogg.archiviata && <DaiAPg ogg={ogg} />}
    </Scheda>
  );
}

/** Il Master dà l'oggetto a un PG (D168): le copie di un oggetto che si impila si uniscono alla sua pila. */
function DaiAPg({ ogg }: { ogg: DefinizioneOggetto }) {
  const { chars } = useAppData();
  const toast = useToast();
  const [pg, setPg] = useState("");
  const [q, setQ] = useState("1");
  const [err, setErr] = useState<string | null>(null);
  const quanti = numero(q) ?? 0;
  async function dai() {
    try {
      setErr(null);
      await oggettiApi.dai(ogg.id, "pg", Number(pg), quanti);
      toast("OGGETTI", [`«${ogg.nome}» ×${quanti} a ${chars?.find((c) => c.id === Number(pg))?.name ?? "PG"}.`]);
    } catch (e) {
      setErr(errorText(e));
    }
  }
  return (
    <div className="row" style={{ marginTop: 8 }}>
      <select className="input" value={pg} aria-label="Personaggio" onChange={(e) => setPg(e.target.value)}>
        <option value="">— dai a un PG —</option>
        {(chars ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
      </select>
      <input className="input num" inputMode="numeric" value={q} aria-label="Quantità" style={{ width: 70 }} onChange={(e) => setQ(e.target.value)} />
      <button type="button" className="btn" disabled={!pg || !Number.isInteger(quanti) || quanti < 1} onClick={dai}>Dai</button>
      {err && <span className="hint bad" role="alert">{err}</span>}
    </div>
  );
}
