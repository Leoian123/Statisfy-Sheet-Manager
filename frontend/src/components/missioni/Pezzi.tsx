/* I pezzi delle schermate delle missioni del Master (D244–D274), usati dal promemoria della plancia (D255) e
   dall'editor (Campagna → Missioni): una partecipazione con i suoi obiettivi da spuntare e i suoi finali, il modulo di
   un finale, le ricompense, la chiusura (D252, D257, D262). Solo client delle rotte: pronto, scaduto, chi incassa e
   che cosa arriva li decide il server. Righe compatte, il dettaglio nel tooltip; liste lunghe che scorrono dentro. */
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { api, errorText } from "../../api/client";
import { gruppiApi, type Gruppo } from "../../api/gruppi";
import {
  missioniApi, type Committente, type Finale, type FinaleCorpo, type Incassano, type Missione, type Obiettivo,
  type Partecipazione, type EsitoAperto, type EsitoChiusura, type Report, type VoceEditor,
} from "../../api/missioni";
import type { Concedibili } from "../../api/titoli";
import { useAppData } from "../../auth/AppData";
import {
  CHIP_STATO, bozzaRicompensa, chiave, daChiave, durataBreve, erroreDurata, erroreRicompensa, fatti, nomeEntita, partyCambiato,
  ricompensaDa, ricompenseProposte, righeReputazioneChiusura, secondiDi, expDa, statoVisto, testoConteggio, testoExp, testoOrologio, testoRicompensa, testoScadenza,
  unitaDi, type BozzaRicompensa,
} from "../../lib/missioni";
import { bozzaRepMissione, erroreRepMissione, repMissioneDa, testoRepMissione, type BozzaRepMissione } from "../../lib/organizzazioniMaster";
import { RepMissioneEditor, RepObiettivo } from "../organizzazioni/ReputazioneMissione";
import { RarityChip } from "../RarityChip";
import { RigheInBlocco } from "../RigheInBlocco";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { conferma } from "../../lib/conferma";

/* ---------------- i dati intorno: chi c'è, le voci del catalogo ---------------- */
export interface Opz { id: number; nome: string }
export interface Mondo { pg: Opz[]; npc: Opz[]; creature: Opz[]; gruppi: Gruppo[]; voci: VoceEditor[]; concedibili: Concedibili }

/** PG, PNG, esemplari e gruppi (da `/api/gruppi`) e le voci del catalogo (scelta 3910), per i menu delle missioni. */
export function useMondo() {
  const [mondo, setMondo] = useState<Mondo | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  useEffect(() => {
    let vivo = true;
    Promise.all([gruppiApi.elenco(), missioniApi.voci()])
      .then(([g, v]) => {
        if (!vivo) return;
        setMondo({ pg: g.portatori.pg, npc: g.portatori.npc, creature: g.portatori.creatura, gruppi: g.gruppi, voci: v.voci, concedibili: v.concedibili });
      })
      .catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [nonce]);
  return { mondo, errore, ricarica: () => setNonce((x) => x + 1) };
}

export function useRarita(): { chiave: string; nome: string }[] {
  return useAppData().rules?.rarita ?? [];
}

/** Un'azione sulle missioni: il pulsante si ferma, l'errore arriva come messaggio. */
export function useAzione() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  async function run<T>(fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(true);
    try { return await fn(); } catch (e) { toast("MISSIONI", [errorText(e)], { bad: true }); return undefined; } finally { setBusy(false); }
  }
  return { busy, run };
}

/* ---------------- menu ---------------- */
/** Il titolare di una partecipazione (D244): un PG o un gruppo. Valore «pg:3» / «gruppo:2». */
export function SceltaTitolare({ id, mondo, value, onChange, disabled }: { id?: string; mondo: Mondo; value: string; onChange: (v: string) => void; disabled?: boolean }) {
  return (
    <select className="input" id={id} value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)} aria-label={id ? undefined : "Titolare"}>
      <option value="">Chi la prende…</option>
      {mondo.gruppi.length > 0 && <optgroup label="Gruppi">{mondo.gruppi.map((g) => <option key={g.id} value={chiave("gruppo", g.id)}>{g.nome}</option>)}</optgroup>}
      <optgroup label="PG">{mondo.pg.map((p) => <option key={p.id} value={chiave("pg", p.id)}>{p.nome}</option>)}</optgroup>
    </select>
  );
}

/** Origine (PG, PNG o il Mondo, D244) o committente (anche nessuno, D246). Valore «mondo», «nessuno», «pg:3», «npc:7». */
export function SceltaPersona({ id, mondo, value, onChange, nessuno, label, disabled, creaPng }: {
  id?: string; mondo: Mondo; value: string; onChange: (v: string) => void; nessuno?: boolean; label?: string; disabled?: boolean;
  /** studio sull'inserimento (A): si cerca scrivendo e un nome nuovo crea un PNG con il solo nome (`POST /npcs`) */
  creaPng?: boolean;
}) {
  const [nati, setNati] = useState<{ id: number; nome: string }[]>([]);
  if (creaPng) {
    const npc = [...mondo.npc, ...nati.filter((n) => !mondo.npc.some((p) => p.id === n.id))];
    return (
      <SceltaRicerca id={id} label={label ?? "Persona"} disabled={disabled} value={value} onChange={onChange} placeholder="Cerca un PNG o un PG…"
        opzioni={[
          ...(nessuno ? [{ value: "nessuno", nome: "Nessuno (un incarico preso da sé)" }] : []),
          { value: "mondo", nome: "Il Mondo" },
          ...npc.map((p) => ({ value: chiave("npc", p.id), nome: p.nome, gruppo: "PNG" })),
          ...mondo.pg.map((p) => ({ value: chiave("pg", p.id), nome: p.nome, gruppo: "PG" })),
        ]}
        crea={{ etichetta: (t) => `+ Crea il PNG «${t}»`, gruppo: "PNG", fai: async (nome) => {
          const n = await api.createNpc({ name: nome });
          setNati((x) => [...x, { id: n.id, nome: n.name }]);
          return chiave("npc", n.id);
        } }} />
    );
  }
  return (
    <select className="input" id={id} value={value} disabled={disabled} aria-label={label} onChange={(e) => onChange(e.target.value)}>
      {nessuno && <option value="nessuno">Nessuno (un incarico preso da sé)</option>}
      <option value="mondo">Il Mondo</option>
      <optgroup label="PNG">{mondo.npc.map((p) => <option key={p.id} value={chiave("npc", p.id)}>{p.nome}</option>)}</optgroup>
      <optgroup label="PG">{mondo.pg.map((p) => <option key={p.id} value={chiave("pg", p.id)}>{p.nome}</option>)}</optgroup>
    </select>
  );
}

/** Il valore del menu per un'entità della risposta (origine o committente); chi non c'è più torna «mondo». */
export function chiaveDi(e: { tipo: string; id: number | null }, nessuno = false): string {
  if (e.tipo === "pg" || e.tipo === "npc") return chiave(e.tipo, e.id);
  if (e.tipo === "nessuno" || (e.tipo === "assente" && nessuno)) return "nessuno";
  return "mondo";
}

/** La rarità sulle 8 della scala. Senza `vuota` è necessaria (D275: la rarità di una missione): la voce vuota è solo
 *  «Scegli la rarità…» e non si sceglie; con `vuota` (una ricompensa) si può lasciare vuota. */
