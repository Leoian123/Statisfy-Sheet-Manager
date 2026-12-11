/* Pezzi comuni delle schermate dei regni del Master (D289–D326): i dati per i menu (regni, pezzi del catalogo, PG,
   PNG, gruppi, voci, missioni), l'azione con l'errore come messaggio, le scelte per id (mai testo libero), la durata
   lunga (anni da 360 giorni, D315), l'editor delle quote, la storia. */
import { nomePortatore } from "../../lib/portatori";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { errorText } from "../../api/client";
import { gruppiApi } from "../../api/gruppi";
import { missioniApi, type VoceEditor } from "../../api/missioni";
import { regniApi, type Chi, type EntitaRegno, type Evento, type Pezzi, type Regno, type TipoChi } from "../../api/regni";
import { chiave, daChiave } from "../../lib/missioni";
import { NOMI_UNITA, erroreQuote, quando, secondiLunghi, testoEvento, unitaLunga } from "../../lib/regniMaster";
import { SceltaRicerca } from "../SceltaRicerca";
import { useToast } from "../Toast";

export interface Opz { id: number; nome: string }
export interface Dati {
  regni: Regno[]; pezzi: Pezzi; pg: Opz[]; npc: Opz[]; creature: Opz[]; gruppi: Opz[]; voci: VoceEditor[]; missioni: { id: number; titolo: string }[];
  /** D327: le sole valute (Valori e sotto) per i menu di moneta, cambi e moneta di conto. */
  valute: Opz[];
  /** I seggi di ogni organizzazione, non solo dei regni: «Presidente del consiglio (Consiglio di Alba Chiara)». */
  seggi: Opz[];
}

/** Tutto ciò che serve ai menu delle schermate dei regni. `ricarica` dopo una modifica rilegge solo regni e pezzi
 *  (nomi, seggi, monete): PG, PNG, gruppi, voci e missioni si leggono all'apertura della pagina. */
export function useDati() {
  const [dati, setDati] = useState<Dati | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([regniApi.elenco(), regniApi.pezzi(), gruppiApi.elenco(), missioniApi.voci(), missioniApi.elenco(), regniApi.monetaDiConto(),
      regniApi.seggiDiTutte()])
      .then(([regni, pezzi, g, v, m, c, s]) => {
        if (!vivo) return;
        setDati({
          regni, pezzi, pg: g.portatori.pg ?? [], npc: g.portatori.npc ?? [], creature: g.portatori.creatura ?? [], gruppi: g.gruppi.map((x) => ({ id: x.id, nome: x.nome })),
          voci: v.voci, missioni: m.missioni.map((x) => ({ id: x.id, titolo: x.titolo })),
          valute: c.valute.map((x) => ({ id: x.id, nome: x.nome })), seggi: opzSeggi(s),
        });
        setErrore(null);
      })
      .catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  const ricarica = useCallback(async () => {
    try {
      const [regni, pezzi, c, s] = await Promise.all([regniApi.elenco(), regniApi.pezzi(), regniApi.monetaDiConto(), regniApi.seggiDiTutte()]);
      setDati((d) => d && { ...d, regni, pezzi, valute: c.valute.map((x) => ({ id: x.id, nome: x.nome })), seggi: opzSeggi(s) });
    } catch (e) { setErrore(errorText(e)); }
  }, []);
  return { dati, errore, ricarica };
}

/** Le voci del catalogo di un tipo (razza, dio, oggetto, categoria_oggetto, titolo…). */
export const vociDi = (d: Dati, tipo: string): Opz[] => d.voci.filter((v) => v.tipo === tipo).map((v) => ({ id: v.id, nome: v.nome }));
/** I pezzi non archiviati di un tipo, più quello già scelto anche se archiviato. */
export const pezziDi = (d: Dati, tipo: keyof Omit<Pezzi, "facolta">, scelto?: number | null): Opz[] =>
  d.pezzi[tipo].filter((p) => !p.archiviato || p.id === scelto).map((p) => ({ id: p.id, nome: p.archiviato ? `${p.nome} (archiviato)` : p.nome }));
const opzSeggi = (s: { id: number; nome: string; organizzazione: string }[]): Opz[] =>
  s.map((x) => ({ id: x.id, nome: `${x.nome} (${x.organizzazione})` }));
/** Tutti i seggi di ogni organizzazione, non solo dei regni: «Re (Valeria)», «Presidente del consiglio (Consiglio di
 *  Alba Chiara)». */
