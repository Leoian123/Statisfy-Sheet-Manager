/* Plancia di comando del Master (design: artifact «Plancia del Master»).
   PC: tutto in una pagina. Telefono (≤ 760px): una sezione alla volta, con la barra in basso
   Gruppo · Tiri · Incontro · Forgia · Assegna · Altro. Tutti i numeri vengono dal server (GET /api/forge/board).
   Tavolo (porting di mockup/screens/plancia.js, vista Master): tiro del Master con il vassoio d100 (anche segreto),
   richieste di tiro ai PG, registro di tutti i tiri e ultimo tiro di ogni PG; tiri e richieste si aggiornano ogni 5 s. */
import { forwardRef, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, errorText } from "../api/client";
import type { Roll, RollCall, RollRequest } from "../api/types";
import { forgeApi, type AssignPreview, type Board, type BoardEncounter, type BoardPc, type ForgeEntry, type ForgeKind, type ForgeMeta, type LiveAction } from "../api/forge";
import { useAppData } from "../auth/AppData";
import { RarityChip } from "../components/RarityChip";
import { ErrorBox, InlineError, Loading } from "../components/Status";
import { TipRow } from "../components/TipRow";
import { useToast } from "../components/Toast";
import { DiceTray, useDiceSound, useFastRoll, type DiceTrayHandle, type ThrowOpts } from "../components/DiceTray";
import { CritChip, EsitoChip, RollLog, RollResult } from "../components/RollViews";
import { esitoTesto } from "../lib/calcoloTiro";
import { CallPicker } from "../components/CallPicker";
import { usePolling } from "../lib/usePolling";
import { quickAsks } from "../lib/asks";
import { CloseEncounter } from "./Forgia";
import { battleApi } from "../api/scontri";
import { durataStatus } from "../api/status";
import { tempoApi, type PortatoreTempo } from "../api/tempo";
import { nRes } from "../lib/format";
import { UNITA_RIPOSO, durataRiposo, righeRiposo, righeTurno, secondiRiposo } from "../lib/riposo";
import { BattleBanner } from "../components/combat/BattleBanner";
import { Gesto } from "../components/combat/Gesto";
import { Rettifica } from "../components/Rettifica";
import { StatusDiChiunque } from "../components/StatusAddosso";
import { OggettiDiChiunque } from "../components/oggetti/GestioneOggetti";
import { Promemoria } from "../components/missioni/Promemoria";
import { AvvisiRegni } from "../components/regni/Avvisi";
import { Prossimamente } from "../components/calendario/Prossimamente";
import { Presenti } from "../components/presenti/Presenti";
import { Offerte } from "../components/offerte/Offerte";
import { TempoWin } from "../components/TempoWin";
import "../styles/forge.css";
import "../styles/plancia.css";
import "../styles/tavolo.css";

type Tab = "gruppo" | "tiri" | "incontro" | "forgia" | "assegna" | "altro";
const nf = (n: unknown) => (Math.round((Number(n) || 0) * 100) / 100).toLocaleString("it-IT");
const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");
const pct = (a: number, b: number) => (b > 0 ? Math.max(0, Math.min(100, (a / b) * 100)) : 0);
const TRUST: Record<string, string> = { Scarso: "bad", Neutrale: "muted", Buono: "good", Eccellente: "gold" };
const KIND_ORDER: ForgeKind[] = ["titles", "skills", "spells", "miracles"];

