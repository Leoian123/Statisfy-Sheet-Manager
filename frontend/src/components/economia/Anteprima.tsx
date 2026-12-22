/*
 * L'anteprima di uno scambio (D605, D619): le righe del prezzo raccolte per passo, il pagamento e ciò che impedisce.
 * Non decide nulla: mostra ciò che il server ha calcolato.
 */
import type { AnteprimaScambio } from "../../api/offerte";
import { esitoAnteprima, gruppiRighe, importo, testoMonete } from "../../lib/economia";

export function Anteprima({ an }: { an: AnteprimaScambio }) {
  const p = an.pagamento;
  const esito = esitoAnteprima(an);
  return (
    <div className="ec-ante" aria-live="polite">
      <div className="ec-ante-h small">
        <b>{an.agisce.nome}</b> ⇄ <b>{an.controparte.nome}</b>
        {an.luogo ? <span className="muted" title={an.luogo_scritto ? "Il luogo lo ha scritto il Master" : "Il luogo è quello della controparte"}> · a {an.luogo.nome}</span>
          : <span className="muted" title="Senza un luogo non ci sono le righe del regno e dei prezzi del luogo"> · luogo non detto</span>}
      </div>
      {an.righe.length > 0 && (
        <div className="ec-righe scroll-y">
          {gruppiRighe(an.righe).map((g, i) => (
            <div key={`${g.passo}-${i}`} className="ec-passo">
              <span className="label">{g.nome}</span>
              {g.righe.map((r, j) => (
                <div key={j} className="ec-riga small">
                  <span className="ec-riga-t">{r.testo}</span>
                  {r.effetto && <span className="muted xs">{r.effetto}</span>}
                  <span className="ec-num">{r.totale != null ? importo(r.totale) : ""}</span>
                </div>))}
            </div>))}
        </div>)}
      {esito && <div className="ec-esito"><b>{esito}</b></div>}
      {p && p.monete.length > 0 && (
        <div className="small">{p.proposta ? "Monete proposte" : "Monete scelte"}: {testoMonete(p.monete)}
          {p.resto.length > 0 && <> · resto: {testoMonete(p.resto)}</>}</div>)}
      {an.cambiato && <p className="hint warn small">Il prezzo è cambiato da quello visto ({importo(Math.abs(an.prezzo_visto ?? 0))}): guardalo di nuovo prima di eseguire.</p>}
      {an.impedisce.map((x, i) => <p key={i} className="hint bad small" role="alert">{x}</p>)}
    </div>
  );
}
