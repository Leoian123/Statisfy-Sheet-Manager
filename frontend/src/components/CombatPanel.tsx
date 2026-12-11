/* Sezione "Combattimento" della Plancia di gioco (ex pagina Combattimento), con progressive disclosure:
   chiusa quando non serve (una riga di riepilogo), si apre da sola quando il combattimento è in corso.
   Dentro: «Usa abilità» (il gesto unico, D224: stima e applica, anche gli oggetti), status addosso, cooldown,
   Fine turno, Nuovo scontro, Morte con conferma e valori di combattimento. Barre, turno e posizione stanno nell'HUD;
   il registro è quello unico della plancia. D225: niente «Danno», «Cura», «Spendi» a mano: un colpo si dà con
   un'abilità, un numero deciso al tavolo è una rettifica del Master. */
import { useState } from "react";
import { api } from "../api/client";
import type { Character, Death } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { durataStatus } from "../api/status";
import { durataCirca, n, nDelta, nRes, plural } from "../lib/format";
import { resourcesFor } from "../lib/resources";
import { DerivedRow } from "./DerivedRow";
import { StatusAddosso } from "./StatusAddosso";
import { Gesto } from "./combat/Gesto";
import { regolaTesto } from "../lib/vocabolari";

const COMBAT_KEYS = ["iniziativa", "attacchi", "precisione", "evasione", "critico", "blocco", "difesa", "difesaMag", "moltFis", "moltMag"];

interface Props {
  c: Character;
  busy: boolean;
  apply: (fn: () => Promise<Character>) => Promise<Character | undefined>;
  onDied: () => void;
  open: boolean;
  /** Assente = sezione sempre aperta (telefono: ci si arriva dal selettore di sezione). */
  onToggle?: () => void;
  /** D503: il round dello scontro in corso in cui il PG combatte; null = nessuno scontro (il riepilogo non dice un turno) */
  roundScontro?: number | null;
}

type DeathMsg = { death: Death; from: { level: number; exp: number }; to: { level: number; exp: number }; respawn: string };

