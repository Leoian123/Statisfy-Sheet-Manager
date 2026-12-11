import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { classiApi, type ClasseCreazione } from "../api/classi";
import { api, errorText } from "../api/client";
import type { Derived, LuogoPartenza, RegnoPartenza, RulesConfig, StatRow } from "../api/types";
import { useAppData } from "../auth/AppData";
import { Loading, SysMsg } from "../components/Status";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import { IconaClasse } from "../components/IconaClasse";
import { ricevi } from "../lib/classi";
import { avvisiApi } from "../api/avvisiCombinazione";
import { motivoNonSceglibile, nomeCarta, ordinaPartenza, sceglibile, sceltaValida, type AvvisoCombinazione } from "../lib/regniPartenza";
import { fmt } from "../lib/format";

const STEPS = ["Nome", "Classe", "Statistiche", "Riepilogo"];
type Code = "STR" | "DEX" | "VIT" | "INT";
const CODES: Code[] = ["STR", "DEX", "VIT", "INT"];
const STAT_INFO: Record<Code, { name: string; desc: string }> = {
  STR: { name: "Forza", desc: "Danno fisico, carico, stamina" },
  DEX: { name: "Destrezza", desc: "Evasione, precisione, stamina" },
  VIT: { name: "Vitalità", desc: "Vita, rigenerazione, resistenze" },
  INT: { name: "Intelligenza", desc: "Mana, bonus EXP, danno magico" },
};
const PREVIEW_KEYS = ["hp", "mp", "sp", "carico", "evasione", "precisione", "difesa", "critico", "blocco", "bonusExp"];

interface Wizard {
  step: number;
  name: string;
  /** l'id di una classe del catalogo che si sceglie alla creazione */
  classId: number | null;
  stats: Record<Code, number>;
  /** D291: l'id del regno di partenza (null = non ancora scelto: nessun regno è preselezionato) */
  regno: number | null;
  /** D527: o l'id del luogo di partenza; con un luogo scelto il regno è vuoto */
  luogo: number | null;
}

// Lo stato del wizard sopravvive ai cambi di schermata (come nel mockup)
let saved: Wizard | null = null;

function fresh(rules: RulesConfig): Wizard {
  const b = rules.creation.base;
  return { step: 1, name: "", classId: null, stats: { STR: b, DEX: b, VIT: b, INT: b }, regno: null, luogo: null };
}

export function Crea() {
  const { rules } = useAppData();
  if (!rules) return <Loading />;
  return <Wizard rules={rules} />;
}

