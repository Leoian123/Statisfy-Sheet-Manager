/* Scheda compatta di un combattente: vita (con scudo), risorse, status (dettagli al passaggio del mouse),
   ciò che mantiene, posizione. Selezionabile come bersaglio; il Master può correggerne i valori. */
import { useState } from "react";
import { combatantResources, vitaPct, vitaTesto, type ActiveStatus, type AdjustPatch, type Combatant } from "../../api/scontri";
import { nRes } from "../../lib/format";
import { chiaveUso, nomeDiUso } from "../../lib/paradigma";
import { quantiUsi, usiInRicarica } from "../../lib/ricariche";
import { barColor } from "../../lib/resources";
import { BarTrack } from "../Bar";

export const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");
const pct = (a: number, b: number) => (b > 0 ? Math.max(0, Math.min(100, (a / b) * 100)) : 0);

export function shieldOf(c: Combatant): number {
  return c.status.filter((s) => s.mod?.scudo).reduce((t, s) => t + (Number(s.valore) || 0), 0);
}

export function statusText(s: ActiveStatus): string {
  const parts = [s.nome];
  if (s.stack > 1) parts.push(`×${s.stack}`);
  if (s.valore && !s.mod?.scudo) parts.push(s.mod?.tick_danno || s.mod?.tick_cura ? `${ni(s.valore)}/turno` : `${ni(s.valore)}%`);
  if (s.stat) parts.push(s.stat);
  return parts.join(" ");
}

function StatusChip({ s }: { s: ActiveStatus }) {
  const tip = `${s.nome}${s.finche_origine ? " · finché chi lo applica lo mantiene"
    : s.turni ? ` · ${s.turni} ${s.turni === 1 ? "turno" : "turni"}` : " · finché non viene rimosso"}`
    + (s.mod?.scudo ? ` · assorbe ${ni(s.valore)}` : "")
    + (s.nascosto ? " · nascosto al giocatore" : "");
  return (
    <span className={`chip cb-st ${s.polarita === "buono" ? "good" : "bad"}${s.nascosto ? " cb-st-hidden" : ""}`} title={tip}>
      {statusText(s)}{s.nascosto ? <small aria-label="nascosto al giocatore">◌</small> : null}{s.turni ? <small>{s.turni}t</small> : null}
    </span>
  );
}

interface Props {
  c: Combatant;
  current: boolean;
  selected: boolean;
  selectable: boolean;
  onToggle?: () => void;
  showRes: boolean;
  master: boolean;
  onAdjust?: (patch: AdjustPatch) => void;
  /** D126: il Master lo fa uscire dallo scontro */
  onLeave?: () => void;
  /** D124: le abilità con cui mantiene degli status ({chiave, nome}) e come smettere (chi lo controlla) */
  mantiene?: { chiave: string; nome: string }[];
  onSmetti?: (chiave: string) => void;
}

