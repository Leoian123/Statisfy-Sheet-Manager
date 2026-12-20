/* Le organizzazioni del PG per il giocatore (passo 2, D330): party, associazioni, casati e regni di cui è membro, con
   il rango. Righe compatte, il dettaglio al passaggio del mouse; la lista lunga scorre nel suo pannello (.scroll-y).
   Chi vede cosa lo decide il server (il Master ogni PG, il giocatore i propri). */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { organizzazioniGiocatoreApi, type OrganizzazionePg } from "../../api/organizzazioniGiocatore";
import {
  dettaglioOrganizzazione, haDettagli, ordinaOrganizzazioni, testoMembro, testoOrganizzazioniCompatto,
} from "../../lib/organizzazioniGiocatore";
import { Archivio } from "../Archivio";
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
      {/* D504: il nome va a capo, non si tronca («La Guardia del Gig…» al tavolo del 7 dicembre) */}
      <Link className="v og-a-capo" to={`/organizzazioni?pg=${pgId}`}>
        {errore ? "—" : !dati ? "…" : lista.length ? testo : "—"}
      </Link>
      {altre > 0 && <span className="xs muted">+{altre} altre</span>}
    </div>
  );
}

/** Aperta al clic (scelta 4280): la descrizione, il capo e gli altri membri con il rango (la lista scorre nel suo
 *  riquadro). Per i tipi con la cittadinanza il server non manda i membri: il regno ha la sua pagina. */
function DettagliOrganizzazione({ o, pgId }: { o: OrganizzazionePg; pgId: number }) {
  return (
    <div className="og-det">
      {o.descrizione?.trim() ? <p className="small og-desc">{o.descrizione}</p> : null}
      {o.capo ? <span className="small og-ell" title={testoMembro(o.capo)}><span className="muted">Capo:</span> {testoMembro(o.capo)}</span> : null}
      {/* D508: la sede, il regno a cui appartiene, i ranghi che la guidano */}
      {o.sede ? <span className="small og-ell"><span className="muted">Sede:</span> {o.sede.nome}</span> : null}
      {o.regno ? <span className="small og-ell"><span className="muted">Nel regno:</span> {o.regno.nome}</span> : null}
      {(o.guida ?? []).map((g) => {
        const chi = g.membri.map((m) => m.nome).join(", ") || "nessuno";
        return <span key={g.id} className="small og-ell" title={`${g.nome}: ${chi}`}><span className="muted">Guida ({g.nome}):</span> {chi}</span>;
      })}
      {o.membri == null ? (o.tipo?.flag ?? []).includes("cittadinanza") ? <span className="xs muted">I cittadini e i membri del regno non si elencano qui.</span> : null
        : o.membri.length === 0 ? <span className="xs muted">Nessun altro membro.</span> : <>
          <span className="label">Altri membri <span className="mono xs muted">{o.membri.length}</span></span>
          <ul className="og-membri scroll-y" aria-label={`Membri di ${o.nome}`}>
            {o.membri.map((m) => (
              <li key={`${m.tipo}-${m.id}`} className="og-membro" title={testoMembro(m)}>
                <span className="og-ell small">{m.nome}{m.tipo !== "pg" ? <span className="xs muted"> · {m.tipo === "npc" ? "PNG" : "creatura"}</span> : null}</span>
                {m.rango ? <span className="chip xs og-rango">{m.rango.nome}</span> : null}
              </li>
            ))}
          </ul>
        </>}
      {!o.archiviata && <Archivio orgId={o.id} pgId={pgId} />}
    </div>
  );
}

/** Nella pagina dei regni: «Le mie organizzazioni»; al clic su una riga i dettagli (scelta 4280). */
export function LeMieOrganizzazioni({ pgId, nome }: { pgId: number; nome: string }) {
  const { dati, errore, ricarica } = useOrganizzazioniPg(pgId);
  const lista = dati ? ordinaOrganizzazioni(dati) : [];
  const [aperta, setAperta] = useState<number | null>(null);
  return (
    <Win title="Le mie organizzazioni" right={dati ? <span className="chip muted num">{dati.length}</span> : undefined}>
      {errore ? <>
        <InlineError message={errore} />
        <div className="row"><button type="button" className="btn" onClick={ricarica}>Riprova</button></div>
      </> : !dati ? <Loading /> : lista.length === 0 ? <p className="small muted">{nome} non è membro di nessuna organizzazione.</p> : (
        <ul className="rg-list og-orgs scroll-y">
          {lista.map((o) => {
            const riga = <>
              <span className={`rg-name${o.archiviata ? " muted" : ""}`}>{o.nome}</span>
              <span className="xs muted rg-sub">{o.tipo?.nome ?? ""}</span>
              {o.rango ? <span className="chip gold xs og-rango">{o.rango.nome}</span> : null}
            </>;
            if (!haDettagli(o) && o.archiviata) return <li key={o.id} className="rg-row" tabIndex={0} title={dettaglioOrganizzazione(o)}>{riga}</li>;
            const su = aperta === o.id;
            return (
              <li key={o.id} className="og-org">
                <button type="button" className="rg-row rg-btn" aria-expanded={su} title={`${dettaglioOrganizzazione(o)}\n\nClic: ${su ? "chiudi" : "descrizione, capo, membri e archivio"}`}
                  onClick={() => setAperta(su ? null : o.id)}>
                  {riga}<span className="xs muted og-giu" aria-hidden="true">{su ? "▴" : "▾"}</span>
                </button>
                {su && <DettagliOrganizzazione o={o} pgId={pgId} />}
              </li>
            );
          })}
        </ul>
      )}
    </Win>
  );
}
