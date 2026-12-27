/* Parti della plancia di scontro: ordine dei turni, finestra di reazione, effetti in attesa, registro, avvio. */
import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { errorText } from "../../api/client";
import { battleApi, type Battle, type BattleCandidates, type ManualCreature, type PngScontro, type Waiting } from "../../api/scontri";
import { copieDaScegliere, nomeCopia } from "../../lib/gesto";
import { titoloAttesa } from "../../lib/lancio";
import { durataStatus } from "../../api/status";
import { conNome, propostaTesto, specieDiProprio, type SpecieProposta } from "../../lib/bestiario";
import { Loading } from "../Status";
import { ni, tiroIniziativa } from "./CombatantCard";

export interface VoceRiga { key: string; node: ReactNode; testo: string }

/** Una riga che non va mai a capo e non cambia altezza (scelta tecnica 5833): ciò che non ci sta si nasconde e
    diventa «+N», con i nomi nascosti nel suo titolo. */
export function RigaFissa({ voci, label, vuoto, elenco = false }: { voci: VoceRiga[]; label: string; vuoto?: ReactNode; elenco?: boolean }) {
  const box = useRef<HTMLDivElement | null>(null);
  const [visibili, setVisibili] = useState(voci.length);
  const firma = voci.map((v) => v.key).join("|");
  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    const misura = () => {
      const kids = Array.from(el.children).filter((c): c is HTMLElement => c instanceof HTMLElement && c.dataset.voce != null);
      const lim = el.clientWidth;
      const ultimo = kids[kids.length - 1];
      if (!ultimo || ultimo.offsetLeft + ultimo.offsetWidth <= lim) { setVisibili(kids.length); return; }
      const posto = lim - 52;  // lo spazio del «+N»
      const k = kids.findIndex((c) => c.offsetLeft + c.offsetWidth > posto);
      setVisibili(k < 0 ? kids.length : k);
    };
    misura();
    const ro = new ResizeObserver(misura);
    ro.observe(el);
    return () => ro.disconnect();
  }, [firma]);
  const nascoste = voci.slice(visibili);
  return (
    <div className="b1-riga" role={elenco ? "list" : undefined} aria-label={label} ref={box}>
      {!voci.length && vuoto}
      {voci.map((v, i) => (
        <span key={v.key} data-voce="" role={elenco ? "listitem" : undefined} className="b1-voce" aria-hidden={i >= visibili || undefined}
          style={i >= visibili ? { visibility: "hidden" } : undefined}>{v.node}</span>
      ))}
      {nascoste.length > 0 && (
        <span className="chip b1-altri" title={nascoste.map((v) => v.testo).join("\n")}>+{nascoste.length}</span>
      )}
    </div>
  );
}

/** L'ordine dei turni in una riga sola, da chi ha il turno in poi: chi viene subito dopo resta sempre visibile. */
export function TurnStrip({ battle }: { battle: Battle }) {
  const st = battle.state;
  const cur = st.ordine[st.turno];
  const n = st.ordine.length;
  const ordine = st.ordine.map((_, i) => st.ordine[(st.turno + i) % n]);
  const voci: VoceRiga[] = ordine.flatMap((id) => {
    const c = st.combattenti[id];
    if (!c || (c.uscito && id !== cur)) return [];  // D503: chi è uscito non è più nell'ordine che si legge
    return [{
      key: id, testo: `${c.nome} (${c.iniziativa ?? "—"})`,
      node: (
        <span className={`cb-turn ${c.lato}${id === cur ? " cur" : ""}${c.vivo ? "" : " down"}`}
          aria-current={id === cur ? "step" : undefined} title={`${c.nome} · ${tiroIniziativa(c)}`}>
          {c.nome}<small>{c.iniziativa ?? ""}</small>
        </span>
      ),
    }];
  });
  return <RigaFissa elenco voci={voci} label="Ordine di iniziativa, da chi ha il turno" />;
}

interface ReactProps {
  battle: Battle;
  w: Waiting;
  busy: boolean;
  onReact: (finestra: string, attore: string | null, abilita: string | null, oggetto?: number | null) => void;
}

