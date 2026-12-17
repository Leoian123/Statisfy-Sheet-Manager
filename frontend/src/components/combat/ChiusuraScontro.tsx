/* D408: la chiusura di uno scontro con l'EXP e il bottino. Si apre per il Master appena lo scontro è chiuso: l'EXP
   per i nemici contati (di partenza i caduti; il Master toglie o aggiunge e segna gli inermi, che danno metà), intera o
   divisa, e il bottino nelle borse dei nemici caduti, dato ai PG al tavolo (D406). Una volta sola.
   D506: ogni nemico ha il suo esito (abbattuto, catturato — chi è privo di sensi alla chiusura —, si è arreso,
   fuggito), che il Master cambia. D553: anche «allenamento»; ogni esito vale la parte dell'EXP della sua regola, e
   nomi e parti arrivano dal server (`esiti`). Il bottino dell'incontro della Forgia, alla vittoria, è già dato al
   primo PG: il Master lo cambia o lo lascia all'incontro. */
import { useEffect, useRef, useState } from "react";
import { errorText } from "../../api/client";
import { ricompenseApi, type AnteprimaRicompense, type EsitoNemico } from "../../api/scontri";
import { propostaBottinoIncontro } from "../../lib/bottinoIncontro";
import { InlineError, Loading } from "../Status";
import "../../styles/forge.css";

const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");

