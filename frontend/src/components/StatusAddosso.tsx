/* Plancia di gioco · «Status addosso»: gli status che il personaggio porta, dentro e fuori dagli scontri (D4).
   È l'unico elenco: la plancia non ha più «effetti» scritti a mano (uno scudo è lo status Scudo con la sua intensità,
   un'emorragia è Sanguinamento). Tutti li leggono (il dettaglio sta nel tooltip); solo il Master ne dà uno
   scegliendolo dal catalogo, lo toglie o ne cambia durata e stack, e decide se il giocatore lo vede: uno status
   nascosto agisce comunque, ma il server non lo manda al giocatore. Le regole (stack che si sommano, soglie,
   combinazioni) le applica il server.
   D89: applicando uno status il Master può farne il **blocco** di un'abilità del personaggio: finché dura, l'abilità
   si usa al grado indicato, e il progresso dei rami che ne discendono può essere rallentato o fermato.
   D124: la durata può essere «finché l'origine lo mantiene»: il Master sceglie chi lo mantiene (il personaggio stesso
   o un altro portatore insieme a lui, D126); il tempo non la fa scadere.
   `StatusAddosso` è quello del PG, sulla plancia: gli status arrivano con la sua scheda. `StatusPortatore` è la stessa
   vista per un PNG o un esemplare (e per un PG scelto dal Master), che li legge da sé; `StatusDiChiunque` fa scegliere
   di chi. «Smetti di mantenere» (D124) toglie ciò che il portatore mantiene con un'abilità attiva, su di sé e sugli
   altri; nello scontro c'è il pulsante dello scontro. */
import { useEffect, useId, useState } from "react";
import { TIPI_PORTATORE, type Portatore, type TipoPortatore } from "../lib/portatori";
import { api, errorText } from "../api/client";
import { gruppiApi } from "../api/gruppi";
import { durataDi, durataStatus, statusApi, type StatusAddosso as Riga, type StatusDef } from "../api/status";
import { origineStatus } from "../lib/status";
import { altriPortatori, chiavePortatore } from "../lib/oggetti";
import type { AbilitaConosciuta } from "../api/pgAbilita";
import { pgAbilitaApi } from "../api/pgAbilita";
import type { Character } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { conferma } from "../lib/conferma";
import { n } from "../lib/format";
import { romano } from "../lib/pgAbilita";
import { secondiUnita, turnoSecondi } from "../lib/vocabolari";
import { ScegliPortatore, usePortatori } from "./oggetti/GestioneOggetti";
import { InlineError, Loading } from "./Status";
import { useToast } from "./Toast";

/** Le unità del modulo: il turno è la regola `turno_secondi` (D461), le altre le unità del server (D524). */
const UNITA = (): { key: string; label: string; secondi: number }[] => [
  { key: "t", label: "turni", secondi: turnoSecondi() },
  { key: "min", label: "minuti", secondi: secondiUnita("minuti") },
  { key: "h", label: "ore", secondi: secondiUnita("ore") },
  { key: "g", label: "giorni", secondi: secondiUnita("giorni") },
];
type Durata = { quanto: string; unita: string };

/** Secondi scelti nel modulo; null = perenne o «finché l'origine lo mantiene» (`unita` = "origine"); undefined = non valido. */
function secondi(d: Durata): number | null | undefined {
  if (d.unita === "perenne" || d.unita === "origine") return null;
  const s = Math.round(Number(d.quanto) * (UNITA().find((u) => u.key === d.unita)?.secondi ?? 0));
  return Number.isFinite(s) && s > 0 ? s : undefined;
}

/** La durata suggerita di uno status come valori del modulo: in turni finché sono turni interi e pochi. */
function suggerita(s: number | null | undefined, origine = false): Durata {
  if (origine) return { quanto: "3", unita: "origine" };
  if (s == null) return { quanto: "3", unita: "perenne" };
  const U = UNITA();
  for (const u of [U[3], U[2], U[1]]) if (s >= u.secondi && s % u.secondi === 0) return { quanto: String(s / u.secondi), unita: u.key };
  return { quanto: String(Math.ceil(s / Math.max(1, turnoSecondi()))), unita: "t" };
}

