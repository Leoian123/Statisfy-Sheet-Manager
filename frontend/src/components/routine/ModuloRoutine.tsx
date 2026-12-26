/* Il modulo di una routine (D381, D390): il nome, che cosa fa il PG in quel tempo, i passi, quando si ferma. Lo usano
   la pagina Routine e la decisione del Master. Le scelte sono del PG: le abilità che può usare senza un nemico, gli
   oggetti che porta, le sue risorse. Un passo con una preda si legge e si toglie, non si scrive: oggi salta (D541). */
import { useEffect, useMemo, useState } from "react";
import { api, errorText } from "../../api/client";
import { gestoApi } from "../../api/gesto";
import { routineApi, type ContestoRoutine } from "../../api/routine";
import { passoNuovo, stopNuovo, type BozzaPasso, type BozzaRoutine, type ContenutoRoutine } from "../../lib/routine";
import { durataBreve } from "../../lib/missioni";
import { DurataCampo } from "../missioni/Pezzi";
import { SceltaRicerca, type Opzione } from "../SceltaRicerca";
import "../../styles/missioni.css";
import "../../styles/routine.css";

export interface ScelteRoutine { contesti: ContestoRoutine[]; abilita: Opzione[]; oggetti: Opzione[]; risorse: { id: number; nome: string }[] }

export function useScelteRoutine(pgId: number | null): { scelte: ScelteRoutine | null; errore: string | null } {
  const [scelte, setScelte] = useState<ScelteRoutine | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    if (pgId == null) return;
    let vivo = true;
    setScelte(null); setErrore(null);
    Promise.all([routineApi.contesti(), gestoApi.abilita("pg", pgId), api.character(pgId)]).then(([c, a, pg]) => {
      if (!vivo) return;
      const ab = new Map<number, Opzione>(), og = new Map<number, Opzione>();
      // D541: ciò che va su un nemico senza una preda non si usa; più istanze della stessa abilità sono una scelta sola
      for (const x of a.abilita) if (x.abilita_id != null && !x.oggetto && x.bersaglio?.lato !== "nemico") ab.set(x.abilita_id, { value: String(x.abilita_id), nome: x.nome, dettaglio: x.descrizione || undefined });
      for (const x of pg.oggetti) og.set(x.oggetto_id, { value: String(x.oggetto_id), nome: x.nome, dettaglio: x.descrizione || undefined });
      setScelte({ contesti: c.contesti, abilita: [...ab.values()], oggetti: [...og.values()], risorse: pg.risorse.map((r) => ({ id: r.id, nome: r.name })) });
    }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [pgId]);
  return { scelte, errore };
}

const nomeIn = (l: Opzione[], id: number | null, altro: string) => (id == null ? "" : l.find((x) => x.value === String(id))?.nome ?? altro);

/** La voce già scelta resta fra le opzioni anche se il PG non ce l'ha più: si vede che c'è. */
function conScelta(l: Opzione[], id: number | null, nome: string | undefined, altro: string): Opzione[] {
  return id == null || l.some((x) => x.value === String(id)) ? l : [...l, { value: String(id), nome: nome ?? altro, dettaglio: altro }];
}

export type NomiPassi = { abilita: Map<number, string>; oggetti: Map<number, string> };

