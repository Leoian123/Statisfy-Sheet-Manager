/* Le routine di un PG (D381, D390, passo R-6): l'elenco, il modulo, quando si fanno e i prossimi sette giorni. Il
   giocatore le propone e il Master le approva una volta; il Master le scrive già approvate. Si vivono nel salto a
   forfait di chi è indietro (D541). */
import { useCallback, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { errorText } from "../api/client";
import { routineApi, type AgendaRoutine, type InvitoRoutine, type Routine as Dato } from "../api/routine";
import { useAuth } from "../auth/AuthContext";
import { chiavePreda, ModuloRoutine, useScelteRoutine, type NomiPassi } from "../components/routine/ModuloRoutine";
import { Inviti } from "../components/routine/Inviti";
import { Quando } from "../components/routine/Quando";
import { InlineError, Loading } from "../components/Status";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import { oraDelMondo, testoBreve } from "../lib/calendario";
import { conferma } from "../lib/conferma";
import { bozzaRoutine, cambiati, corpoDi, corpoRoutine, giro, rende, STATO_ROUTINE, testoCompagni, testoQuando, type BozzaRoutine } from "../lib/routine";
import { usePolling } from "../lib/usePolling";
import "../styles/routine.css";

export function Routine() {
  const id = Number(useParams().id);
  return <RoutinePg key={id} pgId={id} />;
}

type Aperta = { cosa: "nuova" } | { cosa: "modifica" | "quando"; id: number } | null;

function RoutinePg({ pgId }: { pgId: number }) {
  const master = useAuth().user?.role === "master";
  const toast = useToast();
  const [lista, setLista] = useState<Dato[] | null>(null);
  const [agenda, setAgenda] = useState<AgendaRoutine | null>(null);
  const [inviti, setInviti] = useState<InvitoRoutine[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [aperta, setAperta] = useState<Aperta>(null);
  const [busy, setBusy] = useState(false);
  const carica = useCallback(async () => {
    try {
      const [l, a, i] = await Promise.all([routineApi.elenco(pgId), routineApi.agenda(pgId), routineApi.inviti(pgId)]);
      setLista(l); setAgenda(a); setInviti(i); setErr(null);
    } catch (e) { setErr(errorText(e)); }
  }, [pgId]);
  usePolling(carica, 30000, [carica]);

  async function fatto() { setAperta(null); await carica(); }
  async function elimina(r: Dato) {
    if (!(await conferma(`Eliminare la routine «${r.nome}»?${r.quando ? " Esce anche dal programma." : ""}`))) return;
    setBusy(true);
    try { await routineApi.elimina(r.id); await fatto(); } catch (e) { toast("ROUTINE", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }

  if (!lista || !agenda) return <Win title="Routine"><InlineError message={err} />{!err && <Loading />}</Win>;
  const adesso = agenda.adesso;
  return (
    <div className="rt-pagina">
      <Win title="Routine" right={aperta?.cosa !== "nuova" && <button type="button" className="btn xs" onClick={() => setAperta({ cosa: "nuova" })}>+ Nuova routine</button>}>
        <InlineError message={err} />
        <p className="xs muted">Che cosa fa il personaggio quando non si gioca. {master ? "Quelle che scrivi tu sono già approvate." : "Il Master le approva una volta, poi si ripetono da sole."} Si vivono quando recupera del tempo saltando in avanti.</p>
        {aperta?.cosa === "nuova" && <Modulo pgId={pgId} master={master} onFatto={fatto} onChiudi={() => setAperta(null)} />}
        {lista.length === 0 && aperta?.cosa !== "nuova" && <p className="small muted">Nessuna routine.</p>}
        <ul className={`rt-lista${aperta ? "" : " scroll-y"}`}>
          {lista.map((r) => {
            const s = STATO_ROUTINE[r.stato];
            const mia = aperta && aperta.cosa !== "nuova" && aperta.id === r.id ? aperta.cosa : null;
            return (
              <li key={r.id} className="rt-riga">
                <div className="rt-testa" title={[...r.passi.map((p) => `${p.ordine + 1}. ${p.testo}`), giro(r.passi) ? "" : "Nessun passo si può vivere"].filter(Boolean).join("\n")}>
                  <b className="rt-nome">{r.nome}</b>
                  <span className={`chip ${s.chip}`} title={s.aiuto}>{s.nome}</span>
                  <span className="small muted">{r.contesto.nome}</span>
                </div>
                <span className="small">{testoQuando(r.quando, adesso)}</span>
                {r.compagni.length > 0 && <span className="small">{testoCompagni(r.compagni)}</span>}
                {r.passi.map((p, i) => p.capito != null && !p.finito && <span key={`c${i}`} className="small muted">Di «{p.oggetto ?? "ciò che studia"}» capisce il {p.capito}%.</span>)}
                {r.passi.map((p, i) => p.copia_persa && <span key={`p${i}`} className="small">Non si fa: {p.copia_persa}. Modificala per scegliere un'altra copia.</span>)}
                {[...new Set(r.passi.map((p) => p.finito).filter(Boolean))].map((f) => <span key={f} className="small">Non si fa più: {f}.</span>)}
                {mia === "modifica" ? <Modulo pgId={pgId} master={master} r={r} onFatto={fatto} onChiudi={() => setAperta(null)} />
                  : mia === "quando" ? <Quando r={r} adesso={adesso} onFatto={fatto} onChiudi={() => setAperta(null)} />
                  : <div className="row">
                      <button type="button" className="btn ghost xs" disabled={busy} onClick={() => setAperta({ cosa: "quando", id: r.id })}>Quando si fa</button>
                      <button type="button" className="btn ghost xs" disabled={busy} onClick={() => setAperta({ cosa: "modifica", id: r.id })}>Modifica</button>
                      <button type="button" className="btn ghost xs" disabled={busy} onClick={() => elimina(r)}>Elimina</button>
                      {r.stato !== "approvata" && <Link className="btn ghost xs" to="/richieste">Richieste</Link>}
                    </div>}
              </li>
            );
          })}
        </ul>
      </Win>
      <div className="stack">
      {inviti.length > 0 && <Inviti pgId={pgId} lista={inviti} adesso={adesso} onRisposta={setInviti} />}
      <Win title="Prossimi sette giorni">
        <p className="xs muted" title="Il presente del personaggio: fin dove ha vissuto">Adesso: {testoBreve(adesso)}</p>
        {agenda.blocchi.length === 0 ? <p className="small muted">Niente in programma.</p> : (
          <ul className="rt-agenda scroll-y">
            {agenda.blocchi.map((b) => {
              const ferma = b.superata_da != null || b.stato !== "approvata";
              return (
                <li key={`${b.routine_id}:${b.inizio}`} className={b.superata_da ? "rt-ferma rt-superata" : ferma ? "rt-ferma" : undefined}
                  title={b.superata_da ? `In questo blocco prevale «${b.superata_da.nome}»` : ferma ? STATO_ROUTINE[b.stato].aiuto : undefined}>
                  <span className="xs mono muted">{testoBreve(b.inizio)}–{oraDelMondo(b.fine)}</span>
                  <span className="small rt-nome">{b.nome}</span>
                  {ferma && <span className="xs muted">{b.superata_da ? `prevale «${b.superata_da.nome}»` : STATO_ROUTINE[b.stato].nome}</span>}
                </li>
              );
            })}
          </ul>
        )}
      </Win>
      </div>
    </div>
  );
}

function nomiDi(r: Dato | undefined): NomiPassi {
  const n: NomiPassi = { abilita: new Map(), oggetti: new Map(), prede: new Map(), progetti: new Map(), luoghi: new Map(), pet: new Map(), compagni: new Map() };
  for (const c of r?.compagni ?? []) n.compagni.set(c.portatore_id, c.nome);
  for (const p of r?.passi ?? []) {
    if (p.abilita_id != null && p.abilita) n.abilita.set(p.abilita_id, p.abilita);
    if (p.terreno_id != null) n.prede.set(chiavePreda(p), `${p.specie ?? "?"} · ${p.terreno ?? "?"}`);
    for (const x of p.pet) n.pet.set(x.id, x.nome);
    if (p.progetto_id != null && p.progetto) n.progetti.set(p.progetto_id, p.progetto);
    if (p.possedimento_id != null && p.luogo) n.luoghi.set(p.possedimento_id, p.luogo);
    if (p.oggetto_id != null && p.oggetto) n.oggetti.set(p.oggetto_id, p.oggetto);
  }
  return n;
}

function Modulo({ pgId, master, r, onFatto, onChiudi }: { pgId: number; master: boolean; r?: Dato; onFatto: () => void; onChiudi: () => void }) {
  const { scelte, errore: erroreScelte } = useScelteRoutine(pgId);
  const [b, setB] = useState<BozzaRoutine>(() => bozzaRoutine(r ? corpoDi(r) : null));
  const [motivo, setMotivo] = useState("");
  const [errore, setErrore] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [nomi] = useState(() => nomiDi(r));
  if (!scelte) return <><InlineError message={erroreScelte} />{!erroreScelte && <Loading />}</>;

  const corpo = corpoRoutine(b);
  const diverso = r && typeof corpo !== "string" ? cambiati(corpoDi(r), corpo) : null;
  const chiede = !master && (!r || (diverso != null && rende(diverso)));

  async function salva() {
    if (typeof corpo === "string") { setErrore(corpo); return; }
    if (r && !Object.keys(diverso ?? {}).length) { onChiudi(); return; }
    setBusy(true); setErrore(null);
    try {
      if (r) await routineApi.modifica(r.id, diverso!, motivo.trim()); else await routineApi.crea(pgId, corpo, motivo.trim());
      onFatto();
    } catch (e) { setErrore(errorText(e)); setBusy(false); }
  }

  return (
    <div className="stack rt-modulo" role="group" aria-label={r ? `Modifica «${r.nome}»` : "Nuova routine"}>
      <ModuloRoutine b={b} set={(x) => { setErrore(null); setB(x); }} scelte={scelte} nomi={nomi} disabled={busy} id={`rt-${r?.id ?? "nuova"}`} />
      {chiede && <>
        {r && <span className="hint warn">Questa modifica torna al Master: finché non la approva, la routine non si vive.</span>}
        <div className="field"><label className="label" htmlFor={`rt-mot-${r?.id ?? 0}`}>Perché (facoltativo)</label>
          <input className="input" id={`rt-mot-${r?.id ?? 0}`} maxLength={2000} value={motivo} disabled={busy} onChange={(e) => setMotivo(e.target.value)} /></div>
      </>}
      <InlineError message={errore} />
      <div className="row">
        <button type="button" className="btn primary" disabled={busy} onClick={salva}>{chiede ? "Manda al Master" : "Salva"}</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={onChiudi}>Annulla</button>
      </div>
    </div>
  );
}
