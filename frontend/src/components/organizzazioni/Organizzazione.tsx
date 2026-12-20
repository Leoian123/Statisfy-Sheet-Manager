/* La scheda di un'organizzazione per il Master (D329–D332): dati e limiti (tipo, massimo dei membri, esclusiva,
   archiviazione), ranghi (capo, seggio, massimo), membri PG, PNG ed esemplari (entrata con forzatura, cambio di rango,
   uscita), requisiti d'ingresso. Le regole le applica il server: i suoi rifiuti (esclusiva, numeri, requisiti)
   arrivano come messaggio. I pezzi del regno (seggi con successione, possedimenti, relazioni) restano in Regni. */
import { nomePortatore, type TipoPortatore } from "../../lib/portatori";
import { ConcessioniFonte } from "../ConcessioniFonte";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { organizzazioniApi, type MembroOrg, type Organizzazione, type Rango } from "../../api/organizzazioni";
import { regniApi, type Seggio } from "../../api/regni";
import { chiConTipo } from "../../lib/regniMaster";
import {
  erroreMassimo, intero, membroConTipo, nomeFlag, ordinaMembri, testoFlag, testoPosti,
} from "../../lib/organizzazioniMaster";
import { Riga, SceltaId, type Opz } from "../regni/Comuni";
import BarraSalva, { diverso } from "../BarraSalva";
import { BarraBlocco, Casella, CasellaTutti, useScelta } from "../SceltaMultipla";
import { RigheInBlocco } from "../RigheInBlocco";
import { Archivio } from "../Archivio";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { RequisitiEditor, useAzioneOrg, type DatiOrg } from "./Comuni";
import { conferma } from "../../lib/conferma";

const chiudiBtn = (chiudi: () => void) => (
  <button className="btn ghost icon" type="button" aria-label="Chiudi" title="Chiudi" onClick={chiudi}>✕</button>
);
const regniDi = (d: DatiOrg): Opz[] => d.organizzazioni.filter((o) => o.tipo.flag.includes("cittadinanza") && !o.archiviata).map((o) => ({ id: o.id, nome: o.nome }));

/* ---------------- nuova ---------------- */
export function NuovaOrganizzazione({ dati, tipoIniziale, onCreata, chiudi, onTipoCreato }: {
  dati: DatiOrg; tipoIniziale: number | null; onCreata: (id: number) => void; chiudi: () => void;
  /** A: un tipo nuovo, creato al volo dal menu, è nel catalogo: chi chiama rilegge i tipi */
  onTipoCreato?: () => void;
}) {
  const { busy, run, errore } = useAzioneOrg();
  const [nome, setNome] = useState("");
  const [tipo, setTipo] = useState<number | null>(tipoIniziale);
  const [descrizione, setDescrizione] = useState("");
  const [max, setMax] = useState("");
  const [esclusiva, setEsclusiva] = useState(false);
  const errMax = erroreMassimo(max);
  const valido = nome.trim() && tipo != null && !errMax;
  async function crea(e: React.FormEvent) {
    e.preventDefault();
    if (!valido) return;
    const o = await run(() => organizzazioniApi.crea({ nome: nome.trim(), tipo_id: tipo as number, descrizione: descrizione.trim() || null, max_membri: intero(max) ?? null, esclusiva }));
    if (o) onCreata(o.id);
  }
  return (
    <Win title="Nuova organizzazione" right={chiudiBtn(chiudi)}>
      <form className="mi-form" onSubmit={crea}>
        <label className="field mi-largo"><span className="label">Nome</span>
          <input className="input" maxLength={120} value={nome} autoFocus disabled={busy} onChange={(e) => setNome(e.target.value)} /></label>
        <label className="field"><span className="label">Tipo</span>
          <SceltaId opzioni={dati.tipi.filter((t) => !t.archiviato).map((t) => ({ id: t.id, nome: t.nome }))} value={tipo} onChange={setTipo} label="Tipo" disabled={busy}
            crea={{ cosa: "il tipo", fai: async (n) => { const t = await organizzazioniApi.creaTipo({ nome: n }); onTipoCreato?.(); return t.id; } }} /></label>
        <label className="field"><span className="label" title="Vuoto = nessun limite">Massimo dei membri</span>
          <input className="input num" inputMode="numeric" value={max} placeholder="—" disabled={busy} onChange={(e) => setMax(e.target.value)} /></label>
        <label className="field mi-largo"><span className="label">Descrizione</span>
          <textarea className="input" rows={2} maxLength={4000} value={descrizione} disabled={busy} onChange={(e) => setDescrizione(e.target.value)} /></label>
        <label className="small mi-check mi-largo" title="Esclusiva da sola, anche se il suo tipo non lo è: chi ne fa parte non sta in altre organizzazioni esclusive del suo tipo">
          <input type="checkbox" checked={esclusiva} disabled={busy} onChange={(e) => setEsclusiva(e.target.checked)} /> esclusiva</label>
        <div className="row mi-largo">
          <InlineError message={errMax || errore} />
          <span className="spacer" />
          <button type="submit" className="btn primary" disabled={busy || !valido}>Crea</button>
        </div>
        <p className="hint mi-largo">Nasce senza ranghi né membri: si compone dopo. Un regno (un tipo che dà la cittadinanza) si compone poi anche in Campagna → Regni.</p>
      </form>
    </Win>
  );
}

