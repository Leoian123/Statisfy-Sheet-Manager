/* Plancia di scontro (Master e giocatori) in stile JRPG a turni, vista laterale (BattleB1): ordine dei turni in alto,
   campo con nemici e gruppo, finestre di stato, comandi e sottomenu, conferma con anteprima del server.
   Registro e comandi del Master a scomparsa. Lo stato arriva dal server ogni 3 s (GET /api/scontri/attivo). */
import type { RifPortatore } from "../lib/portatori";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { ApiError, errorText } from "../api/client";
import { battleApi, type ActiveStatus, type Battle, type Combatant } from "../api/scontri";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { BattleB1 } from "../components/combat/BattleB1";
import { ImprovvisatiDaDecidere } from "../components/combat/ImprovvisatiDaDecidere";
import { AddCombatants, BattleLog, Pending, ReactionPrompt, StartBattle, TurnStrip, resultLines } from "../components/combat/BattleParts";
import { ChiusuraScontro } from "../components/combat/ChiusuraScontro";
import { CombatantCard } from "../components/combat/CombatantCard";
import { ErrorBox, Loading, SysMsg } from "../components/Status";
import { useToast, useToastSink, type ToastShow } from "../components/Toast";
import { Win } from "../components/Win";
import { usePolling } from "../lib/usePolling";
import { useGuardaCome } from "../lib/guardaCome";
import { RivelaA } from "../components/visione/RivelaA";
import "../styles/combat.css";

/** D124: le abilità con cui il combattente mantiene degli status, su chiunque nello scontro: [{chiave, nome}]. */
function mantenuteDa(b: Battle, cid: string): { chiave: string; nome: string }[] {
  const c = b.state.combattenti[cid];
  const pg = c?.rif.startsWith("pg:") ? Number(c.rif.slice(3)) : null;
  const suo = (f: NonNullable<ActiveStatus["finche_origine"]>) => f.cb === cid || (pg != null && f.chi?.pg_id === pg);
  const chiavi = new Set(Object.values(b.state.combattenti).flatMap((x) => x.status)
    .filter((s) => s.finche_origine && suo(s.finche_origine) && s.finche_origine.chiave).map((s) => s.finche_origine!.chiave!));
  // D190: ciò che applica un'abilità passiva (un'aura) non si smette
  return [...chiavi].filter((k) => c?.abilita.find((a) => a.id === k)?.tipo !== "passiva")
    .map((k) => ({ chiave: k, nome: c?.abilita.find((a) => a.id === k)?.nome ?? k }));
}


/** Il portatore salvato dietro un combattente («pg:1», «npc:3», «creatura:7»), per «Rivela a…» (D354 passo 5). */
function datoDi(c: Combatant): RifPortatore | null {
  if (c.creatura_id != null) return { tipo: "creatura", id: c.creatura_id };  // il rif è "creatura:‹origine›:‹n›"
  const m = /^(pg|npc):(\d+)$/.exec(c.rif);
  return m ? { tipo: m[1] as "pg" | "npc", id: Number(m[2]) } : null;
}

/** D508: il Master fa di un esemplare un PNG dell'archivio (nome, livello, statistiche e abilità, ferite, status). */
function DiventaPng({ nome, onConferma }: { nome: string; onConferma: (nome?: string) => unknown }) {
  const [aperto, setAperto] = useState(false);
  const [n, setN] = useState(nome);
  if (!aperto) return <button type="button" className="btn ghost" title="Diventa un PNG dell'archivio con tutto ciò che ha; l'esemplare esce dall'incontro. «Annulla» non torna indietro oltre questo punto."
    onClick={() => { setN(nome); setAperto(true); }}>Diventa PNG</button>;
  return (
    <span className="row">
      <input className="input" aria-label="Nome del PNG" maxLength={100} value={n} onChange={(e) => setN(e.target.value)} />
      <button type="button" className="btn primary" disabled={!n.trim()} onClick={() => { setAperto(false); onConferma(n.trim() !== nome ? n.trim() : undefined); }}>Conferma</button>
      <button type="button" className="btn ghost" onClick={() => setAperto(false)}>No</button>
    </span>
  );
}

