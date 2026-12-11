/* L'anatomia di una fonte (D113 §3: titolo, classe, razza, talento), nell'ordine in cui l'editor la mostra:
   - «Statistiche che dà» (`StatisticheFonte`): righe di bonus fissi senza condizioni, la statistica scelta dal catalogo
     per id, il valore, la casella «vincolata» (D80: vale finché il personaggio ha la fonte; altrimenti gli viene
     consegnata una volta, e resta sua). Tutto ciò che ha una condizione o cambia altro è un'abilità passiva concessa;
   - «Abilità passive concesse», «Abilità attive concesse», «Altro che concede» (`ConcessioniPerTipo`): l'editor delle
     concessioni, una volta per gruppo.
   Le righe sono bozze di testo (lib/statisticheFonte.ts); che cosa fanno ai numeri lo decide solo il server. */
import type { Concedibili, StatisticaScelta, ValeSe } from "../api/titoli";
import { norm } from "../lib/catalogo";
import { bozzaStatVuota, concedibiliDi, GRUPPI_CONC, type BozzaStat, type GruppoConc } from "../lib/statisticheFonte";
import { AVVISO_POSSEDUTO, NOMI_STATO, type BozzaConc } from "../lib/titoli";
import { altezza } from "./catalogo/Comuni";
import { ConcessioniEditor } from "./ConcessioniEditor";

/** `fonte` = come si chiama chi dà, con l'articolo: «il titolo», «la razza». `cat` = le statistiche del catalogo.
 *  `stati` (D164): la fonte si detiene in più stati (un oggetto): ogni riga dice quando vale. */
export function StatisticheFonte({ righe, onChange, cat, fonte, disabled, stati }: {
  righe: BozzaStat[]; onChange: (r: BozzaStat[]) => void; cat: StatisticaScelta[]; fonte: string; disabled?: boolean;
  stati?: ValeSe[];
}) {
  const aiuto = `Vincolata: vale solo finché il personaggio ha ${fonte}. Non vincolata: la riceve una volta, quando riceve ${fonte}, e resta sua anche se lo perde`;
  const cambia = (i: number, p: Partial<BozzaStat>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const ordinate = [...cat].sort((a, b) => norm(a.codice).localeCompare(norm(b.codice), "it"));
  return (
    <div className="stack">
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(30vh, 240px)")}>
          {righe.map((b, i) => (
            <li key={`s${i}`} className="md-riga">
              <select className="input md-quale" value={b.statistica} disabled={disabled} aria-label={`Statistica ${i + 1}: quale`}
                      onChange={(e) => cambia(i, { statistica: e.target.value })}>
                <option value="">Scegli…</option>
                {ordinate.filter((s) => !s.archiviata || b.statistica === String(s.id))
                  .map((s) => <option key={s.id} value={String(s.id)} title={s.nome}>{s.codice} · {s.nome}</option>)}
              </select>
              <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="+5"
                     aria-label={`Statistica ${i + 1}: valore`} title="Il bonus fisso: un numero diverso da 0 (anche negativo)"
                     onChange={(e) => cambia(i, { valore: e.target.value })} />
              {stati && stati.length > 0 && (
                <select className="input md-val" value={b.vale_se ?? stati[0]} disabled={disabled} aria-label={`Statistica ${i + 1}: quando vale`}
                        title="Quando vale: mentre l'oggetto è indossato, oppure mentre è posseduto (anche nella borsa)"
                        onChange={(e) => cambia(i, { vale_se: e.target.value as ValeSe })}>
                  {stati.map((s) => <option key={s} value={s}>{NOMI_STATO[s] ?? s}</option>)}
                </select>
              )}
              {stati && b.vale_se === "posseduto" && <span className="chip warn" title={AVVISO_POSSEDUTO}>anche dalla borsa</span>}
              <label className="ab-check small" title={aiuto}>
                <input type="checkbox" checked={b.vincolata} disabled={disabled} aria-label={`Statistica ${i + 1}: vincolata`}
                       onChange={(e) => cambia(i, { vincolata: e.target.checked })} /> vincolata
              </label>
              <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli la statistica ${i + 1}`}
                      onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaStatVuota(stati)])}>+ Statistica</button>
        <span className="xs muted" title={aiuto}>Bonus fissi, senza condizioni · vincolata = solo finché ha {fonte}.</span>
      </div>
    </div>
  );
}

/** Ciò che la fonte concede, in tre gruppi (D113 §3). `gruppi` = le bozze di ogni gruppo: chi salva le rimette insieme. */
export function ConcessioniPerTipo({ gruppi, onChange, cat, fonte, disabled, stati }: {
  gruppi: Record<GruppoConc, BozzaConc[]>; onChange: (g: Record<GruppoConc, BozzaConc[]>) => void; cat: Concedibili;
  fonte: string; disabled?: boolean; stati?: ValeSe[];
}) {
  return <>
    {GRUPPI_CONC.map((g) => (
      <fieldset key={g.chiave} className="ab-largo ab-gruppo" title={g.aiuto}>
        <legend className="label">{g.titolo}</legend>
        <ConcessioniEditor righe={gruppi[g.chiave]} onChange={(righe) => onChange({ ...gruppi, [g.chiave]: righe })}
                           cat={concedibiliDi(g.chiave, cat)} fonte={fonte} disabled={disabled} stati={stati}
                           creaTipi={g.chiave === "passive" ? ["passiva"] : g.chiave === "attive" ? ["attiva"] : ["skill", "status"]} />
      </fieldset>
    ))}
  </>;
}
