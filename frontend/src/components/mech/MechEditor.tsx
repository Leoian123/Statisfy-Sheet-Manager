// Editor della meccanica strutturata di un'abilità (`mech`, backend: app/mech.py). Usato dal passo «Meccanica»
// della Forgia e dall'editor della scheda del Master. Tiene `mech` come oggetto JSON semplice, con le sole
// chiavi dello schema (il server rifiuta le chiavi sconosciute): i campi lasciati vuoti prendono il default.
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import type {
  CatalogoVoci, Mech, MechAction, MechApplication, MechCondition, MechCost, MechEffect, MechFormula, MechKind, MechOp, MechScaling, MechTemplate,
  MechVocabulary, VociMech,
} from "../../api/mech";
import { isResourceCost } from "../../api/mech";
import { catalogoApi } from "../../api/catalogo";
import { errorText } from "../../api/client";
import { statusApi } from "../../api/status";
import { useAuth } from "../../auth/AuthContext";
import { aggiungiAbbozzo, gruppoStatus, idStatus, registraStatus, rifStatus } from "../../lib/statusMech";
import { aggiungiVoce, chiaveDi, citabili, fuoriCatalogo, nomeVoce, opzioniVoci, registraVoci, rifVoce, unisci } from "../../lib/vociMech";
import { SceltaRicerca, type Crea } from "../SceltaRicerca";
import { effectLine } from "./summary";
import { conferma } from "../../lib/conferma";
import { regolaTesto, turnoSecondi } from "../../lib/vocabolari";

/** Che abilità si sta descrivendo: decide il `tipo` dei modelli e la formula di partenza. */
export type MechKindHint = "incantesimo" | "miracolo" | "skill" | "passiva";

export interface MechEditorProps {
  value: Mech | null;
  onChange: (m: Mech | null) => void;
  vocab: MechVocabulary;
  kindHint: MechKindHint;
  /** Nella Forgia il tipo lo decide il wizard: si sceglie solo se è una passiva. */
  lockKind?: boolean;
  /** Nella Forgia costo e ricarica li calcola il wizard: i modelli non portano i loro. */
  stripTemplateCosts?: boolean;
  /** Riepilogo leggibile ed errori calcolati dal server (anteprima della Forgia). */
  text?: string;
  errors?: string[];
  /** Incantesimi e miracoli: la meccanica è obbligatoria (niente «Togli la meccanica»). */
  required?: boolean;
  /** Particolarità di un'abilità (variante, specializzazione): si scrive solo ciò che **si aggiunge** alla base,
   *  cioè effetti ed etichette. Niente modelli e niente campi della base (tipo, momento, azione, durata, tiro). */
  aggiunta?: boolean;
  /** Miracoli: scegliendo un modello, i due numeri della potenza (a, b) che lo riproducono (D27). */
  onPotenza?: (a: number, b: number) => void;
}

const FORMULA_OPS: MechOp[] = ["danno", "cura", "danno_e_cura", "scudo", "risorsa"];
const MAX_DEPTH = 3;
const MAX_KIDS = 6;
const MAX_COND = 6;
const MAX_SCAL = 4;
const MAX_TAGS = 12;
/** Un turno di scontro, in secondi (D15): la durata di un'applicazione si salva in secondi (D131). La durata è la regola
 *  `turno_secondi` (D461), che il vocabolario porta. */
const turnoS = (v: MechVocabulary) => v.turno_secondi ?? turnoSecondi();

const clone = <T,>(o: T): T => JSON.parse(JSON.stringify(o)) as T;
const entries = (r: Record<string, string>) => Object.entries(r) as [string, string][];
/** «A vista (nessun limite di portata)» → «A vista»: il resto va nel tooltip. */
const shortL = (l: string) => l.split(" (")[0];
const norm = (s: string) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
type Obj = Record<string, unknown>;
/** Imposta un campo; vuoto o undefined lo toglie (vale il default dello schema). */
function put(o: object, k: string, v: unknown) {
  const r = o as Obj;
  if (v === undefined || v === "" || v === null) delete r[k]; else r[k] = v;
}

export function mechKind(hint: MechKindHint, tpl?: MechKind): MechKind {
  if (hint === "miracolo") return "miracolo";
  if (hint === "passiva" || tpl === "passiva") return "passiva";
  return hint === "incantesimo" ? "incantesimo" : "skill";
}
const isMagic = (k: MechKind) => k === "incantesimo" || k === "miracolo";
/** Un miracolo parte dalla sua potenza (a + b × Fede), al 100%: non prende moltiplicatori di chi lo invoca (D27).
 *  D127: nessun tipo di danno di partenza, né «magico» né «fisico»: chi crea l'effetto lo sceglie. */
export const defaultFormula = (k: MechKind): MechFormula =>
  k === "miracolo" ? { base: "potenza", pct: 100 } : isMagic(k) ? { base: "incantesimo" } : { base: "arma" };
export const blankEffect = (k: MechKind): MechEffect => ({
  trigger: { evento: "al_lancio" }, bersaglio: { lato: "nemico", forma: "singolo" }, azione: { op: "danno" }, formula: defaultFormula(k),
});
export function blankMech(hint: MechKindHint): Mech {
  const k = mechKind(hint);
  return { v: 1, tipo: k, effetti: [blankEffect(k)] };
}
export function fromTemplate(t: MechTemplate, hint: MechKindHint, stripCosts?: boolean): Mech {
  // per un miracolo il modello arriva già convertito dal server: i valori usano la potenza (D27)
  const m = clone(hint === "miracolo" && t.miracolo ? t.miracolo.mech : t.mech);
  m.tipo = mechKind(hint, t.mech.tipo);
  if (stripCosts) {
    const keep = (m.costi ?? []).filter((c) => !(c.per !== "turno" && isResourceCost(c.risorsa)));
    if (keep.length) m.costi = keep; else delete m.costi;
    delete m.cooldown;
  }
  return m;
}

/* ---------------- Campi compatti ---------------- */
type Opt = [string, string];

function Chips({ label, value, opts, onPick, title }: { label: string; value: string; opts: Opt[]; onPick: (v: string) => void; title?: string }) {
  const gid = useId();
  return (
    <div className="mc-f" role="group" aria-labelledby={gid} title={title}>
      <span className="mc-k" id={gid}>{label}</span>
      <span className="mc-picks">
        {opts.map(([v, l]) => (
          <button key={v} type="button" className="pick mc-pick" aria-pressed={value === v} title={l !== shortL(l) ? l : undefined}
            onClick={() => onPick(v)}>{shortL(l)}</button>
        ))}
      </span>
    </div>
  );
}

