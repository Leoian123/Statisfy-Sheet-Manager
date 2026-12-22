/* D449: l'editor delle fasce del backlash, per il Master. Per ogni fascia (uno status del catalogo, trovato dal flag)
   la soglia di gravità (una regola) e ciò che fa quando avviene: il lancio (1 a segno, 0 fallisce, in mezzo ridotto),
   il danno a chi lancia (× la gravità), se chi lancia resta inerme. Si salva tutto insieme; il server rifiuta con il
   motivo e non scrive nulla a metà. */
import { useEffect, useState } from "react";
import { backlashApi, type FasciaBacklash } from "../api/backlash";
import { sogliaFuoriOrdine } from "../lib/fasce";
import { useBusy } from "../lib/useCharacter";
import { InlineError } from "./Status";
import { Win } from "./Win";
import { useToast } from "./Toast";

export function FasceBacklashWin() {
  const [fasce, setFasce] = useState<FasciaBacklash[] | null>(null);
  const [bozza, setBozza] = useState<FasciaBacklash[] | null>(null);
  const { busy, error, run } = useBusy();
  const toast = useToast();
  useEffect(() => {
    let alive = true;
    run(() => backlashApi.fasce()).then((r) => { if (alive && r) { setFasce(r.fasce); setBozza(r.fasce); } });
    return () => { alive = false; };
  }, [run]);
  if (!fasce || !bozza) return error ? <Win title="Fasce del backlash"><InlineError message={error} /></Win> : null;

  const cambia = (k: string, f: (x: FasciaBacklash) => FasciaBacklash) => setBozza((b) => (b ?? []).map((x) => (x.chiave === k ? f(x) : x)));
  const ordine = sogliaFuoriOrdine(bozza);
  const fuori = bozza.find((f) => Number.isNaN(f.soglia ?? 0) || f.effetto.lancio < 0 || f.effetto.lancio > 1 || f.effetto.danno < 0 || Number.isNaN(f.effetto.lancio) || Number.isNaN(f.effetto.danno));
  const avviso = ordine ?? (fuori ? `Fascia ${fuori.chiave}: una soglia, lancio da 0 a 1, danno da 0 in su.` : null);
  const diverse = bozza.filter((b, i) => JSON.stringify(b) !== JSON.stringify(fasce[i]));
  async function salva() {
    const res = await run(() => backlashApi.imposta(diverse.map((b) => ({
      chiave: b.chiave, ...(b.soglia != null ? { soglia: b.soglia } : {}), ...(b.status_id != null ? { effetto: b.effetto } : {}),
    }))));
    if (res) { setFasce(res.fasce); setBozza(res.fasce); toast("BACKLASH", [`${diverse.length === 1 ? "Fascia salvata" : `${diverse.length} fasce salvate`}.`]); }
  }
  const num = (v: string) => (v.trim() === "" ? NaN : Number(v));

  return (
    <Win title="Fasce del backlash">
      <InlineError message={error ?? avviso} />
      <table className="small" style={{ width: "100%" }}>
        <thead>
          <tr>
            <th style={{ textAlign: "left" }}>Fascia</th>
            <th title="La gravità più alta della fascia: sopra, la fascia dopo">Fino a gravità</th>
            <th title="1 va a segno, 0 fallisce, in mezzo va a segno ridotto">Lancio</th>
            <th title="Il danno a chi lancia è la gravità × questo">Danno ×</th>
            <th title="Chi lancia resta inerme">Inerme</th>
          </tr>
        </thead>
        <tbody>
          {bozza.map((f) => (
            <tr key={f.chiave} title={f.status_id == null ? "Nessuno status ha il flag di questa fascia" : `Lo status: ${f.status}`}>
              <td>{f.status ?? f.chiave}{!f.scritto ? <span className="xs muted"> (neutra)</span> : null}</td>
              <td>{f.soglia_regola ? (
                <input className="input" type="number" min={0} step="any" style={{ width: 70 }} value={Number.isNaN(f.soglia as number) ? "" : f.soglia ?? ""} disabled={busy}
                  onChange={(e) => cambia(f.chiave, (x) => ({ ...x, soglia: num(e.target.value) }))} />
              ) : <span className="muted">oltre</span>}</td>
              <td><input className="input" type="number" min={0} max={1} step={0.05} style={{ width: 60 }} value={Number.isNaN(f.effetto.lancio) ? "" : f.effetto.lancio}
                disabled={busy || f.status_id == null} onChange={(e) => cambia(f.chiave, (x) => ({ ...x, effetto: { ...x.effetto, lancio: num(e.target.value) } }))} /></td>
              <td><input className="input" type="number" min={0} step="any" style={{ width: 60 }} value={Number.isNaN(f.effetto.danno) ? "" : f.effetto.danno}
                disabled={busy || f.status_id == null} onChange={(e) => cambia(f.chiave, (x) => ({ ...x, effetto: { ...x.effetto, danno: num(e.target.value) } }))} /></td>
              <td style={{ textAlign: "center" }}><input type="checkbox" checked={f.effetto.a_terra} disabled={busy || f.status_id == null}
                onChange={(e) => cambia(f.chiave, (x) => ({ ...x, effetto: { ...x.effetto, a_terra: e.target.checked } }))} /></td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="row" style={{ gap: 6, marginTop: 6 }}>
        <button type="button" className="btn primary xs" disabled={busy || !diverse.length || !!avviso} onClick={salva}>Salva</button>
        <button type="button" className="btn ghost xs" disabled={busy || !diverse.length} onClick={() => setBozza(fasce)}>Annulla</button>
      </div>
    </Win>
  );
}
