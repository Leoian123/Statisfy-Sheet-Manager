/* La tab Reputazione della scheda (passo 2, D333–D336): verso ogni bersaglio (organizzazione, PNG, dio, per id) il
   nome, la fascia e il valore esatto, raggruppati per tipo e per nome. Righe compatte con una barretta; la portata
   della scala e la fascia successiva al passaggio del mouse. Si legge soltanto: il Master rettifica dalle sue
   schermate. Il giocatore non vede la storia né gli inneschi (ipotesi 7). */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { organizzazioniGiocatoreApi, type ReputazionePg } from "../../api/organizzazioniGiocatore";
import { barraReputazione, dettaglioReputazione, gruppiReputazione, testoValore } from "../../lib/organizzazioniGiocatore";
import { InlineError, Loading } from "../Status";
import "../../styles/regni.css";

export function ReputazionePersonaggio({ pgId }: { pgId: number }) {
  const [dati, setDati] = useState<ReputazionePg[] | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [giro, setGiro] = useState(0);
  const ricarica = useCallback(() => setGiro((x) => x + 1), []);
  useEffect(() => {
    let vivo = true;
    setErrore(null);
    organizzazioniGiocatoreApi.reputazione(pgId).then((d) => { if (vivo) setDati(d); },
      (e) => { if (vivo) { setDati(null); setErrore(errorText(e)); } });
    return () => { vivo = false; };
  }, [pgId, giro]);

  if (errore) return <div className="stack"><InlineError message={errore} />
    <div className="row"><button type="button" className="btn" onClick={ricarica}>Riprova</button></div></div>;
  if (!dati) return <Loading />;
  if (!dati.length) return <p className="small muted">Nessuna reputazione registrata.</p>;
  return (
    <div className="og-rep scroll-y">
      {gruppiReputazione(dati).map((g) => (
        <section key={g.titolo} className="stack og-gruppo" aria-label={g.titolo}>
          <h4 className="label">{g.titolo} <span className="muted num">{g.righe.length}</span></h4>
          <ul className="rg-list">
            {g.righe.map((r) => <RigaReputazione key={r.id} r={r} />)}
          </ul>
        </section>
      ))}
    </div>
  );
}

function RigaReputazione({ r }: { r: ReputazionePg }) {
  const b = barraReputazione(r.valore, r.portata);
  return (
    <li className="rg-row og-rep-row" tabIndex={0} title={dettaglioReputazione(r)}>
      <span className="rg-name">{r.bersaglio.nome || "—"}{r.scope && r.bersaglio.tipo === "organizzazione" ? <span className="xs muted"> · {r.scope}</span> : null}</span>
      {b ? (
        <span className="og-bar" role="meter" aria-label={`Reputazione verso ${r.bersaglio.nome}`}
          aria-valuemin={-r.portata} aria-valuemax={r.portata} aria-valuenow={r.valore}>
          <span className={`og-bar-fill ${b.positiva ? "pos" : "neg"}`} style={{ left: `${b.left}%`, width: `${b.width}%` }} />
        </span>
      ) : null}
      <span className="xs og-fascia">{r.fascia || "—"}</span>
      <b className={`num og-val ${r.valore > 0 ? "pos" : r.valore < 0 ? "neg" : ""}`}>{testoValore(r.valore)}</b>
    </li>
  );
}
