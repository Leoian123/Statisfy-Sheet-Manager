/* Che cosa porta un oggetto quando è un materiale (D705), nella scheda dell'oggetto del catalogo (solo Master). Si somma a
   ogni oggetto fatto con lui, una volta per ogni unità. Chi gioca lo legge solo dopo esserci riuscito. Si salva a parte. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { materialeApi, type RigaMateriale } from "../../api/materiale";
import type { DefinizioneOggetto, SezOggetti } from "../../api/oggetti";
import { voc } from "../../lib/vocabolari";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { Win } from "../Win";

type Bozza = { k: number; cosa: string; stat: string; valore: string };
let prossima = 1;
const daRiga = (r: RigaMateriale): Bozza => ({ k: prossima++, cosa: r.cosa, stat: r.statistica_id != null ? String(r.statistica_id) : "", valore: String(r.valore) });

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
  const set = (k: number, p: Partial<Bozza>) => setRighe(righe.map((r) => (r.k === k ? { ...r, ...p } : r)));
  const numero = (r: Bozza) => Number(r.valore.replace(",", "."));
  const manca = righe.some((r) => conStat(r.cosa) && !r.stat) ? "Scegli la statistica di ogni riga che ne chiede una."
    : righe.some((r) => !r.valore.trim() || !Number.isFinite(numero(r)) || numero(r) === 0) ? "Ogni riga vuole un numero diverso da zero, con il meno se toglie." : null;
  async function salva() {
    if (manca || !righe) return;
    setBusy(true); setErr(null);
    try {
      const r = await materialeApi.imposta(ogg.id, righe.map((x) => ({ cosa: x.cosa, statistica_id: conStat(x.cosa) ? Number(x.stat) : null, valore: numero(x) })));
      setRighe(r.righe.map(daRiga));
      toast("CATALOGO", [`«${ogg.nome}»: salvato che cosa porta come materiale.`]);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <div className="stack ab-largo">
      <p className="xs muted">Si somma a ogni oggetto fatto con questo materiale, una volta per ogni unità usata, se il pezzo riesce. Chi gioca lo legge solo dopo esserci riuscito.</p>
      {righe.map((r, i) => (
        <div key={r.k} className="row" style={{ flexWrap: "wrap", gap: 6 }}>
          <select className="input" style={{ width: "auto" }} value={r.cosa} disabled={busy} aria-label={`Riga ${i + 1}: che cosa cambia`} onChange={(e) => set(r.k, { cosa: e.target.value })}>
            {cose.map((c) => <option key={c.v} value={c.v}>{c.nome}</option>)}
          </select>
          {conStat(r.cosa) && <select className="input" style={{ width: "auto", maxWidth: "100%" }} value={r.stat} disabled={busy} aria-label={`Riga ${i + 1}: quale statistica`} onChange={(e) => set(r.k, { stat: e.target.value })}>
            <option value="">— statistica —</option>
            {dati.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
          </select>}
          <input className="input num" style={{ width: 90 }} value={r.valore} disabled={busy} placeholder="+5 o -2" aria-label={`Riga ${i + 1}: di quanto`} onChange={(e) => set(r.k, { valore: e.target.value })} />
          <button type="button" className="btn ghost xs icon" disabled={busy} aria-label={`Togli la riga ${i + 1}`} onClick={() => setRighe(righe.filter((x) => x.k !== r.k))}>×</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost" disabled={busy} onClick={() => setRighe([...righe, { k: prossima++, cosa: cose[0]?.v ?? "", stat: "", valore: "" }])}>＋ Riga</button>
        <button type="button" className="btn" disabled={busy || !!manca} title={manca ?? undefined} onClick={salva}>Salva che cosa porta</button>
      </div>
      <InlineError message={err} />
    </div>
  );
}
