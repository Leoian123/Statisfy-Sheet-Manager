/* Scheda compatta di un combattente: vita (con scudo), risorse, status (dettagli al passaggio del mouse),
   ciò che mantiene, posizione. Selezionabile come bersaglio; il Master può correggerne i valori. */
import { useState } from "react";
import { combatantResources, vitaPct, vitaTesto, type ActiveStatus, type AdjustPatch, type Combatant, type StatusScontro } from "../../api/scontri";
import { durataStatus, statusApi, type StatusDef } from "../../api/status";
import { nRes } from "../../lib/format";
import { chiaveUso, nomeDiUso } from "../../lib/paradigma";
import { quantiUsi, usiInRicarica } from "../../lib/ricariche";
import { barColor } from "../../lib/resources";
import { BarTrack } from "../Bar";
import { regola, turnoSecondi } from "../../lib/vocabolari";

export const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");
const pct = (a: number, b: number) => (b > 0 ? Math.max(0, Math.min(100, (a / b) * 100)) : 0);

export function shieldOf(c: Combatant): number {
  return c.status.filter((s) => s.mod?.scudo).reduce((t, s) => t + (Number(s.valore) || 0), 0);
}

/** D503: il numero dell'ordine è il tiro d'iniziativa (Iniziativa della scheda + d20), non l'Iniziativa della scheda. */
export function tiroIniziativa(c: Combatant): string {
  if (c.iniziativa == null) return "Tiro d'iniziativa";
  const d = c.iniziativa_dado;
  return d != null
    ? `Tiro d'iniziativa ${c.iniziativa} = Iniziativa della scheda (circa ${ni(c.iniziativa - d)}) + d${regola("iniziativa_dado")} ${d}: decide l'ordine dei turni`
    : `Tiro d'iniziativa ${c.iniziativa}: decide l'ordine dei turni`;
}

export function statusText(s: ActiveStatus): string {
  const parts = [s.nome];
  if (s.stack > 1) parts.push(`×${s.stack}`);
  if (s.valore && !s.mod?.scudo) parts.push(s.mod?.tick_danno || s.mod?.tick_cura ? `${ni(s.valore)}${s.mod.tick_percento ? "%" : ""}/turno` : `${ni(s.valore)}%`);
  if (s.stat) parts.push(s.stat);
  return parts.join(" ");
}

/** D503: la durata di uno status come la dice la plancia (il server la manda già scritta: «60 min», «3 turni»). */
export function durataChip(s: ActiveStatus): string {
  if (s.finche_origine) return "finché chi lo applica lo mantiene";
  return s.durata ?? (s.durata_s != null ? durataStatus(s.durata_s) : s.turni ? `${s.turni} ${s.turni === 1 ? "turno" : "turni"}` : "finché non viene rimosso");
}

/** Il dettaglio di uno status: durata, ciò che fa in numeri (D503), scudo, se è nascosto. */
export function statusTip(s: ActiveStatus): string {
  return [`${s.nome} · ${durataChip(s)}`,
    (s.effetti ?? []).length ? `Effetto: ${s.effetti!.join(", ")}` : "",
    s.mod?.scudo ? `Assorbe ${ni(s.valore)}` : "",
    s.nascosto ? "Nascosto al giocatore" : ""].filter(Boolean).join("\n");
}

