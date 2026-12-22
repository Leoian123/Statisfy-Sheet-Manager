/* Le maschere degli eventi del calendario (D383, passo 4). Un evento è un innesco «evento»: il Master lo scrive da
   `/api/inneschi` (del mondo, di un'organizzazione o di un PG; pubblico; «avvisami»), il giocatore scrive gli eventi
   personali dei suoi PG (`/api/calendario/eventi`) o propone al Master un evento del mondo (una richiesta di
   decisione). Le regole (chi può, che cosa nasce) le applica il server: qui solo i campi. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { calendariApi, type LunaAllOra } from "../../api/calendari";
import { calendarioApi } from "../../api/calendario";
import { economiaApi } from "../../api/economia";
import { inneschiApi, type Innesco, type Proprietario } from "../../api/inneschi";
import { oggettiApi } from "../../api/oggetti";
import { bozzeDa, corpoLuoghi, erroreLuoghi, type BozzaMercato, type BozzaMisura } from "../../lib/eventiLuoghi";
import { missioniApi } from "../../api/missioni";
import type { Concedibili } from "../../api/titoli";
import { bozzaConcDa, erroreConcessioni, righeConcDa, type BozzaConc } from "../../lib/titoli";
import { ConcessioniEditor } from "../ConcessioniEditor";
import { DataGioco, erroreData } from "../DataGioco";
import { DurataLunga } from "../regni/Comuni";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import "../../styles/regniMaster.css";

export interface Scelta { id: number; nome: string }

/** I campi comuni: testo, quando, quanto dura, ogni quanto. */
interface Campi { testo: string; ora: number | null; durata: number | null | undefined; ogni: number | null | undefined }

function CampiEvento({ v, set, busy }: { v: Campi; set: (c: Partial<Campi>) => void; busy: boolean }) {
  return (
    <>
      <label className="cl-campo"><span className="small muted">Che cosa</span>
        <input className="input" value={v.testo} maxLength={500} disabled={busy} placeholder="La fiera d'autunno, il compleanno…"
          onChange={(e) => set({ testo: e.target.value })} /></label>
      <div className="cl-campo"><span className="small muted">Quando</span>
        <DataGioco ora={v.ora ?? 0} disabled={busy} onChange={(s) => set({ ora: s })} />
        <LunaAiuto ora={v.ora ?? 0} disabled={busy} onOra={(s) => set({ ora: s })} /></div>
      <div className="cl-riga">
        <div className="cl-campo"><span className="small muted" title="Vuota: un istante">Dura</span>
          <DurataLunga label="Durata" valore={v.durata ?? null} disabled={busy} placeholder="—" onChange={(s) => set({ durata: s })} /></div>
        <div className="cl-campo"><span className="small muted" title="Vuota: una volta sola">Ogni</span>
          <DurataLunga label="Ricorrenza" valore={v.ogni ?? null} disabled={busy} placeholder="una volta" onChange={(s) => set({ ogni: s })} /></div>
      </div>
    </>
  );
}

/** D510: la luna alla data scelta, e la data della prossima luna nuova o piena con un clic. La data resta una data
 *  come le altre: l'evento non è legato alla luna. Si apre a richiesta; senza lune nei calendari lo dice. */
function LunaAiuto({ ora, disabled, onOra }: { ora: number; disabled: boolean; onOra: (s: number) => void }) {
  const [aperto, setAperto] = useState(false);
  const [lune, setLune] = useState<LunaAllOra[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (!aperto) return;
    let vivo = true;
    calendariApi.luna(ora).then((r) => { if (vivo) { setLune(r.lune); setErr(null); } }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [aperto, ora]);
  if (!aperto) {
    return <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => setAperto(true)}
      title="La fase della luna a questa data, e la prossima luna nuova o piena (D510)">Luna…</button>;
  }
  return (
    <div className="stack" style={{ gap: 2 }}>
      {err && <InlineError message={err} />}
      {lune && !lune.length && <span className="xs muted">Nessun calendario ha una luna: la scrivi in Catalogo › Calendari.</span>}
      {(lune ?? []).map((l) => (
        <div key={l.luna_id} className="row" style={{ gap: 6, flexWrap: "wrap" }}>
          <span className="xs" title={`${l.calendario} · ciclo di ${l.ciclo_giorni} giorni`}>{l.nome}: {l.fase.nome}</span>
          <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onOra(l.prossima_nuova)}
            title="Sposta «Quando» alla prossima luna nuova dopo questa data">prossima nuova</button>
          <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onOra(l.prossima_piena)}
            title="Sposta «Quando» alla prossima luna piena dopo questa data">prossima piena</button>
        </div>
      ))}
    </div>
  );
}