export function ReactionPrompt({ battle, w, busy, onReact }: ReactProps) {
  const st = battle.state;
  const actor = st.combattenti[w.attore ?? ""];
  const targets = (w.bersagli ?? []).map((id) => st.combattenti[id]?.nome).filter(Boolean).join(", ");
  const mineCand = (w.candidati ?? []).filter((c) => battle.master || battle.mine.includes(c.id));
  const [copia, setCopia] = useState<Record<string, string>>({});  // D714: per una reazione che si usa su un oggetto
  const suOggetto = (c: { id: string; abilita: string }) => !!st.combattenti[c.id]?.abilita.find((a) => a.id === c.abilita)?.su_oggetto;
  const canSkip = battle.master || battle.mine.includes(w.attore ?? "") || mineCand.length > 0;
  return (
    <div className="sysmsg gold cb-react" role="alert">
      <span className="tag">[REAZIONE]</span>
      <span><b>{actor?.nome ?? "?"}</b> sta per usare <b>{w.nome ?? w.abilita}</b>{targets ? <> su {targets}</> : null}.</span>
      {mineCand.length > 0 ? (
        <div className="row">
          {mineCand.map((c) => {
            const k = `${c.id}-${c.abilita}`;
            const ogg = suOggetto(c);
            return (
              <span key={k} className="row" style={{ gap: 6 }}>
                {ogg && (
                  <select className="input" aria-label={`Su quale oggetto: ${c.nome_abilita ?? c.abilita}`} value={copia[k] ?? ""} onChange={(e) => setCopia({ ...copia, [k]: e.target.value })}>
                    <option value="">Su quale oggetto…</option>
                    {copieDaScegliere(battle.oggetti?.[c.id] ?? [], c.abilita).map((o) => <option key={o.id} value={o.id}>{nomeCopia(o)}</option>)}
                  </select>
                )}
                <button type="button" className="btn primary" disabled={busy || (ogg && !copia[k])}
                  onClick={() => onReact(w.id, c.id, c.abilita, ogg ? Number(copia[k]) : null)}>{c.nome}: {c.nome_abilita ?? c.abilita}</button>
              </span>
            );
          })}
          {canSkip && <button type="button" className="btn" disabled={busy} onClick={() => onReact(w.id, null, null)}>Nessuna reazione</button>}
        </div>
      ) : canSkip ? (
        <div className="row">
          <span className="xs muted">Può reagire: {(w.candidati ?? []).map((c) => `${c.nome} (${c.nome_abilita ?? c.abilita})`).join(", ")}</span>
          <button type="button" className="btn" disabled={busy} onClick={() => onReact(w.id, null, null)}>Prosegui senza reazione</button>
        </div>
      ) : <span className="xs muted">In attesa della risposta degli avversari…</span>}
    </div>
  );
}

/** `onInterrompi` (solo il Master): interrompe il lancio in corso di quel combattente (D433). */
export function Pending({ battle, onInterrompi }: { battle: Battle; onInterrompi?: (cid: string) => void }) {
  const st = battle.state;
  const items = st.in_attesa.filter((w) => w.tipo !== "reazione");
  const who = (id?: string) => (id ? st.combattenti[id]?.nome ?? id : "");
  // Scelta tecnica 5833: la riga c'è sempre, alta uguale, anche vuota; ciò che non ci sta diventa «+N»
  const voci: VoceRiga[] = [
    ...st.campo.map((f, i) => ({
      key: `f${i}`, testo: `${f.nome}${f.turni ? ` · ${f.turni}r` : ""}`,
      node: <span className="chip violet" title="Effetto di campo">{f.nome}{f.turni ? ` · ${f.turni}r` : ""}</span>,
    })),
    ...items.map((w) => {
      const testo = `${w.lancio ? "lancio: " : ""}${w.nome || w.abilita || w.tipo} · ${who(w.fonte)}${w.turni ? ` · ${w.turni}t` : ""}`;
      return {
        key: w.id, testo,
        node: (
          <span className={`chip ${w.tipo === "trappola" ? "warn" : "gold"}`} title={titoloAttesa(w)}>
            {w.tipo === "canalizzazione" ? "◷" : w.tipo === "bomba" ? "✹" : "⌖"} {testo}
            {w.lancio && w.fonte && onInterrompi && (
              <button type="button" className="btn ghost xs" title="Interrompe il lancio: l'incantesimo non parte"
                aria-label={`Interrompi il lancio di ${who(w.fonte)}`} onClick={() => onInterrompi(w.fonte!)}>✕</button>
            )}
          </span>
        ),
      };
    }),
  ];
  return (
    <div className="b1-effetti">
      <span className="label">In corso</span>
      <RigaFissa voci={voci} label="Effetti in corso" vuoto={<span className="xs muted">Nessun effetto in corso</span>} />
    </div>
  );
}

