/* «Rivela a…» (D354 passo 5; D592): il Master dà un permesso («Può vederlo») o una notizia («Glielo dici»), ovunque. Il pulsante accanto a una cosa
   (un PNG, un combattente, un legame, una missione, una relazione) apre questa finestra già sul suo dato; la pagina
   «Visione» usa lo stesso modulo (`ModuloVisione`) con il dato da scegliere. Qui niente regole: le decide il server
   (app/visione.py), che dice anche il perché («Perché?», `spiega`). */
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { errorText } from "../../api/client";
import {
  nomeTipoDato, nomeTipoOss, visioneApi,
  type Rif, type Scelte, type SpiegazioneVisione, type TipoDatoVisione, type TipoOss, type Visione,
} from "../../api/visione";
import { ricordiApi } from "../../api/ricordi";
import { testoBreve } from "../../lib/calendario";
import { campiDi, gradiDi, nomeCampo } from "../../lib/visione";
import { DataGioco, erroreData } from "../DataGioco";
import { InlineError } from "../Status";
import "../../styles/mech.css";
import "../../styles/visione.css";

/** Il grado come lo legge il Master: di ciò che si sa o no (D373, D596) «lo sa», «sa che c'è, non che cosa», «non lo sa»;
 *  di un luogo (D595) che cosa ne sa. */
export function testoGrado(dato: TipoDatoVisione, g: number, campo = ""): string {
  const gradi = gradiDi(dato, campo, dato === "innesco");
  const nome = gradi.filter((x) => x.g <= g).pop()?.nome ?? String(g);
  return nome.charAt(0).toLowerCase() + nome.slice(1);
}

