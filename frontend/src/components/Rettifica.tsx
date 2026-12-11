/* La rettifica del Master (D225): una risorsa di qualunque portatore portata al numero deciso al tavolo, senza regole
   in mezzo (né scudi né difese), scritta nel registro come «rettifica del Master». Compatta: un pulsante che apre la
   scelta della risorsa e del valore; il dettaglio nel suggerimento. Il giocatore non la vede. */
import type { TipoPortatore } from "../lib/portatori";
import { useState } from "react";
import { errorText } from "../api/client";
import { gestoApi, type Rettificato } from "../api/gesto";
import { nRes } from "../lib/format";

interface Props {
  portatore: { tipo: TipoPortatore; id: number };
  /** Le risorse del portatore: id del catalogo, nome breve, valore e massimo di adesso. */
  risorse: { id: number; nome: string; cur: number; max: number }[];
  onDone?: (out: Rettificato) => void;
}

export function Rettifica({ portatore, risorse, onDone }: Props) {
  const [open, setOpen] = useState(false);
  const [rid, setRid] = useState<number | null>(risorse[0]?.id ?? null);
  const [valore, setValore] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const r = risorse.find((x) => x.id === rid) ?? risorse[0];
  const v = Number(valore);
  const ok = !!r && valore.trim() !== "" && Number.isFinite(v) && v >= 0;

  async function go() {
    if (!ok || !r) return;
    setBusy(true);
    try {
      const out = await gestoApi.rettifica({ portatore, risorsa_id: r.id, valore: v });
      setErr(null); setValore(""); setOpen(false);
      onDone?.(out);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  if (!open) {
    return <button type="button" className="btn ghost tv-mini" onClick={() => setOpen(true)}
      title="Rettifica del Master: porta una risorsa al numero deciso al tavolo, senza scudi né difese">Rettifica</button>;
  }
  return (
    <span className="rett" role="group" aria-label="Rettifica del Master">
      <select className="input" aria-label="Risorsa" value={r?.id ?? ""} onChange={(e) => setRid(Number(e.target.value))}>
        {risorse.map((x) => <option key={x.id} value={x.id}>{x.nome} {nRes(x.cur)}/{nRes(x.max)}</option>)}
      </select>
      <input className="input num" type="number" min={0} inputMode="numeric" aria-label="Nuovo valore" placeholder={r ? nRes(r.cur) : ""}
        value={valore} onChange={(e) => setValore(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") go(); }} />
      <button type="button" className="btn tv-mini" disabled={!ok || busy} onClick={go}>Imposta</button>
      <button type="button" className="btn ghost tv-mini" onClick={() => { setOpen(false); setErr(null); }} aria-label="Chiudi">✕</button>
      {err && <span className="hint bad xs" role="alert">{err}</span>}
    </span>
  );
}
