/* Pannello azione: abilità di chi agisce (per tipo), bersagli, anteprima del calcolo dal server e tiri
   (del server oppure inseriti dal tavolo). I numeri li calcola solo il backend (POST /scontri/{id}/anteprima). */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { romano } from "../../lib/vocabolari";
import { errorText } from "../../api/client";
import { isResourceCost } from "../../api/mech";
import { battleApi, resourceValue, type Battle, type BattlePreview, type CombatAbility, type Combatant } from "../../api/scontri";
import { durataCirca } from "../../lib/format";
import { gradoScelto, puoFrazionare } from "../../lib/lancio";
import { chiaveUso } from "../../lib/paradigma";
import { fermaPerRicarica } from "../../lib/ricariche";
import { ni } from "./CombatantCard";
import { ParadigmPicker } from "./ParadigmPicker";

const KIND_TABS: { key: string; label: string }[] = [
  { key: "incantesimo", label: "Incantesimi" }, { key: "miracolo", label: "Miracoli" },
  { key: "skill", label: "Skill" }, { key: "attacco", label: "Attacco" },
];

/** Le unità di una ricarica che non è in turni (D73): [singolare, plurale]. */
const UNITA_CD: Record<string, [string, string]> = {
  minuti: ["minuto", "minuti"], ore: ["ora", "ore"], giorni: ["giorno", "giorni"], settimana: ["settimana", "settimane"],
  mesi: ["mese", "mesi"], anni: ["anno", "anni"],
};

export function costText(a: CombatAbility): string {
  const parts = a.costi.map((k) => `${ni(k.valore)} ${k.risorsa === "stack" ? k.status : k.risorsa}${k.per === "turno" ? "/t" : ""}`);
  if (a.cd?.valore) parts.push(`CD ${a.cd.valore}${a.cd.unita === "turni" ? "" : ` ${UNITA_CD[a.cd.unita]?.[a.cd.valore === 1 ? 0 : 1] ?? a.cd.unita}`}`);
  return parts.join(" · ") || "gratis";
}

/** D679: i colpi d'arma in più di questo turno, o del prossimo; vuoto se non ce ne sono. */
export function colpiInPiu(c: Combatant): string {
  const ora = c.azioni?.attacco ?? 0;
  if (ora) return ` · +${ora} ${ora === 1 ? "colpo" : "colpi"} d'arma`;
  const poi = c.azioni?.attacco_prossimo ?? 0;
  return poi ? ` · prossimo turno +${poi} ${poi === 1 ? "colpo" : "colpi"} d'arma` : "";
}

/** Perché l'abilità non si può usare adesso (controllo indicativo: decide comunque il server). */
export function blocked(c: Combatant, a: CombatAbility, myTurn: boolean, forza: boolean): string | null {
  if (!c.vivo) return "inerme";
  if (a.timing === "reazione") return "solo come reazione";
  if (!myTurn && !forza) return "non è il tuo turno";
  const uso = chiaveUso(a);  // D86: la ricarica è dell'abilità, con qualunque istanza la si usi
  const cd = c.cooldown?.[uso];
  // D96: la ricarica ferma l'abilità solo quando gli usi sono finiti; finché ne restano si usa mentre scorre
  if (fermaPerRicarica(a, !!cd || !!c.ricarica_lunga?.[uso])) {
    return cd ? `in ricarica (${cd})` : `in ricarica (${durataCirca(c.ricarica_lunga?.[uso] ?? 0)} di tempo di gioco)`;
  }
  for (const k of a.costi) {
    if (k.per === "lancio" && isResourceCost(k.risorsa) && resourceValue(c, k.risorsa) < k.valore) return `${k.risorsa} insufficienti`;
  }
  if (!forza && a.azione !== "libera") {
    const slot = a.azione === "reazione" ? "reazione" : a.azione;
    // D679: un colpo d'arma può spendere un colpo in più al posto dell'azione principale
    const inPiu = slot === "principale" && a.tipo === "attacco" ? c.azioni?.attacco ?? 0 : 0;
    if ((c.azioni?.[slot as "principale"] ?? 0) + inPiu <= 0) return `azione ${slot} già usata`;
  }
  const stun = c.status.find((s) => s.mod?.salta_turno);
  if (stun) return stun.nome.toLowerCase();
  if ((a.tipo === "incantesimo" || a.tipo === "miracolo") && c.status.some((s) => s.mod?.silenzio)) return "silenziato";
  return null;
}

