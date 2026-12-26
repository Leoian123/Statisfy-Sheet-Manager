/* La conferma del Master (D664): il programma propone com'è riuscita ogni promessa, il Master cambia ciò che vuole e
   l'opera nasce. Un difetto si sceglie da un elenco (D647); le promesse insieme hanno un limite (D667). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type LavoroIntero, type SezPezzi } from "../../api/lavoro";
import { oggettiApi, type SezOggetti, type SezOpere } from "../../api/oggetti";
import { bozzaConcludi, corpoConcludi, potenzaDiPrima, sommaPotenze, type BozzaConcludi, type CorpoConcludi, type RigaConferma } from "../../lib/lavoro";
import { n } from "../../lib/format";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError, Loading } from "../Status";

export function ConcludiLavoro({ l, busy, concludi, riprendi }: {
  l: LavoroIntero; busy: boolean; concludi: (b: CorpoConcludi) => Promise<unknown>; riprendi: () => Promise<unknown>;
}) {
  const [m, setM] = useState<BozzaConcludi>(() => bozzaConcludi(l));
  const [dati, setDati] = useState<{ sez: SezOggetti; opere: SezOpere; rarita: SezPezzi["scelte"]["rarita"] } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([oggettiApi.sezione(), oggettiApi.opere(), lavoroApi.sezione()]).then(([sez, opere, p]) => { if (vivo) setDati({ sez, opere, rarita: p.scelte.rarita }); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  if (!dati) return err ? <InlineError message={err} /> : <Loading />;
  const set = (p: Partial<BozzaConcludi>) => setM((x) => ({ ...x, ...p }));
  const riga = (i: number, p: Partial<RigaConferma>) => set({ righe: m.righe.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  const passive = (dati.sez.concedibili?.abilita ?? []).filter((a) => a.tipo === "passiva" && !a.archiviata).map((a) => ({ value: String(a.id), nome: a.nome }));
  const somma = sommaPotenze(m, potenzaDiPrima(l));
  const troppo = somma >= l.limite;
  const corpo = corpoConcludi(m);
  const guasto = typeof corpo === "string" ? corpo : troppo ? "Le promesse pesano troppo per questa ambizione: chi crea scelga a quali togliere." : "";
  const nessuno = m.righe.every((r) => !r.riuscito);
  return (
    <fieldset className="ab-gruppo stack">
      <legend className="label">Conferma il lavoro</legend>
      <div>
        {m.righe.map((r, i) => (
          <div key={r.pezzo_id} className="lv-conferma">
            <div className="lv-testa">
              <label className="row small"><input type="checkbox" checked={r.riuscito} onChange={(e) => riga(i, { riuscito: e.target.checked })} /> <b>{r.nome}</b></label>
              <label className="row small" title="Una passiva che resta sull'oggetto e abbassa la qualità di un gradino">
                <input type="checkbox" checked={r.difetto} onChange={(e) => riga(i, { difetto: e.target.checked })} /> con un difetto</label>
            </div>
            {r.riuscito && <>
              <label className="field"><span className="label">Qualità</span>
                <select className="input" value={r.qualita} onChange={(e) => riga(i, { qualita: e.target.value })}>
                  <option value="">— scegli —</option>{dati.opere.qualita.filter((q) => !q.archiviata || String(q.id) === r.qualita).map((q) => <option key={q.id} value={q.id}>{q.nome}</option>)}</select></label>
              <label className="field"><span className="label" title="Quanto pesa la promessa: dice i numeri che cambiano">Potenza</span>
                <input className="input num" inputMode="decimal" value={r.potenza} placeholder="—" onChange={(e) => riga(i, { potenza: e.target.value })} /></label>
            </>}
            {r.difetto && <div className="field"><span className="label">Quale difetto</span>
              <SceltaRicerca label={`Difetto di ${r.nome}`} opzioni={passive} value={r.difettoId} placeholder="Scegli…" onChange={(difettoId) => riga(i, { difettoId })} /></div>}
          </div>
        ))}
      </div>
      <p className={`small ${troppo ? "bad" : "muted"}`}>Potenza delle promesse: {n(somma)}, sotto {n(l.limite)} per un'opera {l.ambizione}.</p>
      {nessuno && <p className="small warn">Nessuna promessa è riuscita: esce {l.rielabora ? "l'oggetto di prima" : "un oggetto come quello di partenza"}{m.righe.some((r) => r.difetto) ? ", con il difetto" : ""}.</p>}
      {l.difetti_di_prima.map((d) => (
        <label key={d.id} className="row small"><input type="checkbox" checked={m.togli.includes(d.id)}
          onChange={(e) => set({ togli: e.target.checked ? [...m.togli, d.id] : m.togli.filter((x) => x !== d.id) })} /> Questo lavoro ha tolto «{d.nome}»</label>
      ))}
      <div className="lv-campi">
        <label className="field"><span className="label">Nome</span><input className="input" value={m.nome} maxLength={120} placeholder={l.rielabora ? l.base ?? "" : l.nome} onChange={(e) => set({ nome: e.target.value })} /></label>
        <label className="field"><span className="label" title="Proposta dalla potenza delle promesse">Rarità</span>
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— nessuna —</option>{dati.rarita.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}</select></label>
        <label className="field"><span className="label" title="Vuoto = quello della sua rarità">Valore (corone)</span><input className="input num" inputMode="decimal" value={m.valore} placeholder="dalla rarità" onChange={(e) => set({ valore: e.target.value })} /></label>
        <label className="field"><span className="label" title="Il lavoro pagato ad altri: entra nel costo dell'opera, non sposta denaro">Lavoro pagato</span><input className="input num" inputMode="decimal" value={m.pagato} onChange={(e) => set({ pagato: e.target.value })} /></label>
        <label className="field ab-largo"><span className="label">Descrizione</span><textarea className="input" rows={2} maxLength={4000} value={m.descrizione} placeholder="quella dell'oggetto di partenza" onChange={(e) => set({ descrizione: e.target.value })} /></label>
      </div>
      <div className="row">
        <span className="small muted">{l.costo != null ? `Materiali e lavoro: ${n(l.costo)} corone` : "Di qualche materiale non si sa il costo"}</span>
        <span className="spacer" />
        <button type="button" className="btn" disabled={busy} title="Chi lavora può ancora migliorarlo" onClick={riprendi}>Rimanda al banco</button>
        <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={() => { if (typeof corpo !== "string") void concludi(corpo); }}>Conferma</button>
      </div>
      {guasto && <span className="hint bad">{guasto}</span>}
    </fieldset>
  );
}
