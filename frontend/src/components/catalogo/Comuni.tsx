/* Pezzi comuni degli editor del catalogo (Mondo → Catalogo): stessa famiglia di Mondo → Abilità.
   Elenco compatto a sinistra (ricerca, archiviate, dettaglio passando sopra), scheda a destra, righe modificabili
   sul posto per gli elenchi brevi. Gli elenchi lunghi scorrono dentro il loro pannello. */
import { useEffect, useMemo, useRef, useState, type CSSProperties, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { errorText } from "../../api/client";
import { chiaveBozza, deposito, leggiBozza, puoiLasciare, scriviBozza, segnaModifiche, togliBozza, uguali, type BozzaSalvata } from "../../lib/bozze";
import type { FormulaModulo } from "../../lib/catalogo";
import { cerca, formulaTesto } from "../../lib/catalogo";
import { voceDaRicerca } from "../../lib/daCompletare";
import { useBusy } from "../../lib/useCharacter";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { useToast } from "../Toast";
import { catalogoApi } from "../../api/catalogo";
import { BarraBlocco, Casella, CasellaTutti, useScelta as useSceltaRighe } from "../SceltaMultipla";
import { conferma } from "../../lib/conferma";

/** D495: dopo un cambio in blocco ogni sezione aperta si ricarica (le voci archiviate possono essere di più tipi). */
const CAMBIO_IN_BLOCCO = "catalogo-in-blocco";

export type Fai<T> = (fn: () => Promise<T>) => Promise<T | undefined>;
/** `abbozzo` = nata da un nome scritto al volo e non ancora curata (D6): c'è solo nei tipi che lo dicono. */
interface Voce { id: number; nome: string; alias: string[]; archiviata: boolean; abbozzo?: boolean; stato?: string }
/** C: la voce è un abbozzo (il flag `abbozzo`, oppure lo `stato` della voce, D6) */
const eAbbozzo = (v: Voce) => !!v.abbozzo || v.stato === "abbozzo";

/** Prima di cambiare voce o chiudere la scheda: se il modulo ha modifiche non salvate, chiede (piano E). */
export const lasciare = () => puoiLasciare(conferma);

/** Quale voce è aperta, con i passaggi del piano B: «Salva e nuova» apre un modulo nuovo vuoto, «Duplica» un modulo
 *  nuovo con i pezzi di una voce. `chiaveNuova` cambia a ogni modulo nuovo, così il modulo riparte da capo. */
export function useScelta(setError: (e: string | null) => void) {
  // D360: «Da completare» apre la voce dall'indirizzo (`?voce=<id>`); l'editor che non la ha non mostra nulla
  const [scelta, setScelta] = useState<number | "nuova" | null>(() => voceDaRicerca(window.location.search));
  const [giro, setGiro] = useState(0);
  const [modello, setModello] = useState<number | null>(null);
  const vai = (v: number | "nuova" | null, da: number | null = null) => {
    setError(null); setModello(da); setScelta(v);
    if (v === "nuova") setGiro((g) => g + 1);
  };
  return {
    scelta, modello, chiaveNuova: `nuova-${giro}`,
    /** dall'elenco, da «Nuova», dalla ✕: chiede se ci sono modifiche non salvate */
    apri: async (v: number | "nuova") => { if (await lasciare()) vai(v); },
    chiudi: async () => { if (await lasciare()) vai(null); },
    /** dopo un salvataggio riuscito: niente da chiedere */
    creato: (id: number) => vai(id),
    /** torna a nessuna voce aperta, senza chiedere (chi chiama ha già chiesto) */
    azzera: () => vai(null),
    nuova: () => vai("nuova"),
    duplica: async (id: number) => { if (await lasciare()) vai("nuova", id); },
  };
}

/** Il nome di una copia: «Eroe (copia)», «Eroe (copia 2)» se c'è già, e così via (piano B). */
export function nomeCopia(nome: string, esistenti: string[]): string {
  const usati = new Set(esistenti.map((n) => n.trim().toLowerCase()));
  const base = nome.replace(/\s*\(copia(?: \d+)?\)$/, "").trim();
  for (let i = 1; i < 1000; i++) {
    const n = `${base.slice(0, 106)} (copia${i > 1 ? ` ${i}` : ""})`;
    if (!usati.has(n.toLowerCase())) return n;
  }
  return `${base.slice(0, 106)} (copia)`;
}

/** La riga in testa a un modulo nato da «Duplica». `nota` = che cosa la copia non prende, se c'è. */
export function NotaCopia({ da, nota }: { da: string | null | undefined; nota?: string }) {
  if (!da) return null;
  return <p className="hint ab-largo">Copia di «{da}»: stessi pezzi, senza gli altri nomi{nota ? `; ${nota}` : ""}. Nasce quando premi «Crea».</p>;
}

/** Il pulsante premuto per salvare: «Salva e nuova» (piano B) invece di «Salva». */
export const vuoleNuova = (e: FormEvent) => ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value === "nuova";

/** Bozza duratura del modulo aperto (piano E): a ogni modifica il modulo si copia nel browser; riaprendo la stessa
 *  voce la bozza si propone (Riprendi / Scarta). Finché ci sono modifiche non salvate, cambiare voce chiede conferma
 *  e chiudere la pagina avvisa. `salvato()` va chiamato quando il server ha accettato: la bozza sparisce. */
export function useBozza<T>(sezione: string, voce: number | "nuova", m: T, setM: (v: T) => void) {
  const chiave = chiaveBozza(sezione, voce);
  const [base, setBase] = useState<T>(m);
  const [giro, setGiro] = useState(0);
  const riallinea = useRef(false);
  const [proposta, setProposta] = useState<BozzaSalvata<T> | null>(() => {
    const b = leggiBozza<T>(deposito(), chiave);
    return b && !uguali(b.dati, m) ? b : null;
  });
  const sporco = !uguali(m, base);
  useEffect(() => {
    if (riallinea.current) { riallinea.current = false; setBase(m); return; }
    if (sporco) {
      if (proposta) setProposta(null);  // si è cominciato a scrivere: la bozza vecchia lascia il posto alla nuova
      scriviBozza(deposito(), chiave, m);
    } else if (!proposta) togliBozza(deposito(), chiave);
  }, [m, giro]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    segnaModifiche(chiave, sporco);
    if (!sporco) return;
    const avvisa = (e: BeforeUnloadEvent) => { e.preventDefault(); e.returnValue = ""; };
    window.addEventListener("beforeunload", avvisa);
    return () => window.removeEventListener("beforeunload", avvisa);
  }, [sporco, chiave]);
  useEffect(() => () => segnaModifiche(chiave, false), [chiave]);
  const salvato = () => { togliBozza(deposito(), chiave); segnaModifiche(chiave, false); riallinea.current = true; setGiro((g) => g + 1); };
  const avviso = proposta && (
    <div className="ab-largo ct-bozza" role="status">
      <span className="small">C'è una bozza non salvata di questa voce, del {new Date(proposta.quando).toLocaleString("it-IT", { dateStyle: "short", timeStyle: "short" })}.</span>
      <span className="spacer" />
      <button type="button" className="btn ghost tv-mini" title="Rimette nel modulo ciò che avevi scritto"
              onClick={() => { const d = proposta.dati; setProposta(null); setM(d && typeof d === "object" && !Array.isArray(d) ? { ...m, ...d } : d); }}>Riprendi</button>
      <button type="button" className="btn ghost tv-mini" title="Butta la bozza: resta la voce com'è salvata"
              onClick={() => { togliBozza(deposito(), chiave); setProposta(null); }}>Scarta</button>
    </div>
  );
  return { sporco, salvato, avviso };
}