export function Plancia() {
  const { refreshChars } = useAppData();
  const [board, setBoard] = useState<Board | null>(null);
  const [meta, setMeta] = useState<ForgeMeta | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  const [tab, setTab] = useState<Tab>("gruppo");
  const [assignPc, setAssignPc] = useState<number | null>(null);
  const assignRef = useRef<HTMLElement>(null);
  const [rolls, setRolls] = useState<Roll[] | null>(null);
  const [reqs, setReqs] = useState<RollRequest[]>([]);
  const [tableErr, setTableErr] = useState<string | null>(null);
  const [askPc, setAskPc] = useState<{ id: number; n: number } | null>(null);
  // D248: gli avvisi evidenti delle missioni (nessun finale aperto) si vedono anche dalla barra del telefono
  const [evidenti, setEvidenti] = useState(0);

  // Tavolo: tiri, richieste e gruppo (HP, livelli, stati cambiati dai giocatori), aggiornati ogni 5 s con la pagina visibile
  const refreshTable = useCallback(async () => {
    try {
      const [rs, qs, b] = await Promise.all([api.rolls({ limit: 100 }), api.rollRequests(), forgeApi.board()]);
      setRolls(rs);
      setReqs(qs);
      setBoard(b);
      setTableErr(null);
    } catch (e) { setTableErr(errorText(e)); }
  }, []);
  usePolling(refreshTable, 5000, [refreshTable]);

  const reload = useCallback(async () => {
    const [b, m] = await Promise.all([forgeApi.board(), forgeApi.meta()]);
    setBoard(b);
    setMeta(m);
  }, []);
  useEffect(() => {
    setError(null);
    reload().catch((e) => setError(errorText(e)));
  }, [nonce, reload]);
  const refresh = useCallback(() => { reload().catch((e) => setError(errorText(e))); refreshChars(); }, [reload, refreshChars]);

  if (error) return <ErrorBox title="Plancia di comando" message={error} action={<button type="button" className="btn" onClick={() => setNonce((x) => x + 1)}>Riprova</button>} />;
  if (!board || !meta) return <Loading text="Accensione della plancia…" />;

  const active = board.encounters.find((e) => e.id === board.active_encounter_id) ?? null;

  function goAsk(id: number) {
    setAskPc((a) => ({ id, n: (a?.n ?? 0) + 1 }));
    setTab("tiri");
  }
  function goAssign(id: number) {
    setAssignPc(id);
    setTab("assegna");
    requestAnimationFrame(() => assignRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }
  return (
    <div className="pl-root" data-tab={tab}>
      <nav className="pl-tabbar" aria-label="Sezioni della plancia">
        {([["gruppo", "Gruppo", ICONS.gruppo], ["tiri", "Tiri", ICONS.tiri], ["incontro", "Incontro", ICONS.incontro], ["assegna", "Assegna", ICONS.assegna], ["altro", "Altro", ICONS.altro]] as [Tab, string, ReactNode][])
          .map(([k, label, icon]) => (
            <button key={k} type="button" aria-current={tab === k ? "page" : undefined} onClick={() => { setTab(k); window.scrollTo({ top: 0 }); }}>
              {icon}<span>{label}</span>{k === "incontro" && active && <span className="pl-dot" aria-label="incontro in corso" />}
              {k === "altro" && evidenti > 0 && <span className="pl-dot" aria-label="una missione senza finali aperti" />}
            </button>
          ))}
      </nav>
      <div className="pl-cols">
        <div className="pl-main">
          <BattleBanner />
          {active && <EncounterBanner enc={active} onOpen={() => setTab("incontro")} />}
          <Party board={board} rolls={rolls ?? []} reqs={reqs} onAsk={goAsk} onAssign={goAssign} onChanged={refresh} />
          <MasterRoll onRolled={refreshTable} />
          <AssignPanel ref={assignRef} board={board} meta={meta} pc={assignPc} setPc={setAssignPc} onDone={refresh} />
        </div>
        <div className="pl-side">
          {/* D255: il promemoria discreto delle missioni aperte, con gli obiettivi da spuntare */}
          <Promemoria onEvidenti={setEvidenti} />
          {/* D301, D302: gli avvisi dei regni (successioni, inneschi scattati, relazioni da vedere), discreti */}
          <AvvisiRegni plancia />
          {/* D379: il calendario, le prossime voci con il conto alla rovescia (passo 4) */}
          <Prossimamente master />
          {/* D468–D474: i presenti dei PG, la frontiera, il fermo e i contatti */}
          <Presenti />
          <AskPanel board={board} reqs={reqs} ask={askPc} onChanged={refreshTable} />
          {/* D500: le offerte a nome di un PNG (vendere, dare, una missione) e le decisioni per i PNG */}
          <section className="win pl-sec" data-sec="assegna" aria-labelledby="pl-off">
            <header className="win-h" id="pl-off">Offerte</header>
            <div className="win-b"><Offerte master onCambio={refreshChars} /></div>
          </section>
          <section className="win pl-sec" data-sec="tiri" aria-labelledby="pl-rl">
            <header className="win-h" id="pl-rl">Registro dei tiri<span className="spacer" /><span className="chip muted">{rolls?.length ?? 0}</span></header>
            <div className="win-b scroll-y">
              <InlineError message={tableErr} />
              {rolls == null ? <Loading /> : <RollLog rolls={rolls.slice(0, 30)} showWho empty="Nessun tiro." />}
            </div>
          </section>
          <EncounterPanel board={board} active={active} onChanged={refresh} />
          <NpcPanel board={board} onChanged={refresh} />
          {/* D502: il tempo che passa, dalla plancia, senza andare in «Campagna» */}
          <div className="pl-sec" data-sec="altro"><TempoWin /></div>
          {/* oggetti, pacchetto C (D168): dare, indossare, spostare, togliere le copie di un PG, di un PNG o di una creatura */}
          <section className="win pl-sec" data-sec="assegna" aria-labelledby="pl-ogg">
            <header className="win-h" id="pl-ogg">Oggetti</header>
            <div className="win-b"><OggettiDiChiunque onCambio={refreshChars} /></div>
          </section>
          {/* dare, togliere e nascondere uno status fuori dagli scontri, a un PG, a un PNG o a una creatura */}
          <section className="win pl-sec" data-sec="assegna" aria-labelledby="pl-sta">
            <header className="win-h" id="pl-sta">Status</header>
            <div className="win-b"><StatusDiChiunque onCambio={refresh} /></div>
          </section>
          <section className="win pl-sec" data-sec="altro" aria-labelledby="pl-log">
            <header className="win-h" id="pl-log">Registro della sessione</header>
            <div className="win-b pl-log scroll-y">
              {board.log.length ? board.log.map((l, i) => (
                <div key={i} className="pl-log-r"><span className="mono xs muted">{new Date(l.at).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" })}</span><span className="small">{l.text}</span></div>
              )) : <p className="small muted">Ancora niente in questa sessione: creazioni, assegnazioni e incontri compaiono qui.</p>}
            </div>
          </section>
        </div>
      </div>

    </div>
  );
}

const svg = (d: ReactNode) => <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{d}</svg>;
const ICONS = {
  tiri: svg(<><path d="M12 2l9 7-3.5 11h-11L3 9z" /><path d="M3 9h18M12 9l-5.5 11M12 9l5.5 11M12 2v7" /></>),
  gruppo: svg(<><circle cx="9" cy="8" r="3" /><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6" /><path d="M16 5a3 3 0 010 6M21 20c0-2.6-1.6-4.8-4-5.6" /></>),
  incontro: svg(<path d="M14.5 17.5L3 6V3h3l11.5 11.5M13 19l6-6M16 16l4 4M19 21l2-2" />),
  forgia: svg(<path d="M12 3l9 5-9 5-9-5 9-5zM3 13l9 5 9-5" />),
  assegna: svg(<path d="M20 12v9H4v-9M2 7h20v5H2zM12 22V7M12 7H7.5a2.5 2.5 0 010-5C11 2 12 7 12 7zM12 7h4.5a2.5 2.5 0 000-5C13 2 12 7 12 7z" />),
  altro: svg(<path d="M4 6h16M4 12h16M4 18h16" />),
};

/* ---------------- Gruppo ---------------- */
function Bar({ label, cur, max, cls }: { label: string; cur: number; max: number; cls: string }) {
  return (
    <div className="pl-bar">
      <div className="pl-bar-t"><span className={`label pl-${cls}`}>{label}</span><span className="mono xs">{nRes(cur)} / {ni(max)}</span></div>
      <div className="bar-track"><div className={`pl-fill pl-${cls}-bg`} style={{ width: `${pct(cur, max)}%` }} /></div>
    </div>
  );
}

interface PartyProps { board: Board; rolls: Roll[]; reqs: RollRequest[]; onAsk: (id: number) => void; onAssign: (id: number) => void; onChanged: () => void }
function Party({ board, rolls, reqs, onAsk, onAssign, onChanged }: PartyProps) {
  const toast = useToast();
  const [sortBy, setSortBy] = useState<"level" | "hp">("level");
  const [confirmRest, setConfirmRest] = useState(false);
  const [resting, setResting] = useState(false);
  // Quanto dura il riposo lo indica il Master (D56); il valore proposto e le regole del riposo vengono dal catalogo
  const [quanto, setQuanto] = useState("8");
  const [unita, setUnita] = useState("h");
  const [regole, setRegole] = useState("");
  // D125: chi riposa; si propongono i PG del gruppo (tutti se non c'è un gruppo), il Master li cambia
  const [chi, setChi] = useState<Set<number>>(new Set());
  // D15, D29, D125: anche i PNG e le creature del gruppo riposano, per la stessa via
  const [altri, setAltri] = useState<PortatoreTempo[]>([]);
  const [altriScelti, setAltriScelti] = useState<Set<string>>(new Set());
  // D268: di partenza il riposo è tempo del mondo; tolto, riposano solo i portatori scelti e l'orologio resta
  const [orologio, setOrologio] = useState(true);
  const secondi = secondiRiposo(quanto, unita);
  function askRest() {
    setConfirmRest(true);
    setOrologio(true);
    setChi(new Set(board.party.map((p) => p.id)));
    tempoApi.contesti().then((r) => {
      if (r.proposti?.length) setChi(new Set(r.proposti));
      const fuori = (r.portatori_proposti ?? []).filter((p) => p.tipo !== "pg");
      setAltri(fuori); setAltriScelti(new Set(fuori.map((p) => `${p.tipo}:${p.id}`)));
      if (!r.riposo) return;
      const d = durataRiposo(r.riposo.secondi);
      setQuanto(d.quanto); setUnita(d.unita);
      const c = r.contesti.find((x) => x.id === r.riposo?.contesto_id);
      setRegole(c?.rigenerazioni.length
        ? c.rigenerazioni.map((g) => `${g.risorsa}: ${g.formula} ${g.ogni_secondi === 3600 ? "all'ora" : g.ogni_secondi === 60 ? "al minuto" : `ogni ${g.ogni_secondi} s`}`).join("\n")
        : "Nel contesto del riposo nessuna risorsa si rigenera.");
    }).catch(() => { /* senza il valore proposto resta quello del modulo */ });
  }
  async function rest() {
    if (secondi == null) return;
    setResting(true);
    try {
      const out = await forgeApi.partyRest([...chi], secondi, altri.filter((p) => altriScelti.has(`${p.tipo}:${p.id}`)).map((p) => ({ tipo: p.tipo, id: p.id })), orologio);
      toast("SISTEMA", [...righeRiposo(out.secondi, out.personaggi), ...(orologio ? [] : ["L'orologio del mondo resta dov'era."])], { gold: true });
      onChanged();
    } catch (e) { toast("SISTEMA", [errorText(e)], { bad: true }); } finally { setResting(false); setConfirmRest(false); }
  }
  const list = useMemo(() => board.party.slice().sort((a, b) => (sortBy === "hp"
    ? pct(a.resources.hp, a.maxes.hp) - pct(b.resources.hp, b.maxes.hp)
    : b.level - a.level || a.name.localeCompare(b.name, "it"))), [board.party, sortBy]);
  return (
    <section className="win pl-sec" data-sec="gruppo" aria-labelledby="pl-g">
      <header className="win-h" id="pl-g">Il gruppo<span className="spacer" />
        <label className="pl-sort small"><span className="muted">Ordina per</span>
          <select className="input" value={sortBy} onChange={(e) => setSortBy(e.target.value as "level" | "hp")}>
            <option value="level">Livello</option><option value="hp">HP più bassi</option>
          </select></label>
      </header>
      <div className="win-b">
        <div className="row pl-rest">
          {confirmRest ? <>
            <label className="small" htmlFor="pl-rest-q" title={regole || undefined}>Quanto riposa il gruppo?</label>
            <input className="input num pl-rest-q" id="pl-rest-q" type="number" min={1} inputMode="numeric" value={quanto} disabled={resting}
              onChange={(e) => setQuanto(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") rest(); else if (e.key === "Escape") setConfirmRest(false); }} autoFocus />
            <select className="input pl-rest-u" aria-label="Unità di tempo" value={unita} disabled={resting} onChange={(e) => setUnita(e.target.value)}>
              {UNITA_RIPOSO.map((u) => <option key={u.key} value={u.key}>{u.label}</option>)}
            </select>
            <span className="row pl-rest-chi" role="group" aria-label="Chi riposa">
              {board.party.map((p) => (
                <label key={p.id} className={`chip ${chi.has(p.id) ? "violet" : "muted"}`} title="Chi riposa: si propongono i PG del gruppo">
                  <input type="checkbox" checked={chi.has(p.id)} disabled={resting}
                    onChange={(e) => setChi((s) => { const n = new Set(s); if (e.target.checked) n.add(p.id); else n.delete(p.id); return n; })} /> {p.name}
                </label>
              ))}
              {altri.map((p) => {
                const k = `${p.tipo}:${p.id}`;
                return (
                  <label key={k} className={`chip ${altriScelti.has(k) ? "violet" : "muted"}`} title={`${p.tipo === "npc" ? "PNG" : "Creatura"} del gruppo: riposa anche lei`}>
                    <input type="checkbox" checked={altriScelti.has(k)} disabled={resting}
                      onChange={(e) => setAltriScelti((s) => { const n = new Set(s); if (e.target.checked) n.add(k); else n.delete(k); return n; })} /> {p.nome}
                  </label>
                );
              })}
            </span>
            <label className="small row" title="Di partenza il riposo fa avanzare anche l'orologio della campagna (le scadenze delle missioni). Tolto, il tempo passa solo per chi riposa: uno dorme mentre gli altri combattono">
              <input type="checkbox" checked={orologio} disabled={resting} onChange={(e) => setOrologio(e.target.checked)} /> muove anche l'orologio del mondo</label>
            <button type="button" className="btn primary" disabled={resting || secondi == null || chi.size + altriScelti.size === 0} onClick={rest}
              title={"Per i PG scelti passa questo tempo, riposando: le risorse si rigenerano, gli status scalano e scadono, veleni e cure a turno agiscono, le ricariche tornano pronte. Poi si tolgono gli status che il riposo rimuove." + (regole ? `\n${regole}` : "")}>{resting ? "Riposo…" : "Riposa"}</button>
            <button type="button" className="btn ghost" disabled={resting} onClick={() => setConfirmRest(false)}>Annulla</button>
          </> : <button type="button" className="btn ghost" disabled={!board.party.length} onClick={askRest}
            title="Il gruppo riposa: per i PG del gruppo (li puoi cambiare) passa il tempo che indichi (proposto: 8 ore). Le risorse si rigenerano, gli status scalano e scadono, poi si tolgono quelli che il riposo rimuove. Gli altri status restano">☾ Riposo del gruppo</button>}
        </div>
        <div className="pl-party">{list.map((p) => <PcCard key={p.id} p={p} last={rolls.find((r) => r.char_id === p.id) ?? null}
          open={reqs.filter((q) => q.char_id === p.id && q.status === "aperta").length} onAsk={onAsk} onAssign={onAssign} onChanged={onChanged} />)}</div>
        {/* D224: il Master fa agire chiunque della lista unica, su uno o più bersagli */}
        <div className="pl-gesto"><Gesto master onDone={onChanged} ver={alTavolo(board)} /></div>
        <span className="xs muted">Bordo rosso sotto il 30% di HP. Passa sopra a un PG (o toccalo) per le altre risorse e gli stati attivi.</span>
      </div>
    </section>
  );
}

interface PcProps { p: BoardPc; last: Roll | null; open: number; onAsk: (id: number) => void; onAssign: (id: number) => void; onChanged: () => void }
function PcCard({ p, last, open: openReqs, onAsk, onAssign, onChanged }: PcProps) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const hp = p.resources.hp ?? 0;
  const low = pct(hp, p.maxes.hp) < 30;
  async function restOne() {
    // Una correzione a mano del Master, non un riposo (che fa passare il tempo, D56): scrive i massimi sulla scheda
    setBusy(true);
    try {
      await api.patchCharacter(p.id, { resources: p.maxes });
      toast("SISTEMA", [`${p.name}: risorse al massimo.`]);
      onChanged();
    } catch (e) { toast("SISTEMA", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }
  const tip = <>
    {Object.keys(p.maxes).filter((k) => k !== "hp").map((k) => <span key={k} className="tline"><span>{k.toUpperCase()}</span><span className="mono">{nRes(p.resources[k])} / {ni(p.maxes[k])}</span></span>)}
    <span className="tline"><span>Rango</span><span>{p.power_rank}</span></span>
    {p.status.length ? p.status.map((e, i) => <span key={e.id ?? `t${i}`} className="tline"><span>{e.nome}{e.stack > 1 ? ` ×${e.stack}` : ""}{e.visibile ? "" : " (nascosto)"}</span><span>{e.durata_s == null ? "perenne" : durataStatus(e.durata_s)}</span></span>) : <span className="muted">Nessuno status addosso.</span>}
    {p.dead && <span className="pl-bad">Morto: in attesa di rinascita.</span>}
  </>;
  return (
    <article className={`pl-pc${low ? " is-low" : ""}`}>
      <TipRow className="pl-pc-top" tip={tip}>
        <div className="pl-pc-h"><h3>{p.name}</h3><span className="mono xs muted">Lv <b className="pl-fg">{p.level}</b></span></div>
        <span className="xs muted">{[p.classe, p.owner_name, p.status.length ? `${p.status.length} status` : ""].filter(Boolean).join(" · ")}</span>
        <Bar label="HP" cur={hp} max={p.maxes.hp} cls="hp" />
        <div className="pl-bar">
          <div className="pl-bar-t"><span className="label pl-gold">EXP</span><span className="mono xs">{nf(p.exp_pct)}%</span></div>
          <div className="bar-track pl-thin"><div className="pl-fill pl-gold-bg" style={{ width: `${pct(p.exp_pct, 100)}%` }} /></div>
        </div>
      </TipRow>
      <div className="pl-pc-roll xs">
        <span className="muted" title={last ? `${last.reason || "Tiro libero"}: d100 ${last.natural} → ${nf(last.total)}${last.call ? ` · ${last.call}` : ""}${last.crit ? ` · ${last.crit}` : ""}` : undefined}>
          Ultimo tiro: {last ? <><b className={`num${last.crit ? " pl-gold" : " pl-fg"}`}>{nf(last.total)}</b> <CritChip crit={last.crit} /></> : "—"}</span>
        <button type="button" className="btn" onClick={() => onAsk(p.id)}>{openReqs ? `Richiesta aperta (${openReqs})` : "Chiedi un tiro"}</button>
      </div>
      <div className="pl-pc-act">
        {/* D225: un numero deciso al tavolo è una rettifica del Master, senza regole in mezzo */}
        <Rettifica portatore={{ tipo: "pg", id: p.id }} risorse={p.risorse.map((x) => ({ id: x.id, nome: x.codice, cur: x.cur, max: x.max }))}
          onDone={(out) => { toast("SISTEMA", [`${p.name}: ${out.risorsa.codice} ${nRes(out.prima)} → ${nRes(out.dopo)} (rettifica del Master).`]); onChanged(); }} />
        <button type="button" className="btn ghost" disabled={busy} onClick={restOne} title={`Rettifica: tutte le risorse di ${p.name} al massimo. Non è un riposo: il tempo non passa, status e ricariche restano`}>Al massimo</button>
        <button type="button" className="btn" onClick={() => onAssign(p.id)}>Assegna</button>
        <Link className="btn ghost" to={`/personaggi/${p.id}`} aria-label={`Scheda di ${p.name}`}>Scheda</Link>
      </div>
    </article>
  );
}

/* ---------------- Assegna dalla libreria ---------------- */
interface AssignProps { board: Board; meta: ForgeMeta; pc: number | null; setPc: (id: number) => void; onDone: () => void }

const AssignPanel = forwardRef<HTMLElement, AssignProps>(function AssignPanel({ board, meta, pc, setPc, onDone }, ref) {
  const toast = useToast();
  const [kind, setKind] = useState<ForgeKind>("titles");
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<number | null>(null);
  const [pv, setPv] = useState<AssignPreview | null>(null);
  const [force, setForce] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const charId = pc ?? board.party[0]?.id ?? null;
  const ch = board.party.find((p) => p.id === charId);
  const label = (k: ForgeKind) => meta.kinds.find((x) => x.key === k)?.label ?? k;
  const items = board.library.filter((e) => e.kind === kind && (!q.trim() || `${e.name} ${e.summary}`.toLowerCase().includes(q.trim().toLowerCase())));
  const entry = board.library.find((e) => e.id === sel) ?? null;

  useEffect(() => {
    setPv(null); setForce(false); setErr(null);
    if (!entry || charId == null) return;
    let alive = true;
    forgeApi.assignPreview(entry.id, charId).then((r) => { if (alive) setPv(r); }).catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, [entry?.id, charId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function assign() {
    if (!entry || charId == null) return;
    setBusy(true); setErr(null);
    try {
      const r = await forgeApi.assign(entry.id, charId, force);
      toast("FORGIA", r.messages, { gold: true });
      setSel(null);
      onDone();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  const owners = (e: ForgeEntry) => ((e.data.assignments ?? []) as { name: string }[]).map((a) => a.name);
  const blocked = !entry || !pv || !!pv.error || (pv.issues.length > 0 && !force);

  return (
    <section className="win gold pl-sec" data-sec="assegna" aria-labelledby="pl-a" ref={ref}>
      <header className="win-h" id="pl-a">Assegna a un PG<span className="spacer" /><span className="chip gold">dalla libreria della campagna</span></header>
      <div className="win-b">
        <div className="field" role="group" aria-labelledby="pl-a-pg"><span className="label" id="pl-a-pg">1 · Personaggio</span>
          <div className="pl-chips">{board.party.map((p) => (
            <button key={p.id} type="button" className="btn pl-chipbtn" aria-pressed={p.id === charId} onClick={() => setPc(p.id)}>{p.name}</button>
          ))}</div>
        </div>
        <div className="field"><span className="label" id="pl-a-cosa">2 · Che cosa</span>
          <div className="pl-kinds" role="tablist" aria-labelledby="pl-a-cosa">{KIND_ORDER.map((k) => (
            <button key={k} type="button" role="tab" aria-selected={k === kind} onClick={() => { setKind(k); setSel(null); }}>
              {label(k)} <span className="mono xs muted">{board.counts[k] ?? 0}</span></button>
          ))}</div>
        </div>
        <div className="pl-assign">
          <div className="pl-assign-l">
            <label className="label" htmlFor="pl-cerca">3 · Dalla libreria</label>
            <input id="pl-cerca" className="input" type="search" placeholder={`Cerca tra ${label(kind).toLowerCase()}…`} value={q} onChange={(e) => setQ(e.target.value)} />
            {items.length ? items.map((e) => (
              <button key={e.id} type="button" className="pl-entry" aria-pressed={e.id === sel} onClick={() => setSel(e.id === sel ? null : e.id)}>
                <span className="pl-entry-n">{e.name} {e.data.rarity && <RarityChip rarity={e.data.rarity} />}</span>
                <span className="xs muted">{e.summary}</span>
                {owners(e).length > 0 && <span className="xs pl-gold">Già a: {owners(e).join(", ")}</span>}
              </button>
            )) : <p className="small muted">Nessuna voce. <Link to={`/master/forgia?w=${WIZARD_FOR[kind]}`}>Creane una nella Forgia</Link>.</p>}
          </div>
          <aside className="pl-effect" aria-label={`Effetto su ${ch?.name ?? "PG"}`}>
            <span className="label pl-gold">Effetto su {ch?.name ?? "—"}</span>
            {!entry ? <p className="small muted">Scegli una voce della libreria: qui vedi cosa cambia sulla scheda prima di confermare.</p> : <>
              <b>{entry.name}</b>
              {!pv && !err && <Loading text="Calcolo…" />}
              {pv && <>
                {pv.error && <p className="hint bad" role="alert">{pv.error}</p>}
                {pv.replaces && <span className="xs muted">Evolve «{pv.replaces}»: lo sostituisce e ne toglie i bonus.</span>}
                {pv.lines.map((l) => (
                  <div key={l.code} className="pl-delta"><span className="muted">Titoli {l.code}</span>
                    {l.missing ? <span className="chip warn">non presente</span>
                      : <span className="mono">{ni(l.before)} → <b className={l.delta >= 0 ? "pl-good" : "pl-bad"}>{ni(l.after)}</b> <span className="xs muted">(tot. {ni(l.total_after)})</span></span>}</div>
                ))}
                {(kind === "skills" || kind === "spells" || kind === "miracles") && !pv.error && <span className="small">Nuova skill al Grado I.</span>}
                {(pv.info ?? []).length > 0 && (
                  <span className="xs muted" title="Solo informazione: l'incantesimo si può assegnare comunque. L'overcast si calcola al lancio, sul nodo scelto.">{(pv.info ?? []).join(" · ")}</span>
                )}
                {pv.issues.length > 0 && <>
                  <div className="sysmsg bad"><span className="tag">[AVVISO]</span>{pv.issues.map((t) => <span key={t}>{t}.</span>)}</div>
                  <label className="wz-check"><input type="checkbox" checked={force} onChange={(e) => setForce(e.target.checked)} /><span>Forza l'assegnazione (decisione del Master)</span></label>
                </>}
              </>}
              <InlineError message={err} />
              <button type="button" className="btn primary" disabled={blocked || busy} onClick={assign}>{busy ? "Assegnazione…" : `Assegna a ${ch?.name ?? "PG"}`}</button>
            </>}
          </aside>
        </div>
      </div>
    </section>
  );
});

const WIZARD_FOR: Record<string, string> = { titles: "titolo", items: "oggetto", skills: "skill", spells: "incantesimo", miracles: "miracolo" };

/* ---------------- Incontro in corso ---------------- */
/** Cambia quando cambia chi è al tavolo (D235): la lista delle entità del gesto si ricarica. */
function alTavolo(board: Board): string {
  return board.encounters.filter((e) => e.live.active).map((e) => `${e.id}:${e.esemplari.filter((x) => x.viva).map((x) => x.id).join(",")}`).join(";");
}
function EncounterBanner({ enc, onOpen }: { enc: BoardEncounter; onOpen: () => void }) {
  const tot = enc.esemplari.reduce((s, c) => s + c.hp, 0);
  const max = enc.esemplari.reduce((s, c) => s + c.hp_max, 0);
  return (
    <button type="button" className="pl-banner pl-sec" data-sec="gruppo" onClick={onOpen}>
      <span className="label pl-gold">Incontro in corso · Turno {enc.live.turn ?? 1}</span>
      <b>{enc.name}</b>
      <div className="bar-track"><div className="pl-fill pl-hp-bg" style={{ width: `${pct(tot, max)}%` }} /></div>
      <span className="mono xs muted">Creature: {ni(tot)} / {ni(max)} Vita</span>
    </button>
  );
}

function EncounterPanel({ board, active, onChanged }: { board: Board; active: BoardEncounter | null; onChanged: () => void }) {
  const toast = useToast();
  const navigate = useNavigate();
  const fight = (id: number) => run(async () => { await battleApi.start({ encounter_id: id }); navigate("/scontro"); });
  const [busy, setBusy] = useState(false);
  const [loot, setLoot] = useState<string | null>(null);
  const [closing, setClosing] = useState<ForgeEntry | null>(null);

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    try { await fn(); } catch (e) { toast("SISTEMA", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }
  const live = (id: number, action: LiveAction) =>
    run(async () => { const r = await forgeApi.live(id, action); toast("SISTEMA", [r.message, ...righeTurno(r.personaggi)]); onChanged(); });

  async function rollLoot(e: BoardEncounter) {
    await run(async () => {
      const pf = e.data.loot?.profile ?? await forgeApi.dropProfile(e.data.creatures);
      const r = await forgeApi.dropRoll(pf);
      setLoot(r.text || "Niente: solo polvere.");
    });
  }

  return (
    <section className={`win pl-sec${active ? " gold" : ""}`} data-sec="incontro" aria-labelledby="pl-i">
      <header className="win-h" id="pl-i">{active ? "Incontro in corso" : "Incontri"}<span className="spacer" />{active && <span className="chip bad">Turno {active.live.turn ?? 1}</span>}</header>
      <div className="win-b">
        {active ? <>
          <div className="stack" style={{ gap: 2 }}>
            <b className="pl-enc-t">{active.name}</b>
            <span className="xs muted">{[active.data.place, active.data.env, `${(active.data.party ?? []).length} PG, livello ${active.data.level}`].filter(Boolean).join(" · ")}</span>
          </div>
          <span className="xs muted">{active.creatures.map((c) => `${c.count}× ${c.name} (Lv ${c.level}, ${c.rarity})`).join(" · ")}</span>
          {/* D234: ogni creatura è un esemplare con la sua vita; un colpo si dà con il gesto, un numero con la rettifica */}
          <div className="scroll-y pl-esemplari">
            {active.esemplari.map((x) => (
              <div key={x.id} className="pl-cr" title={`${x.specie}, livello ${x.livello}: si colpisce con il gesto (Gruppo), un numero si dà con la rettifica`}>
                <div className="pl-cr-h"><b>{x.nome}</b>{!x.viva && <span className="chip bad">a terra</span>}<span className="spacer" />
                  <Rettifica portatore={{ tipo: "creatura", id: x.id }} risorse={x.risorse.map((r) => ({ id: r.id, nome: r.codice, cur: r.cur, max: r.max }))}
                    onDone={(out) => { toast("SISTEMA", [`${x.nome}: ${out.risorsa.codice} ${nRes(out.prima)} → ${nRes(out.dopo)} (rettifica del Master).`]); onChanged(); }} /></div>
                <span className="mono xs muted">Vita {ni(x.hp)} / {ni(x.hp_max)}</span>
                <div className="bar-track"><div className="pl-fill pl-hp-bg" style={{ width: `${pct(x.hp, x.hp_max)}%` }} /></div>
              </div>
            ))}
          </div>
          <div className="pl-kv2">
            <div className="kv"><span className="label">Difficoltà</span><span><span className={`chip ${active.data.difficulty?.byMaster ? "gold" : "muted"}`}>{active.data.difficulty?.label ?? "—"}</span></span></div>
            <div className="kv"><span className="label">EXP intera a lv {active.data.level}</span><span className="v">{nf(active.data.expPct)}%</span></div>
          </div>
          {loot && <div className="sysmsg gold"><span className="tag">[BOTTINO]</span><span className="pl-pre">{loot}</span></div>}
          <div className="pl-enc-act">
            <button type="button" className="btn" disabled={busy} title="Passano 6 secondi per i PG del gruppo e le creature dell'incontro: status a turni, danni e cure a turno, ricariche" onClick={() => live(active.id, "next_turn")}>Turno successivo</button>
            <button type="button" className="btn" disabled={busy} onClick={() => rollLoot(active)}>Tira il bottino</button>
            <button type="button" className="btn" disabled={busy} title="Plancia di scontro con queste creature, ferite comprese: turni, abilità con anteprima del calcolo, reazioni" onClick={() => fight(active.id)}>Scontro</button>
            <button type="button" className="btn ghost" disabled={busy} onClick={() => live(active.id, "stop")}>Sospendi</button>
            <button type="button" className="btn primary" disabled={busy} onClick={() => setClosing(active)}>Chiudi incontro</button>
          </div>
        </> : <>
          <p className="small muted">Nessun incontro in corso. Avvia uno degli incontri preparati nella Forgia.</p>
          {board.encounters.map((e) => (
            <div key={e.id} className="pl-li"><div className="pl-li-t"><b>{e.name}</b><span className="xs muted">{e.summary}</span></div>
              {/* D504: due modi di giocare lo stesso incontro, detti al passaggio (ordine 103 del 7 dicembre) */}
              <button type="button" className="btn" disabled={busy} onClick={() => live(e.id, "start")}
                title="Avvia l'incontro qui, senza plancia di scontro: le creature entrano in gioco con la loro vita, tu fai passare i turni («Turno successivo»), dai i colpi con il gesto o la rettifica, tiri il bottino e lo chiudi con l'EXP. Per una scena veloce o narrata">Avvia</button>
              <button type="button" className="btn primary" disabled={busy} onClick={() => fight(e.id)}
                title="Apre la plancia di scontro con queste creature: iniziativa, turni di ogni combattente, abilità con l'anteprima del calcolo, reazioni. Per un combattimento giocato colpo per colpo">Scontro</button></div>
          ))}
          <Link className="btn" to="/master/forgia?w=incontro">Prepara un incontro</Link>
        </>}
      </div>
      {closing && <CloseEncounter entry={closing} onDone={(updated, msgs) => {
        setClosing(null);
        if (updated) { toast("SISTEMA", msgs, { gold: true }); setLoot(null); onChanged(); }
      }} />}
    </section>
  );
}

/* ---------------- PNG ---------------- */
function NpcPanel({ board, onChanged }: { board: Board; onChanged: () => void }) {
  const toast = useToast();
  const [open, setOpen] = useState<number | null>(null);
  const [text, setText] = useState("");
  async function save(id: number) {
    try {
      await api.addInteraction(id, text);
      toast("SISTEMA", ["Interazione registrata."]);
      setOpen(null); setText(""); onChanged();
    } catch (e) { toast("SISTEMA", [errorText(e)], { bad: true }); }
  }
  return (
    <section className="win pl-sec" data-sec="altro" aria-labelledby="pl-n">
      <header className="win-h" id="pl-n">PNG<span className="spacer" />
        {/* D502: la reputazione presso le organizzazioni, a un clic dalla plancia */}
        <Link className="small" to="/master/organizzazioni" title="Organizzazioni e reputazione dei PG">Reputazione</Link>
        <Link className="small" to="/master">Archivio</Link></header>
      <div className="win-b pl-list">
        {board.npcs.map((n) => (
          <div key={n.id} className="pl-npc">
            <div className="pl-li">
              <div className="pl-li-t"><b>{n.name}</b><span className="xs muted">{[n.role, `Lv ${n.level}`].filter(Boolean).join(" · ")}</span></div>
              <span className={`chip ${TRUST[n.trust] ?? "muted"}`}>{n.trust}</span>
              <button type="button" className="btn ghost" aria-expanded={open === n.id} onClick={() => { setOpen(open === n.id ? null : n.id); setText(""); }}>Nota</button>
            </div>
            {open === n.id && (
              <div className="pl-note">
                <label className="pl-sr" htmlFor={`pl-note-${n.id}`}>Interazione con {n.name}</label>
                <input id={`pl-note-${n.id}`} className="input" placeholder="Cosa è successo in questa sessione" value={text} onChange={(e) => setText(e.target.value)} />
                <button type="button" className="btn primary" disabled={!text.trim()} onClick={() => save(n.id)}>Registra</button>
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------------- Tavolo: tiro del Master ---------------- */
function MasterRoll({ onRolled }: { onRolled: () => void }) {
  const toast = useToast();
  const [reason, setReason] = useState("");
  const [secret, setSecret] = useState(false);
  const [call, setCall] = useState<RollCall | null>(null);
  const [last, setLast] = useState<Roll | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sound, toggleSound] = useDiceSound();
  const [fast, toggleFast] = useFastRoll();
  const tray = useRef<DiceTrayHandle>(null);
  const btn = useRef<HTMLButtonElement>(null);

  async function doRoll(opts?: ThrowOpts) {
    if (busy || tray.current?.isRolling()) return;
    setBusy(true); setErr(null);
    try {
      const r = await api.masterRoll(reason.trim().slice(0, 120), secret, call);
      setLast(null);
      await tray.current?.throwTo(r.tens, r.units, { ...opts, instant: fast });
      setLast(r);
      toast("TIRO", [`Master${r.secret ? " (segreto)" : ""}: d100 ${r.natural}${r.crit ? ` · ${r.crit === "supercritico" ? "SUPERCRITICO" : "critico"}` : ""}${r.reason ? ` · ${r.reason}` : ""}`],
        { gold: r.crit != null });
      onRolled();
      btn.current?.focus({ preventScroll: true });
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <section className="win gold pl-sec" data-sec="tiri" aria-labelledby="pl-mr">
      <header className="win-h" id="pl-mr">Tiro del Master</header>
      <div className="win-b">
        <div className="field">
          <label className="label" htmlFor="pl-mr-reason">Per cosa tiri</label>
          <input className="input" id="pl-mr-reason" maxLength={80} placeholder="es. La guardia nota il furto?" value={reason} onChange={(e) => setReason(e.target.value)} />
        </div>
        <CallPicker id="pl-mr-call" value={call} onChange={setCall} allowNone disabled={busy} />
        <DiceTray ref={tray} hint={!last} disabled={busy} onFling={(o) => doRoll(o)} />
        <div className="row tv-actions">
          <button type="button" ref={btn} className="btn primary tv-roll" disabled={busy} onClick={() => doRoll()}>{busy ? "I dadi rotolano…" : "Lancia d100"}</button>
          <label className="row small tv-secret"><input type="checkbox" checked={secret} onChange={(e) => setSecret(e.target.checked)} /> Tiro segreto</label>
          <span className="row tv-toggles">
            <button type="button" className="btn ghost tv-mini" aria-pressed={fast} onClick={toggleFast} title="Mostra subito il risultato, senza animazione">{fast ? "Tiro veloce: sì" : "Tiro veloce: no"}</button>
            <button type="button" className="btn ghost tv-mini" aria-pressed={sound} onClick={toggleSound}>{sound ? "Suono: sì" : "Suono: no"}</button>
          </span>
        </div>
        <InlineError message={err} />
        <div aria-live="polite">
          {busy && !last ? <p className="small muted dt-res-empty">I dadi rotolano…</p>
            : <RollResult r={last} empty="Scrivi per cosa tiri e lancia. Un tiro segreto lo vedi solo tu." />}
        </div>
      </div>
    </section>
  );
}

/* ---------------- Tavolo: richieste di tiro ai PG ---------------- */
function AskPanel({ board, reqs, ask, onChanged }: { board: Board; reqs: RollRequest[]; ask: { id: number; n: number } | null; onChanged: () => void }) {
  const toast = useToast();
  const [pc, setPc] = useState<number | "all" | null>(null);
  const [what, setWhat] = useState("");
  const [note, setNote] = useState("");
  // D499: la soglia e la dichiarazione attesa; vuote = decide il Master
  const [soglia, setSoglia] = useState("");
  const [askCall, setAskCall] = useState<RollCall | null>(null);
  const [rett, setRett] = useState<number | null>(null);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const whatRef = useRef<HTMLInputElement>(null);
  const charId = pc ?? board.party[0]?.id ?? null;
  const targets = charId === "all" ? board.party.map((p) => p.id) : charId != null ? [charId] : [];
  const quick = quickAsks(reqs);

  // "Chiedi un tiro" da una card del gruppo: sceglie il PG e porta il cursore su "Cosa"
  useEffect(() => {
    if (!ask) return;
    setPc(ask.id);
    requestAnimationFrame(() => {
      whatRef.current?.focus({ preventScroll: true });
      whatRef.current?.scrollIntoView({ block: "center", behavior: "smooth" });
    });
  }, [ask]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const w = what.trim();
    if (w.length < 2) { setMsg("Scrivi cosa deve tirare."); whatRef.current?.focus(); return; }
    if (!targets.length) return;
    const s = soglia.trim() === "" ? null : Math.trunc(Number(soglia));
    if (s != null && !Number.isFinite(s)) { setMsg("La soglia è un numero."); return; }
    setBusy(true); setMsg("");
    // Una richiesta per PG: se una fallisce le altre restano inviate, e il messaggio lo dice
    const out = await Promise.allSettled(targets.map((id) => api.createRollRequest(id, w, note.trim(), s, askCall)));
    const ok = out.flatMap((x) => (x.status === "fulfilled" ? [x.value.char_name] : []));
    const bad = out.find((x): x is PromiseRejectedResult => x.status === "rejected");
    if (ok.length) {
      toast("SISTEMA", [`Richiesta inviata a ${ok.join(", ")}: ${w}.`, "La vede sulla sua plancia."], { gold: true });
      setWhat(""); setNote(""); setSoglia(""); setAskCall(null);
      onChanged();
    }
    if (bad) setMsg((ok.length ? `Inviata a ${ok.length} su ${targets.length}. ` : "") + errorText(bad.reason));
    setBusy(false);
  }
  async function cancel(q: RollRequest) {
    try {
      await api.cancelRollRequest(q.id);
      toast("SISTEMA", [`Richiesta a ${q.char_name} annullata: ${q.what}.`]);
      onChanged();
    } catch (er) { toast("SISTEMA", [errorText(er)], { bad: true }); }
  }
  const open = reqs.filter((q) => q.status === "aperta").length;

  return (
    <section className="win pl-sec" data-sec="tiri" aria-labelledby="pl-ask">
      <header className="win-h" id="pl-ask">Chiedi un tiro<span className="spacer" />{open > 0 && <span className="chip warn">{open} in attesa</span>}</header>
      <div className="win-b">
        <form className="stack" onSubmit={send}>
          <div className="tv-ask-row">
            <div className="field"><label className="label" htmlFor="pl-ask-pc">A chi</label>
              <select className="input" id="pl-ask-pc" value={charId ?? ""} onChange={(e) => setPc(e.target.value === "all" ? "all" : Number(e.target.value))}>
                {board.party.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                {board.party.length > 1 && <option value="all">Tutto il gruppo ({board.party.length})</option>}
              </select></div>
            <div className="field"><label className="label" htmlFor="pl-ask-what">Cosa</label>
              <input ref={whatRef} className="input" id="pl-ask-what" maxLength={60} placeholder="es. Furtività nel corridoio" value={what} onChange={(e) => setWhat(e.target.value)} /></div>
          </div>
          <div className="pl-quickask" role="group" aria-label="Richieste rapide">
            {quick.map((x) => <button key={x} type="button" className="chip pl-qa" aria-pressed={what.trim() === x} onClick={() => setWhat(x)}>{x}</button>)}
          </div>
          <div className="field"><label className="label" htmlFor="pl-ask-note">Nota per il giocatore (facoltativa)</label>
            <input className="input" id="pl-ask-note" maxLength={120} value={note} onChange={(e) => setNote(e.target.value)} /></div>
          <div className="tv-ask-soglia">
            <div className="field"><label className="label" htmlFor="pl-ask-soglia">Soglia (facoltativa)</label>
              <input className="input" id="pl-ask-soglia" inputMode="numeric" placeholder="decidi tu" value={soglia}
                onChange={(e) => setSoglia(e.target.value.replace(/[^\d-]/g, "").slice(0, 5))} /></div>
            <CallPicker id="pl-ask-call" value={askCall} onChange={setAskCall} allowNone disabled={busy} />
          </div>
          <p className="xs muted">Con soglia e dichiarazione l'esito si calcola: sopra riesce con un totale ≥ soglia, sotto con ≤ soglia.</p>
          <div className="row"><button type="submit" className="btn" disabled={busy || !targets.length}>{charId === "all" ? `Invia a tutti (${targets.length})` : "Invia richiesta"}</button><span className="xs muted" aria-live="polite">{msg}</span></div>
        </form>
        {reqs.length > 0 && (
          <div className="tv-reqs">
            {reqs.slice(0, 12).map((q) => (
              <div key={q.id}>
              <div className="tv-req-row" title={`${q.char_name} · ${q.what}${q.note ? `\n${q.note}` : ""}${q.soglia != null ? `\nsoglia ${q.soglia}${q.call ? ` (${q.call})` : ""}` : ""}${q.roll_total != null ? `\nd100 ${q.roll_natural} → ${nf(q.roll_total)}${q.roll_crit ? ` · ${q.roll_crit}` : ""}${q.roll_esito ? ` · ${esitoTesto(q.roll_esito)}` : ""}` : ""}`}>
                <span className="tv-req-t"><b>{q.char_name}</b> · {q.what}{q.soglia != null && <span className="xs muted"> · soglia {q.soglia}{q.call ? ` ${q.call === "sopra" ? "↑" : "↓"}` : ""}</span>}</span>
                {q.status === "risolta"
                  ? <><CritChip crit={q.roll_crit} /><EsitoChip esito={q.roll_esito} /><span className="chip good">{q.roll_total != null ? nf(q.roll_total) : "risolta"}</span>
                    {q.roll_id != null && <button type="button" className="btn ghost tv-mini" aria-expanded={rett === q.id}
                      title="Rettifica il tiro: un bonus o un malus, una soglia nuova, con il motivo" onClick={() => setRett(rett === q.id ? null : q.id)}>Rettifica</button>}</>
                  : <><span className="chip warn">in attesa</span>
                    <button type="button" className="btn ghost icon" aria-label={`Annulla la richiesta a ${q.char_name}: ${q.what}`} title="Annulla richiesta" onClick={() => cancel(q)}>✕</button></>}
              </div>
              {rett === q.id && q.roll_id != null && <RettificaTiro rollId={q.roll_id} chi={q.char_name} onDone={() => { setRett(null); onChanged(); }} />}
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

/** D499: la rettifica del Master su un tiro già fatto: un bonus o un malus e/o una soglia nuova, con il motivo.
 *  Il calcolo di allora resta; il giocatore vede la rettifica e l'esito che ne viene. */
function RettificaTiro({ rollId, chi, onDone }: { rollId: number; chi: string; onDone: () => void }) {
  const toast = useToast();
  const [mod, setMod] = useState("");
  const [soglia, setSoglia] = useState("");
  const [motivo, setMotivo] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const num = (v: string) => (v.trim() === "" ? null : Math.trunc(Number(v)));
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    const m = num(mod) ?? 0, s = num(soglia);
    if (!m && s == null) { setErr("Scrivi un bonus, un malus o una soglia nuova."); return; }
    if (motivo.trim().length < 2) { setErr("Scrivi il motivo: il giocatore lo legge."); return; }
    try {
      const r = await api.rettificaRoll(rollId, { mod: m, ...(s != null ? { soglia: s } : {}), motivo: motivo.trim() });
      toast("TIRO", [`Rettifica sul tiro di ${chi}: ${r.esito ? esitoTesto(r.esito) : `totale ${r.totale_finale}`}.`]);
      onDone();
    } catch (er) { setErr(errorText(er)); }
  }
  const clean = (v: string) => v.replace(/[^\d-]/g, "").slice(0, 5);
  return (
    <form className="tv-rett" onSubmit={salva} aria-label={`Rettifica il tiro di ${chi}`}>
      <input className="input" inputMode="numeric" aria-label="Bonus o malus" placeholder="±" value={mod} onChange={(e) => setMod(clean(e.target.value))} />
      <input className="input" inputMode="numeric" aria-label="Soglia nuova" placeholder="soglia" value={soglia} onChange={(e) => setSoglia(clean(e.target.value))} />
      <input className="input tv-rett-why" maxLength={200} aria-label="Motivo" placeholder="Motivo, es. la serratura è nanica" value={motivo} onChange={(e) => setMotivo(e.target.value)} />
      <button type="submit" className="btn tv-mini">Applica</button>
      <InlineError message={err} />
    </form>
  );
}
