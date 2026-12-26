/* I campi di un'opera (D682): nome, numeri, requisiti e promesse con qualità e difetto. Li usano la pagina «Opere» del
   catalogo (creare, cambiare) e «Rielabora» sulla copia. Che cosa si manda lo dice lib/opere.ts. */
import type { QualitaDef, SezOggetti } from "../../api/oggetti";
import { altriPortatori } from "../../lib/oggetti";
import { promessaVuota, type BozzaOpera, type BozzaPromessa } from "../../lib/opere";
import { Campo } from "../catalogo/Comuni";
import { SceltaRicerca } from "../SceltaRicerca";
import { ScegliPortatore, usePortatori } from "./GestioneOggetti";

export function CampiOpera({ m, set, dati, scala, id }: {
  m: BozzaOpera; set: (p: Partial<BozzaOpera>) => void; dati: SezOggetti; scala: QualitaDef[]; id: string;
}) {
  const { tutti } = usePortatori();
  const passive = (dati.concedibili?.abilita ?? []).filter((a) => a.tipo === "passiva" && (!a.archiviata || m.promesse.some((p) => p.difetto === String(a.id))))
    .map((a) => ({ value: String(a.id), nome: a.nome }));
  const promessa = (i: number, p: Partial<BozzaPromessa>) => set({ promesse: m.promesse.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  const requisito = (i: number, p: Partial<BozzaOpera["requisiti"][number]>) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  return (
    <>
      <Campo label="Nome" largo title="Due opere possono avere lo stesso nome">
        <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
      </Campo>
      <Campo label="Descrizione" largo>
        <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
      </Campo>
      <Campo label="Danno base (arma)" title="Vuoto = quello della sua rarità, se ne dice uno">
        <input className="input num" inputMode="decimal" value={m.danno} placeholder="—" onChange={(e) => set({ danno: e.target.value })} />
      </Campo>
      <Campo label="Durabilità massima">
        <input className="input num" inputMode="numeric" value={m.durabilita} placeholder="—" onChange={(e) => set({ durabilita: e.target.value })} />
      </Campo>
      <Campo label="Valore (corone)" title="Vuoto = quello della sua rarità, se ne dice uno">
        <input className="input num" inputMode="decimal" value={m.valore} placeholder="—" onChange={(e) => set({ valore: e.target.value })} />
      </Campo>
      <Campo label="Livello richiesto" title="Chi non lo raggiunge non la equipaggia. Vuoto = nessuno">
        <input className="input num" inputMode="numeric" value={m.livello} placeholder="nessuno" onChange={(e) => set({ livello: e.target.value })} />
      </Campo>
      <fieldset className="ab-largo ab-gruppo">
        <legend className="label" title="Chi non li raggiunge non la equipaggia">Requisiti</legend>
        {m.requisiti.map((r, i) => (
          <div key={i} className="row">
            <select className="input" value={r.statistica_id} aria-label="Statistica del requisito" onChange={(e) => requisito(i, { statistica_id: e.target.value })}>
              <option value="">— statistica —</option>
              {dati.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
            </select>
            <input className="input num" inputMode="decimal" value={r.valore} aria-label="Valore minimo" onChange={(e) => requisito(i, { valore: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label="Togli il requisito" onClick={() => set({ requisiti: m.requisiti.filter((_, j) => j !== i) })}>✕</button>
          </div>
        ))}
        <div className="row"><button type="button" className="btn" onClick={() => set({ requisiti: [...m.requisiti, { statistica_id: "", valore: "" }] })}>＋ Requisito</button></div>
      </fieldset>
      <fieldset className="ab-largo ab-gruppo">
        <legend className="label" title="La qualità dell'opera è la più bassa fra le sue promesse">Promesse</legend>
        {m.promesse.map((p, i) => (
          <div key={i} className="ogg-promessa">
            <input className="input" value={p.promessa} maxLength={300} placeholder="Lama più leggera, bilanciata meglio" aria-label={`Promessa ${i + 1}`}
                   onChange={(e) => promessa(i, { promessa: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label={`Togli la promessa ${i + 1}`} onClick={() => set({ promesse: m.promesse.filter((_, j) => j !== i) })}>✕</button>
            <div className="ogg-promessa-dati">
              <label className="field" title="Com'è riuscita, senza contare il difetto"><span className="label">Qualità</span>
                <select className="input" value={p.qualita} onChange={(e) => promessa(i, { qualita: e.target.value })}>
                  <option value="">— scegli —</option>
                  {scala.filter((q) => !q.archiviata || String(q.id) === p.qualita).map((q) => <option key={q.id} value={q.id}>{q.nome}</option>)}
                </select></label>
              <label className="field" title="Quanto pesa la promessa. Si annota soltanto: nessun numero cambia da solo"><span className="label">Potenza</span>
                <input className="input num" inputMode="decimal" value={p.potenza} placeholder="—" onChange={(e) => promessa(i, { potenza: e.target.value })} /></label>
              <div className="field" title="Una passiva che la indebolisce: la qualità scende di un gradino"><span className="label">Difetto</span>
                <SceltaRicerca label={`Difetto della promessa ${i + 1}`} opzioni={passive} value={p.difetto} vuota="nessuno" placeholder="nessuno"
                               onChange={(difetto) => promessa(i, { difetto })} /></div>
            </div>
          </div>
        ))}
        <div className="row"><button type="button" className="btn" onClick={() => set({ promesse: [...m.promesse, promessaVuota(scala)] })}>＋ Promessa</button></div>
      </fieldset>
      <div className="field ab-largo">
        <label className="label" htmlFor={`${id}-chi`} title="Lo vedi solo tu">Fatta da</label>
        <ScegliPortatore id={`${id}-chi`} value={m.fattaDa} onChange={(fattaDa) => set({ fattaDa })} scelte={tutti ? altriPortatori(tutti) : []} vuoto="— non detto —" />
      </div>
    </>
  );
}
