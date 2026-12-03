/* HUD della Plancia di gioco: compatto e sticky sotto la barra in alto. Nome, una barra per ogni risorsa che il PG
   possiede (HP, MP, SP e le altre del catalogo, es. KI), turno e posizione. I dettagli (formule, scudo, effetti)
   stanno nei tooltip.
   D225: le risorse non si cambiano a mano dalla plancia. Un colpo si dà con un'abilità («Usa abilità», D224); un
   numero deciso al tavolo è una rettifica del Master (`Rettifica`, solo per lui). */
import type { Character } from "../api/types";
import { n, nRes } from "../lib/format";
import { barColor, resourcesFor } from "../lib/resources";
import { BarTrack } from "./Bar";
import { Rettifica } from "./Rettifica";
import { InlineError } from "./Status";

interface Props {
  c: Character;
  busy: boolean;
  error: string | null;
  positions: string[];
  onPosition: (p: string) => void;
  /** Solo il Master: la rettifica di una risorsa (D225), con la scheda che torna aggiornata. */
  master?: boolean;
  onRettifica?: (c: Character) => void;
}

export function PlayerHud({ c, busy, error, positions, onPosition, master = false, onRettifica }: Props) {
  const res = resourcesFor(c);
  const r = c.resources;
  // lo scudo è uno status addosso (flag `scudo`): si sommano quelli che il personaggio ha
  const shields = (c.status ?? []).filter((s) => s.flags?.includes("scudo") && Number(s.valore) > 0);
  const shield = shields.reduce((t, s) => t + Number(s.valore), 0);

  return (
    <section className="pg-hud" aria-label={`Stato di ${c.name}`}>
      <div className="pg-hud-top">
        <span className="pg-hud-id" title={`${c.name} · ${c.classe} · Livello ${n(c.level)} · EXP ${n(c.exp_pct)}%`}>
          <b className="pg-hud-name">{c.name}</b>
          <span className="xs muted pg-hud-sub">Lv {n(c.level)} · {c.classe || "senza classe"}</span>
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
        {master && <Rettifica portatore={{ tipo: "pg", id: c.id }} risorse={res.map((x) => ({ id: x.id, nome: x.short, cur: r[x.key] ?? x.max, max: x.max }))}
          onDone={(out) => out.character && onRettifica?.(out.character)} />}
      </div>
      <div className={`pg-hud-bars${res.length > 3 ? " has-4" : ""}`}>
        {res.map((x) => {
          const cur = r[x.key] ?? x.max;
          return (
            <div key={x.key} className={`pg-res bar${x.max > 0 && cur / x.max <= 0.25 ? " is-low" : ""}`} style={barColor(x.color)}>
              <div className="pg-res-mid" title={`${x.label}: ${nRes(cur)} / ${n(x.max)}`}>
                <div className="pg-res-t"><span className="label">{x.short}</span><span className="num">{nRes(cur)}<span className="muted">/{n(x.max)}</span></span></div>
                <BarTrack label={x.label} cur={cur} max={x.max} look={x.look} />
              </div>
            </div>
          );
        })}
      </div>
      {error && <div className="pg-hud-err"><InlineError message={error} /></div>}
    </section>
  );
}
