/* «Prossimamente» (D379, passo 4): il riquadro compatto del calendario sulla plancia del Master e su quella del PG.
   Ciò che è in corso e le prossime voci, con il conto alla rovescia in tempo di gioco (C5: si aggiorna quando
   l'orologio si muove, non con l'ora del tavolo). Apre la pagina del calendario. Il dettaglio al passaggio. */
import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { calendarioApi, type LetturaCalendario as Lettura } from "../../api/calendario";
import { usePolling } from "../../lib/usePolling";
import { NOMI_GENERE, fraQuanto, inVista } from "../../lib/vistaCalendario";
import { InlineError, Loading } from "../Status";
import { dettaglio } from "./Vista";
import "../../styles/calendario.css";

const QUANTE = 6;

export function Prossimamente({ master, pgId }: { master: boolean; pgId?: number | null }) {
  const [l, setL] = useState<Lettura | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const carica = useCallback(async () => {
    try { setL(await calendarioApi.leggi({ pg_id: pgId ?? undefined })); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [pgId]);
  usePolling(carica, 30000, [carica], true);

  const adesso = l?.adesso.secondi ?? 0;
  const prossime = inVista(l?.voci ?? [], QUANTE);  // D504: senza le scadenze già raggiunte o scadute
  const pagina = master ? `/master/calendario${pgId != null ? `?pg=${pgId}` : ""}` : `/calendario${pgId != null ? `?pg=${pgId}` : ""}`;
  return (
    <section className="win pl-sec cl-prossime" data-sec="altro" aria-labelledby="cl-pr">
      <header className="win-h" id="cl-pr">Prossimamente<span className="spacer" /><Link className="btn ghost xs" to={pagina}>Calendario</Link></header>
      <div className="win-b">
        <InlineError message={err} />
        {l == null ? (err ? null : <Loading />) : (
          <>
            {l.pg && l.orologio ? (
              // D504: il Master che guarda un PG legge al suo presente (D472): si dice di chi è, e l'ora del mondo
              <p className="xs muted" title="Il presente del PG può stare avanti o indietro rispetto all'orologio del mondo (D468)">
                Presente di {l.pg.nome}: {l.adesso.testo}
                {l.orologio.secondi !== l.adesso.secondi && <> · orologio del mondo: {l.orologio.testo}</>}
              </p>
            ) : <p className="xs muted" title="L'adesso, sull'orologio della campagna">{l.adesso.testo}</p>}
            {prossime.length ? (
              <ul className="cl-pr-lista">
                {prossime.map((v) => (
                  <li key={v.chiave} className={`cl-pr-riga g-${v.genere}`} title={dettaglio(v, adesso)}>
                    <span className="cl-pr-g xs" aria-label={NOMI_GENERE[v.genere]} />
                    <span className="small cl-testo">{v.testo}</span>
                    <span className="xs muted cl-pr-quando">{v.quando === "in_corso" ? "in corso" : fraQuanto(v.ora, adesso)}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="small muted">Niente in vista.</p>}
          </>
        )}
      </div>
    </section>
  );
}
