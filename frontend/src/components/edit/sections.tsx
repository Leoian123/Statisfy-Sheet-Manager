// Moduli di modifica della scheda per il Master. Ogni modulo salva solo il proprio campo con PATCH /characters/{id}.
import { useEffect, useState, type ReactNode } from "react";
import { api, errorText } from "../../api/client";
import { expApi, type AnteprimaExp } from "../../api/exp";
import type { Character, Profile, Pvp, RegnoPartenza, ResourceKey, Resources, RulesConfig } from "../../api/types";
import { useAppData } from "../../auth/AppData";
import { n } from "../../lib/format";
import { resourcesFor } from "../../lib/resources";
import { useBusy } from "../../lib/useCharacter";
import { useToast } from "../Toast";
import { EditActions, NumField, SelectField, TextField } from "./fields";
import { ListEditor, type FieldDef, type Item, type ListDef } from "./ListEditor";

/** Bozza locale + Salva/Annulla. `toPatch` trasforma la bozza nel corpo del PATCH. */
function SectionForm<T>({ c, init, toPatch, onChange, onClose, what, children }: {
  c: Character; init: (c: Character) => T; toPatch: (d: T) => Record<string, unknown>;
  onChange: (c: Character) => void; onClose: () => void; what: string;
  children: (d: T, set: (d: T) => void) => ReactNode;
}) {
  const [start] = useState(() => init(c));
  const [draft, setDraft] = useState<T>(start);
  const { busy, error, run } = useBusy();
  const toast = useToast();
  const dirty = JSON.stringify(draft) !== JSON.stringify(start);

  async function save() {
    const res = await run(() => api.patchCharacter(c.id, toPatch(draft)));
    if (res) {
      onChange(res);
      toast("SISTEMA", [`${what}: modifiche salvate.`]);
      onClose();
    }
  }

  return (
    <div className="ed-form">
      {children(draft, setDraft)}
      <EditActions busy={busy} dirty={dirty} error={error} onSave={save} onCancel={onClose} />
    </div>
  );
}

const clone = <T,>(x: T): T => JSON.parse(JSON.stringify(x));
type Props = { c: Character; onChange: (c: Character) => void; onClose: () => void };

/* ---------- Intestazione: livello, EXP, cittadinanza, PvP (la gilda è un'organizzazione, D330: non si scrive qui). Il denaro è un oggetto del catalogo (D161) ---------- */
/** `cittadinanza`: l'id del regno come testo ("" = nessuno), D298 */
interface HeadDraft { level: number; exp_pct: number; cittadinanza: string; pvp: Pvp }

export function HeaderEditor(p: Props) {
  // D298: la cittadinanza è un regno per id, fra quelli non archiviati (più quello di adesso, anche se archiviato)
  const [regni, setRegni] = useState<RegnoPartenza[]>([]);
  useEffect(() => { api.regniPartenza().then(setRegni).catch(() => setRegni([])); }, []);
  const attuale = p.c.cittadinanza;
  const kingdoms = [{ value: "", label: "— nessuna" },
    ...regni.filter((k) => k.id != null).map((k) => ({ value: String(k.id), label: k.nome ?? "" })),
    ...(attuale && !regni.some((k) => k.id === attuale.id) ? [{ value: String(attuale.id), label: `${attuale.nome} (archiviato)` }] : [])];
  return (<>
    {/* D502: la bozza riparte dalla scheda nuova dopo «Dai EXP» (livello ed EXP cambiati), così «Salva» non li riscrive */}
    <SectionForm<HeadDraft> key={`${p.c.level}:${p.c.exp_pct}`} {...p} what="Finestra di stato"
      init={(c) => ({ level: c.level, exp_pct: c.exp_pct, cittadinanza: c.cittadinanza ? String(c.cittadinanza.id) : "",
        pvp: c.pvp })}
      toPatch={({ cittadinanza, ...d }) => {
        const id = cittadinanza ? Number(cittadinanza) : null;
        // si manda solo se cambia: un regno archiviato non si sceglie di nuovo (422)
        return id === (attuale?.id ?? null) ? { ...d } : { ...d, cittadinanza_id: id };
      }}>
      {(d, set) => (
        <div className="ed-grid">
          <NumField label="Livello" value={d.level} int min={1} onChange={(v) => set({ ...d, level: v })}
            hint="Cambia solo il livello: la colonna Level up delle statistiche si modifica a parte" />
          <NumField label="EXP % (correzione)" value={d.exp_pct} min={0} max={100} onChange={(v) => set({ ...d, exp_pct: v })}
            hint="Scrive l'EXP così com'è, senza level up: per dare EXP usa «Dai EXP» qui sotto" />
          <SelectField label="Cittadinanza" value={d.cittadinanza} options={kingdoms} onChange={(v) => set({ ...d, cittadinanza: v })}
            hint={p.c.regno_di_partenza ? `Regno di partenza: ${p.c.regno_di_partenza.nome}`
              : p.c.luogo_di_partenza ? `Partito da: ${p.c.luogo_di_partenza.nome}` : undefined} />
          <SelectField label="PvP" value={d.pvp} options={["Bianco", "Grigio", "Rosso"].map((x) => ({ value: x, label: x }))}
            onChange={(v) => set({ ...d, pvp: v as Pvp })} />
        </div>
      )}
    </SectionForm>
    <DaiExp c={p.c} onChange={p.onChange} />
  </>);
}