export function CombatPanel({ c, busy, apply, onDied, open, onToggle, roundScontro = null }: Props) {
  const { user } = useAuth();
  const [deathOpen, setDeathOpen] = useState(false);
  const [hubris, setHubris] = useState(false);
  const [respawn, setRespawn] = useState<"checkpoint" | "here">("checkpoint");
  const [deathMsg, setDeathMsg] = useState<DeathMsg | null>(null);

  // D531: nello scontro il turno di chi gioca lo fa passare lo scontro; la morte la segna il Master
  const master = user?.role === "master";
  const fermoNelloScontro = !master && !c.ubiquita && roundScontro != null;

  const r = c.resources;
  const res = resourcesFor(c);
  const perTurn = res.filter((x) => x.turno != null);      // quelle che a fine turno si rigenerano
  const cds = c.combat.cooldowns;

  async function die() {
    const from = { level: c.level, exp: c.exp_pct };
    const out = await apply(() => api.death(c.id, hubris, respawn));
    if (!out) return;
    if (out.death) setDeathMsg({ death: out.death, from, to: { level: out.level, exp: out.exp_pct }, respawn });
    setDeathOpen(false);
    setHubris(false);
    onDied();
  }

  // D503: il riepilogo dice un turno solo durante uno scontro (il suo round); il contatore della plancia resta accanto
  // a «Fine turno», dentro la sezione
  const summary = [
    roundScontro != null ? `Scontro · round ${n(roundScontro)}` : "",
    c.status?.length ? `${n(c.status.length)} status` : "",
    cds.length ? `${n(cds.length)} in ricarica` : "",
  ].filter(Boolean).join(" · ");

  return (
    <section className={`win pg-combat${open ? " is-open" : ""}`} data-sec="combattimento" aria-labelledby="pg-cb-h">
      <header className="win-h pg-combat-h">
        {onToggle ? (
          <button type="button" className="pg-disclose" aria-expanded={open} aria-controls="pg-cb-body" id="pg-cb-h" onClick={onToggle}
            title={open ? "Chiudi la sezione (la scelta resta ricordata)" : "Apri la sezione"}>
            <span>Combattimento</span>
            <span className="pg-disclose-sum xs muted">{summary}</span>
            <span className="pg-caret" aria-hidden="true">▾</span>
          </button>
        ) : (
          <span className="pg-disclose" id="pg-cb-h"><span>Combattimento</span><span className="pg-disclose-sum xs muted">{summary}</span></span>
        )}
      </header>
      <div className="pg-ua"><Gesto chi={{ tipo: "pg", id: c.id }} master={user?.role === "master"} busy={busy} apply={apply}
        ver={JSON.stringify([c.resources, c.combat.cooldowns, c.combat.position])} /></div>
      <div className="win-b pg-combat-body" id="pg-cb-body" hidden={!open}>
        <p className="footnote">
          Un colpo si dà con «Usa abilità»; un numero deciso al tavolo lo rettifica il Master.{res.some((x) => x.isHp && x.turno == null) && " HP non si rigenerano in combattimento."}
          {perTurn.length > 0 && <> A fine turno: {perTurn.map((x) => `${x.short} ${nDelta(x.turno)}`).join(", ")}.</>}
        </p>

        <StatusAddosso c={c} busy={busy} master={user?.role === "master"} apply={apply} />

        <div className="stack" style={{ gap: 6 }}>
          <span className="label">Cooldown</span>
          {cds.length ? (
            <ul className="lu-list pg-list">{cds.map((cd, i) => (
              <li key={cd.abilita_id ?? `m${i}`} title={cd.lunga ? "Ricarica in tempo di gioco: scala quando per il personaggio passa il tempo (riposo, viaggio, turni), non con «Nuovo scontro»" : undefined}>
                <span className="small pg-list-txt">{cd.name}</span>
                <span className="lu-turns">{cd.lunga ? durataCirca(cd.secondi ?? cd.turns * 6) : `${n(cd.turns)} ${plural(cd.turns, "turno", "turni")}`}</span></li>
            ))}</ul>
          ) : <p className="small muted">Nessuna abilità in ricarica.</p>}
        </div>

        <div className="row">
          <button type="button" className="btn primary" disabled={busy || fermoNelloScontro} onClick={() => apply(() => api.endTurn(c.id))}
            title={fermoNelloScontro ? "Sei in uno scontro: il turno lo fa passare lo scontro" : undefined}>Fine turno</button>
          <span className="small muted">Turno {n(c.combat.turn)}</span>
          <span className="spacer" />
          <button type="button" className="btn ghost" disabled={busy || fermoNelloScontro} onClick={() => { setDeathMsg(null); apply(() => api.resetCombat(c.id)); }}
            title={fermoNelloScontro ? "Sei in uno scontro: le ricariche le consuma lo scontro" : "Turno 1, cooldown e registro del combattimento svuotati. Gli status addosso restano: scadono con il tempo"}>Nuovo scontro</button>
        </div>

        <div className="lu-sep" />
        {deathMsg && (
          <div className={`sysmsg anim-in${deathMsg.death.protected ? "" : " gold"}`} role="status">
            <span className="tag">[SISTEMA] Sei morto.</span>
            {deathMsg.death.protected ? (
              <span>Livello {n(deathMsg.from.level)} protetto: nessuna perdita di livello.</span>
            ) : (
              <>
                <span>Perdita: −{deathMsg.death.lost.toLocaleString("it-IT")} livelli.</span>
                <span>Livello {n(deathMsg.from.level)} · {n(deathMsg.from.exp)}% → {n(deathMsg.to.level)} · {n(deathMsg.to.exp)}%.</span>
                {(deathMsg.death.status ?? []).length ? (
                  <span title="Sono status addosso al personaggio: li trovi in «Status addosso». Per ora si applicano a mano: agiranno da soli sui numeri quando arriveranno i modificatori.">
                    Status ricevuti:{" "}
                    {deathMsg.death.status!.map((s, i) => (
                      <span key={s.id}>{i ? " " : ""}<span className={`chip ${s.polarita === "buono" ? "good" : "bad"}`}
                        title={s.descrizione}>{s.nome}{(s.stack ?? 1) > 1 ? ` ×${s.stack}` : ""}</span> {s.descrizione.replace(/\.$/, "")}{s.durata_s != null ? ` per ${durataStatus(s.durata_s)}` : ""}.</span>
                    ))}
                  </span>
                ) : (
                  <>
                    {deathMsg.death.malus && <span>Malus: {deathMsg.death.malus}.</span>}
                    {deathMsg.death.bonus && <span>Bonus: {deathMsg.death.bonus}.</span>}
                  </>
                )}
              </>
            )}
            {(deathMsg.death.persi ?? []).length > 0 && <span>Status persi: {deathMsg.death.persi!.join(", ")}.</span>}
            <span>{deathMsg.respawn === "checkpoint"
              ? `Rinascita al checkpoint: ${res.map((x) => `${x.short} ${nRes(r[x.key] ?? 0)}`).join(" · ")}.`
              : "Rinascita sul posto: 1 HP."}</span>
            <div className="row" style={{ marginTop: 6 }}><button type="button" className="btn ghost" onClick={() => setDeathMsg(null)}>Chiudi</button></div>
          </div>
        )}
        {!master ? null : deathOpen ? (
          <div className="lu-death anim-in" role="group" aria-labelledby="pg-death-t">
            <span className="lu-title" id="pg-death-t">Confermi la morte di {c.name}?</span>
            <span className="small mono">
              Livello {n(c.level)} · {n(c.exp_pct)}%. Penalità: −{regolaTesto("morte_livelli_persi")} livelli (−{regolaTesto("morte_livelli_persi_tracotanza")} per Hubris); fino al livello {regolaTesto("morte_livello_protetto")} non si perde nulla. Si perdono gli status addosso, tranne quelli che resistono alla morte. L'esito lo calcola il server.
            </span>
            <label className="lu-check small" htmlFor="pg-hubris">
              <input type="checkbox" id="pg-hubris" checked={hubris} onChange={(e) => setHubris(e.target.checked)} /> Morte per Hubris (−{regolaTesto("morte_livelli_persi_tracotanza")} livelli invece di −{regolaTesto("morte_livelli_persi")})
            </label>
            <div className="field"><label className="label" htmlFor="pg-respawn">Rinascita</label>
              <select className="input" id="pg-respawn" value={respawn} onChange={(e) => setRespawn(e.target.value as "checkpoint" | "here")}>
                <option value="checkpoint">Al checkpoint — risorse al {regolaTesto("morte_rinascita_checkpoint")}%</option>
                <option value="here">Sul posto — {regolaTesto("morte_rinascita_sul_posto")} HP</option>
              </select></div>
            <div className="row">
              <button type="button" className="btn danger" disabled={busy} onClick={die}>Conferma morte</button>
              <button type="button" className="btn ghost" onClick={() => { setDeathOpen(false); setHubris(false); }}>Annulla</button>
            </div>
          </div>
        ) : (
          <div className="row">
            <button type="button" className="btn danger" onClick={() => { setDeathOpen(true); setDeathMsg(null); }}>Morte del personaggio</button>
            <span className="xs muted">I livelli 1–2 sono protetti.</span>
          </div>
        )}

        <details className="pg-cs">
          <summary className="label">Valori di combattimento</summary>
          <div className="lu-cs">
            {COMBAT_KEYS.map((k) => c.derived.find((d) => d.key === k)).filter((d) => !!d).map((d) => <DerivedRow key={d!.key} d={d!} />)}
          </div>
          <p className="footnote">Passa sopra un valore per vedere la formula. In oro i valori con bonus degli oggetti.</p>
        </details>
      </div>
    </section>
  );
}
