/* HUD della Plancia di gioco: compatto e sticky sotto la barra in alto. Nome, una barra per ogni risorsa che il PG
   possiede (HP, MP, SP e le altre del catalogo, es. KI) con −/+ rapidi sulla quantità, turno e posizione.
   I dettagli (formule, scudo, effetti) stanno nei tooltip.
   HP: − = Danno (consuma prima gli scudi), + = Cura. Le altre: − = Spendi, + = Recupera (riporta la risorsa verso il
   massimo: non è un'azione di combattimento e non va nel registro). */
import type { Character } from "../api/types";
import { n, nRes } from "../lib/format";
import { barColor, resourcesFor } from "../lib/resources";
import { BarTrack } from "./Bar";
import { InlineError } from "./Status";

interface Props {
  c: Character;
  amt: string;
  setAmt: (v: string) => void;
  busy: boolean;
  error: string | null;
  positions: string[];
  onAction: (type: "damage" | "heal") => void;
  /** spendi / recupera una risorsa posseduta, per id del catalogo */
  onSpend: (risorsaId: number) => void;
  onRestore: (risorsaId: number) => void;
  onPosition: (p: string) => void;
}

export function PlayerHud({ c, amt, setAmt, busy, error, positions, onAction, onSpend, onRestore, onPosition }: Props) {
  const res = resourcesFor(c);
  const r = c.resources;
  const amount = Math.floor(Number(amt));
  const ok = Number.isFinite(amount) && amount > 0;
  // lo scudo è uno status addosso (flag `scudo`): si sommano quelli che il personaggio ha
  const shields = (c.status ?? []).filter((s) => s.flags?.includes("scudo") && Number(s.valore) > 0);
  const shield = shields.reduce((t, s) => t + Number(s.valore), 0);
  const q = ok ? n(amount) : "…";

  return (
    <section className="pg-hud" aria-label={`Stato di ${c.name}`}>
      <div className="pg-hud-top">
        <span className="pg-hud-id" title={`${c.name} · ${c.classe} · Livello ${n(c.level)} · EXP ${n(c.exp_pct)}%`}>
          <b className="pg-hud-name">{c.name}</b>
          <span className="xs muted pg-hud-sub">Lv {n(c.level)} · {c.classe}</span>
        </span>
        <span className="chip violet num" title="Turno di combattimento">T{n(c.combat.turn)}</span>
        {shield > 0 && <span className="chip good pg-hud-shield" title={`${shields.map((s) => s.nome).join(", ")}: assorbe ancora ${nRes(shield)} danni`}>⛨ {nRes(shield)}</span>}
        <label className="pg-hud-pos">
          <span className="sr-only">Posizione</span>
          <select className="input" value={c.combat.position} disabled={busy} title="Posizione" onChange={(e) => onPosition(e.target.value)}>
            {!positions.includes(c.combat.position) && <option value={c.combat.position}>{c.combat.position}</option>}
            {positions.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </label>
        <label className="pg-hud-amt" title="Quantità per i −/+ e per le azioni di combattimento">
          <span className="xs muted">Q.tà</span>
          <input className="input num" type="number" min={1} inputMode="numeric" value={amt} onChange={(e) => setAmt(e.target.value)}
            aria-label="Quantità" aria-invalid={!ok || undefined} />
        </label>
      </div>
      <div className={`pg-hud-bars${res.length > 3 ? " has-4" : ""}`}>
        {res.map((x) => {
          const cur = r[x.key] ?? x.max;
          const minus = x.isHp ? `Danno ${q} (prima gli scudi)` : `Spendi ${q} ${x.short}`;
          const plus = x.isHp ? `Cura ${q} HP` : `Recupera ${q} ${x.short} (fino al massimo, non registrato)`;
          return (
            <div key={x.key} className={`pg-res bar${x.max > 0 && cur / x.max <= 0.25 ? " is-low" : ""}`} style={barColor(x.color)}>
              <button type="button" className="pg-res-btn" disabled={busy || !ok} aria-label={minus} title={minus}
                onClick={() => (x.isHp ? onAction("damage") : onSpend(x.id))}>−</button>
              <div className="pg-res-mid" title={`${x.label}: ${nRes(cur)} / ${n(x.max)}`}>
                <div className="pg-res-t"><span className="label">{x.short}</span><span className="num">{nRes(cur)}<span className="muted">/{n(x.max)}</span></span></div>
                <BarTrack label={x.label} cur={cur} max={x.max} look={x.look} />
              </div>
              <button type="button" className="pg-res-btn" disabled={busy || !ok || cur >= x.max} aria-label={plus} title={plus}
                onClick={() => (x.isHp ? onAction("heal") : onRestore(x.id))}>+</button>
            </div>
          );
        })}
      </div>
      {error && <div className="pg-hud-err"><InlineError message={error} /></div>}
    </section>
  );
}
