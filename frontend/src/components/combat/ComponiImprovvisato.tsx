/* «Improvvisa» (D401–D403): un incantesimo dato al momento, senza definizione nel catalogo. Il giocatore sceglie le
   sfere (quelle non studiate valgono grado 0), scrive la meccanica (dai modelli o a mano) e propone il livello
   richiesto, che il Master conferma o fissa. Si parte anche da una bozza: la fusione di incantesimi che il PG conosce
   (D402) o ciò che ha visto lanciare (D403). D446: la fusione mostra una tendina per ogni parte componibile (sfere,
   effetti e bersagli, durata, azione, livello, rischio, etichette, colpire…) con il valore di partenza, il più
   favorevole, e le alternative: si sceglie solo fra i valori delle fonti, il server lo controlla. Il componente
   restituisce la definizione (o null se incompleta). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { improvvisatiApi, type BozzaImprovvisata, type Definizione, type ImprovvisatiPg, type ValoreParte, type Visto } from "../../api/improvvisati";
import type { Mech, MechVocabulary } from "../../api/mech";
import { ticketsApi } from "../../api/tickets";
import { blankMech, MechEditor } from "../mech/MechEditor";
import { testoOraVera } from "../../lib/calendario";
import { regola } from "../../lib/vocabolari";

interface Props {
  pgId: number;
  onChange: (d: Definizione | null) => void;
}

export function ComponiImprovvisato({ pgId, onChange }: Props) {
  const [dati, setDati] = useState<ImprovvisatiPg | null>(null);
  const [visti, setVisti] = useState<Visto[]>([]);
  const [vocab, setVocab] = useState<MechVocabulary | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [nome, setNome] = useState("");
  const [descr, setDescr] = useState("");
  const [sfere, setSfere] = useState<number[]>([]);
  const [livello, setLivello] = useState(1);
  const [mech, setMech] = useState<Mech>(() => blankMech("incantesimo"));
  const [fonti, setFonti] = useState<number[]>([]);
  const [daVisti, setDaVisti] = useState<number[]>([]);
  const [citati, setCitati] = useState<{ fonti: number[]; visti: number[] }>({ fonti: [], visti: [] });
  const [nota, setNota] = useState<string | null>(null);
  const [ver, setVer] = useState(0);
  /** D446: la bozza della fusione con le sue parti, e le scelte del giocatore */
  const [fusa, setFusa] = useState<BozzaImprovvisata | null>(null);

  useEffect(() => {
    let vivo = true;
    Promise.all([improvvisatiApi.pg(pgId), improvvisatiApi.visti(pgId), ticketsApi.incantoMeta()])
      .then(([d, v, m]) => { if (vivo) { setDati(d); setVisti(v.visti); setVocab(m.mech ?? null); setErr(null); } })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [pgId]);

  const pronta = nome.trim().length >= 2 && sfere.length > 0 && mech.effetti.length > 0;
  useEffect(() => {
    onChange(pronta ? {
      nome: nome.trim(), descrizione: descr.trim(), sfere, livello_lancio: livello, mech,
      ...(citati.fonti.length ? { fonti: citati.fonti } : {}), ...(citati.visti.length ? { visti: citati.visti } : {}),
    } : null);
  }, [pronta, nome, descr, sfere, livello, mech, citati]); // eslint-disable-line react-hooks/exhaustive-deps

  async function bozza(scelte: Record<string, ValoreParte> = {}) {
    try {
      const b = await improvvisatiApi.bozza(pgId, fonti, daVisti, scelte);
      setFusa(b);
      setNome(b.nome); setDescr(b.descrizione ?? ""); setSfere(b.sfere); setMech(b.mech);
      if (b.livello_lancio != null) setLivello(b.livello_lancio);
      setCitati({ fonti: b.fonti ?? [], visti: b.visti ?? [] });
      setNota(b.livello_lancio != null ? `Livello proposto ${b.livello_lancio}: lo conferma o lo fissa il Master.` : "Il livello lo fissa il Master.");
      setVer((v) => v + 1); setErr(null);
    } catch (e) { setErr(errorText(e)); }
  }
  const alterna = (xs: number[], x: number) => (xs.includes(x) ? xs.filter((y) => y !== x) : [...xs, x]);

  if (err && !dati) return <p className="hint bad" role="alert">{err}</p>;
  if (!dati || !vocab) return <p className="small muted">Carico sfere e modelli…</p>;
  return (
    <div className="stack imp" style={{ gap: 8 }}>
      {(dati.incantesimi.length > 0 || visti.length > 0) && (
        <details>
          <summary className="small">Parti da una bozza: fondi incantesimi o imita ciò che hai visto</summary>
          <div className="stack" style={{ gap: 4 }}>
            {dati.incantesimi.length > 0 && <span className="label">Incantesimi che conosci (D402)</span>}
            <div className="row wrap">
              {dati.incantesimi.map((a) => (
                <button key={a.id} type="button" className="chip" aria-pressed={fonti.includes(a.id)}
                  onClick={() => setFonti((f) => alterna(f, a.id))}>{a.nome}{a.livello_lancio ? ` · L${a.livello_lancio}` : ""}</button>
              ))}
            </div>
            {visti.length > 0 && <span className="label">Visti lanciare (D403)</span>}
            <div className="row wrap scroll-y" style={{ maxHeight: 120 }}>
              {visti.map((v) => (
                <button key={v.id} type="button" className="chip" aria-pressed={daVisti.includes(v.id)}
                  title={`${v.descrizione}\nDa ${v.chi.nome || "?"}, ${testoOraVera(v.at)}\nSfere riconosciute: ${v.sfere.map((s) => s.nome).join(", ") || "nessuna"}`}
                  onClick={() => setDaVisti((x) => alterna(x, v.id))}>{v.nome}</button>
              ))}
            </div>
            <button type="button" className="btn ghost" disabled={!fonti.length && !daVisti.length} onClick={() => bozza()}>Crea la bozza</button>
            {fusa?.parti && fusa.parti.length > 0 && (
              <div className="stack scroll-y" style={{ gap: 4, maxHeight: 260 }} role="group" aria-label="Da quale fonte prendere ogni parte">
                <span className="label" title="Ogni parte parte dal valore più favorevole fra le fonti (livello e rischio: il più alto). Si sceglie solo fra le fonti.">
                  Da quale fonte, parte per parte{fusa.fonti_massime ? <small className="muted"> · fonti al massimo {fusa.fonti_massime}</small> : null}</span>
                {fusa.parti.map((p) => (
                  <label key={p.chiave} className="row-between xs" title={p.opzioni.find((o) => o.valore === p.default)?.testo}>
                    <span>{p.nome}</span>
                    <select className="input" aria-label={p.nome} value={String(p.scelta)}
                      onChange={(e) => bozza({ ...(fusa.scelte ?? {}), [p.chiave]: e.target.value === "tutte" ? "tutte" : Number(e.target.value) })}>
                      {p.opzioni.map((o) => <option key={String(o.valore)} value={String(o.valore)}>{o.testo}{o.valore === p.default ? " (di partenza)" : ""}</option>)}
                    </select>
                  </label>
                ))}
                <span className="xs muted">Cambiare una parte rifà la bozza: le modifiche scritte a mano sotto si perdono.</span>
              </div>
            )}
          </div>
        </details>
      )}
      <label className="field"><span className="label">Nome</span>
        <input className="input" maxLength={120} value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Come lo chiami" /></label>
      <label className="field"><span className="label">Che cosa fa</span>
        <textarea className="input" rows={2} maxLength={4000} value={descr} onChange={(e) => setDescr(e.target.value)} /></label>
      <div className="field"><span className="label">Sfere</span>
        <div className="row wrap">
          {dati.sfere.map((s) => (
            <button key={s.id} type="button" className="chip" aria-pressed={sfere.includes(s.id)}
              title={s.studiata ? "Studiata: vale il tuo grado" : "Non la conosci: vale grado 0 (overcast)"}
              onClick={() => setSfere((x) => alterna(x, s.id))}>{s.nome}{s.studiata ? "" : " · 0"}</button>
          ))}
        </div>
      </div>
      <label className="field" title="Il livello richiesto: lo conferma o lo fissa il Master"><span className="label">Livello richiesto</span>
        <input className="input num" type="number" min={1} max={regola("magia_livello_massimo")} value={livello}
          onChange={(e) => setLivello(Math.max(1, Math.min(regola("magia_livello_massimo"), Number(e.target.value) || 1)))} /></label>
      {nota && <p className="xs muted">{nota}</p>}
      <MechEditor key={ver} value={mech} onChange={(m) => m && setMech(m)} vocab={vocab} kindHint="incantesimo" lockKind stripTemplateCosts required />
      {err && <p className="hint bad" role="alert">{err}</p>}
      {!pronta && <p className="xs muted">Servono un nome, almeno una sfera e un effetto.</p>}
    </div>
  );
}