/** I combattenti che l'abilità può scegliere adesso come bersaglio (D224): l'elenco lo calcola il motore e arriva
 *  con l'abilità (`CombatAbility.bersagli`; per un improvvisato da `battleApi.targetsImp`). Qui non si ricalcola:
 *  la copia di quella regola nel client teneva solo chi è in piedi, e una cura non sceglieva l'alleato inerme che il
 *  motore rialza (D399, rilievo 1 del tavolo di gruppo del 16/12). */
export function targetPool(b: Battle, ids: readonly string[] | null | undefined): Combatant[] {
  return (ids ?? []).map((id) => b.state.combattenti[id]).filter((c): c is Combatant => !!c);
}

export function maxTargets(a: CombatAbility | null): number {
  const t = a?.bersaglio;
  if (!t || t.lato === "se" || t.lato === "oggetto" || t.forma === "tutti" || t.forma === "casuale") return 0;
  if (t.forma === "singolo") return 1;
  return Math.max(1, Number(t.n) || 1);
}

interface Props {
  battle: Battle;
  actor: Combatant;
  /** Selettore di chi agisce (solo Master): al posto del nome */
  picker?: ReactNode;
  myTurn: boolean;
  sel: string[];
  setSel: (ids: string[]) => void;
  busy: boolean;
  /** `abilita` = la chiave dell'abilità; `nodi` = il paradigma scelto (vuoto = predefinito); `grado` = il grado di
   *  lancio scelto da chi ha il frazionamento (D437), null = il proprio. */
  onAct: (abilita: string, bersagli: string[], tiri: Record<string, number>, forza: boolean, nodi: number[], grado: number | null) => void;
  onStop: (abilita: string) => void;
}