export function SceltaRarita({ id, value, onChange, vuota, disabled }: {
  id?: string; value: string; onChange: (v: string) => void; vuota?: string; disabled?: boolean;
}) {
  const rarita = useRarita();
  return (
    <select className="input" id={id} value={value} disabled={disabled} aria-required={vuota == null} aria-label={id ? undefined : "Rarità"} onChange={(e) => onChange(e.target.value)}>
      {vuota != null ? <option value="">{vuota}</option> : <option value="" disabled>Scegli la rarità…</option>}
      {rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
    </select>
  );
}

/** Una durata in tempo di gioco: quanto e unità; vuota = nessuna. `onChange` riceve i secondi, null se vuota,
 *  undefined se non valida. */
export function DurataCampo({ id, valore, onChange, disabled, placeholder = "—" }: {
  id?: string; valore: number | null; onChange: (s: number | null | undefined) => void; disabled?: boolean; placeholder?: string;
}) {
  const [q, setQ] = useState(() => (valore ? unitaDi(valore).quanto : ""));
  const [u, setU] = useState(() => (valore ? unitaDi(valore).unita : "h"));
  const cambia = (nq: string, nu: string) => { setQ(nq); setU(nu); onChange(secondiDi(nq, nu)); };
  return (
    <span className="mi-durata">
      <input className="input num" id={id} inputMode="decimal" value={q} placeholder={placeholder} disabled={disabled} onChange={(e) => cambia(e.target.value, u)} />
      <select className="input" aria-label="Unità" value={u} disabled={disabled} onChange={(e) => cambia(q, e.target.value)}>
        <option value="min">min</option><option value="h">ore</option><option value="g">giorni</option>
      </select>
    </span>
  );
}

/* ---------------- ricompense ---------------- */
/** Le ricompense di un finale (probabili) o della chiusura (vere): un testo e/o una voce del catalogo (che cosa è lo
 *  dice la voce, D252), rarità, quantità per un tipo che si dà in più copie, per ciascuno o una sola (D251), durata per
 *  un tipo che dura (D272). */
export function RicompenseEditor({ righe, onChange, voci, disabled, vere }: {
  righe: BozzaRicompensa[]; onChange: (r: BozzaRicompensa[]) => void; voci: VoceEditor[]; disabled?: boolean;
  /** alla chiusura: le voci che non si danno a un personaggio restano solo registrate */
  vere?: boolean;
}) {
  const perTipo = new Map<string, VoceEditor[]>();
  // scelta 3911: si scelgono solo le voci che si danno a un personaggio (e quella già scelta); il resto è un testo
  for (const v of voci) if (v.si_da || righe.some((r) => r.voce_id === v.id)) perTipo.set(v.tipo_nome, [...(perTipo.get(v.tipo_nome) ?? []), v]);
  const cambia = (i: number, p: Partial<BozzaRicompensa>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  return (
    <div className="stack mi-ric">
      {righe.length === 0 && <p className="small muted">{vere ? "Nessuna ricompensa: la chiusura registra solo com'è andata." : "Nessuna ricompensa probabile."}</p>}
      {righe.map((b, i) => {
        const v = voci.find((x) => x.id === b.voce_id) ?? null;
        return (
          <div key={i} className="mi-ric-r">
            <select className="input" aria-label={`Ricompensa ${i + 1}: voce del catalogo`} value={b.voce_id ?? ""} disabled={disabled}
              title="Una voce del catalogo (un oggetto, un titolo, un talento, uno status, un'abilità…): che cosa è lo dice la voce. Vuota: solo il testo"
              onChange={(e) => cambia(i, { voce_id: e.target.value ? Number(e.target.value) : null, toglie: false })}>
              <option value="">Solo testo</option>
              {[...perTipo.entries()].map(([t, vs]) => (
                <optgroup key={t} label={t}>{vs.map((x) => <option key={x.id} value={x.id}>{x.nome}{x.si_da ? "" : " (non si dà)"}</option>)}</optgroup>
              ))}
            </select>
            <input className="input" aria-label={`Ricompensa ${i + 1}: testo`} maxLength={200} value={b.testo} disabled={disabled}
              placeholder={v ? "Nota (facoltativa)" : "Che cos'è"} onChange={(e) => cambia(i, { testo: e.target.value })} />
            <SceltaRarita value={b.rarita} vuota="rarità —" disabled={disabled} onChange={(rarita) => cambia(i, { rarita })} />
            <select className="input" aria-label={`Ricompensa ${i + 1}: a chi`} value={b.per_ciascuno ? "c" : "u"} disabled={disabled}
              title="Per ciascuno: arriva a ognuno di chi incassa. Una sola: va al capogruppo (o al PG titolare), che poi la divide"
              onChange={(e) => cambia(i, { per_ciascuno: e.target.value === "c" })}>
              <option value="c">per ciascuno</option><option value="u">una sola</option>
            </select>
            {v?.si_toglie && (
              <select className="input" aria-label={`Ricompensa ${i + 1}: dà o toglie`} value={b.toglie ? "t" : "d"} disabled={disabled}
                title="Dà la voce a chi incassa, oppure gliela toglie (uno status e i suoi derivati, come la Purificazione toglie una maledizione)"
                onChange={(e) => cambia(i, { toglie: e.target.value === "t" })}>
                <option value="d">dà</option><option value="t">toglie</option>
              </select>
            )}
            {v?.quantita && !b.toglie && (
              <input className="input num mi-q" aria-label={`Ricompensa ${i + 1}: quantità`} inputMode="numeric" placeholder="×1" value={b.quantita} disabled={disabled}
                onChange={(e) => cambia(i, { quantita: e.target.value })} />
            )}
            {v?.durata && !b.toglie && (
              <span className="mi-durata" title={v.durata_necessaria
                ? "Quanto dura: va scritta, perché la durata suggerita è «finché l'origine lo mantiene» e qui nessuno lo mantiene"
                : "Quanto dura. Vuota: la durata suggerita dalla voce del catalogo"}>
                <input className="input num" aria-label={`Ricompensa ${i + 1}: durata`} inputMode="decimal" placeholder={v.durata_necessaria ? "quanto?" : "suggerita"}
                  aria-required={v.durata_necessaria || undefined} value={b.durataQ} disabled={disabled}
                  onChange={(e) => cambia(i, { durataQ: e.target.value })} />
                <select className="input" aria-label="Unità" value={b.durataU} disabled={disabled} onChange={(e) => cambia(i, { durataU: e.target.value })}>
                  <option value="min">min</option><option value="h">ore</option><option value="g">giorni</option>
                </select>
              </span>
            )}
            <button type="button" className="btn ghost icon" aria-label={`Togli la ricompensa ${i + 1}`} title="Togli" disabled={disabled}
              onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
            {vere && v && !v.si_da && <span className="xs muted mi-largo">«{v.nome}» non si dà a un personaggio: resta registrata.</span>}
          </div>
        );
      })}
      <div><button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaRicompensa()])}>+ Ricompensa</button></div>
    </div>
  );
}

/** Le bozze come si mandano, o il primo errore. */
export function ricompenseDaBozze(righe: BozzaRicompensa[], voci: VoceEditor[]): { errore: string; righe: ReturnType<typeof ricompensaDa>[] } {
  const e = righe.map((b, i) => erroreRicompensa(b, i) || erroreDurata(b, i, voci.find((v) => v.id === b.voce_id))).find(Boolean) ?? "";
  return { errore: e, righe: e ? [] : righe.map((b) => ricompensaDa(b, voci.find((v) => v.id === b.voce_id)?.durata ?? false)) };
}