/* ---------------- scheda ---------------- */
export function SchedaOrganizzazione({ id, dati, onCambiata, chiudi }: { id: number; dati: DatiOrg; onCambiata: () => void; chiudi: () => void }) {
  const [org, setOrg] = useState<Organizzazione | null>(null);
  const [seggi, setSeggi] = useState<Seggio[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const carica = useCallback(() => {
    organizzazioniApi.dettaglio(id).then((o) => { setOrg(o); setErr(null); }).catch((e) => setErr(errorText(e)));
    regniApi.dettaglio(id).then((r) => setSeggi(r.seggi)).catch(() => setSeggi([]));
  }, [id]);
  useEffect(carica, [carica]);
  const aggiornata = (o: Organizzazione) => { setOrg(o); onCambiata(); };

  if (!org) return <Win title="Organizzazione" right={chiudiBtn(chiudi)}>{err ? <InlineError message={err} /> : <Loading />}</Win>;
  const regno = org.tipo.flag.includes("cittadinanza");
  return (
    <div className="stack og-scheda">
      <Win title={org.nome} right={<span className="row og-testa">
        {regno && <Link className="btn ghost rg-mini" to={`/master/regni?r=${org.id}`} title="Seggi con successione, possedimenti, relazioni, inneschi: in Campagna → Regni">Apri in Regni</Link>}
        {chiudiBtn(chiudi)}</span>}>
        <Dati key={`${org.id}-${org.archiviata}`} org={org} dati={dati} onFatto={aggiornata} />
      </Win>
      <Win title={`Membri · ${testoPosti(org.membri.length, org.max_membri)}`}>
        <Membri org={org} dati={dati} onFatto={aggiornata} />
      </Win>
      <Win title="Ranghi">
        <Ranghi org={org} seggi={seggi} onFatto={aggiornata} onSeggio={carica} />
      </Win>
      <Win title="Requisiti d'ingresso">
        <Requisiti org={org} dati={dati} onFatto={aggiornata} />
      </Win>
      <Win title="Concessioni">
        {/* D515: ciò che l'organizzazione dà ai membri; ogni rango ha le sue, in «Modifica» del rango */}
        <ConcessioniFonte fonte={{ tipo: "regno", id: org.id }} titolo="Ciò che dà ai membri" />
      </Win>
      <Win title="Archivio"><Archivio orgId={org.id} /></Win>
    </div>
  );
}

function Dati({ org, dati, onFatto }: { org: Organizzazione; dati: DatiOrg; onFatto: (o: Organizzazione) => void }) {
  const { busy, run, toast, errore } = useAzioneOrg();
  const [nome, setNome] = useState(org.nome);
  const [tipo, setTipo] = useState<number | null>(org.tipo.id);
  const [descrizione, setDescrizione] = useState(org.descrizione ?? "");
  const [max, setMax] = useState(org.max_membri != null ? String(org.max_membri) : "");
  const [esclusiva, setEsclusiva] = useState(org.esclusiva);
  const [sede, setSede] = useState<number | null>(org.sede?.id ?? null);
  const [nelRegno, setNelRegno] = useState<number | null>(org.regno?.id ?? null);
  const [posti, setPosti] = useState<Opz[]>([]);
  useEffect(() => { regniApi.possedimenti().then((l) => setPosti(l.map((x) => ({ id: x.id, nome: x.nome })).sort((a, b) => a.nome.localeCompare(b.nome)))).catch(() => setPosti([])); }, []);
  // D508: un regno è un'organizzazione il cui tipo dà la cittadinanza; non se stessa
  const regni = regniDi(dati).filter((o) => o.id !== org.id);
  if (org.regno && !regni.some((o) => o.id === org.regno!.id)) regni.push({ id: org.regno.id, nome: org.regno.nome });
  const errMax = erroreMassimo(max);
  const sporco = diverso([nome, tipo, descrizione, max, esclusiva, sede, nelRegno],
    [org.nome, org.tipo.id, org.descrizione ?? "", org.max_membri != null ? String(org.max_membri) : "", org.esclusiva, org.sede?.id ?? null, org.regno?.id ?? null]);
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim() || tipo == null || errMax) return;
    const o = await run(() => organizzazioniApi.modifica(org.id, { nome: nome.trim(), tipo_id: tipo, descrizione: descrizione.trim() || null, max_membri: intero(max) ?? null, esclusiva,
      sede_id: sede, nel_regno_id: nelRegno }));
    if (o) { onFatto(o); toast("ORGANIZZAZIONI", ["Salvata."]); }
  }
  async function archivia() {
    if (!org.archiviata && !await conferma(`Archiviare «${org.nome}»? Non si propone più; membri e storia restano.`)) return;
    const o = await run(() => organizzazioniApi.modifica(org.id, { archiviata: !org.archiviata }));
    if (o) onFatto(o);
  }
  const tipoOrg = dati.tipi.find((t) => t.id === tipo);
  return (
    <form className="mi-form" onSubmit={salva}>
      <label className="field mi-largo"><span className="label">Nome</span>
        <input className="input" maxLength={120} value={nome} disabled={busy} onChange={(e) => setNome(e.target.value)} /></label>
      <label className="field"><span className="label" title={tipoOrg ? tipoOrg.flag.map((f) => nomeFlag(f).spiega).join("\n") : undefined}>Tipo</span>
        <SceltaId opzioni={dati.tipi.filter((t) => !t.archiviato || t.id === org.tipo.id).map((t) => ({ id: t.id, nome: t.nome }))} value={tipo} onChange={setTipo} label="Tipo" ricerca disabled={busy} /></label>
      <label className="field"><span className="label" title="Vuoto = nessun limite. Forzare l'ingresso non lo supera">Massimo dei membri</span>
        <input className="input num" inputMode="numeric" value={max} placeholder="—" disabled={busy} onChange={(e) => setMax(e.target.value)} /></label>
      <label className="field"><span className="label" title="Il possedimento dove ha sede (D508); facoltativa">Sede</span>
        <SceltaId opzioni={posti} value={sede} onChange={setSede} vuota="Nessuna" label="Sede" disabled={busy} /></label>
      <label className="field"><span className="label" title="Il regno a cui appartiene (D508): al più uno, facoltativo">Nel regno</span>
        <SceltaId opzioni={regni} value={nelRegno} onChange={setNelRegno} vuota="Nessuno" label="Nel regno" disabled={busy} /></label>
      <label className="field mi-largo"><span className="label">Descrizione</span>
        <textarea className="input" rows={2} maxLength={4000} value={descrizione} disabled={busy} onChange={(e) => setDescrizione(e.target.value)} /></label>
      <div className="row mi-largo mi-checks">
        <label className="small mi-check" title="Esclusiva da sola, anche se il suo tipo non lo è">
          <input type="checkbox" checked={esclusiva} disabled={busy} onChange={(e) => setEsclusiva(e.target.checked)} /> esclusiva</label>
        <span className="xs muted rg-taglia" title={tipoOrg?.flag.map((f) => nomeFlag(f).spiega).join("\n")}>Tipo: {testoFlag(tipoOrg?.flag ?? org.tipo.flag)}</span>
      </div>
      <BarraSalva sporco={sporco} className="mi-largo">
        <button type="button" className="btn ghost" disabled={busy} onClick={archivia}>{org.archiviata ? "Riattiva" : "Archivia"}</button>
        <InlineError message={errMax || errore} />
        <span className="spacer" />
        <button type="submit" className="btn primary" disabled={busy || !nome.trim() || !!errMax}>Salva</button>
      </BarraSalva>
    </form>
  );
}

