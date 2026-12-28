/* Scontro in stile JRPG a turni (variante B1, vista laterale).
   In alto l'ordine dei turni; al centro il campo: nemici a sinistra, gruppo a destra (si clicca per mirare o per
   guardare un combattente); in basso tre finestre: stato del gruppo, comandi, sottomenu delle abilità.
   Una riga di conferma riassume l'azione con l'anteprima del server (danno o cura, probabilità di colpire).
   I numeri li calcola solo il backend (POST /scontri/{id}/anteprima). */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { errorText } from "../../api/client";
import type { Definizione } from "../../api/improvvisati";
import { pgDelRif } from "../../api/improvvisati";
import { battleApi, vitaPct, vitaTesto, type Battle, type BattlePreview, type CombatAbility, type Combatant } from "../../api/scontri";
import { blocked, colpiInPiu, costText, maxTargets, targetPool } from "./ActionPanel";
import { ComponiImprovvisato } from "./ComponiImprovvisato";
import { ParadigmPicker } from "./ParadigmPicker";
import { StudioBox } from "../StudioBox";
import type { ApreCorpo } from "../../api/studio";
import { gradoScelto, puoFrazionare } from "../../lib/lancio";
import { nRes } from "../../lib/format";
import { chiaveUso } from "../../lib/paradigma";
import { copieDaScegliere, nomeCopia } from "../../lib/gesto";
import { quantiUsi, testoUsi, usiInRicarica } from "../../lib/ricariche";
import { durataChip, ni, shieldOf, statusTip } from "./CombatantCard";
import "../../styles/battle-b1.css";

type Cmd = "attacca" | "magia" | "abilita" | "oggetti" | "mantieni" | "pet" | "studia" | "improvvisa";
const CMD_LABEL: Record<Cmd, string> = { attacca: "Attacca", magia: "Magia", abilita: "Abilità", oggetti: "Oggetti", mantieni: "Mantenuti", pet: "Pet", studia: "Studia", improvvisa: "Improvvisa" };
// D506: l'uso di un oggetto sta solo sotto «Oggetti» (costa l'azione e la copia, non il Mana)
const ofCmd = (a: CombatAbility, c: Cmd) =>
  c === "oggetti" ? !!a.oggetto
    : a.oggetto ? false
      : c === "attacca" ? a.base || a.tipo === "attacco"
        : c === "magia" ? a.tipo === "incantesimo" || a.tipo === "miracolo"
          : c === "abilita" ? a.tipo === "skill" : false;
const pct = (a: number, b: number) => (b > 0 ? Math.max(0, Math.min(100, (a / b) * 100)) : 0);
const initials = (s: string) => s.split(/\s+/).map((w) => w[0] ?? "").join("").slice(0, 2).toUpperCase();

interface Props {
  battle: Battle;
  busy: boolean;
  /** Chi agisce: chi ha il turno (o un altro scelto dal Master) */
  actor: Combatant | null;
  sel: string[];
  setSel: (ids: string[]) => void;
  /** `abilita` = la chiave dell'abilità; `nodi` = il paradigma scelto (vuoto = predefinito); `grado` = il grado di
   *  lancio scelto da chi ha il frazionamento (D437), null = il proprio. `stordire` (D506): il colpo che porterebbe a
   *  0 lascia il bersaglio a 0, privo di sensi. */
  onAct: (abilita: string, bersagli: string[], tiri: Record<string, number>, forza: boolean, nodi: number[], grado: number | null,
          stordire: boolean, oggetto: number | null) => Promise<unknown>;
  onStop: (abilita: string) => void;
  /** D401: lancia un incantesimo dato al momento (lo applica il Master). */
  onImprovvisa: (d: Definizione, bersagli: string[], tiri: Record<string, number>, forza: boolean) => Promise<unknown>;
  /** D543: il giocatore chiede al Master di lanciare l'improvvisato (una richiesta) */
  onChiediImp: (d: Definizione, bersagli: string[]) => Promise<unknown>;
  onEndTurn: () => void;
  /** D375: chiama in campo (`esemplareId`) o ritira (`cid`) un pet di chi agisce */
  onPet: (chiama: boolean, esemplareId: number, cid: string | null, oltre: boolean) => void;
  /** D719: apre un oggetto per studiarlo; null = chiude quello aperto */
  onStudio: (corpo: ApreCorpo | null) => void;
  canEnd: boolean;
  /** Un combattente toccato fuori dalla mira: la pagina ne mostra la scheda nel pannello laterale (scelta 5833) */
  onFocus: (id: string) => void;
  /** Il combattente di cui il pannello mostra la scheda, per segnarlo sul campo */
  focus: string | null;
  /** Le reazioni da decidere: prendono il posto del sottomenu, i comandi restano dove sono (scelta 5833) */
  reazioni?: ReactNode;
  /** La riga «Ultimo» in fondo alla conferma: l'ultimo esito o avviso */
  ultimo?: ReactNode;
}

