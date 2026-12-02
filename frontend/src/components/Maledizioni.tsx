/* Scheda · tab «Maledizioni» (D341–D343): gli status del ramo «Maledizione» che il PG ha addosso. Righe compatte; la
   descrizione intera (con «Bonus:» e «Malus:»), ciò che fa ai numeri e ciò che concede stanno nel tooltip. Il
   giocatore legge soltanto (le nascoste non gli arrivano, D53). Il Master ne dà una scegliendola fra gli status del
   ramo e la toglie: sono le stesse rotte degli status addosso (/api/status), nessun editor in più; le maledizioni
   nuove si scrivono nel catalogo degli status (derivate da «Maledizione»). */
import { useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { statusApi, type StatusDef } from "../api/status";
import type { Character } from "../api/types";
import { maledizioniDelCatalogo, primaRiga, tipMaledizione } from "../lib/maledizioni";
import { InlineError } from "./Status";

interface Props { c: Character; master: boolean; onReload: () => void }

export function MaledizioniPersonaggio({ c, master, onReload }: Props) {
  const lista = c.maledizioni ?? [];
  const [scelte, setScelte] = useState<StatusDef[] | null>(null);
  const [aperto, setAperto] = useState(false);
  const [scelta, setScelta] = useState<number | null>(null);
  const [visibile, setVisibile] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function apri() {
    setAperto(true); setError(null);
    if (scelte) return;
    try {
      const r = await statusApi.catalogo();
      const m = maledizioniDelCatalogo(r.status);
      setScelte(m); setScelta(m[0]?.id ?? null);
    } catch (e) { setError(errorText(e)); }
  }

  async function fai(op: () => Promise<unknown>) {
    setBusy(true); setError(null);
    try { await op(); onReload(); return true; } catch (e) { setError(errorText(e)); return false; } finally { setBusy(false); }
  }

  async function dai() {
    if (scelta == null) return;
    // nessuna durata: una maledizione non ne suggerisce (D342), resta finché non la toglie chi toglie le maledizioni
    if (await fai(() => statusApi.applica("pg", c.id, { status: scelta, perenne: true, ...(visibile ? {} : { visibile: false }) }))) {
      setAperto(false); setVisibile(true);
    }
  }

  const def = scelte?.find((s) => s.id === scelta) ?? null;
  return (
    <div className="stack" style={{ gap: 6 }}>
      {master && (
        <div className="row">
          <span className="small muted">Si danno e si tolgono come ogni status; le nuove nascono nel <Link to="/master/catalogo/status">catalogo degli status</Link>, derivate da «Maledizione».</span>
          <span className="spacer" />
          {!aperto && <button type="button" className="btn ghost tv-mini" onClick={apri}>+ Dai maledizione</button>}
        </div>
      )}
      {lista.length ? (
        <ul className="lu-list pg-list pg-st-list scroll-y" aria-label="Maledizioni">{lista.map((m) => (
          <li key={m.id ?? `t${m.tratto?.concessione_id ?? m.status_id}`} title={tipMaledizione(m, master)}>
            <span className="chip bad">{m.nome}{m.stack > 1 ? ` ×${m.stack}` : ""}</span>
            {master && m.visibile === false && <span className="chip muted" title="Il giocatore non la vede. Agisce comunque.">nascosta</span>}
            {m.tratto && <span className="chip gold">da {m.tratto.fonte}</span>}
            <span className="small pg-list-txt">{primaRiga(m)}</span>
            {(m.effetti.length > 0 || m.concede.length > 0) && <span className="chip good" title={tipMaledizione(m, master)}>effetti</span>}
            {master && m.id != null && (() => { const id = m.id; return (
              <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli ${m.nome}`}
                title="Togli la maledizione (il Master può sempre)" onClick={() => { if (window.confirm(`Togliere la maledizione «${m.nome}»?`)) fai(() => statusApi.rimuovi(id)); }}>✕</button>
            ); })()}
          </li>
        ))}</ul>
      ) : <div className="sc-empty muted small">Nessuna maledizione.</div>}
      {error && <InlineError message={error} />}
      {master && aperto && !error && (
        !scelte ? <p className="small muted">Caricamento del catalogo…</p> : !scelte.length
          ? <p className="small muted">Nessuna maledizione nel catalogo: creala fra gli status, derivata da «Maledizione».</p> : (
            <div className="lu-form pg-st-form anim-in">
              <div className="field pg-st-chi"><label className="label" htmlFor="mal-def">Maledizione</label>
                <select className="input" id="mal-def" value={scelta ?? ""} title={def?.descrizione ?? undefined}
                  onChange={(e) => setScelta(Number(e.target.value))}>
                  {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
                </select></div>
              <label className="lu-check small pg-st-vis" htmlFor="mal-vis" title="Se lo togli, il giocatore non vede la maledizione: agisce comunque">
                <input type="checkbox" id="mal-vis" checked={visibile} onChange={(e) => setVisibile(e.target.checked)} /> Visibile al giocatore
              </label>
              <div className="row">
                <button type="button" className="btn primary" disabled={busy || scelta == null} onClick={dai}>Dai</button>
                <button type="button" className="btn ghost" onClick={() => setAperto(false)}>Annulla</button>
              </div>
            </div>
          )
      )}
    </div>
  );
}