/* ---------------- membri ---------------- */

function Membri({ org, dati, onFatto }: { org: Organizzazione; dati: DatiOrg; onFatto: (o: Organizzazione) => void }) {
  const { busy, run, toast, errore, setErrore } = useAzioneOrg();
  const [chi, setChi] = useState("");
  const [rango, setRango] = useState<number | null>(null);
  const [forza, setForza] = useState(false);
  const dentro = new Set(org.membri.map((m) => `${m.tipo}:${m.id}`));
  const sc = useScelta<string>();
  /** D495: lo stesso rango a più membri; tutto o niente, un evento nella storia dell'organizzazione. */
  async function inBlocco(chiavi: string[], campi: Record<string, unknown>) {
    const membri = chiavi.map((k) => { const [t, n] = k.split(":"); return { tipo: t as TipoPortatore, id: Number(n) }; });
    const o = await run(() => organizzazioniApi.membriInBlocco(org.id, membri, (campi.rango_id as number | null) ?? null));
    if (o) { onFatto(o); toast("ORGANIZZAZIONI", [`${o.in_blocco.testo}.`]); }
    return !!o;
  }
  const ranghiOpz = [...org.ranghi].sort((a, b) => b.ordine - a.ordine).map((r) => ({ id: r.id, nome: `${r.nome}${r.max_membri ? ` (${r.membri}/${r.max_membri})` : ""}` }));
  async function entra(e: React.FormEvent) {
    e.preventDefault();
    const [t, n] = chi.split(":");
    if (!t || !n) return;
    const o = await run(() => organizzazioniApi.entra(org.id, { tipo: t as TipoPortatore, id: Number(n), rango_id: rango, forza }));
    if (o) { onFatto(o); setChi(""); setForza(false); toast("ORGANIZZAZIONI", ["Entrato.", ...o.note], { gold: o.note.length > 0 }); }
  }
  async function cambiaRango(m: MembroOrg, rid: number | null) {
    const o = await run(() => organizzazioniApi.rango(org.id, { tipo: m.tipo, id: m.id, rango_id: rid }));
    if (o) { onFatto(o); toast("ORGANIZZAZIONI", [`${m.nome}: ${o.ranghi.find((x) => x.id === rid)?.nome ?? "senza rango"}.`, ...o.note], { gold: o.note.length > 0 }); }
  }
  async function esce(m: MembroOrg) {
    if (!await conferma(`${m.nome} esce da «${org.nome}»?`)) return;
    const o = await run(() => organizzazioniApi.esce(org.id, { tipo: m.tipo, id: m.id }));
    if (o) { onFatto(o); toast("ORGANIZZAZIONI", [`${m.nome} è uscito da «${org.nome}».`, ...o.note]); }
  }
  const membri = ordinaMembri(org.membri, org.ranghi);
  const opz: [TipoPortatore, Opz[]][] = [["pg", dati.pg], ["npc", dati.npc], ["creatura", dati.creature]];
  return (
    <div className="mi-blocco">
      {membri.length > 1 && <CasellaTutti s={sc} ids={membri.map((m) => `${m.tipo}:${m.id}`)} />}
      {membri.length === 0 ? <p className="small muted">Nessun membro.</p> : (
        <ul className="rg-righe rg-lunga scroll-y">
          {membri.map((m) => (
            <Riga key={`${m.tipo}:${m.id}`} titolo={<><Casella s={sc} id={`${m.tipo}:${m.id}`} nome={m.nome} />{membroConTipo(m)}</>}
              dettaglio={[membroConTipo(m), m.rango ? `Rango: ${m.rango.nome}` : "Senza rango",
                org.capo && org.capo.tipo === m.tipo && org.capo.id === m.id ? "È il capo" : "",
                m.entrato_at ? `Entrato il ${new Date(m.entrato_at).toLocaleString("it-IT")}` : ""].filter(Boolean).join("\n")}
              chips={org.capo && org.capo.tipo === m.tipo && org.capo.id === m.id ? <span className="chip gold" title="Il rango di capo">capo</span> : undefined}>
              <SceltaId className="input og-rango" opzioni={ranghiOpz} value={m.rango?.id ?? null} onChange={(rid) => cambiaRango(m, rid)} vuota="senza rango" label={`Rango di ${m.nome}`} disabled={busy} />
              <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => esce(m)}>Esce</button>
            </Riga>
          ))}
        </ul>
      )}
      <BarraBlocco s={sc} busy={busy} onApplica={inBlocco} campi={[{ chiave: "rango_id", etichetta: "rango", valori: [
        { valore: "0", etichetta: "senza rango", corpo: null }, ...ranghiOpz.map((r) => ({ valore: String(r.id), etichetta: r.nome, corpo: r.id }))] }]} />
      <form className="rg-riga-mod og-entra" onSubmit={entra}>
        <select className="input" aria-label="Chi entra" value={chi} disabled={busy} onChange={(e) => { setChi(e.target.value); setErrore(null); }}>
          <option value="" disabled>Chi entra…</option>
          {opz.map(([t, xs]) => xs.length > 0 && (
            <optgroup key={t} label={nomePortatore(t, true)}>
              {xs.filter((x) => !dentro.has(`${t}:${x.id}`)).map((x) => <option key={x.id} value={`${t}:${x.id}`}>{x.nome}</option>)}
            </optgroup>
          ))}
        </select>
        <SceltaId opzioni={ranghiOpz} value={rango} onChange={setRango} vuota="senza rango" label="Rango" disabled={busy} />
        <label className="small mi-check" title="Salta i requisiti d'ingresso; non l'esclusiva né i numeri">
          <input type="checkbox" checked={forza} disabled={busy} onChange={(e) => setForza(e.target.checked)} /> forza</label>
        <button type="submit" className="btn primary rg-mini" disabled={busy || !chi}>Entra</button>
      </form>
      <InlineError message={errore} />
    </div>
  );
}

