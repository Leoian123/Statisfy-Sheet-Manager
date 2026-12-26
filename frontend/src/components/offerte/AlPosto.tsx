/*
 * D683: chi dà può scegliere un'opera al posto dell'oggetto che gli è chiesto. Si vede solo se ne ha; senza una scelta
 * parte la copia comune. La usano le offerte, le proposte al prezzo e gli arretrati.
 */
import type { OperaAlPosto } from "../../api/offerte";
import { cambiaScelta, conQualita, esitoScelta, quanteScelte, type SceltaOpere } from "../../lib/alPosto";
import { importo } from "../../lib/economia";

export function AlPosto({ nome, chi, servono, comuni, opere, scelta, onScelta }: {
  /** vuoto = lo dice già chi la mostra */
  nome?: string;
  /** chi dà, se non è chi sceglie */
  chi?: string;
  servono: number;
  /** quante copie comuni ha chi dà; vuoto = non si sa, e allora lo dice il server */
  comuni?: number | null;
  opere: OperaAlPosto[]; scelta: SceltaOpere; onScelta: (s: SceltaOpere) => void;
}) {
  if (!opere.length) return null;
  const esito = comuni != null ? esitoScelta(servono, comuni, scelta) : null;
  const pieno = quanteScelte(scelta) >= servono;
  return (
    <fieldset className="off-alposto">
      <legend className="xs muted" title={`Le opere nate da ${nome ? `«${nome}»` : "quell'oggetto"} valgono come quella, ma partono solo se le scegli`}>Al posto di {nome ? `«${nome}»` : "quell'oggetto"} {chi ? `${chi} può` : "puoi"} dare</legend>
      <div className="scroll-y off-alposto-l">
        {opere.map((o) => (
          <label key={o.istanza_id} className="small">
            <input type="checkbox" checked={!!scelta[o.istanza_id]} disabled={pieno && !scelta[o.istanza_id]} onChange={() => onScelta(cambiaScelta(scelta, o, servono))} />
            <span>{conQualita(o)}{o.quantita > 1 && ` × ${scelta[o.istanza_id] ?? o.quantita}`}
              <span className="xs muted">{o.valore != null && ` · vale ${importo(o.valore)}`}{o.indossata && " · addosso"}</span></span>
          </label>))}
      </div>
      {esito && <span className={esito.manca ? "hint warn small" : "xs muted"} aria-live="polite">{esito.testo}</span>}
    </fieldset>
  );
}
