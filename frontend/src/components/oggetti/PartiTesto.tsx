/* Le parti del testo di un oggetto (D507, revisione 0122), nella scheda dell'oggetto del catalogo (solo Master).
   La descrizione è il testo che tutti leggono. Ogni parte si legge con un'abilità a un grado minimo (per id) oppure
   quando il Master la rivela a un PG («Rivela a…», la visione); letta, si aggiunge al testo di prima o lo sostituisce.
   Le parti si leggono nell'ordine dell'elenco. Si salvano a parte (`PUT /catalogo/oggetti/{id}/parti`): una parte che
   resta tiene il suo id e le sue rivelazioni, una tolta le perde. Le regole stanno nel server. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import type { DefinizioneOggetto, SezOggetti } from "../../api/oggetti";
import { NOMI_MODO, partiApi, type ModoParte, type ParteOggetto } from "../../api/oggettoParti";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { RivelaA } from "../visione/RivelaA";
import { Win } from "../Win";

type Bozza = { chiave: string; id?: number; testo: string; modo: ModoParte; abilita: string; grado: string };

let contatore = 0;
const daParte = (p: ParteOggetto): Bozza => ({
  chiave: `p${p.id}`, id: p.id, testo: p.testo, modo: p.modo,
  abilita: p.abilita_id != null ? String(p.abilita_id) : "", grado: p.grado_min != null ? String(p.grado_min) : "",
});
const nuova = (): Bozza => ({ chiave: `n${++contatore}`, testo: "", modo: "aggiunge", abilita: "", grado: "" });

function errore(righe: Bozza[]): string | null {
  for (const [i, r] of righe.entries()) {
    if (!r.testo.trim()) return `La parte ${i + 1} è vuota: scrivi il suo testo.`;
    if (r.grado.trim() && !/^\d+$/.test(r.grado.trim())) return `La parte ${i + 1}: il grado minimo è un intero da 1 a 99, oppure vuoto (1).`;
    const g = Number(r.grado.trim());
    if (r.grado.trim() && (g < 1 || g > 99)) return `La parte ${i + 1}: il grado minimo va da 1 a 99.`;
  }
  return null;
}

/** Il pannello «Parti del testo» sotto la scheda di una definizione. */
export function PartiTesto({ ogg, dati }: { ogg: DefinizioneOggetto | null; dati?: SezOggetti }) {
  return (
    <Win title="Parti del testo" className="ogg-parti">
      {ogg
        ? <Editor key={ogg.id} ogg={ogg} dati={dati} />
        : <p className="small muted">Salva l'oggetto: poi qui si scrivono le parti del testo che si leggono a una condizione.</p>}
    </Win>
  );
}

function Editor({ ogg, dati }: { ogg: DefinizioneOggetto; dati?: SezOggetti }) {
  const toast = useToast();
  const [righe, setRighe] = useState<Bozza[] | null>(null);
  const [salvate, setSalvate] = useState<ParteOggetto[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    partiApi.di(ogg.id).then((r) => { if (vivo) { setSalvate(r.parti); setRighe(r.parti.map(daParte)); } },
      (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [ogg.id]);
  if (!righe) return err ? <InlineError message={err} /> : <p className="small muted">Carico…</p>;
  const abilita = (dati?.concedibili?.abilita ?? []).filter((a) => !a.archiviata || righe.some((r) => r.abilita === String(a.id)));
  const set = (i: number, p: Partial<Bozza>) => setRighe(righe.map((r, j) => (j === i ? { ...r, ...p } : r)));
  const sposta = (i: number, d: number) => {
    const j = i + d;
    if (j < 0 || j >= righe.length) return;
    const n = [...righe];
    [n[i], n[j]] = [n[j], n[i]];
    setRighe(n);
  };
  const guasto = errore(righe);
  async function salva() {
    if (guasto || !righe) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await partiApi.imposta(ogg.id, righe.map((x) => ({
        ...(x.id != null ? { id: x.id } : {}), testo: x.testo.trim(), modo: x.modo,
        abilita_id: x.abilita ? Number(x.abilita) : null,
        grado_min: x.abilita && x.grado.trim() ? Number(x.grado.trim()) : null,
      })));
      setSalvate(r.parti);
      setRighe(r.parti.map(daParte));
      toast("CATALOGO", [`«${ogg.nome}»: le parti del testo valgono subito per chi ne ha una copia.`]);
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="stack ab-largo">
      <p className="xs muted">
        La descrizione la leggono tutti. Ogni parte si legge con l'abilità scelta al grado minimo, oppure quando la riveli a un PG;
        letta, si aggiunge al testo di prima o lo sostituisce (un messaggio cifrato che diventa chiaro). Si leggono in ordine.
      </p>
      {righe.map((r, i) => {
        const salvata = r.id != null ? salvate.find((p) => p.id === r.id) : undefined;
        return (
          <fieldset key={r.chiave} className="ab-gruppo">
            <legend className="label">Parte {i + 1}</legend>
            <textarea className="input" rows={3} maxLength={4000} value={r.testo} disabled={busy} aria-label={`Parte ${i + 1}: testo`}
                      onChange={(e) => set(i, { testo: e.target.value })} />
            <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
              <select className="input" value={r.modo} disabled={busy} aria-label={`Parte ${i + 1}: come si legge`}
                      onChange={(e) => set(i, { modo: e.target.value as ModoParte })}>
                {(Object.keys(NOMI_MODO) as ModoParte[]).map((m) => <option key={m} value={m}>{NOMI_MODO[m]}</option>)}
              </select>
              <select className="input" value={r.abilita} disabled={busy} aria-label={`Parte ${i + 1}: l'abilità che la fa leggere`}
                      title="Chi ha questa abilità al grado minimo legge la parte. Senza abilità si legge solo se la riveli"
                      onChange={(e) => set(i, { abilita: e.target.value, ...(e.target.value ? {} : { grado: "" }) })}>
                <option value="">solo se la rivelo</option>
                {abilita.map((a) => <option key={a.id} value={String(a.id)}>con {a.nome} ({a.tipo}){a.archiviata ? " (archiviata)" : ""}</option>)}
              </select>
              {r.abilita && (
                <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>almeno al grado
                  <input className="input md-val" inputMode="numeric" value={r.grado} placeholder="1" disabled={busy} style={{ width: 64 }}
                         aria-label={`Parte ${i + 1}: grado minimo`} onChange={(e) => set(i, { grado: e.target.value })} />
                </label>
              )}
              <span className="spacer" />
              <button type="button" className="btn icon ghost" disabled={busy || i === 0} aria-label="Più su" onClick={() => sposta(i, -1)}>↑</button>
              <button type="button" className="btn icon ghost" disabled={busy || i === righe.length - 1} aria-label="Più giù" onClick={() => sposta(i, 1)}>↓</button>
              {salvata && <RivelaA dato={{ tipo: "parte", id: salvata.id, nome: `«${ogg.nome}», parte ${salvata.ordine}` }} />}
              <button type="button" className="btn ghost" disabled={busy} title="Togliendola si tolgono anche le sue rivelazioni"
                      onClick={() => setRighe(righe.filter((_, j) => j !== i))}>Togli</button>
            </div>
          </fieldset>
        );
      })}
      <div className="row">
        <button type="button" className="btn ghost" disabled={busy} onClick={() => setRighe([...righe, nuova()])}>＋ Parte</button>
        <button type="button" className="btn" disabled={busy || !!guasto} onClick={salva} title={guasto || undefined}>Salva le parti</button>
        {guasto && <span className="xs muted">{guasto}</span>}
      </div>
      {err && <InlineError message={err} />}
    </div>
  );
}