export function rigaVisione(v: Visione): string {
  const campo = v.campo ? ` · ${nomeCampo(v.dato.tipo, v.campo)}` : "";
  const fine = v.al != null ? ` al ${testoBreve(v.al)}` : "";
  const periodo = v.dal > 0 || fine ? ` · dal ${testoBreve(v.dal)}${fine}` : "";
  return `${v.osservatore.nome} (${nomeTipoOss(v.osservatore.tipo)}) → ${v.dato.nome}${campo}: ${testoGrado(v.dato.tipo, v.grado, v.campo)}${periodo}`;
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

/** Il modulo: permesso o notizia, chi guarda, (il dato, se non è fissato), il campo, il grado; e «Perché?». Di un permesso
 *  una nota e, se serve, da che giorno vale; di una notizia chi la dice, le parole e il giorno. */
export function ModuloVisione({ dato: fisso, scelte, onScritta }: {
  dato?: (Rif<TipoDatoVisione> & { esiti?: boolean }) | null; scelte: Scelte; onScritta: () => void;
}) {
  const [oss, setOss] = useState("");
  const [dat, setDat] = useState(fisso ? chiave(fisso) : "");
  const [campo, setCampo] = useState("");
  const [grado, setGrado] = useState(3);
  const [nota, setNota] = useState("");
  const [modo, setModo] = useState<"permesso" | "notizia">("permesso");
  const [da, setDa] = useState("");
  const [testo, setTesto] = useState("");
  const [altroGiorno, setAltroGiorno] = useState(false);
  const [giorno, setGiorno] = useState<number | null>(scelte.ora);
  const [detto, setDetto] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [perche, setPerche] = useState<SpiegazioneVisione | null>(null);
  const datoRif = fisso ?? daChiave<TipoDatoVisione>(dat);
  const ossRif = daChiave<TipoOss>(oss);
  const campi = datoRif ? campiDi(datoRif.tipo) : [];
  const esiti = modo === "permesso" && !!(fisso?.esiti ?? scelte.dati.find((x) => x.tipo === datoRif?.tipo && x.id === datoRif?.id)?.esiti);
  const gradi = datoRif ? gradiDi(datoRif.tipo, campo, esiti).filter((x) => modo === "permesso" || x.g > 0) : [];
  useEffect(() => { setPerche(null); }, [oss, dat, campo]);
  useEffect(() => { setDetto(false); }, [oss, dat, campo, modo]);
  useEffect(() => {
    if (gradi.length && !gradi.some((x) => x.g === grado)) setGrado(3);
    if (!campi.some((c) => c.v === campo)) setCampo("");
  }, [datoRif?.tipo, modo, esiti]); // eslint-disable-line react-hooks/exhaustive-deps

  const perTipo = <T extends { tipo: string }>(xs: T[]) => {
    const g = new Map<string, T[]>();
    xs.forEach((x) => g.set(x.tipo, [...(g.get(x.tipo) ?? []), x]));
    return [...g.entries()];
  };

  async function scrivi() {
    if (!ossRif || !datoRif) return;
    if (altroGiorno && giorno === null) { setErr(erroreData()); return; }
    const quando = altroGiorno ? giorno! : undefined;
    setBusy(true);
    setErr(null);
    try {
      if (modo === "notizia") {
        await ricordiApi.notizia({ a: ossRif, dato: datoRif, campo, grado, da: daChiave(da) ?? undefined, testo: testo.trim() || undefined, ora: quando });
        setTesto("");
        setDetto(true);
        return;
      }
      await visioneApi.scrivi({ osservatore: ossRif, dato: datoRif, campo, grado, nota, dal: quando });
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
      <div className="row" role="radiogroup" aria-label="In che modo">
        <label className="small"><input type="radio" name="vi-modo" checked={modo === "permesso"} onChange={() => setModo("permesso")} /> Può vederlo</label>
        <label className="small"><input type="radio" name="vi-modo" checked={modo === "notizia"} onChange={() => setModo("notizia")} /> Glielo dici</label>
      </div>
      <p className="hint">{modo === "permesso"
        ? "Un permesso: lo vede com'è, sempre aggiornato, finché non lo togli. Vince su tutto il resto, anche se abbassa: «non lo sa» nasconde ciò che sarebbe pubblico."
        : "Una notizia: gli resta solo il ricordo, con la sua data. Non si aggiorna da sola. A un'organizzazione va nel suo archivio."}</p>
      <label className="vi-campo">
        <span className="label">{modo === "permesso" ? "Chi guarda" : "A chi"}</span>
        <select className="input" value={oss} onChange={(e) => setOss(e.target.value)}>
          <option value="">Scegli…</option>
          {perTipo(scelte.osservatori).map(([t, xs]) => (
            <optgroup key={t} label={nomeTipoOss(t as TipoOss)}>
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
              <optgroup key={t} label={nomeTipoDato(t as TipoDatoVisione)}>
                {xs.map((x) => <option key={chiave(x)} value={chiave(x)}>{x.nome}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
      )}
      <div className="row vi-riga">
        {campi.length > 0 && (
          <label className="vi-campo">
            <span className="label">{datoRif?.tipo === "luogo" ? "Che parte" : "Campo"}</span>
            <select className="input" value={campo} onChange={(e) => setCampo(e.target.value)}>
              {campi.map((c) => <option key={c.v} value={c.v}>{c.nome}</option>)}
            </select>
          </label>
        )}
        <label className="vi-campo">
          <span className="label">Grado</span>
          <select className="input" value={grado} onChange={(e) => setGrado(Number(e.target.value))}>
            {gradi.map((x) => <option key={x.g} value={x.g}>{x.nome}</option>)}
          </select>
        </label>
      </div>
      {modo === "permesso" ? (
        <label className="vi-campo">
          <span className="label">Nota (facoltativa)</span>
          <input className="input" value={nota} maxLength={500} onChange={(e) => setNota(e.target.value)} placeholder="Come l'ha saputo…" />
        </label>
      ) : (
        <>
          <label className="vi-campo">
            <span className="label">Chi glielo dice</span>
            <select className="input" value={da} onChange={(e) => setDa(e.target.value)}>
              <option value="">Il Master</option>
              {perTipo(scelte.osservatori.filter((x) => x.tipo === "pg" || x.tipo === "npc")).map(([t, xs]) => (
                <optgroup key={t} label={nomeTipoOss(t as TipoOss)}>{xs.map((x) => <option key={chiave(x)} value={chiave(x)}>{x.nome}</option>)}</optgroup>
              ))}
            </select>
          </label>
          <label className="vi-campo">
            <span className="label">Che cosa gli dice (vuoto: com'è adesso)</span>
            <textarea className="input" rows={2} value={testo} maxLength={500} onChange={(e) => setTesto(e.target.value)} placeholder="Anche il falso: non riceve nessun avviso" />
          </label>
        </>
      )}
      <div className="row">
        <label className="small"><input type="checkbox" checked={altroGiorno} onChange={(e) => setAltroGiorno(e.target.checked)} />{" "}
          {modo === "permesso" ? "Vale da un altro giorno" : "La notizia è di un altro giorno"}</label>
        {altroGiorno && <DataGioco ora={giorno ?? scelte.ora} onChange={setGiorno} etichetta={modo === "permesso" ? "Vale dal" : "Di che giorno è"} />}
      </div>
      {err && <InlineError message={err} />}
      <div className="row">
        <button type="button" className="btn gold" disabled={busy || !ossRif || !datoRif} onClick={scrivi}>{modo === "permesso" ? "Dai il permesso" : "Dillo"}</button>
        {detto && <span className="small" role="status">Detto.</span>}
        <button type="button" className="btn ghost" disabled={!ossRif || !datoRif} onClick={spiega}>Perché vede così?</button>
      </div>
      {perche && <Perche s={perche} dato={datoRif!.tipo} campo={campo} />}
    </div>
  );
}

/** La risposta di «Perché?»: il grado che vale e tutte le fonti, la vincente per prima. */
export function Perche({ s, dato, campo = "" }: { s: SpiegazioneVisione; dato: TipoDatoVisione; campo?: string }) {
  return (
    <div className="vi-perche">
      <p className="small"><b>Vede: {testoGrado(dato, s.grado, campo)}</b></p>
      <ol className="small">
        {s.fonti.map((f, i) => (
          <li key={i} className={i === 0 ? "vi-vince" : "muted"}>{f.perche} <span className="muted">({testoGrado(dato, f.grado, campo)})</span></li>
        ))}
      </ol>
    </div>
  );
}

/** I permessi su un dato (o tutti), ognuno da togliere: da allora non vale più e resta fra i finiti (D592). */
export function RigheVisione({ righe, onTolta, vuoto }: { righe: Visione[]; onTolta: () => void; vuoto: ReactNode }) {
  const [err, setErr] = useState<string | null>(null);
  async function togli(v: Visione) {
    setErr(null);
    try { await visioneApi.togli(v.id); onTolta(); } catch (e) { setErr(errorText(e)); }
  }
  if (!righe.length) return <p className="small muted">{vuoto}</p>;
  const finite = righe.filter((v) => v.al != null && !v.vale);
  const elenco = (xs: Visione[]) => (
      <ul className="vi-righe">
        {xs.map((v) => (
          <li key={v.id} title={[v.nota, v.at && `Scritta il ${v.at.slice(0, 10)}`].filter(Boolean).join("\n") || undefined}>
            <span className="vi-testo">{rigaVisione(v)}{v.nota && <span className="muted"> · {v.nota}</span>}</span>
            <button type="button" className="btn ghost tv-mini" aria-label={`Togli: ${rigaVisione(v)}`} onClick={() => togli(v)}>{finite.includes(v) ? "Dimentica" : "Togli"}</button>
          </li>
        ))}
      </ul>
  );
  return (
    <>
      {elenco(righe.filter((v) => !finite.includes(v)))}
      {finite.length > 0 && (
        <details>
          <summary className="small muted">Finiti ({finite.length})</summary>
          {elenco(finite)}
        </details>
      )}
      {err && <InlineError message={err} />}
    </>
  );
}

/** La finestra su un dato: le sue righe e il modulo. */
export function RivelaAFinestra({ dato, chiudi }: { dato: Rif<TipoDatoVisione> & { nome?: string; esiti?: boolean }; chiudi: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const { scelte, errore } = useScelte();
  const [righe, setRighe] = useState<Visione[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  useEffect(() => { const d = ref.current; if (d && !d.open) d.showModal(); }, []);
  useEffect(() => {
    visioneApi.elenco(dato).then((r) => { setRighe(r.visioni); setErr(null); }, (e) => setErr(errorText(e)));
  }, [dato.tipo, dato.id, nonce]); // eslint-disable-line react-hooks/exhaustive-deps
  const nome = useMemo(() => dato.nome ?? scelte?.dati.find((x) => x.tipo === dato.tipo && x.id === dato.id)?.nome ?? `${nomeTipoDato(dato.tipo)} #${dato.id}`,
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
  dato: Rif<TipoDatoVisione> & { nome?: string; esiti?: boolean }; etichetta?: string; className?: string;
}) {
  const [aperta, setAperta] = useState(false);
  return (
    <>
      <button type="button" className={className} title="Chi lo vede e con che grado (D354)" onClick={(e) => { e.stopPropagation(); setAperta(true); }}>{etichetta}</button>
      {aperta && <RivelaAFinestra dato={dato} chiudi={() => setAperta(false)} />}
    </>
  );
}