const livelli = (k: number) => `+${k} ${k === 1 ? "livello" : "livelli"}`;
const numero = (s: string) => Number(s.trim().replace(",", "."));

/** D502: «Dai EXP» del Master. L'EXP in aggiunta (in % del livello) con l'anteprima del server e la conferma, come alla
 *  chiusura di uno scontro: oltre il 100% il PG sale di livello. */
function DaiExp({ c, onChange }: { c: Character; onChange: (c: Character) => void }) {
  const [quanta, setQuanta] = useState("");
  const [motivo, setMotivo] = useState("");
  const [prev, setPrev] = useState<AnteprimaExp | null>(null);
  const [errPrev, setErrPrev] = useState<string | null>(null);
  const { busy, error, run } = useBusy();
  const toast = useToast();
  const q = numero(quanta);
  const valida = quanta.trim() !== "" && Number.isFinite(q) && q > 0;

  useEffect(() => {  // l'anteprima, dopo una pausa nella digitazione; una risposta vecchia non sovrascrive la nuova
    setPrev(null);
    setErrPrev(null);
    if (!valida) return;
    let vivo = true;
    const t = setTimeout(() => {
      expApi.anteprima(c.id, q).then((a) => { if (vivo) setPrev(a); })
        .catch((e) => { if (vivo) setErrPrev(errorText(e)); });
    }, 250);
    return () => { vivo = false; clearTimeout(t); };
  }, [c.id, c.level, c.exp_pct, q, valida]);

  async function conferma() {
    const res = await run(() => expApi.dai(c.id, q, motivo.trim() || undefined));
    if (res) {
      onChange(res.scheda);
      toast("SISTEMA", [res.riga]);
      setQuanta("");
      setMotivo("");
    }
  }

  return (
    <div className="ed-form" style={{ marginTop: 12 }}>
      <div className="ed-grid">
        <TextField label="Dai EXP %" value={quanta} onChange={setQuanta} placeholder="es. 35"
          hint="EXP in aggiunta, in % del livello (100 = un livello): oltre il 100% sale di livello, come alla chiusura di uno scontro" />
        <TextField label="Motivo (facoltativo)" value={motivo} onChange={(v) => setMotivo(v.slice(0, 200))} />
      </div>
      <div className="row">
        <span className="xs muted num" aria-live="polite">
          {errPrev ? <span className="bad">{errPrev}</span>
            : prev ? `Lv ${n(prev.livello_prima)} · ${n(prev.exp_pct_prima)}% → Lv ${n(prev.livello_dopo)} · ${n(prev.exp_pct_dopo)}%`
              + (prev.livelli_guadagnati ? ` (${livelli(prev.livelli_guadagnati)})` : "")
            : quanta.trim() && !valida ? "Una quantità maggiore di 0." : "Scrivi quanta EXP dare per vedere l'anteprima."}
        </span>
        <span className="spacer" />
        <button type="button" className="btn primary" onClick={conferma} disabled={busy || !valida || !prev}>
          {busy ? "In corso…" : "Conferma"}</button>
      </div>
      {error && <p className="hint bad" role="alert">{error}</p>}
    </div>
  );
}

