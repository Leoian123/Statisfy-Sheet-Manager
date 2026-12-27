/* Che cosa insegna un oggetto, fino a che grado (D699) e quanto è difficile capirlo (D702), nella scheda dell'oggetto del catalogo (solo Master). Chi ha già
   l'abilità a quel grado ha finito l'oggetto, e la sua routine che lo studia si ferma. Si salva a parte. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { insegnaApi, type InsegnaRiga } from "../../api/oggettoInsegna";
import type { DefinizioneOggetto, SezOggetti } from "../../api/oggetti";
import { romano, voc } from "../../lib/vocabolari";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { Win } from "../Win";

type Bozza = { k: number; abilita: string; grado: string; difficolta: string };
const SALGONO = ["skill", "incantesimo", "miracolo"];
let prossima = 1;
const daRiga = (r: InsegnaRiga): Bozza => ({ k: prossima++, abilita: String(r.abilita_id), grado: String(r.grado_max), difficolta: r.difficolta != null ? String(r.difficolta) : "" });

export function InsegnaOggetto({ ogg, dati }: { ogg: DefinizioneOggetto | null; dati?: SezOggetti }) {
  return (
    <Win title="Che cosa insegna" className="ogg-insegna">
      {ogg ? <Editor key={ogg.id} ogg={ogg} dati={dati} />
        : <p className="small muted">Salva l'oggetto: poi qui si scrive che cosa insegna e fino a che grado.</p>}
    </Win>
  );
}

function Editor({ ogg, dati }: { ogg: DefinizioneOggetto; dati?: SezOggetti }) {
  const toast = useToast();
  const [righe, setRighe] = useState<Bozza[] | null>(null);
  const [salvate, setSalvate] = useState<InsegnaRiga[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    insegnaApi.di(ogg.id).then((r) => { if (vivo) { setSalvate(r.insegna); setRighe(r.insegna.map(daRiga)); } },
      (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [ogg.id]);
  if (!righe) return err ? <InlineError message={err} /> : <p className="small muted">Carico…</p>;
  const set = (k: number, p: Partial<Bozza>) => setRighe(righe.map((r) => (r.k === k ? { ...r, ...p } : r)));
  const opzioni = (mia: string) => {
    const altre = new Set(righe.map((r) => r.abilita).filter((a) => a !== mia));
    const o = (dati?.concedibili?.abilita ?? []).filter((a) => SALGONO.includes(a.tipo) && !altre.has(String(a.id)) && (!a.archiviata || String(a.id) === mia))
      .map((a) => ({ value: String(a.id), nome: a.nome, dettaglio: a.tipo }));
    const c = salvate.find((x) => String(x.abilita_id) === mia);
    return c && !o.some((x) => x.value === mia) ? [...o, { value: mia, nome: c.abilita, dettaglio: "" }] : o;
  };
  const manca = righe.some((r) => !r.abilita) ? "Scegli l'abilità di ogni riga."
    : righe.some((r) => r.difficolta.trim() && !(Number(r.difficolta) > 0)) ? "La difficoltà è un numero sopra 0, oppure vuota." : null;
  async function salva() {
    if (manca || !righe) return;
    setBusy(true); setErr(null);
    try {
      const r = await insegnaApi.imposta(ogg.id, righe.map((x) => ({ abilita_id: Number(x.abilita), grado_max: Number(x.grado),
        difficolta: x.difficolta.trim() ? Number(x.difficolta) : null })));
      setSalvate(r.insegna); setRighe(r.insegna.map(daRiga));
      toast("CATALOGO", [`«${ogg.nome}»: salvato che cosa insegna.`]);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <div className="stack ab-largo">
      <p className="xs muted">Chi arriva a quel grado ha finito l'oggetto: la routine con cui lo studia si ferma. Vuoto: non finisce mai.
        La difficoltà si confronta con la Comprensione di chi legge più il suo grado nell'abilità: più è alta, meno si capisce e meno punti si propongono. Vuota: nessun punto proposto.</p>
      {righe.map((r, i) => (
        <div key={r.k} className="row" style={{ flexWrap: "wrap", gap: 6 }}>
          <SceltaRicerca label={`Riga ${i + 1}: abilità che insegna`} vuota="Scegli l'abilità" value={r.abilita} opzioni={opzioni(r.abilita)}
            onChange={(v) => set(r.k, { abilita: v })} />
          <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4, whiteSpace: "nowrap" }}>fino al grado
            <select className="input" value={r.grado} disabled={busy} aria-label={`Riga ${i + 1}: fino a che grado`} onChange={(e) => set(r.k, { grado: e.target.value })}>
              {gradiFino(Number(r.grado)).map((g) => <option key={g} value={g}>{romano(g)}</option>)}
            </select>
          </label>
          <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4, whiteSpace: "nowrap" }}>difficoltà
            <input className="input num" type="number" min={0} step="any" style={{ width: 90 }} value={r.difficolta} disabled={busy} placeholder="non detta"
              aria-label={`Riga ${i + 1}: quanto è difficile`} onChange={(e) => set(r.k, { difficolta: e.target.value })} />
          </label>
          <button type="button" className="btn ghost xs icon" disabled={busy} aria-label={`Togli la riga ${i + 1}`} onClick={() => setRighe(righe.filter((x) => x.k !== r.k))}>×</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost" disabled={busy} onClick={() => setRighe([...righe, { k: prossima++, abilita: "", grado: "3", difficolta: "" }])}>＋ Abilità</button>
        <button type="button" className="btn" disabled={busy || !!manca} title={manca ?? undefined} onClick={salva}>Salva che cosa insegna</button>
      </div>
      <InlineError message={err} />
    </div>
  );
}

/** I gradi fra cui scegliere: quelli del server, e quello già scritto se è più alto. */
function gradiFino(scritto: number): number[] {
  const n = Math.max(voc().romani.length - 1, scritto);
  return Array.from({ length: n }, (_, i) => i + 1);
}
