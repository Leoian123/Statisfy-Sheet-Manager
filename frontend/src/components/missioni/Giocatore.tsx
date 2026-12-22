/* Le missioni del giocatore (passo 3; D250, D254, D263, D267, D274, D275): solo ciò che il suo PG conosce, come lo
   manda il server (`GET /api/missioni?pg_id=`). La tab «Missioni» della scheda: le offerte da decidere, le missioni in
   corso con obiettivi, finali, scadenze e ricompense probabili, quelle che giudica da committente, quelle che conosce
   soltanto, la sua storia; condividere, proporne una, annotarla nel diario. Sulla plancia una finestra piccola, in
   sola lettura. Righe compatte, il dettaglio nel tooltip; liste lunghe che scorrono dentro il loro pannello. */
import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { missioniApi, type DestinatariMissione, type ElencoMissioni, type Finale, type Missione, type Obiettivo, type OffertaMissione, type OffertaPng, type Partecipazione } from "../../api/missioni";
import type { Ticket } from "../../api/tickets";
import { useAppData } from "../../auth/AppData";
import { useAuth } from "../../auth/AuthContext";
import {
  CHIP_STATO, committenti, committentiPg, daChiave, chiave, datore, decideIo, durataBreve, erroreProposta, fatti, nomeEntita, offerteDi,
  prossimaScadenza, statoVisto, testoConteggio, testoExp, testoOfferta, testoOrologio, testoRicompensa, testoScadenza, vistaPg, type RigaPg,
} from "../../lib/missioni";
import { usePolling } from "../../lib/usePolling";
import { RarityChip } from "../RarityChip";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import { Win } from "../Win";
import { ReportElenco, SceltaRarita, useAzione } from "./Pezzi";
import "../../styles/missioni.css";

