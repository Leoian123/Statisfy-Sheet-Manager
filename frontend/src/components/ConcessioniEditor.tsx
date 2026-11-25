/* L'editor di ciò che una fonte concede (passo 9, usato da titoli e talenti): abilità e status del catalogo, per id,
   come tratto (finché si possiede la fonte) o come dotazione (una volta, quando la si riceve). Le righe sono bozze di
   testo (lib/titoli.ts); che cosa una concessione fa lo decide solo il server. */
import type { Concedibili, ModoConcessione } from "../api/titoli";
import { norm } from "../lib/catalogo";
import { bozzaConcVuota, oggettoDi, type BozzaConc } from "../lib/titoli";
import { altezza } from "./catalogo/Comuni";

/** `fonte` = come si chiama chi concede, con l'articolo: «il titolo», «il talento». */
export function ConcessioniEditor({ righe, onChange, cat, fonte, disabled }: {
  righe: BozzaConc[]; onChange: (r: BozzaConc[]) => void; cat: Concedibili; fonte: string; disabled?: boolean;
}) {
  const aiuto: Record<ModoConcessione, string> = {
    tratto: `Vale finché il personaggio possiede ${fonte}: perdendolo, lo perde`,
    dotazione: `La riceve una volta, quando riceve ${fonte}, e resta sua anche se lo perde`,
  };
  const cambia = (i: number, p: Partial<BozzaConc>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const ord = <T extends { nome: string }>(xs: T[]) => [...xs].sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  return (
    <div className="stack">
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(34vh, 280px)")}>
          {righe.map((b, i) => {
            const o = oggettoDi(b);
            const x = o?.tipo === "abilita" ? cat.abilita.find((a) => a.id === o.id)?.x ?? 10 : 10;
            return (
              <li key={b.id ?? `n${i}`} className="md-riga">
                <select className="input md-quale" value={b.oggetto} aria-label={`Concessione ${i + 1}: che cosa`} disabled={disabled}
                        onChange={(e) => cambia(i, { oggetto: e.target.value })}>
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
                <select className="input md-tipo" value={b.modo} aria-label={`Concessione ${i + 1}: come`} title={aiuto[b.modo]} disabled={disabled}
                        onChange={(e) => cambia(i, { modo: e.target.value as ModoConcessione, ...(e.target.value === "tratto" ? { durata: "" } : {}) })}>
                  {cat.modi.map((mo) => <option key={mo.v} value={mo.v} title={aiuto[mo.v]}>{mo.nome}</option>)}
                </select>
                {o?.tipo === "abilita" && (
                  <input className="input num md-val" inputMode="numeric" value={b.grado} disabled={disabled} placeholder="grado I"
                         aria-label={`Concessione ${i + 1}: grado di partenza`} title={`Grado di partenza, da 1 a ${x}. Vuoto = I`}
                         onChange={(e) => cambia(i, { grado: e.target.value })} />
                )}
                {o?.tipo === "status" && <>
                  <input className="input num md-val" inputMode="numeric" value={b.stack} disabled={disabled} placeholder="stack 1"
                         aria-label={`Concessione ${i + 1}: stack`} title="Stack. Vuoto = 1" onChange={(e) => cambia(i, { stack: e.target.value })} />
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title="L'intensità con cui lo status agisce (se le sue righe la usano)"
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                  {b.modo === "dotazione" && (
                    <input className="input num md-val" inputMode="numeric" value={b.durata} disabled={disabled} placeholder="durata s"
                           aria-label={`Concessione ${i + 1}: durata in secondi`} title="Durata in secondi. Vuota = la durata suggerita dello status"
                           onChange={(e) => cambia(i, { durata: e.target.value })} />
                  )}
                </>}
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli la concessione ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaConcVuota()])}>+ Concessione</button>
        <span className="xs muted">Tratto = finché lo possiede · dotazione = una volta, quando lo riceve.</span>
      </div>
    </div>
  );
}