/** D503: il chip si apre al clic (anche sul telefono, dove il passaggio del mouse non c'è) e mostra il dettaglio. */
function StatusChip({ s }: { s: ActiveStatus }) {
  const [aperto, setAperto] = useState(false);
  const corta = !s.finche_origine && (s.durata ?? (s.turni ? `${s.turni}t` : ""));
  return (
    <span className="cb-st-wrap">
      <button type="button" className={`chip cb-st ${s.polarita === "buono" ? "good" : "bad"}${s.nascosto ? " cb-st-hidden" : ""}`}
        title={statusTip(s)} aria-expanded={aperto} onClick={() => setAperto((a) => !a)}>
        {statusText(s)}{s.nascosto ? <small aria-label="nascosto al giocatore">◌</small> : null}{corta ? <small>{corta}</small> : null}
      </button>
      {aperto && <span className="xs cb-st-det" role="note">{statusTip(s).split("\n").join(" · ")}</span>}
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
  /** D502: il Master gli mette uno status del catalogo */
  onStatus?: (body: StatusScontro) => unknown;
}

export function CombatantCard({ c, current, selected, selectable, onToggle, showRes, master, onAdjust, onLeave, mantiene, onSmetti, onStatus }: Props) {
  const [edit, setEdit] = useState(false);
  const [hp, setHp] = useState("");
  // D550: il motivo facoltativo della correzione; vale per la prossima e poi si svuota
  const [motivo, setMotivo] = useState("");
  const correggi = (patch: AdjustPatch) => {
    onAdjust?.(motivo.trim() ? { ...patch, motivo: motivo.trim() } : patch);
    setMotivo("");
  };
  const [esce, setEsce] = useState(false);
  const sh = shieldOf(c);
  const ally = c.lato === "alleati";
  return (
    <div className={`cb-card${current ? " is-cur" : ""}${selected ? " is-sel" : ""}${c.vivo ? "" : " is-down"}${ally ? " ally" : " foe"}`}>
      <div className="cb-card-h">
        <b className="cb-name">{current && <span className="cb-cur" aria-label="Turno attuale">▶</span>}{c.nome}</b>
        {c.evocazione && <span className="chip muted xs">evocazione{c.evocazione.turni ? ` · ${c.evocazione.turni}t` : ""}</span>}
        {!c.vivo && <span className="chip bad xs">inerme</span>}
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
        {c.iniziativa != null && <span title={tiroIniziativa(c)}>tiro ini {c.iniziativa}</span>}
        {Object.entries(c.cooldown).map(([k, v]) => {
          // D97: la ricarica di un'abilità che il combattente non ha più resta e scorre, ma non si mostra
          const a = c.abilita.find((x) => chiaveUso(x) === k && x.tipo !== "passiva");
          if (!a) return null;
          const restano = usiInRicarica(a, true);  // D96: mentre scorre possono restare usi
          return <span key={k} title={`${nomeDiUso(c.abilita, k)}: ricarica, ${v} ${v === 1 ? "turno" : "turni"}${restano ? `. ${restano === 1 ? "Resta" : "Restano"} ${quantiUsi(restano)}.` : ""}`}>⏳ {nomeDiUso(c.abilita, k)} {v}{restano ? ` · ${quantiUsi(restano)}` : ""}</span>;
        })}
        {master && onAdjust && (
          <button type="button" className="btn ghost cb-mini" onClick={() => setEdit((e) => !e)} aria-expanded={edit}>Correggi</button>
        )}
      </div>
      {edit && master && onAdjust && (
        <div className="cb-adj">
          <input className="input cb-motivo" maxLength={200} value={motivo} onChange={(e) => setMotivo(e.target.value)}
            placeholder="Motivo (facoltativo)" aria-label={`Motivo della correzione di ${c.nome}`}
            title="Si legge nel registro dello scontro, in coda alla riga della correzione" />
          <label className="cb-sr" htmlFor={`adj-${c.id}`}>Vita di {c.nome}</label>
          <input id={`adj-${c.id}`} className="input num" type="number" inputMode="numeric" min={0} placeholder={nRes(c.hp)}
            value={hp} onChange={(e) => setHp(e.target.value)} />
          <button type="button" className="btn" disabled={hp === ""} title="A 0 cade come per un colpo" onClick={() => { correggi({ hp: Math.max(0, Number(hp)) }); setHp(""); }}>Imposta HP</button>
          {!c.vivo && <button type="button" className="btn" onClick={() => correggi({ vivo: true })}>Rialza</button>}
          {onLeave && !c.uscito && (esce ? (
            // D503: la conferma sta nella pagina, non nella finestra del browser
            <span className="row" role="group" aria-label={`Conferma: ${c.nome} esce dallo scontro`}>
              <span className="small">{c.nome} esce dallo scontro?</span>
              <button type="button" className="btn danger" onClick={() => { setEsce(false); onLeave(); }}>Sì, esce</button>
              <button type="button" className="btn ghost" onClick={() => setEsce(false)}>No</button>
            </span>
          ) : <button type="button" className="btn"
            title="Fuga o uscita: non è più insieme agli altri combattenti; ciò che manteneva su di loro finisce, e perde ciò che loro mantenevano su di lui"
            onClick={() => setEsce(true)}>Esce dallo scontro</button>)}
          {c.status.map((s, i) => (
            <button key={`${s.nome}-r${i}`} type="button" className="btn ghost" onClick={() => correggi(s.istanza != null ? { rimuovi_istanza: s.istanza } : { remove_status: s.nome })}>Togli {s.nome}</button>
          ))}
          {onStatus && !c.evocazione && <MettiStatus c={c} onStatus={onStatus} />}
        </div>
      )}
    </div>
  );
}

/** D502: «Metti uno status» nel pannello «Correggi». Lo status si sceglie dal catalogo; turni vuoti = la durata
    suggerita dallo status. Le regole (stack, soglie, combinazioni) le applica il server, come da /status. */
function MettiStatus({ c, onStatus }: { c: Combatant; onStatus: (body: StatusScontro) => unknown }) {
  const [catalogo, setCatalogo] = useState<StatusDef[] | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [scelto, setScelto] = useState("");
  const [turni, setTurni] = useState("");
  const [perenne, setPerenne] = useState(false);
  const [stack, setStack] = useState("1");
  const [valore, setValore] = useState("");
  const [nascosto, setNascosto] = useState(false);
  const id = `st-${c.id}`;

  async function apri() {
    if (catalogo) return;
    try {
      const r = await statusApi.catalogo();
      setCatalogo(r.status.filter((s) => !s.archiviata).sort((a, b) => a.nome.localeCompare(b.nome, "it")));
    } catch { setErrore("Il catalogo degli status non si legge: riprova."); }
  }

  const def = catalogo?.find((s) => String(s.id) === scelto);
  const t = Number(turni), st = Math.floor(Number(stack)), v = Number(valore);
  const valido = !!def && (perenne || turni === "" || (Number.isFinite(t) && t > 0)) && st >= 1;

  function applica() {
    if (!def || !valido) return;
    onStatus({
      status: def.id,
      ...(perenne ? { perenne: true } : turni !== "" ? { durata_s: Math.round(t * turnoSecondi()) } : {}),
      ...(st > 1 ? { stack: st } : {}),
      ...(valore !== "" && Number.isFinite(v) ? { valore: v } : {}),
      ...(nascosto ? { visibile: false } : {}),
    });
    setScelto(""); setTurni(""); setPerenne(false); setStack("1"); setValore(""); setNascosto(false);
  }

  return (
    <div className="cb-adj" role="group" aria-label={`Metti uno status a ${c.nome}`} style={{ width: "100%" }}>
      <label className="cb-sr" htmlFor={`${id}-s`}>Status da mettere</label>
      <select id={`${id}-s`} className="input" value={scelto} onFocus={() => void apri()} onMouseDown={() => void apri()}
        onChange={(e) => setScelto(e.target.value)} title={def?.descrizione ?? "Metti uno status del catalogo"}>
        <option value="">Metti uno status…</option>
        {(catalogo ?? []).map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
      </select>
      {def && <>
        <label className="cb-sr" htmlFor={`${id}-t`}>Durata in turni</label>
        <input id={`${id}-t`} className="input num" type="number" min={1} inputMode="numeric" disabled={perenne}
          placeholder={def.durata_suggerita_s ? `${Math.ceil(def.durata_suggerita_s / turnoSecondi())} t` : "turni"}
          title="Durata in turni: vuota = quella suggerita dallo status" value={turni} onChange={(e) => setTurni(e.target.value)} />
        <label className="xs" title="Resta finché non viene rimosso"><input type="checkbox" checked={perenne} onChange={(e) => setPerenne(e.target.checked)} /> perenne</label>
        <label className="cb-sr" htmlFor={`${id}-k`}>Stack</label>
        <input id={`${id}-k`} className="input num" type="number" min={1} max={def.stack_max ?? 99} inputMode="numeric"
          title="Stack" value={stack} onChange={(e) => setStack(e.target.value)} />
        <label className="cb-sr" htmlFor={`${id}-v`}>Intensità</label>
        <input id={`${id}-v`} className="input num" type="number" inputMode="decimal" placeholder="intensità"
          title="Intensità (facoltativa): il danno o la cura a turno, la percentuale, lo scudo" value={valore} onChange={(e) => setValore(e.target.value)} />
        <label className="xs" title="Il giocatore non lo vede: agisce comunque (D53)"><input type="checkbox" checked={nascosto} onChange={(e) => setNascosto(e.target.checked)} /> nascosto</label>
        <button type="button" className="btn" disabled={!valido} onClick={applica}>Applica</button>
      </>}
      {errore && <span className="xs bad" role="alert">{errore}</span>}
    </div>
  );
}