export function BattleB1({ battle, busy, actor, sel, setSel, onAct, onStop, onImprovvisa, onChiediImp, onEndTurn, onPet, onStudio, canEnd, onFocus, focus, reazioni, ultimo }: Props) {
  const st = battle.state;
  const curId = st.ordine[st.turno];
  const [cmd, setCmd] = useState<Cmd | null>(null);
  const [abName, setAbName] = useState<string | null>(null);
  const [nodi, setNodi] = useState<number[]>([]);
  const [gradoTxt, setGradoTxt] = useState("");
  // Scelta 5833: chi si tocca mentre si mira e non è un bersaglio valido non apre la sua scheda; la conferma dice perché
  const [fuori, setFuori] = useState<{ per: string; testo: string } | null>(null);
  const [table, setTable] = useState(false);
  const [vals, setVals] = useState<Record<string, string>>({});
  const [stordire, setStordire] = useState(false);
  const [copia, setCopia] = useState("");  // D714: su quale oggetto
  // D503: l'anteprima e il suo errore valgono per la scelta da cui sono nati (`per`): quelli di un'altra abilità
  // o di altri bersagli non si mostrano mai (l'overcast di Silenzio sotto la daga, «Scegli un bersaglio valido»
  // con il bersaglio già scelto)
  const [pvTag, setPvTag] = useState<{ per: string; pv: BattlePreview | null; err: string | null }>({ per: "", pv: null, err: null });
  const [imp, setImp] = useState<Definizione | null>(null);

  const myTurn = !!actor && actor.id === curId;
  const forza = battle.master && !!actor && !myTurn;
  const usable = actor ? actor.abilita.filter((a) => a.tipo !== "passiva") : [];
  const ab = usable.find((a) => a.id === abName) ?? null;
  const pgImp = pgDelRif(actor?.rif);
  // D401: i bersagli dell'improvvisato li dice il primo effetto della sua meccanica
  const abImp = useMemo(() => (cmd === "improvvisa" && imp ? ({ bersaglio: imp.mech.effetti[0]?.bersaglio } as unknown as CombatAbility) : null), [cmd, imp]);
  const abT = ab ?? abImp;
  // D224: chi si può scegliere lo dice il motore; per l'improvvisato lo si chiede al server a ogni cambio
  const [impPool, setImpPool] = useState<{ per: string; ids: string[]; lontani: string[] }>({ per: "", ids: [], lontani: [] });
  const impPer = abImp && actor ? `${battle.version}:${actor.id}:${JSON.stringify(imp)}` : "";
  useEffect(() => {
    if (!impPer || !actor || !imp) return;
    let alive = true;
    battleApi.targetsImp(battle.id, actor.id, imp)
      .then((r) => { if (alive) setImpPool({ per: impPer, ids: r.bersagli, lontani: r.fuori_portata }); })
      .catch(() => { if (alive) setImpPool({ per: impPer, ids: [], lontani: [] }); });  // l'errore lo dice l'anteprima
    return () => { alive = false; };
  }, [impPer]); // eslint-disable-line react-hooks/exhaustive-deps
  const pool = useMemo(() => (!actor ? [] : ab ? targetPool(battle, ab.bersagli) : abImp && impPool.per === impPer ? targetPool(battle, impPool.ids) : []),
    [battle, actor, ab, abImp, impPool, impPer]);
  // D725: chi è fuori portata lo dice il motore; si sceglie lo stesso, giudica il Master
  const lontani = (ab ? ab.fuori_portata : abImp && impPool.per === impPer ? impPool.lontani : null) ?? [];
  const maxT = maxTargets(abT);
  const chosen = sel.filter((id) => pool.some((p) => p.id === id)).slice(0, maxT || 20);
  const oggetti = actor && ab?.su_oggetto ? copieDaScegliere(battle.oggetti?.[actor.id] ?? [], ab.id) : null;
  const oggetto = oggetti?.some((o) => String(o.id) === copia) ? Number(copia) : null;
  const why = actor && ab ? blocked(actor, ab, myTurn, forza) : null;
  const grado = actor ? gradoScelto(actor, ab, gradoTxt) : null;

  // Nuovo turno o nuovo attore: si riparte dal menu dei comandi
  useEffect(() => { setCmd(null); setAbName(null); setNodi([]); setGradoTxt(""); setVals({}); setPvTag({ per: "", pv: null, err: null }); setTable(false); setImp(null); setStordire(false); }, [actor?.id, st.round, st.turno]);

  // Anteprima dal server a ogni cambio di abilità, bersagli o stato
  const scelta = `${actor?.id}:${abName}:${chosen.join(",")}:${nodi.join(",")}:${grado ?? ""}:${stordire ? "s" : ""}:${oggetto ?? ""}:${abImp ? JSON.stringify(imp) : ""}`;
  const key = `${battle.version}:${scelta}`;
  const pv = pvTag.per === scelta ? pvTag.pv : null;
  const pvErr = pvTag.per === scelta ? pvTag.err : null;
  useEffect(() => {
    if (!actor || (!ab && !abImp) || (oggetti && oggetto == null)) { setPvTag({ per: "", pv: null, err: null }); return; }
    let alive = true;
    const per = scelta;
    const t = window.setTimeout(() => {
      (ab ? battleApi.preview(battle.id, actor.id, ab.id, chosen, nodi, grado, stordire, oggetto) : battleApi.previewImp(battle.id, actor.id, imp!, chosen))
        .then((p) => { if (alive) setPvTag({ per, pv: p, err: null }); })
        .catch((e) => { if (alive) setPvTag({ per, pv: null, err: errorText(e) }); });
    }, 200);
    return () => { alive = false; window.clearTimeout(t); };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  function chooseCmd(c: Cmd) {
    setCmd(c);
    setAbName(null);
    setImp(null);
    setSel([]);
    const list = usable.filter((a) => ofCmd(a, c));
    if (c === "attacca" && list.length === 1) pickAb(list[0]);
  }
  function pickAb(a: CombatAbility) {
    if (!actor) return;
    setAbName(a.id);
    setNodi([]);
    setGradoTxt("");
    setVals({});
    setCopia("");
    const p = targetPool(battle, a.bersagli);
    const keep = sel.filter((id) => p.some((x) => x.id === id)).slice(0, maxTargets(a) || 20);
    setSel(!keep.length && p.length === 1 ? [p[0].id] : keep);
  }
  function clickToken(c: Combatant) {
    if (abT && pool.some((p) => p.id === c.id)) {
      setFuori(null);
      const on = chosen.includes(c.id);
      setSel(on ? chosen.filter((x) => x !== c.id) : maxT === 1 ? [c.id] : [...chosen, c.id].slice(0, maxT));
      return;
    }
    if (abT && maxT > 0) {
      const nome = ab?.nome ?? imp?.nome ?? "questa azione";
      setFuori({ per: scelta, testo: c.vivo ? `${c.nome} non è un bersaglio di ${nome}.` : `${c.nome} è inerme: ${nome} non lo prende come bersaglio.` });
      return;
    }
    onFocus(c.id);
  }
  async function confirm() {
    if (!ab && !abImp) return;
    const tiri: Record<string, number> = {};
    if (table) for (const [k, v] of Object.entries(vals)) if (v.trim() !== "" && Number.isFinite(Number(v))) tiri[k] = Number(v);
    if (ab) await onAct(ab.id, chosen, tiri, forza, nodi, grado, stordire, oggetto);
    else if (imp && battle.master) await onImprovvisa(imp, chosen, tiri, forza);
    else if (imp) await onChiediImp(imp, chosen);  // D543: il giocatore lo chiede al Master
    setImp(null);
    setCmd(null);
    setAbName(null);
    setStordire(false);
  }

  // chi è uscito dallo scontro non è più in campo (D503, N41): il suo gettone si toglie; un pet ritirato si richiama
  // dal comando «Pet» (D375)
  const inCampo = Object.values(st.combattenti).filter((c) => !c.uscito);
  const foes = inCampo.filter((c) => c.lato === "nemici");
  const party = inCampo.filter((c) => c.lato === "alleati");
  const targeting = !!abT && maxT > 0;
  const token = (c: Combatant) => {
    const can = targeting && pool.some((p) => p.id === c.id);
    const on = chosen.includes(c.id);
    const lontano = can && lontani.includes(c.id);
    const cls = ["b1-tok", c.lato === "nemici" ? "foe" : "ally", c.id === curId ? "cur" : "", on ? "sel" : "",
      targeting && !can ? "dim" : "", can && !on ? "can" : "", c.vivo ? "" : "down", focus === c.id ? "focus" : ""].filter(Boolean).join(" ");
    return (
      <button key={c.id} type="button" className={cls} onClick={() => clickToken(c)} aria-pressed={on || focus === c.id}
        title={`${c.nome} · ${vitaTesto(c, nRes)} · ${c.posizione}${lontano ? " (fuori portata)" : ""}${c.status.length ? `\n${c.status.map((x) => statusTip(x).split("\n").join(" · ")).join("\n")}` : ""}`}>
        {c.id === curId && <span className="b1-arrow" aria-hidden="true">▶</span>}
        <span className="b1-sp">{initials(c.nome)}</span>
        <span className="b1-tn">{c.nome}</span>
        <span className="b1-hp"><i style={{ width: `${vitaPct(c)}%` }} /></span>
        {/* Scelta 5833: il segno ha sempre il suo posto, vuoto o pieno, così il gettone non si allunga */}
        {/* rilievo 6 del 16/12: gli status si vedono anche sul campo, non solo nella scheda (il dettaglio nel title) */}
        <span className={`b1-mark${!on && !c.vivo ? " down" : !on && c.status.length && !lontano ? " st" : ""}`}>
          {on ? "bersaglio" : !c.vivo ? "inerme" : lontano ? "fuori portata" : c.status.length ? `✦ ${c.status.length} status` : ""}</span>
      </button>
    );
  };

  const list = cmd ? usable.filter((a) => ofCmd(a, cmd)) : [];
  const cmds: Cmd[] = ["attacca", "magia", "abilita", "oggetti"];
  if (actor?.mantenuti.length) cmds.push("mantieni");
  const pets = actor ? battle.pet?.[actor.id] : undefined;
  if (pets) cmds.push("pet");
  const studio = actor ? battle.studio[actor.id] : undefined;
  if (studio && (studio.aperto || studio.copie.length || battle.master)) cmds.push("studia");
  if (pgImp != null) cmds.push("improvvisa");
  const bonus = (actor?.azioni.bonus ?? 0) > 0;
  // D506: la probabilità di colpire, per bersaglio, sempre accanto al danno
  const colpire = pv?.colpire ? Object.entries(pv.colpire) : [];
  const hit = colpire.length > 1 ? null : colpire.length === 1 ? colpire[0][1] : pv?.richieste.find((r) => r.key.startsWith("colpo:"))?.soglia;
  const hitMolti = colpire.length > 1 ? colpire.map(([cid, p]) => `${st.combattenti[cid]?.nome ?? cid} ${p}%`).join(", ") : "";
  // D555: e quella del critico, accanto
  const critici = pv?.critico ? Object.entries(pv.critico) : [];
  const crit = critici.length === 1 ? critici[0][1] : null;
  const critMolti = critici.length > 1 ? critici.map(([cid, p]) => `${st.combattenti[cid]?.nome ?? cid} ${p}%`).join(", ") : "";
  const est = pv ? Object.entries(pv.stima).map(([cid, s]) => {
    const parts = Object.entries(s).map(([k, [lo, hi]]) => `${lo === hi ? ni(lo) : `${ni(lo)}–${ni(hi)}`} ${k}`);
    return `${st.combattenti[cid]?.nome ?? cid}: ${parts.join(", ")}`;
  }) : [];
  const fuoriTesto = fuori && fuori.per === scelta ? fuori.testo : null;
  const scelteLontane = (maxT > 0 ? chosen.filter((id) => lontani.includes(id)) : abT ? lontani : [])
    .map((id) => `${st.combattenti[id]?.nome ?? id} (${st.combattenti[id]?.posizione ?? "?"})`);
  const improvvisando = cmd === "improvvisa" && !!actor && pgImp != null;
  const cur = st.combattenti[curId];
  // D543: la richiesta di improvvisato di chi agisce, se aspetta il Master
  const attesa = actor ? (battle.improvvisati ?? []).find((x) => x.combattente_id === actor.id) : undefined;

  return (
    <div className="b1">
      {/* Scelta 5833: il campo ha un'altezza fissa; se i combattenti non ci stanno, scorre il loro lato */}
      <div className="b1-stage" aria-label="Campo di battaglia">
        <div className="b1-side foes scroll-y" aria-label="Nemici">{foes.map(token)}{!foes.length && <p className="xs muted">Nessun nemico in campo.</p>}</div>
        <div className="b1-side party scroll-y" aria-label="Gruppo">{party.map(token)}</div>
      </div>

      <div className="b1-wins">
        <div className="b1-win b1-status scroll-y" aria-label="Stato del gruppo">
          {party.map((c) => (
            <div key={c.id} className={`b1-srow${c.id === actor?.id ? " me" : ""}${c.vivo ? "" : " down"}`}>
              <b>{c.nome}</b>
              <span className="b1-sb" title={`${vitaTesto(c, nRes)}${shieldOf(c) ? ` + scudo ${nRes(shieldOf(c))}` : ""}`}>
                <small>{c.hp != null ? `HP ${nRes(c.hp)}` : c.stato_vita ?? "HP ?"}</small><i className="hp"><em style={{ width: `${vitaPct(c)}%` }} /></i>
              </span>
              {c.mp != null && c.mp_max != null && (
                <span className="b1-sb" title={`MP ${nRes(c.mp)}/${ni(c.mp_max)}${c.sp != null && c.sp_max != null ? ` · SP ${nRes(c.sp)}/${ni(c.sp_max)}` : ""}`}>
                  <small>MP {nRes(c.mp)}</small><i className="mp"><em style={{ width: `${pct(c.mp, c.mp_max)}%` }} /></i>
                </span>
              )}
              {/* rilievo 6 del 16/12: status e scudo nella riga del compagno, con la durata; il dettaglio nel title */}
              {(c.status.length > 0 || shieldOf(c) > 0) && (
                <span className="b1-schips">
                  {shieldOf(c) > 0 && <span className="chip good" title={`Scudo: assorbe ${nRes(shieldOf(c))}`}>⛨ {nRes(shieldOf(c))}</span>}
                  {c.status.filter((x) => !x.mod?.scudo).map((x) => (
                    <span key={x.istanza ?? x.nome} className={`chip${x.polarita === "cattivo" ? " bad" : x.polarita === "buono" ? " good" : ""}`}
                      title={statusTip(x)}>{x.nome} · {durataChip(x)}</span>
                  ))}
                </span>
              )}
            </div>
          ))}
        </div>

        <div className="b1-win b1-cmd" role="menu" aria-label="Comandi">
          {actor ? (
            <>
              <span className="b1-who">{myTurn ? actor.nome : `${actor.nome} (fuori turno)`}{myTurn && colpiInPiu(actor) && (
                <small className="muted" title="Vengono dagli «Attacchi per turno» della scheda: la parte che avanza si somma al turno dopo">{colpiInPiu(actor)}</small>)}</span>
              <div className="b1-cmd-list scroll-y">
                {cmds.map((c) => {
                  const n = c === "mantieni" ? actor.mantenuti.length : c === "pet" ? pets?.pet.length ?? 0 : c === "improvvisa" || c === "studia" ? 1 : usable.filter((a) => ofCmd(a, c)).length;
                  return (
                    <button key={c} type="button" role="menuitem" className={`b1-ci${cmd === c ? " on" : ""}`} disabled={!n || !!reazioni}
                      title={!n ? `${actor.nome} non ha nulla da usare con «${CMD_LABEL[c]}».` : undefined}
                      onClick={() => chooseCmd(c)}>{cmd === c ? "▶ " : ""}{CMD_LABEL[c]}</button>
                  );
                })}
              </div>
              {/* Scelta 5833: «Passa» sta sempre in fondo alla finestra dei comandi, che ha un'altezza fissa */}
              <button type="button" role="menuitem" className="b1-ci b1-passa" disabled={busy || !canEnd} onClick={onEndTurn}
                title="Chiude il turno: rigenerazione, status e ricariche">Passa</button>
            </>
          ) : <span className="xs muted">Non è il turno di uno dei tuoi personaggi.</span>}
        </div>

        {reazioni ? (
          <div className="b1-win b1-sub b1-reazioni scroll-y" aria-label="Reazioni da decidere">{reazioni}</div>
        ) : (
        <div className="b1-win b1-sub scroll-y" aria-label="Sottomenu">
          {!cmd && <span className="xs muted">{actor ? "Scegli un comando." : ""}</span>}
          {cmd === "mantieni" && actor?.mantenuti.map((m) => (
            <div key={m.abilita} className="b1-si row-between">
              <span>↻ {m.nome ?? m.abilita} <small className="muted">{m.turni}t</small></span>
              <button type="button" className="btn ghost" disabled={busy} onClick={() => onStop(m.abilita)}>Interrompi</button>
            </div>
          ))}
          {cmd === "pet" && pets && (
            <>
              <span className="xs muted" title="Chiamare o ritirare un pet costa l'azione bonus; entra dopo di lui e agisce dal suo turno">
                In campo {pets.in_campo}/{pets.limite} · azione bonus{bonus ? "" : " già usata"}
              </span>
              {pets.pet.map((p) => {
                const pieno = !p.in_campo && pets.in_campo >= pets.limite;
                const no = !p.viva && !p.in_campo ? "È morto: lo riporta in vita il Master."
                  : !battle.master && !myTurn ? "Solo nel turno del padrone."
                    : !battle.master && !bonus ? "L'azione bonus è già usata in questo turno."
                      : !battle.master && pieno ? `Già ${pets.in_campo} pet in campo su ${pets.limite}.` : null;
                return (
                  <div key={p.id} className="b1-si row-between" title={no ?? undefined}>
                    <span>{p.nome} <small className="muted">Lv {p.livello}{!p.viva ? " · morto" : p.in_campo ? " · in campo" : ""}</small></span>
                    <button type="button" className="btn ghost" disabled={busy || !!no}
                      title={battle.master && pieno ? "Oltre il limite di pet in campo (il Master può)" : undefined}
                      onClick={() => onPet(!p.in_campo, p.id, p.cid, battle.master && pieno)}>{p.in_campo ? "Ritira" : "Chiama"}</button>
                  </div>
                );
              })}
            </>
          )}
          {cmd === "studia" && studio && actor && (
            <>
              <span className="xs muted" title="Finché resta aperto vale, turno per turno, ciò che l'oggetto fa a chi lo studia">Aprire costa l'azione, chiudere è gratis.</span>
              <StudioBox key={actor.id} s={studio} master={battle.master} busy={busy} onApri={onStudio} onChiudi={() => onStudio(null)}
                no={battle.master ? undefined : !myTurn ? { apri: "Solo nel suo turno.", chiudi: "Solo nel suo turno." }
                  : { apri: (actor.azioni.principale ?? 0) > 0 ? null : "L'azione è già usata in questo turno." }} />
            </>
          )}
          {cmd === "improvvisa" && (
            <>
              <span className="xs muted">Un incantesimo dato al momento: sfere, meccanica e livello richiesto. Nessuna abilità nasce; il livello lo conferma il Master, che lo applica.</span>
              {attesa && !battle.master && <span className="xs" style={{ color: "var(--gold)" }} role="status">In attesa del Master: «{attesa.nome}». Chiederne un altro sostituisce questa richiesta.</span>}
            </>
          )}
          {cmd && cmd !== "mantieni" && cmd !== "pet" && cmd !== "studia" && cmd !== "improvvisa" && list.map((a) => {
            const no = actor ? blocked(actor, a, myTurn, forza) : null;
            const cd = actor?.cooldown?.[chiaveUso(a)];
            const scorre = !!cd || !!actor?.ricarica_lunga?.[chiaveUso(a)];
            const restano = usiInRicarica(a, scorre);  // D96: la ricarica scorre, ma restano usi
            return (
              <button key={a.id} type="button" className={`b1-si${abName === a.id ? " on" : ""}${no ? " off" : ""}`}
                onClick={() => pickAb(a)} title={[a.descrizione, testoUsi(a, scorre), no ? `Ora non disponibile: ${no}` : ""].filter(Boolean).join("\n")}>
                <span>{abName === a.id ? "▶ " : ""}{a.nome}</span>
                {/* rilievo 7 del 16/12: il motivo di un'abilità che ora non si usa si legge accanto, non solo nel title */}
                <small className={no ? "warn" : "muted"}>{no ? no : cd ? `⏳${cd}${restano ? ` · ${quantiUsi(restano)}` : ""}` : restano ? `⏳ · ${quantiUsi(restano)}` : costText(a).replace("gratis", "")}</small>
              </button>
            );
          })}
        </div>
        )}
      </div>

      {/* Scelta 5833: la conferma c'è sempre, alta uguale; i pulsanti stanno in una colonna fissa a destra e ciò
          che arriva dopo (anteprima, errori, come è calcolato) scorre a sinistra senza spostarli */}
      <div className={`b1-win b1-confirm${improvvisando ? " imp" : ""}`}>
        <div className="b1-confirm-body scroll-y">
          {/* in cima, così si vede senza scorrere */}
          {fuoriTesto && <p className="hint warn" role="status">{fuoriTesto}</p>}
          {scelteLontane.length > 0 && actor && (
            <p className="hint warn" role="status">Fuori portata: {scelteLontane.join(", ")}. Un colpo in mischia vale fra due che sono in «Mischia» ({actor.nome}: {actor.posizione}). Si può fare lo stesso: decide il Master.</p>
          )}
          {improvvisando && actor && pgImp != null && (
            <>
              <ComponiImprovvisato pgId={pgImp} onChange={setImp} />
              {imp && (
                <>
                  <div className="b1-line">
                    <span>
                      <b>{actor.nome}</b> → {abImp?.bersaglio?.lato === "se" ? "sé" : maxT === 0 ? "tutti" : chosen.length ? chosen.map((id) => st.combattenti[id]?.nome).join(", ") : <em className="muted">tocca un bersaglio sul campo</em>}
                      {" · "}{imp.nome}
                      {est.length > 0 && <> · <b>{est.join(" · ")}</b></>}
                    </span>
                  </div>
                  {pv?.paradigma && <p className={`hint${pv.paradigma.overcast ? " warn" : ""}`}>Grado {pv.paradigma.grado} · livello richiesto {pv.paradigma.livello_lancio}{pv.paradigma.overcast ? " · overcast: l'effetto si ferma al grado" : ""}</p>}
                  {pvErr && <p className="hint bad" role="alert">{pvErr}</p>}
                  {!battle.master && <p className="xs muted">Il livello richiesto lo giudica il Master: «Chiedi al Master» gli manda la richiesta.</p>}
                </>
              )}
            </>
          )}
          {ab && actor && (
            <>
              <div className="b1-line">
                <span>
                  <b>{actor.nome}</b> → {ab.bersaglio?.lato === "se" ? "sé" : oggetti ? (oggetti.find((o) => o.id === oggetto)?.nome ?? <em className="muted">scegli su quale oggetto</em>) : maxT === 0 ? (ab.bersaglio?.forma === "tutti" ? "tutti" : "a caso")
                    : chosen.length ? chosen.map((id) => st.combattenti[id]?.nome).join(", ") : <em className="muted">tocca un bersaglio sul campo</em>}
                  {" · "}{ab.nome}
                  {est.length > 0 && <> · <b>{est.join(" · ")}</b></>}
                  {hit != null && <> · {hit}% di colpire</>}
                  {hitMolti && <> · di colpire: {hitMolti}</>}
                  {crit != null && <> · {crit}% di critico</>}
                  {critMolti && <> · di critico: {critMolti}</>}
                </span>
              </div>
              {oggetti && (
                <label className="row small" style={{ gap: 6 }}>
                  <span className="label">Su quale oggetto</span>
                  <select className="input" value={copia} disabled={!oggetti.length} onChange={(e) => setCopia(e.target.value)}>
                    <option value="">{oggetti.length ? "Scegli…" : "Non ha niente con sé"}</option>
                    {oggetti.map((o) => <option key={o.id} value={o.id}>{nomeCopia(o)}</option>)}
                  </select>
                </label>
              )}
              <ParadigmPicker alberi={ab.paradigma} scelti={nodi} onChange={setNodi} livello={ab.livello_lancio} />
              {puoFrazionare(actor, ab) && (
                <label className="row small" style={{ gap: 6 }} title="Frazionamento (D437): lancia a un grado più basso del tuo; vuoto = il tuo grado pieno">
                  <span className="label">Grado di lancio</span>
                  <input className="input num" type="number" inputMode="numeric" min={1} placeholder="il tuo" value={gradoTxt}
                    aria-label="Grado di lancio" onChange={(e) => setGradoTxt(e.target.value)} />
                </label>
              )}
              {table && pv && (
                <div className="b1-rolls">
                  {pv.richieste.filter((r) => !r.key.startsWith("ini:")).map((r) => (
                    <label key={r.key} className="b1-roll">
                      <span className="xs">{r.label}<span className="muted"> · {r.tipo === "d100" ? `d100${r.soglia != null ? ` ≤ ${r.soglia}` : ""}` : `${ni(r.min)}–${ni(r.max)}`}</span></span>
                      <input className="input num" type="number" inputMode="numeric" placeholder="server" value={vals[r.key] ?? ""}
                        onChange={(e) => setVals((v) => ({ ...v, [r.key]: e.target.value }))} />
                    </label>
                  ))}
                </div>
              )}
              {/* «Per stordire» vale per un colpo: si offre quando l'anteprima dice un danno (non per una cura) */}
              {ab.bersaglio?.lato !== "se" && !ab.oggetto && !oggetti && (!pv || Object.values(pv.stima).some((x) => "danno" in x)) && (
                <label className="row small" style={{ gap: 6 }}
                  title="D506: il colpo che lo porterebbe a 0 Vita lo lascia a 0, «Privo di sensi» fino alla fine dello scontro (o finché il Master lo toglie); alla chiusura parte «catturato»">
                  <input type="checkbox" checked={stordire} onChange={(e) => setStordire(e.target.checked)} />
                  <span>Per stordire</span>
                </label>
              )}
              {pv?.paradigma?.overcast && <p className="hint warn">Overcast: il grado nella sfera è sotto il livello di lancio {pv.paradigma.livello_lancio}. Si lancia lo stesso; il Master può toglierlo dopo.</p>}
              {pvErr && (chosen.length > 0 || oggetto != null) && <p className="hint bad" role="alert">{pvErr}</p>}
              {why && <p className="hint warn">{why}</p>}
              {pv && pv.passi.length > 0 && (
                <details className="cb-steps"><summary className="xs">Come è calcolato</summary>
                  <ul className="xs mono">{pv.passi.slice(0, 30).map((p, i) => <li key={i}>{p}</li>)}</ul>
                </details>
              )}
            </>
          )}
          {!ab && !improvvisando && (
            <span className="xs muted">
              {actor ? (cmd ? "Scegli dalla lista." : "Scegli un comando.") : cur ? <>Turno di <b>{cur.nome}</b>: aspetta il tuo.</> : ""}
            </span>
          )}
        </div>
        <div className="b1-actions">
          {ab && actor && (
            <>
              <button type="button" className="btn primary" disabled={busy || !!why || (!!oggetti && oggetto == null) || (maxT > 0 && !chosen.length && pool.length > 1)} onClick={confirm}>Conferma</button>
              <button type="button" className="btn ghost" aria-pressed={table} onClick={() => setTable((t) => !t)}>{table ? "Tira il server" : "Tiro io i dadi"}</button>
              <button type="button" className="btn ghost" onClick={() => { setAbName(null); setSel([]); }}>Indietro</button>
            </>
          )}
          {improvvisando && (
            <>
              <button type="button" className="btn primary" disabled={busy || !imp || !!pvErr || (maxT > 0 && !chosen.length && pool.length > 1)} onClick={confirm}
                title={battle.master ? undefined : "Arriva al Master come richiesta: lui lo lancia, cambia il livello o lo rifiuta"}>
                {battle.master ? "Lancia" : "Chiedi al Master"}</button>
              <button type="button" className="btn ghost" onClick={() => { setCmd(null); setImp(null); setSel([]); }}>Indietro</button>
            </>
          )}
        </div>
        <p className="b1-last xs">{ultimo}</p>
      </div>
    </div>
  );
}
