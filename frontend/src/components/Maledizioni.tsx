/* Tab «Maledizioni» (D341–D343, D362): gli status del ramo «Maledizione» che un portatore ha addosso. È la stessa
   vista per il PG (scheda), il PNG (Mondo → PNG) e l'esemplare (il pet, nella scheda del padrone): righe compatte; la
   descrizione intera (con «Bonus:» e «Malus:»), ciò che fa ai numeri e ciò che concede stanno nel tooltip. Il
   giocatore legge soltanto (le nascoste non gli arrivano, D53). Il Master ne dà una scegliendola fra gli status del
   ramo, visibile o nascosta, e la toglie (✕ con conferma): sono le stesse rotte degli status addosso (/api/status),
   nessun editor in più; le maledizioni nuove si scrivono nel catalogo degli status (derivate da «Maledizione»).
   La lista arriva da chi la mostra (`lista`, come la scheda del PG) oppure la vista la chiede da sé al server. */
import type { TipoPortatore } from "../lib/portatori";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { statusApi, type StatusDef } from "../api/status";
import type { Character, Maledizione } from "../api/types";
import { maledizioniDelCatalogo, primaRiga, tipMaledizione } from "../lib/maledizioni";
import { InlineError } from "./Status";
import { conferma } from "../lib/conferma";

interface Props {
  chi: { tipo: TipoPortatore; id: number };
  /** le maledizioni già lette (la scheda del PG, il pet); senza, la vista le chiede al server (rotta del Master) */
  lista?: Maledizione[];
  master: boolean;
  onReload?: () => void;
}

export function MaledizioniPortatore({ chi, lista: data, master, onReload }: Props) {
  const [lette, setLette] = useState<Maledizione[] | null>(null);
  const [scelte, setScelte] = useState<StatusDef[] | null>(null);
  const [aperto, setAperto] = useState(false);
  const [scelta, setScelta] = useState<number | null>(null);
  const [visibile, setVisibile] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const leggi = useCallback(async () => {
    try { setLette((await statusApi.maledizioni(chi.tipo, chi.id)).maledizioni); } catch (e) { setError(errorText(e)); }
  }, [chi.tipo, chi.id]);
  useEffect(() => { if (data === undefined) void leggi(); }, [data, leggi]);
  const lista = data ?? lette;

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
    try {
      await op();
      if (data === undefined) await leggi();
      onReload?.();
      return true;
    } catch (e) { setError(errorText(e)); return false; } finally { setBusy(false); }
  }

  async function dai() {
    if (scelta == null) return;
    // nessuna durata: una maledizione non ne suggerisce (D342), resta finché non la toglie chi toglie le maledizioni
    if (await fai(() => statusApi.applica(chi.tipo, chi.id, { status: scelta, perenne: true, ...(visibile ? {} : { visibile: false }) }))) {
      setAperto(false); setVisibile(true);
    }
  }

  const def = scelte?.find((s) => s.id === scelta) ?? null;
  const pre = `mal-${chi.tipo}-${chi.id}`;
  return (
    <div className="stack" style={{ gap: 6 }}>
      {master && (
        <div className="row">
          <span className="small muted">Si danno e si tolgono come ogni status; le nuove nascono nel <Link to="/master/catalogo/status">catalogo degli status</Link>, derivate da «Maledizione».</span>
          <span className="spacer" />
          {!aperto && <button type="button" className="btn ghost tv-mini" onClick={apri}>+ Dai maledizione</button>}
        </div>
      )}
      {lista == null ? (!error && <p className="small muted">Caricamento delle maledizioni…</p>) : lista.length ? (
        <ul className="lu-list pg-list pg-st-list scroll-y" aria-label="Maledizioni">{lista.map((m) => (
          <li key={m.id ?? `t${m.tratto?.concessione_id ?? m.status_id}`} title={tipMaledizione(m, master)}>
            <span className="chip bad">{m.nome}{m.stack > 1 ? ` ×${m.stack}` : ""}</span>
            {master && m.visibile === false && <span className="chip muted" title="Il giocatore non la vede. Agisce comunque.">nascosta</span>}
            {m.tratto && <span className="chip gold">da {m.tratto.fonte}</span>}
            <span className="small pg-list-txt">{primaRiga(m)}</span>
            {(m.effetti.length > 0 || m.concede.length > 0) && <span className="chip good" title={tipMaledizione(m, master)}>effetti</span>}
            {master && m.id != null && (() => { const id = m.id; return (
              <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli ${m.nome}`}
                title="Togli la maledizione (il Master può sempre)" onClick={async () => { if (await conferma(`Togliere la maledizione «${m.nome}»?`)) fai(() => statusApi.rimuovi(id)); }}>✕</button>
            ); })()}
          </li>
        ))}</ul>
      ) : <div className="sc-empty muted small">Nessuna maledizione.</div>}
      {error && <InlineError message={error} />}
      {master && aperto && !error && (
        !scelte ? <p className="small muted">Caricamento del catalogo…</p> : !scelte.length
          ? <p className="small muted">Nessuna maledizione nel catalogo: creala fra gli status, derivata da «Maledizione».</p> : (
            <div className="lu-form pg-st-form anim-in">
              <div className="field pg-st-chi"><label className="label" htmlFor={`${pre}-def`}>Maledizione</label>
                <select className="input" id={`${pre}-def`} value={scelta ?? ""} title={def?.descrizione ?? undefined}
                  onChange={(e) => setScelta(Number(e.target.value))}>
                  {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
                </select></div>
              <label className="lu-check small pg-st-vis" htmlFor={`${pre}-vis`} title="Se lo togli, il giocatore non vede la maledizione: agisce comunque">
                <input type="checkbox" id={`${pre}-vis`} checked={visibile} onChange={(e) => setVisibile(e.target.checked)} /> Visibile al giocatore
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

/** La tab della scheda del PG: la stessa vista, con la lista della scheda. */
export function MaledizioniPersonaggio({ c, master, onReload }: { c: Character; master: boolean; onReload: () => void }) {
  return <MaledizioniPortatore chi={{ tipo: "pg", id: c.id }} lista={c.maledizioni ?? []} master={master} onReload={onReload} />;
}