export function BattleLog({ battle }: { battle: Battle }) {
  const lines = battle.state.registro.slice(-80).reverse();
  return (
    <ol className="cb-log scroll-y" aria-label="Registro dello scontro" tabIndex={0}>
      {lines.map((l, i) => (
        <li key={battle.state.registro.length - i} className={`cb-l k-${l.k}`}>
          <span className="cb-l-r mono">R{l.r}</span><span>{l.t}</span>
        </li>
      ))}
      {!lines.length && <li className="xs muted">Ancora niente.</li>}
    </ol>
  );
}

const EMPTY_CREATURE: ManualCreature = { name: "", count: 1, level: 1, rarity: "comune" };
const TIP_BESTIARIO = "Scrivi un nome o scegli una specie del Bestiario: livello e rarità della specie arrivano già scritti, e li puoi cambiare per questi esemplari.";

/** Le specie del Bestiario fra cui scegliere scrivendo il nome (D68), con ciò che propongono. */
function ElencoSpecie({ id, specie }: { id: string; specie: SpecieProposta[] }) {
  return <datalist id={id}>{specie.map((s) => <option key={s.id} value={s.nome}>{propostaTesto(s)}</option>)}</datalist>;
}

/** La specie di una creatura con un nome proprio, che si può staccare se il nome è di un'altra creatura. */
function DiSpecie({ c, specie, stacca }: { c: ManualCreature; specie: SpecieProposta[]; stacca: () => void }) {
  const s = specieDiProprio(c, specie);
  if (!s) return null;
  return <span className="chip muted" title={`«${c.name}» è il nome proprio: la specie è «${s.nome}». ✕ se è un'altra creatura`}>{s.nome}
    <button type="button" className="btn ghost icon" aria-label={`Stacca dalla specie ${s.nome}`} onClick={stacca}>✕</button></span>;
}

