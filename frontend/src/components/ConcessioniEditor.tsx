/* L'editor di ciò che una fonte concede (titoli, talenti, classi, razze, status): abilità e status del catalogo, per
   id. Ogni concessione è **vincolata** (vale solo finché il personaggio ha la fonte) oppure no (gli viene consegnata
   una volta, e resta sua): un solo campo, predefinito «non vincolata» (D80). Le righe sono bozze di testo
   (lib/titoli.ts); che cosa una concessione fa lo decide solo il server.
   D113: le stesse regole per ogni fonte. Un'abilità passiva concessa ha il campo «intensità» chiunque la conceda. */
import type { Concedibili } from "../api/titoli";
import { norm } from "../lib/catalogo";
import { avvisoSenzaLimite, bozzaConcVuota, oggettoDi, type BozzaConc } from "../lib/titoli";
import { altezza } from "./catalogo/Comuni";

/** Che cosa dice il campo «intensità» di una passiva concessa, uguale per ogni fonte (D113). */
const AIUTO_INTENSITA = "L'intensità con cui la fonte concede l'abilità: è il valore delle sue righe di modificatore scritte «dalla fonte» e dei suoi comportamenti con un numero. Vuota: una riga senza valore prende l'intensità della fonte, se ne ha una (l'istanza di uno status), altrimenti non dà nulla";

/** `fonte` = come si chiama chi concede, con l'articolo: «il titolo», «il talento». `riapplicabile` = la fonte può
 *  arrivare di nuovo sullo stesso personaggio (uno status riapplicato): una consegna senza limite viene segnalata
 *  (D90: ogni nuovo arrivo consegna di nuovo). */
export function ConcessioniEditor({ righe, onChange, cat, fonte, disabled, riapplicabile }: {
  righe: BozzaConc[]; onChange: (r: BozzaConc[]) => void; cat: Concedibili; fonte: string; disabled?: boolean; riapplicabile?: boolean;
}) {
  const LIMITE = `Quante volte al massimo uno stesso personaggio la riceve da ${fonte}. Vuoto = senza limite. Raggiunto il limite non riceve più nulla, nemmeno un insight`;
  const aiuto = `Vincolata: vale solo finché il personaggio ha ${fonte}, e segue ciò che scrivi qui. Non vincolata: la riceve una volta, quando riceve ${fonte}, e resta sua anche se lo perde`;
  const cambia = (i: number, p: Partial<BozzaConc>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const ord = <T extends { nome: string }>(xs: T[]) => [...xs].sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  return (
    <div className="stack">
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(34vh, 280px)")}>
          {righe.map((b, i) => {
            const o = oggettoDi(b);
            const scelta = o?.tipo === "abilita" ? cat.abilita.find((a) => a.id === o.id) : undefined;
            const x = scelta?.x ?? 10;
            // D112, D113: un'abilità passiva concessa prende l'intensità dalla concessione, da qualunque fonte
            const passiva = scelta?.tipo === "passiva";
            return (
              <li key={b.id ?? `n${i}`} className="md-riga">
                <select className="input md-quale" value={b.oggetto} aria-label={`Concessione ${i + 1}: che cosa`} disabled={disabled}
                        onChange={(e) => cambia(i, { oggetto: e.target.value,
                          // cambiando voce i numeri di quella di prima non restano attaccati alla riga
                          ...(e.target.value !== b.oggetto ? { grado: "", stack: "", valore: "", durata: "" } : {}) })}>
                  <option value="">Scegli…</option>
                  <optgroup label="Abilità">
                    {ord(cat.abilita).filter((a) => !a.archiviata || b.oggetto === `a:${a.id}`)
                      .map((a) => <option key={`a${a.id}`} value={`a:${a.id}`}>{a.nome} ({a.tipo})</option>)}
                  </optgroup>
                  <optgroup label="Status">
                    {ord(cat.status).filter((s) => !s.archiviata || b.oggetto === `s:${s.id}`)
                      .map((s) => <option key={`s${s.id}`} value={`s:${s.id}`}>{s.nome}</option>)}
                  </optgroup>
                </select>
                <label className="ab-check small" title={aiuto}>
                  <input type="checkbox" checked={b.vincolata} disabled={disabled} aria-label={`Concessione ${i + 1}: vincolata`}
                         onChange={(e) => cambia(i, { vincolata: e.target.checked, ...(e.target.checked ? { durata: "" } : {}) })} /> vincolata
                </label>
                {o?.tipo === "abilita" && (
                  <input className="input num md-val" inputMode="numeric" value={b.grado} disabled={disabled} placeholder="grado I"
                         aria-label={`Concessione ${i + 1}: grado di partenza`} title={`Grado di partenza, da 1 a ${x}. Vuoto = I`}
                         onChange={(e) => cambia(i, { grado: e.target.value })} />
                )}
                {o?.tipo === "abilita" && passiva && (
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title={AIUTO_INTENSITA}
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                )}
                {o?.tipo === "status" && <>
                  <input className="input num md-val" inputMode="numeric" value={b.stack} disabled={disabled} placeholder="stack 1"
                         aria-label={`Concessione ${i + 1}: stack`} title="Stack. Vuoto = 1" onChange={(e) => cambia(i, { stack: e.target.value })} />
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title="L'intensità con cui lo status agisce (se le sue righe la usano)"
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                  {!b.vincolata && (
                    <input className="input num md-val" inputMode="numeric" value={b.durata} disabled={disabled} placeholder="durata s"
                           aria-label={`Concessione ${i + 1}: durata in secondi`} title="Durata in secondi. Vuota = perenne"
                           onChange={(e) => cambia(i, { durata: e.target.value })} />
                  )}
                </>}
                <input className="input num md-val" inputMode="numeric" value={b.limite ?? ""} disabled={disabled} placeholder="max volte"
                       aria-label={`Concessione ${i + 1}: limite di consegne`} title={LIMITE}
                       onChange={(e) => cambia(i, { limite: e.target.value })} />
                {avvisoSenzaLimite(b, !!riapplicabile) && <span className="chip warn" title={avvisoSenzaLimite(b, !!riapplicabile)}>senza limite</span>}
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli la concessione ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaConcVuota()])}>+ Concessione</button>
        <span className="xs muted" title={aiuto}>Vincolata = solo finché ha {fonte} · non vincolata = la riceve una volta, e resta.</span>
      </div>
    </div>
  );
}
