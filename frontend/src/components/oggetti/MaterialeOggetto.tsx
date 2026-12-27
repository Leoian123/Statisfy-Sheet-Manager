/* Che cosa porta un oggetto quando è un materiale (D705), nella scheda dell'oggetto del catalogo (solo Master). Si somma a
   ogni oggetto fatto con lui, una volta per ogni unità; una riga con un «solo se» una volta per pezzo; un effetto (D724)
   arriva a chi usa l'oggetto. Chi gioca legge una riga solo dopo che gli è riuscita. Si salva a parte. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { materialeApi, type EffettoPassato, type RigaMateriale } from "../../api/materiale";
import type { DefinizioneOggetto, SezOggetti } from "../../api/oggetti";
import { romano, voc } from "../../lib/vocabolari";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { Win } from "../Win";

type Bozza = { k: number; cosa: string; stat: string; abilita: string; valore: string; condizione: boolean; con: string; minimo: string };
let prossima = 1;
const daRiga = (r: RigaMateriale): Bozza => ({ k: prossima++, cosa: r.cosa, stat: r.statistica_id != null ? String(r.statistica_id) : "",
  abilita: r.abilita_id != null ? String(r.abilita_id) : "", valore: String(r.valore), condizione: r.con_materiale_id != null || r.abilita_minimo != null,
  con: r.con_materiale_id != null ? String(r.con_materiale_id) : "", minimo: r.abilita_minimo != null ? String(r.abilita_minimo) : "" });

export function MaterialeOggetto({ ogg, dati }: { ogg: DefinizioneOggetto | null; dati: SezOggetti }) {
  return (
    <Win title="Che cosa porta come materiale">
      {ogg ? <Editor key={ogg.id} ogg={ogg} dati={dati} />
        : <p className="small muted">Salva l'oggetto: poi qui si scrive che cosa dà agli oggetti fatti con lui.</p>}
    </Win>
  );
}

function Editor({ ogg, dati }: { ogg: DefinizioneOggetto; dati: SezOggetti }) {
  const toast = useToast();
  const [righe, setRighe] = useState<Bozza[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    materialeApi.di(ogg.id).then((r) => { if (vivo) setRighe(r.righe.map(daRiga)); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [ogg.id]);
  if (!righe) return err ? <InlineError message={err} /> : <p className="small muted">Carico…</p>;
  const cose = voc().lavoro.righe_materiale;
  const conStat = (cosa: string) => cose.some((c) => c.v === cosa && c.con_statistica);
  const conAbil = (cosa: string) => cose.some((c) => c.v === cosa && c.con_abilita);
  const effetti = (dati.usi ?? []).filter((a) => !a.archiviata).map((a) => ({ value: String(a.id), nome: a.nome }));
  const altri = dati.oggetti.filter((o) => o.id !== ogg.id && !o.archiviata).map((o) => ({ value: String(o.id), nome: o.nome }));
  const set = (k: number, p: Partial<Bozza>) => setRighe(righe.map((r) => (r.k === k ? { ...r, ...p } : r)));
  const numero = (r: Bozza) => Number(r.valore.replace(",", "."));
  const manca = righe.some((r) => conStat(r.cosa) && !r.stat) ? "Scegli la statistica di ogni riga che ne chiede una."
    : righe.some((r) => conAbil(r.cosa) && !r.abilita) ? "Scegli l'effetto di ogni riga che ne porta uno."
    : righe.some((r) => conAbil(r.cosa) && !(numero(r) >= 1)) ? "Un effetto vuole il suo grado, da 1 in su."
    : righe.some((r) => r.condizione && !r.con && !r.minimo) ? "Scrivi quando vale ogni «solo se», o toglilo."
    : righe.some((r) => !r.valore.trim() || !Number.isFinite(numero(r)) || numero(r) === 0) ? "Ogni riga vuole un numero diverso da zero, con il meno se toglie." : null;
  async function salva() {
    if (manca || !righe) return;
    setBusy(true); setErr(null);
    try {
      const r = await materialeApi.imposta(ogg.id, righe.map((x) => ({ cosa: x.cosa, statistica_id: conStat(x.cosa) ? Number(x.stat) : null, abilita_id: conAbil(x.cosa) ? Number(x.abilita) : null, valore: numero(x),
        con_materiale_id: x.condizione && x.con ? Number(x.con) : null, abilita_minimo: x.condizione && x.minimo ? Number(x.minimo) : null })));
      setRighe(r.righe.map(daRiga));
      toast("CATALOGO", [`«${ogg.nome}»: salvato che cosa porta come materiale.`]);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <div className="stack ab-largo">
      <p className="xs muted" title="Una riga con «solo se» conta una volta per pezzo. Un effetto non si scopre lavorando e nessuno ne avvisa chi gioca: lo vede solo il Master.">Si somma a ogni oggetto fatto con questo materiale, una volta per ogni unità usata, se il pezzo riesce. Chi gioca legge una riga solo dopo che gli è riuscita.</p>
      {righe.map((r, i) => (
        <div key={r.k} className="row" style={{ flexWrap: "wrap", gap: 6 }}>
          <select className="input" style={{ width: "auto" }} value={r.cosa} disabled={busy} aria-label={`Riga ${i + 1}: che cosa cambia`} onChange={(e) => set(r.k, { cosa: e.target.value })}>
            {cose.map((c) => <option key={c.v} value={c.v}>{c.nome}</option>)}
          </select>
          {conStat(r.cosa) && <select className="input" style={{ width: "auto", maxWidth: "100%" }} value={r.stat} disabled={busy} aria-label={`Riga ${i + 1}: quale statistica`} onChange={(e) => set(r.k, { stat: e.target.value })}>
            <option value="">— statistica —</option>
            {dati.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
          </select>}
          {conAbil(r.cosa) && <div style={{ flex: "1 1 180px", minWidth: 0 }}><SceltaRicerca opzioni={effetti} value={r.abilita} label={`Riga ${i + 1}: quale effetto`} placeholder="Quale abilità…" onChange={(v) => set(r.k, { abilita: v })} /></div>}
          <input className="input num" style={{ width: 90 }} value={r.valore} disabled={busy} placeholder={conAbil(r.cosa) ? "grado" : "+5 o -2"} aria-label={`Riga ${i + 1}: ${conAbil(r.cosa) ? "a che grado" : "di quanto"}`} onChange={(e) => set(r.k, { valore: e.target.value })} />
          {!r.condizione && <button type="button" className="btn ghost xs" disabled={busy} title="Vale solo con un altro materiale nello stesso pezzo, o da un certo grado di chi lo fa" onClick={() => set(r.k, { condizione: true })}>solo se…</button>}
          <button type="button" className="btn ghost xs icon" disabled={busy} aria-label={`Togli la riga ${i + 1}`} onClick={() => setRighe(righe.filter((x) => x.k !== r.k))}>×</button>
          {r.condizione && <div className="row" style={{ flexWrap: "wrap", gap: 6, flexBasis: "100%", paddingLeft: 12 }}>
            <span className="xs muted">solo se c'è</span>
            <div style={{ flex: "1 1 160px", minWidth: 0 }}><SceltaRicerca opzioni={altri} value={r.con} label={`Riga ${i + 1}: solo con quale materiale`} placeholder="un altro materiale…" onChange={(v) => set(r.k, { con: v })} /></div>
            <select className="input" style={{ width: "auto" }} value={r.minimo} disabled={busy} aria-label={`Riga ${i + 1}: da che grado`} onChange={(e) => set(r.k, { minimo: e.target.value })}>
              <option value="">a ogni grado</option>
              {Array.from({ length: 10 }, (_, g) => <option key={g + 1} value={g + 1}>dal grado {romano(g + 1)}</option>)}
            </select>
            <button type="button" className="btn ghost xs" disabled={busy} onClick={() => set(r.k, { condizione: false, con: "", minimo: "" })}>vale sempre</button>
          </div>}
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost" disabled={busy} onClick={() => setRighe([...righe, { k: prossima++, cosa: cose[0]?.v ?? "", stat: "", abilita: "", valore: "", condizione: false, con: "", minimo: "" }])}>＋ Riga</button>
        <button type="button" className="btn" disabled={busy || !!manca} title={manca ?? undefined} onClick={salva}>Salva che cosa porta</button>
      </div>
      <InlineError message={err} />
    </div>
  );
}

/** D724: gli effetti che un'opera ha preso dai suoi materiali e passa a chi la usa. Niente se non ne ha. */
export function EffettiDaiMateriali({ ogg }: { ogg: { id: number; nome: string } }) {
  const toast = useToast();
  const [passa, setPassa] = useState<EffettoPassato[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    materialeApi.di(ogg.id).then((r) => { if (vivo) setPassa(r.passa); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [ogg.id]);
  async function togli(x: EffettoPassato) {
    setBusy(true); setErr(null);
    try { setPassa((await materialeApi.togliEffetto(ogg.id, x.abilita_id)).passa); toast("CATALOGO", [`«${ogg.nome}» non passa più «${x.nome}».`]); }
    catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  if (!passa.length && !err) return null;
  return (
    <Win title="Che cosa passa a chi lo usa">
      <div className="row" style={{ flexWrap: "wrap", gap: 6 }} title="Viene dai materiali con cui è stato fatto. Chi gioca non ne è avvisato">
        {passa.map((x) => <span key={x.abilita_id} className="chip">{x.nome} {romano(x.grado)} <button type="button" className="btn ghost xs icon" disabled={busy} aria-label={`Togli ${x.nome}`} onClick={() => void togli(x)}>×</button></span>)}
      </div>
      <InlineError message={err} />
    </Win>
  );
}