function Sel({ label, value, opts, onChange, wide }: { label: string; value: string; opts: Opt[]; onChange: (v: string) => void; wide?: boolean }) {
  const id = useId();
  const known = opts.some(([v]) => v === value);
  return (
    <span className={`mc-f${wide ? " mc-wide" : ""}`}>
      <label className="mc-k" htmlFor={id}>{label}</label>
      <select id={id} className="input mc-in" value={value} onChange={(e) => onChange(e.target.value)}>
        {!known && <option value={value}>{value || "—"}</option>}
        {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </span>
  );
}

const parseN = (s: string) => Number(s.trim().replace(",", "."));
function Num({ label, value, onChange, min, max, int, unit, ph, title }: {
  label: string; value: number | undefined; onChange: (v: number | undefined) => void;
  min?: number; max?: number; int?: boolean; unit?: string; ph?: string; title?: string;
}) {
  const id = useId();
  const [s, setS] = useState(value == null ? "" : String(value));
  useEffect(() => {
    const cur = s.trim() === "" ? undefined : parseN(s);
    if (cur !== value) setS(value == null ? "" : String(value));
  }, [value]); // eslint-disable-line react-hooks/exhaustive-deps
  const n = parseN(s);
  const bad = s.trim() !== "" && (!Number.isFinite(n) || (int && !Number.isInteger(n)) || (min != null && n < min) || (max != null && n > max));
  return (
    <span className="mc-f" title={title}>
      <label className="mc-k" htmlFor={id}>{label}</label>
      <span className="mc-numw">
        <input id={id} className={`input mc-in mc-num${bad ? " mc-bad" : ""}`} inputMode={int ? "numeric" : "decimal"} value={s}
          placeholder={ph} aria-invalid={bad || undefined} autoComplete="off"
          onChange={(e) => {
            const raw = e.target.value;
            setS(raw);
            if (raw.trim() === "") { onChange(undefined); return; }
            const v = parseN(raw);
            if (Number.isFinite(v) && (!int || Number.isInteger(v))) onChange(v);
          }}
          onBlur={() => setS(value == null ? "" : String(value))} />
        {unit && <span className="mc-unit">{unit}</span>}
      </span>
    </span>
  );
}

function Txt({ label, value, onChange, ph, max = 80, list, wide }: {
  label: string; value: string | undefined; onChange: (v: string) => void; ph?: string; max?: number; list?: string; wide?: boolean;
}) {
  const id = useId();
  return (
    <span className={`mc-f${wide ? " mc-wide" : ""}`}>
      <label className="mc-k" htmlFor={id}>{label}</label>
      <input id={id} className="input mc-in mc-txt" value={value ?? ""} placeholder={ph} maxLength={max} list={list} autoComplete="off"
        onChange={(e) => onChange(e.target.value)} />
    </span>
  );
}

function Check({ label, checked, onChange, title }: { label: string; checked: boolean; onChange: (v: boolean) => void; title?: string }) {
  return (
    <label className="mc-check" title={title}>
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span>{label}</span>
    </label>
  );
}

function Axis({ label, children, tip }: { label: string; children: ReactNode; tip?: string }) {
  return (
    <div className="mc-axis">
      <span className="mc-ax" title={tip}>{label}</span>
      <div className="mc-axb">{children}</div>
    </div>
  );
}

/* ---------------- Contesto condiviso dalle card ---------------- */
/** `master`: solo il Master crea al volo uno status (D356), un'etichetta o una specie (D368). `voci` = il vocabolario
 *  per id (D368); `citabili`, `statMod` = i suoi pezzi messi insieme per un campo. `creaEtichetta`, `creaSpecie`: la
 *  creazione al volo, solo per il Master. */
interface K {
  vocab: MechVocabulary; kind: MechKind; master: boolean; voci: VociMech; citabili: CatalogoVoci; statMod: CatalogoVoci;
  creaEtichetta?: Crea; creaSpecie?: Crea;
}

/** **D368: ogni voce di una meccanica si sceglie dal catalogo, per id**, con lo stesso campo per ogni tipo (D356 per
    gli status): il menu con ricerca cerca fra nomi e altri nomi, raggruppati; la meccanica riceve la chiave del
    vocabolario (`voce:<id>`, o il codice del motore). Con `crea` (solo il Master, solo dove creare ha senso: un'etichetta,
    una specie, uno status) un nome che non c'è nasce **abbozzo** e diventa la scelta. Un nome scritto prima si
    riconosce per nome; uno che il catalogo non ha resta visibile, segnato, finché non lo si sostituisce. `vuota` = la
    scelta vuota (il campo si toglie). `children`: ciò che serve sotto il campo (la polarità di uno status nuovo). */
function VoceSel({ label, cat, value, onChange, crea, vuota, ph, tip, children }: {
  label: string; cat: CatalogoVoci; value: string | number | undefined; onChange: (v: string) => void;
  crea?: Crea; vuota?: string; ph?: string; tip?: string; children?: ReactNode;
}) {
  const id = useId();
  const v = value == null ? "" : String(value);
  const scelta = chiaveDi(cat, v);
  const fuori = fuoriCatalogo(cat, v) ? v : "";
  const titolo = fuori ? `«${fuori}» non è nel catalogo: scegline una voce${crea ? ", oppure creala scrivendo il nome" : ""}`
    : (scelta && cat[scelta]?.desc) || tip;
  return (
    <span className={`mc-f mc-wide${fuori ? " mc-bad" : ""}`} title={titolo}>
      <label className="mc-k" htmlFor={id}>{label}</label>
      <SceltaRicerca id={id} label={label} opzioni={opzioniVoci(cat)} value={scelta} onChange={onChange} vuota={vuota}
        placeholder={fuori ? `${fuori} (non è nel catalogo)` : ph ?? "Cerca…"} crea={crea} className="mc-in" />
      {scelta && cat[scelta]?.abbozzo && <span className="chip gold ab-chip" title="Nato al volo: da completare nel catalogo">abbozzo</span>}
      {children}
    </span>
  );
}

/** Più voci dello stesso tipo (le etichette, le abilità di una fusione): ognuna si sceglie con `VoceSel`, ✕ la toglie. */
function VociMulti({ label, cat, value, onChange, crea, max, tip, hash }: {
  label: string; cat: CatalogoVoci; value: string[]; onChange: (v: string[]) => void; crea?: Crea; max: number; tip?: string;
  /** le etichette si leggono con il `#` davanti */
  hash?: boolean;
}) {
  return (
    <span className="mc-f mc-wide" title={tip}>
      {value.length < max && (
        <VoceSel label={label} cat={Object.fromEntries(Object.entries(cat).filter(([key]) => !value.some((x) => chiaveDi(cat, x) === key)))}
          value="" crea={crea} ph="Aggiungi…" onChange={(v) => { if (v && !value.includes(v)) onChange([...value, v]); }} />
      )}
      <span className="mc-tags">
        {value.map((t) => (
          <span key={t} className={`chip violet mc-tag${fuoriCatalogo(cat, t) ? " mc-bad" : ""}`}
            title={fuoriCatalogo(cat, t) ? `«${t}» non è nel catalogo: toglila e scegline una${crea ? ", oppure creala" : ""}` : cat[chiaveDi(cat, t)]?.desc}>
            {hash ? "#" : ""}{nomeVoce(cat, t)}
            <button type="button" className="mc-x" aria-label={`Togli ${nomeVoce(cat, t)} da ${label}`} onClick={() => onChange(value.filter((x) => x !== t))}>✕</button>
          </span>
        ))}
      </span>
    </span>
  );
}

/** **Uno status si sceglie dal catalogo, per id** (D1, D4): `VoceSel` con gli status, raggruppati per polarità; la
    meccanica riceve l'id (`onChange`). **D356**: il Master che scrive un nome che non c'è lo crea al volo («+ Crea lo
    status»): nasce **abbozzo** e **neutro** (D479), e si completa poi (polarità compresa) in Mondo → Catalogo → Status. */
function StatusSel({ value, onChange, k }: { value: string | number | undefined; onChange: (id: number) => void; k: K }) {
  const cat = k.vocab.status.status;
  const voci: CatalogoVoci = Object.fromEntries(Object.values(cat).map((s) => [String(s.id), {
    nome: s.nome, alias: s.alias, abbozzo: s.abbozzo, desc: s.desc || undefined, gruppo: gruppoStatus(s),
  }]));
  const [errore, setErrore] = useState<string | null>(null);
  const sid = idStatus(value);
  const crea: Crea | undefined = k.master ? {
    etichetta: (t) => `+ Crea lo status «${t}» (neutro)`,
    fai: async (nome) => {
      setErrore(null);
      try {
        const r = await statusApi.creaAbbozzo(nome);
        registraStatus(aggiungiAbbozzo(cat, r.id, nome, "neutro"));
        return String(r.id);
      } catch (e) {
        setErrore(errorText(e));
        return undefined;
      }
    },
  } : undefined;
  return (
    <VoceSel label="Status" cat={voci} value={sid != null && cat[String(sid)] ? String(sid) : value} crea={crea} ph="Cerca uno status…"
      onChange={(v) => { const n = idStatus(v); if (n != null) onChange(n); }}
      tip={k.master ? "Scegli uno status del catalogo, oppure scrivi un nome nuovo per crearlo (abbozzo neutro, da completare nel catalogo)"
        : "Gli status si scelgono dal catalogo"}>
      {errore && <span className="hint bad" role="alert">{errore}</span>}
    </VoceSel>
  );
}

let kseq = 0;
/** Chiavi stabili per le righe di una lista (gli oggetti vengono ricreati a ogni modifica). */
function useKeys(n: number) {
  const ref = useRef<number[]>([]);
  if (ref.current.length !== n) ref.current = Array.from({ length: n }, (_, i) => ref.current[i] ?? ++kseq);
  return ref;
}

function EffectList({ items, onChange, max, depth, k, noun, addLabel }: {
  items: MechEffect[]; onChange: (v: MechEffect[]) => void; max: number; depth: number; k: K; noun: string; addLabel: string;
}) {
  const keys = useKeys(items.length);
  const mounted = useRef(false);
  useEffect(() => { mounted.current = true; }, []);
  const move = (i: number, d: -1 | 1) => {
    const j = i + d;
    if (j < 0 || j >= items.length) return;
    const next = [...items];
    [next[i], next[j]] = [next[j], next[i]];
    const ks = [...keys.current];
    [ks[i], ks[j]] = [ks[j], ks[i]];
    keys.current = ks;
    onChange(next);
  };
  const remove = (i: number) => {
    keys.current = keys.current.filter((_, j) => j !== i);
    onChange(items.filter((_, j) => j !== i));
  };
  const add = () => {
    keys.current = [...keys.current, ++kseq];
    const parent = items[items.length - 1];
    const e = blankEffect(k.kind);
    if (depth > 1 && parent) e.bersaglio = { ...e.bersaglio, lato: parent.bersaglio?.lato ?? "nemico" };
    onChange([...items, e]);
  };
  return (
    <div className={`mc-effs${depth > 1 ? " mc-sub" : ""}`}>
      {items.map((e, i) => (
        <EffectCard key={keys.current[i]} eff={e} i={i} n={items.length} depth={depth} k={k} noun={noun}
          initOpen={mounted.current || items.length === 1}
          onChange={(ne) => onChange(items.map((x, j) => (j === i ? ne : x)))}
          onMove={(d) => move(i, d)} onRemove={() => remove(i)} />
      ))}
      <button type="button" className="btn ghost mc-add" disabled={items.length >= max} onClick={add}
        title={items.length >= max ? `Al massimo ${max}` : undefined}>＋ {addLabel}</button>
    </div>
  );
}

/* ---------------- Card di un effetto: cinque assi ---------------- */
function EffectCard({ eff, i, n, depth, k, noun, initOpen, onChange, onMove, onRemove }: {
  eff: MechEffect; i: number; n: number; depth: number; k: K; noun: string; initOpen: boolean;
  onChange: (e: MechEffect) => void; onMove: (d: -1 | 1) => void; onRemove: () => void;
}) {
  const [open, setOpen] = useState(initOpen);
  const bodyId = useId();
  const { vocab } = k;
  const up = (fn: (e: MechEffect) => void) => { const e = clone(eff); fn(e); onChange(e); };
  const t = eff.trigger ?? { evento: "al_lancio" };
  const b = eff.bersaglio ?? { lato: "nemico", forma: "singolo" };
  const a = eff.azione;
  const f = eff.formula ?? null;
  const op = a.op;
  const ev = t.evento;
  const suOggetto = b.lato === "oggetto";
  const line = effectLine(eff);
  const setA = (key: keyof MechAction, v: unknown) => up((e) => put(e.azione, key, v));
  const setF = (key: keyof MechFormula, v: unknown) => up((e) => { if (e.formula) put(e.formula, key, v); });
  const setT = (key: string, v: unknown) => up((e) => { e.trigger = e.trigger ?? { evento: "al_lancio" }; put(e.trigger, key, v); });
  const setB = (key: string, v: unknown) => up((e) => { e.bersaglio = e.bersaglio ?? { lato: "nemico", forma: "singolo" }; put(e.bersaglio, key, v); });
  const pct = (label: string, title?: string) => <Num label={label} unit="%" min={0} max={1000} value={a.pct} onChange={(v) => setA("pct", v)} title={title} />;
  const turni = <Num label="Turni" int min={0} max={99} value={a.turni} ph="0" onChange={(v) => setA("turni", v)} />;
  const statusF = <StatusSel value={a.status} k={k} onChange={(v) => up((e) => { put(e.azione, "status", rifStatus(v)); delete e.azione.polarita; })} />;
  // D4, D131: «applica status» scrive l'applicazione nella forma comune (status, durata, stack, intensità, probabilità)
  const ap = a.applicazione ?? { status_id: "" };
  const setAp = (fn: (x: MechApplication) => void) => up((e) => {
    const x: MechApplication = { ...(e.azione.applicazione ?? { status_id: "" }) }; fn(x); e.azione.applicazione = x;
  });
  const durata = ap.finche_origine ? "origine" : ap.perenne ? "perenne" : ap.durata_s ? "turni" : "suggerita";

  return (
    <div className={`mc-eff${open ? " is-open" : ""}`}>
      <div className="mc-effh">
        <button type="button" className="mc-exp" aria-expanded={open} aria-controls={bodyId} onClick={() => setOpen(!open)} title={line}>
          <span className="mc-caret" aria-hidden="true">{open ? "▾" : "▸"}</span>
          <span className="mc-effn">{depth > 1 ? "↳ " : ""}{noun} {i + 1}</span>
          <span className="mc-effs-t">{line}</span>
        </button>
        <span className="mc-ctl">
          <button type="button" className="btn icon ghost" disabled={i === 0} onClick={() => onMove(-1)} aria-label={`Sposta su ${noun} ${i + 1}`} title="Sposta su">↑</button>
          <button type="button" className="btn icon ghost" disabled={i === n - 1} onClick={() => onMove(1)} aria-label={`Sposta giù ${noun} ${i + 1}`} title="Sposta giù">↓</button>
          <button type="button" className="btn icon ghost" onClick={onRemove} aria-label={`Togli ${noun} ${i + 1}`} title="Togli">✕</button>
        </span>
      </div>
      {open && <div className="mc-effb" id={bodyId}>
        <Axis label="Quando" tip="Trigger: quando scatta l'effetto">
          <Sel label="Evento" value={ev} opts={entries(vocab.events).filter(([e]) => e === ev || k.kind === "passiva" || e !== "scambio_concluso")} onChange={(v) => up((e) => { e.trigger = { evento: v as MechEffect["trigger"]["evento"] }; })} />
          {(ev === "inizio_turno" || ev === "fine_turno") &&
            <Chips label="Turno di" value={t.chi ?? "se"} opts={[["se", "Chi lancia"], ["bersaglio", "Bersaglio"]]} onPick={(v) => setT("chi", v)} />}
          {ev === "dopo_abilita" && <VoceSel label="Dopo l'abilità" cat={k.citabili} value={t.abilita} ph="Un'abilità o un'#etichetta…"
            tip="Dopo quale abilità scatta: una del catalogo, l'attacco base, oppure ogni abilità con un'etichetta (#)" onChange={(v) => setT("abilita", v)} />}
          {ev === "azione_nemica" && <Chips label="Azione" value={t.abilita ?? ""}
            opts={[["", "Qualsiasi"], ["lancio", "Lancio"], ["attacco", "Attacco"], ["movimento", "Movimento"]]} onPick={(v) => setT("abilita", v)} />}
          {ev === "soglia_hp" && <Num label="Soglia vita" unit="%" min={1} max={99} value={t.soglia} ph="30" onChange={(v) => setT("soglia", v)} />}
        </Axis>

        <Axis label="Su chi" tip="Bersaglio: lato, forma e portata">
          <Chips label="Lato" value={b.lato} opts={entries(vocab.sides)} onPick={(v) => up((e) => {
            e.bersaglio = { ...b, lato: v as typeof b.lato };
            if (v !== "oggetto") return;
            // D714: una copia sola, quando si usa l'abilità, e soltanto mettere o togliere uno status
            e.bersaglio = { lato: "oggetto", forma: "singolo" }; e.trigger = { evento: "al_lancio" };
            if (!vocab.object_ops.includes(e.azione.op)) e.azione = { op: vocab.object_ops[0] };
            if (e.azione.applicazione) { delete e.azione.applicazione.finche_origine; delete e.azione.applicazione.stack; delete e.azione.applicazione.valore; }
            delete e.formula; delete e.scaling; delete e.condizioni; delete e.ritardo; delete e.figli;
          })} />
          {!suOggetto && <Chips label="Forma" value={b.forma} opts={entries(vocab.shapes)} onPick={(v) => up((e) => {
            e.bersaglio = { ...b, forma: v as typeof b.forma };
            if (v === "catena" && (e.bersaglio.n ?? 1) < 2) e.bersaglio.n = 3;
          })} />}
          {suOggetto && <span className="small muted">Una copia che chi usa l'abilità ha con sé, fuori dagli scontri. Che cosa succede poi lo dice lo status: «Che cosa concede», in Catalogo → Status.</span>}
          {(b.forma === "catena" || b.forma === "casuale" || b.forma === "area") &&
            <Num label={b.forma === "catena" ? "Salti" : "Max bersagli"} int min={b.forma === "catena" ? 2 : 1} max={50} value={b.n} ph="1" onChange={(v) => setB("n", v)} />}
          {b.forma === "area" && <Num label="Raggio" unit="m" min={0} value={b.raggio} ph="0" onChange={(v) => setB("raggio", v)} />}
          {b.forma === "catena" && <Num label="Calo a salto" unit="%" min={0} max={1000} value={b.calo} ph="0" onChange={(v) => setB("calo", v)} />}
          {b.lato !== "se" && !suOggetto && <Chips label="Portata" value={b.portata ?? "distanza"} opts={entries(vocab.reach)} onPick={(v) => setB("portata", v)} />}
        </Axis>

        <Axis label="Cosa fa" tip="Azione">
          <Sel label="Effetto" value={op} wide opts={entries(vocab.ops).filter(([o]) => !suOggetto || vocab.object_ops.includes(o as MechOp))} onChange={(v) => up((e) => {
            const prima = e.azione.op;
            e.azione = { op: v as MechOp };
            if (FORMULA_OPS.includes(v as MechOp) && !e.formula) e.formula = defaultFormula(k.kind);
            // la formula messa d'ufficio per un danno non passa a un effetto che non la chiede (sarebbe l'intensità, senza dirlo)
            else if (!FORMULA_OPS.includes(v as MechOp) && FORMULA_OPS.includes(prima)) delete e.formula;
          })} />
          {op === "cura" && <Check label="L'eccesso diventa scudo" checked={!!a.eccesso_scudo} onChange={(v) => setA("eccesso_scudo", v || undefined)} />}
          {op === "danno_e_cura" && pct("Cura", "% del danno che diventa cura (vuoto = 100%)")}
          {op === "scudo" && turni}
          {op === "status_applica" && <>
            <StatusSel value={ap.status_id === "" ? undefined : ap.status_id} k={k}
              onChange={(v) => up((e) => { e.azione.applicazione = { ...(e.azione.applicazione ?? { status_id: "" }), status_id: v }; delete e.azione.polarita; })} />
            {!suOggetto && <Num label="Stack" int min={1} max={99} value={ap.stack} ph="1" onChange={(v) => setAp((x) => put(x, "stack", v))} />}
            <Chips label="Durata" value={durata}
              opts={[["suggerita", "Suggerita"], ["turni", "Turni"], ["perenne", "Perenne"], ...(suOggetto ? [] : [["origine", "Finché lo mantiene"] as [string, string]])]}
              onPick={(v) => setAp((x) => {
                delete x.durata_s; delete x.perenne; delete x.finche_origine;
                if (v === "turni") x.durata_s = 3 * turnoS(k.vocab); else if (v === "perenne") x.perenne = true; else if (v === "origine") x.finche_origine = true;
              })} />
            {durata === "turni" && <Num label="Turni" int min={1} max={99} value={ap.durata_s ? Math.ceil(ap.durata_s / turnoS(k.vocab)) : undefined} ph="3"
              onChange={(v) => setAp((x) => { if (v) x.durata_s = v * turnoS(k.vocab); else delete x.durata_s; })} />}
            {!suOggetto && <Num label="Intensità" value={ap.valore} ph="0" title="Vuota = 0; con una formula vale la formula" onChange={(v) => setAp((x) => put(x, "valore", v))} />}
            <Num label="Probabilità" unit="%" min={1} max={100} value={ap.probabilita} ph="100" onChange={(v) => setAp((x) => put(x, "probabilita", v))} />
          </>}
          {(op === "status_rimuovi" || op === "status_consuma") && <>
            {statusF}
            {op === "status_rimuovi" && <span className="small muted" title="Toglie lo status scelto e quelli che ne derivano: un ramo («Maledizione») toglie tutte le sue, uno status preciso solo lui">e i suoi derivati</span>}
            {op !== "status_rimuovi" && <Num label="Stack" int min={1} max={99} value={a.stack} ph="1" onChange={(v) => setA("stack", v)} />}
          </>}
          {op === "stat_mod" && <>
            <VoceSel label="Statistica" cat={k.statMod} value={a.stat} ph="Cerca una statistica…"
              tip="Una statistica di combattimento, una del catalogo o un tipo di danno (la resistenza a quel tipo)" onChange={(v) => setA("stat", v)} />
            <Num label="Variazione" unit="%" value={a.valore} ph="+20" onChange={(v) => setA("valore", v)} />
            {turni}
          </>}
          {op === "evoca" && <>
            <VoceSel label="Specie" cat={k.voci.specie} value={a.nome} crea={k.creaSpecie} ph="Cerca una specie del bestiario…"
              tip={k.master ? "La specie evocata, dal bestiario; un nome nuovo la crea (abbozzo, da completare nel Bestiario)" : "La specie evocata, dal bestiario"}
              onChange={(v) => setA("nome", v)} />
            <Num label="Vita" unit="HP" min={0} value={a.hp} onChange={(v) => setA("hp", v)} />
            {turni}
          </>}
          {op === "campo" && <>
            <Txt label="Nome" value={a.nome} ph="es. Nebbia" onChange={(v) => setA("nome", v)} />
            {turni}
          </>}
          {op === "sposta" && <Chips label="Modo" value={a.modo ?? ""} opts={[["spingi", "Spingi"], ["attira", "Attira"], ["scambia", "Scambia"]]} onPick={(v) => setA("modo", v)} />}
          {op === "dispel" && <Chips label="Dissolve" value={a.modo === "cattivi" ? "cattivi" : "buoni"} opts={[["buoni", "Effetti positivi"], ["cattivi", "Effetti negativi"]]} onPick={(v) => setA("modo", v)} />}
          {op === "risorsa" && <>
            <VoceSel label="Risorsa" cat={k.voci.risorse} value={a.risorsa} ph="Cerca una risorsa…" onChange={(v) => setA("risorsa", v)} />
            <Chips label="Modo" value={a.modo ?? ""} opts={[["dai", "Dai"], ["togli", "Togli"], ["ruba", "Ruba"]]} onPick={(v) => setA("modo", v)} />
          </>}
          {op === "cd_mod" && <Num label="Turni di cooldown" value={a.valore} ph="−1" title="Negativo riduce, positivo allunga" onChange={(v) => setA("valore", v)} />}
          {op === "turno_mod" && <Chips label="Modo" value={a.modo ?? ""} opts={[["extra", "Turno extra"], ["anticipa", "Anticipa"], ["ritarda", "Ritarda"]]} onPick={(v) => setA("modo", v)} />}
          {op === "esegui_sotto" && pct("Soglia", "Uccide se la vita è sotto questa percentuale")}
          {op === "resuscita" && pct("Vita", `% di vita al ritorno (vuoto = ${regolaTesto("resurrezione_vita")}%)`)}
          {(op === "legame" || op === "riflesso") && <>{pct(op === "legame" ? "Diviso" : "Riflesso", op === "legame" ? `% del danno diviso (vuoto = ${regolaTesto("legame_danno_diviso")}%)` : "% del danno subito")}{turni}</>}
          {op === "doma" && pct("Sotto vita", `Soglia di vita per domare (vuoto = ${regolaTesto("doma_vita_massima")}%)`)}
          {op === "narrativo" && <Txt label="Testo" wide max={600} value={a.testo} ph="Cosa succede" onChange={(v) => setA("testo", v)} />}
        </Axis>

        {!suOggetto && <Axis label="Quanto" tip="Formula del valore">
          {!FORMULA_OPS.includes(op) &&
            <Check label="Usa una formula" checked={!!f} onChange={(v) => up((e) => { if (v) e.formula = defaultFormula(k.kind); else delete e.formula; })} />}
          {f && <>
            <Sel label="Base" value={f.base} opts={entries(vocab.bases).filter(([b]) => b === f.base || (k.kind === "miracolo" ? b !== "incantesimo" && b !== "arma" : k.kind === "passiva" || b !== "potenza") && (b !== "voce_guadagno" || op === "status_applica"))} onChange={(v) => up((e) => {
              const o = e.formula!;
              const nf: MechFormula = { base: v as MechFormula["base"] };
              for (const key of ["molt", "tipo", "penetrazione", "stat", "coeff"] as const) if (o[key] !== undefined) (nf as unknown as Obj)[key] = o[key];
              // D208: sopra il molt. magico o fisico di «incantesimo» e «arma» resta solo quello della statistica
              if (v === "voce_guadagno") { for (const key of ["molt", "tipo", "penetrazione", "stat", "coeff"] as const) delete nf[key]; nf.ogni = 100; }
              if (v === "potenza" || ((v === "incantesimo" || v === "arma") && nf.molt !== "statistica")) { delete nf.molt; delete nf.stat; delete nf.coeff; }
              if (v === "potenza") nf.pct = 100;
              e.formula = nf;
            })} />
            {f.base === "potenza" &&
              <Num label="Della potenza" unit="%" min={0} max={1000} value={f.pct} ph="100"
                title={k.kind === "passiva" ? "Quanta parte della potenza del miracolo in uso usa l'effetto che questa passiva aggiunge. Fuori da un miracolo vale 0. Vuoto = 100%." : "Quanta parte della potenza del miracolo (a + b × Fede) usa questo effetto. Vuoto = 100%."} onChange={(v) => setF("pct", v)} />}
            {f.base === "fissa" && <Num label="Valore" value={f.min} ph="0" onChange={(v) => setF("min", v)} />}
            {f.base === "voce_guadagno" && <>
              <VoceSel label="Voce" cat={k.voci.voci_guadagno} value={f.voce} ph="Cerca una voce del guadagno…"
                tip="Quale voce del guadagno di chi ha l'abilità (Mondo → Catalogo → Guadagno)" onChange={(v) => setF("voce", v)} />
              <Num label="1 ogni" value={f.ogni} ph="100" title="Un punto di forza ogni tanto della voce, contando solo i punti interi. A zero lo status non arriva" onChange={(v) => setF("ogni", v)} />
              <Num label="Minimo" value={f.min} ph="0" onChange={(v) => setF("min", v)} />
              <Num label="Massimo" value={f.max} ph="nessuno" title="Il tetto della forza; 0 o vuoto = senza tetto" onChange={(v) => setF("max", v)} />
            </>}
            {f.base === "intervallo" && <>
              <Num label="Min" value={f.min} ph="0" onChange={(v) => setF("min", v)} />
              <Num label="Max" value={f.max} ph="0" onChange={(v) => setF("max", v)} />
            </>}
            {f.base === "dadi" && <Txt label="Dadi" max={20} value={f.dadi} ph="2d6+3" onChange={(v) => setF("dadi", v)} />}
            {(f.base === "pct_hp" || f.base === "pct_danno" || f.base === "pct_eccesso") &&
              <Num label="Percentuale" unit="%" min={0} max={1000} value={f.pct} onChange={(v) => setF("pct", v)} />}
            {f.base === "pct_hp" && <>
              <Chips label="Di" value={f.di ?? "bersaglio"} opts={[["se", "Chi lancia"], ["bersaglio", "Bersaglio"]]} onPick={(v) => setF("di", v)} />
              <Chips label="Vita" value={f.quale ?? "max"} opts={[["max", "Massima"], ["attuale", "Attuale"], ["mancante", "Mancante"]]} onPick={(v) => setF("quale", v)} />
            </>}
            {f.base !== "potenza" && f.base !== "voce_guadagno" &&
              <span title={f.base === "incantesimo" || f.base === "arma" ? `La base ha già il suo moltiplicatore (${f.base === "arma" ? "fisico" : "magico"}): sopra si può aggiungere solo la statistica di chi usa.` : undefined}>
              <Sel label={f.base === "incantesimo" || f.base === "arma" ? "In più" : "Moltiplicatore"} value={f.molt ?? "nessuno"}
                opts={entries(vocab.mults).filter(([x]) => (f.base === "incantesimo" || f.base === "arma" ? x === "nessuno" || x === "statistica"
                  : k.kind !== "miracolo" || x === (f.molt ?? "nessuno") || (x !== "moltMag" && x !== "moltFis")))}
                onChange={(v) => up((e) => {
                  const nf = { ...(e.formula ?? f) };
                  if (v === "nessuno") delete nf.molt; else nf.molt = v as MechFormula["molt"];
                  if (v !== "grado_sfera") delete nf.sfera;
                  if (v !== "statistica") { delete nf.stat; delete nf.coeff; }
                  e.formula = nf;
                })} /></span>}
            {f.molt === "grado_sfera" && f.base !== "incantesimo" && f.base !== "arma" && f.base !== "potenza" &&
              <VoceSel label="Sfera" cat={k.voci.sfere} value={f.sfera} vuota="L'unica che ha" onChange={(v) => setF("sfera", v)}
                tip="Di quale sfera si legge il grado. Vale il grado del nodo scelto al lancio per quella sfera, o la somma dei nodi combinati. Vuota = l'unica sfera dell'incantesimo; con più sfere va indicata." />}
            {f.molt === "statistica" && f.base !== "potenza" &&
              <span title="Quale statistica di chi usa legge la formula. Il valore si moltiplica per coefficiente × statistica; chi non la ha la ha a 0.">
                <VoceSel label="Statistica" cat={k.voci.statistiche} value={f.stat} ph="es. Fede" onChange={(v) => setF("stat", v)} />
                <Num label="Coefficiente" value={f.coeff} ph="1" onChange={(v) => setF("coeff", v)} /></span>}
            {f.base === "voce_guadagno" ? null : k.kind === "miracolo" && (op === "danno" || op === "danno_e_cura")
              ? <VoceSel label="Tipo di danno" cat={k.voci.tipi_danno} value={f.tipo} vuota="Il dominio del dio" onChange={(v) => setF("tipo", v)}
                  tip="Si sceglie fra fisico, magico, puro, le sfere, il dominio del dio e i domini che ne derivano; il server rifiuta gli altri. Vuoto = il dominio del dio. Scritto, resta quello." />
              : <VoceSel label={op === "danno" || op === "danno_e_cura" ? "Tipo di danno" : "Tipo"} cat={k.voci.tipi_danno} value={f.tipo}
                  ph="Cerca un tipo di danno…" onChange={(v) => setF("tipo", v)} />}
            {f.base !== "voce_guadagno" && <Num label="Penetrazione" unit="%" min={0} max={1000} value={f.penetrazione} ph="0" title="% di resistenza ignorata" onChange={(v) => setF("penetrazione", v)} />}
          </>}
        </Axis>}

        <Axis label="Se" tip="Condizioni: tutte devono valere">
          {(eff.condizioni ?? []).map((c, ci) => (
            <CondRow key={ci} c={c} k={k} onRemove={() => up((e) => { e.condizioni!.splice(ci, 1); if (!e.condizioni!.length) delete e.condizioni; })}
              onChange={(nc) => up((e) => { e.condizioni![ci] = nc; })} />
          ))}
          <button type="button" className="btn ghost mc-add" disabled={(eff.condizioni?.length ?? 0) >= MAX_COND}
            onClick={() => up((e) => { e.condizioni = [...(e.condizioni ?? []), { soggetto: "bersaglio", test: "ha_status" }]; })}>＋ Condizione</button>
        </Axis>

        <Axis label="Scala" tip="Scaling: aumenta in percentuale per ogni unità">
          {(eff.scaling ?? []).map((s, si) => (
            <ScaleRow key={si} s={s} k={k} onRemove={() => up((e) => { e.scaling!.splice(si, 1); if (!e.scaling!.length) delete e.scaling; })}
              onChange={(ns) => up((e) => { e.scaling![si] = ns; })} />
          ))}
          <button type="button" className="btn ghost mc-add" disabled={(eff.scaling?.length ?? 0) >= MAX_SCAL}
            onClick={() => up((e) => { e.scaling = [...(e.scaling ?? []), { da: "stack", passo: 10 }]; })}>＋ Scaling</button>
        </Axis>

        <Axis label="Altro">
          {op !== "status_applica" && <Num label="Probabilità" unit="%" min={0} max={100} value={eff.probabilita} ph="100" onChange={(v) => up((e) => put(e, "probabilita", v))} />}
          <Num label="Critico extra" unit="%" min={0} max={1000} value={eff.critico} ph="0" onChange={(v) => up((e) => put(e, "critico", v))} />
          <Num label="Ritardo" unit="turni" int min={0} max={20} value={eff.ritardo} ph="0" title="Turni prima che scatti (bomba)" onChange={(v) => up((e) => put(e, "ritardo", v))} />
        </Axis>

        {depth < MAX_DEPTH && (
          <div className="mc-kids">
            <span className="mc-ax" title="Effetti che scattano quando questo colpisce">Al colpo</span>
            <EffectList items={eff.figli ?? []} max={MAX_KIDS} depth={depth + 1} k={k} noun="Sotto-effetto" addLabel="Sotto-effetto al colpo"
              onChange={(v) => up((e) => { if (v.length) e.figli = v; else delete e.figli; })} />
          </div>
        )}
      </div>}
    </div>
  );
}

function CondRow({ c, k, onChange, onRemove }: { c: MechCondition; k: K; onChange: (c: MechCondition) => void; onRemove: () => void }) {
  const set = (key: keyof MechCondition, v: unknown) => { const n = clone(c); put(n, key, v); onChange(n); };
  const t = c.test;
  return (
    <div className="mc-line">
      <Sel label="Chi" value={c.soggetto ?? "bersaglio"} opts={[["se", "Chi lancia"], ["bersaglio", "Bersaglio"]]} onChange={(v) => set("soggetto", v)} />
      <Sel label="Test" value={t} opts={entries(k.vocab.tests)} onChange={(v) => onChange({ soggetto: c.soggetto ?? "bersaglio", test: v })} />
      {(t === "ha_status" || t === "non_ha_status" || t === "stack_min") &&
        <StatusSel value={c.status} k={k} onChange={(v) => set("status", rifStatus(v))} />}
      {(t === "hp_sotto" || t === "hp_sopra") && <Num label="Vita" unit="%" value={c.valore} onChange={(v) => set("valore", v)} />}
      {(t === "stack_min" || t === "lanci_min") && <Num label="Almeno" value={c.valore} onChange={(v) => set("valore", v)} />}
      {(t === "tipo" || t === "taglia") && <Txt label={t === "tipo" ? "Tipo" : "Taglia"} value={c.testo} ph={t === "tipo" ? "es. Non morto" : "es. Grande"} onChange={(v) => set("testo", v)} />}
      {t === "storico" && <>
        <Txt label="Evento" value={c.testo} ph="es. uccide" onChange={(v) => set("testo", v)} />
        <Num label="Negli ultimi" unit="round" int min={0} max={99} value={c.entro} ph="0" title="0 = in tutto lo scontro" onChange={(v) => set("entro", v)} />
      </>}
      <button type="button" className="btn icon ghost mc-rm" aria-label="Togli la condizione" title="Togli" onClick={onRemove}>✕</button>
    </div>
  );
}

function ScaleRow({ s, k, onChange, onRemove }: { s: MechScaling; k: K; onChange: (s: MechScaling) => void; onRemove: () => void }) {
  const set = (key: keyof MechScaling, v: unknown) => { const n = clone(s); put(n, key, v); onChange(n); };
  return (
    <div className="mc-line">
      <Sel label="Per ogni" value={s.da} opts={entries(k.vocab.scales)} onChange={(v) => {
        const n: MechScaling = { da: v, passo: s.passo ?? 0 };
        if (s.max !== undefined) n.max = s.max;
        onChange(n);
      }} />
      {(s.da === "stack" || s.da === "consumati") && <StatusSel value={s.status} k={k} onChange={(v) => set("status", rifStatus(v))} />}
      {s.da === "storico" && <Txt label="Evento" value={s.evento} ph="es. uccide" onChange={(v) => set("evento", v)} />}
      {s.da === "grado_sfera" && <VoceSel label="Sfera" cat={k.voci.sfere} value={s.sfera} vuota="L'unica che ha" onChange={(v) => set("sfera", v)} />}
      <Num label="Passo" unit="%" value={s.passo} ph="10" onChange={(v) => set("passo", v ?? 0)} />
      <Num label="Tetto" unit="%" min={0} max={1000} value={s.max} ph="nessuno" onChange={(v) => set("max", v)} />
      <button type="button" className="btn icon ghost mc-rm" aria-label="Togli lo scaling" title="Togli" onClick={onRemove}>✕</button>
    </div>
  );
}

/* ---------------- Galleria dei modelli ---------------- */
function Gallery({ templates, onPick, onClose }: { templates: MechTemplate[]; onPick: (t: MechTemplate) => void; onClose: () => void }) {
  const id = useId();
  const [q, setQ] = useState("");
  const nq = norm(q.trim());
  const shown = templates.filter((t) => !nq || norm(`${t.nome} ${t.desc} ${t.gruppo}`).includes(nq));
  const groups = Array.from(new Set(shown.map((t) => t.gruppo)));
  return (
    <div className="mc-gal" role="region" aria-labelledby={id}>
      <div className="mc-galh">
        <span className="label" id={id}>Modelli ({shown.length})</span>
        <input className="input mc-galq" type="search" placeholder="Cerca un modello…" aria-label="Cerca un modello" value={q} autoComplete="off"
          onChange={(e) => setQ(e.target.value)} />
        <button type="button" className="btn ghost" onClick={onClose}>Chiudi</button>
      </div>
      {groups.map((g) => (
        <div key={g} className="mc-galg">
          <span className="mc-ax">{g}</span>
          <div className="mc-galgrid">
            {shown.filter((t) => t.gruppo === g).map((t) => (
              <button key={t.id} type="button" className="pick mc-tpl" onClick={() => onPick(t)} title={t.desc}>
                <b>{t.nome}</b><span className="xs muted">{t.desc}</span>
              </button>
            ))}
          </div>
        </div>
      ))}
      {!shown.length && <span className="small muted">Nessun modello trovato.</span>}
    </div>
  );
}

/* ---------------- Editor ---------------- */
export function MechEditor({ value, onChange, vocab, kindHint, lockKind, stripTemplateCosts, text, errors, required, aggiunta, onPotenza }: MechEditorProps) {
  const [gallery, setGallery] = useState(false);
  const [, ridisegna] = useState(0);
  const m = value;
  const kind: MechKind = m?.tipo ?? mechKind(kindHint);
  const { user } = useAuth();
  const master = user?.role === "master";
  const voci = vocab.voci;
  /** D368: la voce nata al volo (abbozzo) entra nel vocabolario già caricato e diventa la scelta, per id */
  const creaCon = (cat: CatalogoVoci, cosa: string, gruppo: string | undefined, fai: (nome: string) => Promise<number | undefined>): Crea | undefined =>
    master ? {
      etichetta: (t) => `+ Crea ${cosa} «${t}»`,
      fai: async (nome) => {
        const id = await fai(nome);
        if (id == null) return undefined;
        aggiungiVoce(cat, rifVoce(id), nome, gruppo);
        registraVoci(voci);
        ridisegna((n) => n + 1);
        return rifVoce(id);
      },
    } : undefined;
  const k: K = {
    vocab, kind, master, voci, citabili: citabili(voci),
    statMod: unisci([voci.stat_combattimento, "Di combattimento"], [voci.statistiche, "Del catalogo"], [voci.tipi_danno, "Tipi di danno"]),
    creaEtichetta: creaCon(voci.etichette, "l'etichetta", "Etichette", async (nome) => (await catalogoApi.creaEtichetta({ nome, abbozzo: true })).id),
    creaSpecie: creaCon(voci.specie, "la specie", undefined, async (nome) => (await catalogoApi.creaCreatura({ nome, abbozzo: true })).id),
  };
  registraStatus(vocab.status.status);  // il riepilogo delle righe dice il nome degli status (per id: D356)
  registraVoci(voci);                   // e delle altre voci (D368)
  const edit = (fn: (m: Mech) => void) => { if (!m) return; const n = clone(m); fn(n); onChange(n); };

  const pick = async (t: MechTemplate) => {
    if (m && m.effetti?.length && !await conferma(`Sostituire la meccanica attuale con il modello «${t.nome}»?`)) return;
    onChange(fromTemplate(t, kindHint, stripTemplateCosts));
    if (kindHint === "miracolo" && t.miracolo) onPotenza?.(t.miracolo.potenza_a, t.miracolo.potenza_b);
    setGallery(false);
  };
  const scratch = async () => {
    if (m && m.effetti?.length && !await conferma("Ricominciare da zero? La meccanica attuale si perde.")) return;
    onChange(blankMech(kindHint));
    setGallery(false);
  };

  const dur = m?.durata?.tipo ?? "istantaneo";
  const turnCost = (m?.costi ?? []).find((c) => c.per === "turno" && c.risorsa !== "stack");
  const setTurnCost = (patch: Partial<MechCost> | null) => edit((n) => {
    const rest = (n.costi ?? []).filter((c) => !(c.per === "turno" && c.risorsa !== "stack"));
    if (patch && (patch.valore ?? turnCost?.valore)) {
      rest.push({ risorsa: patch.risorsa ?? turnCost?.risorsa ?? "MP", valore: patch.valore ?? turnCost?.valore ?? 0, per: "turno" });
    }
    if (rest.length) n.costi = rest; else delete n.costi;
  });

  return (
    <div className="mc">
      {!aggiunta && !m && required && <p className="small muted mc-intro">Descrive che cosa fa davvero: quando scatta, su chi, cosa fa, quanto e a quali
        condizioni. È ciò che il motore del combattimento applica; costo Mana e ricarica li aggiungono i passi successivi.</p>}
      {!aggiunta && !m && !required && <p className="small muted mc-intro">Facoltativa: descrive l'abilità in effetti che il motore del combattimento sa applicare
        (quando scatta, su chi, cosa fa, quanto, a quali condizioni). Senza meccanica l'abilità resta solo testo.</p>}
      {!aggiunta && <div className="mc-bar">
        <button type="button" className="btn" aria-expanded={gallery} onClick={() => setGallery(!gallery)}>Parti da un modello</button>
        <button type="button" className="btn" onClick={scratch}>{m ? "Ricomincia da zero" : "Da zero"}</button>
        {m && !required && <button type="button" className="btn ghost" onClick={async () => {
          if (await conferma("Togliere la meccanica? L'abilità resta solo testo.")) onChange(null);
        }}>Togli la meccanica</button>}
      </div>}
      {!aggiunta && gallery && <Gallery templates={vocab.templates} onPick={pick} onClose={() => setGallery(false)} />}

      {m && <>
        <div className="mc-head">
          {!aggiunta && <>
          {lockKind
            ? (kindHint !== "miracolo" && kindHint !== "passiva") &&
              <Check label="Passiva (sempre attiva, non si lancia)" checked={m.tipo === "passiva"}
                onChange={(v) => edit((n) => { n.tipo = v ? "passiva" : mechKind(kindHint); })} />
            : <Chips label="Tipo" value={m.tipo} opts={entries(vocab.kinds)} onPick={(v) => edit((n) => { n.tipo = v as MechKind; })} />}
          <Chips label="Quando si usa" value={m.timing ?? "mio_turno"} opts={entries(vocab.timings)} onPick={(v) => edit((n) => { n.timing = v as Mech["timing"]; })} />
          <Chips label="Azione" value={m.azione ?? "principale"} opts={entries(vocab.actions)} onPick={(v) => edit((n) => { n.azione = v as Mech["azione"]; })} />
          <Chips label="Durata" value={dur} opts={entries(vocab.durations)} onPick={(v) => edit((n) => {
            const d = { ...(n.durata ?? { tipo: "istantaneo" }), tipo: v as NonNullable<Mech["durata"]>["tipo"] };
            if (v === "istantaneo") delete d.turni;
            if (v !== "mantenuto") { const c = (n.costi ?? []).filter((x) => x.per !== "turno" || x.risorsa === "stack"); if (c.length) n.costi = c; else delete n.costi; }
            n.durata = d;
          })} />
          {(dur === "turni" || dur === "canalizzato") &&
            <Num label="Turni" int min={1} max={99} value={m.durata?.turni} ph="3" onChange={(v) => edit((n) => { n.durata = { ...(n.durata ?? { tipo: dur }) }; put(n.durata, "turni", v); })} />}
          {(dur === "mantenuto" || dur === "canalizzato") &&
            <Check label="Interrompibile" checked={m.durata?.interrompibile ?? true} onChange={(v) => edit((n) => { n.durata = { ...(n.durata ?? { tipo: dur }), interrompibile: v }; })} />}
          {dur === "mantenuto" && <>
            <Num label="Costo per turno" min={0} value={turnCost?.valore} ph="0" onChange={(v) => setTurnCost(v ? { valore: v } : null)} />
            {turnCost && <VoceSel label="Risorsa" cat={voci.risorse} value={turnCost.risorsa} ph="Cerca una risorsa…"
              onChange={(v) => v && setTurnCost({ risorsa: v })} />}
          </>}
          <Check label="Tiro per colpire" checked={m.tiro_colpire ?? true} title="Senza tiro l'effetto colpisce sempre (come il Dardo arcano)"
            onChange={(v) => edit((n) => { n.tiro_colpire = v; })} />
          {m.tipo !== "passiva" && <>
            <Num label="Ricarica" int min={0} max={vocab.cd_max ?? 9999} value={m.cooldown?.valore || undefined} ph="nessuna"
              title="Dopo l'uso l'abilità non si può riusare per questo tempo. In turni di scontro oppure in tempo di gioco (ore, giorni, mesi, anni): una ricarica lunga scala quando per il personaggio passa il tempo, anche fuori dagli scontri. Vuota = nessuna (nella Forgia: quella del passo successivo)."
              onChange={(v) => edit((n) => { if (v) n.cooldown = { valore: v, unita: n.cooldown?.unita ?? "turni" }; else delete n.cooldown; })} />
            {!!m.cooldown?.valore && <Sel label="Unità" value={m.cooldown.unita ?? "turni"} opts={entries(vocab.cd_units)}
              onChange={(v) => edit((n) => { n.cooldown = { valore: n.cooldown?.valore ?? 1, unita: v as NonNullable<Mech["cooldown"]>["unita"] }; })} />}
          </>}
          </>}
          <VociMulti label="Etichette" hash cat={voci.etichette} max={MAX_TAGS} crea={k.creaEtichetta} value={m.etichette ?? []}
            tip={master ? "Le etichette dell'abilità («Proiettile», una sfera, un dio), dal catalogo; un nome nuovo la crea (abbozzo, da completare in Mondo → Catalogo → Etichette)"
              : "Le etichette dell'abilità, dal catalogo"}
            onChange={(v) => edit((n) => { if (v.length) n.etichette = v; else delete n.etichette; })} />
        </div>

        <EffectList items={m.effetti ?? []} max={vocab.max_effects} depth={1} k={k} noun="Effetto" addLabel="Effetto"
          onChange={(v) => edit((n) => { n.effetti = v; })} />

        {(m.fusione !== undefined) && (
          <div className="mc-head">
            <VociMulti label="Fusione di" cat={k.citabili} max={3}
              tip="Gli incantesimi (2 o 3) che questa abilità unisce: in combattimento si può usare solo se il personaggio li conosce tutti."
              value={m.fusione} onChange={(v) => edit((n) => { n.fusione = v; })} />
          </div>
        )}

        {(m.interazioni?.length || m.rider?.length || m.usi || m.rischio) ? (
          <p className="xs muted">Il modello ha anche interazioni, rider, usi o rischio: restano invariati (qui non si modificano).</p>
        ) : null}

        <div className="mc-sum" aria-live="polite">
          <span className="mc-ax">Riepilogo</span>
          {text ? <p className="small mc-text">{text}</p>
            : (m.effetti ?? []).length ? <ul className="small mc-lines">{m.effetti.map((e, i) => <li key={i}>{effectLine(e)}</li>)}</ul>
              : <p className="small muted">Nessun effetto.</p>}
          {!!errors?.length && <ul className="mc-errs" role="alert">{errors.map((e, i) => <li key={i} className="hint bad">{e}</li>)}</ul>}
        </div>
      </>}
    </div>
  );
}