/* ---------------- obiettivi ---------------- */
/** Un obiettivo: in una partecipazione aperta si spunta (D246), si conta (D245, D258: il conteggio pieno spunta, il
 *  Master può togliere la spunta) e si rivela; `pieno` = anche modificarlo e toglierlo. */
export function ObiettivoRiga({ o, modifica, pieno, busy, onPatch, onTogli }: {
  o: Obiettivo; modifica: boolean; pieno?: boolean; busy: boolean;
  onPatch: (b: { spuntato?: boolean; conteggio?: number; rivelato?: boolean; testo?: string; conteggio_totale?: number | null; reputazione?: { verso: string; id?: number; valore: number }[] }) => unknown;
  onTogli?: () => void;
}) {
  const [testo, setTesto] = useState(o.testo);
  useEffect(() => setTesto(o.testo), [o.testo]);
  const nascosto = o.segreto && !o.rivelato;
  const tip = [o.testo, o.segreto ? (o.rivelato ? "Segreto, rivelato ai titolari." : "Segreto: i titolari non lo vedono finché non lo riveli.") : "",
    o.conteggio_totale != null ? `Conteggio ${o.conteggio} di ${o.conteggio_totale}: arrivato al numero si spunta da solo.` : "",
    o.reputazione?.length ? `Fatto, dà: ${o.reputazione.map(testoRepMissione).join("; ")}` : ""].filter(Boolean).join("\n");
  return (
    <div className={`mi-ob${o.spuntato ? " fatto" : ""}${nascosto ? " segreto" : ""}`} title={tip}>
      {modifica
        ? <input type="checkbox" checked={o.spuntato} disabled={busy} aria-label={`Spunta: ${o.testo}`} onChange={(e) => onPatch({ spuntato: e.target.checked })} />
        : <span aria-hidden="true" className="mi-ob-segno">{o.spuntato ? "✓" : "·"}</span>}
      {pieno && onTogli
        ? <input className="input mi-ob-t" aria-label="Testo dell'obiettivo" value={testo} maxLength={300} disabled={busy}
            onChange={(e) => setTesto(e.target.value)} onBlur={() => { if (testo.trim() && testo.trim() !== o.testo) onPatch({ testo: testo.trim() }); }} />
        : <span className="mi-ob-t small">{o.testo}</span>}
      {o.segreto && <span className={`chip ${o.rivelato ? "muted" : "violet"}`}>{o.rivelato ? "rivelato" : "segreto"}</span>}
      {o.conteggio_totale != null && (
        <span className="mi-conta">
          {modifica && <button type="button" className="btn ghost tv-mini" disabled={busy || o.conteggio <= 0} aria-label={`Meno uno: ${o.testo}`} onClick={() => onPatch({ conteggio: o.conteggio - 1 })}>−</button>}
          <span className="mono xs">{testoConteggio(o)}</span>
          {modifica && <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Più uno: ${o.testo}`} onClick={() => onPatch({ conteggio: o.conteggio + 1 })}>+</button>}
        </span>
      )}
      {o.segreto && modifica && (
        <button type="button" className="btn ghost tv-mini" disabled={busy} title={o.rivelato ? "Torna nascosto ai titolari" : "I titolari lo vedono da adesso"}
          onClick={() => onPatch({ rivelato: !o.rivelato })}>{o.rivelato ? "Nascondi" : "Rivela"}</button>
      )}
      {pieno && onTogli && <RepObiettivo righe={o.reputazione ?? []} busy={busy} onSalva={(r) => onPatch({ reputazione: r })} />}
      {pieno && onTogli && <button type="button" className="btn ghost icon" disabled={busy} aria-label={`Togli l'obiettivo: ${o.testo}`} title="Togli" onClick={onTogli}>✕</button>}
    </div>
  );
}

/** Aggiungere un obiettivo (D245: in corso d'opera), con un conteggio facoltativo e segreto. */
export function NuovoObiettivo({ busy, onAggiungi }: { busy: boolean; onAggiungi: (b: { testo: string; conteggio_totale: number | null; segreto: boolean }) => Promise<boolean> }) {
  const [testo, setTesto] = useState("");
  const [tot, setTot] = useState("");
  const [segreto, setSegreto] = useState(false);
  const [blocco, setBlocco] = useState(false);
  const n = tot.trim() ? Number(tot) : null;
  const valido = testo.trim() && (n == null || (Number.isInteger(n) && n >= 1));
  async function vai(e: React.FormEvent) {
    e.preventDefault();
    if (!valido) return;
    if (await onAggiungi({ testo: testo.trim(), conteggio_totale: n, segreto })) { setTesto(""); setTot(""); setSegreto(false); }
  }
  // D (studio sull'inserimento): più obiettivi insieme, uno per riga, con la chiamata della riga singola
  if (blocco) {
    return (
      <RigheInBlocco label="Obiettivi, uno per riga" busy={busy} cosa="obiettivi" placeholder={"Trova la mappa\nRaccogli indizi ×3\nScorta la carovana"}
        aiuto="Un obiettivo per riga. «×3» in fondo alla riga è il conteggio («raccogli 3 indizi»). La casella «segreti» vale per tutti"
        aggiungi={(r) => onAggiungi({ testo: r.testo, conteggio_totale: r.quanti, segreto })} chiudi={() => { setBlocco(false); setSegreto(false); }}
        extra={<label className="small mi-check" title="Tutti i nuovi obiettivi sono segreti: i titolari non li vedono finché non li riveli">
          <input type="checkbox" checked={segreto} disabled={busy} onChange={(e) => setSegreto(e.target.checked)} /> segreti</label>} />
    );
  }
  return (
    <form className="mi-nuovo" onSubmit={vai}>
      <input className="input" aria-label="Nuovo obiettivo" placeholder="Nuovo obiettivo" maxLength={300} value={testo} disabled={busy} onChange={(e) => setTesto(e.target.value)} />
      <input className="input num mi-q" aria-label="Quante volte (facoltativo)" title="Un conteggio: «raccogli 3 indizi». Vuoto = nessun conteggio" placeholder="n" inputMode="numeric"
        value={tot} disabled={busy} onChange={(e) => setTot(e.target.value)} />
      <label className="small mi-check" title="Un risvolto inatteso: i titolari non lo vedono finché non lo riveli"><input type="checkbox" checked={segreto} disabled={busy} onChange={(e) => setSegreto(e.target.checked)} /> segreto</label>
      <button type="submit" className="btn tv-mini" disabled={busy || !valido}>Aggiungi</button>
      <button type="button" className="btn ghost tv-mini" disabled={busy} title="Più obiettivi insieme: uno per riga" onClick={() => setBlocco(true)}>Più righe</button>
    </form>
  );
}

/* ---------------- finali ---------------- */
/** Un finale in una riga: stato (aperto, pronto, scaduto, raggiunto), scadenza rispetto all'orologio, committente;
 *  il dettaglio (condizioni, ricompense probabili, missione successiva) nel tooltip. */
export function FinaleRiga({ f, obiettivi, children }: { f: Finale; obiettivi: Obiettivo[]; children?: ReactNode }) {
  const st = statoVisto(f);
  const cond = f.condizioni.map((id) => obiettivi.find((o) => o.id === id)).filter((o): o is Obiettivo => !!o);
  const scad = testoScadenza(f);
  const tip = [
    `${f.titolo}${f.fallimento ? " (fallimento)" : ""}`, f.descrizione ?? "",
    `Committente: ${nomeEntita(f.committente)}${f.committente.vivo ? "" : " — morto o non c'è più"}`,
    cond.length ? `Condizioni: ${cond.map((o) => `${o.spuntato ? "✓" : "·"} ${o.testo}`).join("; ")}` : "Nessuna condizione: si chiude quando vuoi.",
    f.ricompense.length ? `Ricompense probabili: ${f.ricompense.map(testoRicompensa).join("; ")}` : "",
    f.exp_pct ? `EXP: ${testoExp(f.exp_pct)}, da sola alla chiusura` : "",
    f.reputazione?.length ? `Reputazione: ${f.reputazione.map(testoRepMissione).join("; ")}` : "",
    f.apre_missione ? `Apre la missione successiva «${f.apre_missione.titolo}» (la confermi tu)` : "",
    f.scade_a != null ? `Scadenza: ${testoOrologio(f.scade_a)}` : "",
    f.segreto ? (f.rivelato ? "Segreto, rivelato." : "Segreto: i titolari non lo vedono.") : "",
  ].filter(Boolean).join("\n");
  return (
    <div className={`mi-fi mi-fi-${st}`} title={tip}>
      <span className={`chip ${CHIP_STATO[st]}`}>{st}</span>
      <span className="mi-fi-t small">{f.titolo}{f.fallimento && <span className="muted"> · fallimento</span>}</span>
      {f.segreto && <span className={`chip ${f.rivelato ? "muted" : "violet"}`}>{f.rivelato ? "rivelato" : "segreto"}</span>}
      {!f.committente.vivo && <span className="chip bad">committente</span>}
      {scad && <span className={`xs ${st === "scaduto" ? "pl-bad" : "muted"}`}>{scad}</span>}
      {cond.length > 0 && st !== "raggiunto" && <span className="mono xs muted">{fatti(cond)}</span>}
      {!!f.exp_pct && <span className="mono xs muted" title="L'EXP che dà a ogni PG che incassa, alla chiusura">+{String(f.exp_pct).replace(".", ",")}% EXP</span>}
      {children}
    </div>
  );
}

/** Il modulo di un finale (D247, D248): titolo, fallimento, committente, condizioni (gli obiettivi dello stesso
 *  proprietario), ricompense probabili, scadenza, visibilità, missione successiva. Per il modello la scadenza è una
 *  durata dall'apertura; per una partecipazione è il tempo che resta da adesso (D261). */
/** Più finali insieme, uno per riga (P10): nascono con il solo titolo, il resto si scrive con «Modifica». */
export function FinaliInBlocco({ proprietario, busy, run, onMissione, chiudi }: {
  proprietario: { missione_id: number } | { partecipazione_id: number }; busy: boolean;
  run: <T>(fn: () => Promise<T>) => Promise<T | undefined>; onMissione: (m: Missione) => void; chiudi: () => void;
}) {
  return (
    <RigheInBlocco label="Finali, uno per riga" busy={busy} cosa="finali" nomeQuanti={null} maxLen={120} placeholder={"La gemma torna al tempio\nLa gemma è venduta\nLa gemma è perduta"}
      aiuto="Un finale per riga, con il solo titolo. Committente, condizioni, ricompense e se è un fallimento si scrivono dopo, con «Modifica»"
      chiudi={chiudi}
      aggiungi={async (r) => { const m = await run(() => missioniApi.finale({ ...proprietario, titolo: r.testo })); if (m) onMissione(m); return !!m; }} />
  );
}

export function FinaleForm({ mondo, missioni, obiettivi, finale, proprietario, onSalvato, onAnnulla }: {
  mondo: Mondo; missioni: { id: number; titolo: string }[]; obiettivi: Obiettivo[]; finale?: Finale;
  proprietario: { missione_id: number } | { partecipazione_id: number };
  onSalvato: (m: Missione) => void; onAnnulla: () => void;
}) {
  const { busy, run } = useAzione();
  const diPartecipazione = "partecipazione_id" in proprietario;
  const [titolo, setTitolo] = useState(finale?.titolo ?? "");
  const [descrizione, setDescrizione] = useState(finale?.descrizione ?? "");
  const [fallimento, setFallimento] = useState(finale?.fallimento ?? false);
  const [committente, setCommittente] = useState(finale ? chiaveDi(finale.committente, true) : "nessuno");
  const [segreto, setSegreto] = useState(finale?.segreto ?? false);
  const [rivelato, setRivelato] = useState(finale?.rivelato ?? false);
  // la scadenza: per il modello la durata; per una partecipazione con scadenza il tempo che resta da adesso
  const scadIniziale = finale ? (diPartecipazione && finale.scade_a != null ? finale.secondi_rimasti || null : finale.scadenza_s) : null;
  const [scad, setScad] = useState<number | null | undefined>(scadIniziale);
  const [scadToccata, setScadToccata] = useState(false);
  const [cond, setCond] = useState<number[]>(finale?.condizioni ?? []);
  const [ric, setRic] = useState<BozzaRicompensa[]>(() => (finale ? ricompenseProposte(finale.ricompense).map(bozzaRicompensa) : []));
  const [apre, setApre] = useState<string>(finale?.apre_missione ? String(finale.apre_missione.id) : "");
  const [rep, setRep] = useState<BozzaRepMissione[]>(() => (finale?.reputazione ?? []).map((x) => bozzaRepMissione(x)));
  const [exp, setExp] = useState(finale?.exp_pct ? String(finale.exp_pct).replace(".", ",") : "");
  const [err, setErr] = useState<string | null>(null);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (!titolo.trim()) { setErr("Dai un titolo al finale."); return; }
    const expPct = expDa(exp);
    if (expPct === undefined) { setErr("L'EXP è una percentuale di livello, da 0 in su (15 = 15% della barra)."); return; }
    if (scad === undefined) { setErr("La scadenza non è valida."); return; }
    const r = ricompenseDaBozze(ric, mondo.voci);
    if (r.errore) { setErr(r.errore); return; }
    const errRep = erroreRepMissione(rep);
    if (errRep) { setErr(errRep); return; }
    const c = daChiave(committente);
    const corpo: FinaleCorpo = {
      titolo: titolo.trim(), descrizione: descrizione.trim() || null, fallimento,
      committente: { tipo: c.tipo as Committente["tipo"], ...(c.id != null ? { id: c.id } : {}) },
      condizioni: cond, ricompense: r.righe, apre_missione_id: apre ? Number(apre) : null, reputazione: repMissioneDa(rep),
      exp_pct: expPct,
    };
    if (!finale) {
      Object.assign(corpo, proprietario, { segreto, scadenza_s: scad });
      const m = await run(() => missioniApi.finale(corpo as FinaleCorpo & { titolo: string }));
      if (m) onSalvato(m);
      return;
    }
    if (finale.segreto) corpo.rivelato = rivelato;
    if (scadToccata) {
      if (!diPartecipazione || scad == null) corpo.scadenza_s = scad;
      else if (finale.scadenza_s != null && finale.scade_a != null) corpo.secondi_rimasti = scad;
      else corpo.scadenza_s = scad;
    }
    const m = await run(() => missioniApi.modificaFinale(finale.id, corpo));
    if (m) onSalvato(m);
  }

  const idb = `mi-fin-${finale?.id ?? "n"}`;
  return (
    <form className="mi-form" onSubmit={salva}>
      <label className="field mi-largo"><span className="label">Titolo del finale</span>
        <input className="input" maxLength={120} value={titolo} disabled={busy} onChange={(e) => setTitolo(e.target.value)} autoFocus={!finale} /></label>
      <label className="field mi-largo"><span className="label">Descrizione</span>
        <textarea className="input" rows={2} maxLength={5000} value={descrizione} disabled={busy} onChange={(e) => setDescrizione(e.target.value)} /></label>
      <label className="field"><span className="label" title="Chi nel mondo giudica l'operato; se muore il Master è avvisato">Committente</span>
        <SceltaPersona mondo={mondo} value={committente} onChange={setCommittente} nessuno disabled={busy} label="Committente" creaPng /></label>
      <div className="field"><label className="label" htmlFor={`${idb}-s`} title={diPartecipazione && finale?.scade_a != null
        ? "Il tempo che resta, da adesso, sull'orologio della campagna. Vuoto = nessuna scadenza"
        : "Quanto tempo di gioco dall'apertura della partecipazione. Vuoto = nessuna scadenza"}>
        {diPartecipazione && finale?.scade_a != null ? "Tempo che resta" : "Scadenza"}</label>
        <DurataCampo id={`${idb}-s`} valore={scadIniziale} disabled={busy} onChange={(s) => { setScad(s); setScadToccata(true); }} /></div>
      <div className="row mi-largo mi-checks">
        <label className="small mi-check" title="Anche il fallimento è un finale, con il suo committente e le sue ricompense"><input type="checkbox" checked={fallimento} disabled={busy} onChange={(e) => setFallimento(e.target.checked)} /> è un fallimento</label>
        {!finale && <label className="small mi-check" title="I titolari non lo vedono finché non lo riveli"><input type="checkbox" checked={segreto} disabled={busy} onChange={(e) => setSegreto(e.target.checked)} /> segreto</label>}
        {finale?.segreto && <label className="small mi-check"><input type="checkbox" checked={rivelato} disabled={busy} onChange={(e) => setRivelato(e.target.checked)} /> rivelato</label>}
      </div>
      <fieldset className="mi-largo mi-fs">
        <legend className="label" title="Gli obiettivi da spuntare perché il finale sia pronto. Nessuna: è sempre pronto">Condizioni</legend>
        {obiettivi.length ? (
          <div className="mi-chips">{obiettivi.map((o) => (
            <label key={o.id} className={`chip ${cond.includes(o.id) ? "violet" : "muted"} mi-check`} title={o.testo}>
              <input type="checkbox" checked={cond.includes(o.id)} disabled={busy}
                onChange={(e) => setCond(e.target.checked ? [...cond, o.id] : cond.filter((x) => x !== o.id))} /> {o.testo}
            </label>
          ))}</div>
        ) : <span className="small muted">Nessun obiettivo: il finale è sempre pronto.</span>}
      </fieldset>
      <label className="field"><span className="label" title="D509: alla chiusura con questo finale arriva da sola, intera a ogni PG che incassa, con il level up. In % di un livello: 15 = 15% della barra. Vuoto = nessuna">EXP a ciascuno (% di livello)</span>
        <input className="input num" inputMode="decimal" value={exp} placeholder="—" disabled={busy} onChange={(e) => setExp(e.target.value)} /></label>
      <fieldset className="mi-largo mi-fs">
        <legend className="label" title="Un indizio, non una promessa: quella vera la scegli alla chiusura">Ricompense probabili</legend>
        <RicompenseEditor righe={ric} onChange={setRic} voci={mondo.voci} disabled={busy} />
      </fieldset>
      <fieldset className="mi-largo mi-fs">
        <legend className="label" title="Alla chiusura con questo finale cambia per ognuno dei PG che incassano, verso il committente (se è un PNG) o verso chi scegli">Reputazione</legend>
        <RepMissioneEditor righe={rep} onChange={setRep} disabled={busy} />
      </fieldset>
      <label className="field mi-largo"><span className="label" title="Chiuso con questo finale, il promemoria la propone; la apri tu">Missione successiva</span>
        <select className="input" value={apre} disabled={busy} onChange={(e) => setApre(e.target.value)}>
          <option value="">Nessuna</option>
          {[...missioni, ...(finale?.apre_missione && !missioni.some((x) => x.id === finale.apre_missione?.id) ? [finale.apre_missione] : [])]
            .map((x) => <option key={x.id} value={x.id}>{x.titolo}</option>)}
        </select></label>
      <div className="row mi-largo">
        <InlineError message={err} />
        <span className="spacer" />
        <button type="button" className="btn ghost" disabled={busy} onClick={onAnnulla}>Annulla</button>
        <button type="submit" className="btn primary" disabled={busy}>{finale ? "Salva il finale" : "Aggiungi il finale"}</button>
      </div>
    </form>
  );
}

/* ---------------- la chiusura ---------------- */
/** Che cosa è arrivato a chi (D262): «consegnata» o «non consegnabile» con il motivo; senza voci del catalogo lo dice
 *  (le ricompense solo testo le dà il Master a voce), così chiudere dice sempre com'è andata. */
export function Consegne({ esito }: { esito: Pick<EsitoChiusura, "consegne" | "note" | "reputazione"> }) {
  // scelta 4281: anche i cambi di reputazione (D335), come li scrive il resoconto
  const rep = righeReputazioneChiusura(esito.reputazione);
  const giaDette = new Set([...esito.consegne.flatMap((c) => c.note), ...rep.flatMap((r) => r.note)]);
  return (
    <>
      {esito.consegne.length > 0 ? (
        <ul className="mi-consegne scroll-y" aria-label="Che cosa è arrivato">
          {esito.consegne.map((c, i) => (
            <li key={i} title={c.note.join("\n") || undefined}>
              <span className={`chip ${c.consegnata ? "good" : "warn"}`}>{c.consegnata ? "consegnata" : "non consegnabile"}</span>
              <span className="small"><b>{c.voce ?? "—"}</b> → {c.a.nome || "nessuno"}</span>
              {!c.consegnata && c.note.length > 0 && <span className="xs muted mi-largo">{c.note.join(" ")}</span>}
            </li>
          ))}
        </ul>
      ) : <p className="small muted">Nessuna voce del catalogo da consegnare: le ricompense solo testo le dai tu, a voce.</p>}
      {rep.length > 0 && (
        <ul className="mi-consegne scroll-y" aria-label="Reputazione">
          {rep.map((r, i) => (
            <li key={i} title={[`Da ${r.da}`, ...r.note].join("\n")}>
              <span className={`chip ${r.cambiata ? "good" : "warn"}`}>{r.cambiata ? "reputazione" : "non cambiata"}</span>
              <span className="small">{r.pg ? <><b>{r.pg}</b> → </> : null}{r.bersaglio} <span className="mono">{r.delta}</span>
                {r.cambiata && <> · ora <span className="mono">{r.valore}</span>{r.fascia ? ` (${r.fascia})` : ""}</>}</span>
              {!r.cambiata && r.note.length > 0 && <span className="xs muted mi-largo">{r.note.join(" ")}</span>}
            </li>
          ))}
        </ul>
      )}
      {esito.note.filter((n) => !giaDette.has(n)).map((n, i) => <p key={i} className="small">{n}</p>)}
    </>
  );
}

/** L'esito di una chiusura fuori dalla finestra (promemoria, editor): resta finché il Master non lo toglie, anche se
 *  la partecipazione chiusa sparisce dalla lista (prova al tavolo del 01–02/12). */
export interface EsitoChiuso { pid: number; titolo: string; finale: string; fallimento: boolean; esito: EsitoChiusura }
export function EsitiChiusure({ esiti, onVia }: { esiti: EsitoChiuso[]; onVia: (pid: number) => void }) {
  if (!esiti.length) return null;
  return (
    <div className="stack mi-esiti" aria-label="Esiti delle chiusure">
      {esiti.map((x) => (
        <div key={x.pid} className="sysmsg gold mi-esito" role="status">
          <span className="row"><span className="tag">[CHIUSA]</span>
            <span className="small">«{x.titolo}» {x.fallimento ? "fallita" : "riuscita"} con «{x.finale}».</span>
            <span className="spacer" />
            <button type="button" className="btn ghost icon" aria-label={`Togli l'esito di «${x.titolo}»`} title="Visto" onClick={() => onVia(x.pid)}>✕</button></span>
          <Consegne esito={x.esito} />
        </div>
      ))}
    </div>
  );
}

/** D279: i report mandati al committente, dal più recente: chi a chi, quando, gli obiettivi fatti e la nota; il
 *  dettaglio (obiettivo per obiettivo) nel tooltip. Lo usano il Master e il giocatore. */
export function ReportElenco({ report, titolo = "Report al committente" }: { report: Report[]; titolo?: string }) {
  return (
    <div className="mi-blocco">
      <span className="label" title="Il committente PG non vede le spunte dal vivo, ma ciò che il titolare gli riferisce">{titolo} <span className="mono xs muted">{report.length}</span></span>
      <ul className="mi-report scroll-y">
        {report.slice().reverse().map((r) => (
          <li key={r.id} className="small" title={r.obiettivi.map((o) => `${o.spuntato ? "✓" : "·"} ${o.testo}${o.conteggio_totale != null ? ` (${o.conteggio} di ${o.conteggio_totale})` : ""}`).join("\n") || "Nessun obiettivo"}>
            <span className="xs muted">{testoOrologio(r.ora)} · {nomeEntita(r.da)} → {nomeEntita(r.a)}</span>{" "}
            <span className="mono xs">{fatti(r.obiettivi)}</span>
            {r.nota && <span className="mi-largo"> «{r.nota}»</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Il testo breve di un esito, per il messaggio che compare in ogni caso. */
export function testoEsito(titolo: string, finale: string, e: EsitoChiusura): string[] {
  const ok = e.consegne.filter((c) => c.consegnata).length, no = e.consegne.length - ok;
  return [`«${titolo}» chiusa con «${finale}».`,
    e.consegne.length ? `Consegne: ${ok} consegnate${no ? `, ${no} non consegnabili` : ""}.` : "Nessuna voce del catalogo da consegnare."];
}

/** D252, D257, D262: il Master chiude con un finale pronto, sceglie le ricompense vere (partendo dalle probabili), chi
 *  incassa se il party è cambiato (D251); poi vede che cosa è arrivato e il resoconto. */
export function Chiusura({ m, p, f, mondo, onFine, onChiusa }: {
  m: Missione; p: Partecipazione; f: Finale; mondo: Mondo; onFine: (m: Missione | null) => void;
  /** subito, appena chiusa: chi sta sopra tiene l'esito anche se questa finestra sparisce */
  onChiusa?: (e: EsitoChiusura) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const { busy, run } = useAzione();
  const [ric, setRic] = useState<BozzaRicompensa[]>(() => ricompenseProposte(f.ricompense).map(bozzaRicompensa));
  const [incassano, setIncassano] = useState<Incassano | "">(p.incassano ?? "");
  const [err, setErr] = useState<string | null>(null);
  const [esito, setEsito] = useState<EsitoChiusura | null>(null);
  // D509: l'EXP vera (parte da quella del finale) e il destino degli obiettivi rimasti aperti
  const [exp, setExp] = useState(f.exp_pct ? String(f.exp_pct).replace(".", ",") : "");
  const aperti = p.obiettivi.filter((o) => !o.spuntato);
  const [destino, setDestino] = useState<Record<number, EsitoAperto>>({});
  const [apriNuova, setApriNuova] = useState(true);
  const esitoDi = (id: number): EsitoAperto => destino[id] ?? "non_fatto";
  const spostati = aperti.filter((o) => esitoDi(o.id) === "nuova").length;
  useEffect(() => { const d = ref.current; if (d && !d.open) d.showModal(); }, []);

  const gruppo = p.titolare.tipo === "gruppo" ? mondo.gruppi.find((g) => g.id === p.titolare.id) ?? null : null;
  const cambiato = gruppo ? partyCambiato(p.membri_apertura, gruppo.membri) : false;
  const capo = gruppo?.capogruppo ?? null;
  const unaSolaVoce = ric.some((b) => b.voce_id != null && !b.per_ciascuno);

  async function chiudi() {
    setErr(null);
    const r = ricompenseDaBozze(ric, mondo.voci);
    if (r.errore) { setErr(r.errore); return; }
    if (gruppo && cambiato && !incassano) { setErr("Il party è cambiato dall'apertura: scegli chi incassa."); return; }
    const expPct = expDa(exp);
    if (expPct === undefined) { setErr("L'EXP è una percentuale di livello, da 0 in su (15 = 15% della barra)."); return; }
    const out = await run(() => missioniApi.chiudi(p.id, {
      finale_id: f.id, ricompense: r.righe, ...(gruppo && incassano ? { incassano } : {}), exp_pct: expPct ?? 0,
      obiettivi_aperti: aperti.map((o) => ({ obiettivo_id: o.id, esito: esitoDi(o.id) })), apri_nuova: apriNuova,
    }));
    if (out) { setEsito(out); onChiusa?.(out); }
  }
  const fine = (x: Missione | null) => { ref.current?.close(); onFine(x); };
  const res = esito?.partecipazioni.find((x) => x.id === p.id)?.resoconto ?? null;

  return (
    <dialog ref={ref} className="fg-dlg mi-dlg" aria-labelledby="mi-dlg-t" onCancel={(e) => { e.preventDefault(); fine(esito); }}>
      <div className="stack">
        <h2 id="mi-dlg-t" className="fg-dlg-t">Chiudi «{m.titolo}»</h2>
        <p className="small muted">{nomeEntita(p.titolare)} · finale «{f.titolo}»{f.fallimento ? " (fallimento)" : ""} · committente {nomeEntita(f.committente)}</p>
        {!esito ? <>
          <fieldset className="mi-fs">
            <legend className="label" title="Partono dalle probabili: le cambi come il giocatore ha giocato. Quelle con una voce del catalogo arrivano davvero">Ricompense vere</legend>
            <RicompenseEditor righe={ric} onChange={setRic} voci={mondo.voci} disabled={busy} vere />
          </fieldset>
          <label className="field"><span className="label" title="D509: intera a ogni PG che incassa, con il level up se supera il 100%. Parte da quella del finale; vuoto = nessuna">EXP a ciascuno (% di livello)</span>
            <input className="input num" inputMode="decimal" value={exp} placeholder="nessuna" disabled={busy} onChange={(e) => setExp(e.target.value)} /></label>
          {aperti.length > 0 && (
            <fieldset className="mi-fs">
              <legend className="label" title="D509: che cosa succede a ogni obiettivo ancora aperto. «Fatto» si spunta prima di chiudere">Obiettivi ancora aperti</legend>
              {aperti.map((o) => (
                <label key={o.id} className="field mi-inline"><span className="small">{o.testo}</span>
                  <select className="input" value={esitoDi(o.id)} disabled={busy} aria-label={`Che cosa succede a «${o.testo}»`}
                    onChange={(e) => setDestino({ ...destino, [o.id]: e.target.value as EsitoAperto })}>
                    <option value="non_fatto">Non fatto (resta così nella storia)</option>
                    <option value="fatto">Fatto</option>
                    <option value="nuova">In una missione nuova</option>
                  </select></label>
              ))}
              {spostati > 0 && <label className="small mi-check" title="La missione nuova (con gli obiettivi spostati) si apre subito per lo stesso titolare; altrimenti la apri tu dall'editor">
                <input type="checkbox" checked={apriNuova} disabled={busy} onChange={(e) => setApriNuova(e.target.checked)} /> apri subito la missione nuova per {nomeEntita(p.titolare)}</label>}
            </fieldset>
          )}
          {gruppo && (
            <label className="field"><span className="label" title="Se il party è cambiato durante la missione, scegli tu">Chi incassa{cambiato ? " (il party è cambiato)" : ""}</span>
              <select className="input" value={incassano} disabled={busy} onChange={(e) => setIncassano(e.target.value as Incassano | "")}>
                <option value="">{cambiato ? "Scegli…" : "I membri di adesso (il party non è cambiato)"}</option>
                <option value="apertura">I membri all'apertura ({p.membri_apertura.filter((x) => x.tipo === "pg").map((x) => x.nome).join(", ") || "nessun PG"})</option>
                <option value="chiusura">I membri di adesso ({gruppo.membri.filter((x) => x.tipo === "pg").map((x) => x.nome).join(", ") || "nessun PG"})</option>
              </select></label>
          )}
          {gruppo && unaSolaVoce && (
            <p className={`small ${capo?.tipo === "pg" ? "muted" : "pl-bad"}`}>
              {capo?.tipo === "pg" ? `Le ricompense «una sola» vanno al capogruppo, ${capo.nome}, che poi le divide.`
                : <>Una ricompensa «una sola» va al capogruppo, e il gruppo non ne ha uno che sia un PG: sceglilo in <Link to="/master/catalogo/gruppi">Catalogo → Gruppi</Link>, o rendila «per ciascuno».</>}
            </p>
          )}
          <InlineError message={err} />
          <div className="row fg-dlg-foot">
            <button type="button" className="btn ghost" disabled={busy} onClick={() => fine(null)}>Annulla</button>
            <button type="button" className="btn primary" disabled={busy} onClick={chiudi}>{busy ? "Chiusura…" : "Chiudi la missione"}</button>
          </div>
        </> : <>
          <div className="sysmsg gold" role="status"><span className="tag">[CHIUSA]</span>
            <span className="small">{f.fallimento ? "Fallita" : "Riuscita"} con «{f.titolo}».</span>
            {res && <span className="small">Obiettivi fatti {res.obiettivi_fatti.length} di {res.obiettivi} · segreti rivelati {res.segreti_rivelati.obiettivi.length + res.segreti_rivelati.finali.length} di {res.segreti.obiettivi.length + res.segreti.finali.length} · finali scaduti {res.finali_scaduti.length} · tempo impiegato {durataBreve(res.secondi_impiegati)}</span>}
            {res && <span className="small">Incassano: {res.incassano.map((x) => x.nome).join(", ") || "nessuno"}{res.capogruppo ? ` · capogruppo ${res.capogruppo.nome}` : ""}</span>}
          </div>
          <Consegne esito={esito} />
          <div className="row fg-dlg-foot"><button type="button" className="btn primary" onClick={() => fine(esito)}>Fatto</button></div>
        </>}
      </div>
    </dialog>
  );
}

/* ---------------- una partecipazione ---------------- */
/** Una partecipazione (D244): i suoi obiettivi e i suoi finali, la sua chiusura. Sulla plancia (compatta) si spunta,
 *  si conta, si rivela e si chiude; nell'editor (`pieno`) anche si aggiunge, si cambia e si toglie. */
export function PartecipazioneVista({ m, p, mondo, pieno, onMissione, onChiusa, extra, missioni = [] }: {
  m: Missione; p: Partecipazione; mondo: Mondo | null; pieno?: boolean; onMissione: (m: Missione) => void;
  /** l'esito di una chiusura, appena chiusa: il promemoria e l'editor lo tengono in vista */
  onChiusa?: (x: EsitoChiuso) => void;
  /** le missioni fra cui scegliere la successiva di un finale */
  missioni?: { id: number; titolo: string }[];
  /** altro da mostrare sotto (l'editor: concessioni della partecipazione) */
  extra?: ReactNode;
}) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [chiudo, setChiudo] = useState<Finale | null>(null);
  const [finaleAperto, setFinaleAperto] = useState<number | "nuovo" | "blocco" | null>(null);
  const aperta = p.stato === "aperta";
  const aggiorna = async (fn: () => Promise<Missione>) => { const r = await run(fn); if (r) onMissione(r); return !!r; };

  return (
    <div className="mi-part stack">
      <div className="mi-blocco">
        <span className="label">Obiettivi <span className="mono xs muted">{fatti(p.obiettivi)}</span></span>
        {p.obiettivi.length === 0 && <p className="small muted">Nessun obiettivo.</p>}
        {p.obiettivi.map((o) => (
          <ObiettivoRiga key={o.id} o={o} modifica={aperta} pieno={pieno && aperta} busy={busy}
            onPatch={(b) => aggiorna(() => missioniApi.modificaObiettivo(o.id, b))}
            onTogli={pieno && aperta ? async () => { if (await conferma(`Togliere l'obiettivo «${o.testo}» da questa partecipazione?`)) aggiorna(() => missioniApi.eliminaObiettivo(o.id)); } : undefined} />
        ))}
        {aperta && <NuovoObiettivo busy={busy} onAggiungi={(b) => aggiorna(() => missioniApi.obiettivo({ partecipazione_id: p.id, ...b }))} />}
      </div>
      <div className="mi-blocco">
        <span className="label">Finali</span>
        {p.finali.length === 0 && <p className="small muted">Nessun finale: aggiungine uno.</p>}
        {p.finali.map((f) => (
          <div key={f.id}>
            <FinaleRiga f={f} obiettivi={p.obiettivi}>
              {aperta && statoVisto(f) === "pronto" && <button type="button" className="btn primary tv-mini" disabled={busy || !mondo} onClick={() => setChiudo(f)}
                title="Le condizioni sono spuntate: chiudi con questo finale e scegli le ricompense vere">Chiudi</button>}
              {aperta && f.stato === "scaduto" && !f.scadenza_vista && <button type="button" className="btn ghost tv-mini" disabled={busy}
                title="L'avviso del finale scaduto sparisce" onClick={() => aggiorna(() => missioniApi.modificaFinale(f.id, { scadenza_vista: true }))}>Visto</button>}
              {aperta && f.segreto && !f.rivelato && <button type="button" className="btn ghost tv-mini" disabled={busy}
                onClick={() => aggiorna(() => missioniApi.modificaFinale(f.id, { rivelato: true }))}>Rivela</button>}
              {pieno && aperta && <button type="button" className="btn ghost tv-mini" disabled={busy} aria-expanded={finaleAperto === f.id}
                title="Committente (lo eredita qualcuno), tempo che resta, condizioni, ricompense" onClick={() => setFinaleAperto(finaleAperto === f.id ? null : f.id)}>Modifica</button>}
              {pieno && aperta && <button type="button" className="btn ghost icon" disabled={busy} aria-label={`Togli il finale ${f.titolo}`} title="Togli"
                onClick={async () => { if (await conferma(`Togliere il finale «${f.titolo}» da questa partecipazione?`)) aggiorna(() => missioniApi.eliminaFinale(f.id)); }}>✕</button>}
            </FinaleRiga>
            {pieno && mondo && finaleAperto === f.id && (
              <FinaleForm mondo={mondo} missioni={missioni} obiettivi={p.obiettivi} finale={f} proprietario={{ partecipazione_id: p.id }}
                onSalvato={(x) => { onMissione(x); setFinaleAperto(null); }} onAnnulla={() => setFinaleAperto(null)} />
            )}
          </div>
        ))}
        {aperta && (finaleAperto === "nuovo" && mondo
          ? <FinaleForm mondo={mondo} missioni={missioni} obiettivi={p.obiettivi} proprietario={{ partecipazione_id: p.id }}
              onSalvato={(x) => { onMissione(x); setFinaleAperto(null); }} onAnnulla={() => setFinaleAperto(null)} />
          : finaleAperto === "blocco"
            ? <FinaliInBlocco proprietario={{ partecipazione_id: p.id }} busy={busy} run={run} onMissione={onMissione} chiudi={() => setFinaleAperto(null)} />
            : <div className="row"><button type="button" className="btn ghost tv-mini" disabled={busy || !mondo} onClick={() => setFinaleAperto("nuovo")}
                title="Un finale solo per questa partecipazione (anche quando sono scaduti tutti)">+ Finale</button>
              <button type="button" className="btn ghost tv-mini" disabled={busy} title="Più finali insieme: uno per riga" onClick={() => setFinaleAperto("blocco")}>Più righe</button></div>)}
      </div>
      {(p.report?.length ?? 0) > 0 && <ReportElenco report={p.report ?? []} />}
      {!aperta && <Chiusa p={p} m={m} busy={busy} onMissione={onMissione} run={run} />}
      {pieno && aperta && p.titolare.tipo === "gruppo" && (
        <label className="field mi-inline"><span className="label" title="Se il party cambia durante la missione, chi incassa lo scegli tu (anche alla chiusura)">Chi incassa</span>
          <select className="input" value={p.incassano ?? ""} disabled={busy} onChange={(e) => aggiorna(() => missioniApi.incassano(p.id, (e.target.value || null) as Incassano | null))}>
            <option value="">da scegliere se il party cambia</option><option value="apertura">i membri all'apertura</option><option value="chiusura">i membri alla chiusura</option>
          </select></label>
      )}
      {extra}
      {pieno && aperta && (
        <div className="row">
          <span className="xs muted">Aperta da {durataBreve(p.secondi_trascorsi)} di gioco</span><span className="spacer" />
          <button type="button" className="btn danger tv-mini" disabled={busy} title="Toglie la partecipazione con i suoi obiettivi e finali: serve a correggere un'apertura sbagliata"
            onClick={async () => {
              if (!await conferma(`Annullare la partecipazione di ${nomeEntita(p.titolare)} a «${m.titolo}»? Se ne vanno i suoi obiettivi, i suoi finali e ciò che concedeva.`)) return;
              const r = await run(() => missioniApi.annulla(p.id));
              if (r) { toast("MISSIONI", [`Partecipazione di ${nomeEntita(p.titolare)} annullata.`]); if ("id" in r) onMissione(r as Missione); }
            }}>Annulla la partecipazione</button>
        </div>
      )}
      {chiudo && mondo && <Chiusura m={m} p={p} f={chiudo} mondo={mondo}
        onChiusa={(e) => {
          toast("MISSIONI", testoEsito(m.titolo, chiudo.titolo, e), { gold: true });
          onChiusa?.({ pid: p.id, titolo: m.titolo, finale: chiudo.titolo, fallimento: chiudo.fallimento, esito: e });
        }}
        onFine={(x) => { setChiudo(null); if (x) onMissione(x); }} />}
    </div>
  );
}

/** Una partecipazione chiusa: com'è finita, le ricompense vere, la missione successiva da decidere (D259). */
function Chiusa({ p, m, busy, onMissione, run }: {
  p: Partecipazione; m: Missione; busy: boolean; onMissione: (m: Missione) => void; run: <T>(fn: () => Promise<T>) => Promise<T | undefined>;
}) {
  const toast = useToast();
  const f = p.finali.find((x) => x.id === p.finale_raggiunto?.id);
  const res = p.resoconto;
  async function successiva(apri: boolean) {
    const r = await run(() => missioniApi.successiva(p.id, apri));
    if (!r) return;
    toast("MISSIONI", [apri ? `«${r.titolo}» aperta per ${nomeEntita(p.titolare)}.` : `«${r.titolo}» scartata.`], { gold: apri });
    const x = await run(() => missioniApi.dettaglio(m.id));
    if (x) onMissione(x);
  }
  return (
    <div className="mi-blocco">
      <span className="label">Com'è finita</span>
      <span className="small">{p.finale_raggiunto ? `${p.finale_raggiunto.fallimento ? "Fallita" : "Riuscita"} con «${p.finale_raggiunto.titolo}»` : "Chiusa"}
        {p.chiusa_ora != null ? ` · ${testoOrologio(p.chiusa_ora)}` : ""}</span>
      {p.ricompense.length > 0 && <span className="small" title={p.ricompense.map(testoRicompensa).join("\n")}>Ricompense: {p.ricompense.map((r) => r.voce?.nome || r.testo).join(", ")}</span>}
      {res && <span className="xs muted" title={[...(res.consegne ?? []).map((c) => `${c.voce} → ${c.a.nome}: ${c.consegnata ? "consegnata" : c.note.join(" ")}`),
        ...righeReputazioneChiusura(res.reputazione).map((r) => r.cambiata ? `Reputazione: ${r.pg} → ${r.bersaglio} ${r.delta}, ora ${r.valore}${r.fascia ? ` (${r.fascia})` : ""}` : `Reputazione ${r.delta} non cambiata: ${r.note.join(" ")}`)].join("\n") || undefined}>
        Obiettivi fatti {res.obiettivi_fatti.length} di {res.obiettivi} · tempo {durataBreve(res.secondi_impiegati)} · incassano {res.incassano.map((x) => x.nome).join(", ") || "nessuno"}</span>}
      {f?.apre_missione && p.successiva == null && (
        <div className="row"><span className="small">È pronta «{f.apre_missione.titolo}».</span><span className="spacer" />
          <button type="button" className="btn primary tv-mini" disabled={busy} onClick={() => successiva(true)}>Apri</button>
          <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => successiva(false)}>Scarta</button></div>
      )}
      {p.successiva && <span className="xs muted">Missione successiva {p.successiva}.</span>}
    </div>
  );
}

/** La riga di una partecipazione: titolo, titolare, rarità, obiettivi fatti, finali pronti. */
export function TestaPartecipazione({ m, p }: { m: Missione; p: Partecipazione }) {
  const pronti = p.finali.filter((f) => statoVisto(f) === "pronto").length;
  const scaduti = p.finali.filter((f) => f.stato === "scaduto").length;
  return (
    <>
      <span className="mi-riga-t">{m.titolo}</span>
      <span className="xs muted mi-riga-chi">{nomeEntita(p.titolare)}</span>
      <RarityChip rarity={m.rarita_nome} />
      <span className="mono xs muted" title="Obiettivi spuntati">{fatti(p.obiettivi)}</span>
      {pronti > 0 && <span className="chip good" title="Finali con le condizioni spuntate: si possono chiudere">pronto</span>}
      {scaduti > 0 && <span className="chip bad" title="Finali scaduti">{scaduti} scad.</span>}
    </>
  );
}
