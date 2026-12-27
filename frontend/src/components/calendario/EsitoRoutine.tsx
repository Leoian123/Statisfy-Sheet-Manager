/* Com'è andato un blocco di routine (D695), nel dettaglio di una voce del calendario. Il server lo manda solo a chi lo sa;
   gli avvisi e il progresso solo al giocatore del PG e al Master. */
import { Link } from "react-router-dom";
import type { EsitoRoutine as Dato } from "../../api/calendario";
import { PROGRESSO_ROUTINE, righeEsito } from "../../lib/routine";

export function EsitoRoutine({ e }: { e: Dato }) {
  return (
    <section aria-label="Com'è andata">
      <span className="label">Com'è andata</span>
      <ul className="cl-esito small">
        {righeEsito(e).map((r) => <li key={r}>{r}</li>)}
        {(e.avvisi ?? []).map((a) => <li key={a} className="muted">{a}</li>)}
      </ul>
      {e.progresso && <p className="small">{PROGRESSO_ROUTINE[e.progresso.stato]}{e.progresso.stato === "in_attesa" && <> <Link to="/richieste">Richieste</Link></>}</p>}
    </section>
  );
}