export function ChiusuraScontro({ sid, onDone }: { sid: number; onDone: (messaggi: string[]) => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [modo, setModo] = useState<"intera" | "divisa">("intera");
  const [pv, setPv] = useState<AnteprimaRicompense | null>(null);
  const [contati, setContati] = useState<Record<string, boolean>>({});
  const [inermi, setInermi] = useState<Record<string, boolean>>({});
  const [esiti, setEsiti] = useState<Record<string, EsitoNemico | "">>({});
  const [a, setA] = useState<Record<number, number | "">>({});  // istanza_id → PG (vuoto: resta dov'è)
  const [aInc, setAInc] = useState<Record<number, number | ""> | null>(null);  // D553: oggetto_id → PG (vuoto: resta all'incontro)
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);
  useEffect(() => {
    let alive = true;
    ricompenseApi.anteprima(sid, modo).then((r) => {
      if (!alive) return;
      setPv(r);
      setContati((c) => (Object.keys(c).length ? c : Object.fromEntries(r.nemici.map((n) => [n.cid, n.contato]))));
      setEsiti((c) => (Object.keys(c).length ? c : Object.fromEntries(r.nemici.map((n) => [n.cid, n.esito ?? ""]))));
    }).catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, [sid, modo]);

  // D553: vittoria = almeno un nemico contato con un esito che vince (come lo sceglie il Master adesso)
  const vinti = new Set((pv?.esiti ?? []).filter((x) => x.vinto).map((x) => x.esito));
  const vittoria = !!pv && pv.nemici.some((n) => contati[n.cid] && vinti.has((esiti[n.cid] || "abbattuto") as EsitoNemico));
  const inc = aInc ?? (pv ? propostaBottinoIncontro(pv.bottino_incontro, vittoria, pv.destinatari) : {});
  const cambiati = !!pv && pv.nemici.some((n) => !!contati[n.cid] !== n.contato || !!inermi[n.cid] || (esiti[n.cid] || null) !== (n.esito ?? null));

  async function conferma() {
    if (!pv) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await ricompenseApi.assegna(sid, {
        modo, exp: !pv.exp_gia_data,
        nemici: pv.nemici.filter((n) => contati[n.cid]).map((n) => ({ cid: n.cid, inerme: !!inermi[n.cid], ...(esiti[n.cid] ? { esito: esiti[n.cid] as EsitoNemico } : {}) })),
        bottino: [...pv.bottino.filter((x) => a[x.istanza_id]).map((x) => ({ a: Number(a[x.istanza_id]), istanza_id: x.istanza_id })),
          ...pv.bottino_incontro.filter((x) => inc[x.oggetto_id]).map((x) => ({ a: Number(inc[x.oggetto_id]), oggetto_id: x.oggetto_id, quantita: x.quantita }))],
      });
      ref.current?.close();
      onDone(r.messaggi);
    } catch (e) {
      setErr(errorText(e));
      setBusy(false);
    }
  }
  const salta = () => { ref.current?.close(); onDone([]); };

  return (
    <dialog ref={ref} className="fg-dlg" aria-labelledby="cs-dlg-t" onCancel={(e) => { e.preventDefault(); salta(); }}>
      <div className="stack">
        <h2 id="cs-dlg-t" className="fg-dlg-t">Fine dello scontro{pv ? ` «${pv.nome}»` : ""}</h2>
        {!pv ? (err ? <InlineError message={err} /> : <Loading text="Il conto dello scontro…" />) : pv.gia_assegnate ? (
          <p className="small muted">Le ricompense di questo scontro sono già state date.</p>
        ) : (
          <>
            {pv.exp_gia_data ? <p className="small muted">L'incontro della Forgia da cui nasce è già chiuso: l'EXP l'ha data lui.</p> : (
              <>
                <fieldset className="fg-dlg-modes">
                  <legend className="label">Come si assegna l'EXP</legend>
                  <label className="fg-dlg-opt"><input type="radio" name="cs-mode" checked={modo === "intera"} onChange={() => setModo("intera")} />
                    <span><b>Intera</b> <span className="xs muted">ogni PG prende tutta l'EXP, sul suo livello</span></span></label>
                  <label className="fg-dlg-opt"><input type="radio" name="cs-mode" checked={modo === "divisa"} onChange={() => setModo("divisa")} />
                    <span><b>Divisa</b> <span className="xs muted">ognuno la sua parte</span></span></label>
                </fieldset>
                <div className="stack scroll-y" style={{ gap: 2, maxHeight: 180 }}>
                  <span className="label">Nemici che danno EXP</span>
                  {pv.nemici.map((n) => (
                    <div key={n.cid} className="row small" style={{ gap: 8 }}
                      title={n.sconfitto ? "Caduto" : n.uscito ? "Fuggito" : "Ancora in piedi"}>
                      <label className="ab-check"><input type="checkbox" checked={!!contati[n.cid]}
                        onChange={(e) => setContati({ ...contati, [n.cid]: e.target.checked })} /> {n.nome}</label>
                      <span className="xs muted">Lv {n.livello} · {n.rarita}</span>
                      <span className="spacer" />
                      <select className="input xs" style={{ width: "auto", padding: "2px 6px" }} aria-label={`Come è finito ${n.nome}`}
                        title={pv.esiti.map((x) => `${x.nome}: ${nf(x.fattore * 100)}% dell'EXP`).join(" · ")} value={esiti[n.cid] ?? ""}
                        onChange={(e) => {
                          const v = e.target.value as EsitoNemico | "";
                          setEsiti({ ...esiti, [n.cid]: v });
                          if (v) setContati({ ...contati, [n.cid]: true });
                        }}>
                        <option value="">in piedi</option>
                        {pv.esiti.map((x) => <option key={x.esito} value={x.esito}>{x.nome}</option>)}
                      </select>
                      <label className="ab-check xs" title="Un bersaglio inerme o inattivo dà metà EXP">
                        <input type="checkbox" checked={!!inermi[n.cid]} disabled={!contati[n.cid]}
                          onChange={(e) => setInermi({ ...inermi, [n.cid]: e.target.checked })} /> inerme</label>
                    </div>
                  ))}
                </div>
                {pv.exp.length ? (
                  <table className="t fg-dlg-t2">
                    <thead><tr><th>PG</th><th className="num">EXP</th><th>Dopo</th></tr></thead>
                    <tbody>{pv.exp.map((r) => (
                      <tr key={r.pg_id}>
                        <td>{r.nome} <span className="xs muted">Lv {r.livello}</span></td>
                        <td className="num">+{nf(r.pct)}%</td>
                        <td className="small">{r.saliti ? <span className="chip gold">Lv {r.livello_dopo}</span> : null} {nf(r.exp_dopo)}%</td>
                      </tr>
                    ))}</tbody>
                  </table>
                ) : <p className="small muted">Nessun PG ha combattuto.</p>}
                {cambiati && <p className="xs muted">La tabella mostra i nemici caduti; con la tua scelta l'EXP si ricalcola alla conferma.</p>}
              </>
            )}
            <div className="stack scroll-y" style={{ gap: 2, maxHeight: 180 }}>
              <span className="label">Bottino</span>
              {pv.bottino.length ? pv.bottino.map((x) => (
                <div key={x.istanza_id} className="row small" style={{ gap: 8 }} title={`Nella borsa di ${x.da.nome}`}>
                  <span>{x.nome}{x.quantita > 1 ? ` × ${x.quantita}` : ""}</span>
                  <span className="spacer" />
                  <select className="input" style={{ width: "auto", padding: "2px 6px" }} value={a[x.istanza_id] ?? ""}
                    onChange={(e) => setA({ ...a, [x.istanza_id]: e.target.value ? Number(e.target.value) : "" })}>
                    <option value="">resta lì</option>
                    {pv.destinatari.map((d) => <option key={d.id} value={d.id}>a {d.nome}</option>)}
                  </select>
                </div>
              )) : <p className="xs muted">Nessun nemico caduto ha qualcosa in borsa.</p>}
            </div>
            {pv.bottino_incontro.length > 0 && (
              <div className="stack scroll-y" style={{ gap: 2, maxHeight: 180 }}>
                <span className="label" title="Gli oggetti scritti nell'incontro della Forgia: alla vittoria arrivano già dati al primo PG">Bottino dell'incontro</span>
                {!vittoria && <p className="xs muted">Nessun nemico vinto: il bottino resta all'incontro, se non lo dai tu.</p>}
                {pv.bottino_incontro.map((x) => (
                  <div key={x.oggetto_id} className="row small" style={{ gap: 8 }}>
                    <span>{x.nome}{x.quantita > 1 ? ` × ${x.quantita}` : ""}</span>
                    <span className="spacer" />
                    <select className="input" style={{ width: "auto", padding: "2px 6px" }} aria-label={`A chi va ${x.nome}`} value={inc[x.oggetto_id] ?? ""}
                      onChange={(e) => setAInc({ ...inc, [x.oggetto_id]: e.target.value ? Number(e.target.value) : "" })}>
                      <option value="">resta all'incontro</option>
                      {pv.destinatari.map((d) => <option key={d.id} value={d.id}>a {d.nome}</option>)}
                    </select>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
        <InlineError message={pv ? err : null} />
        <div className="row fg-dlg-foot">
          <button type="button" className="btn ghost" disabled={busy} onClick={salta}>Più tardi</button>
          <span className="spacer" />
          {pv && !pv.gia_assegnate && <button type="button" className="btn primary" disabled={busy} onClick={conferma}>Assegna</button>}
        </div>
      </div>
    </dialog>
  );
}
