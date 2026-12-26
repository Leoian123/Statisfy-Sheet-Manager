/* Ciò che il catalogo non ha ancora (D692): un mestiere, un materiale, un'abilità si nominano dentro la proposta, scrivendone il
   nome dove si sceglierebbe, e nascono quando il Master accetta. A chi somiglia un mestiere nuovo lo dice lui (D664). */
import { nuoveUsate, voceNuova, type BozzaNuova, type BozzaProposta, type TipoNuova } from "../../lib/lavoro";
import { regolaTesto, voc } from "../../lib/vocabolari";
import type { Crea } from "../SceltaRicerca";
import { SceltaRicerca } from "../SceltaRicerca";
import type { ScelteCampi } from "./Campi";
import { Togli, opzioni } from "./Righe";

type Set = (p: Partial<BozzaProposta>) => void;
type Voci = { id: number; nome: string }[];
const nomeTipo = (t: TipoNuova) => voc().lavoro.nuove.find((x) => x.v === t)?.nome ?? t;

/** Le scelte del modulo con in più le voci nominate finora, e la riga «+ nuovo» di ogni campo. */
export function conLeNuove(s: ScelteCampi, m: BozzaProposta, set: Set): ScelteCampi {
  const di = (...tipi: TipoNuova[]): Voci => m.nuove.filter((v) => tipi.includes(v.tipo)).map((v) => ({ id: Number(v.id), nome: v.nome || "senza nome" }));
  const crea = (tipo: TipoNuova): Crea => ({
    etichetta: (t) => `＋ Nuovo: «${t}» (${nomeTipo(tipo)})`,
    fai: async (nome) => {
      const v = voceNuova(m.nuove, tipo, nome);
      if (!m.nuove.includes(v)) set({ nuove: [...m.nuove, v] });
      return v.id;
    },
  });
  return { ...s, abilita: [...s.abilita, ...di("skill")], concede: [...s.abilita, ...di("skill", "passiva", "attiva")], passive: [...(s.passive ?? []), ...di("passiva")],
    oggetti: [...s.oggetti, ...di("oggetto")], crea: { mestiere: crea("skill"), passiva: crea("passiva"), attiva: crea("attiva"), oggetto: crea("oggetto") } };
}

export function VociNuove({ m, set, mestieri, master }: { m: BozzaProposta; set: Set; mestieri: Voci; master: boolean }) {
  const usate = nuoveUsate(m);
  if (!usate.length) return null;
  const cambia = (id: string, p: Partial<BozzaNuova>) => set({ nuove: m.nuove.map((v) => (v.id === id ? { ...v, ...p } : v)) });
  return (
    <fieldset className="ab-largo ab-gruppo">
      <legend className="label" title="Nascono insieme al progetto, se il Master accetta. Se una c'è già con quel nome, vale quella">Cose nuove</legend>
      {usate.map((v) => (
        <div key={v.id} className="lv-pezzo">
          <div className="lv-testa"><span className="label">{nomeTipo(v.tipo)}</span></div>
          <input className="input" value={v.nome} maxLength={120} aria-label={`Nome (${nomeTipo(v.tipo)})`} onChange={(e) => cambia(v.id, { nome: e.target.value })} />
          <textarea className="input" rows={2} maxLength={4000} value={v.descrizione} aria-label={`Che cos'è ${v.nome}`} placeholder={v.tipo === "skill" ? "Che cosa ci si fa" : "Com'è, a che cosa serve"}
                    onChange={(e) => cambia(v.id, { descrizione: e.target.value })} />
          {master && v.tipo === "skill" && <Somiglia v={v} mestieri={mestieri} set={(somiglia) => cambia(v.id, { somiglia })} />}
        </div>
      ))}
    </fieldset>
  );
}

function Somiglia({ v, mestieri, set }: { v: BozzaNuova; mestieri: Voci; set: (s: BozzaNuova["somiglia"]) => void }) {
  const legami = voc().lavoro.legami;
  const cambia = (i: number, p: Partial<BozzaNuova["somiglia"][number]>) => set(v.somiglia.map((x, j) => (j === i ? { ...x, ...p } : x)));
  return (
    <>
      <span className="label" title={["Chi è bravo in uno parte avvantaggiato nell'altro. Nessuna riga = nessun vantaggio", ...legami.map((l) => `${l.nome}: ${regolaTesto(`lavoro_legame_${l.v}`)}%`)].join("\n")}>Somiglia a</span>
      {v.somiglia.map((s, i) => (
        <div key={i} className="lv-effetto">
          <SceltaRicerca label={`Mestiere a cui somiglia ${i + 1}`} opzioni={opzioni(mestieri)} value={s.abilita_id} placeholder="Scegli il mestiere…" onChange={(abilita_id) => cambia(i, { abilita_id })} />
          <Togli che={`la somiglianza ${i + 1}`} onClick={() => set(v.somiglia.filter((_, j) => j !== i))} />
          <select className="input" value={s.legame} aria-label={`Quanto somiglia ${i + 1}`} onChange={(e) => cambia(i, { legame: e.target.value as typeof s.legame })}>
            {legami.map((l) => <option key={l.v} value={l.v}>{l.nome}</option>)}</select>
        </div>
      ))}
      <div className="row"><button type="button" className="btn" onClick={() => set([...v.somiglia, { abilita_id: "", legame: "compatibili" }])}>＋ Mestiere</button></div>
    </>
  );
}