/** Le missioni di un PG come le vede il suo giocatore (il Master: come le vede il giocatore), ogni 20 secondi. */
export function useMissioniPg(pgId: number) {
  const [dati, setDati] = useState<ElencoMissioni | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const carica = useCallback(async () => {
    try { setDati(await missioniApi.elenco(pgId)); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [pgId]);
  usePolling(carica, 20000, [carica]);
  return { dati, err, carica };
}

/* ---------------- righe in sola lettura ---------------- */
function ObiettivoPg({ o, pgId, onFatto }: { o: Obiettivo; pgId?: number; onFatto?: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  // D558: il giocatore dice fatto un passo; è una richiesta, lo spunta il Master se accetta
  async function fatto() {
    if (pgId == null) return;
    if (await run(() => missioniApi.passoFatto(o.id, { pg_id: pgId, nota: "" }))) {
      toast("MISSIONI", [`«${o.testo}»: hai detto al Master che è fatto. Lo spunta lui, se accetta.`]);
      onFatto?.();
    }
  }
  const tip = [o.testo, o.segreto ? "Un risvolto che il Master ti ha fatto conoscere." : "",
    o.conteggio_totale != null ? `Conteggio ${testoConteggio(o)}: arrivato al numero è fatto.` : "", o.spuntato ? "Fatto." : ""].filter(Boolean).join("\n");
  return (
    <div className={`mi-ob${o.spuntato ? " fatto" : ""}`} title={tip}>
      <span aria-hidden="true" className="mi-ob-segno">{o.spuntato ? "✓" : "·"}</span>
      <span className="mi-ob-t small">{o.testo}</span>
      {o.segreto && <span className="chip violet">segreto</span>}
      {o.conteggio_totale != null && <span className="mono xs">{testoConteggio(o)}</span>}
      {pgId != null && !o.spuntato && <button type="button" className="btn ghost tv-mini" disabled={busy}
        title="Dillo al Master: è una richiesta, e il passo si spunta se l'accetta" onClick={() => void fatto()}>Fatto?</button>}
    </div>
  );
}

const STATO_PG: Record<string, string> = {
  aperto: "Aperto.", pronto: "Le sue condizioni sono fatte: il Master può chiudere la missione con questo finale.",
  scaduto: "Scaduto: il tempo è finito.", raggiunto: "È il finale raggiunto.",
};

function FinalePg({ f, obiettivi }: { f: Finale; obiettivi: Obiettivo[] }) {
  const cond = f.condizioni.map((id) => obiettivi.find((o) => o.id === id)).filter((o): o is Obiettivo => !!o);
  // al giocatore «pronto» dice che ha fatto ciò che serve: un finale senza condizioni o un fallimento resta «aperto»
  const st = statoVisto(f) === "pronto" && (!cond.length || f.fallimento) ? "aperto" : statoVisto(f);
  const scad = testoScadenza(f);
  const tip = [`${f.titolo}${f.fallimento ? " (fallimento)" : ""}`, f.descrizione ?? "", STATO_PG[st],
    f.committente.tipo !== "nessuno" ? `Committente: ${nomeEntita(f.committente)}` : "",
    cond.length ? `Condizioni: ${cond.map((o) => `${o.spuntato ? "✓" : "·"} ${o.testo}`).join("; ")}` : "",
    f.ricompense.length ? `Ricompense probabili: ${f.ricompense.map(testoRicompensa).join("; ")}` : "",
    f.exp_pct ? `EXP: ${testoExp(f.exp_pct)}, alla chiusura` : "",
    f.scade_a != null ? `Scadenza: ${testoOrologio(f.scade_a)}` : "",
    f.apre_missione ? `Apre «${f.apre_missione.titolo}»` : ""].filter(Boolean).join("\n");
  return (
    <div className={`mi-fi mi-fi-${st}`} title={tip}>
      <span className={`chip ${CHIP_STATO[st]}`}>{st}</span>
      <span className="mi-fi-t small">{f.titolo}{f.fallimento && <span className="muted"> · fallimento</span>}</span>
      {scad && <span className={`xs ${st === "scaduto" ? "pl-bad" : "muted"}`}>{scad}</span>}
      {cond.length > 0 && st !== "raggiunto" && <span className="mono xs muted" title="Condizioni fatte">{fatti(cond)}</span>}
      {(f.ricompense.length > 0 || !!f.exp_pct) && <span className="xs muted mi-largo">↳ {[testoExp(f.exp_pct), ...f.ricompense.map(testoRicompensa)].filter(Boolean).join(" · ")}</span>}
    </div>
  );
}

/** La riga chiusa di una partecipazione: titolo, rarità, titolare, obiettivi fatti, la scadenza più vicina. */
function TestaPg({ m, p, ruolo }: { m: Pick<Missione, "titolo" | "rarita_nome" | "origine">; p: Partecipazione; ruolo?: string }) {
  const scad = prossimaScadenza(p.finali);
  const da = datore(m, p.finali);  // N38: chi l'ha data, anche nella riga di «Gioca»
  return (
    <>
      <span className="mi-riga-t">{m.titolo}</span>
      <RarityChip rarity={m.rarita_nome} />
      <span className="xs muted mi-riga-chi" title={ruolo === "committente" ? "La fa: tu la giudichi da committente" : "Chi la fa"}>{nomeEntita(p.titolare)}</span>
      {da && ruolo !== "committente" && <span className="xs muted" title="Chi ti ha dato la missione (il committente)">da {da}</span>}
      {p.obiettivi.length > 0 && <span className="mono xs muted" title="Obiettivi fatti">{fatti(p.obiettivi)}</span>}
      {scad != null && <span className={`chip ${scad <= 86400 ? "warn" : "muted"}`} title="La scadenza più vicina di un finale aperto, sull'orologio della campagna">fra {durataBreve(scad)}</span>}
    </>
  );
}

/** Dentro una partecipazione: la descrizione, i committenti, gli obiettivi e i finali che conosce, con le azioni. */
function DentroPg({ m, p, azioni, pgId, onFatto }: { m: Missione; p: Partecipazione; azioni?: ReactNode; pgId?: number; onFatto?: () => void }) {
  const chiDice = p.stato === "aperta" && !p.riferita ? pgId : undefined;
  const chi = committenti(p.finali);
  const report = p.report ?? [];
  return (
    <div className="mi-dentro">
      {m.descrizione && <p className="small mi-desc">{m.descrizione}</p>}
      <span className="xs muted">
        {[m.livello_consigliato ? `Livello consigliato ${m.livello_consigliato}` : "", chi ? `Committente: ${chi}` : "",
          p.stato === "aperta" && p.secondi_trascorsi > 0 ? `In corso da ${durataBreve(p.secondi_trascorsi)} di gioco` : ""].filter(Boolean).join(" · ")}
      </span>
      <div className="mi-blocco">
        <span className="label" title={p.riferita ? "Le spunte che ti sono state riferite nell'ultimo report, non quelle di adesso" : undefined}>
          {p.riferita ? "Obiettivi, come ti sono stati riferiti" : "Obiettivi"} <span className="mono xs muted">{fatti(p.obiettivi)}</span></span>
        {p.riferita && !report.length && <p className="small muted">Nessun report, per ora: non sai come sta andando finché chi la fa non te lo riferisce.</p>}
        {p.obiettivi.length ? p.obiettivi.map((o) => <ObiettivoPg key={o.id} o={o} pgId={chiDice} onFatto={onFatto} />) : <p className="small muted">Nessun obiettivo, per ora.</p>}
      </div>
      {report.length > 0 && <ReportElenco report={report} titolo={p.riferita ? "Report ricevuti" : "Report mandati al committente"} />}
      <div className="mi-blocco">
        <span className="label">Finali</span>
        {p.finali.length ? p.finali.map((f) => <FinalePg key={f.id} f={f} obiettivi={p.obiettivi} />) : <p className="small muted">Nessun finale che tu conosca.</p>}
      </div>
      {azioni}
    </div>
  );
}

/* ---------------- condividere (D267, D274) ---------------- */
/** Offrire la missione al PG di un altro giocatore o a un gruppo, con il proprio progresso o da capo. */
function Condividi({ p, pgId, onFatto, onAnnulla }: { p: Partecipazione; pgId: number; onFatto: () => void; onAnnulla: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [dest, setDest] = useState<DestinatariMissione | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [a, setA] = useState("");
  const [progresso, setProgresso] = useState(false);
  useEffect(() => {
    let vivo = true;
    missioniApi.destinatari().then((d) => { if (vivo) setDest(d); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  async function vai(e: FormEvent) {
    e.preventDefault();
    const x = daChiave(a);
    const id = x.id;
    if (id == null) return;
    const o = await run(() => missioniApi.condividi(p.id, { da_pg_id: pgId, ...(x.tipo === "gruppo" ? { a_gruppo_id: id } : { a_pg_id: id }), con_progresso: progresso }));
    if (o) { toast("MISSIONI", [`Offerta mandata: ${testoOfferta(o, false)}.`, "La partecipazione nasce quando la accetta."], { gold: true }); onFatto(); }
  }
  const gruppo = p.titolare.tipo === "gruppo" ? p.titolare.id : null;
  return (
    <form className="mi-veloce" onSubmit={vai}>
      {!dest ? (err ? <InlineError message={err} /> : <Loading />) : <>
        <select className="input" aria-label="A chi la offri" value={a} disabled={busy} onChange={(e) => setA(e.target.value)}>
          <option value="">A chi la offri…</option>
          {dest.gruppi.length > 0 && <optgroup label="Gruppi (la partecipazione è del gruppo)">
            {dest.gruppi.filter((g) => g.id !== gruppo).map((g) => <option key={g.id} value={chiave("gruppo", g.id)}>{g.nome}</option>)}
          </optgroup>}
          <optgroup label="PG degli altri giocatori">
            {dest.pg.filter((x) => x.id !== pgId).map((x) => <option key={x.id} value={chiave("pg", x.id)}>{x.nome}{x.giocatore ? ` (${x.giocatore})` : ""}</option>)}
          </optgroup>
        </select>
        <label className="small mi-check" title="Sì: chi riceve parte dagli obiettivi che hai fatto adesso, poi ognuno va per conto suo. No: parte da capo. Ciò che non conosci resta nascosto anche a lui">
          <input type="checkbox" checked={progresso} disabled={busy} onChange={(e) => setProgresso(e.target.checked)} /> con il mio progresso</label>
        <span className="row mi-largo">
          <span className="xs muted">La accetta o la rifiuta lui; entro i limiti della missione, con le stesse scadenze.</span>
          <span className="spacer" />
          <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={onAnnulla}>Annulla</button>
          <button type="submit" className="btn primary tv-mini" disabled={busy || !a}>Offri</button>
        </span>
      </>}
    </form>
  );
}

/* ---------------- riferire al committente (D279) ---------------- */
/** Il titolare manda un report al PG committente: gli obiettivi che sceglie di riferire (D285: può tacerne, non
 *  mentire; di partenza tutti quelli che conosce), com'erano adesso, e una nota. */
function Riferisci({ p, pgId, onFatto, onAnnulla }: { p: Partecipazione; pgId: number; onFatto: () => void; onAnnulla: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const chi = committentiPg(p.finali, pgId);
  const [a, setA] = useState(chi.length === 1 ? String(chi[0].id) : "");
  const [nota, setNota] = useState("");
  const [scelti, setScelti] = useState<Set<number>>(() => new Set(p.obiettivi.map((o) => o.id)));
  const riferiti = p.obiettivi.filter((o) => scelti.has(o.id));
  async function vai(e: FormEvent) {
    e.preventDefault();
    if (!a) return;
    const r = await run(() => missioniApi.report(p.id, { da_pg_id: pgId, a_pg_id: Number(a), nota: nota.trim(),
      obiettivi: riferiti.map((o) => o.id) }));
    if (r) {
      toast("MISSIONI", [`Report mandato a ${chi.find((x) => x.id === Number(a))?.nome ?? "il committente"}: ${riferiti.length} obiettivi riferiti, ${fatti(riferiti)} fatti.`,
        "Vede le spunte di adesso; quelle che verranno, al prossimo report."], { gold: true });
      onFatto();
    }
  }
  return (
    <form className="mi-veloce" onSubmit={vai} aria-label="Manda un report al committente">
      {chi.length > 1 ? (
        <select className="input" aria-label="A quale committente" value={a} disabled={busy} onChange={(e) => setA(e.target.value)}>
          <option value="">A quale committente…</option>
          {chi.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
        </select>
      ) : <span className="small">A {chi[0]?.nome}</span>}
      {p.obiettivi.length > 0 && (
        <span className="mi-largo row" style={{ flexWrap: "wrap", gap: 6 }} title="Scegli che cosa riferire; ciò che taci il committente non lo sa da questo report">
          {p.obiettivi.map((o) => (
            <label key={o.id} className="chip">
              <input type="checkbox" checked={scelti.has(o.id)} disabled={busy}
                onChange={() => setScelti((s) => { const n = new Set(s); if (n.has(o.id)) n.delete(o.id); else n.add(o.id); return n; })} />
              {" "}{o.testo}
            </label>
          ))}
        </span>
      )}
      <textarea className="input mi-largo" rows={2} maxLength={2000} value={nota} disabled={busy} placeholder="Una nota (facoltativa): com'è andata, che cosa manca"
        aria-label="Nota del report" onChange={(e) => setNota(e.target.value)} />
      <span className="row mi-largo">
        <span className="xs muted">Il committente non vede le spunte dal vivo: vede ciò che gli riferisci (gli obiettivi spuntati qui, com'erano adesso).</span>
        <span className="spacer" />
        <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={onAnnulla}>Annulla</button>
        <button type="submit" className="btn primary tv-mini" disabled={busy || !a}>Manda</button>
      </span>
    </form>
  );
}

/** Le offerte da decidere (accetta, rifiuta) e quelle fatte e ancora aperte (ritira). Un'offerta al gruppo con il
 *  capogruppo la decide lui (D278): agli altri membri si dice chi. */
function Offerte({ arrivo, fatte, pgId, onFatto }: { arrivo: OffertaMissione[]; fatte: OffertaMissione[]; pgId: number; onFatto: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  async function decidi(o: OffertaMissione, esito: "accetta" | "rifiuta" | "ritira") {
    const r = await run(() => missioniApi.decidiOfferta(o.id, esito));
    if (!r) return;
    toast("MISSIONI", [esito === "accetta" ? `Accettata: ${o.missione?.titolo ?? "la missione"} è anche tua.` : esito === "rifiuta" ? "Offerta rifiutata." : "Offerta ritirata."], { gold: esito === "accetta" });
    onFatto();
  }
  if (!arrivo.length && !fatte.length) return <p className="small muted">Nessuna offerta.</p>;
  return (
    <div className="mi-avvisi" role="status" aria-label="Offerte di condivisione">
      {arrivo.map((o) => (
        <div key={o.id} className="mi-avv mi-offerta" title={o.missione?.descrizione || undefined}>
          {o.missione && <RarityChip rarity={o.missione.rarita_nome} />}
          <span className="small">{testoOfferta(o, true)}</span>
          {decideIo(o, pgId) ? (
            <span className="mi-avv-act">
              <button type="button" className="btn primary tv-mini" disabled={busy} onClick={() => decidi(o, "accetta")}
                title="Nasce la tua partecipazione, entro i limiti della missione e con le stesse scadenze">Accetta</button>
              <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => decidi(o, "rifiuta")}>Rifiuta</button>
            </span>
          ) : <span className="xs muted" title="Un'offerta al gruppo la decide il capogruppo">la decide il capogruppo, {nomeEntita(o.decide)}</span>}
        </div>
      ))}
      {fatte.map((o) => (
        <div key={o.id} className="mi-avv mi-offerta-fatta">
          <span className="small muted">{testoOfferta(o, false)}: aspetta la risposta.</span>
          <span className="mi-avv-act"><button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => decidi(o, "ritira")}>Ritira</button></span>
        </div>
      ))}
    </div>
  );
}

/* ---------------- proporre una missione (D254, D275) ---------------- */
/** Il giocatore propone una missione per un suo PG: titolo, rarità (necessaria), livello, descrizione. Diventa una
 *  richiesta di decisione `missione`; il Master la accetta, anche ritoccata, e la struttura. */
export function ProponiMissione({ pgId, onCreated, onAnnulla }: { pgId?: number; onCreated?: (t: Ticket) => void; onAnnulla?: () => void }) {
  const { user } = useAuth();
  const { chars } = useAppData();
  const toast = useToast();
  const miei = (chars ?? []).filter((c) => c.owner_id === user?.id);
  const [pg, setPg] = useState(pgId != null ? String(pgId) : miei.length === 1 ? String(miei[0].id) : "");
  const [titolo, setTitolo] = useState("");
  const [rarita, setRarita] = useState("");
  const [livello, setLivello] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [motivo, setMotivo] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  async function invia(e: FormEvent) {
    e.preventDefault();
    const manca = erroreProposta({ pg, titolo, rarita, livello });
    if (manca) { setErr(manca); return; }
    setBusy(true); setErr(null);
    try {
      const t = await missioniApi.proponi({ pg_id: Number(pg), titolo: titolo.trim(), rarita, descrizione: descrizione.trim(),
        livello_consigliato: livello.trim() ? Number(livello) : null, motivazione: motivo.trim() });
      toast("RICHIESTE", [`Proposta inviata: «${titolo.trim()}».`, "Se il Master la accetta nasce la missione, aperta per il tuo personaggio."], { gold: true });
      setTitolo(""); setRarita(""); setLivello(""); setDescrizione(""); setMotivo("");
      onCreated?.(t);
    } catch (ex) { setErr(errorText(ex)); } finally { setBusy(false); }
  }
  const id = `mi-pr-${pgId ?? "x"}`;
  return (
    <form className="mi-form" onSubmit={invia} aria-label="Proponi una missione">
      {pgId == null && (
        <label className="field mi-largo"><span className="label">Per quale personaggio</span>
          <select className="input" value={pg} disabled={busy} onChange={(e) => setPg(e.target.value)}>
            <option value="">Scegli…</option>
            {miei.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select></label>
      )}
      <label className="field mi-largo"><span className="label">Titolo</span>
        <input className="input" maxLength={120} value={titolo} disabled={busy} placeholder="es. Riportare il gatto di Marta" onChange={(e) => setTitolo(e.target.value)} /></label>
      <div className="field"><label className="label" htmlFor={`${id}-r`} title="Quanto è difficile, sulle 8 rarità: una missione nasce con la sua. Il Master può cambiarla">Rarità</label>
        <SceltaRarita id={`${id}-r`} value={rarita} disabled={busy} onChange={setRarita} /></div>
      <label className="field"><span className="label">Livello consigliato</span>
        <input className="input num" inputMode="numeric" value={livello} placeholder="—" disabled={busy} onChange={(e) => setLivello(e.target.value)} /></label>
      <label className="field mi-largo"><span className="label">Descrizione</span>
        <textarea className="input" rows={3} maxLength={5000} value={descrizione} disabled={busy} placeholder="Che incarico ti prendi, da chi, perché" onChange={(e) => setDescrizione(e.target.value)} /></label>
      <label className="field mi-largo"><span className="label">Motivazione per il Master (facoltativa)</span>
        <input className="input" maxLength={2000} value={motivo} disabled={busy} onChange={(e) => setMotivo(e.target.value)} /></label>
      <div className="row mi-largo">
        <InlineError message={err} /><span className="spacer" />
        {onAnnulla && <button type="button" className="btn ghost" disabled={busy} onClick={onAnnulla}>Annulla</button>}
        <button type="submit" className="btn primary" disabled={busy}>{busy ? "Invio…" : "Proponi"}</button>
      </div>
      <span className="hint mi-largo">Obiettivi e finali li dà il Master quando la accetta.</span>
    </form>
  );
}

/** Nella pagina delle Richieste: il pulsante che apre la proposta di una missione. */
export function ProponiMissioneBox({ onCreated }: { onCreated: (t: Ticket) => void }) {
  const [aperto, setAperto] = useState(false);
  if (!aperto) {
    return <button type="button" className="btn rq-new-open" onClick={() => setAperto(true)}
      title="Ti prendi un incarico: proponi al Master una missione per un tuo personaggio">＋ Proponi una missione</button>;
  }
  return (
    <Win title="Proponi una missione" gold>
      <ProponiMissione onCreated={(t) => { setAperto(false); onCreated(t); }} onAnnulla={() => setAperto(false)} />
    </Win>
  );
}

/* ---------------- la tab della scheda ---------------- */
type Aperta = { k: string; condividi?: boolean; report?: boolean; prendi?: boolean } | null;

/** Una sezione della tab (D283): il titolo con il suo numero, sempre; vuota dice che non c'è nulla. */
function Sezione({ titolo, aiuto, n, vuota, children }: { titolo: string; aiuto?: string; n: number; vuota: string; children?: ReactNode }) {
  return (
    <section className="mi-blocco mi-sezione" aria-label={`${titolo}: ${n}`}>
      <span className="label" title={aiuto}>{titolo} <span className={`chip ${n ? "gold" : "muted"} mi-conto`}>{n}</span></span>
      {n ? children : <p className="small muted">{vuota}</p>}
    </section>
  );
}

/** Una lista di righe che si aprono, una alla volta. */
function Righe<T>({ righe, chiave: k, testa, dentro, aperta, setAperta }: {
  righe: T[]; chiave: (x: T) => string; testa: (x: T) => ReactNode; dentro: (x: T) => ReactNode;
  aperta: Aperta; setAperta: (a: Aperta) => void;
}) {
  return (
    <ul className="mi-righe scroll-y">
      {righe.map((x) => {
        const key = k(x), su = aperta?.k === key;
        return (
          <li key={key} className={su ? "aperta" : undefined}>
            <button type="button" className="mi-riga" aria-expanded={su} onClick={() => setAperta(su ? null : { k: key })}>{testa(x)}</button>
            {su && dentro(x)}
          </li>
        );
      })}
    </ul>
  );
}

/** D280: prendersi una missione che si conosce (una taglia affissa), per il PG o per il suo gruppo (la prende il
 *  capogruppo, D278). I limiti li controlla il server. D509: la stessa scelta per accettare una missione offerta da
 *  un PNG (`fai`), detta in chiaro (T153: «per il mio gruppo» non si capiva). */
function Prendi({ titolo, nome, etichetta = "Me la prendo", fai, onFatto, onAnnulla }: {
  titolo: string; nome: string; etichetta?: string; fai: (perGruppo: boolean) => Promise<unknown>; onFatto: () => void; onAnnulla: () => void;
}) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [gruppo, setGruppo] = useState(false);
  async function vai(e: FormEvent) {
    e.preventDefault();
    const r = await run(() => fai(gruppo));
    if (r) { toast("MISSIONI", [`«${titolo}» è in corso${gruppo ? " per il tuo gruppo" : ` per ${nome}`}.`, "La trovi fra le aperte; il Master la vede nel suo promemoria."], { gold: true }); onFatto(); }
  }
  return (
    <form className="mi-veloce" onSubmit={vai} aria-label={`Prendi «${titolo}»`}>
      <fieldset className="mi-largo mi-fs" disabled={busy}>
        <legend className="small">Chi la fa?</legend>
        <label className="small mi-check"><input type="radio" name="mi-chi" checked={!gruppo} onChange={() => setGruppo(false)} /> Solo {nome}</label>
        <label className="small mi-check" title="Se il gruppo ha un capogruppo, per il gruppo la prende lui"><input type="radio" name="mi-chi" checked={gruppo} onChange={() => setGruppo(true)} />
          {" "}Tutto il mio gruppo: la missione è del gruppo, la fanno e la vedono tutti i membri</label>
      </fieldset>
      <span className="row mi-largo">
        <span className="xs muted">Entro i limiti della missione (quante volte si chiude, quante volte la stessa persona).</span>
        <span className="spacer" />
        <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={onAnnulla}>Annulla</button>
        <button type="submit" className="btn primary tv-mini" disabled={busy}>{etichetta}</button>
      </span>
    </form>
  );
}

/** D509: le missioni offerte da un PNG: chi la offre, la nota, «Accetta» (come «Me la prendo», per sé o per il gruppo)
 *  e «Rifiuta» (esce dalle Offerte; il Master vede il rifiuto). */
function OffertePng({ offerte, nome, onFatto }: { offerte: OffertaPng[]; nome: string; onFatto: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [accetto, setAccetto] = useState<number | null>(null);
  async function rifiuta(o: OffertaPng) {
    const r = await run(() => missioniApi.decidiOffertaPng(o.id, "rifiuta"));
    if (r) { toast("MISSIONI", [`Hai rifiutato «${o.missione.titolo}».`, `${nomeEntita(o.da)} lo saprà dal Master.`]); onFatto(); }
  }
  return (
    <div className="mi-avvisi" role="status" aria-label="Missioni offerte da un PNG">
      {offerte.map((o) => (
        <div key={o.id} className="mi-avv mi-offerta" title={[o.missione.descrizione, o.missione.livello_consigliato ? `Livello consigliato ${o.missione.livello_consigliato}` : ""].filter(Boolean).join("\n") || undefined}>
          <RarityChip rarity={o.missione.rarita_nome} />
          <span className="small"><b>{nomeEntita(o.da)}</b> ti offre «{o.missione.titolo}»{o.nota ? <span className="muted">: {o.nota}</span> : null}</span>
          {accetto !== o.id && <span className="mi-avv-act">
            <button type="button" className="btn primary tv-mini" disabled={busy} onClick={() => setAccetto(o.id)}
              title="La prendi: si apre la tua partecipazione, entro i limiti della missione">Accetta</button>
            <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => rifiuta(o)}>Rifiuta</button>
          </span>}
          {accetto === o.id && <Prendi titolo={o.missione.titolo} nome={nome} etichetta="Accetta"
            fai={(g) => missioniApi.decidiOffertaPng(o.id, "accetta", g)} onAnnulla={() => setAccetto(null)}
            onFatto={() => { setAccetto(null); onFatto(); }} />}
        </div>
      ))}
    </div>
  );
}

/** La tab «Missioni» della scheda di un PG (D283): le sezioni «Offerte», «Aperte» e «Chiuse», sempre, ognuna con il
 *  suo numero; «Da committente» (D274, D279) e «Conosciute» (D280) quando ce ne sono. `dati` vengono da
 *  `useMissioniPg` (la scheda li legge anche per il conto sulla tab). Il Master le vede come il giocatore, con il
 *  collegamento all'editor. */
export function MissioniPg({ pgId, nome, dati, err, carica, master }: {
  pgId: number; nome: string; dati: ElencoMissioni | null; err: string | null; carica: () => Promise<void>; master: boolean;
}) {
  const [aperta, setAperta] = useState<Aperta>(null);
  const [proponi, setProponi] = useState(false);
  if (!dati) return err ? <InlineError message={err} /> : <Loading />;
  const v = vistaPg(dati, pgId);
  const off = offerteDi(dati.offerte, pgId);
  const offPng = (dati.offerte_png ?? []).filter((o) => o.a.id === pgId && o.stato === "aperta");
  const diario = (m: { id: number; titolo: string }) => `/diario?char=${pgId}&missione=${m.id}&titolo=${encodeURIComponent(m.titolo)}`;
  const chiudi = (k: string) => setAperta({ k });
  const azioni = ({ m, p }: RigaPg) => {
    const k = `p${p.id}`;
    const tiene = !p.riferita;
    const puoRiferire = !master && tiene && p.stato === "aperta" && committentiPg(p.finali, pgId).length > 0;
    return (
      <>
        <div className="row mi-azioni">
          {p.stato === "aperta" && !master && <button type="button" className="btn ghost tv-mini" aria-expanded={aperta?.k === k && !!aperta.condividi}
            title="Offrila al PG di un altro giocatore o a un gruppo" onClick={() => setAperta({ k, condividi: !aperta?.condividi })}>Condividi</button>}
          {puoRiferire && <button type="button" className="btn ghost tv-mini" aria-expanded={aperta?.k === k && !!aperta.report}
            title="Riferisci al committente come sta andando: vede le spunte di adesso e la tua nota, non quelle dal vivo"
            onClick={() => setAperta({ k, report: !aperta?.report })}>Manda un report</button>}
          {!master && <Link className="btn ghost tv-mini" to={diario(m)} title="Una pagina del diario con questa missione allegata">Annota nel diario</Link>}
          {master && <Link className="xs" to={`/master/missioni?m=${m.id}&p=${p.id}`}>Apri nell'editor</Link>}
        </div>
        {aperta?.k === k && aperta.condividi && <Condividi p={p} pgId={pgId} onAnnulla={() => chiudi(k)}
          onFatto={() => { chiudi(k); void carica(); }} />}
        {aperta?.k === k && aperta.report && <Riferisci p={p} pgId={pgId} onAnnulla={() => chiudi(k)}
          onFatto={() => { chiudi(k); void carica(); }} />}
      </>
    );
  };
  const nOfferte = off.arrivo.length + off.fatte.length + offPng.length;
  return (
    <div className="stack mi-pg">
      <InlineError message={err} />
      {!v.inCorso.length && !v.giudica.length && !v.conosciute.length && !v.storia.length && !nOfferte && (
        <p className="small muted">{master ? `${nome} non conosce nessuna missione.` : `${nome} non conosce nessuna missione. Se ti prendi un incarico, proponilo al Master.`}</p>
      )}
      <Sezione titolo="Offerte" n={nOfferte} vuota="Nessuna offerta da decidere."
        aiuto="Le missioni che un PNG ti offre, quelle che altri giocatori offrono a te o al tuo gruppo (Accetta, Rifiuta) e quelle che hai offerto tu (Ritira)">
        {offPng.length > 0 && (master
          ? <p className="small muted">{offPng.map((o) => `${nomeEntita(o.da)} offre «${o.missione.titolo}»: aspetta la risposta.`).join(" ")}</p>
          : <OffertePng offerte={offPng} nome={nome} onFatto={() => void carica()} />)}
        {(off.arrivo.length > 0 || off.fatte.length > 0 || !offPng.length) && <Offerte arrivo={off.arrivo} fatte={off.fatte} pgId={pgId} onFatto={() => void carica()} />}
      </Sezione>
      <Sezione titolo="Aperte" n={v.inCorso.length} vuota="Nessuna missione in corso." aiuto="Le missioni che fa (lui o il suo gruppo): obiettivi e finali che conosce">
        <Righe righe={v.inCorso} chiave={({ p }) => `p${p.id}`} aperta={aperta} setAperta={setAperta}
          testa={({ m, p }) => <TestaPg m={m} p={p} />} dentro={(r) => <DentroPg m={r.m} p={r.p} azioni={azioni(r)}
            pgId={master ? undefined : pgId} onFatto={() => void carica()} />} />
      </Sezione>
      {v.giudica.length > 0 && (
        <Sezione titolo="Da committente" n={v.giudica.length} vuota=""
          aiuto="Le partecipazioni di cui giudica un finale: non vede le spunte dal vivo, ma i report che chi la fa gli manda">
          <Righe righe={v.giudica} chiave={({ p }) => `p${p.id}`} aperta={aperta} setAperta={setAperta}
            testa={({ m, p }) => <TestaPg m={m} p={p} ruolo="committente" />} dentro={(r) => <DentroPg m={r.m} p={r.p} azioni={azioni(r)} />} />
        </Sezione>
      )}
      {v.conosciute.length > 0 && (
        <Sezione titolo="Conosciute" n={v.conosciute.length} vuota=""
          aiuto="Missioni che conosce senza farle (una taglia affissa, un incarico di cui ha sentito parlare): se vuole, se la prende">
          <Righe righe={v.conosciute} chiave={(m) => `m${m.id}`} aperta={aperta} setAperta={setAperta}
            testa={(m) => <><span className="mi-riga-t">{m.titolo}</span><RarityChip rarity={m.rarita_nome} /><span className="xs muted">{nomeEntita(m.origine)}</span>
              {m.ferma_al && <span className="chip muted" title="L'hai rifiutata: la conosci com'era allora, senza ciò che è successo dopo">rifiutata</span>}</>}
            dentro={(m) => (
              <div className="mi-dentro">
                {m.descrizione && <p className="small mi-desc">{m.descrizione}</p>}
                {m.livello_consigliato && <span className="xs muted">Livello consigliato {m.livello_consigliato}</span>}
                {m.obiettivi.length > 0 && <div className="mi-blocco"><span className="label">Obiettivi</span>{m.obiettivi.map((o) => <ObiettivoPg key={o.id} o={o} />)}</div>}
                {m.finali.length > 0 && <div className="mi-blocco"><span className="label">Finali</span>{m.finali.map((f) => <FinalePg key={f.id} f={{ ...f, stato: "aperto", pronto: false }} obiettivi={m.obiettivi} />)}</div>}
                {!master && <div className="row mi-azioni">
                  {!m.ferma_al && <button type="button" className="btn primary tv-mini" aria-expanded={aperta?.k === `m${m.id}` && !!aperta.prendi}
                    title="La prendi tu: si apre la tua partecipazione, entro i limiti della missione"
                    onClick={() => setAperta({ k: `m${m.id}`, prendi: !aperta?.prendi })}>Me la prendo</button>}
                  <Link className="btn ghost tv-mini" to={diario(m)}>Annota nel diario</Link></div>}
                {aperta?.k === `m${m.id}` && aperta.prendi && <Prendi titolo={m.titolo} nome={nome}
                  fai={(g) => missioniApi.prendi(m.id, { pg_id: pgId, per_gruppo: g })} onAnnulla={() => chiudi(`m${m.id}`)}
                  onFatto={() => { setAperta(null); void carica(); }} />}
              </div>
            )} />
        </Sezione>
      )}
      <Sezione titolo="Chiuse" n={v.storia.length} vuota="Nessuna missione chiusa, per ora."
        aiuto="Le partecipazioni chiuse, anche di missioni che non ci sono più: solo ciò che conosceva">
        <Righe righe={v.storia} chiave={({ p }) => `s${p.id}`} aperta={aperta} setAperta={setAperta}
          testa={({ m, p }) => <>
            <span className="mi-riga-t">{m?.titolo ?? p.missione_titolo}</span>
            {m && <RarityChip rarity={m.rarita_nome} />}
            {!m && <span className="chip muted" title="La missione non c'è più: resta la sua storia">eliminata</span>}
            <span className={`chip ${p.finale_raggiunto?.fallimento ? "bad" : "gold"}`}>{p.finale_raggiunto ? (p.finale_raggiunto.fallimento ? "fallita" : "riuscita") : "chiusa"}</span>
            {p.chiusa_ora != null && <span className="xs muted">{testoOrologio(p.chiusa_ora)}</span>}
          </>}
          dentro={({ m, p }) => (
            <div className="mi-dentro">
              <span className="small">{nomeEntita(p.titolare)}{p.finale_raggiunto ? ` · «${p.finale_raggiunto.titolo}»` : ""} · {durataBreve(p.secondi_trascorsi)} di gioco</span>
              {p.ricompense.length > 0 && <span className="small">Ricompense: {p.ricompense.map(testoRicompensa).join(" · ")}</span>}
              <div className="mi-blocco"><span className="label">Obiettivi <span className="mono xs muted">{fatti(p.obiettivi)}</span></span>
                {p.obiettivi.map((o) => <ObiettivoPg key={o.id} o={o} />)}</div>
              {m && !master && <div className="row mi-azioni"><Link className="btn ghost tv-mini" to={diario(m)}>Annota nel diario</Link></div>}
            </div>
          )} />
      </Sezione>
      {!master && (proponi
        ? <ProponiMissione pgId={pgId} onCreated={() => setProponi(false)} onAnnulla={() => setProponi(false)} />
        : <div><button type="button" className="btn ghost tv-mini" onClick={() => setProponi(true)}
            title="Ti prendi un incarico: proponilo al Master con una richiesta. Lo trovi fra le tue richieste">＋ Proponi una missione</button></div>)}
    </div>
  );
}


/* ---------------- la plancia ---------------- */
/** Sulla plancia del PG: le missioni in corso con gli obiettivi fatti, in sola lettura; il resto è nella scheda. */
export function MissioniPlancia({ pgId }: { pgId: number }) {
  const { dati, err } = useMissioniPg(pgId);
  const [aperta, setAperta] = useState<number | null>(null);
  const v = dati ? vistaPg(dati, pgId) : null;
  const arrivo = dati ? offerteDi(dati.offerte, pgId).arrivo.length
    + (dati.offerte_png ?? []).filter((o) => o.a.id === pgId && o.stato === "aperta").length : 0;
  const scheda = `/personaggi/${pgId}?tab=missioni`;
  if (dati && !v?.inCorso.length && !arrivo) return null;  // niente da ricordare: la finestra non occupa posto
  return (
    <Win title="Missioni" className="pg-sec sec-tiro mi-plancia" right={<>
      {arrivo > 0 && <Link className="chip gold" to={scheda} title="Missioni offerte da decidere (da un PNG o da un altro giocatore)">{arrivo} {arrivo === 1 ? "offerta" : "offerte"}</Link>}
      <Link className="xs" to={scheda} title="Tutte le missioni nella scheda">Scheda</Link>
    </>}>
      {!dati || !v ? (err ? <InlineError message={err} /> : <Loading />) : (
        <ul className="mi-righe scroll-y">
          {v.inCorso.map(({ m, p }) => (
            <li key={p.id} className={aperta === p.id ? "aperta" : undefined}>
              <button type="button" className="mi-riga" aria-expanded={aperta === p.id} title={m.descrizione || m.titolo} onClick={() => setAperta(aperta === p.id ? null : p.id)}>
                <TestaPg m={m} p={p} />
              </button>
              {aperta === p.id && (
                <div className="mi-dentro">
                  {p.obiettivi.length ? p.obiettivi.map((o) => <ObiettivoPg key={o.id} o={o} />) : <p className="small muted">Nessun obiettivo, per ora.</p>}
                  {p.finali.map((f) => <FinalePg key={f.id} f={f} obiettivi={p.obiettivi} />)}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}
