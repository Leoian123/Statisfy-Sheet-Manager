/* Il promemoria delle missioni sulla plancia del Master (D255): discreto. Una riga per partecipazione aperta
   (titolo, titolare, rarità, obiettivi fatti), che si apre sugli obiettivi da spuntare e sui finali; gli avvisi
   (D248, D249, D259); l'orologio della campagna (D261, D269) con «Regola»; «Nuova missione» in tre secondi (D244:
   titolo, rarità (D275), titolare e origine bastano, il resto dopo nell'editor). Si aggiorna da solo ogni 15 secondi. */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { missioniApi, orologioApi, type Avviso, type Elenco, type Missione, type ScadenzaAttraversata } from "../../api/missioni";
import { usePolling } from "../../lib/usePolling";
import { daChiave, oraDi, giornoDi, ordinaAvvisi, secondiOrologio, testoOrologio } from "../../lib/missioni";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import {
  EsitiChiusure, PartecipazioneVista, SceltaPersona, SceltaRarita, SceltaTitolare, TestaPartecipazione, useAzione, useMondo, type EsitoChiuso, type Mondo,
} from "./Pezzi";
import "../../styles/missioni.css";

export function Promemoria({ onEvidenti }: { onEvidenti?: (n: number) => void }) {
  const [dati, setDati] = useState<Elenco | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { mondo, errore: errMondo } = useMondo();
  const [aperta, setAperta] = useState<number | null>(null);
  const [nuova, setNuova] = useState(false);
  const [regola, setRegola] = useState(false);
  // gli esiti delle chiusure restano qui finché il Master non li toglie: la riga della partecipazione chiusa sparisce
  const [esiti, setEsiti] = useState<EsitoChiuso[]>([]);

  const carica = useCallback(async () => {
    try { setDati(await missioniApi.elenco()); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, []);
  usePolling(carica, 15000, [carica]);
  const evidenti = (dati?.avvisi ?? []).filter((a) => a.evidente).length;
  useEffect(() => { onEvidenti?.(evidenti); }, [evidenti, onEvidenti]);

  const sostituisci = (m: Missione) => {
    setDati((d) => d && { ...d, missioni: d.missioni.map((x) => (x.id === m.id ? m : x)) });
    carica();  // gli avvisi e l'orologio cambiano con lei
  };
  const righe = (dati?.missioni ?? []).flatMap((m) => m.partecipazioni.filter((p) => p.stato === "aperta").map((p) => ({ m, p })));
  const avvisi = ordinaAvvisi(dati?.avvisi ?? []);
  const titoli = (dati?.missioni ?? []).map((m) => ({ id: m.id, titolo: m.titolo }));

  return (
    <section className="win pl-sec mi-prom" data-sec="altro" aria-labelledby="pl-ms">
      <header className="win-h" id="pl-ms">Missioni
        <span className="spacer" />
        {dati?.ora_gioco != null && (
          <button type="button" className="chip muted mi-oro" aria-expanded={regola} onClick={() => setRegola((x) => !x)}
            title="L'orologio della campagna: giorni dall'apertura dell'MMO (D261, D269). Clicca per regolarlo">{testoOrologio(dati.ora_gioco)}</button>
        )}
        <button type="button" className="btn ghost tv-mini" aria-expanded={nuova} onClick={() => setNuova((x) => !x)}>+ Nuova</button>
      </header>
      <div className="win-b">
        <InlineError message={err ?? errMondo} />
        {regola && dati?.ora_gioco != null && <RegolaOrologio ora={dati.ora_gioco} onFatto={() => { setRegola(false); carica(); }} />}
        {nuova && (mondo ? <NuovaMissione mondo={mondo} onCreata={(m, pid) => { setNuova(false); setAperta(pid); setDati((d) => d && { ...d, missioni: [...d.missioni.filter((x) => x.id !== m.id), m] }); carica(); }}
          onAnnulla={() => setNuova(false)} /> : <Loading />)}
        <EsitiChiusure esiti={esiti} onVia={(pid) => setEsiti((xs) => xs.filter((x) => x.pid !== pid))} />
        {avvisi.length > 0 && (
          <div className="mi-avvisi" role="status">
            {avvisi.map((a, i) => <AvvisoRiga key={`${a.tipo}-${a.partecipazione_id}-${a.finale_id ?? i}`} a={a} onVedi={() => setAperta(a.partecipazione_id)} onFatto={carica} />)}
          </div>
        )}
        {!dati ? (!err && <Loading />) : righe.length === 0
          ? <p className="small muted">Nessuna missione aperta. «+ Nuova» ne apre una al volo; la struttura la dai poi in <Link to="/master/missioni">Campagna → Missioni</Link>.</p>
          : (
            <ul className="mi-righe scroll-y">
              {righe.map(({ m, p }) => (
                <li key={p.id} className={aperta === p.id ? "aperta" : undefined}>
                  <button type="button" className="mi-riga" aria-expanded={aperta === p.id} title={m.descrizione || m.titolo}
                    onClick={() => setAperta(aperta === p.id ? null : p.id)}>
                    <TestaPartecipazione m={m} p={p} />
                  </button>
                  {aperta === p.id && (
                    <div className="mi-dentro">
                      <PartecipazioneVista m={m} p={p} mondo={mondo} onMissione={sostituisci} missioni={titoli}
                        onChiusa={(x) => setEsiti((xs) => [x, ...xs.filter((y) => y.pid !== x.pid)])} />
                      <Link className="xs" to={`/master/missioni?m=${m.id}&p=${p.id}`}>Apri nell'editor</Link>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
      </div>
    </section>
  );
}

/** Un avviso (D248, D249, D259), con ciò che il Master ci fa subito. */
function AvvisoRiga({ a, onVedi, onFatto }: { a: Avviso; onVedi: () => void; onFatto: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  async function successiva(apri: boolean) {
    const r = await run(() => missioniApi.successiva(a.partecipazione_id, apri));
    if (r) { toast("MISSIONI", [apri ? `«${r.titolo}» aperta.` : `«${r.titolo}» scartata.`], { gold: apri }); onFatto(); }
  }
  async function visto() {
    if (a.finale_id == null) return;
    if (await run(() => missioniApi.modificaFinale(a.finale_id as number, { scadenza_vista: true }))) onFatto();
  }
  return (
    <div className={`mi-avv${a.evidente ? " evidente" : ""}`}>
      <span className="small">{a.testo}</span>
      <span className="mi-avv-act">
        {a.tipo === "missione_successiva" ? <>
          <button type="button" className="btn primary tv-mini" disabled={busy} title="La apre per lo stesso titolare, com'è adesso (puoi ritoccarla prima nell'editor)" onClick={() => successiva(true)}>Apri</button>
          <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => successiva(false)}>Scarta</button>
          {a.apre_missione_id != null && <Link className="btn ghost tv-mini" to={`/master/missioni?m=${a.apre_missione_id}`} title="Ritoccala prima di aprirla">Ritocca</Link>}
        </> : <>
          {a.tipo === "finale_scaduto" && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={visto}>Visto</button>}
          <button type="button" className="btn ghost tv-mini" onClick={onVedi}>Vedi</button>
        </>}
      </span>
    </div>
  );
}

/** «Nuova missione» in tre secondi (D244, D254): titolo, rarità (D275), chi la prende e da dove viene; il resto dopo. */
function NuovaMissione({ mondo, onCreata, onAnnulla }: { mondo: Mondo; onCreata: (m: Missione, pid: number) => void; onAnnulla: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [titolo, setTitolo] = useState("");
  const [rarita, setRarita] = useState("");
  const [titolare, setTitolare] = useState("");
  const [origine, setOrigine] = useState("mondo");
  async function vai(e: React.FormEvent) {
    e.preventDefault();
    if (!titolo.trim() || !rarita || !titolare) return;
    const o = daChiave(origine);
    const m = await run(() => missioniApi.crea({ titolo: titolo.trim(), rarita, origine: { tipo: o.tipo as "pg" | "npc" | "mondo", ...(o.id != null ? { id: o.id } : {}) } }));
    if (!m) return;
    const t = daChiave(titolare);
    const r = await run(() => missioniApi.apri(m.id, { tipo: t.tipo as "pg" | "gruppo", id: t.id as number }));
    if (!r) { onCreata(m, -1); return; }
    toast("MISSIONI", [`«${r.titolo}» aperta per ${r.partecipazioni.find((p) => p.id === r.partecipazione_id)?.titolare.nome ?? "il titolare"}.`, "Obiettivi e finali li aggiungi quando servono."], { gold: true });
    onCreata(r, r.partecipazione_id);
  }
  return (
    <form className="mi-veloce" onSubmit={vai}>
      <input className="input mi-largo" aria-label="Titolo della missione" placeholder="Titolo della missione" maxLength={120} value={titolo} disabled={busy}
        onChange={(e) => setTitolo(e.target.value)} autoFocus />
      <span title="La difficoltà sulle 8 rarità: una missione nasce con la sua (D275)">
        <SceltaRarita value={rarita} onChange={setRarita} disabled={busy} />
      </span>
      <SceltaTitolare mondo={mondo} value={titolare} onChange={setTitolare} disabled={busy} />
      <span title="Da dove viene: un PNG che dà l'incarico, un PG che se lo prende, o il Mondo (D244)">
        <SceltaPersona mondo={mondo} value={origine} onChange={setOrigine} label="Origine" disabled={busy} />
      </span>
      <span className="row mi-largo">
        <span className="spacer" />
        <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={onAnnulla}>Annulla</button>
        <button type="submit" className="btn primary tv-mini" disabled={busy || !titolo.trim() || !rarita || !titolare}>Apri la missione</button>
      </span>
    </form>
  );
}

/** Regolare l'orologio (D269): prima l'anteprima delle scadenze che il cambio attraversa, poi la conferma. Non è
 *  tempo vissuto: nessuno rigenera né scala. */
export function RegolaOrologio({ ora, onFatto }: { ora: number; onFatto: () => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [giorno, setGiorno] = useState(String(giornoDi(ora)));
  const [hhmm, setHhmm] = useState(oraDi(ora));
  const [anteprima, setAnteprima] = useState<{ ora: number; scadenze: ScadenzaAttraversata[]; avviso: string } | null>(null);
  const nuova = secondiOrologio(giorno, hhmm);
  async function guarda(e: React.FormEvent) {
    e.preventDefault();
    if (nuova == null) return;
    const r = await run(() => orologioApi.regola(nuova, true));
    if (r) setAnteprima({ ora: nuova, scadenze: r.scadenze, avviso: r.avviso });
  }
  async function conferma() {
    if (!anteprima) return;
    const r = await run(() => orologioApi.regola(anteprima.ora, false));
    if (r) { toast("MISSIONI", [`Orologio regolato: ${testoOrologio(r.ora_gioco)}.`, ...(r.avviso ? [r.avviso] : [])], { gold: true }); onFatto(); }
  }
  return (
    <form className="mi-regola" onSubmit={guarda}>
      <span className="small muted" title="È una correzione dell'ora, non tempo che passa: nessuno rigenera, gli status non scalano. Il tempo che passa si dà con «Il tempo passa» o il riposo">Regola l'orologio</span>
      <label className="small">Giorno <input className="input num mi-q" inputMode="numeric" value={giorno} disabled={busy}
        onChange={(e) => { setGiorno(e.target.value); setAnteprima(null); }} /></label>
      <label className="small">Ora <input className="input mi-ora" value={hhmm} placeholder="08:00" disabled={busy}
        onChange={(e) => { setHhmm(e.target.value); setAnteprima(null); }} /></label>
      {!anteprima
        ? <button type="submit" className="btn tv-mini" disabled={busy || nuova == null || nuova === ora}>Anteprima</button>
        : <button type="button" className="btn primary tv-mini" disabled={busy} onClick={conferma}>Conferma</button>}
      {nuova == null && <span className="xs pl-bad">Giorno intero e ora come 08:30.</span>}
      {anteprima && (
        <div className="mi-largo stack">
          {anteprima.scadenze.length === 0
            ? <span className="small muted">Nessuna scadenza attraversata.</span>
            : <ul className="mi-scad">{anteprima.scadenze.map((s) => (
                <li key={s.finale_id} className="small"><span className={`chip ${s.effetto === "scade" ? "bad" : "good"}`}>{s.effetto === "scade" ? "scade" : "si riapre"}</span> «{s.missione}» ({s.titolare}): {s.finale}</li>
              ))}</ul>}
        </div>
      )}
    </form>
  );
}

