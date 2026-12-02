// Moduli di modifica della scheda per il Master. Ogni modulo salva solo il proprio campo con PATCH /characters/{id}.
import { useEffect, useState, type ReactNode } from "react";
import { api } from "../../api/client";
import type { Character, Profile, Pvp, RegnoPartenza, ResourceKey, Resources, RulesConfig } from "../../api/types";
import { useAppData } from "../../auth/AppData";
import { n, ROMAN } from "../../lib/format";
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

/* ---------- Intestazione: livello, EXP, cittadinanza, PvP, gilda. Il denaro è un oggetto del catalogo (D161) ---------- */
/** `cittadinanza`: l'id del regno come testo ("" = nessuno), D298 */
interface HeadDraft { level: number; exp_pct: number; cittadinanza: string; pvp: Pvp; gilda: { nome: string; ruolo: string } }

export function HeaderEditor(p: Props) {
  // D298: la cittadinanza è un regno per id, fra quelli non archiviati (più quello di adesso, anche se archiviato)
  const [regni, setRegni] = useState<RegnoPartenza[]>([]);
  useEffect(() => { api.regniPartenza().then(setRegni).catch(() => setRegni([])); }, []);
  const attuale = p.c.cittadinanza;
  const kingdoms = [{ value: "", label: "— nessuna" },
    ...regni.map((k) => ({ value: String(k.id), label: k.nome })),
    ...(attuale && !regni.some((k) => k.id === attuale.id) ? [{ value: String(attuale.id), label: `${attuale.nome} (archiviato)` }] : [])];
  return (
    <SectionForm<HeadDraft> {...p} what="Finestra di stato"
      init={(c) => ({ level: c.level, exp_pct: c.exp_pct, cittadinanza: c.cittadinanza ? String(c.cittadinanza.id) : "",
        pvp: c.pvp, gilda: { ...c.gilda } })}
      toPatch={({ cittadinanza, ...d }) => {
        const id = cittadinanza ? Number(cittadinanza) : null;
        // si manda solo se cambia: un regno archiviato non si sceglie di nuovo (422)
        return id === (attuale?.id ?? null) ? { ...d } : { ...d, cittadinanza_id: id };
      }}>
      {(d, set) => (
        <div className="ed-grid">
          <NumField label="Livello" value={d.level} int min={1} onChange={(v) => set({ ...d, level: v })}
            hint="Cambia solo il livello: la colonna Level up delle statistiche si modifica a parte" />
          <NumField label="EXP %" value={d.exp_pct} min={0} max={100} onChange={(v) => set({ ...d, exp_pct: v })} />
          <SelectField label="Cittadinanza" value={d.cittadinanza} options={kingdoms} onChange={(v) => set({ ...d, cittadinanza: v })}
            hint={p.c.regno_di_partenza ? `Regno di partenza: ${p.c.regno_di_partenza.nome}` : undefined} />
          <SelectField label="PvP" value={d.pvp} options={["Bianco", "Grigio", "Rosso"].map((x) => ({ value: x, label: x }))}
            onChange={(v) => set({ ...d, pvp: v as Pvp })} />
          <TextField label="Gilda" value={d.gilda.nome} onChange={(v) => set({ ...d, gilda: { ...d.gilda, nome: v } })} />
          <TextField label="Ruolo in gilda" value={d.gilda.ruolo} onChange={(v) => set({ ...d, gilda: { ...d.gilda, ruolo: v } })} />
        </div>
      )}
    </SectionForm>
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
   missioni sono entità) */
export type ListKey = "pets" | "curses" | "reputation";

const pctText = (p: unknown) => (p === "MAX" ? "MAX" : `${Number(p) || 0}%`);
const gradeText = (l: unknown) => `Grado ${ROMAN[Number(l)] ?? l}`;
const skillFields: FieldDef[] = [
  { key: "name", label: "Nome", kind: "text" },
  { key: "lvl", label: "Grado", kind: "grade" },
  { key: "pct", label: "%", kind: "pct" },
  { key: "cicli", label: "Cicli completati", kind: "int", min: 0,
    hint: "Ogni Grado X completato è un ciclo: livello totale = cicli × 10 + Grado (es. 3 cicli + IV = 34)" },
];

function listDefs(_c: Character): Record<ListKey, ListDef> {
  return {
    pets: {
      noun: "Pet", blank: () => ({ name: "", species: "", lvl: 1, passive: "", skills: [] }),
      summary: (p) => <>{p.species || "—"} · Lv {p.lvl} · {(p.skills || []).length} skill</>,
      fields: [
        { key: "name", label: "Nome", kind: "text" }, { key: "species", label: "Specie", kind: "text" },
        { key: "lvl", label: "Livello", kind: "int", min: 1 }, { key: "passive", label: "Passiva", kind: "text" },
        { key: "skills", label: "Skill del pet", kind: "sublist",
          sub: { noun: "Skill", blank: () => ({ name: "", lvl: 1, pct: 0 }), summary: (s) => <>{gradeText(s.lvl)} · {pctText(s.pct)}</>, fields: skillFields } },
      ],
    },
    curses: {
      noun: "Maledizione", blank: () => ({ name: "", desc: "", bonus: "", malus: "" }),
      summary: (m) => <>{m.malus || m.desc || ""}</>,
      fields: [{ key: "name", label: "Nome", kind: "text" }, { key: "desc", label: "Descrizione", kind: "area" },
        { key: "bonus", label: "Bonus", kind: "area" }, { key: "malus", label: "Malus", kind: "area" }],
    },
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

/** Corpo del PATCH di una lista: gli elementi conservano il loro id; quelli tolti vanno in `rimossi` (il server
    rifiuta una lista più corta senza di loro). */
function listPatch(field: ListKey, before: Item[], after: Item[]): Record<string, unknown> {
  const kept = new Set(after.map((it) => it.id).filter(Boolean));
  const gone = before.map((it) => it.id).filter((id) => id && !kept.has(id));
  return { [field]: after, ...(gone.length ? { rimossi: { [field]: gone } } : {}) };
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