/* ---------- Profilo: identità, alleanze, aspetto (solo testo) ---------- */
export const PROFILE_FIELDS: { key: keyof Profile; label: string; area?: boolean; group: "id" | "look" }[] = [
  { key: "eta", label: "Età", group: "id" },
  { key: "sesso", label: "Sesso", group: "id" },
  { key: "patria", label: "Patria / Regno d'origine", group: "id" },
  { key: "alleanze", label: "Alleanze e legami", area: true, group: "id" },
  { key: "capelli", label: "Capelli", area: true, group: "look" },
  { key: "occhi", label: "Occhi", area: true, group: "look" },
  { key: "statura", label: "Statura e corporatura", group: "look" },
  { key: "abbigliamento", label: "Vestiti / Armatura", area: true, group: "look" },
  { key: "segni", label: "Segni particolari", area: true, group: "look" },
];

export function ProfileEditor(p: Props) {
  return (
    <SectionForm<Profile> {...p} what="Profilo" init={(c) => ({ ...c.profile })} toPatch={(d) => ({ profile: d })}>
      {(d, set) => (
        <div className="ed-grid">
          {/* la razza non sta nel profilo: si sceglie dal catalogo, in «Classi e razza» */}
          {PROFILE_FIELDS.map((f) => (
            <TextField key={f.key} label={f.label} area={f.area} value={d[f.key]} onChange={(v) => set({ ...d, [f.key]: v })} />
          ))}
        </div>
      )}
    </SectionForm>
  );
}

/* ---------- Risorse ---------- */
export function ResourcesEditor(p: Props & { max: Record<ResourceKey, number> }) {
  // Una riga per ogni risorsa che il PG possiede (dal catalogo); una risorsa senza valore parte dal massimo
  // I valori salvati sono esatti, con i decimali (la rigenerazione si calcola sul tempo trascorso): qui si mostrano
  // arrotondati, come ovunque, e si manda solo ciò che il Master ha cambiato, così il resto resta esatto.
  const defs = resourcesFor(p.c);
  const init = (c: Character): Resources =>
    ({ ...Object.fromEntries(defs.map((r) => [r.key, Math.floor(Math.min(c.resources[r.key] ?? p.max[r.key]!, p.max[r.key]!) + 1e-9)])) }) as Resources;
  const [shown] = useState(() => init(p.c));
  const changed = (d: Resources) => Object.fromEntries(Object.entries(d).filter(([k, v]) => v !== shown[k]));
  return (
    <SectionForm<Resources> {...p} what="Risorse" init={() => shown} toPatch={(d) => ({ resources: changed(d) })}>
      {(d, set) => (
        <>
          <div className="ed-grid">
            {defs.map(({ key: k, label }) => (
              <NumField key={k} label={`${label} / ${n(p.max[k]!)}`} value={d[k] ?? 0} min={0} max={p.max[k]!} onChange={(v) => set({ ...d, [k]: v })} />
            ))}
          </div>
          <div className="row">
            <button type="button" className="btn ghost" onClick={() => set({ ...d, ...p.max } as Resources)}>Tutto al massimo</button>
          </div>
        </>
      )}
    </SectionForm>
  );
}

/* ---------- Statistiche ---------- */
/* Colonne calcolate dal server: «Oggetti» dall'equipaggiamento, «Titoli» dai titoli del catalogo posseduti (passo 9, D21) */
const COMPUTED = new Set(["oggetti", "titoli"]);

function sourceDefs(rules: RulesConfig | null) {
  const list = rules?.sources ?? [];
  return list.length ? list : (["iniziale", "creazione", "investiti", "levelup", "altro", "titoli"] as const).map((k) => ({ key: k, label: k, help: "" }));
}

function rowTotal(r: Item, keys: string[]) {
  return keys.reduce((s, k) => s + (Number(r[k]) || 0), 0) + (Number(r.oggetti) || 0) + (Number(r.titoli) || 0);
}