/** Carica una sezione del catalogo e la tiene aggiornata con la risposta di ogni modifica. */
export function useSezione<T>(carica: () => Promise<T>) {
  const [dati, setDati] = useState<T | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const { busy, error, setError, run } = useBusy();
  useEffect(() => {
    let vivo = true;
    const leggi = () => carica().then((r) => { if (vivo) setDati(r); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    leggi();
    window.addEventListener(CAMBIO_IN_BLOCCO, leggi);
    return () => { vivo = false; window.removeEventListener(CAMBIO_IN_BLOCCO, leggi); };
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
export function Elenco<V extends Voce>({ titolo, voci, scelta, onScegli, onNuova, nuova, riga, altro, vuoto, filtri, mostra, max = "min(64vh, 620px)", chipAbbozzo, blocco = true, inOrdine }: {
  titolo: string; voci: V[]; scelta: number | "nuova" | null; onScegli: (id: number) => void; onNuova: () => void; nuova: string;
  /** La riga di una voce: testo secondario, etichette a destra, dettaglio al passaggio. */
  riga: (v: V) => { prima?: ReactNode; sotto: string; chips?: ReactNode; dettaglio: string };
  /** Altri testi in cui la ricerca guarda (codice, descrizione…). */
  altro?: (v: V) => (string | null | undefined)[];
  vuoto: string; filtri?: ReactNode;
  /** Filtro in più deciso dalla pagina (es. la polarità). */
  mostra?: (v: V) => boolean;
  max?: string;
  /** C: la riga dice «abbozzo» da sé (le pagine che non lo scrivono già nelle loro etichette) */
  chipAbbozzo?: boolean;
  /** D495: le caselle per archiviare più voci insieme (no dove l'archivio ha la sua via, come i calendari) */
  blocco?: boolean;
  /** le voci restano nell'ordine in cui arrivano (una scala, dal primo gradino all'ultimo), non in quello alfabetico */
  inOrdine?: boolean;
}) {
  const s = useSceltaRighe();
  const toast = useToast();
  const [occupato, setOccupato] = useState(false);
  const inBlocco = async (ids: number[], campi: Record<string, unknown>) => {
    setOccupato(true);
    try {
      const r = await catalogoApi.inBlocco(ids, { archiviata: !!campi.archiviata });
      toast("CATALOGO", [`${r.testo}.`]);
      window.dispatchEvent(new Event(CAMBIO_IN_BLOCCO));
      return true;
    } catch (e) {
      toast("CATALOGO", [errorText(e)], { bad: true });
      return false;
    } finally { setOccupato(false); }
  };
  const [testo, setTesto] = useState("");
  const [archiviate, setArchiviate] = useState(false);
  const [daCompletare, setDaCompletare] = useState(false);
  // C: gli abbozzi (D6) da completare, nei tipi che hanno il flag
  const abbozzi = voci.filter((v) => eAbbozzo(v) && !v.archiviata).length;
  const visibili = useMemo(() => {
    const trovate = cerca(voci, testo, archiviate, altro).filter((v) => (!mostra || mostra(v)) && (!daCompletare || eAbbozzo(v)));
    return inOrdine ? voci.filter((v) => trovate.includes(v)) : trovate;
  }, [voci, testo, archiviate, altro, mostra, daCompletare, inOrdine]);
  const totale = voci.filter((v) => archiviate || !v.archiviata).length;
  return (
    <Win title={titolo} className="ab-elenco" right={<>
      {(abbozzi > 0 || daCompletare) && (
        <button type="button" className={`chip gold ab-chip ct-contatore${daCompletare ? " attivo" : ""}`} aria-pressed={daCompletare}
                title={`Da completare: ${abbozzi} ${abbozzi === 1 ? "voce nata" : "voci nate"} da un nome scritto al volo e non ancora ${abbozzi === 1 ? "curata" : "curate"}. Salvandole diventano definite. Clic: ${daCompletare ? "mostra tutto" : "mostra solo quelle"}`}
                onClick={() => setDaCompletare((x) => !x)}>{abbozzi} da completare</button>
      )}
      <button className="btn primary" type="button" onClick={onNuova}>{nuova}</button>
    </>}>
      <div className="ab-filtri">
        <input className="input" type="search" value={testo} placeholder="Cerca per nome o altro nome" aria-label={`Cerca in ${titolo}`}
               onChange={(e) => setTesto(e.target.value)} />
        {filtri}
        <label className="ab-check small" title="Le voci archiviate non si propongono più; chi le usa le conserva">
          <input type="checkbox" checked={archiviate} onChange={(e) => setArchiviate(e.target.checked)} /> archiviate
        </label>
        {blocco && visibili.length > 0 && <CasellaTutti s={s} ids={visibili.map((v) => v.id)} />}
      </div>
      {visibili.length === 0
        ? <p className="small muted">{voci.length ? "Nessuna voce corrisponde al filtro." : vuoto}</p>
        : (
          <ul className="ab-righe scroll-y" style={altezza(max)}>
            {visibili.map((v) => {
              const r = riga(v);
              return (
                <li key={v.id} className={blocco ? "sm-li" : undefined}>
                  {blocco && <Casella s={s} id={v.id} nome={v.nome} />}
                  <button type="button" className={`ab-riga${v.id === scelta ? " attiva" : ""}${v.archiviata ? " archiviata" : ""}`}
                          title={r.dettaglio} aria-pressed={v.id === scelta} onClick={() => onScegli(v.id)}>
                    {r.prima}
                    <span className="ab-nome">{v.nome}</span>
                    <span className="ab-sotto small muted">{r.sotto}</span>
                    {r.chips}
                    {eAbbozzo(v) && !v.archiviata && chipAbbozzo && <span className="chip gold ab-chip" title="Nata da un nome scritto al volo: da completare">abbozzo</span>}
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      {blocco && <BarraBlocco s={s} busy={occupato} onApplica={inBlocco} campi={[{ chiave: "archiviata", etichetta: "archivio", valori: [
        { valore: "si", etichetta: "Archiviate", corpo: true }, { valore: "no", etichetta: "Riportate nel catalogo", corpo: false }] }]} />}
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
export function Azioni({ esiste, archiviata, fissa, busy, guasto, onArchivia, errore, onDuplica, conNuova, sporco }: {
  esiste: boolean; archiviata: boolean; busy: boolean; guasto: string; onArchivia: () => void; errore: string | null;
  /** Perché la voce non si può archiviare (voci di sistema); vuoto = si può. */
  fissa?: string;
  /** B: apre un modulo nuovo con i pezzi di questa voce (solo per una voce che esiste) */
  onDuplica?: () => void;
  /** B: il pulsante «Salva e nuova» (il modulo lo riconosce con `vuoleNuova`) */
  conNuova?: boolean;
  /** E: il modulo ha modifiche non salvate */
  sporco?: boolean;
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
        {esiste && onDuplica && (
          <button className="btn ghost" type="button" disabled={busy} onClick={onDuplica}
                  title="Apre una voce nuova con gli stessi pezzi e il nome «(copia)»: la crei tu, dopo averla cambiata">Duplica</button>
        )}
        <span className="spacer" />
        {sporco && !guasto && <span className="hint" title="Le modifiche sono anche in una bozza in questo browser: riaprendo la voce si ripropongono">non salvato</span>}
        <span className="hint bad" role="alert">{guasto}</span>
        <button className="btn primary" type="submit" value="salva" disabled={busy || !!guasto}>{esiste ? "Salva" : "Crea"}</button>
        {conNuova && (
          <button className="btn" type="submit" value="nuova" disabled={busy || !!guasto}
                  title={esiste ? "Salva e apre subito una voce nuova, vuota" : "Crea e apre subito un'altra voce nuova, vuota"}>
            {esiste ? "Salva e nuova" : "Crea e nuova"}
          </button>
        )}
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
