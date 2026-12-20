/* D586 — Chi ha incontrato un PNG (solo Master). Gli incontri nascono da soli (lo stesso scontro, un'abilità usata
   l'uno sull'altro); qui il Master aggiunge gli altri con «Presenta» e toglie quelli segnati per sbaglio. Un incontro
   mette il PNG nei Legami del PG; non dice nient'altro su di lui (quello è «Rivela a…»). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { incontriApi, type IncontroPng } from "../../api/legami";
import { useAppData } from "../../auth/AppData";
import { testoBreve } from "../../lib/calendario";

export function Incontrati({ npcId, nome }: { npcId: number; nome: string }) {
  const { chars } = useAppData();
  const [righe, setRighe] = useState<IncontroPng[] | null>(null);
  const [chi, setChi] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setRighe(null);
    setChi("");
    setErr(null);
    incontriApi.di(npcId).then((r) => { if (vivo) setRighe(r); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [npcId]);
  const fai = async (f: () => Promise<IncontroPng[]>) => {
    setBusy(true);
    setErr(null);
    try { setRighe(await f()); setChi(""); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };
  const mancano = (chars ?? []).filter((c) => !righe?.some((r) => r.pg_id === c.id));
  return (
    <div className="stack">
      <span className="label" title="Il PNG compare nei Legami di chi l'ha incontrato. Incontrarlo non rivela nient'altro su di lui (D586)">Chi l'ha incontrato</span>
      {righe && righe.length > 0 && (
        <ul className="lu-list">
          {righe.map((r) => (
            <li key={r.id}>
              <span style={{ flex: 1 }}>{r.pg} <span className="muted small">· {r.come}, {testoBreve(r.ora)}</span></span>
              <button type="button" className="btn ghost" disabled={busy} aria-label={`Togli l'incontro di ${r.pg} con ${nome}`}
                onClick={() => void fai(() => incontriApi.togli(r.id))}>×</button>
            </li>
          ))}
        </ul>
      )}
      {righe && righe.length === 0 && <p className="xs muted">Ancora nessuno.</p>}
      {righe && mancano.length > 0 && (
        <div className="row">
          <select className="input" value={chi} disabled={busy} aria-label={`A chi presentare ${nome}`} onChange={(e) => setChi(e.target.value)}>
            <option value="">A chi lo presenti?</option>
            {mancano.length > 1 && <option value="tutti">A tutti</option>}
            {mancano.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button type="button" className="btn" disabled={busy || !chi}
            onClick={() => void fai(() => incontriApi.presenta(npcId, chi === "tutti" ? mancano.map((c) => c.id) : [Number(chi)]))}>Presenta</button>
        </div>
      )}
      {err && <p className="hint bad" role="alert">{err}</p>}
    </div>
  );
}