export function StatsEditor(p: Props) {
  const { rules } = useAppData();
  const srcs = sourceDefs(rules).filter((s) => !COMPUTED.has(s.key));
  const keys = srcs.map((s) => s.key as string);
  const base = new Set(["STR", "DEX", "VIT", "INT"]);
  const known = new Set(p.c.stats.map((r) => r.code));
  const def: ListDef = {
    noun: "Statistica avanzata",
    nameKey: "code",
    blank: () => ({ code: "", name: "", kind: "avanzata", ...Object.fromEntries(keys.map((k) => [k, 0])), note: null }),
    summary: (r) => <>{r.name} · <b className="num gold-t">{n(rowTotal(r, keys))}</b></>,
    canRemove: (r) => !base.has(r.code),
    fields: [],
    fieldsFor: (r) => {
      const f: FieldDef[] = [];
      if (!known.has(r.code) || !r.code) f.push({ key: "code", label: "Codice", kind: "text", hint: "2–5 lettere maiuscole, es. FED" });
      f.push({ key: "name", label: "Nome", kind: "text" });
      f.push(...srcs.map((s): FieldDef => ({ key: s.key, label: s.label, kind: "num", hint: s.help })));
      if ("titoli" in r) f.push({ key: "titoli", label: "Titoli", kind: "static", hint: "Calcolata dai titoli del catalogo che possiede", render: (x) => n(Number(x.titoli) || 0) });
      if ("oggetti" in r) f.push({ key: "oggetti", label: "Oggetti", kind: "static", hint: "Calcolata dagli oggetti equipaggiati", render: (x) => n(Number(x.oggetti) || 0) });
      f.push({ key: "total", label: "Totale", kind: "static", render: (x) => <b className="gold-t">{n(rowTotal(x, keys))}</b> });
      f.push({ key: "note", label: "Nota", kind: "area" });
      return f;
    },
  };
  return (
    <SectionForm<Item[]> {...p} what="Statistiche" init={(c) => clone(c.stats) as Item[]}
      toPatch={(d) => ({
        stats: d.map((r) => {
          // il totale, la colonna «Titoli» (dai titoli posseduti) e la spiegazione non si scrivono
          const { total: _t, titoli: _ti, modificatori: _m, ...rest } = r;
          void _t; void _ti; void _m;
          return { ...rest, code: String(rest.code || "").trim().toUpperCase(), note: rest.note || null };
        }),
      })}>
      {(d, set) => (
        <>
          <ListEditor items={d} onChange={set} def={def} />
          <p className="footnote">«Oggetti» è calcolata dagli oggetti equipaggiati e «Titoli» dai titoli del catalogo che possiede: non si modificano. Le risorse correnti scendono al nuovo massimo se serve.</p>
        </>
      )}
    </SectionForm>
  );
}

/* ---------- Liste dei tab ---------- */
/* Titoli, talenti e abilità non sono liste della scheda: sono del catalogo e hanno le loro tab (D107). Dalla revisione
   0049 nemmeno l'inventario: gli oggetti sono istanze del catalogo (D163); dalla 0060 nemmeno le quest (D244: le
   missioni sono entità); dalla 0073 nemmeno le maledizioni (D341: sono status del ramo «Maledizione»); dalla 0074
   nemmeno i pet (D344: sono esemplari legati, con i loro comandi nella tab) */
export type ListKey = "reputation";

function listDefs(_c: Character): Record<ListKey, ListDef> {
  return {
    reputation: {
      noun: "Reputazione", nameKey: "target", blank: () => ({ scope: "PNG", target: "", value: 0, range: 10, label: "Neutrale" }),
      summary: (r) => <>{r.scope} · {r.label}{Number(r.range) ? ` · ${Number(r.value) > 0 ? "+" : ""}${n(Number(r.value) || 0)}/${n(Number(r.range))}` : ""}</>,
      fields: [
        { key: "target", label: "Verso", kind: "text" },
        { key: "scope", label: "Ambito", kind: "text", hint: "Regionale, Gruppo, PNG, Cosmica…" },
        { key: "value", label: "Valore", kind: "num" }, { key: "range", label: "Scala ±", kind: "num", min: 0, hint: "0 = scala non numerica" },
        { key: "label", label: "Etichetta", kind: "text", hint: "es. Benvoluto, Fiducia" },
      ],
    },
  };
}

/** Corpo del PATCH di una lista: la lista intera (revisione 0074: `rimossi` non c'è più, le liste con id erano i pet). */
function listPatch(field: ListKey, _before: Item[], after: Item[]): Record<string, unknown> {
  return { [field]: after };
}

export function ListSectionEditor({ field, what, ...p }: Props & { field: ListKey; what: string }) {
  const def = listDefs(p.c)[field];
  const all = (p.c[field] ?? []) as Item[];
  return (
    <SectionForm<Item[]> {...p} what={what} init={(c) => clone(c[field] as Item[])} toPatch={(d) => listPatch(field, all, d)}>
      {(d, set) => <ListEditor items={d} onChange={set} def={def} />}
    </SectionForm>
  );
}
