/* Il banco (D643–D670): i lavori aperti e chiusi, e quello che si sta facendo. Lo usano la pagina «Lavori» del Master
   (tutti) e la scheda del PG (i suoi). Il giocatore apre ciò che sa fare e fa i passaggi; confermare tocca al Master (D664). Ciò che il
   giocatore non deve sapere (i tiri del difetto, la proposta) il server non lo manda. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type LavoroEsito, type LavoroIntero, type PezzoAlBanco, type SezLavori } from "../../api/lavoro";
import { useAppData } from "../../auth/AppData";
import { testoBreve } from "../../lib/calendario";
import { n } from "../../lib/format";
import { copieMateriali, durataLavoro, mancano, mancanoAncora, nomeStato, primaGliAperti, testoMaestria, testoPerche, testoTornano, type SceltaMateriali } from "../../lib/lavoro";
import { altriPortatori, chiavePortatore, daChiave } from "../../lib/oggetti";
import type { RifPortatore } from "../../lib/portatori";
import { conferma } from "../../lib/conferma";
import { romano, voc } from "../../lib/vocabolari";
import type { IstanzaOggetto } from "../../api/types";
import { oggettiApi } from "../../api/oggetti";
import { avvisaRichieste } from "../../api/tickets";
import { altezza } from "../catalogo/Comuni";
import { ScegliPortatore, usePortatori } from "../oggetti/GestioneOggetti";
import { InlineError, Loading } from "../Status";
import { SchedaOggetto } from "../oggetti/SchedaOggetto";
import { useToast } from "../Toast";
import { Win } from "../Win";
import { ApriLavoro } from "./ApriLavoro";
import { ConcludiLavoro } from "./ConcludiLavoro";
import { Materiali } from "./Materiali";
import { Paga } from "./Paga";
import { Luogo, type LuogoLavoro } from "./Luogo";
import { SaFare } from "./SaFare";
import { Stima } from "./Stima";
import "../../styles/abilita.css";
import "../../styles/lavoro.css";

export function Lavori({ chi, master, oggetti, onCambio }: {
  chi?: RifPortatore; master: boolean; onCambio?: () => void;
  /** la borsa di chi si guarda, se chi mostra la schermata l'ha già: il Master può leggere quella di chiunque */
  oggetti?: IstanzaOggetto[];
}) {
  const [sez, setSez] = useState<SezLavori | null>(null);
  const [scelto, setScelto] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [apre, setApre] = useState(false);
  const [versione, setVersione] = useState(0);
  const chiave = chi ? chiavePortatore(chi) : "";
  const leggi = useCallback(() => lavoroApi.lavori(daChiave(chiave) ?? undefined).then((x) => { const r = { ...x, lavori: primaGliAperti(x.lavori) }; setSez(r); return r; }).catch((e) => { setErr(errorText(e)); return null; }), [chiave]);
  useEffect(() => {
    let vivo = true;
    void leggi().then((r) => { if (vivo) setScelto(r?.lavori.find((l) => l.stato === "in_corso" || l.stato === "da_confermare")?.id ?? null); });
    return () => { vivo = false; };
  }, [leggi]);
  if (!sez) return err ? <InlineError message={err} /> : <Loading />;
  const cambiato = () => { void leggi(); setVersione((v) => v + 1); onCambio?.(); };
  const elenco = (
    <>
      {chi && <span className="label">Lavori</span>}
      {sez.lavori.length === 0 ? <p className="small muted">Nessun lavoro{master ? ": aprine uno con un progetto del catalogo." : ": comincia da ciò che sai fare, o quando il Master ne apre uno lo trovi qui."}</p> : (
        <div className="scroll-y" style={altezza(chi ? "220px" : "min(64vh, 620px)")}>
          {sez.lavori.map((l) => (
            <button key={l.id} type="button" className={`ab-riga${l.id === scelto ? " attiva" : ""}`} aria-pressed={l.id === scelto}
                    title={[l.nome, l.inizio_ora != null ? `Cominciato il ${testoBreve(l.inizio_ora)}` : ""].filter(Boolean).join("\n")} onClick={() => setScelto(l.id)}>
              <span className="ab-nome">{l.nome}</span>
              <span className="small muted">{[chi ? "" : l.chi.nome, l.rielabora ? "rielabora" : "", l.bottone ? "con la ricetta" : ""].filter(Boolean).join(" · ")}</span>
              <span className={`chip ${l.stato === "da_confermare" ? "gold" : l.stato === "in_corso" ? "violet" : "muted"}`}>{nomeStato(l.stato)}</span>
            </button>
          ))}
        </div>
      )}
      {master && <div className="row" style={{ marginTop: 8 }}><button type="button" className="btn primary" onClick={() => setApre(true)}>Apri un lavoro</button></div>}
      {apre && <ApriLavoro chi={chi} progetti={sez.progetti} chiudi={() => setApre(false)} onAperto={(id) => { setScelto(id); cambiato(); }} />}
      <InlineError message={err} />
    </>
  );
  const banco = scelto != null && <Banco key={scelto} id={scelto} master={master} oggetti={oggetti} onCambio={cambiato} />;
  return chi ? <div className="stack"><SaFare chi={chi} master={master} versione={versione} onAperto={(id) => { setScelto(id); cambiato(); }} />{elenco}{banco}</div> : (
    <div className="ab-pagina lv-pagina">
      <Win title="Lavori">{elenco}</Win>
      <div className="ab-lato">{banco ? <Win title="Al banco">{banco}</Win> : <Win title="Al banco"><p className="small muted">Scegli un lavoro dall'elenco.</p></Win>}</div>
    </div>
  );
}

function Banco({ id, master, oggetti, onCambio }: { id: number; master: boolean; oggetti?: IstanzaOggetto[]; onCambio: () => void }) {
  const toast = useToast();
  const [l, setL] = useState<LavoroIntero | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [detto, setDetto] = useState<{ pezzo: number; testo: string; male: boolean } | null>(null);
  useEffect(() => {
    let vivo = true;
    lavoroApi.leggi(id).then((r) => { if (vivo) setL(r); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [id]);
  const fai = async (fn: () => Promise<LavoroEsito>, pezzo?: number) => {
    setBusy(true); setErr(null);
    try {
      const r = await fn();
      if (r.lavoro.stato !== l?.stato) avvisaRichieste();
      setL(r.lavoro);
      const p = r.lavoro.pezzi.find((x) => x.pezzo_id === pezzo);
      setDetto(p && r.perche ? { pezzo: p.pezzo_id, testo: testoPerche(r.perche, p, r.lavoro.rielabora, r.lavoro.smonta), male: ["avviso", "perso", "rotto"].includes(r.perche) } : null);
      if (r.note.length) toast("LAVORO", r.note);
      onCambio();
      return r;
    } catch (e) { setErr(errorText(e)); return undefined; } finally { setBusy(false); }
  };
  if (!l) return err ? <InlineError message={err} /> : <Loading />;
  const aperto = l.stato === "in_corso";
  const toccato = l.pezzi.some((p) => p.passaggi.length > 0 || (p.cominciato && p.pronto));
  const pronti = l.pezzi.filter((p) => p.cominciato).length;
  const finisci = async () => {
    const senza = l.pezzi.filter((p) => !p.qualita).map((p) => p.nome);
    const s = senza.length ? `Non sono ancora stati lavorati: ${senza.join(", ")}. ${l.smonta ? "Torneranno meno materiali" : "L'oggetto uscirà senza"}.` : "Poi il Master guarda il lavoro e lo conferma.";
    const sotto = l.pezzi.filter((p) => p.cominciato && p.punti < 0).map((p) => p.nome);
    if (await conferma(`Finire il lavoro? ${sotto.length ? `${l.smonta ? "Sotto zero, non rendono niente" : "Sotto zero, possono rompersi"}: ${sotto.join(", ")}. ` : ""}${s}`)) await fai(() => lavoroApi.finisci(l.id));
  };
  return (
    <div className="stack">
      <div className="lv-testa">
        <b>{l.nome}</b>
        <span className="small muted">{[l.chi.nome, l.base ? `${l.smonta ? "smonta" : l.ripara ? "aggiusta" : l.raccoglie ? "raccoglie" : l.rielabora ? "rielabora" : "da"} ${l.base}` : "", l.rotta ? "era rotto" : "", l.quanti > 1 && !l.raccoglie ? `ne escono ${l.quanti}` : "", l.luogo?.nome ?? ""].filter(Boolean).join(" · ")}</span>
        <span className="chip muted" title={[l.inizio_ora != null ? `Cominciato il ${testoBreve(l.inizio_ora)}` : "", l.fine_ora != null ? `Finito il ${testoBreve(l.fine_ora)}` : ""].filter(Boolean).join("\n") || undefined}>{nomeStato(l.stato)}</span>
      </div>
      {l.descrizione && <p className="small ogg-testo">{l.descrizione}</p>}
      {l.materiali.length > 0 && <p className="small muted">Per la base: {l.materiali.map((m) => `${m.quantita} ${m.nome}`).join(", ")}.</p>}
      {master && aperto && <LuogoDelLavoro l={l} busy={busy} cambia={(x) => fai(() => lavoroApi.luogo(l.id, x))} />}
      {l.stima && <Stima s={l.stima} busy={busy} frena={(pezzo, forza) => fai(() => lavoroApi.forza(l.id, pezzo, forza))} />}
      {l.giornata && <Giornata g={l.giornata} />}
      {l.versione && <p className="small">Versione: {l.versione}.{l.qualita_versione ? ` Per farne una ricetta, ogni pezzo deve uscire almeno ${l.qualita_versione}.` : ""}</p>}
      {l.stato === "perso" && <p className="hint bad">L'oggetto si è rotto mentre lo si rielaborava.</p>}
      {l.stato === "da_confermare" && !master && <p className="small">Il lavoro è finito: ora lo guarda il Master.</p>}
      {l.opera_nome && l.stato === "concluso" && <Uscita l={l} oggetti={oggetti} master={master} />}
      {l.smonta && l.stato === "concluso" && <p className="small">Ha smontato «{l.base}». {testoTornano(l.tornano)}.</p>}
      {l.raccoglie && l.stato === "concluso" && !l.quanti && <p className="small muted">Non ha trovato niente.</p>}
      {l.bottone ? <p className="small muted">Fatto con la ricetta: {l.pezzi.map((p) => p.nome).join(", ")}.</p> : <div className="lv-pezzi">
        {l.pezzi.map((p) => <Pezzo key={p.pezzo_id} l={l} p={p} aperto={aperto} master={master} busy={busy} fai={fai}
                                   detto={detto?.pezzo === p.pezzo_id ? detto : null} />)}
      </div>}
      {(l.aiutanti || l.pagamenti.length > 0) && <Paga l={l} busy={busy} fai={fai} />}
      <InlineError message={err} />
      {aperto && (
        <div className="row">
          {!toccato && <button type="button" className="btn" disabled={busy} title="Prima del primo passaggio: i materiali tornano a chi lavora" onClick={() => fai(() => lavoroApi.annulla(l.id))}>Annulla il lavoro</button>}
          <span className="spacer" />
          <button type="button" className="btn primary" disabled={busy || !pronti} onClick={finisci}>Ho finito</button>
        </div>
      )}
      {master && l.stato === "da_confermare" && (
        <ConcludiLavoro key={`c-${l.id}`} l={l} busy={busy} concludi={(b) => fai(() => lavoroApi.concludi(l.id, b))} riprendi={() => fai(() => lavoroApi.riprendi(l.id))} />
      )}
      {master && l.stato === "concluso" && l.costo != null && <p className="small muted">È costato {n(l.costo)} corone{l.pagato ? `, di cui ${n(l.pagato)} di lavoro pagato` : ""}.</p>}
    </div>
  );
}

/** Il Master sposta il lavoro in un altro luogo (D704): vale dal prossimo passaggio. */
function LuogoDelLavoro({ l, busy, cambia }: { l: LavoroIntero; busy: boolean; cambia: (id: number | null) => void }) {
  const [luoghi, setLuoghi] = useState<LuogoLavoro[]>([]);
  const { tipo, id } = l.chi;
  useEffect(() => {
    let vivo = true;
    lavoroApi.saFare({ tipo, id }).then((r) => { if (vivo) setLuoghi(r.luoghi); }).catch(() => undefined);
    return () => { vivo = false; };
  }, [tipo, id]);
  return <Luogo luoghi={luoghi} value={l.luogo?.id ?? null} onChange={cambia} disabled={busy} />;
}

/** Ciò che ne è uscito: la sua scheda si apre se chi ha lavorato l'ha ancora con sé. */
function Uscita({ l, oggetti, master }: { l: LavoroIntero; oggetti?: IstanzaOggetto[]; master: boolean }) {
  const { rules } = useAppData();
  const [x, setX] = useState<IstanzaOggetto | null>(null);
  const [detto, setDetto] = useState("");
  const apri = async () => {
    setDetto("");
    try {
      const borsa = oggetti ?? (await oggettiApi.istanze(l.chi.tipo, l.chi.id)).istanze;
      const sua = borsa.find((o) => o.oggetto_id === l.opera_id) ?? null;
      setX(sua);
      if (!sua) setDetto(`${l.chi.nome} non l'ha più con sé.`);
    } catch (e) { setDetto(errorText(e)); }
  };
  return (
    <div className="small">{l.ripara ? "È di nuovo a posto" : l.raccoglie ? "Ha trovato" : "Ne è uscito"} {oggetti || master ? <button type="button" className="lv-link" title="Apri la sua scheda" onClick={apri}>«{l.opera_nome}»</button> : `«${l.opera_nome}»`}
      {l.quanti > 1 ? ` × ${l.quanti}` : ""}.{detto && <span className="muted" role="status"> {detto}</span>}
      {x && <SchedaOggetto x={x} slot={rules?.slots ?? []} chiudi={() => setX(null)} />}</div>
  );
}

function Giornata({ g }: { g: NonNullable<LavoroIntero["giornata"]> }) {
  const pieno = Math.min(100, (100 * g.fatica) / Math.max(g.regge, 0.01));
  return (
    <div className="bar" title={`Oltre ${n(g.regge)}, ogni punto di fatica toglie ${n(g.malus)} al tiro. Passa dormendo.`}>
      <div className="bar-top"><span>Fatica di oggi</span><span className="num">{n(g.fatica)} / {n(g.regge)}</span></div>
      <div className="bar-track"><div className="bar-fill" style={{ width: `${pieno}%`, ...(g.fatica >= g.regge ? { background: "var(--warn)" } : {}) }} /></div>
    </div>
  );
}

function Pezzo({ l, p, aperto, master, busy, fai, detto }: {
  l: LavoroIntero; p: PezzoAlBanco; aperto: boolean; master: boolean; busy: boolean; detto: { testo: string; male: boolean } | null;
  fai: (fn: () => Promise<LavoroEsito>, pezzo?: number) => Promise<LavoroEsito | undefined>;
}) {
  const [stop, setStop] = useState("");
  const [modo, setModo] = useState("fermati");
  const [altro, setAltro] = useState("");
  const [scelta, setScelta] = useState<SceltaMateriali>({});
  const manca = mancano(p);
  const guasto = manca.length ? `Mancano materiali: ${manca.join(", ")}` : mancanoAncora(p.materiali, scelta);
  const copie = copieMateriali(scelta);
  const s = stop.trim() ? Number(stop) : null;
  const stopGuasto = s != null && (!Number.isInteger(s) || s < 1);
  const pr = p.prova;
  const passa = (serie: boolean) => fai(() => lavoroApi.passa(l.id, p.pezzo_id, { ...(serie ? { stop: s } : {}), modo }), p.pezzo_id);
  return (
    <div className={`lv-pezzo${p.punti < 0 ? " sotto" : ""}`}>
      <div className="lv-testa">
        <b title={p.descrizione || undefined}>{p.nome}</b>
        <span className="small muted" title={p.ausiliarie.length ? `Aiutano: ${p.ausiliarie.join(", ")}` : undefined}>{p.abilita} · {p.statistica}{p.chi.id !== l.chi.id || p.chi.tipo !== l.chi.tipo ? ` · lo fa ${p.chi.nome}` : ""}</span>
        {p.maestria > 1 && <span className="chip muted" title={testoMaestria(p)}>{romano(p.maestria)}</span>}
        <span className="spacer" />
        {p.cominciato && <span className="lv-punti num" title="Punti fatti finora">{p.punti}</span>}
        {p.qualita && !l.raccoglie && !l.ripara && !l.smonta && <span className={`chip ${p.punti < 0 ? "bad" : "good"}`}>{p.qualita}</span>}
        {p.pronto && p.cominciato && <span className="chip muted" title="Chi lavora lo sapeva già fare">già pronto</span>}
        {p.sotto_zero && !l.raccoglie && !l.smonta && <span className="chip warn" title="È stato sotto zero: a fine lavoro può restarci un difetto, che toglie un gradino">a rischio</span>}
        {p.persi > 0 && <span className="chip muted" title="Da ogni tentativo perso si impara qualcosa">{p.persi} {p.persi === 1 ? "perso" : "persi"}</span>}
      </div>
      {p.effetti.length > 0 && <span className="small">{p.effetti.join(" · ")}</span>}
      {p.passaggi.length > 0 && (
        <div className="lv-passaggi scroll-y" style={altezza("84px")}>
          {p.passaggi.map((x) => <span key={x.id} className={`chip ${x.punti > 0 ? "good" : "bad"}`}
            title={[`Risultato ${n(x.risultato)} contro ${n(x.difficolta)}`, x.malus ? `stanchezza −${n(x.malus)}` : "", durataLavoro(x.secondi), x.critico ? "andata malissimo" : ""].filter(Boolean).join(" · ")}>
            {x.punti > 0 ? `+${x.punti}` : x.punti}</span>)}
        </div>
      )}
      {detto && <p className={`hint ${detto.male ? "bad" : ""}`} role="status">{detto.testo}</p>}
      {aperto && !p.cominciato && <Materiali righe={p.materiali} scelta={scelta} onScelta={setScelta} />}
      {aperto && !p.cominciato && (
        <div className="lv-comandi">
          <span className="small muted">{p.materiali.length ? `Servono ${p.materiali.map((m) => `${m.quantita} ${m.nome}`).join(", ")}` : "Non chiede materiali"}</span>
          {master && <Aiutante id={`lv-${l.id}-${p.pezzo_id}`} value={altro} onChange={setAltro} />}
          <span className="spacer" />
          {p.pronto && !altro && <button type="button" className="btn primary" disabled={busy || !!guasto} title="Lo sa già fare: lo mette com'è, senza tirare. Il tempo passa lo stesso"
                  onClick={() => fai(() => lavoroApi.comincia(l.id, p.pezzo_id, null, true, copie))}>Mettilo com'è</button>}
          <button type="button" className="btn" disabled={busy || !!guasto} title={guasto || undefined}
                  onClick={() => fai(() => lavoroApi.comincia(l.id, p.pezzo_id, daChiave(altro), false, copie))}>{p.persi ? "Ricomincia" : "Comincia"}</button>
        </div>
      )}
      {aperto && !p.cominciato && manca.length > 0 && <span className="hint bad">Mancano: {manca.join(", ")}</span>}
      {aperto && p.cominciato && pr && (
        <>
          <span className="small muted" title={`Esce fra ${n(pr.da)} e ${n(pr.a)}, serve ${n(pr.difficolta)}. Fatica ${n(pr.fatica)}`}>
            Riesce {pr.stanco ? pr.riesce_insistendo : pr.riesce} volte su 100 · {durataLavoro(pr.secondi)}{pr.stanco ? ` · chi lavora è stanco, −${n(pr.malus)}` : ""}</span>
          <div className="lv-comandi">
            <label className="field"><span className="label" title="Si continua da soli fino a questi punti; sotto zero ci si ferma sempre">Fermati a</span>
              <input className="input num" inputMode="numeric" value={stop} placeholder="punti" onChange={(e) => setStop(e.target.value)} /></label>
            <label className="field"><span className="label">Se si stanca</span>
              <select className="input" value={modo} onChange={(e) => setModo(e.target.value)}>{voc().lavoro.modi.map((x) => <option key={x.v} value={x.v}>{x.nome}</option>)}</select></label>
            <span className="spacer" />
            <button type="button" className="btn" disabled={busy} onClick={() => passa(false)}>{p.punti < 0 ? "Insisti" : "Un passaggio"}</button>
            <button type="button" className="btn primary" disabled={busy || s == null || stopGuasto} onClick={() => passa(true)}>Vai</button>
          </div>
        </>
      )}
    </div>
  );
}

function Aiutante({ id, value, onChange }: { id: string; value: string; onChange: (v: string) => void }) {
  const { tutti } = usePortatori();
  return <ScegliPortatore id={id} value={value} onChange={onChange} scelte={tutti ? altriPortatori(tutti) : []} vuoto="lo fa chi ha aperto il lavoro" />;
}
