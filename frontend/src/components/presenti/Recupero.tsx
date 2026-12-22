/* Il recupero di chi è indietro (D541), sulla plancia del giocatore: il presente del PG e le mete (l'ora del mondo, il
   suo gruppo). Il giocatore chiede di saltare a forfait fino a una meta: vivrà quel tempo riposando o con le sue
   routine approvate. Il Master approva nelle Richieste (anche cambiando fin dove). Senza mete né richieste in attesa
   non mostra nulla: chi non è indietro non ha niente da recuperare. */
import { useCallback, useState } from "react";
import { errorText } from "../../api/client";
import { presentiApi, type RecuperoMete } from "../../api/presenti";
import { testoRecupero } from "../../lib/presenti";
import { usePolling } from "../../lib/usePolling";
import { useToast } from "../Toast";
import { Win } from "../Win";

export function Recupero({ pgId, onCambio }: { pgId: number; onCambio?: () => void }) {
  const toast = useToast();
  const [m, setM] = useState<RecuperoMete | null>(null);
  const [motivo, setMotivo] = useState("");
  const [busy, setBusy] = useState(false);
  const carica = useCallback(async () => {
    try { setM(await presentiApi.mete(pgId)); } catch { setM(null); }
  }, [pgId]);
  usePolling(carica, 60000, [carica], true);

  if (!m || (m.mete.length === 0 && m.in_attesa == null)) return null;

  async function chiedi(ora: number) {
    setBusy(true);
    try {
      const out = await presentiApi.recupero(pgId, ora, motivo);
      if (out.esito) { toast("RECUPERO", testoRecupero(out.esito)); onCambio?.(); }
      else toast("RECUPERO", ["Richiesta mandata al Master."]);
      setMotivo("");
      await carica();
    } catch (e) { toast("RECUPERO", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }

  return (
    <Win title="Tempo da recuperare" className="pg-sec sec-tiro">
      <p className="xs muted" title="Il tuo presente: fin dove il personaggio ha vissuto (D468)">Sei a {m.presente.calendario}.</p>
      {m.in_attesa != null
        ? <p className="small">La tua richiesta di recupero aspetta il Master.</p>
        : <>
          <p className="xs muted">Puoi recuperare giocando, oppure saltare in avanti: vivi quel tempo riposando o con le tue
            routine approvate, e ne hai gli esiti. Il Master approva il salto.</p>
          <input className="input xs" placeholder="Motivazione (facoltativa)" value={motivo} maxLength={2000}
            onChange={(e) => setMotivo(e.target.value)} aria-label="Motivazione del recupero" />
          <div className="row wrap">
            {m.mete.map((x) => (
              <button key={x.nome} type="button" className="btn xs" disabled={busy} onClick={() => chiedi(x.ora)}
                title={`Salta fino a ${x.calendario}`}>Salta fino a: {x.nome}</button>
            ))}
          </div>
        </>}
    </Win>
  );
}
