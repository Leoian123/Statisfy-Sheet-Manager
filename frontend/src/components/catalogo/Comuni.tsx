/* Pezzi comuni degli editor del catalogo (Mondo → Catalogo): stessa famiglia di Mondo → Abilità.
   Elenco compatto a sinistra (ricerca, archiviate, dettaglio passando sopra), scheda a destra, righe modificabili
   sul posto per gli elenchi brevi. Gli elenchi lunghi scorrono dentro il loro pannello. */
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { errorText } from "../../api/client";
import type { FormulaModulo } from "../../lib/catalogo";
import { cerca, formulaTesto } from "../../lib/catalogo";
import { useBusy } from "../../lib/useCharacter";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";

export type Fai<T> = (fn: () => Promise<T>) => Promise<T | undefined>;
interface Voce { id: number; nome: string; alias: string[]; archiviata: boolean }

/** Carica una sezione del catalogo e la tiene aggiornata con la risposta di ogni modifica. */
export function useSezione<T>(carica: () => Promise<T>) {
  const [dati, setDati] = useState<T | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const { busy, error, setError, run } = useBusy();
  useEffect(() => {
    let vivo = true;
    carica().then((r) => { if (vivo) setDati(r); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const fai: Fai<T> = async (fn) => {
    const r = await run(fn);
    if (r) setDati(r);
    return r;
  };
  return { dati, errore, busy, error, setError, fai };
}

/** Finestra di attesa o di errore finché la sezione non è arrivata; null quando c'è. */
export function Attesa({ titolo, errore, pronto }: { titolo: string; errore: string | null; pronto: boolean }) {
  if (errore) return <Win title={titolo}><InlineError message={errore} /></Win>;
  if (!pronto) return <Win title={titolo}><Loading text="Caricamento…" /></Win>;
  return null;
}

export const altezza = (v: string) => ({ "--scroll-max": v }) as CSSProperties;

/** Elenco compatto delle voci: ricerca, archiviate, una riga per voce con il dettaglio nel titolo. */
export function Elenco<V extends Voce>({ titolo, voci, scelta, onScegli, onNuova, nuova, riga, altro, vuoto, filtri, mostra, max = "min(64vh, 620px)" }: {
  titolo: string; voci: V[]; scelta: number | "nuova" | null; onScegli: (id: number) => void; onNuova: () => void; nuova: string;
  /** La riga di una voce: testo secondario, etichette a destra, dettaglio al passaggio. */
  riga: (v: V) => { prima?: ReactNode; sotto: string; chips?: ReactNode; dettaglio: string };
  /** Altri testi in cui la ricerca guarda (codice, descrizione…). */
  altro?: (v: V) => (string | null | undefined)[];
  vuoto: string; filtri?: ReactNode;
  /** Filtro in più deciso dalla pagina (es. la polarità). */
  mostra?: (v: V) => boolean;
  max?: string;
}) {
  const [testo, setTesto] = useState("");
  const [archiviate, setArchiviate] = useState(false);
  const visibili = useMemo(() => cerca(voci, testo, archiviate, altro).filter((v) => !mostra || mostra(v)),
                           [voci, testo, archiviate, altro, mostra]);
  const totale = voci.filter((v) => archiviate || !v.archiviata).length;
  return (
    <Win title={titolo} className="ab-elenco" right={<button className="btn primary" type="button" onClick={onNuova}>{nuova}</button>}>
      <div className="ab-filtri">
        <input className="input" type="search" value={testo} placeholder="Cerca per nome o altro nome" aria-label={`Cerca in ${titolo}`}
               onChange={(e) => setTesto(e.target.value)} />
        {filtri}
        <label className="ab-check small" title="Le voci archiviate non si propongono più; chi le usa le conserva">
          <input type="checkbox" checked={archiviate} onChange={(e) => setArchiviate(e.target.checked)} /> archiviate
        </label>
      </div>
      {visibili.length === 0
        ? <p className="small muted">{voci.length ? "Nessuna voce corrisponde al filtro." : vuoto}</p>
        : (
          <ul className="ab-righe scroll-y" style={altezza(max)}>
            {visibili.map((v) => {
              const r = riga(v);
              return (
                <li key={v.id}>
                  <button type="button" className={`ab-riga${v.id === scelta ? " attiva" : ""}${v.archiviata ? " archiviata" : ""}`}
                          title={r.dettaglio} aria-pressed={v.id === scelta} onClick={() => onScegli(v.id)}>
                    {r.prima}
                    <span className="ab-nome">{v.nome}</span>
                    <span className="ab-sotto small muted">{r.sotto}</span>
                    {r.chips}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      <p className="hint">{visibili.length} su {totale} · passa sopra a una riga per il dettaglio, clicca per modificarla.</p>
    </Win>
  );
}

/** Intestazione della scheda con il pulsante per chiuderla. */
export function Scheda({ titolo, chiudi, children }: { titolo: string; chiudi: () => void; children: ReactNode }) {
  return (
    <Win title={titolo} right={<button className="btn ghost icon" type="button" aria-label="Chiudi la scheda" title="Chiudi" onClick={chiudi}>✕</button>}>
      {children}
    </Win>
  );
}

/** Riga finale di una scheda: archivia / riporta nel catalogo, problema del modulo, salva. */
export function Azioni({ esiste, archiviata, fissa, busy, guasto, onArchivia, errore }: {
  esiste: boolean; archiviata: boolean; busy: boolean; guasto: string; onArchivia: () => void; errore: string | null;
  /** Perché la voce non si può archiviare (voci di sistema); vuoto = si può. */
  fissa?: string;
}) {
  return (
    <>
      <div className="row ab-largo ab-azioni">
        {esiste && (
          <button className={`btn ${archiviata ? "" : "danger"}`} type="button" disabled={busy || !!fissa} onClick={onArchivia}
                  title={fissa || (archiviata ? "Torna a proporsi nel catalogo" : "Non si propone più; chi la usa la conserva. Nulla si cancella")}>
            {archiviata ? "Riporta nel catalogo" : "Archivia"}
          </button>
        )}
        <span className="spacer" />
        <span className="hint bad" role="alert">{guasto}</span>
        <button className="btn primary" type="submit" disabled={busy || !!guasto}>{esiste ? "Salva" : "Crea"}</button>
      </div>
      <div className="ab-largo"><InlineError message={errore} /></div>
    </>
  );
}

export function Campo({ label, title, largo, children }: { label: string; title?: string; largo?: boolean; children: ReactNode }) {
  return (
    <label className={`field${largo ? " ab-largo" : ""}`} title={title}>
      <span className="label">{label}</span>
      {children}
    </label>
  );
}

export function CampoAlias({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <Campo label="Altri nomi" largo title="Altri nomi con cui la si trova cercando, separati da una virgola">
      <input className="input" value={value} placeholder="separati da una virgola" onChange={(e) => onChange(e.target.value)} />
    </Campo>
  );
}

/** Scelte a etichetta (checkbox): flag, nature affini, personaggi. `fisse` = spuntate e non modificabili (ereditate). */
export function Scelte({ legenda, title, opzioni, scelte, onChange, fisse = [], disabled }: {
  legenda: string; title?: string; opzioni: { key: string; label: string; title?: string }[]; scelte: string[];
  onChange: (v: string[]) => void; fisse?: string[]; disabled?: boolean;
}) {
  return (
    <fieldset className="ab-largo ab-gruppo">
      <legend className="label" title={title}>{legenda}</legend>
      <div className="ab-chips">
        {opzioni.map((o) => {
          const fissa = fisse.includes(o.key);
          const on = fissa || scelte.includes(o.key);
          return (
            <label key={o.key} className={`chip ab-scelta${on ? (fissa ? " gold" : " violet") : " muted"}${disabled || fissa ? " ct-fissa" : ""}`}
                   title={fissa ? `${o.title ?? o.label} — ereditato: non si toglie qui` : o.title}>
              <input type="checkbox" checked={on} disabled={disabled || fissa}
                     onChange={(e) => onChange(e.target.checked ? [...scelte, o.key] : scelte.filter((x) => x !== o.key))} />
              {o.label}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export const invio = (e: KeyboardEvent<HTMLInputElement>) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } };

/** Pulsante tondo che archivia o riporta nel catalogo una riga modificabile sul posto. */
export function BottoneArchivio({ nome, archiviata, busy, onClick, fissa }: { nome: string; archiviata: boolean; busy: boolean; onClick: () => void; fissa?: string }) {
  return (
    <button className="btn ghost icon" type="button" disabled={busy || !!fissa} aria-pressed={archiviata} onClick={onClick}
            aria-label={archiviata ? `Riporta ${nome} nel catalogo` : `Archivia ${nome}`}
            title={fissa || (archiviata ? "Archiviata: clicca per rimetterla fra le scelte" : "Archivia: non si propone più, chi la usa la conserva")}>
      {archiviata ? "◌" : "◉"}
    </button>
  );
}

/** Editor di una formula-dato: `base + Σ riferimento × moltiplicatore / divisore`. I riferimenti si scelgono
    dall'elenco (statistiche e massimi delle risorse), mai scritti. */
export function FormulaEditor({ value, onChange, riferimenti, legenda, title }: {
  value: FormulaModulo; onChange: (f: FormulaModulo) => void; legenda: string; title?: string;
  /** {ref: "s:<id>" | "r:<id>", label, gruppo} */
  riferimenti: { ref: string; codice: string; label: string; gruppo: string }[];
}) {
  const nomi = Object.fromEntries(riferimenti.map((r) => [r.ref, r.codice]));
  const gruppi = [...new Set(riferimenti.map((r) => r.gruppo))];
  const termine = (i: number, p: Partial<FormulaModulo["termini"][number]>) =>
    onChange({ ...value, termini: value.termini.map((t, j) => (j === i ? { ...t, ...p } : t)) });
  return (
    <fieldset className="ab-largo ab-gruppo ct-formula">
      <legend className="label" title={title}>{legenda} <span className="ct-anteprima">= {formulaTesto(value, nomi)}</span></legend>
      <div className="ct-termine">
        <span className="small muted">Base</span>
        <input className="input num" inputMode="decimal" value={value.base} aria-label={`${legenda}: base`}
               title="Il numero fisso della formula. Può essere negativo" onChange={(e) => onChange({ ...value, base: e.target.value })} />
      </div>
      {value.termini.map((t, i) => (
        <div className="ct-termine" key={i}>
          <span className="small muted">+</span>
          <select className="input" value={t.ref} aria-label={`${legenda}: termine ${i + 1}`} onChange={(e) => termine(i, { ref: e.target.value })}>
            <option value="">— scegli —</option>
            {gruppi.map((g) => (
              <optgroup key={g} label={g}>
                {riferimenti.filter((r) => r.gruppo === g).map((r) => <option key={r.ref} value={r.ref}>{r.label}</option>)}
              </optgroup>
            ))}
          </select>
          <span className="small muted">×</span>
          <input className="input num" inputMode="decimal" value={t.molt} placeholder="1" aria-label={`Moltiplicatore del termine ${i + 1}`}
                 title="Moltiplicatore. Negativo = la formula scende" onChange={(e) => termine(i, { molt: e.target.value })} />
          <span className="small muted">/</span>
          <input className="input num" inputMode="decimal" value={t.div} placeholder="1" aria-label={`Divisore del termine ${i + 1}`}
                 title="Divisore" onChange={(e) => termine(i, { div: e.target.value })} />
          <button type="button" className="btn ghost icon" aria-label={`Togli il termine ${i + 1}`} title="Togli il termine"
                  onClick={() => onChange({ ...value, termini: value.termini.filter((_, j) => j !== i) })}>✕</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost" disabled={value.termini.length >= 12}
                onClick={() => onChange({ ...value, termini: [...value.termini, { ref: "", molt: "", div: "" }] })}>＋ Termine</button>
      </div>
    </fieldset>
  );
}
