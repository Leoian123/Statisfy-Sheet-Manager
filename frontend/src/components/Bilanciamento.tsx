/* D506: la scheda «Bilanciamento» delle regole del Master: i numeri che bilanciano il gioco (l'esponente delle rarità
   delle creature, colpire minimo e massimo e gli altri numeri del combattimento, l'EXP) e le fasce della vita a
   parole. Ogni numero è una regola (app/regole.py, `gruppo` = "bilanciamento"); le fasce sono dati (/api/fasce-vita). */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { fasceVitaApi, type FasciaVita } from "../api/fasceVita";
import type { Regola } from "../api/pgAbilita";
import { talentiLivelloApi, type TalentoLivello } from "../api/talentiLivello";
import { InlineError } from "./Status";
import { useToast } from "./Toast";

const nf = (x: number) => (Math.round(x * 1000) / 1000).toLocaleString("it-IT");

/** Un numero delle regole: si scrive e si salva uscendo dal campo (o con Invio); il seme e i limiti al passaggio. */
function NumeroRegola({ r, busy, onCambia }: { r: Regola; busy: boolean; onCambia: (r: Regola, v: number) => void }) {
  const toast = useToast();
  const [txt, setTxt] = useState(String(r.valore));
  useEffect(() => setTxt(String(r.valore)), [r.valore]);
  const v = Number(txt.replace(",", "."));
  const valido = txt.trim() !== "" && Number.isFinite(v) && v >= r.min && v <= r.max;
  const salva = () => { if (valido && v !== r.valore) onCambia(r, v); else if (!valido) {
    toast("REGOLE", [`«${r.nome}»: ${txt.trim() || "vuoto"} non vale, serve un numero fra ${nf(r.min)} e ${nf(r.max)}. Resta ${nf(r.valore)}.`], { bad: true });
    setTxt(String(r.valore));
  } };
  return (
    <label className="small" title={`${r.descrizione}\nSeme ${nf(r.seed)} · fra ${nf(r.min)} e ${nf(r.max)}`}
      style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
      <span>{r.nome}{r.valore !== r.seed && <span className="xs muted"> · seme {nf(r.seed)}</span>}</span>
      <input className="input num" style={{ width: 90 }} inputMode="decimal" value={txt} disabled={busy} aria-invalid={!valido}
        onChange={(e) => setTxt(e.target.value)} onBlur={salva} onKeyDown={(e) => { if (e.key === "Enter") salva(); }} />
    </label>
  );
}

/** Le fasce della vita: nome e soglia, dalla più alta; si salvano tutte insieme (il server dice se si sovrappongono). */
function FasceVitaEditor() {
  const [fasce, setFasce] = useState<FasciaVita[] | null>(null);
  const [salvate, setSalvate] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let alive = true;
    fasceVitaApi.leggi().then((r) => { if (alive) { setFasce(r.fasce); setSalvate(JSON.stringify(r.fasce)); } })
      .catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, []);
  if (!fasce) return <InlineError message={err} />;
  const cambiate = JSON.stringify(fasce) !== salvate;
  const metti = (i: number, f: Partial<FasciaVita>) => setFasce(fasce.map((x, j) => (j === i ? { ...x, ...f } : x)));
  async function salva() {
    setBusy(true);
    setErr(null);
    try {
      const r = await fasceVitaApi.imposta(fasce!);
      setFasce(r.fasce);
      setSalvate(JSON.stringify(r.fasce));
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="stack" style={{ gap: 4 }}>
      <span className="label" title="Chi non vede i numeri della vita di qualcuno legge la parola della fascia e una barra a occhio. Una fascia vale sopra la sua soglia (in % della vita massima); quella a 100 a vita piena; a 0 Vita si è «Inerme».">
        Fasce della vita
      </span>
      {fasce.map((f, i) => (
        <div key={i} className="row small" style={{ gap: 6 }}>
          <input className="input" style={{ flex: 1 }} maxLength={60} value={f.nome} aria-label="Nome della fascia"
            onChange={(e) => metti(i, { nome: e.target.value })} />
          <span className="xs muted">sopra il</span>
          <input className="input num" style={{ width: 64 }} type="number" min={0} max={100} value={f.soglia} aria-label="Soglia in %"
            onChange={(e) => metti(i, { soglia: Number(e.target.value) })} />
          <span className="xs muted">%</span>
          <button type="button" className="btn ghost" disabled={busy || fasce.length <= 2} title="Togli la fascia"
            onClick={() => setFasce(fasce.filter((_, j) => j !== i))}>×</button>
        </div>
      ))}
      <div className="row small" style={{ gap: 6 }}>
        <button type="button" className="btn ghost" disabled={busy || fasce.length >= 12}
          onClick={() => setFasce([...fasce, { nome: "", soglia: 50 }])}>Aggiungi</button>
        <span className="spacer" />
        {cambiate && <span className="xs muted">Modifiche non salvate</span>}
        <button type="button" className="btn primary" disabled={busy || !cambiate} onClick={salva}>Salva le fasce</button>
      </div>
      <InlineError message={err} />
    </div>
  );
}