export function CombatantCard({ c, current, selected, selectable, onToggle, showRes, master, onAdjust, onLeave, mantiene, onSmetti }: Props) {
  const [edit, setEdit] = useState(false);
  const [hp, setHp] = useState("");
  const sh = shieldOf(c);
  const ally = c.lato === "alleati";
  return (
    <div className={`cb-card${current ? " is-cur" : ""}${selected ? " is-sel" : ""}${c.vivo ? "" : " is-down"}${ally ? " ally" : " foe"}`}>
      <div className="cb-card-h">
        <b className="cb-name">{current && <span className="cb-cur" aria-label="Turno attuale">▶</span>}{c.nome}</b>
        {c.evocazione && <span className="chip muted xs">evocazione{c.evocazione.turni ? ` · ${c.evocazione.turni}t` : ""}</span>}
        {!c.vivo && <span className="chip bad xs">a terra</span>}
        {c.uscito && <span className="chip muted xs" title="È uscito dallo scontro: non è più insieme agli altri combattenti">uscito</span>}
        <span className="spacer" />
        {selectable && c.vivo && (
          <button type="button" className={`btn cb-pick${selected ? " primary" : ""}`} aria-pressed={selected} onClick={onToggle}>
            {selected ? "✓ Bersaglio" : "Bersaglio"}
          </button>
        )}
      </div>
      <div className="cb-res" title={`${vitaTesto(c, nRes)}${sh ? ` · scudo ${nRes(sh)}` : ""}`}>
        <span className="cb-res-l">HP</span>
        <div className="bar-track"><div className="cb-fill hp" style={{ width: `${vitaPct(c)}%` }} /></div>
        <span className="mono xs">{c.hp != null ? nRes(c.hp) : c.stato_vita ?? "?"}{sh ? <span className="cb-sh"> +{nRes(sh)}</span> : null}</span>
      </div>
      {/* Una barra per ogni altra risorsa che possiede (MP, SP, KI…): nome e colore dalla definizione */}
      {showRes && combatantResources(c).filter((r) => r.codice !== "HP" && r.max > 0).map((r) => (
        <div className="cb-res" key={r.codice} title={`${r.nome} ${nRes(r.cur)} / ${ni(r.max)}`}>
          <span className="cb-res-l">{r.codice}</span>
          {r.aspetto === "tacche"
            ? <span style={barColor(r.colore)}><BarTrack label={r.nome} cur={r.cur} max={r.max} look="tacche" /></span>
            : <div className="bar-track"><div className="cb-fill" style={{ width: `${pct(r.cur, r.max)}%`, background: r.colore }} /></div>}
          <span className="mono xs">{nRes(r.cur)}</span>
        </div>
      ))}
      {(c.status.length > 0 || c.mantenuti.length > 0) && (
        <div className="cb-sts">
          {c.status.filter((s) => !s.mod?.scudo).map((s, i) => <StatusChip key={`${s.nome}-${i}`} s={s} />)}
          {c.mantenuti.map((m) => <span key={m.abilita} className="chip violet cb-st" title={`Mantiene ${m.nome ?? m.abilita} da ${m.turni} turni`}>↻ {m.nome ?? m.abilita}</span>)}
        </div>
      )}
      {onSmetti && (mantiene ?? []).length > 0 && (
        <div className="cb-sts">
          {(mantiene ?? []).map((m) => (
            <button key={m.chiave} type="button" className="btn ghost cb-mini" onClick={() => onSmetti(m.chiave)}
              title={`${c.nome} smette di mantenere gli status di «${m.nome}»: si tolgono da tutti`}>Smetti: {m.nome}</button>
          ))}
        </div>
      )}
      <div className="cb-meta xs muted">
        <span>{c.posizione}</span>
        {c.iniziativa != null && <span title="Iniziativa">ini {c.iniziativa}</span>}
        {Object.entries(c.cooldown).map(([k, v]) => {
          // D97: la ricarica di un'abilità che il combattente non ha più resta e scorre, ma non si mostra
          const a = c.abilita.find((x) => chiaveUso(x) === k && x.tipo !== "passiva");
          if (!a) return null;
          const restano = usiInRicarica(a, true);  // D96: mentre scorre possono restare usi
          return <span key={k} title={`${nomeDiUso(c.abilita, k)}: ricarica, ${v} ${v === 1 ? "turno" : "turni"}${restano ? `. Restano ${quantiUsi(restano)}.` : ""}`}>⏳ {nomeDiUso(c.abilita, k)} {v}{restano ? ` · ${quantiUsi(restano)}` : ""}</span>;
        })}
        {master && onAdjust && (
          <button type="button" className="btn ghost cb-mini" onClick={() => setEdit((e) => !e)} aria-expanded={edit}>Correggi</button>
        )}
      </div>
      {edit && master && onAdjust && (
        <div className="cb-adj">
          <label className="cb-sr" htmlFor={`adj-${c.id}`}>Vita di {c.nome}</label>
          <input id={`adj-${c.id}`} className="input num" type="number" inputMode="numeric" min={0} placeholder={nRes(c.hp)}
            value={hp} onChange={(e) => setHp(e.target.value)} />
          <button type="button" className="btn" disabled={hp === ""} onClick={() => { onAdjust({ hp: Math.max(0, Number(hp)) }); setHp(""); }}>Imposta HP</button>
          <button type="button" className="btn" onClick={() => onAdjust({ vivo: !c.vivo })}>{c.vivo ? "A terra" : "Rialza"}</button>
          {onLeave && !c.uscito && <button type="button" className="btn"
            title="Fuga o uscita: non è più insieme agli altri combattenti; ciò che manteneva su di loro finisce, e perde ciò che loro mantenevano su di lui"
            onClick={() => { if (window.confirm(`${c.nome} esce dallo scontro?`)) onLeave(); }}>Esce dallo scontro</button>}
          {c.status.map((s, i) => (
            <button key={`${s.nome}-r${i}`} type="button" className="btn ghost" onClick={() => onAdjust(s.istanza != null ? { rimuovi_istanza: s.istanza } : { remove_status: s.nome })}>Togli {s.nome}</button>
          ))}
        </div>
      )}
    </div>
  );
}
