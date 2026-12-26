/* Quando si fa una routine (D381, D390): un blocco, una volta o ricorrente. Se si sovrappone a un'altra routine il
   server lo dice e il giocatore sceglie quale prevale. */
import { useState } from "react";
import { ApiError, errorText } from "../../api/client";
import { routineApi, type Routine } from "../../api/routine";
import { corpoQuando, quantiGiri, type CorpoQuando } from "../../lib/routine";
import { secondiGiorno } from "../../lib/vocabolari";
import { DataGioco, erroreData } from "../DataGioco";
import { DurataCampo } from "../missioni/Pezzi";
import { InlineError } from "../Status";

export function Quando({ r, adesso, onFatto, onChiudi }: { r: Routine; adesso: number; onFatto: () => void; onChiudi: () => void }) {
  const q = r.quando;
  const [ora, setOra] = useState<number | null>(q?.prossima_ora ?? adesso);
  const [durata, setDurata] = useState<number | null | undefined>(q?.durata_s ?? 3600);
  const [ripete, setRipete] = useState(q ? q.ogni_s != null : true);
  const [ogni, setOgni] = useState<number | null | undefined>(q?.ogni_s ?? secondiGiorno());
  const [errore, setErrore] = useState<string | null>(null);
  const [scontro, setScontro] = useState<{ testo: string; corpo: CorpoQuando } | null>(null);
  const [busy, setBusy] = useState(false);
  /** ciò che si cambia dopo l'avviso va richiesto da capo */
  const cambia = <T,>(f: (v: T) => void) => (v: T) => { setScontro(null); setErrore(null); f(v); };

  async function manda(corpo: CorpoQuando) {
    setBusy(true); setErrore(null);
    try { await routineApi.quando(r.id, corpo); onFatto(); }
    catch (e) {
      if (e instanceof ApiError && e.status === 409) setScontro({ testo: errorText(e), corpo });
      else { setScontro(null); setErrore(errorText(e)); }
    } finally { setBusy(false); }
  }
  function salva() {
    const c = corpoQuando({ ora, durata, ripete, ogni }, adesso, erroreData());
    if (typeof c === "string") { setErrore(c); return; }
    void manda(c);
  }
  async function togli() {
    setBusy(true); setErrore(null);
    try { await routineApi.nonSiFa(r.id); onFatto(); } catch (e) { setErrore(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <div className="stack rt-modulo" role="group" aria-label={`Quando si fa «${r.nome}»`}>
      <div className="rt-campi">
        <div className="field"><span className="label">{ripete ? "Dalla prima volta" : "Quando"}</span><DataGioco ora={ora ?? adesso} onChange={cambia(setOra)} disabled={busy} /></div>
        <div className="field"><label className="label" htmlFor={`rt-q-d${r.id}`}>Quanto dura il blocco</label><DurataCampo id={`rt-q-d${r.id}`} valore={durata ?? null} onChange={cambia(setDurata)} disabled={busy} /></div>
        <div className="field"><label className="row small"><input type="checkbox" checked={ripete} disabled={busy} onChange={(e) => cambia(setRipete)(e.target.checked)} /> Si ripete ogni</label>
          <DurataCampo valore={ogni ?? null} onChange={cambia(setOgni)} disabled={busy || !ripete} /></div>
      </div>
      {durata ? <span className="hint">{quantiGiri(r.passi, durata)}</span> : null}
      <InlineError message={errore} />
      {scontro ? (
        <div className="sysmsg" role="alert">
          <span className="tag">[DUE ROUTINE INSIEME]</span><span className="small">{scontro.testo}</span>
          <div className="row">
            <button type="button" className="btn xs" disabled={busy} onClick={() => manda({ ...scontro.corpo, prevale: "questa" })}>Prevale «{r.nome}»</button>
            <button type="button" className="btn xs" disabled={busy} onClick={() => manda({ ...scontro.corpo, prevale: "altre" })}>Prevale ciò che c'è già</button>
            <button type="button" className="btn ghost xs" disabled={busy} onClick={() => setScontro(null)}>Cambio l'orario</button>
          </div>
        </div>
      ) : (
        <div className="row">
          <button type="button" className="btn primary" disabled={busy} onClick={salva}>Metti in programma</button>
          {q && <button type="button" className="btn ghost" disabled={busy} onClick={togli} title="La routine resta, ma non si fa più">Togli dal programma</button>}
          <button type="button" className="btn ghost" disabled={busy} onClick={onChiudi}>Annulla</button>
        </div>
      )}
    </div>
  );
}