export function Scontro() {
  const toast = useToast();
  const { refreshChars } = useAppData();
  const [battle, setBattle] = useState<Battle | null | undefined>(undefined);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Scelta 5833: il pannello laterale (Dettaglio, Registro, Master) al posto dei riquadri che si aprivano sopra la pagina
  const [tab, setTab] = useState<"det" | "log" | "master">("det");
  const [focus, setFocus] = useState<string | null>(null);
  const [ultimo, setUltimo] = useState<{ tag: string; lines: string[]; bad?: boolean; gold?: boolean; reg: number } | null>(null);
  const regLen = useRef(0);
  const [sel, setSel] = useState<string[]>([]);
  const [actorPick, setActorPick] = useState<string | null>(null);
  const [chiuso, setChiuso] = useState<number | null>(null);
  const [chiudi, setChiudi] = useState(false);  // D503: «Chiudi scontro» chiede conferma nella pagina  // D408: lo scontro appena chiuso, per l'EXP e il bottino
  const mutations = useRef(0);
  // D354: con quale dei suoi PG guarda il giocatore (l'ultimo che ha agito o ha il turno); il server lo usa per la vista
  const come = useRef<string | null>(null);
  // D354 passo 5: il Master che «guarda come» un PG riceve lo scontro come lo vede lui (i comandi restano suoi)
  const guarda = useGuardaCome();
  const guardaRef = useRef<number | null>(guarda);
  guardaRef.current = guarda;
  const turnKey = battle ? `${battle.id}:${battle.state.round}:${battle.state.turno}` : "";
  useEffect(() => { setActorPick(null); setSel([]); }, [turnKey]);

  const load = useCallback(async () => {
    const seq = mutations.current;
    try {
      const r = await battleApi.active(come.current, guardaRef.current);
      if (seq === mutations.current) setBattle(r.scontro);
      setErr(null);
    } catch (e) { setErr(errorText(e)); }
  }, []);
  usePolling(load, 3000, [load]);
  useEffect(() => { load(); }, [guarda, load]);

  /** «Passa» (tavolo di gruppo del 16/12, rilievo 2): se intanto lo scontro è cambiato altrove (il Master ha corretto
   *  qualcosa: il server risponde 409) ma il turno è ancora lo stesso, si ripete con lo stato nuovo invece di perdere
   *  il clic. Se il turno è cambiato, l'errore resta: il turno l'ha chiuso qualcun altro. */
  async function passa(b: Battle): Promise<Battle> {
    try {
      return await battleApi.endTurn(b.id, b.version);
    } catch (e) {
      if (!(e instanceof ApiError) || e.status !== 409) throw e;
      const ora = (await battleApi.active(come.current, guardaRef.current)).scontro;
      const stesso = !!ora && ora.id === b.id && ora.state.round === b.state.round && ora.state.turno === b.state.turno;
      if (!stesso) throw e;
      return battleApi.endTurn(ora.id, ora.version);
    }
  }

  async function run(fn: () => Promise<Battle>) {
    mutations.current += 1;
    setBusy(true);
    try {
      const b = await fn();
      mutations.current += 1;
      setBattle(b.active ? b : null);
      if (guardaRef.current != null && b.active) load();  // la risposta di un comando è quella del Master: si rilegge come il PG
      const lines = resultLines(b);
      if (b.result && lines.length) {
        const tag = b.result.esito === "reazione" ? "REAZIONE" : "SCONTRO";
        const opts = { gold: b.result.esito === "reazione" };
        // a scontro chiuso la riga «Ultimo» sparisce: l'avviso aspetta che la pagina torni al suo riquadro
        if (b.active) toast(tag, lines, opts); else window.setTimeout(() => toast(tag, lines, opts), 0);
      }
      refreshChars();
      return b;
    } catch (e) {
      toast("SISTEMA", [errorText(e)], { bad: true });
      if (e instanceof ApiError && e.status === 409) load();
      return null;
    } finally { setBusy(false); }
  }

  if (err && battle === undefined) return <ErrorBox title="Scontro" message={err} action={<button type="button" className="btn" onClick={load}>Riprova</button>} />;
  if (battle === undefined) return <Loading text="Schieramento dei combattenti…" />;
  const chiusura = chiuso != null && (
    <ChiusuraScontro sid={chiuso} onDone={(m) => { setChiuso(null); refreshChars(); if (m.length) toast("SISTEMA", m, { gold: true }); }} />
  );
  if (battle === null) return <>{chiusura}<NoBattle onStarted={(b) => setBattle(b)} /></>;

  const b = battle;
  const st = b.state;
  const curId = st.ordine[st.turno];
  const cur = st.combattenti[curId];
  const myTurn = !!cur && b.mine.includes(curId);
  // Chi agisce: chi ha il turno se è mio (o per il Master); il Master può far agire un altro fuori turno
  const actorId = b.master ? (actorPick && st.combattenti[actorPick] ? actorPick : curId) : myTurn ? curId : null;
  const actor = actorId ? st.combattenti[actorId] : null;
  if (!b.master && actorId) come.current = actorId;
  const windows = st.in_attesa.filter((w) => w.tipo === "reazione");
  const canEnd = (b.master || myTurn) && !windows.length;

  regLen.current = st.registro.length;
  const focused = focus ? st.combattenti[focus] ?? null : null;
  // la riga «Ultimo»: l'avviso di questa pagina finché il registro non va avanti, poi l'ultima riga del registro
  const ultimoNode: ReactNode = ultimo && ultimo.reg === st.registro.length
    ? <><span className="label">Ultimo</span> <span className={ultimo.bad ? "bad" : ultimo.gold ? "gold" : undefined}>{ultimo.lines.join(" · ")}</span></>
    : st.registro.length > 0 ? <><span className="label">Ultimo</span> {st.registro[st.registro.length - 1].t}</> : null;
  const tabs: { k: "det" | "log" | "master"; label: string }[] = [
    { k: "det", label: "Dettaglio" }, { k: "log", label: "Registro" }, ...(b.master ? [{ k: "master" as const, label: "Master" }] : []),
  ];
  const tabOn = tab === "master" && !b.master ? "det" : tab;
  const inPiedi = (lato: string) => Object.values(st.combattenti).some((c) => c.lato === lato && c.vivo && !c.uscito);
  const finito = !inPiedi("nemici") ? "Nessun nemico in piedi" : !inPiedi("alleati") ? "Nessun alleato in piedi" : null;

  return (
    <div className="b1-root">
      <AvvisiNellaPagina onMsg={(tag, lines, opts) => setUltimo({ tag, lines, bad: opts?.bad, gold: opts?.gold, reg: regLen.current })} />
      <div className="b1-top">
        <span className="b1-round">Round {st.round}</span>
        <TurnStrip battle={b} />
        {/* rilievo 11 del 16/12: quando un lato non ha più nessuno in piedi, la chiusura si propone (la decide il Master) */}
        {/* D543: un improvvisato chiesto da un giocatore aspetta il Master: lo porta al pannello Master */}
        {b.master && (b.improvvisati ?? []).length > 0 && (
          <button type="button" className="btn primary b1-fine" onClick={() => setTab("master")}
            title="Gli incantesimi improvvisati che i giocatori chiedono di lanciare">Improvvisati: {(b.improvvisati ?? []).length}</button>
        )}
        {b.master && finito && (
          <button type="button" className="btn danger b1-fine" onClick={() => { setTab("master"); setChiudi(true); }}
            title={`${finito}: apre la conferma di chiusura nel pannello Master`}>Chiudi lo scontro</button>
        )}
      </div>
      <Pending battle={b} onInterrompi={b.master ? (cid) => { void run(() => battleApi.adjust(b.id, b.version, cid, { interrompi: true })); } : undefined} />

      <div className="b1-layout">
        <BattleB1 battle={b} busy={busy} actor={actor} sel={sel} setSel={setSel} canEnd={canEnd}
          onAct={(ab, tg, tiri, forza, nodi, grado, stordire, oggetto) => actor ? run(() => battleApi.act(b.id, b.version, actor.id, ab, tg, tiri, forza, nodi, grado, stordire, oggetto)).then((r) => { if (r) setSel([]); }) : Promise.resolve()}
          onStop={(ab) => { if (actor) run(() => battleApi.stopMaintained(b.id, b.version, actor.id, ab)); }}
          onImprovvisa={(d, tg, tiri, forza) => actor ? run(() => battleApi.actImp(b.id, b.version, actor.id, d, tg, tiri, forza)).then((r) => { if (r) setSel([]); }) : Promise.resolve()}
          onChiediImp={(d, tg) => actor ? run(() => battleApi.chiediImp(b.id, actor.id, d, tg)).then((r) => {
            if (r) { setSel([]); toast("SISTEMA", [`«${d.nome}»: richiesta mandata al Master.`]); }
          }) : Promise.resolve()}
          onEndTurn={() => run(() => passa(b))}
          onPet={(chiama, esemplareId, cid, oltre) => {
            if (!actor) return;
            run(() => (chiama ? battleApi.chiamaPet(b.id, b.version, actor.id, esemplareId, oltre)
              : battleApi.ritiraPet(b.id, b.version, actor.id, cid ?? "")));
          }}
          onStudio={(corpo) => { if (actor) run(() => (corpo ? battleApi.apriStudio(b.id, b.version, actor.id, corpo) : battleApi.chiudiStudio(b.id, b.version, actor.id))); }}
          focus={focused ? focused.id : null}
          onFocus={(id) => { setFocus((f) => (f === id && tabOn === "det" ? null : id)); setTab("det"); }}
          reazioni={windows.length ? windows.map((w) => (
            <ReactionPrompt key={w.id} battle={b} w={w} busy={busy} onReact={(f, a, ab, oggetto) => run(() => battleApi.react(b.id, b.version, f, a, ab, [], oggetto))} />
          )) : undefined}
          ultimo={ultimoNode} />

        <aside className="b1-win b1-panel" aria-label="Pannello dello scontro">
          <div className="b1-tabs" role="tablist" aria-label="Pannello dello scontro">
            {tabs.map((t) => (
              <button key={t.k} type="button" role="tab" className="b1-tab" aria-selected={tabOn === t.k} onClick={() => setTab(t.k)}>{t.label}</button>
            ))}
          </div>
          <div className="b1-panel-body scroll-y" role="tabpanel">
            {tabOn === "det" && (focused ? (
              <div className="b1-focus-in">
                <CombatantCard c={focused} current={focused.id === curId} selected={false} selectable={false}
                  showRes={b.master || focused.lato === "alleati"} master={b.master}
                  onAdjust={(patch) => run(() => battleApi.adjust(b.id, b.version, focused.id, patch))}
                  onLeave={b.master ? () => run(() => battleApi.esce(b.id, b.version, focused.id)) : undefined}
                  onStatus={b.master ? (body) => run(() => battleApi.mettiStatus(b.id, b.version, focused.id, body)) : undefined}
                  mantiene={mantenuteDa(b, focused.id)}
                  onSmetti={b.master || b.mine.includes(focused.id) ? (k) => run(() => battleApi.smetti(b.id, b.version, focused.id, k)) : undefined} />
                <div className="row">
                  {b.master && datoDi(focused) && <RivelaA dato={{ ...datoDi(focused)!, nome: focused.nome }} className="btn ghost" />}
                  {b.master && focused.creatura_id != null && !focused.evocazione && (
                    <DiventaPng nome={focused.nome} onConferma={(nome) => run(() => battleApi.diventaPng(b.id, b.version, focused.id, nome))} />
                  )}
                  <button type="button" className="btn ghost" onClick={() => setFocus(null)}>Chiudi</button>
                </div>
              </div>
            ) : <p className="xs muted">Tocca un combattente sul campo per vederne la scheda qui. Mentre scegli i bersagli, il tocco mira e non apre nulla.</p>)}
            {tabOn === "log" && <BattleLog battle={b} />}
            {tabOn === "master" && b.master && (
              <div className="stack" style={{ gap: 8 }}>
                <ImprovvisatiDaDecidere battle={b} onDecisa={() => { load(); refreshChars(); }} />
                <label className="small b1-field">
                  <span className="label">Fai agire</span>
                  <select className="input" value={actorId ?? ""} onChange={(e) => { setActorPick(e.target.value === curId ? null : e.target.value || null); setSel([]); }}>
                    {st.ordine.map((id) => st.combattenti[id] && (
                      <option key={id} value={id}>{st.combattenti[id].nome}{id === curId ? " (turno)" : ""}{st.combattenti[id].vivo ? "" : " · inerme"}</option>
                    ))}
                  </select>
                </label>
                <AddCombatants battle={b} busy={busy} onAdd={(body) => run(() => battleApi.add(b.id, b.version, body))} />
                <button type="button" className="btn ghost" disabled={busy || !b.can_undo} onClick={() => run(() => battleApi.undo(b.id, b.version))}>Annulla ultima azione</button>
                {/* D503: la conferma sta nella pagina, al posto del pulsante */}
                {chiudi ? (
                  <div className="stack" role="group" aria-label="Conferma la chiusura dello scontro" style={{ gap: 4 }}>
                    <span className="small">Chiudere lo scontro? Le risorse dei PG restano come sono ora.</span>
                    <div className="row">
                      <button type="button" className="btn danger" disabled={busy}
                        onClick={() => { setChiudi(false); run(() => battleApi.close(b.id, b.version)).then((r) => { if (r) setChiuso(r.id); }); }}>Sì, chiudi</button>
                      <button type="button" className="btn ghost" onClick={() => setChiudi(false)}>No</button>
                    </div>
                  </div>
                ) : <button type="button" className="btn danger" disabled={busy} onClick={() => setChiudi(true)}>Chiudi scontro</button>}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

/** Scelta 5833: mentre lo scontro è aperto, gli avvisi vanno nella riga «Ultimo» della conferma e non coprono i
    pulsanti. Montato solo con uno scontro in corso: senza, gli avvisi tornano al loro riquadro. */
function AvvisiNellaPagina({ onMsg }: { onMsg: ToastShow }) {
  const ref = useRef(onMsg);
  ref.current = onMsg;
  const stabile = useCallback<ToastShow>((tag, lines, opts) => ref.current(tag, lines, opts), []);
  useToastSink(stabile);
  return null;
}

function NoBattle({ onStarted }: { onStarted: (b: Battle) => void }) {
  const { user } = useAuth();
  if (user?.role !== "master") {
    return (
      <Win title="Scontro">
        <SysMsg lines={["Nessuno scontro in corso. Quando il Master ne avvia uno lo trovi qui."]} />
      </Win>
    );
  }
  return (
    <div className="stack">
      <Win title="Scontro a turni">
        <p className="small muted">Lo scontro a turni è facoltativo: serve per gli incontri preparati, come un boss. Per usare abilità e incantesimi durante il gioco non serve: c'è «Usa abilità» nel pannello combattimento della plancia.</p>
      </Win>
      <InAttesa onStarted={onStarted} />
      <StartBattle onStarted={onStarted} />
    </div>
  );
}

/** D706: gli scontri che una routine ha passato al tavolo mentre ce n'era un altro. Si aprono com'erano. */
function InAttesa({ onStarted }: { onStarted: (b: Battle) => void }) {
  const toast = useToast();
  const [lista, setLista] = useState<Awaited<ReturnType<typeof battleApi.inAttesa>>>([]);
  const [busy, setBusy] = useState(false);
  useEffect(() => { battleApi.inAttesa().then(setLista).catch((e) => toast("SCONTRO", [errorText(e)], { bad: true })); }, [toast]);
  if (!lista.length) return null;
  async function apri(id: number) {
    setBusy(true);
    try { onStarted(await battleApi.riprendi(id)); } catch (e) { toast("SCONTRO", [errorText(e)], { bad: true }); setBusy(false); }
  }
  return (
    <Win title="Da giocare">
      <p className="xs muted">Cominciati in una routine e passati al tavolo: riprendono da dov'erano.</p>
      {lista.map((s) => (
        <div key={s.id} className="row">
          <span className="small" style={{ minWidth: 0, overflowWrap: "anywhere" }}>{s.nome}{s.calendario ? ` · ${s.calendario}` : ""}</span>
          <span className="spacer" />
          <button type="button" className="btn primary xs" disabled={busy} onClick={() => void apri(s.id)}>Apri al tavolo</button>
        </div>
      ))}
    </Win>
  );
}
