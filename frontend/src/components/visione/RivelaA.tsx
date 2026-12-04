/* «Rivela a…» (D354 passo 5): l'unico modo di scrivere una visione del Master, ovunque. Il pulsante accanto a una cosa
   (un PNG, un combattente, un legame, una missione, una relazione) apre questa finestra già sul suo dato; la pagina
   «Visione» usa lo stesso modulo (`ModuloVisione`) con il dato da scegliere. Qui niente regole: le decide il server
   (app/visione.py), che dice anche il perché («Perché?», `spiega`). */
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { errorText } from "../../api/client";
import {
  NARRATIVO, NOMI_CAMPI, NOMI_TIPO_DATO, NOMI_TIPO_OSS, PORTATORI, visioneApi,
  type Rif, type Scelte, type Spiegazione, type TipoDato, type TipoOss, type Visione,
} from "../../api/visione";
import { InlineError } from "../Status";
import "../../styles/mech.css";
import "../../styles/visione.css";

export const GRADI = ["nulla", "esiste", "minimo", "esatto", "intero"];

/** Il grado come lo legge il Master: per il narrativo «lo sa» / «non lo sa» (D373). */
export function testoGrado(dato: TipoDato, g: number): string {
  if (NARRATIVO.includes(dato)) return g >= 3 ? "lo sa" : "non lo sa";
  return GRADI[g] ?? String(g);
}

export function rigaVisione(v: Visione): string {
  const campo = v.campo ? ` · ${NOMI_CAMPI[v.campo] ?? v.campo}` : "";
  const da = v.fonte === "altri" ? ` · gliel'ha detto ${v.da?.nome ?? "qualcuno"}` : "";
  return `${v.osservatore.nome} (${NOMI_TIPO_OSS[v.osservatore.tipo]}) → ${v.dato.nome}${campo}: ${testoGrado(v.dato.tipo, v.grado)}${da}`;
}

