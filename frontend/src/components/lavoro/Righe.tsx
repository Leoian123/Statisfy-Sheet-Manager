/* Righe che si aggiungono e si tolgono nei moduli dei pezzi e dei progetti: materiali e scelte in ordine. */
import type { RigaMateriale } from "../../lib/lavoro";
import { SceltaRicerca, type Crea, type Opzione } from "../SceltaRicerca";

export const opzioni = (v: { id: number; nome: string }[]): Opzione[] => v.map((x) => ({ value: String(x.id), nome: x.nome }));

export function Togli({ che, onClick }: { che: string; onClick: () => void }) {
  return <button type="button" className="btn ghost icon" aria-label={`Togli ${che}`} onClick={onClick}>✕</button>;
}

export function RigheMateriali({ righe, set, oggetti, title, crea }: { righe: RigaMateriale[]; set: (r: RigaMateriale[]) => void; oggetti: Opzione[]; title: string; crea?: Crea }) {
  const cambia = (i: number, p: Partial<RigaMateriale>) => set(righe.map((x, j) => (j === i ? { ...x, ...p } : x)));
  return (
    <fieldset className="ab-largo ab-gruppo">
      <legend className="label" title={title}>Materiali</legend>
      {righe.map((r, i) => (
        <div key={i} className="lv-riga">
          <SceltaRicerca label={`Materiale ${i + 1}`} opzioni={oggetti} value={r.oggetto_id} placeholder="Scegli il materiale…" crea={crea} onChange={(oggetto_id) => cambia(i, { oggetto_id })} />
          <input className="input num" inputMode="numeric" value={r.quantita} aria-label={`Quantità del materiale ${i + 1}`} onChange={(e) => cambia(i, { quantita: e.target.value })} />
          <Togli che={`il materiale ${i + 1}`} onClick={() => set(righe.filter((_, j) => j !== i))} />
        </div>
      ))}
      <div className="row"><button type="button" className="btn" onClick={() => set([...righe, { oggetto_id: "", quantita: "1" }])}>＋ Materiale</button></div>
    </fieldset>
  );
}

/** Un elenco ordinato di voci (le abilità che aiutano, i pezzi di un progetto), una per riga. */
export function RigheVoci({ legenda, title, voci, set, scelte, aggiungi, max, crea }: {
  legenda: string; title: string; voci: string[]; set: (v: string[]) => void; scelte: Opzione[]; aggiungi: string; max: number; crea?: Crea;
}) {
  return (
    <fieldset className="ab-largo ab-gruppo">
      <legend className="label" title={title}>{legenda}</legend>
      {voci.map((v, i) => (
        <div key={i} className="lv-riga">
          <SceltaRicerca label={`${legenda} ${i + 1}`} opzioni={scelte.filter((o) => o.value === v || !voci.includes(o.value))} value={v} crea={crea}
                         onChange={(x) => set(voci.map((y, j) => (j === i ? x : y)))} />
          <Togli che={`la riga ${i + 1}`} onClick={() => set(voci.filter((_, j) => j !== i))} />
        </div>
      ))}
      {voci.length < max && <div className="row"><button type="button" className="btn" onClick={() => set([...voci, ""])}>{aggiungi}</button></div>}
    </fieldset>
  );
}