export const tuttiSeggi = (d: Dati): Opz[] => d.seggi;

/** Un'azione sui regni: il pulsante si ferma, l'errore del server arriva come messaggio leggibile. */
export function useAzione() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  async function run<T>(fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(true);
    try { return await fn(); } catch (e) { toast("REGNI", [errorText(e)], { bad: true }); return undefined; } finally { setBusy(false); }
  }
  return { busy, run, toast };
}

/* ---------------- scelte per id ---------------- */
export function SceltaId({ opzioni, value, onChange, vuota, label, disabled, className = "input", crea, ricerca }: {
  opzioni: Opz[]; value: number | null; onChange: (id: number | null) => void; vuota?: string; label: string; disabled?: boolean; className?: string;
  /** studio sull'inserimento (A): si cerca scrivendo e un nome nuovo crea la voce sul server (`fai` risponde con il suo
   *  id); `cosa` dice che cosa nasce: «il tipo». Solo dove il server crea la voce con il solo nome. */
  crea?: { cosa: string; fai: (nome: string) => Promise<number | undefined> };
  /** si cerca scrivendo, senza creare (con `crea` si cerca sempre) */
  ricerca?: boolean;
}) {
  if (crea || ricerca) {
    return (
      <SceltaRicerca className={className === "input" ? "" : className.replace(/\binput\b/, "").trim()} label={label} disabled={disabled}
        value={value == null ? "" : String(value)} onChange={(v) => onChange(v ? Number(v) : null)} vuota={vuota} placeholder={`${label}…`}
        opzioni={opzioni.map((o) => ({ value: String(o.id), nome: o.nome }))}
        crea={crea && { etichetta: (t) => `+ Crea ${crea.cosa} «${t}»`, fai: async (nome) => { const id = await crea.fai(nome); return id == null ? undefined : String(id); } }} />
    );
  }
  return (
    <select className={className} aria-label={label} title={label} value={value ?? ""} disabled={disabled}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
      <option value="" disabled={vuota == null}>{vuota ?? `${label}…`}</option>
      {opzioni.map((o) => <option key={o.id} value={o.id}>{o.nome}</option>)}
    </select>
  );
}

const GRUPPI_CHI: Partial<Record<TipoChi, string>> = { regno: "Regni", seggio: "Seggi" };
/** Un titolare, un amministratore, un occupante, un vassallo: «pg:3», «regno:12», «seggio:4»; vuoto = nessuno. */
export function SceltaChi({ dati, tipi, value, onChange, vuota, label, disabled, escludi }: {
  dati: Dati; tipi: TipoChi[]; value: string; onChange: (k: string) => void; vuota?: string; label: string; disabled?: boolean; escludi?: string;
}) {
  const opz: Record<TipoChi, Opz[]> = {
    pg: dati.pg, npc: dati.npc, creatura: dati.creature, regno: dati.regni.filter((r) => !r.archiviato).map((r) => ({ id: r.id, nome: r.nome })), seggio: tuttiSeggi(dati),
  };
  return (
    <select className="input" aria-label={label} title={label} value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
      <option value="" disabled={vuota == null}>{vuota ?? `${label}…`}</option>
      {tipi.map((t) => (
        <optgroup key={t} label={GRUPPI_CHI[t] ?? nomePortatore(t, true)}>
          {opz[t].filter((o) => chiave(t, o.id) !== escludi).map((o) => <option key={o.id} value={chiave(t, o.id)}>{o.nome}</option>)}
        </optgroup>
      ))}
    </select>
  );
}
/** La chiave «tipo:id» di un'entità del server; vuota se non c'è. */
export const chiaveChi = (e: Pick<EntitaRegno, "tipo" | "id"> | null | undefined): string => (e ? chiave(e.tipo, e.id) : "");
/** {tipo, id} da mandare; null per il vuoto. */
export function chiDa(k: string): Chi | null {
  if (!k) return null;
  const x = daChiave(k);
  return x.id == null ? null : { tipo: x.tipo as TipoChi, id: x.id };
}

/* ---------------- durata lunga ---------------- */
/** Un mandato o una ricorrenza: quanto e unità (ore, giorni, anni da 360 giorni); `onChange` riceve i secondi, null se
 *  vuota, undefined se non valida. */