/** D570: la scala dei talenti: a quale livello spetta un talento, e di quale rarità. Si salva tutta insieme. */
function ScalaTalentiEditor() {
  const [rarita, setRarita] = useState<{ id: number; nome: string }[]>([]);
  const [righe, setRighe] = useState<TalentoLivello[] | null>(null);
  const [salvate, setSalvate] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const metti = (r: TalentoLivello[]) => { setRighe(r); setSalvate(JSON.stringify(r)); };
  useEffect(() => {
    let alive = true;
    talentiLivelloApi.leggi().then((r) => { if (alive) { metti(r.livelli); setRarita(r.rarita); } }).catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, []);
  if (!righe) return <InlineError message={err} />;
  const cambiate = JSON.stringify(righe) !== salvate;
  const cambia = (i: number, x: Partial<TalentoLivello>) => setRighe(righe.map((r, j) => (j === i ? { ...r, ...x } : r)));
  async function salva() {
    setBusy(true);
    setErr(null);
    try {
      metti((await talentiLivelloApi.imposta(righe!)).livelli);
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="stack" style={{ gap: 4 }}>
      <span className="label" title="Quando un PG sale a uno di questi livelli gli spetta un talento della rarità indicata: il Master riceve un avviso e lo sceglie. Un livello che non c'è non dà nulla.">
        Talenti per livello
      </span>
      <div className="stack scroll-y" style={{ gap: 4, maxHeight: 260 }}>
        {righe.map((r, i) => (
          <div key={i} className="row small" style={{ gap: 6 }}>
            <span className="xs muted">livello</span>
            <input className="input num" style={{ width: 72 }} type="number" min={1} value={r.livello} aria-label="Livello"
              onChange={(e) => cambia(i, { livello: Number(e.target.value) })} />
            <select className="input" style={{ flex: 1 }} value={r.rarita_id} aria-label={`Rarità del talento al livello ${r.livello}`}
              onChange={(e) => cambia(i, { rarita_id: Number(e.target.value) })}>
              {rarita.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
            </select>
            <button type="button" className="btn ghost" disabled={busy || righe.length <= 1} title="Togli il livello"
              aria-label={`Togli il livello ${r.livello}`} onClick={() => setRighe(righe.filter((_, j) => j !== i))}>×</button>
          </div>
        ))}
      </div>
      <div className="row small" style={{ gap: 6 }}>
        <button type="button" className="btn ghost" disabled={busy || !rarita.length}
          onClick={() => setRighe([...righe, { livello: Math.max(0, ...righe.map((r) => r.livello)) + 5, rarita_id: rarita[0].id, rarita: rarita[0].nome }])}>Aggiungi</button>
        <span className="spacer" />
        {cambiate && <span className="xs muted">Modifiche non salvate</span>}
        <button type="button" className="btn primary" disabled={busy || !cambiate} onClick={salva}>Salva la scala</button>
      </div>
      <InlineError message={err} />
    </div>
  );
}

/** Ogni altro numero delle regole, con la ricerca: nome, spiegazione o chiave. */
export function NumeriRegole({ regole, busy, onCambia }: { regole: Regola[]; busy: boolean; onCambia: (r: Regola, v: number) => void }) {
  const [q, setQ] = useState("");
  const parole = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const viste = regole.filter((r) => { const t = `${r.nome} ${r.descrizione} ${r.chiave}`.toLowerCase(); return parole.every((p) => t.includes(p)); });
  return (
    <div className="stack" style={{ gap: 8 }}>
      <input className="input" type="search" value={q} maxLength={60} placeholder="Cerca una regola" aria-label="Cerca una regola"
        onChange={(e) => setQ(e.target.value)} />
      <div className="stack scroll-y" style={{ gap: 4, maxHeight: 360 }}>
        {viste.map((r) => <NumeroRegola key={r.chiave} r={r} busy={busy} onCambia={onCambia} />)}
        {!viste.length && <p className="small muted">Nessuna regola.</p>}
      </div>
    </div>
  );
}

export function Bilanciamento({ regole, busy, onCambia }: { regole: Regola[]; busy: boolean; onCambia: (r: Regola, v: number) => void }) {
  return (
    <div className="stack" style={{ gap: 10 }}>
      <div className="stack scroll-y" style={{ gap: 4, maxHeight: 320 }}>
        {regole.map((r) => <NumeroRegola key={r.chiave} r={r} busy={busy} onCambia={onCambia} />)}
      </div>
      <FasceVitaEditor />
      <ScalaTalentiEditor />
    </div>
  );
}