/** D503: ciò che lo status fa, in numeri («DEX −5»), dai modificatori del catalogo (il server lo manda con la riga). */
const effetti = (s: Riga) => (s as Riga & { effetti?: string[] }).effetti ?? [];

function tip(s: Riga): string {
  return [
    `${s.nome}${s.stack > 1 ? ` ×${n(s.stack)}` : ""}${s.descrizione ? ` — ${s.descrizione}` : ""}`,
    effetti(s).length ? `Effetto: ${effetti(s).join(", ")}` : "",
    s.visibile === false ? "Nascosto al giocatore: agisce, ma lui non lo vede" : "",
    s.tratto ? `Lo ha finché possiede «${s.tratto.fonte}»: perdendolo, lo perde` :
    s.finche_origine ? `Dura finché ${s.origine?.nome ?? "l'origine"} lo mantiene: il tempo non lo fa scadere; finisce se muore, perde l'abilità, smette di mantenerlo o non è più insieme a chi lo porta` :
    s.durata_s == null ? "Perenne: resta finché non viene rimosso" : `Restano ${durataStatus(s.durata_s)} (${n(s.durata_s)} s): scala quando passa il tempo`,
    s.valore ? `Intensità ${n(s.valore)}${s.chiave ? ` · ${s.chiave}` : ""}` : s.chiave,
    s.blocco ? `Limita «${s.blocco.abilita}» al grado ${romano(s.blocco.grado)}: finché dura la usa a quel grado`
      + (s.blocco.rami < 1 ? (s.blocco.rami <= 0 ? "; il progresso dei suoi rami è fermo" : `; il progresso dei suoi rami vale ${n(s.blocco.rami * 100)}%`) : "") : "",
    origineStatus(s),
  ].filter(Boolean).join("\n");
}

function DurataFields({ id, d, set, origine }: { id: string; d: Durata; set: (d: Durata) => void; origine?: boolean }) {
  const senzaNumero = d.unita === "perenne" || d.unita === "origine";
  return (
    <>
      <div className="field pg-st-num"><label className="label" htmlFor={`${id}-q`}>Durata</label>
        <input className="input num" id={`${id}-q`} type="number" min={1} inputMode="numeric" value={senzaNumero ? "" : d.quanto}
          disabled={senzaNumero} onChange={(e) => set({ ...d, quanto: e.target.value })} /></div>
      <div className="field pg-st-num"><label className="label" htmlFor={`${id}-u`}>Unità</label>
        <select className="input" id={`${id}-u`} value={d.unita} onChange={(e) => set({ ...d, unita: e.target.value })}>
          {UNITA().map((u) => <option key={u.key} value={u.key}>{u.label}</option>)}
          <option value="perenne">perenne</option>
          {origine && <option value="origine">finché lo mantiene</option>}
        </select></div>
    </>
  );
}

interface Props {
  c: Character;
  busy: boolean;
  master: boolean;
  apply: (fn: () => Promise<Character>) => Promise<Character | undefined>;
}

export interface ChiPorta { tipo: TipoPortatore; id: number; nome: string }

/** Gli status del PG sulla plancia: ogni gesto rilegge la sua scheda. */
export function StatusAddosso({ c, busy, master, apply }: Props) {
  const { user } = useAuth();
  // ogni modifica passa dal server e poi rilegge la scheda: gli status mostrati sono sempre quelli salvati
  return <ElencoStatus chi={{ tipo: "pg", id: c.id, nome: c.name }} list={c.status ?? []} abilita={c.abilita ?? []} busy={busy} master={master}
    smette={master || c.owner_id === user?.id} fai={async (op) => !!(await apply(async () => { await op(); return api.character(c.id); }))} />;
}

/** Gli status di un portatore qualunque, per il Master (il PNG nell'archivio, l'esemplare nella scheda del pet, la
 *  plancia): li legge da sé. `onCambio` = dopo ogni gesto, per chi mostra altro di quel portatore. */