export function ModuloRoutine({ b, set, scelte, nomi, disabled, id }: {
  b: BozzaRoutine; set: (b: BozzaRoutine) => void; scelte: ScelteRoutine; disabled?: boolean; id: string;
  /** i nomi che il server ha già dato per i passi salvati */
  nomi?: NomiPassi;
}) {
  // il turno di scontro è del motore: si mostra solo se era già scelto
  const contesti = scelte.contesti.filter((c) => !c.turno_scontro || c.id === b.contesto_id);
  const contesto = contesti.find((c) => c.id === b.contesto_id);
  const passo = (k: number, p: Partial<BozzaPasso>) => set({ ...b, passi: b.passi.map((x) => (x.k === k ? { ...x, ...p } : x)) });
  const risorse = useMemo(() => {
    const note = new Set(scelte.risorse.map((r) => r.id));
    return [...scelte.risorse, ...b.stop.filter((s) => s.risorsa_id != null && !note.has(s.risorsa_id)).map((s) => ({ id: s.risorsa_id!, nome: "una risorsa che non ha più" }))];
  }, [scelte.risorse, b.stop]);
  return (
    <div className="stack">
      <div className="rt-campi">
        <div className="field"><label className="label" htmlFor={`${id}-nome`}>Nome</label>
          <input className="input" id={`${id}-nome`} maxLength={120} value={b.nome} disabled={disabled} placeholder="Studio del mattino" onChange={(e) => set({ ...b, nome: e.target.value })} /></div>
        <div className="field"><label className="label" htmlFor={`${id}-cont`} title="Decide che cosa si rigenera mentre il tempo passa">Che cosa fa in quel tempo</label>
          <select className="input" id={`${id}-cont`} value={b.contesto_id ?? ""} disabled={disabled} onChange={(e) => set({ ...b, contesto_id: e.target.value ? Number(e.target.value) : null })}
            title={contesto?.rigenerazioni.map((r) => `${r.risorsa}: ${r.formula} ogni ${durataBreve(r.ogni_secondi)}`).join("\n") || undefined}>
            <option value="" disabled>Scegli…</option>
            {contesti.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
          </select></div>
      </div>
      <fieldset className="rt-gruppo" disabled={disabled}>
        <legend className="label" title="Si ripetono in quest'ordine finché il blocco ha tempo. Fra le abilità ci sono quelle con una meccanica che si usano senza un nemico: le altre per ora non si contano">Passi</legend>
        {b.passi.map((p, i) => (
          <div key={p.k} className="rt-passo">
            <span className="xs muted mono rt-n">{i + 1}</span>
            {p.specie_id != null ? (
              <span className="small rt-preda" title="Il combattimento delle routine non c'è ancora: questo passo si salta">Un passo con una preda di livello {p.livello}: per ora si salta</span>
            ) : <>
              <SceltaRicerca label={`Passo ${i + 1}: abilità`} vuota="Nessuna abilità" value={p.abilita_id == null ? "" : String(p.abilita_id)}
                opzioni={conScelta(scelte.abilita, p.abilita_id, p.abilita_id == null ? undefined : nomi?.abilita.get(p.abilita_id), "Non la può usare in una routine")}
                onChange={(v) => passo(p.k, { abilita_id: v ? Number(v) : null })} />
              <SceltaRicerca label={`Passo ${i + 1}: con quale oggetto`} vuota="Senza oggetto" value={p.oggetto_id == null ? "" : String(p.oggetto_id)}
                opzioni={conScelta(scelte.oggetti, p.oggetto_id, p.oggetto_id == null ? undefined : nomi?.oggetti.get(p.oggetto_id), "Non lo porta con sé")}
                onChange={(v) => passo(p.k, { oggetto_id: v ? Number(v) : null })} />
              <span className="rt-durata"><label className="xs muted" htmlFor={`${id}-d${p.k}`}>per</label>
                <DurataCampo id={`${id}-d${p.k}`} valore={p.durata_s ?? null} onChange={(s) => passo(p.k, { durata_s: s })} /></span>
            </>}
            <button type="button" className="btn ghost xs icon rt-via" aria-label={`Togli il passo ${i + 1}`} disabled={b.passi.length === 1}
              onClick={() => set({ ...b, passi: b.passi.filter((x) => x.k !== p.k) })}>×</button>
          </div>
        ))}
        {scelte.abilita.length === 0 && <span className="hint">Il personaggio non ha abilità che si usano senza un nemico: un passo può essere solo tempo che passa.</span>}
        <button type="button" className="btn ghost xs rt-piu" disabled={b.passi.length >= 20} onClick={() => set({ ...b, passi: [...b.passi, passoNuovo()] })}>+ Passo</button>
      </fieldset>
      <fieldset className="rt-gruppo" disabled={disabled}>
        <legend className="label" title="Se una scatta, il resto del blocco è riposo">Si ferma se</legend>
        {b.stop.length === 0 && <span className="xs muted">Nessuna condizione: va avanti fino alla fine del blocco.</span>}
        {b.stop.map((s, i) => (
          <div key={s.k} className="row rt-stop">
            <select className="input" aria-label={`Condizione ${i + 1}: risorsa`} value={s.risorsa_id ?? ""}
              onChange={(e) => set({ ...b, stop: b.stop.map((x) => (x.k === s.k ? { ...x, risorsa_id: e.target.value ? Number(e.target.value) : null } : x)) })}>
              <option value="" disabled>Risorsa…</option>
              {risorse.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}
            </select>
            <span className="small">sotto il</span>
            <input className="input num rt-pct" inputMode="numeric" aria-label={`Condizione ${i + 1}: percentuale`} value={s.pct}
              onChange={(e) => set({ ...b, stop: b.stop.map((x) => (x.k === s.k ? { ...x, pct: e.target.value } : x)) })} />
            <span className="small">%</span>
            <button type="button" className="btn ghost xs icon" aria-label={`Togli la condizione ${i + 1}`} onClick={() => set({ ...b, stop: b.stop.filter((x) => x.k !== s.k) })}>×</button>
          </div>
        ))}
        {b.stop.length < Math.min(10, scelte.risorse.length) && <button type="button" className="btn ghost xs rt-piu" onClick={() => set({ ...b, stop: [...b.stop, stopNuovo()] })}>+ Condizione</button>}
      </fieldset>
    </div>
  );
}

/** La routine proposta in una richiesta, a parole: i nomi vengono dalle scelte del PG. */
export function RigheRoutine({ c, scelte }: { c: ContenutoRoutine; scelte: ScelteRoutine | null }) {
  if (!scelte) return <span className="small muted">Lettura della routine…</span>;
  return <>
    <span className="small rq-pre"><span className="muted">Routine</span> {c.nome} · {scelte.contesti.find((x) => x.id === c.contesto_id)?.nome ?? "contesto archiviato"}</span>
    {c.passi.map((p, i) => (
      <span key={i} className="small rq-pre"><span className="muted">Passo {i + 1}</span> {[
        nomeIn(scelte.abilita, p.abilita_id, "un'abilità che non può usare in una routine"),
        p.specie_id != null ? `una preda di livello ${p.livello}` : "",
        p.oggetto_id != null ? `con ${nomeIn(scelte.oggetti, p.oggetto_id, "un oggetto che non porta con sé")}` : "",
        p.durata_s != null ? `per ${durataBreve(p.durata_s)}` : ""].filter(Boolean).join(" ")}</span>
    ))}
    {c.stop.length > 0 && <span className="small rq-pre"><span className="muted">Si ferma se</span> {c.stop.map((s) => `${scelte.risorse.find((r) => r.id === s.risorsa_id)?.nome ?? "una risorsa"} sotto il ${s.sotto_pct}%`).join(", ")}</span>}
  </>;
}