/* ---------------- ranghi ---------------- */
function Ranghi({ org, seggi: tuttiISeggi, onFatto, onSeggio }: { org: Organizzazione; seggi: Seggio[]; onFatto: (o: Organizzazione) => void; onSeggio: () => void }) {
  const { busy, run, errore, toast } = useAzioneOrg();
  const seggi: Opz[] = tuttiISeggi.map((s) => ({ id: s.id, nome: s.nome }));
  const [aperto, setAperto] = useState<number | "nuovo" | "blocco" | null>(null);
  const [nuovoSeggio, setNuovoSeggio] = useState("");
  const ranghi = [...org.ranghi].sort((a, b) => b.ordine - a.ordine || a.nome.localeCompare(b.nome, "it"));
  // D495 (D): ogni creazione e modifica dice che cosa è successo
  const fai = async (fn: () => Promise<Organizzazione>, fatto: string) => {
    const o = await run(fn);
    if (o) { onFatto(o); setAperto(null); toast("ORGANIZZAZIONI", [fatto]); }
  };
  async function creaSeggio(e: React.FormEvent) {
    e.preventDefault();
    if (!nuovoSeggio.trim()) return;
    const nome = nuovoSeggio.trim();
    const s = await run(() => regniApi.creaSeggio(org.id, { nome }));
    if (s) { setNuovoSeggio(""); onSeggio(); toast("ORGANIZZAZIONI", [`Seggio «${nome}» creato: si lega a un rango con «Modifica».`]); }
  }
  async function togliSeggio(s: Seggio) {
    if (!await conferma(`Togliere il seggio «${s.nome}»? Chi siede perde il suo titolo; il rango che lo dava resta, senza seggio.`)) return;
    const x = await run(() => regniApi.eliminaSeggio(s.id));
    if (x) { onSeggio(); toast("ORGANIZZAZIONI", [`Seggio «${s.nome}» tolto.`, ...x.note]); }
  }
  return (
    <div className="mi-blocco">
      {ranghi.length === 0 && aperto !== "nuovo" && <p className="small muted">Nessun rango: i membri stanno senza.</p>}
      {ranghi.length > 0 && (
        <ul className="rg-righe scroll-y">
          {ranghi.map((r) => (
            <li key={r.id} className={`rg-blocco${aperto === r.id ? " aperta" : ""}`}>
              <ul className="rg-righe">
                <Riga titolo={r.nome} sotto={`ordine ${r.ordine} · ${testoPosti(r.membri, r.max_membri)} membri`}
                  dettaglio={[r.nome, `Ordine ${r.ordine} (più alto = più in su)`, r.max_membri ? `Al più ${r.max_membri}` : "Senza limite di numero",
                    r.capo ? "È il capo: uno solo, tenuto da uno solo" : "", r.guida ? "Guida l'organizzazione" : "", r.seggio ? `È il seggio «${r.seggio.nome}»: darlo insedia` : ""].filter(Boolean).join("\n")}
                  chips={<>{r.capo && <span className="chip gold">capo</span>}{r.guida && <span className="chip gold" title="Guida l'organizzazione (D508)">guida</span>}{r.seggio && <span className="chip violet" title={`Seggio «${r.seggio.nome}»`}>seggio</span>}</>}>
                  <button type="button" className="btn ghost rg-mini" disabled={busy} aria-expanded={aperto === r.id} onClick={() => setAperto(aperto === r.id ? null : r.id)}>Modifica</button>
                  <button type="button" className="btn ghost icon" aria-label={`Elimina il rango ${r.nome}`} title="Elimina" disabled={busy}
                    onClick={async () => { if (await conferma(`Eliminare il rango «${r.nome}»? Chi lo ha resta senza rango.`)) fai(() => organizzazioniApi.eliminaRango(r.id), `Rango «${r.nome}» eliminato.`); }}>✕</button>
                </Riga>
              </ul>
              {aperto === r.id && <RangoForm r={r} seggi={seggi} busy={busy} onAnnulla={() => setAperto(null)} onSalva={(b) => fai(() => organizzazioniApi.modificaRango(r.id, b), `Rango «${b.nome ?? r.nome}» salvato.`)} />}
              {aperto === r.id && <ConcessioniFonte fonte={{ tipo: "rango", id: r.id }} titolo="Ciò che dà a chi tiene il rango" />}
            </li>
          ))}
        </ul>
      )}
      {aperto === "nuovo"
        ? <RangoForm seggi={seggi} busy={busy} onAnnulla={() => setAperto(null)} onSalva={(b) => fai(() => organizzazioniApi.creaRango(org.id, { ...b, nome: b.nome ?? "" }), `Rango «${b.nome}» creato.`)} />
        : aperto === "blocco"
          // D (studio sull'inserimento): i ranghi uno per riga, dal più alto al più basso; sotto quelli che ci sono già
          ? <RigheInBlocco label="Ranghi, uno per riga" busy={busy} cosa="ranghi" nomeQuanti="posti" maxLen={80} placeholder={"Gran Maestro ×1\nMaestro ×10\nApprendista"}
              aiuto="Un rango per riga, dal più alto al più basso: l'ordine lo danno le righe (sotto i ranghi che ci sono già). «×10» in fondo = al più 10 membri. Capo e seggio si danno dopo, con «Modifica»"
              chiudi={() => setAperto(null)}
              aggiungi={(() => {
                let i = 0;
                return async (r) => {
                  // l'aggiungi resta quello del primo giro: org è quella di prima, i conta le righe già passate
                  const sotto = org.ranghi.length ? Math.min(...org.ranghi.map((x) => x.ordine)) - 1 : 0;
                  const ordine = Math.max(-1000, sotto - i);
                  const o = await run(() => organizzazioniApi.creaRango(org.id, { nome: r.testo, ordine, max_membri: r.quanti, capo: false, seggio_id: null }));
                  if (!o) return false;
                  i++; onFatto(o);
                  return true;
                };
              })()} />
          : <div className="row">
              <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setAperto("nuovo")}>+ Rango</button>
              <button type="button" className="btn ghost rg-mini" disabled={busy} title="Più ranghi insieme: uno per riga, dal più alto al più basso" onClick={() => setAperto("blocco")}>Più righe</button>
            </div>}
      <InlineError message={errore} />
      <span className="label" title="I seggi dell'organizzazione: un rango che è un seggio insedia chi lo riceve">Seggi</span>
      {tuttiISeggi.length === 0 ? <p className="small muted">Nessun seggio.</p> : (
        <ul className="rg-righe">
          {tuttiISeggi.map((s) => (
            <Riga key={s.id} titolo={s.nome} sotto={s.occupante ? `siede ${chiConTipo(s.occupante)}` : "vuoto"}
              dettaglio={[s.nome, s.occupante ? `Siede ${chiConTipo(s.occupante)}` : "Nessuno siede",
                ...org.ranghi.filter((r) => r.seggio?.id === s.id).map((r) => `Lo dà il rango «${r.nome}»`)].join("\n")}
              chips={org.ranghi.some((r) => r.seggio?.id === s.id) ? undefined : <span className="chip muted" title="Nessun rango lo dà: si lega con «Modifica» su un rango">senza rango</span>}>
              <button type="button" className="btn ghost icon" aria-label={`Togli il seggio ${s.nome}`} title="Togli" disabled={busy} onClick={() => togliSeggio(s)}>✕</button>
            </Riga>
          ))}
        </ul>
      )}
      <form className="rg-riga-mod" onSubmit={creaSeggio} title="Un seggio dell'organizzazione, da legare a un rango. Successione, mandato ed elettori di un regno si danno in Campagna → Regni">
        <input className="input" aria-label="Nuovo seggio" placeholder="Nuovo seggio (es. Gran Maestro)" maxLength={120} value={nuovoSeggio} disabled={busy} onChange={(e) => setNuovoSeggio(e.target.value)} />
        <button type="submit" className="btn ghost rg-mini" disabled={busy || !nuovoSeggio.trim()}>+ Seggio</button>
      </form>
    </div>
  );
}