let scelteInCache: Promise<Scelte> | null = null;
/** Chi può guardare e che cosa si può rivelare: una volta per pagina (`nuove` le rilegge). */
export function useScelte(nuove = 0): { scelte: Scelte | null; errore: string | null } {
  const [scelte, setScelte] = useState<Scelte | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    if (nuove > 0 || !scelteInCache) scelteInCache = visioneApi.scelte();
    scelteInCache.then((s) => { if (vivo) setScelte(s); }, (e) => { scelteInCache = null; if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [nuove]);
  return { scelte, errore };
}

const chiave = (r: Rif) => `${r.tipo}:${r.id}`;
const daChiave = <T extends string>(k: string): Rif<T> | null => {
  const [tipo, id] = k.split(":");
  return tipo && Number(id) ? { tipo: tipo as T, id: Number(id) } : null;
};

/** Il modulo: chi guarda, (il dato, se non è fissato), il campo, il grado, una nota; e «Perché?». */
export function ModuloVisione({ dato: fisso, scelte, onScritta }: {
  dato?: Rif<TipoDato> | null; scelte: Scelte; onScritta: () => void;
}) {
  const [oss, setOss] = useState("");
  const [dat, setDat] = useState(fisso ? chiave(fisso) : "");
  const [campo, setCampo] = useState("");
  const [grado, setGrado] = useState(3);
  const [nota, setNota] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [perche, setPerche] = useState<Spiegazione | null>(null);
  const datoRif = fisso ?? daChiave<TipoDato>(dat);
  const ossRif = daChiave<TipoOss>(oss);
  const narrativo = !!datoRif && NARRATIVO.includes(datoRif.tipo);
  const conCampo = !!datoRif && PORTATORI.includes(datoRif.tipo);
  useEffect(() => { setPerche(null); }, [oss, dat, campo]);
  useEffect(() => { if (narrativo && grado !== 0 && grado !== 3) setGrado(3); if (!conCampo) setCampo(""); }, [narrativo, conCampo]); // eslint-disable-line react-hooks/exhaustive-deps

  const perTipo = <T extends { tipo: string }>(xs: T[]) => {
    const g = new Map<string, T[]>();
    xs.forEach((x) => g.set(x.tipo, [...(g.get(x.tipo) ?? []), x]));
    return [...g.entries()];
  };

  async function scrivi() {
    if (!ossRif || !datoRif) return;
    setBusy(true);
    setErr(null);
    try {
      await visioneApi.scrivi({ osservatore: ossRif, dato: datoRif, campo, grado, nota });
      setNota("");
      if (perche) setPerche(await visioneApi.spiega(ossRif, datoRif, campo));  // il perché di prima non vale più
      onScritta();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  async function spiega() {
    if (!ossRif || !datoRif) return;
    setErr(null);
    try { setPerche(await visioneApi.spiega(ossRif, datoRif, campo)); } catch (e) { setErr(errorText(e)); }
  }

  return (
    <div className="vi-modulo stack">
      <label className="vi-campo">
        <span className="label">Chi guarda</span>
        <select className="input" value={oss} onChange={(e) => setOss(e.target.value)}>
          <option value="">Scegli…</option>
          {perTipo(scelte.osservatori).map(([t, xs]) => (
            <optgroup key={t} label={NOMI_TIPO_OSS[t as TipoOss]}>
              {xs.map((x) => <option key={chiave(x)} value={chiave(x)}>{x.nome}</option>)}
            </optgroup>
          ))}
        </select>
      </label>
      {!fisso && (
        <label className="vi-campo">
          <span className="label">Che cosa</span>
          <select className="input" value={dat} onChange={(e) => setDat(e.target.value)}>
            <option value="">Scegli…</option>
            {perTipo(scelte.dati).map(([t, xs]) => (
              <optgroup key={t} label={NOMI_TIPO_DATO[t as TipoDato]}>
                {xs.map((x) => <option key={chiave(x)} value={chiave(x)}>{x.nome}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
      )}
      <div className="row vi-riga">
        {conCampo && (
          <label className="vi-campo">
            <span className="label">Campo</span>
            <select className="input" value={campo} onChange={(e) => setCampo(e.target.value)}>
              {Object.entries(NOMI_CAMPI).map(([v, n]) => <option key={v} value={v}>{n}</option>)}
            </select>
          </label>
        )}
        <label className="vi-campo">
          <span className="label">Grado</span>
          <select className="input" value={grado} onChange={(e) => setGrado(Number(e.target.value))}>
            {narrativo
              ? <><option value={3}>Lo sa</option><option value={0}>Non lo sa (anche se dovrebbe)</option></>
              : GRADI.map((g, i) => <option key={g} value={i}>{g}</option>)}
          </select>
        </label>
      </div>
      <label className="vi-campo">
        <span className="label">Nota (facoltativa)</span>
        <input className="input" value={nota} maxLength={500} onChange={(e) => setNota(e.target.value)} placeholder="Come l'ha saputo…" />
      </label>
      <p className="hint">Una riga del Master vince su tutto il resto, anche se abbassa: «non lo sa» nasconde ciò che sarebbe pubblico.</p>
      {err && <InlineError message={err} />}
      <div className="row">
        <button type="button" className="btn gold" disabled={busy || !ossRif || !datoRif} onClick={scrivi}>Scrivi la visione</button>
        <button type="button" className="btn ghost" disabled={!ossRif || !datoRif} onClick={spiega}>Perché vede così?</button>
      </div>
      {perche && <Perche s={perche} dato={datoRif!.tipo} />}
    </div>
  );
}

/** La risposta di «Perché?»: il grado che vale e tutte le fonti, la vincente per prima. */
export function Perche({ s, dato }: { s: Spiegazione; dato: TipoDato }) {
  return (
    <div className="vi-perche">
      <p className="small"><b>Vede: {testoGrado(dato, s.grado)}</b></p>
      <ol className="small">
        {s.fonti.map((f, i) => (
          <li key={i} className={i === 0 ? "vi-vince" : "muted"}>{f.perche} <span className="muted">({testoGrado(dato, f.grado)})</span></li>
        ))}
      </ol>
    </div>
  );
}

/** Le righe scritte su un dato (o tutte), ognuna da togliere. */
export function RigheVisione({ righe, onTolta, vuoto }: { righe: Visione[]; onTolta: () => void; vuoto: ReactNode }) {
  const [err, setErr] = useState<string | null>(null);
  async function togli(v: Visione) {
    setErr(null);
    try { await visioneApi.togli(v.id); onTolta(); } catch (e) { setErr(errorText(e)); }
  }
  if (!righe.length) return <p className="small muted">{vuoto}</p>;
  return (
    <>
      <ul className="vi-righe">
        {righe.map((v) => (
          <li key={v.id} title={[v.nota, v.at && `Scritta il ${v.at.slice(0, 10)}`].filter(Boolean).join("\n") || undefined}>
            <span className="vi-testo">{rigaVisione(v)}{v.nota && <span className="muted"> · {v.nota}</span>}</span>
            <button type="button" className="btn ghost tv-mini" aria-label={`Togli: ${rigaVisione(v)}`} onClick={() => togli(v)}>Togli</button>
          </li>
        ))}
      </ul>
      {err && <InlineError message={err} />}
    </>
  );
}

/** La finestra su un dato: le sue righe e il modulo. */
export function RivelaAFinestra({ dato, chiudi }: { dato: Rif<TipoDato> & { nome?: string }; chiudi: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const { scelte, errore } = useScelte();
  const [righe, setRighe] = useState<Visione[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  useEffect(() => { const d = ref.current; if (d && !d.open) d.showModal(); }, []);
  useEffect(() => {
    visioneApi.elenco(dato).then((r) => { setRighe(r.visioni); setErr(null); }, (e) => setErr(errorText(e)));
  }, [dato.tipo, dato.id, nonce]); // eslint-disable-line react-hooks/exhaustive-deps
  const nome = useMemo(() => dato.nome ?? scelte?.dati.find((x) => x.tipo === dato.tipo && x.id === dato.id)?.nome ?? `${NOMI_TIPO_DATO[dato.tipo]} #${dato.id}`,
    [dato, scelte]);
  const titolo = `Rivela a… · ${nome}`;
  return createPortal(
    <dialog ref={ref} className="mc-dlg vi-dlg" aria-label={titolo} onCancel={(e) => { e.preventDefault(); chiudi(); }}>
      <div className="mc-dlgh">
        <h3 className="mc-dlgt">{titolo}</h3>
        <button type="button" className="btn icon ghost" aria-label="Chiudi" onClick={chiudi}>✕</button>
      </div>
      <div className="mc-dlgb stack">
        <span className="label">Già scritto</span>
        {righe ? <RigheVisione righe={righe} onTolta={() => setNonce((n) => n + 1)} vuoto="Nessuna riga: valgono le altre fonti (esserne parte, percepire, la partenza)." />
          : !err && <p className="small muted">Carico…</p>}
        {(err || errore) && <InlineError message={err ?? errore} />}
        <span className="label">Nuova riga</span>
        {scelte && <ModuloVisione dato={dato} scelte={scelte} onScritta={() => setNonce((n) => n + 1)} />}
      </div>
      <div className="row mc-dlgf"><button type="button" className="btn" onClick={chiudi}>Chiudi</button></div>
    </dialog>,
    document.body,
  );
}

/** Il pulsante «Rivela a…» accanto a una cosa (solo il Master lo mostra). */
export function RivelaA({ dato, etichetta = "Rivela a…", className = "btn ghost tv-mini" }: {
  dato: Rif<TipoDato> & { nome?: string }; etichetta?: string; className?: string;
}) {
  const [aperta, setAperta] = useState(false);
  return (
    <>
      <button type="button" className={className} title="Chi lo vede e con che grado (D354)" onClick={(e) => { e.stopPropagation(); setAperta(true); }}>{etichetta}</button>
      {aperta && <RivelaAFinestra dato={dato} chiudi={() => setAperta(false)} />}
    </>
  );
}
