/* La reputazione per il Master (D333–D336): per un PG le sue righe (bersaglio per id, valore, fascia), la rettifica
   (di quanto o a quale valore, con il motivo), la rimozione e la storia; gli inneschi (un cambio che torna a un'ora del
   gioco) con la registrazione; le scale e le fasce per tipo di bersaglio. La fascia emerge dal valore: la calcola il
   server, qui si legge. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { inneschiApi, type Innesco } from "../../api/inneschi";
import {
  reputazioneApi, type BersaglioScala, type EventoReputazione, type RigaReputazione, type Scala,
} from "../../api/reputazione";
import { DataGioco, erroreData } from "../DataGioco";
import {
  NOMI_BERSAGLIO, bersaglioDa, chiaveBersaglio, conSegno, erroreRettifica, erroreScala, fasceDa, fasciaDi, intero,
  testoEventoReputazione, type BozzaFascia,
} from "../../lib/organizzazioniMaster";
import { quando, testoDurata } from "../../lib/regniMaster";
import { DurataLunga, Riga, SceltaId } from "../regni/Comuni";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { SceltaBersaglio, bersagliDa, useAzioneOrg, type Bersagli, type DatiOrg } from "./Comuni";
import { chiediTesto, conferma } from "../../lib/conferma";

export function ReputazioneVista({ dati, pg, onPg }: { dati: DatiOrg; pg: number | null; onPg: (id: number | null) => void }) {
  const bersagli = bersagliDa(dati);
  const [nonce, setNonce] = useState(0);  // un innesco registrato cambia le righe del PG
  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <ReputazionePg key={`${pg}-${nonce}`} dati={dati} bersagli={bersagli} pg={pg} onPg={onPg} />
      </div>
      <div className="ab-lato stack">
        <Inneschi dati={dati} bersagli={bersagli} onRegistrato={() => setNonce((n) => n + 1)} />
        <Scale dati={dati} />
      </div>
    </div>
  );
}

/* ---------------- le righe di un PG ---------------- */
function ReputazionePg({ dati, bersagli, pg, onPg }: { dati: DatiOrg; bersagli: Bersagli; pg: number | null; onPg: (id: number | null) => void }) {
  const { busy, run, errore, toast } = useAzioneOrg();
  const [righe, setRighe] = useState<RigaReputazione[] | null>(null);
  const [storia, setStoria] = useState<EventoReputazione[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [bers, setBers] = useState("");
  const [modo, setModo] = useState<"delta" | "valore">("delta");
  const [numero, setNumero] = useState("");
  const [motivo, setMotivo] = useState("");
  const carica = useCallback(() => {
    if (pg == null) return;
    Promise.all([reputazioneApi.delPg(pg), reputazioneApi.storia(pg)])
      .then(([r, s]) => { setRighe(r); setStoria(s); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, [pg]);
  useEffect(carica, [carica]);
  const errRett = !bersaglioDa(bers) ? "Verso chi?" : erroreRettifica(modo, numero);

  async function rettifica(e: React.FormEvent) {
    e.preventDefault();
    const b = bersaglioDa(bers);
    if (pg == null || !b || errRett) return;
    const n = intero(numero) as number;
    const x = await run(() => reputazioneApi.rettifica(pg, { bersaglio: b, ...(modo === "delta" ? { delta: n } : { valore: n }), motivo: motivo.trim() }));
    if (x) { setNumero(""); setMotivo(""); carica(); toast("REPUTAZIONE", [`Rettifica registrata: ${modo === "delta" ? `${n > 0 ? "+" : ""}${n}` : `ora ${n}`}${motivo.trim() ? ` (${motivo.trim()})` : ""}.`]); }
  }
  async function togli(r: RigaReputazione) {
    if (pg == null) return;
    const m = await chiediTesto(`Togliere la reputazione verso ${r.bersaglio.nome}? Torna a «nessuna» (vale zero); la storia lo ricorda. Il motivo:`, "");
    if (m == null) return;
    const x = await run(() => reputazioneApi.togli(pg, r.id, m.trim()));
    if (x) carica();
  }
  return (
    <Win title="Reputazione di un PG" right={
      <SceltaId className="input rg-corto" opzioni={dati.pg} value={pg} onChange={onPg} label="PG" vuota="Scegli un PG…" />
    }>
      {pg == null ? <p className="small muted">Scegli un PG: le sue reputazioni verso PNG, dei e organizzazioni, per id.</p>
        : err ? <InlineError message={err} />
        : !righe ? <Loading />
        : (
          <>
            {righe.length === 0 ? <p className="small muted">Nessuna reputazione: verso tutti vale zero.</p> : (
              <ul className="rg-righe scroll-y">
                {righe.map((r) => (
                  <Riga key={r.id} titolo={r.bersaglio.nome || "?"}
                    sotto={`${NOMI_BERSAGLIO[r.bersaglio.tipo] ?? r.bersaglio.tipo} · ${conSegno(r.valore)}${r.portata ? ` su ±${r.portata}` : ""}`}
                    dettaglio={[`${r.bersaglio.nome} (${NOMI_BERSAGLIO[r.bersaglio.tipo] ?? r.bersaglio.tipo})`, `Valore ${r.valore}${r.portata ? ` su ±${r.portata}` : ""}`,
                      r.fascia ? `Fascia: ${r.fascia} (emerge dal valore)` : "Nessuna scala per questo bersaglio"].join("\n")}
                    chips={r.fascia ? <span className="chip violet">{r.fascia}</span> : undefined}>
                    <button type="button" className="btn ghost rg-mini" disabled={busy} title="Prepara la rettifica verso questo bersaglio"
                      onClick={() => setBers(chiaveBersaglio(r.bersaglio.tipo, r.bersaglio.id))}>Rettifica</button>
                    <button type="button" className="btn ghost icon" aria-label={`Togli la reputazione verso ${r.bersaglio.nome}`} title="Togli" disabled={busy} onClick={() => togli(r)}>✕</button>
                  </Riga>
                ))}
              </ul>
            )}
            <form className="mi-form og-rettifica" onSubmit={rettifica}>
              <label className="field mi-largo"><span className="label">Verso</span>
                <SceltaBersaglio bersagli={bersagli} value={bers} onChange={setBers} label="Bersaglio" disabled={busy} /></label>
              <span className="field"><span className="label" title="Di quanto cambia, o quale diventa; resta dentro la scala">Cambio</span>
                <span className="mi-durata">
                  <select className="input" aria-label="Come" value={modo} disabled={busy} onChange={(e) => setModo(e.target.value as typeof modo)}>
                    <option value="delta">di (±)</option><option value="valore">diventa</option>
                  </select>
                  <input className="input num" aria-label={modo === "delta" ? "Di quanto" : "Valore nuovo"} inputMode="numeric" value={numero} disabled={busy}
                    placeholder={modo === "delta" ? "+5" : "0"} onChange={(e) => setNumero(e.target.value)} />
                </span>
              </span>
              <label className="field"><span className="label">Motivo</span>
                <input className="input" maxLength={500} value={motivo} disabled={busy} placeholder="ha salvato la figlia del duca…" onChange={(e) => setMotivo(e.target.value)} /></label>
              <div className="row mi-largo">
                <InlineError message={errore} />
                <span className="spacer" />
                {numero && errRett && <span className="hint bad" role="alert">{errRett}</span>}
                <button type="submit" className="btn primary rg-mini" disabled={busy || !!errRett}>Applica</button>
              </div>
            </form>
            <span className="label">Storia</span>
            {storia && storia.length > 0 ? (
              <ul className="rg-storia scroll-y">
                {storia.map((e) => {
                  const t = testoEventoReputazione(e);
                  return (
                    <li key={e.id} title={`${t}\n${quando(e.ora)} · scritto il ${new Date(e.creato_at).toLocaleString("it-IT")}`}>
                      <span className="mono xs muted">{quando(e.ora)}</span>
                      <span className="small rg-taglia">{t}</span>
                    </li>
                  );
                })}
              </ul>
            ) : <p className="small muted">Nessun cambio.</p>}
            <p className="hint">Il giocatore vede la fascia e il numero, non la storia né i motivi.</p>
          </>
        )}
    </Win>
  );
}

/* ---------------- inneschi ----------------
   D358: gli inneschi unici con l'azione «reputazione» (il PG che lo possiede, il bersaglio, di quanto), filtrati. */
const PG_DI = (i: Innesco) => i.pg?.nome ?? i.proprietario.nome;
const DELTA_DI = (i: Innesco) => i.delta ?? 0;

function Inneschi({ dati, bersagli, onRegistrato }: { dati: DatiOrg; bersagli: Bersagli; onRegistrato: () => void }) {
  const { busy, run, toast, errore } = useAzioneOrg();
  const [x, setX] = useState<{ ora_gioco: number; inneschi: Innesco[] } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [aperto, setAperto] = useState<number | "nuovo" | null>(null);
  const nuovo = aperto === "nuovo";
  const carica = useCallback(() => {
    inneschiApi.elenco({ azione: "reputazione" }).then((r) => { setX(r); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, []);
  useEffect(carica, [carica]);
  const scattati = x?.inneschi.filter((i) => i.scattato > 0).length ?? 0;
  async function registra(i: Innesco) {
    if (!await conferma(`Registrare «${i.testo || "l'innesco"}»: ${PG_DI(i)} ${conSegno(DELTA_DI(i) * i.scattato)} verso ${i.bersaglio?.nome ?? "?"}?`)) return;
    const r = await run(() => inneschiApi.registra(i.id));
    if (r) {
      carica(); onRegistrato();
      if (r.riga) toast("ORGANIZZAZIONI", [`${PG_DI(i)} → ${r.riga.bersaglio.nome}: ${r.riga.valore}${r.riga.fascia ? ` (${r.riga.fascia})` : ""}.`]);
    }
  }
  async function attiva(i: Innesco) {
    const r = await run(() => inneschiApi.modifica(i.id, { attivo: !i.attivo }));
    if (r) carica();
  }
  async function elimina(i: Innesco) {
    if (!await conferma("Eliminare l'innesco?")) return;
    const r = await run(async () => { await inneschiApi.elimina(i.id); return true; });
    if (r) { if (aperto === i.id) setAperto(null); carica(); }
  }
  return (
    <Win title="Inneschi di reputazione" right={<span className="row">
      {scattati > 0 && <span className="chip warn" title="Scattati e non ancora registrati">{scattati} da registrare</span>}
      <button type="button" className="btn ghost rg-mini" onClick={() => setAperto(nuovo ? null : "nuovo")} aria-expanded={nuovo}>+ Innesco</button></span>}>
      {err ? <InlineError message={err} /> : !x ? <Loading /> : (
        <>
          {nuovo && <InnescoForm dati={dati} bersagli={bersagli} ora={x.ora_gioco} onFatto={() => { setAperto(null); carica(); }} onAnnulla={() => setAperto(null)} />}
          {x.inneschi.length === 0 ? <p className="small muted">Nessun innesco: un cambio che torna a un'ora del gioco, una volta o ogni tanto.</p> : (
            <ul className="rg-righe scroll-y">
              {x.inneschi.map((i) => (
                <li key={i.id} className={`rg-blocco${aperto === i.id ? " aperta" : ""}`}>
                <ul className="rg-righe">
                <Riga titolo={`${PG_DI(i)} → ${i.bersaglio?.nome || "?"}`} className={i.attivo ? undefined : "rg-finita"}
                  sotto={`${conSegno(DELTA_DI(i))} · ${i.attivo ? quando(i.prossima_ora) : "fermo"}${i.ogni_s ? ` · ogni ${testoDurata(i.ogni_s)}` : ""}`}
                  dettaglio={[i.testo, `${PG_DI(i)} ${conSegno(DELTA_DI(i))} verso ${i.bersaglio?.nome ?? "?"}`, `Prossimo: ${quando(i.prossima_ora)}`,
                    i.ogni_s ? `Ricorre ogni ${testoDurata(i.ogni_s)}` : "Una volta sola", i.attivo ? "" : "Fermo"].filter(Boolean).join("\n")}
                  chips={i.scattato > 0 ? <span className="chip warn">scattato{i.scattato > 1 ? ` ×${i.scattato}` : ""}</span> : undefined}>
                  {i.scattato > 0 && <button type="button" className="btn primary rg-mini" disabled={busy} onClick={() => registra(i)}>Registra</button>}
                  <button type="button" className="btn ghost rg-mini" disabled={busy} aria-expanded={aperto === i.id} onClick={() => setAperto(aperto === i.id ? null : i.id)}>Modifica</button>
                  <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => attiva(i)}>{i.attivo ? "Ferma" : "Riattiva"}</button>
                  <button type="button" className="btn ghost icon" aria-label="Elimina l'innesco" title="Elimina" disabled={busy} onClick={() => elimina(i)}>✕</button>
                </Riga>
                </ul>
                {aperto === i.id && <InnescoForm i={i} dati={dati} bersagli={bersagli} ora={i.prossima_ora} onFatto={() => { setAperto(null); carica(); }} onAnnulla={() => setAperto(null)} />}
                </li>
              ))}
            </ul>
          )}
          <InlineError message={errore} />
          <p className="hint">Scattato, il programma propone: registrarlo cambia la reputazione (una volta per scatto) e porta l'innesco alla prossima ora.</p>
        </>
      )}
    </Win>
  );
}

/** Senza `i` è un innesco nuovo. Modificarne uno lascia di chi è: il PG non cambia (lo dice il server). */
function InnescoForm({ i, dati, bersagli, ora, onFatto, onAnnulla }: { i?: Innesco; dati: DatiOrg; bersagli: Bersagli; ora: number; onFatto: () => void; onAnnulla: () => void }) {
  const { busy, run, errore } = useAzioneOrg();
  const [pg, setPg] = useState<number | null>(i ? i.pg?.id ?? i.proprietario.id : null);
  const [bers, setBers] = useState(i?.bersaglio ? chiaveBersaglio(i.bersaglio.tipo, i.bersaglio.id) : "");
  const [delta, setDelta] = useState(i?.delta != null ? String(i.delta) : "");
  const [assoluta, setAssoluta] = useState<number | null>(ora);
  const [ogni, setOgni] = useState<number | null | undefined>(i?.ogni_s ?? null);
  const [testo, setTesto] = useState(i?.testo ?? "");
  const d = intero(delta);
  const err = pg == null ? "Per quale PG?" : !bersaglioDa(bers) ? "Verso chi?" : d == null || d === undefined || d === 0 ? "Di quanto cambia (un intero diverso da zero)?"
    : assoluta == null ? erroreData() : ogni === undefined ? "La ricorrenza non è valida." : "";
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (err) return;
    const corpo = { bersaglio: bersaglioDa(bers)!, delta: d as number, ogni_s: ogni ?? null, testo: testo.trim() };
    const r = await run(() => (i ? inneschiApi.modifica(i.id, { ...corpo, ...(assoluta !== i.prossima_ora ? { prossima_ora: assoluta as number } : {}) })
      : inneschiApi.crea({ ...corpo, azione: "reputazione", proprietario: { tipo: "pg", id: pg as number }, prossima_ora: assoluta as number })));
    if (r) onFatto();
  }
  return (
    <form className="mi-form" onSubmit={salva}>
      <label className="field" title={i ? "Di chi è non cambia: per un altro PG se ne fa uno nuovo" : undefined}><span className="label">PG</span><SceltaId opzioni={dati.pg} value={pg} onChange={setPg} label="PG" disabled={busy || !!i} /></label>
      <label className="field"><span className="label">Verso</span><SceltaBersaglio bersagli={bersagli} value={bers} onChange={setBers} label="Bersaglio" disabled={busy} /></label>
      <label className="field"><span className="label">Di quanto</span>
        <input className="input num" inputMode="numeric" value={delta} placeholder="−2" disabled={busy} onChange={(e) => setDelta(e.target.value)} /></label>
      <span className="field"><span className="label" title={i ? undefined : `Adesso: ${quando(ora)}`}>Quando</span>
        <span className="mi-durata"><DataGioco ora={ora} disabled={busy} onChange={setAssoluta} etichetta="Quando scatta" /></span>
      </span>
      <label className="field"><span className="label" title="Vuota = una volta sola">Ogni</span><DurataLunga valore={i?.ogni_s ?? null} onChange={setOgni} placeholder="una volta" label="Ricorrenza" /></label>
      <label className="field mi-largo"><span className="label">Testo (va nella storia come motivo)</span>
        <input className="input" maxLength={500} value={testo} disabled={busy} placeholder="la gilda nota la sua assenza…" onChange={(e) => setTesto(e.target.value)} /></label>
      <div className="row mi-largo">
        <InlineError message={errore} />
        <button type="button" className="btn ghost" onClick={onAnnulla}>Annulla</button>
        <span className="spacer" />
        {err && <span className="hint bad" role="alert">{err}</span>}
        <button type="submit" className="btn primary" disabled={busy || !!err}>{i ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}

/* ---------------- scale e fasce ---------------- */
const NOMI_SCALA: Record<BersaglioScala, string> = { png: "PNG", dio: "Dei", organizzazione: "Organizzazioni", affinita: "Affinità dei PNG (le parole)" };

function Scale({ dati }: { dati: DatiOrg }) {
  const [scale, setScale] = useState<Scala[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [aperta, setAperta] = useState<number | "nuova" | null>(null);
  const carica = useCallback(() => { reputazioneApi.scale().then((s) => { setScale(s); setErr(null); }).catch((e) => setErr(errorText(e))); }, []);
  useEffect(carica, [carica]);
  const fatto = () => { setAperta(null); carica(); };
  return (
    <Win title="Scale e fasce" right={<button type="button" className="btn ghost rg-mini" aria-expanded={aperta === "nuova"} onClick={() => setAperta(aperta === "nuova" ? null : "nuova")}>+ Scala</button>}>
      {err ? <InlineError message={err} /> : !scale ? <Loading /> : (
        <>
          {aperta === "nuova" && <ScalaForm dati={dati} onFatto={fatto} onAnnulla={() => setAperta(null)} />}
          <ul className="rg-righe scroll-y">
            {scale.map((s) => (
              <li key={s.id} className={`rg-blocco${aperta === s.id ? " aperta" : ""}`}>
                <ul className="rg-righe">
                  <Riga titolo={s.nome ?? "?"} sotto={`${s.tipo_organizzazione ? s.tipo_organizzazione.nome : NOMI_SCALA[s.bersaglio]} · ±${s.portata}`}
                    dettaglio={[s.nome ?? "", `Vale per: ${s.tipo_organizzazione ? `le organizzazioni di tipo «${s.tipo_organizzazione.nome}»` : NOMI_SCALA[s.bersaglio].toLowerCase()}`,
                      `Portata ±${s.portata}`, ...s.fasce.map((f) => `${f.nome}: da ${f.da}`)].join("\n")}>
                    <button type="button" className="btn ghost rg-mini" aria-expanded={aperta === s.id} onClick={() => setAperta(aperta === s.id ? null : s.id)}>Modifica</button>
                  </Riga>
                </ul>
                {aperta === s.id && <ScalaForm s={s} dati={dati} onFatto={fatto} onAnnulla={() => setAperta(null)} />}
              </li>
            ))}
          </ul>
          <p className="hint">Una scala per tipo di bersaglio; una scala per un tipo di organizzazione vale al posto di quella di tutte. Cambiare le fasce cambia le etichette, non i valori.</p>
        </>
      )}
    </Win>
  );
}

function ScalaForm({ s, dati, onFatto, onAnnulla }: { s?: Scala; dati: DatiOrg; onFatto: () => void; onAnnulla: () => void }) {
  const { busy, run, errore, toast } = useAzioneOrg();
  const [nome, setNome] = useState(s?.nome ?? "");
  const [bersaglio, setBersaglio] = useState<BersaglioScala>(s?.bersaglio ?? "organizzazione");
  const [tipoOrg, setTipoOrg] = useState<number | null>(s?.tipo_organizzazione?.id ?? null);
  const [portata, setPortata] = useState(String(s?.portata ?? 100));
  const [fasce, setFasce] = useState<BozzaFascia[]>(() => (s?.fasce ?? []).map((f) => ({ nome: f.nome, da: String(f.da) })));
  const err = (!s && !nome.trim() ? "Dai un nome alla scala." : "") || erroreScala(portata, fasce);
  const cambia = (i: number, f: Partial<BozzaFascia>) => setFasce((xs) => xs.map((x, j) => (j === i ? { ...x, ...f } : x)));
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (err) return;
    const p = intero(portata) as number;
    const r = await run(() => (s ? reputazioneApi.modificaScala(s.id, { portata: p, fasce: fasceDa(fasce) })
      : reputazioneApi.creaScala({ nome: nome.trim(), bersaglio, tipo_organizzazione_id: bersaglio === "organizzazione" ? tipoOrg : null, portata: p, fasce: fasceDa(fasce) })));
    if (r) { onFatto(); toast("REPUTAZIONE", [s ? `Scala «${s.nome}» salvata.` : `Scala «${nome.trim()}» creata.`]); }
  }
  const anteprima = err ? [] : fasceDa(fasce);
  const p = intero(portata) ?? 0;
  return (
    <form className="mi-form" onSubmit={salva}>
      {!s && (
        <>
          <label className="field"><span className="label">Nome</span>
            <input className="input" maxLength={120} value={nome} disabled={busy} autoFocus onChange={(e) => setNome(e.target.value)} placeholder="Reputazione delle gilde" /></label>
          <label className="field"><span className="label">Bersaglio</span>
            <select className="input" value={bersaglio} disabled={busy} onChange={(e) => setBersaglio(e.target.value as BersaglioScala)}>
              {(Object.keys(NOMI_SCALA) as BersaglioScala[]).map((b) => <option key={b} value={b}>{NOMI_SCALA[b]}</option>)}
            </select></label>
          {bersaglio === "organizzazione" && (
            <label className="field"><span className="label" title="Vuoto = tutte le organizzazioni senza una scala del loro tipo">Tipo di organizzazione</span>
              <SceltaId opzioni={dati.tipi.filter((t) => !t.archiviato).map((t) => ({ id: t.id, nome: t.nome }))} value={tipoOrg} onChange={setTipoOrg} vuota="Tutte" label="Tipo" disabled={busy} /></label>
          )}
        </>
      )}
      <label className="field"><span className="label" title="Il valore resta fra −portata e +portata">Portata (±)</span>
        <input className="input num" inputMode="numeric" value={portata} disabled={busy} onChange={(e) => setPortata(e.target.value)} /></label>
      <fieldset className="mi-largo mi-fs">
        <legend className="label" title="Ognuna vale dal suo numero in su; sotto a tutte vale la prima">Fasce</legend>
        {fasce.map((f, i) => (
          <div key={i} className="rg-riga-mod">
            <input className="input" aria-label={`Fascia ${i + 1}: nome`} maxLength={40} value={f.nome} disabled={busy} onChange={(e) => cambia(i, { nome: e.target.value })} />
            <span className="xs muted">da</span>
            <input className="input num" aria-label={`Fascia ${i + 1}: da`} inputMode="numeric" value={f.da} disabled={busy} onChange={(e) => cambia(i, { da: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label="Togli la fascia" title="Togli" disabled={busy} onClick={() => setFasce((xs) => xs.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setFasce((xs) => [...xs, { nome: "", da: "" }])}>+ Fascia</button></div>
        {anteprima.length > 0 && p > 0 && (
          <p className="xs muted" title="Come si leggono alcuni valori">Anteprima: {[-p, -Math.round(p / 2), 0, Math.round(p / 2), p].map((v) => `${v} ${fasciaDi(anteprima, v)}`).join(" · ")}</p>
        )}
      </fieldset>
      <div className="row mi-largo">
        <InlineError message={errore} />
        <button type="button" className="btn ghost" onClick={onAnnulla}>Annulla</button>
        <span className="spacer" />
        {err && <span className="hint bad" role="alert">{err}</span>}
        <button type="submit" className="btn primary" disabled={busy || !!err}>{s ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}