export function DurataLunga({ valore, onChange, disabled, placeholder = "—", label }: {
  valore: number | null; onChange: (s: number | null | undefined) => void; disabled?: boolean; placeholder?: string; label: string;
}) {
  const [q, setQ] = useState(() => (valore ? unitaLunga(valore).quanto : ""));
  const [u, setU] = useState(() => (valore ? unitaLunga(valore).unita : "a"));
  const cambia = (nq: string, nu: string) => { setQ(nq); setU(nu); onChange(secondiLunghi(nq, nu)); };
  return (
    <span className="mi-durata">
      <input className="input num" aria-label={label} inputMode="decimal" value={q} placeholder={placeholder} disabled={disabled} onChange={(e) => cambia(e.target.value, u)} />
      <select className="input" aria-label={`${label}: unità`} value={u} disabled={disabled} onChange={(e) => cambia(q, e.target.value)}>
        {NOMI_UNITA.map((x) => <option key={x.k} value={x.k}>{x.nome}</option>)}
      </select>
    </span>
  );
}

/* ---------------- quote (popoli, culti) ---------------- */
export interface RigaQuota { id: number | null; quota: string }
/** L'elenco intero di chi e quanto su cento (D289, D314); la somma non supera cento. */
export function QuoteEditor({ titolo, cosa, opzioni, iniziali, busy, onSalva }: {
  titolo: string; cosa: string; opzioni: Opz[]; iniziali: RigaQuota[]; busy: boolean; onSalva: (righe: { id: number; quota: number }[]) => Promise<unknown>;
}) {
  const [righe, setRighe] = useState<RigaQuota[]>(iniziali);
  const errore = erroreQuote(righe, cosa);
  const somma = righe.reduce((s, r) => s + (Number(r.quota) || 0), 0);
  const cambia = (i: number, r: Partial<RigaQuota>) => setRighe((xs) => xs.map((x, j) => (j === i ? { ...x, ...r } : x)));
  return (
    <div className="mi-blocco">
      <span className="label" title="Quote su cento abitanti: la somma non supera cento, il resto non è detto">{titolo} · {somma}/100</span>
      {righe.length === 0 && <p className="small muted">Nessuno.</p>}
      {righe.map((r, i) => (
        <div key={i} className="rg-riga-mod">
          <SceltaId opzioni={opzioni} value={r.id} onChange={(id) => cambia(i, { id })} label={cosa} disabled={busy} />
          <input className="input num mi-q" inputMode="numeric" aria-label={`Quota di ${cosa} ${i + 1}`} value={r.quota} disabled={busy}
            onChange={(e) => cambia(i, { quota: e.target.value })} />
          <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setRighe((xs) => xs.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setRighe((xs) => [...xs, { id: null, quota: "" }])}>+ {cosa}</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="button" className="btn primary rg-mini" disabled={busy || !!errore}
          onClick={() => onSalva(righe.map((r) => ({ id: r.id as number, quota: Number(r.quota) })))}>Salva</button>
      </div>
    </div>
  );
}

/* ---------------- storia ---------------- */
/** La storia, dalla più recente: una riga compatta, il resto al passaggio del mouse. */
export function Storia({ eventi, vuoto = "Nessun evento nella storia." }: { eventi: Evento[]; vuoto?: string }) {
  if (eventi.length === 0) return <p className="small muted">{vuoto}</p>;
  return (
    <ul className="rg-storia scroll-y">
      {[...eventi].reverse().map((e) => {
        const t = testoEvento(e);
        return (
          <li key={e.id} title={`${t}\n${quando(e.ora)} · scritto il ${new Date(e.creato_at).toLocaleString("it-IT")}`}>
            <span className="mono xs muted">{quando(e.ora)}</span>
            <span className="small rg-taglia">{t}</span>
          </li>
        );
      })}
    </ul>
  );
}

/** Una riga compatta con il dettaglio nel tooltip e le azioni a destra. */
export function Riga({ titolo, sotto, dettaglio, chips, children, className }: {
  titolo: ReactNode; sotto?: ReactNode; dettaglio: string; chips?: ReactNode; children?: ReactNode; className?: string;
}) {
  return (
    <li className={`rg-riga${className ? ` ${className}` : ""}`} title={dettaglio}>
      <span className="rg-riga-t">{titolo}</span>
      {sotto != null && <span className="small muted rg-taglia">{sotto}</span>}
      {chips}
      {children != null && <span className="rg-act">{children}</span>}
    </li>
  );
}