export function StatusPortatore({ chi, onCambio }: { chi: ChiPorta; onCambio?: () => void }) {
  const { tipo, id } = chi;
  const [list, setList] = useState<Riga[] | null>(null);
  const [abilita, setAbilita] = useState<AbilitaConosciuta[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setList(null); setErr(null); setAbilita([]);
    statusApi.addosso(tipo, id).then((r) => { if (vivo) setList(r.status); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    // le abilità servono solo a chi vuole limitarne una (D89): se non si leggono, il campo non c'è
    if (tipo !== "creatura") pgAbilitaApi.di(tipo, id).then((r) => { if (vivo) setAbilita(r.abilita); }).catch(() => undefined);
    return () => { vivo = false; };
  }, [tipo, id]);
  async function fai(op: () => Promise<unknown>) {
    setBusy(true); setErr(null);
    try {
      await op();
      setList((await statusApi.addosso(tipo, id)).status);
      onCambio?.();
      return true;
    } catch (e) { setErr(errorText(e)); return false; } finally { setBusy(false); }
  }
  return (
    <>
      {list ? <ElencoStatus chi={chi} list={list} abilita={abilita} busy={busy} master smette fai={fai} /> : !err && <Loading />}
      {err && <InlineError message={err} />}
    </>
  );
}

/** Si sceglie il portatore (PG, PNG, esemplare), poi i suoi status: per la plancia del Master. */
export function StatusDiChiunque({ onCambio }: { onCambio?: () => void }) {
  const { tutti, err } = usePortatori();
  const [chi, setChi] = useState("");
  const idc = useId();
  const scelte = tutti ? altriPortatori(tutti) : [];
  const sel = scelte.find((p) => chiavePortatore(p) === chi);
  return (
    <div className="stack">
      {err ? <InlineError message={err} /> : !tutti ? <Loading /> : (
        <div className="field">
          <label className="label" htmlFor={idc}>Di chi</label>
          <ScegliPortatore id={idc} value={chi} onChange={setChi} scelte={scelte} vuoto="— scegli di chi —" />
        </div>
      )}
      {sel ? <StatusPortatore key={chi} chi={sel} onCambio={onCambio} />
        : <p className="small muted">Scegli un PG, un PNG o una creatura per vedere, dare o togliere i suoi status.</p>}
    </div>
  );
}

/** L'elenco e i gesti del Master. `fai` = esegue un gesto e rilegge gli status (vero se è riuscito); `smette` = mostra
 *  «Smetti di mantenere» (il Master, o il giocatore per il suo PG). */
function ElencoStatus({ chi, list, abilita, busy, master, smette, fai }: {
  chi: ChiPorta; list: Riga[]; abilita: AbilitaConosciuta[]; busy: boolean; master: boolean; smette: boolean;
  fai: (op: () => Promise<unknown>) => Promise<boolean>;
}) {
  const toast = useToast();
  const k = useId();  // più elenchi nella stessa pagina
  const [catalogo, setCatalogo] = useState<StatusDef[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [addOpen, setAddOpen] = useState(false);
  const [scelto, setScelto] = useState<number | null>(null);
  const [durata, setDurata] = useState<Durata>({ quanto: "3", unita: "t" });
  const [valore, setValore] = useState("");
  const [visibile, setVisibile] = useState(true);
  // D89: il blocco di un'abilità. `abilita` = "" finché lo status non è un blocco
  const [blocco, setBlocco] = useState({ abilita: "", grado: "1", rami: "1" });
  /** le abilità che si possono limitare: quelle con i gradi, una riga per abilità */
  const limitabili = [...new Map(abilita.filter((a) => a.tipo === "skill" || a.tipo === "incantesimo" || a.tipo === "miracolo")
    .map((a) => [a.abilita_id, a] as const)).values()].sort((a, b) => a.nome.localeCompare(b.nome, "it"));
  const bloccoGrado = Math.floor(Number(blocco.grado)), bloccoRami = Number(blocco.rami.replace(",", "."));
  const bloccoValido = !blocco.abilita || (bloccoGrado >= 1 && bloccoRami >= 0 && bloccoRami <= 1);
  const [edit, setEdit] = useState<number | null>(null);
  const [aperto, setAperto] = useState<number | null>(null);  // D503: la riga di cui si legge il testo intero
  const [nuova, setNuova] = useState<Durata>({ quanto: "3", unita: "t" });
  const [stack, setStack] = useState("1");
  // D124: chi mantiene lo status, "tipo:id"; vuoto = il personaggio stesso
  const [origine, setOrigine] = useState("");
  const [portatori, setPortatori] = useState<Portatore[]>([]);

  async function apri() {
    setAddOpen(true); setError(null);
    if (catalogo) return;
    try {
      const r = await statusApi.catalogo();
      const scelte = r.status.filter((s) => !s.archiviata).sort((a, b) => a.nome.localeCompare(b.nome, "it"));
      setCatalogo(scelte); scegli(scelte[0]?.id ?? null, scelte);
      const g = await gruppiApi.elenco();  // chi può mantenere uno status (D124): i portatori
      setPortatori(TIPI_PORTATORE.flatMap((t) => g.portatori[t].map((p) => ({ tipo: t, ...p })))
        .filter((p) => !(p.tipo === chi.tipo && p.id === chi.id)));
    } catch (e) { setError(errorText(e)); }
  }

  /** Sceglie uno status e propone la durata che la sua definizione suggerisce (il Master la cambia come vuole). */
  function scegli(id: number | null, elenco: StatusDef[] | null = catalogo) {
    setScelto(id);
    const d = elenco?.find((s) => s.id === id);
    if (d) setDurata(suggerita(d.durata_suggerita_s, d.durata_suggerita_origine ?? undefined));
  }

  /** D124: smette di mantenere; ciò che applica un'abilità passiva resta (D190: lo dice il server). */
  async function smetti() {
    if (!await conferma(`${chi.nome} smette di mantenere gli status delle sue abilità attive? Finiscono su di sé e sugli altri.`)) return;
    let tolti: Awaited<ReturnType<typeof gruppiApi.smetti>>["tolti"] = [];
    if (!await fai(async () => { tolti = (await gruppiApi.smetti(chi.tipo, chi.id)).tolti; })) return;
    toast("STATUS", tolti.length ? tolti.map((t) => `${t.nome ? `«${t.nome}»` : "Uno status"} finisce su ${t.portatore}.`)
      : [`${chi.nome} non manteneva nulla con un'abilità attiva.`]);
  }

  async function applica() {
    const s = secondi(durata);
    if (scelto == null || s === undefined) return;
    const v = Number(valore);
    let esito: Awaited<ReturnType<typeof statusApi.applica>> | undefined;
    const out = await fai(async () => {
      esito = await statusApi.applica(chi.tipo, chi.id, {
        status: scelto,
        ...(durata.unita === "origine"
          ? { origine: origine ? { tipo: origine.split(":")[0] as TipoPortatore, id: Number(origine.split(":")[1]) } : { tipo: chi.tipo, id: chi.id } }
          : s == null ? { perenne: true } : { durata_s: s }), ...(valore && Number.isFinite(v) ? { valore: v } : {}),
        ...(visibile ? {} : { visibile: false }),
        ...(blocco.abilita ? { blocco: { abilita_id: Number(blocco.abilita), grado: bloccoGrado, rami: bloccoRami } } : {}),
      });
    });
    if (!out) return;
    setAddOpen(false); setValore(""); setVisibile(true); setBlocco({ abilita: "", grado: "1", rami: "1" });
    if (esito?.richieste?.length) toast("SISTEMA", ["Combinazione di status possibile: trovi la richiesta fra le Decisioni."], { gold: true });
  }

  function modifica(s: Riga) {
    setEdit(edit === s.id ? null : s.id);
    setStack(String(s.stack));
    setNuova(s.finche_origine ? { quanto: "3", unita: "origine" } : s.durata_s == null ? { quanto: "3", unita: "perenne" } : { quanto: String(s.turni), unita: "t" });
  }

  async function salva(s: Riga) {
    const sec = secondi(nuova);
    const st = Math.floor(Number(stack));
    if (sec === undefined || !(st >= 1)) return;
    if (s.id == null) return;
    const id = s.id;
    const durataNuova = nuova.unita === "origine" ? { finche_origine: true } : sec == null ? { perenne: true } : { durata_s: sec };
    const out = await fai(() => statusApi.modifica(id, { ...durataNuova, stack: st }));
    if (out) setEdit(null);
  }

  const def = catalogo?.find((s) => s.id === scelto) ?? null;

  return (
    <div className="stack" style={{ gap: 6 }} role="group" aria-labelledby={`${k}-h`}>
      <div className="row">
        <span className="label" id={`${k}-h`} title="Gli status restano addosso anche fuori dagli scontri e scalano quando passa il tempo">Status addosso</span>
        <span className="spacer" />
        {smette && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={smetti}
          title="Smette di mantenere gli status «finché l'origine lo mantiene» delle sue abilità attive, su di sé e sugli altri. Ciò che applica un'abilità passiva resta">Smetti di mantenere</button>}
        {master && !addOpen && <button type="button" className="btn ghost tv-mini" onClick={apri}>+ Applica status</button>}
      </div>
      {list.length ? (
        <ul className="lu-list pg-list pg-st-list scroll-y">{list.map((s) => (
          <li key={s.id ?? `t${s.tratto?.concessione_id ?? s.status_id}`} title={tip(s)}>
            <span className={`chip ${s.polarita === "buono" ? "good" : "bad"}`}>{s.nome}{s.stack > 1 ? ` ×${n(s.stack)}` : ""}</span>
            {s.visibile === false && <span className="chip muted" title="Il giocatore non lo vede. Lo status agisce comunque.">nascosto</span>}
            {s.blocco && <span className="chip warn" title={tip(s)}>{s.blocco.abilita} → {romano(s.blocco.grado)}</span>}
            {s.tratto && <span className="chip gold" title={`Lo ha finché possiede «${s.tratto.fonte}»: non si modifica e non si toglie da qui, si perde con ciò che lo concede`}>da {s.tratto.fonte}</span>}
            <span className={`small pg-list-txt${aperto === (s.id ?? s.status_id) ? " is-open" : ""}`} role="button" tabIndex={0}
              aria-expanded={aperto === (s.id ?? s.status_id)} title="Clic: il testo intero"
              onClick={() => setAperto((x) => (x === (s.id ?? s.status_id) ? null : s.id ?? s.status_id))}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setAperto((x) => (x === (s.id ?? s.status_id) ? null : s.id ?? s.status_id)); } }}>{effetti(s).length ? <b>{effetti(s).join(", ")} · </b> : null}{s.valore ? `${n(s.valore)} · ` : ""}{s.descrizione}</span>
            <span className="lu-turns">{durataDi(s)}</span>
            {master && s.id != null && (() => { const id = s.id; return (
              <span className="pg-st-azioni">
                <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Modifica ${s.nome}`} aria-expanded={edit === s.id}
                  title="Cambia durata e stack" onClick={() => modifica(s)}>✎</button>
                <button type="button" className="btn icon ghost" disabled={busy} aria-pressed={s.visibile === false}
                  aria-label={s.visibile === false ? `Mostra ${s.nome} al giocatore` : `Nascondi ${s.nome} al giocatore`}
                  title={s.visibile === false ? "Nascosto al giocatore: clic per mostrarlo" : "Visibile al giocatore: clic per nasconderlo"}
                  onClick={() => fai(() => statusApi.modifica(id, { visibile: s.visibile === false }))}>{s.visibile === false ? "◌" : "◉"}</button>
                <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli ${s.nome}`}
                  onClick={() => fai(() => statusApi.rimuovi(id))}>✕</button>
              </span>
            ); })()}
            {master && s.id != null && edit === s.id && (
              <div className="lu-form pg-st-form anim-in">
                <DurataFields id={`${k}-e${s.id}`} d={nuova} set={setNuova} origine={!!s.origine} />
                <div className="field pg-st-num"><label className="label" htmlFor={`${k}-e${s.id}-s`}>Stack</label>
                  <input className="input num" id={`${k}-e${s.id}-s`} type="number" min={1} max={99} inputMode="numeric" value={stack} onChange={(e) => setStack(e.target.value)} /></div>
                <div className="row">
                  <button type="button" className="btn primary" disabled={busy || secondi(nuova) === undefined} onClick={() => salva(s)}>Salva</button>
                  <button type="button" className="btn ghost" onClick={() => setEdit(null)}>Annulla</button>
                </div>
              </div>
            )}
          </li>
        ))}</ul>
      ) : <p className="small muted">Nessuno status addosso.</p>}
      {error && <InlineError message={error} />}
      {master && addOpen && !error && (
        !catalogo ? <p className="small muted">Caricamento del catalogo…</p> : (
          <div className="lu-form pg-st-form anim-in">
            <div className="field pg-st-chi"><label className="label" htmlFor={`${k}-def`}>Status del catalogo</label>
              <select className="input" id={`${k}-def`} value={scelto ?? ""} title={def?.descrizione ?? undefined}
                onChange={(e) => scegli(Number(e.target.value))}>
                {catalogo.map((s) => <option key={s.id} value={s.id}>{s.nome}{s.polarita === "buono" ? " (+)" : " (−)"}</option>)}
              </select></div>
            <DurataFields id={`${k}-a`} d={durata} set={setDurata} origine />
            {durata.unita === "origine" && <div className="field pg-st-chi"><label className="label" htmlFor={`${k}-o`} title="Chi mantiene lo status: deve essere insieme al personaggio, nello stesso gruppo o nello stesso scontro">Chi lo mantiene</label>
              <select className="input" id={`${k}-o`} value={origine} onChange={(e) => setOrigine(e.target.value)}>
                <option value="">{chi.nome}</option>
                {portatori.map((p) => <option key={`${p.tipo}:${p.id}`} value={`${p.tipo}:${p.id}`}>{p.nome}{p.tipo === "pg" ? "" : p.tipo === "npc" ? " (PNG)" : " (creatura)"}</option>)}
              </select></div>}
            <div className="field pg-st-num"><label className="label" htmlFor={`${k}-v`} title="Quanto è forte: danni a turno, percentuale, danni assorbiti… secondo lo status">Intensità</label>
              <input className="input num" id={`${k}-v`} type="number" inputMode="decimal" placeholder="0" value={valore} onChange={(e) => setValore(e.target.value)} /></div>
            <label className="lu-check small pg-st-vis" htmlFor={`${k}-vis`} title="Se lo togli, il giocatore non vede lo status: agisce comunque, e nei registri che lui legge non viene nominato">
              <input type="checkbox" id={`${k}-vis`} checked={visibile} onChange={(e) => setVisibile(e.target.checked)} /> Visibile al giocatore
            </label>
            {limitabili.length > 0 && <>
              <div className="field pg-st-chi"><label className="label" htmlFor={`${k}-b`} title="Lo status limita un'abilità del personaggio a un grado più basso del suo, finché dura. L'abilità non perde nulla: grado, percentuale e passive restano i suoi. Il progresso che riceve intanto vale meno.">Limita un'abilità</label>
                <select className="input" id={`${k}-b`} value={blocco.abilita} onChange={(e) => setBlocco({ ...blocco, abilita: e.target.value })}>
                  <option value="">nessuna</option>
                  {limitabili.map((a) => <option key={a.abilita_id} value={a.abilita_id}>{a.nome} ({romano(a.grado_proprio ?? a.grado)})</option>)}
                </select></div>
              {blocco.abilita && <>
                <div className="field pg-st-num"><label className="label" htmlFor={`${k}-bg`}>Grado usabile</label>
                  <input className="input num" id={`${k}-bg`} type="number" min={1} inputMode="numeric" value={blocco.grado} onChange={(e) => setBlocco({ ...blocco, grado: e.target.value })} /></div>
                <div className="field pg-st-num"><label className="label" htmlFor={`${k}-br`} title="Il progresso dei rami che discendono dall'abilità: 1 = nessun effetto, 0,5 = vale la metà, 0 = fermi">Rami ×</label>
                  <input className="input num" id={`${k}-br`} type="number" min={0} max={1} step="any" inputMode="decimal" value={blocco.rami} onChange={(e) => setBlocco({ ...blocco, rami: e.target.value })} /></div>
              </>}
            </>}
            <div className="row">
              <button type="button" className="btn primary" disabled={busy || scelto == null || secondi(durata) === undefined || !bloccoValido} onClick={applica}>Applica</button>
              <button type="button" className="btn ghost" onClick={() => setAddOpen(false)}>Annulla</button>
            </div>
          </div>
        )
      )}
    </div>
  );
}