function Wizard({ rules }: { rules: RulesConfig }) {
  const C = rules.creation;
  const navigate = useNavigate();
  const toast = useToast();
  const { refreshChars, mondo } = useAppData();
  const [w, setW] = useState<Wizard>(() => saved ?? fresh(rules));
  const [preview, setPreview] = useState<Derived[] | null>(null);
  const [previewErr, setPreviewErr] = useState<string | null>(null);
  const [stale, setStale] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitErr, setSubmitErr] = useState<string | null>(null);
  // le classi che si possono scegliere vengono dal catalogo (passo 11), non più dalle regole
  const [classi, setClassi] = useState<ClasseCreazione[] | null>(null);
  const [classiErr, setClassiErr] = useState<string | null>(null);
  useEffect(() => {
    classiApi.perCreazione().then(setClassi).catch((e) => setClassiErr(errorText(e)));
  }, []);
  // D291: i regni di partenza sono entità del catalogo, con le loro opportunità (non più un elenco delle regole)
  const [regni, setRegni] = useState<RegnoPartenza[] | null>(null);
  const [luoghi, setLuoghi] = useState<LuogoPartenza[]>([]);  // D527
  useEffect(() => {
    api.regniPartenza().then(setRegni).catch((e) => setClassiErr(errorText(e)));
    api.luoghiPartenza().then(setLuoghi).catch((e) => setClassiErr(errorText(e)));
  }, []);
  // D489: un regno scelto prima che il Master lo chiudesse o lo nascondesse non vale più
  useEffect(() => {
    const id = sceltaValida(regni, w.regno);
    if (id !== w.regno) setW((x) => ({ ...x, regno: id }));
  }, [regni]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { saved = w; }, [w]);
  const upd = (p: Partial<Wizard>) => setW((x) => ({ ...x, ...p }));

  const remaining = C.bonus_points - CODES.reduce((s, k) => s + (w.stats[k] - C.base), 0);
  const cls = classi?.find((x) => x.id === w.classId) ?? null;
  const kingdom = regni?.find((k) => k.id != null && k.id === w.regno && sceglibile(k)) ?? null;
  const luogo = kingdom ? null : luoghi.find((l) => l.id === w.luogo) ?? null;
  // D490: gli avvisi del Master per la classe e il regno scelti, letti prima della conferma (non vietano)
  const [avvisi, setAvvisi] = useState<AvvisoCombinazione[]>([]);
  useEffect(() => {
    if (w.step !== 4 || (w.classId == null && w.regno == null)) { setAvvisi([]); return; }
    let vivo = true;
    avvisiApi.perCreazione(w.classId, kingdom?.id ?? null).then((x) => { if (vivo) setAvvisi(x); }).catch(() => { if (vivo) setAvvisi([]); });
    return () => { vivo = false; };
  }, [w.step, w.classId, kingdom?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const nameCheck = useMemo(() => {
    const name = w.name.trim();
    if (!name) return { ok: false, empty: true, msg: `${C.name_min}–${C.name_max} caratteri, solo lettere e numeri.` };
    if (!/^[A-Za-z0-9]+$/.test(name)) return { ok: false, msg: "Solo lettere e numeri: niente spazi, accenti o simboli." };
    if (name.length < C.name_min) return { ok: false, msg: `Troppo corto: ${name.length} caratteri su minimo ${C.name_min}.` };
    if (name.length > C.name_max) return { ok: false, msg: `Troppo lungo: ${name.length} caratteri su massimo ${C.name_max}.` };
    return { ok: true, msg: "Formato valido. L'unicità viene verificata alla conferma." };
  }, [w.name, C]);

  const valid = (k: number): boolean => {
    if (k === 1) return nameCheck.ok;
    if (k === 2) return !!cls;
    if (k === 3) return remaining === 0;
    return valid(1) && valid(2) && valid(3) && !!(kingdom ?? luogo);
  };
  const canReach = (k: number) => { for (let j = 1; j < k; j++) if (!valid(j)) return false; return true; };
  const goStep = (k: number) => { if (k >= 1 && k <= 4 && (k === w.step || canReach(k))) { upd({ step: k }); setSubmitErr(null); } };

  // Anteprima derivate dal server, con debounce. D486: con la classe il server calcola il PG che nascerebbe (ciò che
  // la classe concede e la dotazione indossata, D485), quindi l'anteprima coincide con il PG creato.
  const statsKey = CODES.map((k) => w.stats[k]).join(",");
  useEffect(() => {
    if (w.step < 3) return;
    setStale(true);
    const t = window.setTimeout(() => {
      const stats: StatRow[] = CODES.map((code) => ({
        code, name: STAT_INFO[code].name, kind: "base", iniziale: C.base, creazione: w.stats[code] - C.base,
        investiti: 0, levelup: 0, altro: 0, titoli: 0, oggetti: 0, note: null, total: w.stats[code],
      }));
      api.preview({ stats, ...(w.classId != null ? { classe_id: w.classId } : {}) })
        .then((r) => { setPreview(r.derived); setPreviewErr(null); })
        .catch((e) => setPreviewErr(errorText(e)))
        .finally(() => setStale(false));
    }, 250);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statsKey, w.classId, w.step >= 3]);

  const pd = useMemo(() => Object.fromEntries((preview ?? []).map((d) => [d.key, d])), [preview]);

  function setStat(code: Code, delta: number) {
    const v = w.stats[code] + delta;
    if (delta > 0 && remaining <= 0) return;
    if (v < C.min) return;
    upd({ stats: { ...w.stats, [code]: v } });
  }
  function randomize() {
    const s: Record<Code, number> = { STR: C.base, DEX: C.base, VIT: C.base, INT: C.base };
    for (let i = 0; i < C.bonus_points; i++) s[CODES[Math.floor(Math.random() * CODES.length)]]++;
    upd({ stats: s });
  }

  async function confirm() {
    if (!valid(4) || !cls) return;
    const partenza = kingdom?.id != null ? { regno_id: kingdom.id } : luogo ? { luogo_id: luogo.id } : null;
    if (!partenza) return;
    setSubmitting(true);
    setSubmitErr(null);
    try {
      const c = await api.createCharacter({ name: w.name.trim(), classe_id: cls.id, stats: { ...w.stats }, ...partenza });
      saved = null;
      await refreshChars();
      toast("SISTEMA", [mondo ? `Benvenuto in ${mondo}, ${c.name}.` : `Benvenuto, ${c.name}.`], { gold: true });  // D516
      navigate(`/personaggi/${c.id}`);
    } catch (e) {
      setSubmitErr(errorText(e));
      setSubmitting(false);
    }
  }

  const foot = (
    <div className="cr-foot">
      <button type="button" className="btn ghost" disabled={w.step === 1} onClick={() => goStep(w.step - 1)}>← Indietro</button>
      {w.step === 4
        ? <button type="button" className="btn primary" disabled={!valid(4) || submitting} onClick={confirm}>{submitting ? "Registrazione…" : "[CONFERMA]"}</button>
        : <button type="button" className="btn primary" disabled={!valid(w.step)} onClick={() => goStep(w.step + 1)}>
            {w.step === 2 && cls ? `Gioco da ${cls.nome} →` : "Avanti →"}
          </button>}
    </div>
  );

  const previewGrid = (
    <div className={`cr-dgrid${stale ? " stale" : ""}`} aria-busy={stale}>
      {PREVIEW_KEYS.map((k) => {
        const d = pd[k];
        return (
          <div className="kv" key={k}>
            <span className="label">{d?.label ?? k}</span>
            <span className="v">{d ? fmt(d.value, d.fmt) : "…"}</span>
            <span className="xs muted mono">{d ? `${d.formula}${d.bonus ? ` · oggetti +${fmt(d.bonus, d.fmt)}` : ""}` : " "}</span>
          </div>
        );
      })}
    </div>
  );

  let body: JSX.Element;
  if (w.step === 1) {
    body = (
      <Win title="Passo 1 · Nome dell'Immortale">
        <SysMsg lines={["Connessione neurale stabilita.", `Inserisci il nome con cui gli abitanti ${mondo ? `di ${mondo}` : "del mondo"} ti conosceranno.`]} />
        <div className="field">
          <label className="label" htmlFor="cr-name">Nome del personaggio</label>
          <input className="input" id="cr-name" type="text" autoComplete="off" spellCheck={false} autoCapitalize="off" autoFocus
            value={w.name} placeholder="Es. Kaelen" aria-describedby="cr-name-hint cr-name-note"
            onChange={(e) => upd({ name: e.target.value })}
            onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); if (valid(1)) goStep(2); } }} />
          <span className={`hint ${"empty" in nameCheck ? "" : nameCheck.ok ? "good" : "bad"}`} id="cr-name-hint" role="status">{nameCheck.msg}</span>
          <span className="footnote" id="cr-name-note">Il nome è unico sul server e non potrà essere modificato.</span>
        </div>
        {foot}
      </Win>
    );
  } else if (w.step === 2) {
    body = (
      <Win title="Passo 2 · Classe">
        <p className="small muted">Scegli la classe con cui parti. Le statistiche si distribuiscono al passo successivo.</p>
        {classiErr && <SysMsg tag="[ERRORE]">{classiErr}</SysMsg>}
        {!classi && !classiErr && <Loading text="Caricamento delle classi…" />}
        {classi && !classi.length && <p className="small muted">Il catalogo non ha classi che si possono scegliere alla creazione: le indica il Master in Mondo → Catalogo → Classi.</p>}
        <div className="cr-carte">
          {(classi ?? []).map((c) => (
            <button key={c.id} type="button" className="pick cr-carta" aria-pressed={c.id === w.classId}
                    style={c.colore ? { ["--cl" as string]: c.colore } : undefined}
                    title={c.atmosfera || c.descrizione || undefined} onClick={() => upd({ classId: c.id })}>
              <IconaClasse icona={c.icona} nome={c.nome} colore={c.colore} size={30} />
              <h3>{c.nome}</h3>
              {c.ruolo && <span className="cr-ruolo">{c.ruolo}</span>}
            </button>
          ))}
        </div>
        {cls && (
          <div className="cr-scelta" style={cls.colore ? { ["--cl" as string]: cls.colore } : undefined}>
            <div className="cr-scena" aria-hidden="true"><IconaClasse icona={cls.icona} nome={cls.nome} colore={cls.colore} size={72} /></div>
            {(cls.atmosfera || cls.descrizione) && <p className="cr-atm">{cls.atmosfera || cls.descrizione}</p>}
            {cls.adatto_a && <p className="small"><span className="muted">Adatto a:</span> {cls.adatto_a}.</p>}
            {cls.concede.length > 0 && (
              <details className="cr-ricevi">
                <summary>Che cosa ricevi da {cls.nome}</summary>
                {cls.atmosfera && cls.descrizione && <p className="small muted">{cls.descrizione}</p>}
                {cls.concede.length > 0 && <ul className="small">{cls.concede.map((x, i) => <li key={i}>{ricevi(x, cls.nome)}</li>)}</ul>}
                {cls.equip.length > 0 && <p className="xs muted">Ciò che si indossa nasce indossato, dove trova il posto libero; il resto va nella borsa.</p>}
              </details>
            )}
          </div>
        )}
        {foot}
      </Win>
    );
  } else if (w.step === 3) {
    const cnt = remaining === 0 ? "ok" : remaining > C.bonus_points ? "over" : "";
    body = (
      <Win title="Passo 3 · Statistiche">
        <div className="grid-2">
          <div className="stack">
            <div className={`cr-counter ${cnt}`} aria-live="polite">Punti bonus: <b>{remaining}</b> / {C.bonus_points}</div>
            {remaining === 0
              ? <span className="hint good">Tutti i punti sono distribuiti.</span>
              : remaining > 0
                ? <span className="hint">Distribuisci ancora {remaining} {remaining === 1 ? "punto" : "punti"} per proseguire.</span>
                : <span className="hint bad">Hai speso {Math.abs(remaining)} punti di troppo.</span>}
            <p className="xs muted">Ogni statistica parte da {C.base}. Puoi scendere fino a {C.min} per ottenere punti extra, con penalità sotto {C.base}.</p>
            <div>
              {CODES.map((code) => {
                const v = w.stats[code];
                const delta = v - C.base;
                return (
                  <div className="cr-stat" key={code}>
                    <div className="stack" style={{ gap: 0 }}>
                      <span><span className="cr-code">{code}</span> <span className="small">{STAT_INFO[code].name}</span></span>
                      <span className="xs muted">{STAT_INFO[code].desc}</span>
                    </div>
                    <div className="cr-ctl">
                      <button type="button" className="btn icon" aria-label={`Diminuisci ${code}`} disabled={v <= C.min} onClick={() => setStat(code, -1)}>−</button>
                      <span className="cr-val" aria-live="polite">{v}</span>
                      <button type="button" className="btn icon" aria-label={`Aumenta ${code}`} disabled={remaining <= 0} onClick={() => setStat(code, 1)}>+</button>
                    </div>
                    <div className="cr-chips">
                      {/* lo spazio dell'etichetta è sempre riservato: comparendo non sposta la pagina sotto il dito */}
                      <span className={`chip ${delta > 0 ? "good" : "muted"}`} style={delta === 0 ? { visibility: "hidden" } : undefined} aria-hidden={delta === 0 || undefined}>
                        {delta >= 0 ? "+" : "−"}{Math.abs(delta)} creazione</span>
                      {v < C.base && <span className="chip warn">Sotto la base: penalità</span>}
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="row">
              <button type="button" className="btn" onClick={randomize}>Distribuzione casuale</button>
              <button type="button" className="btn ghost" onClick={() => upd({ stats: { STR: C.base, DEX: C.base, VIT: C.base, INT: C.base } })}>Azzera</button>
            </div>
          </div>
          <div className="stack">
            <span className="label">Anteprima derivate</span>
            {previewGrid}
            {previewErr ? <p className="hint bad" role="alert">{previewErr}</p>
              : <p className="footnote">Valori calcolati dal server sulle statistiche di creazione, con l'equipaggiamento di partenza della classe indossato.</p>}
          </div>
        </div>
        {foot}
      </Win>
    );
  } else {
    const issues: { step: number; text: string }[] = [];
    if (!valid(1)) issues.push({ step: 1, text: "Nome non valido" });
    if (!valid(2)) issues.push({ step: 2, text: "Classe non scelta" });
    if (!valid(3)) issues.push({ step: 3, text: "Punti bonus non distribuiti" });
    if (!kingdom && !luogo) issues.push({ step: 4, text: "Partenza non scelta" });
    const line = (k: string, v: string) => <span><span className="cr-k">{k}:</span> {v}</span>;
    const res = pd.hp && pd.mp && pd.sp ? `HP ${fmt(pd.hp.value, pd.hp.fmt)} · MP ${fmt(pd.mp.value, pd.mp.fmt)} · SP ${fmt(pd.sp.value, pd.sp.fmt)}` : "…";
    body = (
      <Win title="Passo 4 · Riepilogo" gold>
        <div className="sysmsg gold cr-tele">
          <span className="tag">[SISTEMA] Registrazione Immortale</span>
          {line("Nome", w.name.trim() || "—")}
          {line("Classe", cls ? cls.nome : "—")}
          {line("Statistiche", CODES.map((k) => `${k} ${w.stats[k]}`).join(" · "))}
          {line("Risorse", res)}
          {line("Dalla classe", cls ? (cls.concede.map((x) => ricevi(x, cls.nome)).join(" · ") || cls.descrizione || "—") : "—")}
          {line("Dotazione", cls && cls.equip.length ? cls.equip.join(" · ") : "—")}
          {line(luogo ? "Luogo di partenza" : "Regno di partenza", kingdom?.nome ?? luogo?.nome ?? "da scegliere")}
        </div>
        <div className="field" role="group" aria-labelledby="cr-regno-l">
          <span className="label" id="cr-regno-l">{luoghi.length ? "Da dove parti" : "Regno di partenza"}</span>
          {!regni && !classiErr && <Loading text="Caricamento dei regni…" />}
          <div className="cr-carte cr-regni scroll-y">
            {ordinaPartenza(regni ?? []).map((k, i) => {
              const no = motivoNonSceglibile(k);
              return (
                <button key={k.id ?? `nascosto-${i}`} type="button" className={`pick cr-carta cr-regno${k.accesso === "consigliato" ? " consigliato" : ""}`}
                        aria-pressed={k.id != null && k.id === kingdom?.id} disabled={no != null}
                        style={k.colore ? { ["--cl" as string]: k.colore } : undefined}
                        title={no ?? ([k.atmosfera || k.descrizione, k.opportunita].filter(Boolean).join("\n") || undefined)}
                        onClick={() => upd({ regno: k.id, luogo: null })}>
                  <span className="cr-regno-t">
                    <IconaClasse icona={k.id == null ? "" : k.icona} nome={k.nome ?? "?"} colore={k.colore} size={22} />
                    <h3>{nomeCarta(k)}</h3>
                  </span>
                  {k.accesso === "consigliato" && <span className="chip gold">Consigliato</span>}
                  {k.accesso === "chiuso" && <span className="xs muted">{no}</span>}
                  {k.stile && k.accesso !== "chiuso" && <span className="cr-ruolo">{k.stile}</span>}
                </button>
              );
            })}
            {luoghi.map((l) => (
              <button key={`l${l.id}`} type="button" className="pick cr-carta cr-regno" aria-pressed={l.id === luogo?.id}
                      title={l.descrizione || undefined} onClick={() => upd({ regno: null, luogo: l.id })}>
                <span className="cr-regno-t"><h3>{l.nome}</h3></span>
                <span className="cr-ruolo">{l.tipo}</span>
              </button>
            ))}
          </div>
          {luogo ? (
            <div className="cr-scelta cr-regno-scelto">
              {luogo.descrizione && <p className="cr-atm">{luogo.descrizione}</p>}
              <span className="hint">Parti da un luogo: non hai ancora una cittadinanza. Nessun bonus né malus.</span>
            </div>
          ) : kingdom ? (
            <div className="cr-scelta cr-regno-scelto" style={kingdom.colore ? { ["--cl" as string]: kingdom.colore } : undefined}>
              {(kingdom.atmosfera || kingdom.descrizione) && <p className="cr-atm">{kingdom.atmosfera || kingdom.descrizione}</p>}
              {kingdom.adatto_a && <p className="small"><span className="muted">Adatto a:</span> {kingdom.adatto_a}.</p>}
              <span className="hint">{kingdom.opportunita ? kingdom.opportunita + " " : ""}È un'indicazione: nessun bonus né malus.</span>
            </div>
          ) : <span className="hint">Scegli da dove inizi: serve per confermare.</span>}
        </div>
        {avvisi.length > 0 && (
          <div className="sysmsg cr-avvisi" role="note">
            <span className="tag">[AVVISO DEL MASTER]</span>
            {avvisi.map((a) => <span key={a.id}>{a.testo}</span>)}
            <span className="xs muted">Puoi confermare lo stesso: è un consiglio, non un divieto.</span>
          </div>
        )}
        <SysMsg tag="[AVVISO]" lines={["Dopo la conferma nome e statistiche non sono modificabili."]} />
        {issues.length > 0 && (
          <div className="stack" style={{ gap: 4 }}>
            <span className="hint bad">Prima di confermare correggi:</span>
            <ul className="cr-issues small">{issues.map((i) => (
              <li key={i.step}><button type="button" className="cr-linkbtn" onClick={() => goStep(i.step)}>{i.text}</button></li>
            ))}</ul>
          </div>
        )}
        {submitErr && <div className="sysmsg bad" role="alert"><span className="tag">[SISTEMA]</span><span>{submitErr}</span></div>}
        {foot}
      </Win>
    );
  }

  return (
    <div className="stack anim-in" style={{ gap: 16 }}>
      <div className="stack" style={{ gap: 4 }}>
        <h1>Creazione guidata</h1>
        <p className="muted small">Il System registra un nuovo Immortale. Quattro passaggi, poi il tuo nome sarà inciso nei registri {mondo ? `di ${mondo}` : "del System"}.</p>
      </div>
      <ol className="cr-steps" aria-label="Passaggi della creazione">
        {STEPS.map((label, i) => {
          const k = i + 1;
          const cur = k === w.step;
          const done = !cur && k < 4 && valid(k);
          return (
            <li key={k}>
              <button type="button" className={`cr-step${done ? " done" : ""}`} aria-current={cur ? "step" : undefined}
                disabled={!cur && !canReach(k)} onClick={() => goStep(k)}>
                <span className="cr-n">{done ? "✓" : k}</span><span className="cr-sl">{label}</span>
              </button>
            </li>
          );
        })}
      </ol>
      {body}
    </div>
  );
}