/** La scala delle rarità di una riga: la chiave si salva, il nome si mostra. */
function Rarita({ scala, value }: { scala: BattleCandidates["rarita"]; value: string }) {
  return <>
    {!scala.some((r) => r.chiave === value) && <option value={value}>{value}</option>}
    {scala.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
  </>;
}

/** Avvio di uno scontro (Master): da un incontro della Forgia o al volo (PG + creature). */
export function StartBattle({ onStarted }: { onStarted: (b: Battle) => void }) {
  const [cand, setCand] = useState<BattleCandidates | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [enc, setEnc] = useState<string>("");
  const [pcs, setPcs] = useState<number[]>([]);
  const [cr, setCr] = useState<ManualCreature[]>([{ ...EMPTY_CREATURE }]);
  const [png, setPng] = useState<PngScontro[]>([]);

  useEffect(() => { battleApi.candidates().then(setCand).catch((e) => setErr(errorText(e))); }, []);
  if (!cand) return err ? <p className="hint bad">{err}</p> : <Loading />;

  async function go(body: Parameters<typeof battleApi.start>[0]) {
    setBusy(true);
    setErr(null);
    try { onStarted(await battleApi.start(body)); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  const quickOk = pcs.length > 0 && (cr.some((c) => c.name.trim()) || png.length > 0);
  const conStatus = cand.characters.filter((c) => (c.status ?? []).length > 0);
  const elenco = (c: BattleCandidates["characters"][number]) => (c.status ?? []).map((s) =>
    `${s.nome}${s.stack > 1 ? ` ×${s.stack}` : ""} (${s.durata_s == null ? "perenne" : durataStatus(s.durata_s)}${s.visibile ? "" : ", nascosto"})`).join(", ");
  return (
    <div className="cb-start">
      {conStatus.length > 0 && (
        <section className="win cb-start-st" aria-label="Status già addosso ai personaggi">
          <header className="win-h">Status già addosso</header>
          <div className="win-b">
            <ul className="lu-list scroll-y">
              {conStatus.map((c) => <li key={c.id}><b>{c.name}</b> <span className="small">{elenco(c)}</span></li>)}
            </ul>
            <p className="footnote">Chi entra nello scontro li porta con sé, con la durata che resta. Nulla si toglie da solo: se uno non deve valere, toglilo dalla plancia del personaggio o fai passare il tempo prima di cominciare.</p>
          </div>
        </section>
      )}
      <section className="win">
        <header className="win-h">Da un incontro della Forgia</header>
        <div className="win-b">
          {cand.encounters.length ? (
            <>
              <select className="input" value={enc} onChange={(e) => setEnc(e.target.value)} aria-label="Incontro">
                <option value="">Scegli un incontro…</option>
                {cand.encounters.map((e) => <option key={e.id} value={e.id}>{e.name} · {e.creatures} creature · {e.party.length} PG</option>)}
              </select>
              <button type="button" className="btn primary" disabled={busy || !enc} onClick={() => go({ encounter_id: Number(enc) })}>Avvia lo scontro</button>
            </>
          ) : <p className="small muted">Nessun incontro aperto: preparane uno nella Forgia, oppure avvia uno scontro al volo.</p>}
        </div>
      </section>
      <section className="win">
        <header className="win-h">Scontro al volo</header>
        <div className="win-b">
          <fieldset className="cb-fs">
            <legend className="label">Personaggi</legend>
            <div className="cb-pcs">
              {cand.characters.map((c) => (
                <label key={c.id} className="cb-pc" title={`${c.abilities} abilità con meccanica${(c.status ?? []).length ? `\nStatus addosso: ${elenco(c)}` : ""}`}>
                  <input type="checkbox" checked={pcs.includes(c.id)}
                    onChange={(e) => setPcs((p) => (e.target.checked ? [...p, c.id] : p.filter((x) => x !== c.id)))} />
                  <span>{c.name} <span className="xs muted">Lv {c.level}{c.abilities ? ` · ${c.abilities} abilità` : ""}{(c.status ?? []).length ? ` · ${c.status!.length} status` : ""}</span></span>
                </label>
              ))}
            </div>
          </fieldset>
          <fieldset className="cb-fs">
            <legend className="label">Creature</legend>
            <ElencoSpecie id="cb-specie" specie={cand.bestiario} />
            {cr.map((c, i) => (
              <div key={i} className="campi">
                <input className="input" placeholder="Lupo" aria-label="Nome" value={c.name} maxLength={60} list="cb-specie" title={TIP_BESTIARIO}
                  onChange={(e) => setCr((l) => l.map((x, j) => (j === i ? conNome(x, e.target.value, cand.bestiario) : x)))} />
                <input className="input num" type="number" min={1} max={20} aria-label="Quante" value={c.count}
                  onChange={(e) => setCr((l) => l.map((x, j) => (j === i ? { ...x, count: Math.max(1, Number(e.target.value) || 1) } : x)))} />
                <input className="input num" type="number" min={0} aria-label="Livello" value={c.level}
                  onChange={(e) => setCr((l) => l.map((x, j) => (j === i ? { ...x, level: Math.max(0, Number(e.target.value) || 0) } : x)))} />
                <select className="input" aria-label="Rarità" value={c.rarity}
                  onChange={(e) => setCr((l) => l.map((x, j) => (j === i ? { ...x, rarity: e.target.value } : x)))}>
                  <Rarita scala={cand.rarita} value={c.rarity} />
                </select>
                <DiSpecie c={c} specie={cand.bestiario} stacca={() => setCr((l) => l.map((x, j) => (j === i ? { ...x, creatura_id: null } : x)))} />
                <button type="button" className="btn ghost" aria-label="Togli" disabled={cr.length === 1}
                  onClick={() => setCr((l) => l.filter((_, j) => j !== i))}>×</button>
              </div>
            ))}
            <div className="row">
              <button type="button" className="btn ghost" disabled={cr.length >= 12} onClick={() => setCr((l) => [...l, { ...EMPTY_CREATURE }])}>+ Creatura</button>
              <span className="xs muted" title={TIP_BESTIARIO}>numero · livello · rarità{cand.bestiario.length > 0 && " · il Bestiario li propone"}</span>
            </div>
          </fieldset>
          {(cand.npcs ?? []).length > 0 && <SceltaPng npcs={cand.npcs ?? []} value={png} onChange={setPng} />}
          <button type="button" className="btn primary" disabled={busy || !quickOk}
            onClick={() => go({ pg_ids: pcs, creature: cr.filter((c) => c.name.trim()).map((c) => ({ ...c, name: c.name.trim() })),
                                ...(png.length ? { png } : {}) })}>
            Avvia lo scontro
          </button>
        </div>
      </section>
      {err && <p className="hint bad" role="alert">{err}</p>}
    </div>
  );
}

/** D508: i PNG dell'archivio che entrano nello scontro con la loro scheda, ognuno dalla sua parte. */
function SceltaPng({ npcs, value, onChange }: {
  npcs: NonNullable<BattleCandidates["npcs"]>; value: PngScontro[]; onChange: (v: PngScontro[]) => void;
}) {
  const [scelto, setScelto] = useState("");
  const liberi = npcs.filter((n) => !value.some((x) => x.id === n.id));
  const nome = (id: number) => npcs.find((n) => n.id === id)?.name ?? `PNG ${id}`;
  return (
    <fieldset className="cb-fs">
      <legend className="label" title="Combatte con la sua scheda: Vita, risorse e status restano dopo lo scontro (D508)">PNG dell'archivio</legend>
      {value.map((x) => (
        <div key={x.id} className="row">
          <span style={{ flex: 1 }}>{nome(x.id)}</span>
          <select className="input" aria-label={`Parte di ${nome(x.id)}`} value={x.lato}
            onChange={(e) => onChange(value.map((y) => (y.id === x.id ? { ...y, lato: e.target.value as PngScontro["lato"] } : y)))}>
            <option value="nemici">nemici</option>
            <option value="alleati">alleati</option>
          </select>
          <button type="button" className="btn ghost" aria-label={`Togli ${nome(x.id)}`} onClick={() => onChange(value.filter((y) => y.id !== x.id))}>×</button>
        </div>
      ))}
      {liberi.length > 0 && value.length < 20 && (
        <div className="row">
          <select className="input" aria-label="PNG" value={scelto} style={{ flex: 1 }} onChange={(e) => setScelto(e.target.value)}>
            <option value="">Un PNG dell'archivio…</option>
            {liberi.map((n) => <option key={n.id} value={n.id}>{n.name} · Lv {n.level}</option>)}
          </select>
          <button type="button" className="btn ghost" disabled={!scelto}
            onClick={() => { onChange([...value, { id: Number(scelto), lato: "nemici" }]); setScelto(""); }}>+ PNG</button>
        </div>
      )}
    </fieldset>
  );
}

export function resultLines(b: Battle): string[] {
  return (b.result?.eventi ?? []).filter((e) => e.k !== "turno").slice(-6).map((e) => e.t);
}

export { ni };

/** Master: aggiunge nemici (a mano o da un incontro della Forgia) o PG a uno scontro in corso. */
export function AddCombatants({ battle, busy, onAdd }: {
  battle: Battle; busy: boolean;
  onAdd: (body: { creature?: ManualCreature[]; encounter_id?: number | null; pg_ids?: number[]; png?: PngScontro[] }) => Promise<unknown>;
}) {
  const [open, setOpen] = useState(false);
  const [cand, setCand] = useState<BattleCandidates | null>(null);
  const [c, setC] = useState<ManualCreature>({ ...EMPTY_CREATURE });
  const [enc, setEnc] = useState("");
  const [pc, setPc] = useState("");
  const [pn, setPn] = useState("");
  const [lato, setLato] = useState<PngScontro["lato"]>("nemici");
  useEffect(() => { if (open && !cand) battleApi.candidates().then(setCand).catch(() => setCand({ encounters: [], characters: [], bestiario: [], rarita: [] })); }, [open, cand]);
  const bestiario = cand?.bestiario ?? [];
  const inBattle = new Set(Object.values(battle.state.combattenti).map((x) => x.rif));
  const freePcs = (cand?.characters ?? []).filter((x) => !inBattle.has(`pg:${x.id}`));
  const freePng = (cand?.npcs ?? []).filter((x) => !inBattle.has(`npc:${x.corpo_id ?? x.id}`));
  return (
    <details className="cb-add" open={open} onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary>+ Aggiungi nemici o personaggi</summary>
      <div className="cb-add-row">
        <ElencoSpecie id="cb-add-specie" specie={bestiario} />
        <input className="input" placeholder="Lupo" aria-label="Nome della creatura" maxLength={60} value={c.name} list="cb-add-specie" title={TIP_BESTIARIO}
          onChange={(e) => setC(conNome(c, e.target.value, bestiario))} />
        <input className="input num" type="number" min={1} max={20} aria-label="Quante" value={c.count}
          onChange={(e) => setC({ ...c, count: Math.max(1, Number(e.target.value) || 1) })} />
        <input className="input num" type="number" min={0} aria-label="Livello" value={c.level}
          onChange={(e) => setC({ ...c, level: Math.max(0, Number(e.target.value) || 0) })} />
      </div>
      <div className="row">
        <select className="input" aria-label="Rarità" value={c.rarity} style={{ flex: 1 }} onChange={(e) => setC({ ...c, rarity: e.target.value })}>
          <Rarita scala={cand?.rarita ?? []} value={c.rarity} />
        </select>
        <DiSpecie c={c} specie={bestiario} stacca={() => setC({ ...c, creatura_id: null })} />
        <button type="button" className="btn" disabled={busy || !c.name.trim()}
          onClick={() => onAdd({ creature: [{ ...c, name: c.name.trim() }] }).then(() => setC({ ...EMPTY_CREATURE }))}>Aggiungi</button>
      </div>
      <span className="xs muted">nome · quante · livello · rarità</span>
      {cand && cand.encounters.length > 0 && (
        <div className="row">
          <select className="input" aria-label="Incontro della Forgia" value={enc} style={{ flex: 1 }} onChange={(e) => setEnc(e.target.value)}>
            <option value="">Creature da un incontro…</option>
            {cand.encounters.map((e) => <option key={e.id} value={e.id}>{e.name} · {e.creatures} creature</option>)}
          </select>
          <button type="button" className="btn" disabled={busy || !enc} onClick={() => onAdd({ encounter_id: Number(enc) }).then(() => setEnc(""))}>Aggiungi</button>
        </div>
      )}
      {freePcs.length > 0 && (
        <div className="row">
          <select className="input" aria-label="Personaggio" value={pc} style={{ flex: 1 }} onChange={(e) => setPc(e.target.value)}>
            <option value="">Personaggio non in scontro…</option>
            {freePcs.map((x) => <option key={x.id} value={x.id}>{x.name} · Lv {x.level}</option>)}
          </select>
          <button type="button" className="btn" disabled={busy || !pc} onClick={() => onAdd({ pg_ids: [Number(pc)] }).then(() => setPc(""))}>Aggiungi</button>
        </div>
      )}
      {freePng.length > 0 && (
        <div className="row">
          <select className="input" aria-label="PNG dell'archivio" value={pn} style={{ flex: 1 }} onChange={(e) => setPn(e.target.value)}>
            <option value="">PNG dell'archivio…</option>
            {freePng.map((x) => <option key={x.id} value={x.id}>{x.name} · Lv {x.level}</option>)}
          </select>
          <select className="input" aria-label="Parte del PNG" value={lato} onChange={(e) => setLato(e.target.value as PngScontro["lato"])}>
            <option value="nemici">nemici</option>
            <option value="alleati">alleati</option>
          </select>
          <button type="button" className="btn" disabled={busy || !pn} onClick={() => onAdd({ png: [{ id: Number(pn), lato }] }).then(() => setPn(""))}>Aggiungi</button>
        </div>
      )}
    </details>
  );
}