export function ActionPanel({ battle, actor, picker, myTurn, sel, setSel, busy, onAct, onStop }: Props) {
  const usable = actor.abilita.filter((a) => a.tipo !== "passiva");
  const passives = actor.abilita.filter((a) => a.tipo === "passiva");
  const tabs = KIND_TABS.filter((t) => usable.some((a) => a.tipo === t.key));
  const [kind, setKind] = useState(tabs[0]?.key ?? "attacco");
  const [abName, setAbName] = useState<string | null>(null);
  const [nodi, setNodi] = useState<number[]>([]);
  const [gradoTxt, setGradoTxt] = useState("");
  const [forza, setForza] = useState(false);
  const [scelta, setMode] = useState<"server" | "tavolo">("server");
  // regola «Dadi del tavolo»: un giocatore dà i propri tiri solo se il Master lo permette
  const aMano = battle.tiri_a_mano ?? battle.master;
  const mode = aMano ? scelta : "server";
  const [vals, setVals] = useState<Record<string, string>>({});
  const [pv, setPv] = useState<BattlePreview | null>(null);
  const [pvErr, setPvErr] = useState<string | null>(null);

  const ab = usable.find((a) => a.id === abName) ?? null;
  const pool = useMemo(() => targetPool(battle, ab?.bersagli), [battle, ab]);
  const maxT = maxTargets(ab);
  const why = ab ? blocked(actor, ab, myTurn, forza) : null;
  const validSel = sel.filter((id) => pool.some((p) => p.id === id)).slice(0, maxT || 20);
  const grado = gradoScelto(actor, ab, gradoTxt);

  useEffect(() => { setAbName(null); setVals({}); setPv(null); }, [actor.id]);
  useEffect(() => { if (!tabs.some((t) => t.key === kind) && tabs[0]) setKind(tabs[0].key); }, [tabs, kind]);

  // Anteprima dal server (debounce), a ogni cambio di abilità, bersagli o stato dello scontro
  const key = `${battle.id}:${battle.version}:${actor.id}:${abName}:${validSel.join(",")}:${nodi.join(",")}:${grado ?? ""}`;
  useEffect(() => {
    if (!ab) { setPv(null); setPvErr(null); return; }
    let alive = true;
    const t = window.setTimeout(() => {
      battleApi.preview(battle.id, actor.id, ab.id, validSel, nodi, grado)
        .then((p) => { if (alive) { setPv(p); setPvErr(null); } })
        .catch((e) => { if (alive) { setPv(null); setPvErr(errorText(e)); } });
    }, 250);
    return () => { alive = false; window.clearTimeout(t); };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  function pick(a: CombatAbility) {
    setAbName(a.id);
    setNodi([]);
    setGradoTxt("");
    setVals({});
    const p = targetPool(battle, a.bersagli);
    const m = maxTargets(a);
    const keep = sel.filter((id) => p.some((x) => x.id === id)).slice(0, m || 20);
    if (!keep.length && p.length === 1) setSel([p[0].id]);
    else setSel(keep);
  }

  function submit() {
    if (!ab) return;
    const tiri: Record<string, number> = {};
    if (mode === "tavolo") for (const [k, v] of Object.entries(vals)) if (v.trim() !== "" && Number.isFinite(Number(v))) tiri[k] = Number(v);
    onAct(ab.id, validSel, tiri, forza, nodi, grado);
  }

  const names = (id: string) => battle.state.combattenti[id]?.nome ?? id;
  const list = usable.filter((a) => a.tipo === kind);

  return (
    <div className="cb-act">
      <div className="cb-act-h">
        <div className="stack" style={{ gap: 0 }}>
          <span className="label">{myTurn ? "Tocca a" : "Agisce fuori turno"}</span>
          {picker ?? <b className="cb-act-name">{actor.nome}</b>}
        </div>
        <span className="spacer" />
        <span className="chip muted xs" title="Azioni rimaste in questo turno">
          Azione {actor.azioni?.principale ?? 0} · Bonus {actor.azioni?.bonus ?? 0} · Reazione {actor.azioni?.reazione ?? 0}{colpiInPiu(actor)}
        </span>
        {battle.master && (
          <label className="cb-force small" title="Il Master ignora turno, azioni e timing">
            <input type="checkbox" checked={forza} onChange={(e) => setForza(e.target.checked)} /> Forza
          </label>
        )}
      </div>

      <div className="seg cb-tabs-k" role="tablist" aria-label="Tipo di abilità">
        {tabs.map((t) => (
          <button key={t.key} type="button" role="tab" aria-selected={kind === t.key} aria-pressed={kind === t.key}
            onClick={() => setKind(t.key)}>{t.label} <small>{usable.filter((a) => a.tipo === t.key).length}</small></button>
        ))}
      </div>

      <div className="cb-abs" role="list">
        {list.map((a) => {
          const no = blocked(actor, a, myTurn, forza);
          return (
            <button key={a.id} type="button" role="listitem" className={`cb-ab${abName === a.id ? " on" : ""}${no ? " off" : ""}`}
              onClick={() => pick(a)} title={[a.descrizione, no ? `Ora non disponibile: ${no}` : ""].filter(Boolean).join("\n")}>
              <span className="cb-ab-t"><b>{a.nome}</b>{a.grado && !a.base ? <span className="muted"> {romano(Math.min(10, a.grado))}</span> : null}</span>
              <span className="xs muted">{[a.etichette.slice(0, 2).join(" · "), a.durata !== "istantaneo" ? a.durata : "", costText(a)].filter(Boolean).join(" · ")}</span>
              {no && <span className="xs cb-ab-no">{no}</span>}
            </button>
          );
        })}
        {!list.length && <p className="small muted">Nessuna abilità di questo tipo.</p>}
      </div>
      {passives.length > 0 && (
        <p className="xs muted" title={passives.map((p) => `${p.nome}: ${p.descrizione || "passiva"}`).join("\n")}>
          Passive attive: {passives.map((p) => p.nome).join(", ")}
        </p>
      )}

      {actor.mantenuti.length > 0 && (
        <div className="cb-maint">
          {actor.mantenuti.map((m) => (
            <div key={m.abilita} className="cb-maint-r">
              <span className="small">↻ <b>{m.nome ?? m.abilita}</b> <span className="muted">da {m.turni} turni</span></span>
              <button type="button" className="btn ghost" disabled={busy} onClick={() => onStop(m.abilita)}>Interrompi</button>
            </div>
          ))}
        </div>
      )}

      {ab && (
        <div className="cb-pv">
          <div className="cb-pv-row">
            <span className="label">Bersaglio</span>
            {ab.bersaglio?.lato === "se" ? <span className="small">{actor.nome} (sé)</span>
              : maxT === 0 ? <span className="small">{ab.bersaglio?.forma === "tutti" ? "tutti" : "casuali"}</span>
                : (
                  <div className="cb-tg">
                    {pool.map((p) => {
                      const on = validSel.includes(p.id);
                      return (
                        <button key={p.id} type="button" className={`chip cb-tg-b${on ? " on" : ""}`} aria-pressed={on}
                          onClick={() => setSel(on ? validSel.filter((x) => x !== p.id) : maxT === 1 ? [p.id] : [...validSel, p.id].slice(0, maxT))}>
                          {p.nome}
                        </button>
                      );
                    })}
                    {maxT > 1 && <span className="xs muted">fino a {maxT}</span>}
                  </div>
                )}
          </div>
          <ParadigmPicker alberi={ab.paradigma} scelti={nodi} onChange={setNodi} livello={ab.livello_lancio} />
          {puoFrazionare(actor, ab) && (
            <label className="cb-pv-row" title="Frazionamento (D437): lancia a un grado più basso del tuo; vuoto = il tuo grado pieno">
              <span className="label">Grado di lancio</span>
              <input className="input num" type="number" inputMode="numeric" min={1} placeholder="il tuo" value={gradoTxt}
                aria-label="Grado di lancio" onChange={(e) => setGradoTxt(e.target.value)} />
            </label>
          )}
          {pvErr && <p className="hint bad" role="alert">{pvErr}</p>}
          {pv && (
            <>
              {Object.entries(pv.stima).map(([cid, s]) => (
                <div key={cid} className="cb-pv-row">
                  <span className="small">{names(cid)}</span>
                  <span className="mono small">
                    {Object.entries(s).map(([k, [lo, hi]]) => (
                      <span key={k} className={`cb-pv-v ${k}`}>{k} {lo === hi ? ni(lo) : `${ni(lo)}–${ni(hi)}`}</span>
                    ))}
                  </span>
                </div>
              ))}
              {!Object.keys(pv.stima).length && <p className="xs muted">Nessun numero da stimare: effetti di status o di controllo.</p>}
              {pv.passi.length > 0 && (
                <details className="cb-steps">
                  <summary className="xs">Passaggi del calcolo</summary>
                  <ul className="xs mono">{pv.passi.slice(0, 30).map((p, i) => <li key={i}>{p}</li>)}</ul>
                </details>
              )}
              {pv.reazioni.length > 0 && (
                <p className="xs warn">Possibile reazione: {pv.reazioni.map((r) => `${r.nome} (${r.nome_abilita ?? r.abilita})`).join(", ")}</p>
              )}
            </>
          )}
          {aMano && (
            <div className="seg cb-mode" role="group" aria-label="Chi tira i dadi">
              <button type="button" aria-pressed={mode === "server"} onClick={() => setMode("server")}>Tira il server</button>
              <button type="button" aria-pressed={mode === "tavolo"} onClick={() => setMode("tavolo")}>Dadi del tavolo</button>
            </div>
          )}
          {mode === "tavolo" && pv && (
            <div className="cb-rolls">
              {pv.richieste.filter((r) => !r.key.startsWith("ini:")).map((r) => (
                <label key={r.key} className="cb-roll">
                  <span className="xs">{r.label}{r.tipo === "d100" ? <span className="muted"> · d100{r.soglia != null ? ` ≤ ${r.soglia}` : ""}</span>
                    : <span className="muted"> · {ni(r.min)}–{ni(r.max)}</span>}</span>
                  <input className="input num" type="number" inputMode="numeric" min={r.tipo === "d100" ? 1 : r.min} max={r.tipo === "d100" ? 100 : r.max}
                    placeholder="server" value={vals[r.key] ?? ""} onChange={(e) => setVals((v) => ({ ...v, [r.key]: e.target.value }))} />
                </label>
              ))}
              <p className="xs muted">I tiri lasciati vuoti li fa il server.</p>
            </div>
          )}
          {why && <p className="hint warn">{why}{battle.master && !forza ? " — puoi forzare." : ""}</p>}
          <button type="button" className="btn primary cb-go" disabled={busy || !!why || (maxT > 0 && !validSel.length && pool.length > 1)}
            onClick={submit}>
            {mode === "server" ? "Tira e risolvi" : "Risolvi con questi tiri"}
          </button>
        </div>
      )}
      {!ab && <p className="small muted">Scegli un'abilità: vedrai l'anteprima del calcolo prima di confermare.</p>}
    </div>
  );
}
