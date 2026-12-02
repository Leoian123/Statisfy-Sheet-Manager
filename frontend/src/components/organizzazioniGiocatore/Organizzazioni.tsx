/* Le organizzazioni del PG per il giocatore (passo 2, D330): party, associazioni, casati e regni di cui è membro, con
   il rango. Righe compatte, il dettaglio al passaggio del mouse; la lista lunga scorre nel suo pannello (.scroll-y).
   Chi vede cosa lo decide il server (il Master ogni PG, il giocatore i propri). */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { organizzazioniGiocatoreApi, type OrganizzazionePg } from "../../api/organizzazioniGiocatore";
import { dettaglioOrganizzazione, ordinaOrganizzazioni, testoOrganizzazioniCompatto } from "../../lib/organizzazioniGiocatore";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import "../../styles/regni.css";

export function useOrganizzazioniPg(pgId: number | null) {
  const [dati, setDati] = useState<OrganizzazionePg[] | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [giro, setGiro] = useState(0);
  const ricarica = useCallback(() => setGiro((x) => x + 1), []);
  useEffect(() => {
    if (pgId == null) { setDati(null); return; }
    let vivo = true;
    setErrore(null);
    organizzazioniGiocatoreApi.organizzazioni(pgId).then((d) => { if (vivo) setDati(d); },
      (e) => { if (vivo) { setDati(null); setErrore(errorText(e)); } });
    return () => { vivo = false; };
  }, [pgId, giro]);
  return { dati, errore, ricarica };
}

/** Nella finestra di stato, dove c'era la gilda: le prime organizzazioni con il rango, le altre nel tooltip. */
export function OrganizzazioniCompatte({ pgId }: { pgId: number }) {
  const { dati, errore } = useOrganizzazioniPg(pgId);
  const lista = dati ? ordinaOrganizzazioni(dati) : [];
  const { testo, altre } = testoOrganizzazioniCompatto(lista);
  const tip = errore ? errore : !dati ? "Caricamento…" : lista.length
    ? lista.map((o) => dettaglioOrganizzazione(o).replace(/\n/g, " · ")).join("\n")
    : "Nessuna organizzazione: né party, né gilda, né casato.";
  return (
    <div className="kv og-kv" title={tip}>
      <span className="label">Organizzazioni</span>
      <Link className="v og-ell" to={`/regni?pg=${pgId}`}>
        {errore ? "—" : !dati ? "…" : lista.length ? testo : "—"}
      </Link>
      {altre > 0 && <span className="xs muted">+{altre} altre</span>}
    </div>
  );
}

/** Nella pagina dei regni: «Le mie organizzazioni». */
export function LeMieOrganizzazioni({ pgId, nome }: { pgId: number; nome: string }) {
  const { dati, errore, ricarica } = useOrganizzazioniPg(pgId);
  const lista = dati ? ordinaOrganizzazioni(dati) : [];
  return (
    <Win title="Le mie organizzazioni" right={dati ? <span className="chip muted num">{dati.length}</span> : undefined}>
      {errore ? <>
        <InlineError message={errore} />
        <div className="row"><button type="button" className="btn" onClick={ricarica}>Riprova</button></div>
      </> : !dati ? <Loading /> : lista.length === 0 ? <p className="small muted">{nome} non è membro di nessuna organizzazione.</p> : (
        <ul className="rg-list og-orgs scroll-y">
          {lista.map((o) => (
            <li key={o.id} className="rg-row" tabIndex={0} title={dettaglioOrganizzazione(o)}>
              <span className={`rg-name${o.archiviata ? " muted" : ""}`}>{o.nome}</span>
              <span className="xs muted rg-sub">{o.tipo?.nome ?? ""}</span>
              {o.rango ? <span className="chip gold xs og-rango">{o.rango.nome}</span> : null}
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}