function errore(v: Campi): string | null {
  if (!v.testo.trim()) return "Scrivi che cosa succede.";
  if (v.ora == null) return erroreData();
  if (v.durata === undefined) return "La durata è un numero maggiore di zero (o vuota).";
  if (v.ogni === undefined) return "La ricorrenza è un numero maggiore di zero (o vuota).";
  return null;
}

/** **Il Master** crea o cambia un evento. `evento` = quello da cambiare (chi lo possiede non cambia). */
export function EventoMaster({ evento, ora, pg, organizzazioni, luoghi, chiIniziale, onFatto, onAnnulla }: {
  evento?: Innesco | null; ora: number; pg: Scelta[]; organizzazioni: Scelta[]; luoghi: Scelta[]; chiIniziale?: string;
  onFatto: () => void; onAnnulla: () => void;
}) {
  const toast = useToast();
  const [v, setV] = useState<Campi>({ testo: evento?.testo ?? "", ora: evento?.prossima_ora ?? ora, durata: evento?.durata_s ?? null,
    ogni: evento?.ogni_s ?? null });
  const [chi, setChi] = useState(chiIniziale ?? "mondo");
  const [pubblico, setPubblico] = useState(evento?.pubblico ?? false);
  const [avvisa, setAvvisa] = useState(evento?.avvisa ?? false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (c: Partial<Campi>) => setV((x) => ({ ...x, ...c }));

  async function salva() {
    const e = errore(v);
    if (e) { setErr(e); return; }
    setBusy(true); setErr(null);
    const corpo = { testo: v.testo.trim(), prossima_ora: v.ora, durata_s: v.durata ?? null, ogni_s: v.ogni ?? null, pubblico, avvisa };
    try {
      if (evento) await inneschiApi.modifica(evento.id, corpo);
      else {
        const [tipo, id] = chi.split(":");
        const proprietario: Proprietario = { tipo: tipo as Proprietario["tipo"], id: id ? Number(id) : null };
        await inneschiApi.crea({ ...corpo, azione: "evento", proprietario });
      }
      toast("CALENDARIO", [evento ? "Evento cambiato." : `Evento creato: «${corpo.testo}».`], { gold: true });
      onFatto();
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }

  return (
    <div className="cl-modulo">
      {!evento && (
        <label className="cl-campo"><span className="small muted">Di chi</span>
          <select className="input" value={chi} disabled={busy} onChange={(e) => setChi(e.target.value)}>
            <option value="mondo">Il mondo</option>
            {organizzazioni.length > 0 && <optgroup label="Organizzazioni">{organizzazioni.map((o) => <option key={o.id} value={`organizzazione:${o.id}`}>{o.nome}</option>)}</optgroup>}
            {luoghi.length > 0 && <optgroup label="Luoghi">{luoghi.map((l) => <option key={l.id} value={`luogo:${l.id}`}>{l.nome}</option>)}</optgroup>}
            {pg.length > 0 && <optgroup label="PG">{pg.map((p) => <option key={p.id} value={`pg:${p.id}`}>{p.nome}</option>)}</optgroup>}
          </select></label>
      )}
      {evento && <p className="small muted">Di {evento.proprietario.nome}.</p>}
      <CampiEvento v={v} set={set} busy={busy} />
      <label className="cl-spunta small" title="Lo sanno tutti i PG, senza rivelarlo a uno a uno">
        <input type="checkbox" checked={pubblico} disabled={busy} onChange={(e) => setPubblico(e.target.checked)} /> Pubblico</label>
      <label className="cl-spunta small" title="Quando l'orologio ci passa sopra, un avviso per te (da registrare)">
        <input type="checkbox" checked={avvisa} disabled={busy} onChange={(e) => setAvvisa(e.target.checked)} /> Avvisami</label>
      <InlineError message={err} />
      <div className="cl-azioni">
        <button type="button" className="btn gold" disabled={busy} onClick={salva}>{evento ? "Salva" : "Crea l'evento"}</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={onAnnulla}>Annulla</button>
      </div>
    </div>
  );
}

/** **Il giocatore** scrive un evento personale di un suo PG, lo cambia, oppure propone al Master un evento del mondo. */
export function EventoGiocatore({ evento, ora, pg, pgId, onFatto, onAnnulla }: {
  evento?: Innesco | null; ora: number; pg: Scelta[]; pgId: number | null; onFatto: () => void; onAnnulla: () => void;
}) {
  const toast = useToast();
  const [v, setV] = useState<Campi>({ testo: evento?.testo ?? "", ora: evento?.prossima_ora ?? ora, durata: evento?.durata_s ?? null,
    ogni: evento?.ogni_s ?? null });
  const [chi, setChi] = useState<number | null>(evento?.pg?.id ?? pgId ?? pg[0]?.id ?? null);
  const [proponi, setProponi] = useState(false);
  const [pubblico, setPubblico] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (c: Partial<Campi>) => setV((x) => ({ ...x, ...c }));

  async function salva() {
    const e = errore(v) ?? (chi == null ? "Scegli il PG." : null);
    if (e) { setErr(e); return; }
    setBusy(true); setErr(null);
    const corpo = { testo: v.testo.trim(), prossima_ora: v.ora, durata_s: v.durata ?? null, ogni_s: v.ogni ?? null };
    try {
      if (evento) {
        await calendarioApi.modificaEvento(evento.id, corpo);
        toast("CALENDARIO", ["Evento cambiato."], { gold: true });
      } else if (proponi) {
        await calendarioApi.proponiEvento({ ...corpo, pg_id: chi!, pubblico, motivazione: motivo.trim() });
        toast("CALENDARIO", ["Proposta mandata al Master.", "La trovi fra le richieste."], { gold: true });
      } else {
        await calendarioApi.creaEvento({ ...corpo, pg_id: chi! });
        toast("CALENDARIO", [`Evento creato: «${corpo.testo}».`], { gold: true });
      }
      onFatto();
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }

  return (
    <div className="cl-modulo">
      {!evento && (
        <div className="cl-scelta" role="radiogroup" aria-label="Che evento">
          <label className="cl-spunta small"><input type="radio" checked={!proponi} disabled={busy} onChange={() => setProponi(false)} /> Personale</label>
          <label className="cl-spunta small" title="Il Master lo accetta o lo rifiuta; accettato nasce del mondo e il tuo PG lo sa">
            <input type="radio" checked={proponi} disabled={busy} onChange={() => setProponi(true)} /> Proponi al Master (del mondo)</label>
        </div>
      )}
      {!evento && pg.length > 1 && (
        <label className="cl-campo"><span className="small muted">{proponi ? "Chi lo propone" : "Di chi"}</span>
          <select className="input" value={chi ?? ""} disabled={busy} onChange={(e) => setChi(Number(e.target.value))}>
            {pg.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
          </select></label>
      )}
      <CampiEvento v={v} set={set} busy={busy} />
      {proponi && (
        <>
          <label className="cl-spunta small" title="Accettato, lo sanno tutti i PG">
            <input type="checkbox" checked={pubblico} disabled={busy} onChange={(e) => setPubblico(e.target.checked)} /> Pubblico</label>
          <label className="cl-campo"><span className="small muted">Perché (per il Master)</span>
            <textarea className="input" rows={2} maxLength={2000} value={motivo} disabled={busy} onChange={(e) => setMotivo(e.target.value)} /></label>
        </>
      )}
      <InlineError message={err} />
      <div className="cl-azioni">
        <button type="button" className="btn gold" disabled={busy} onClick={salva}>{evento ? "Salva" : proponi ? "Proponi" : "Crea l'evento"}</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={onAnnulla}>Annulla</button>
      </div>
    </div>
  );
}

/** **Ciò che un evento concede mentre dura** (D385): un ciclo (la luna piena, la notte, una stagione) o un evento che
 *  dura è una fonte. Sempre vincolato: vale solo mentre dura, per chi dice il suo proprietario (del mondo tutti i PG e
 *  i PNG, di un'organizzazione i membri, di un PG lui). Nessun oggetto: si darebbe per sempre. */
export function ConcessioniEvento({ evento, onFatto }: { evento: Innesco; onFatto: () => void }) {
  const toast = useToast();
  const [cat, setCat] = useState<Concedibili | null>(null);
  const [bozze, setBozze] = useState<BozzaConc[]>(() => (evento.concessioni ?? []).map(bozzaConcDa));
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    missioniApi.voci().then((v) => setCat({ abilita: v.concedibili.abilita, status: v.concedibili.status })).catch((e) => setErr(errorText(e)));
  }, []);
  if (!evento.durata_s) return <p className="xs muted">Un evento senza durata è un istante: concede solo se dura.</p>;
  if (evento.proprietario.tipo === "luogo") return null;  // D641: l'evento di un luogo concede al luogo
  if (!cat) return err ? <InlineError message={err} /> : null;
  async function salva() {
    setErr(null);
    const e = erroreConcessioni(bozze, cat!) || (bozze.some((b) => !b.vincolata) ? "Un evento concede solo mentre dura: ogni concessione è vincolata." : "");
    if (e) { setErr(e); return; }
    setBusy(true);
    try {
      const r = await inneschiApi.concessioni(evento.id, righeConcDa(bozze));
      toast("CALENDARIO", r.note.length ? r.note : ["Concessioni salvate."], { gold: true });
      onFatto();
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }
  return (
    <div className="stack">
      <span className="label" title="Mentre dura, a chi dice il suo proprietario: del mondo tutti i PG e i PNG, di un'organizzazione i membri, di un PG lui">
        Concede mentre dura{evento.dura ? " (dura adesso)" : ""}</span>
      <ConcessioniEditor righe={bozze} onChange={setBozze} cat={cat} fonte="l'evento" disabled={busy} vincolataProposta />
      <div className="row">
        <InlineError message={err} /><span className="spacer" />
        <button type="button" className="btn primary tv-mini" disabled={busy} onClick={salva}>Salva le concessioni</button>
      </div>
    </div>
  );
}


interface VociLuoghi { categorie: Scelta[]; oggetti: Scelta[]; misure: Scelta[] }

/** **Ciò che un evento concede ai luoghi mentre dura** (D641): fa cercare o produrre un oggetto o una categoria (il
 *  prezzo ne segue), e cambia una misura che il luogo ha (il livello dei prezzi, gli abitanti…). Vale per i luoghi che
 *  dice il suo proprietario: del mondo tutti, di un'organizzazione quelli del suo regno, di un luogo lui e ciò che
 *  contiene. L'evento di un PG non concede ai luoghi. */
export function LuoghiEvento({ evento, onFatto }: { evento: Innesco; onFatto: () => void }) {
  const toast = useToast();
  const [voci, setVoci] = useState<VociLuoghi | null>(null);
  const [mercato, setMercato] = useState<BozzaMercato[]>(() => bozzeDa(evento.ai_luoghi).mercato);
  const [misure, setMisure] = useState<BozzaMisura[]>(() => bozzeDa(evento.ai_luoghi).misure);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const aperto = evento.proprietario.tipo !== "pg" && !!evento.durata_s;
  useEffect(() => {
    if (!aperto) return;
    Promise.all([oggettiApi.sezione(), economiaApi.mondo()]).then(([o, m]) => setVoci({
      categorie: o.categorie.map((c) => ({ id: c.id, nome: c.nome })), oggetti: o.oggetti.map((x) => ({ id: x.id, nome: x.nome })),
      misure: m.misure.map((x) => ({ id: x.id, nome: x.nome })),
    })).catch((e) => setErr(errorText(e)));
  }, [aperto]);
  if (!aperto) return null;
  if (!voci) return err ? <InlineError message={err} /> : null;
  const cm = (i: number, x: Partial<BozzaMercato>) => setMercato((xs) => xs.map((v, j) => (j === i ? { ...v, ...x } : v)));
  const cs = (i: number, x: Partial<BozzaMisura>) => setMisure((xs) => xs.map((v, j) => (j === i ? { ...v, ...x } : v)));
  const dove = evento.proprietario.tipo === "mondo" ? "tutti i luoghi" : evento.proprietario.tipo === "luogo"
    ? `${evento.proprietario.nome} e ciò che contiene` : `i luoghi di ${evento.proprietario.nome}`;
  async function salva() {
    const e = erroreLuoghi(mercato, misure);
    if (e) { setErr(e); return; }
    setBusy(true); setErr(null);
    try {
      await inneschiApi.luoghi(evento.id, corpoLuoghi(mercato, misure));
      toast("CALENDARIO", ["Salvato: vale finché l'evento dura."], { gold: true });
      onFatto();
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }
  return (
    <div className="stack">
      <span className="label" title={`Mentre dura, per ${dove}. Nessuno deve toglierlo: finito l'evento, i prezzi tornano com'erano.`}>
        Ai luoghi, mentre dura{evento.dura ? " (dura adesso)" : ""}</span>
      <span className="xs muted">Per {dove}.</span>
      {mercato.map((v, i) => (
        <div key={i} className="rg-riga-mod">
          <select className="input rg-corto" aria-label="Verso" value={v.verso} disabled={busy} onChange={(e) => cm(i, { verso: e.target.value as BozzaMercato["verso"] })}>
            <option value="cerca">cerca</option><option value="produce">produce</option>
          </select>
          <select className="input" aria-label="Oggetto o categoria" value={v.cosa} disabled={busy} onChange={(e) => cm(i, { cosa: e.target.value })}>
            <option value="" disabled>Oggetto o categoria…</option>
            <optgroup label="Categorie">{voci.categorie.map((o) => <option key={o.id} value={`c:${o.id}`}>{o.nome}</option>)}</optgroup>
            <optgroup label="Oggetti">{voci.oggetti.map((o) => <option key={o.id} value={`o:${o.id}`}>{o.nome}</option>)}</optgroup>
          </select>
          <input className="input rg-corto" aria-label="Percentuale" inputMode="decimal" value={v.percentuale} disabled={busy}
            placeholder="regola"
            title="Di quanto sposta il prezzo, in percentuale: «cerca» lo alza, «produce» lo abbassa. Vuota: quanto dice la regola."
            onChange={(e) => cm(i, { percentuale: e.target.value })} />
          <span className="xs muted">%</span>
          <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setMercato((xs) => xs.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      {misure.map((v, i) => (
        <div key={i} className="rg-riga-mod">
          <select className="input" aria-label="Misura" value={v.misura ?? ""} disabled={busy} onChange={(e) => cs(i, { misura: e.target.value ? Number(e.target.value) : null })}>
            <option value="" disabled>Misura…</option>
            {voci.misure.map((o) => <option key={o.id} value={o.id}>{o.nome}</option>)}
          </select>
          <select className="input rg-corto" aria-label="Tipo" value={v.tipo} disabled={busy} onChange={(e) => cs(i, { tipo: e.target.value as BozzaMisura["tipo"] })}>
            <option value="somma">somma</option><option value="aumenta">aumenta %</option>
          </select>
          <input className="input rg-corto" aria-label="Valore" inputMode="decimal" value={v.valore} disabled={busy} placeholder="−10"
            title="Vale per i luoghi che hanno quella misura. Negativo: la abbassa." onChange={(e) => cs(i, { valore: e.target.value })} />
          <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setMisure((xs) => xs.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={busy} title="Una carestia fa cercare il cibo: lì costa di più finché dura"
          onClick={() => setMercato((xs) => [...xs, { verso: "cerca", cosa: "", percentuale: "" }])}>+ Cerca o produce</button>
        <button type="button" className="btn ghost tv-mini" disabled={busy} title="Una fiera abbassa i Prezzi; una peste gli Abitanti, e il mercato si fa più piccolo"
          onClick={() => setMisure((xs) => [...xs, { misura: null, tipo: "somma", valore: "" }])}>+ Misura</button>
      </div>
      <div className="row">
        <InlineError message={err} /><span className="spacer" />
        <button type="button" className="btn primary tv-mini" disabled={busy} onClick={salva}>Salva per i luoghi</button>
      </div>
    </div>
  );
}
