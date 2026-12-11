/* Una richiesta di combinazione di status (D12, D122) letta con i nomi: quale status addosso si combina con quello in
   arrivo e che cosa diventano. Il Master, accettando con modifiche, sceglie quale combinazione e quanto dura. */
import type { StatusDef } from "../api/status";

export interface ContenutoCombinazione {
  in_arrivo_id: number;
  alternative: { regola_id: number; presente_id: number; risultato_id: number | null }[];
  presente_id?: number | null; risultato_id?: number | null; regola_id?: number | null;
  durata_s?: number | null; valore?: number;
}

type Cat = StatusDef[] | null;
const nome = (cat: Cat, id: number | null) => (id == null ? "nulla: i due status si tolgono" : cat?.find((s) => s.id === id)?.nome ?? `status ${id}`);

const frase = (cat: Cat, c: ContenutoCombinazione, a: ContenutoCombinazione["alternative"][number]) =>
  `${nome(cat, a.presente_id)} + ${nome(cat, c.in_arrivo_id)} → ${nome(cat, a.risultato_id)}`;

export function RigheCombinazione({ c, cat }: { c: ContenutoCombinazione; cat: Cat }) {
  return <>{(c.alternative ?? []).map((a) => (
    <span key={a.regola_id} className="small rq-pre"><span className="muted">{c.alternative.length > 1 ? "Può diventare" : "Diventa"}</span> {frase(cat, c, a)}</span>
  ))}</>;
}

export function ModuloCombinazione({ c, cat, set }: { c: ContenutoCombinazione; cat: Cat; set: (c: ContenutoCombinazione) => void }) {
  const scelta = c.alternative.find((a) => (c.regola_id != null ? a.regola_id === c.regola_id
    : a.presente_id === c.presente_id && a.risultato_id === c.risultato_id))?.regola_id ?? "";
  const scegli = (id: number) => {
    const a = c.alternative.find((x) => x.regola_id === id);
    if (a) set({ ...c, regola_id: a.regola_id, presente_id: a.presente_id, risultato_id: a.risultato_id });
  };
  return (
    <div className="stack rq-dec-mod">
      <div className="field">
        <label className="label" htmlFor="rq-comb">Che cosa diventano</label>
        <select className="input" id="rq-comb" value={scelta} onChange={(e) => scegli(Number(e.target.value))}>
          <option value="" disabled>Scegli la combinazione</option>
          {c.alternative.map((a) => <option key={a.regola_id} value={a.regola_id}>{frase(cat, c, a)}</option>)}
        </select>
      </div>
      <div className="row">
        <label className="field small"><span className="label">Durata in secondi</span>
          <input className="input num" type="number" min={0} value={c.durata_s ?? ""} placeholder="quella suggerita"
            title="Vuota: la durata suggerita dello status. 0: finché non lo togli"
            onChange={(e) => set({ ...c, durata_s: e.target.value === "" ? null : Math.max(0, Math.trunc(Number(e.target.value))) })} /></label>
        <label className="field small"><span className="label">Intensità</span>
          <input className="input num" type="number" value={c.valore ?? 0} onChange={(e) => set({ ...c, valore: Number(e.target.value) || 0 })} /></label>
      </div>
    </div>
  );
}
