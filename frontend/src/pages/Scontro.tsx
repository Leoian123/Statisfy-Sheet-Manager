/* Plancia di scontro (Master e giocatori) in stile JRPG a turni, vista laterale (BattleB1): ordine dei turni in alto,
   campo con nemici e gruppo, finestre di stato, comandi e sottomenu, conferma con anteprima del server.
   Registro e comandi del Master a scomparsa. Lo stato arriva dal server ogni 3 s (GET /api/scontri/attivo). */
import type { RifPortatore } from "../lib/portatori";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, errorText } from "../api/client";
import { battleApi, type ActiveStatus, type Battle, type Combatant } from "../api/scontri";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { BattleB1 } from "../components/combat/BattleB1";
import { AddCombatants, BattleLog, Pending, ReactionPrompt, StartBattle, TurnStrip, resultLines } from "../components/combat/BattleParts";
import { ChiusuraScontro } from "../components/combat/ChiusuraScontro";
import { CombatantCard } from "../components/combat/CombatantCard";
import { ErrorBox, Loading, SysMsg } from "../components/Status";
import { useToast } from "../components/Toast";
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
  const [showLog, setShowLog] = useState(false);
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

  async function run(fn: () => Promise<Battle>) {
    mutations.current += 1;
    setBusy(true);
    try {
      const b = await fn();
      mutations.current += 1;
      setBattle(b.active ? b : null);
      if (guardaRef.current != null && b.active) load();  // la risposta di un comando è quella del Master: si rilegge come il PG
      const lines = resultLines(b);
      if (b.result && lines.length) toast(b.result.esito === "reazione" ? "REAZIONE" : "SCONTRO", lines, { gold: b.result.esito === "reazione" });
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

  return (
    <div className="b1-root">
      <div className="b1-top">
        <span className="b1-round">Round {st.round}</span>
        <TurnStrip battle={b} />
        <span className="spacer" />
        <button type="button" className="btn ghost" aria-pressed={showLog} onClick={() => setShowLog((v) => !v)}>Registro</button>
        {b.master && (
          <details className="b1-menu">
            <summary className="btn ghost" aria-label="Comandi del Master">Master ▾</summary>
            <div className="b1-menu-pop">
              <label className="small">
                <span className="label">Fai agire</span>
                <select className="input" value={actorId ?? ""} onChange={(e) => { setActorPick(e.target.value === curId ? null : e.target.value || null); setSel([]); }}>
                  {st.ordine.map((id) => st.combattenti[id] && (
                    <option key={id} value={id}>{st.combattenti[id].nome}{id === curId ? " (turno)" : ""}{st.combattenti[id].vivo ? "" : " · a terra"}</option>
                  ))}
                </select>
              </label>
              <AddCombatants battle={b} busy={busy} onAdd={(body) => run(() => battleApi.add(b.id, b.version, body))} />
              <button type="button" className="btn ghost" disabled={busy || !b.can_undo} onClick={() => run(() => battleApi.undo(b.id, b.version))}>Annulla ultima azione</button>
              {/* D503: la conferma sta nella pagina, non nella finestra del browser */}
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
          </details>
        )}
      </div>
      <Pending battle={b} onInterrompi={b.master ? (cid) => { void run(() => battleApi.adjust(b.id, b.version, cid, { interrompi: true })); } : undefined} />

      {windows.map((w) => (
        <ReactionPrompt key={w.id} battle={b} w={w} busy={busy} onReact={(f, a, ab) => run(() => battleApi.react(b.id, b.version, f, a, ab))} />
      ))}

      <div className={`b1-layout${showLog ? " with-log" : ""}`}>
        <BattleB1 battle={b} busy={busy} actor={actor} sel={sel} setSel={setSel} canEnd={canEnd}
          onAct={(ab, tg, tiri, forza, nodi, grado, stordire) => actor ? run(() => battleApi.act(b.id, b.version, actor.id, ab, tg, tiri, forza, nodi, grado, stordire)).then((r) => { if (r) setSel([]); }) : Promise.resolve()}
          onStop={(ab) => { if (actor) run(() => battleApi.stopMaintained(b.id, b.version, actor.id, ab)); }}
          onImprovvisa={(d, tg, tiri, forza) => actor ? run(() => battleApi.actImp(b.id, b.version, actor.id, d, tg, tiri, forza)).then((r) => { if (r) setSel([]); }) : Promise.resolve()}
          onEndTurn={() => run(() => battleApi.endTurn(b.id, b.version))}
          onPet={(chiama, esemplareId, cid, oltre) => {
            if (!actor) return;
            run(() => (chiama ? battleApi.chiamaPet(b.id, b.version, actor.id, esemplareId, oltre)
              : battleApi.ritiraPet(b.id, b.version, actor.id, cid ?? "")));
          }}
          renderFocus={(c, close) => (
            <div className="b1-focus-in">
              <CombatantCard c={c} current={c.id === curId} selected={false} selectable={false}
                showRes={b.master || c.lato === "alleati"} master={b.master}
                onAdjust={(patch) => run(() => battleApi.adjust(b.id, b.version, c.id, patch))}
                onLeave={b.master ? () => run(() => battleApi.esce(b.id, b.version, c.id)) : undefined}
                onStatus={b.master ? (body) => run(() => battleApi.mettiStatus(b.id, b.version, c.id, body)) : undefined}
                mantiene={mantenuteDa(b, c.id)}
                onSmetti={b.master || b.mine.includes(c.id) ? (k) => run(() => battleApi.smetti(b.id, b.version, c.id, k)) : undefined} />
              <div className="row">
                {b.master && datoDi(c) && <RivelaA dato={{ ...datoDi(c)!, nome: c.nome }} className="btn ghost" />}
                {b.master && c.creatura_id != null && !c.evocazione && (
                  <DiventaPng nome={c.nome} onConferma={(nome) => run(() => battleApi.diventaPng(b.id, b.version, c.id, nome))} />
                )}
                <button type="button" className="btn ghost" onClick={close}>Chiudi</button>
              </div>
            </div>
          )} />
        {showLog && (
          <aside className="b1-log win" aria-label="Registro">
            <header className="win-h">Registro<span className="spacer" /><button type="button" className="btn ghost cb-mini" onClick={() => setShowLog(false)}>Chiudi</button></header>
            <div className="win-b"><BattleLog battle={b} /></div>
          </aside>
        )}
      </div>
      {!actor && cur && <p className="small muted">Turno di <b>{cur.nome}</b>: aspetta il tuo.</p>}
      {!showLog && st.registro.length > 0 && (
        <p className="xs muted b1-last"><span className="label">Ultimo</span> {st.registro[st.registro.length - 1].t}</p>
      )}
    </div>
  );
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
      <StartBattle onStarted={onStarted} />
    </div>
  );
}
