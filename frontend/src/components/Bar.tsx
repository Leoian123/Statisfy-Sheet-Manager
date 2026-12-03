import type { ResourceLook } from "../api/types";
import { n, nRes } from "../lib/format";
import { barColor } from "../lib/resources";

interface Props {
  /** barre che non sono risorse (esperienza): il colore viene dalla classe */
  kind?: "exp";
  /** barra di una risorsa: il colore della sua definizione (es. `var(--hp)`) */
  color?: string;
  label: string;
  cur: number;
  max: number;
  /** testo a destra al posto di "cur / max" */
  valueText?: string;
  /** come si mostra la risorsa: barra (predefinita) o contatore a tacche */
  look?: ResourceLook;
}

/** Oltre queste tacche un contatore non si legge più: la risorsa si mostra come barra. */
export const MAX_PIPS = 20;

/** La traccia di una risorsa: una barra che si riempie oppure, per le risorse «a tacche» con un massimo intero e
 *  piccolo, una tacca per ogni punto (piena se il punto c'è per intero). Stesso ruolo e stessi valori per i lettori
 *  di schermo. Il colore è quello di `--c`, come per `.bar-fill`. */
export function BarTrack({ label, cur, max, look }: { label: string; cur: number; max: number; look?: ResourceLook }) {
  const aria = { role: "progressbar", "aria-label": label, "aria-valuemin": 0, "aria-valuemax": Math.round(max), "aria-valuenow": Math.floor(cur + 1e-9) } as const;
  if (look === "tacche" && Number.isInteger(max) && max >= 1 && max <= MAX_PIPS) {
    const pieni = Math.max(0, Math.min(max, Math.floor(cur + 1e-9)));
    return (
      <div className="bar-pips" {...aria}>
        {Array.from({ length: max }, (_, i) => <span key={i} className={`bar-pip${i < pieni ? " on" : ""}`} />)}
      </div>
    );
  }
  const pct = max > 0 ? Math.max(0, Math.min(100, (cur / max) * 100)) : 0;
  return (
    <div className="bar-track" {...aria}>
      <div className="bar-fill" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function Bar({ kind, color, label, cur, max, valueText, look }: Props) {
  return (
    <div className={`bar${kind ? ` ${kind}` : ""}`} style={barColor(color)}>
      <div className="bar-top">
        <span className="label">{label}</span>
        <span className="num">{valueText ?? `${nRes(cur)} / ${n(max)}`}</span>
      </div>
      <BarTrack label={label} cur={cur} max={max} look={look} />
    </div>
  );
}