function RangoForm({ r, seggi, busy, onSalva, onAnnulla }: {
  r?: Rango; seggi: Opz[]; busy: boolean; onSalva: (b: { nome?: string; ordine: number; max_membri: number | null; capo: boolean; seggio_id: number | null; guida: boolean }) => void; onAnnulla: () => void;
}) {
  const [nome, setNome] = useState(r?.nome ?? "");
  const [ordine, setOrdine] = useState(String(r?.ordine ?? 0));
  const [max, setMax] = useState(r?.max_membri != null ? String(r.max_membri) : "");
  const [capo, setCapo] = useState(r?.capo ?? false);
  const [seggio, setSeggio] = useState<number | null>(r?.seggio?.id ?? null);
  const [guida, setGuida] = useState(r?.guida ?? false);
  const ord = intero(ordine);
  const errore = !nome.trim() ? "Dai un nome al rango."
    : ord == null || ord < -1000 || ord > 1000 ? "L'ordine è un intero da −1000 a 1000."
    : erroreMassimo(max);
  return (
    <form className="mi-form" onSubmit={(e) => { e.preventDefault(); if (!errore) onSalva({ nome: nome.trim(), ordine: ord as number, max_membri: intero(max) ?? null, capo, seggio_id: seggio, guida }); }}>
      <label className="field"><span className="label">Nome</span>
        <input className="input" maxLength={80} value={nome} disabled={busy} autoFocus={!r} onChange={(e) => setNome(e.target.value)} placeholder="Maestro…" /></label>
      <label className="field"><span className="label" title="Più alto = più in su nell'elenco">Ordine</span>
        <input className="input num" inputMode="numeric" value={ordine} disabled={busy} onChange={(e) => setOrdine(e.target.value)} /></label>
      <label className="field"><span className="label" title="Vuoto = nessun limite (un solo Gran Maestro, dieci Maestri)">Al più</span>
        <input className="input num" inputMode="numeric" value={max} placeholder="—" disabled={busy} onChange={(e) => setMax(e.target.value)} /></label>
      <label className="field"><span className="label" title="Darlo insedia chi lo riceve; lasciarlo non toglie dal seggio">Seggio</span>
        <SceltaId opzioni={seggi} value={seggio} onChange={setSeggio} vuota="Nessuno" label="Seggio" disabled={busy} /></label>
      <label className="small mi-check mi-largo" title="Il capo: uno solo per organizzazione, tenuto da uno solo. Il capogruppo del party">
        <input type="checkbox" checked={capo} disabled={busy} onChange={(e) => setCapo(e.target.checked)} /> è il capo</label>
      <label className="small mi-check mi-largo" title="Guida l'organizzazione (D508): possono essere più ranghi, separato dal capo">
        <input type="checkbox" checked={guida} disabled={busy} onChange={(e) => setGuida(e.target.checked)} /> guida</label>
      <div className="row mi-largo">
        <button type="button" className="btn ghost" onClick={onAnnulla}>Annulla</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="submit" className="btn primary" disabled={busy || !!errore}>{r ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}

/* ---------------- requisiti ---------------- */
function Requisiti({ org, dati, onFatto }: { org: Organizzazione; dati: DatiOrg; onFatto: (o: Organizzazione) => void }) {
  const { busy, run, toast, errore } = useAzioneOrg();
  const delTipo = dati.tipi.find((t) => t.id === org.tipo.id)?.requisiti ?? [];
  return (
    <>
      {delTipo.length > 0 && (
        <p className="small muted" title="Si cambiano nella sezione Tipi">Del tipo «{org.tipo.nome}»: {delTipo.map((q) => q.testo).join(" · ")}</p>
      )}
      <RequisitiEditor iniziali={org.requisiti} voci={dati.voci} regni={regniDi(dati)} busy={busy}
        onSalva={async (righe) => { const o = await run(() => organizzazioniApi.requisiti(org.id, righe)); if (o) { onFatto(o); toast("ORGANIZZAZIONI", ["Requisiti salvati."]); } }} />
      <InlineError message={errore} />
      <p className="hint">Valgono insieme a quelli del tipo. Chi non li ha non entra, salvo «forza».</p>
    </>
  );
}
