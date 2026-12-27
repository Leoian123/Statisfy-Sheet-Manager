/* La conferma del Master (D664): il programma propone com'è riuscita ogni promessa, il Master cambia ciò che vuole e
   l'opera nasce. Un difetto si sceglie da un elenco (D647). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type LavoroIntero, type SezPezzi } from "../../api/lavoro";
import { oggettiApi, type SezOggetti, type SezOpere } from "../../api/oggetti";
import { RARITA_PROPOSTA, bozzaConcludi, corpoConcludi, potenzaDiPrima, sommaPotenze, testoTornano, type EsitoPezzo, type BozzaConcludi, type CorpoConcludi, type RigaConferma } from "../../lib/lavoro";
import { testoNumero } from "../../lib/catalogo";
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
  const corpo = corpoConcludi(m, dati.opere.qualita);
  const siRompe = l.rielabora && !l.smonta && m.righe.some((r) => r.esito === "rotto");
  const guasto = typeof corpo === "string" ? corpo : "";
  const semplice = l.raccoglie || l.ripara || l.smonta;  // D716: non nasce niente di nuovo
  const nessuno = m.righe.every((r) => r.esito !== "riuscito");
  const toccate = JSON.stringify([m.righe, m.togli]) !== JSON.stringify([bozzaConcludi(l).righe, []]);
  const rarita = toccate ? "Calcolata alla conferma" : `Proposta: ${dati.rarita.find((r) => r.id === l.proposta?.rarita_id)?.nome ?? "nessuna"}`;
  return (
    <fieldset className="ab-gruppo stack">
      <legend className="label">Conferma il lavoro</legend>
      <div>
        {m.righe.map((r, i) => (
          <div key={r.pezzo_id} className="lv-conferma">
            <div className="lv-testa">
              <b className="small">{r.nome}</b>
              <select className="input lv-esito" aria-label={`Com'è andato ${r.nome}`} value={r.esito} title="Sotto la qualità più bassa un pezzo si rompe"
                onChange={(e) => riga(i, { esito: e.target.value as EsitoPezzo })}>
                <option value="riuscito">Riuscito</option><option value="mancato">Non riuscito</option><option value="rotto">Si rompe</option></select>
              {r.esito === "riuscito" && <label className="row small" title="Una passiva che resta sull'oggetto e toglie un gradino di qualità e uno di rarità">
                <input type="checkbox" checked={r.difetto} onChange={(e) => riga(i, { difetto: e.target.checked })} /> con un difetto</label>}
            </div>
            {r.esito === "riuscito" && <>
              <label className="field"><span className="label">Qualità</span>
                <select className="input" value={r.qualita} onChange={(e) => riga(i, { qualita: e.target.value })}>
                  <option value="">— scegli —</option>{dati.opere.qualita.filter((q) => !q.archiviata || String(q.id) === r.qualita).map((q) => <option key={q.id} value={q.id}>{q.nome}</option>)}</select></label>
              {!semplice && <label className="field"><span className="label" title="Quanto pesa la promessa: dice i numeri che cambiano">Potenza</span>
                <input className="input num" inputMode="decimal" value={r.potenza} placeholder="—" onChange={(e) => riga(i, { potenza: e.target.value })} /></label>}
            </>}
            {r.esito === "riuscito" && r.difetto && <div className="field"><span className="label">Quale difetto</span>
              <SceltaRicerca label={`Difetto di ${r.nome}`} opzioni={passive} value={r.difettoId} placeholder="Scegli…" onChange={(difettoId) => riga(i, { difettoId })} /></div>}
          </div>
        ))}
      </div>
      {l.raccoglie ? <p className="hint" title="Lo dicono i punti di ogni pezzo riuscito">Ha trovato {n(l.proposta?.trovati ?? 0)} × «{l.base}»{toccate ? ": si rifà il conto con i pezzi che lasci riusciti" : ""}.</p>
        : l.smonta ? <p className="hint" title="Lo dicono i punti di ogni pezzo riuscito. La base la impara comunque">«{l.base}» si perde. {testoTornano(l.tornano)}{toccate ? ": si rifà il conto alla conferma" : ""}.</p>
        : !l.ripara && <p className="hint" title="Da questa viene la rarità">Potenza delle promesse: {n(somma)}.</p>}
      {(l.proposta?.materiali ?? []).length > 0 && <p className="hint" title="Si sommano ai numeri dell'oggetto, una volta per ogni unità in ogni copia. Se cambi quali pezzi riescono, si rifà il conto alla conferma. Chi ha lavorato li leggerà da adesso.">
        I materiali portano: {l.proposta?.materiali.map((x) => `${n(x.quantita)} ${x.nome} (${x.righe.join(", ")})`).join("; ")}.</p>}
      {siRompe && <p className="hint bad">Un pezzo si rompe, e con lui {l.base ? `«${l.base}»` : "l'oggetto"}: confermando va perso.</p>}
      {nessuno && !siRompe && !l.smonta && <p className="hint warn">Nessuna promessa è riuscita: {l.raccoglie ? "non ha trovato niente" : l.ripara ? "l'oggetto resta com'era" : `esce ${l.rielabora ? "l'oggetto di prima" : "un oggetto come quello di partenza"}`}.</p>}
      {!semplice && !nessuno && (l.proposta?.influssi ?? []).map((x) => (
        <label key={x.passiva_id} className="row small lv-influsso" title={`Tiro ${testoNumero(x.tiro)}, sotto ${testoNumero(x.possibilita)} arriva. Chi gioca non lo sa: togli il segno se non lo vuoi, mettilo per farlo arrivare lo stesso`}>
          <input type="checkbox" checked={m.influssi.includes(x.passiva_id)}
            onChange={(e) => set({ influssi: e.target.checked ? [...m.influssi, x.passiva_id] : m.influssi.filter((i) => i !== x.passiva_id) })} />
          <span>«{x.nome}»{x.chi ? ` di ${x.chi}` : ""}: entra «{x.dona}» <span className="muted">({testoNumero(x.possibilita)}%, {x.vale ? "arrivato" : "non arrivato"})</span></span></label>
      ))}
      {l.difetti_di_prima.map((d) => (
        <label key={d.id} className="row small"><input type="checkbox" checked={m.togli.includes(d.id)}
          onChange={(e) => set({ togli: e.target.checked ? [...m.togli, d.id] : m.togli.filter((x) => x !== d.id) })} /> Questo lavoro ha tolto «{d.nome}»</label>
      ))}
      {!semplice && <div className="lv-campi">
        <label className="field"><span className="label">Nome</span><input className="input" value={m.nome} maxLength={120} placeholder={l.rielabora ? l.base ?? "" : l.nome} onChange={(e) => set({ nome: e.target.value })} /></label>
        <label className="field"><span className="label" title="Dalla potenza delle promesse, meno un gradino per difetto">Rarità</span>
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value={RARITA_PROPOSTA}>{rarita}</option><option value="">— nessuna —</option>{dati.rarita.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}</select></label>
        <label className="field"><span className="label" title="Vuoto = quello della sua rarità">Valore (corone)</span><input className="input num" inputMode="decimal" value={m.valore} placeholder="dalla rarità" onChange={(e) => set({ valore: e.target.value })} /></label>
        <label className="field ab-largo"><span className="label">Descrizione</span><textarea className="input" rows={2} maxLength={4000} value={m.descrizione} placeholder="quella dell'oggetto di partenza" onChange={(e) => set({ descrizione: e.target.value })} /></label>
      </div>}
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
