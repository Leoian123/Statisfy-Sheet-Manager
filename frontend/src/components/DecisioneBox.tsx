/* Una richiesta di decisione (D13) dentro la pagina Richieste: che cosa si decide, il contesto con i nomi accanto agli
   id, e per il Master i tre esiti — accetta, accetta con modifiche, rifiuta. È solo un client di
   POST /tickets/{id}/decisione: nessuna regola qui, l'effetto lo applica il server nella stessa transazione.
   Le richieste sulle abilità (evoluzione, variante, specializzazione, miracolo) e quelle di una voce del catalogo
   (classe, razza: passo 11) hanno il loro modulo per le modifiche; gli altri tipi si ritoccano scrivendo il contenuto.
   D112: una richiesta di specializzazione propone l'abilità che la specializzazione concede, e la mostra con il suo
   testo. Il Master la accetta, oppure sceglie un'altra abilità del catalogo o ne crea una lì. */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { useAppData } from "../auth/AppData";
import { moduloMissioneDa, type ModuloMissione } from "../lib/missioni";
import { SceltaRarita } from "./missioni/Pezzi";
import { abilitaApi, type CatalogoAbilita } from "../api/abilita";
import type { Mech, MechVocabulary } from "../api/mech";
import { richiesteCatalogoApi, type ContenutoVoce, type ContestoVoce } from "../api/classi";
import { pgAbilitaApi } from "../api/pgAbilita";
import { richiesteAbilitaApi, type ContenutoSpecializzazione, type ContestoRichiesta, type TipoRichiestaAbilita } from "../api/richiesteAbilita";
import { ACTIVE_STATUSES, DECISIONE_LABELS, ticketsApi, type EsitoDecisione, type Ticket } from "../api/tickets";
import { contenutoVoceFinale, erroreModuloVoce, haMadre, moduloVoceDa, nomeTipo, testoRisultatoVoce, type ModuloVoce } from "../lib/classi";
import { tipoBreve, testoAbilita } from "../lib/abilita";
import { contenutoFinale, eRichiestaAbilita, erroreModulo, moduloDa, testoEsito, testoRisultato, type Modulo } from "../lib/richiesteAbilita";
import { ScegliAbilitaConcessa } from "./AbilitaPassiva";
import { MechEditor } from "./mech/MechEditor";
import { MechField, loadVocab } from "./mech/MechField";
import { statusApi, type StatusDef } from "../api/status";
import { ModuloCombinazione, RigheCombinazione, type ContenutoCombinazione } from "./CombinazioneStatus";
import { economiaApi } from "../api/economia";
import type { OperaAlPosto } from "../api/offerte";
import type { SceltaOpere } from "../lib/alPosto";
import { AlPosto } from "./offerte/AlPosto";
import "../styles/offerte.css";
import { InlineError } from "./Status";
import { testoLetto } from "../lib/studio";
import { fontiApi, type ContenutoRamo, type VocabolarioRami } from "../api/fonti";
import { erroreRamo, righeRamo } from "../lib/fonti";
import { regolaTesto } from "../lib/vocabolari";
import { lavoroApi, type ContestoLavoro, type SezPezzi } from "../api/lavoro";
import { bozzaProposta, bozzaRicetta, corpoProposta, corpoRicetta, testoAccettata, type ContenutoLavoro, type ContenutoRicetta } from "../lib/lavoro";
import { ModuloArtigiano, type BozzaArtigiano } from "./lavoro/ModuloArtigiano";
import { bozzaRoutine, corpoRoutine, testoFonti, type BozzaRoutine, type ContenutoRoutine } from "../lib/routine";
import { ModuloRoutine, RigheRoutine, useScelteRoutine } from "./routine/ModuloRoutine";

/** D541, D712: il contenuto di una richiesta «progresso_routine» (app/progresso_proposto.py, ContenutoProgresso); `lavori` = i lavori
    da artigiano da cui viene; `studio_s` = i secondi di studio al tavolo (D719); vuoti = le routine di un salto. */
type ContenutoProgresso = { pg_id: number; da: number; a: number; lavori?: number[]; studio_s?: number | null;
  righe: { istanza_id: number; abilita_id: number; nome?: string; usi: number; punti: number | null;
    fonti?: { oggetto_id: number; nome: string; grado_max: number | null; capito?: number | null }[] }[] };

/** Quanto si è usata un'abilità: il tempo di studio, i passaggi di un lavoro, o le volte in una routine. */
const quantoUsata = (c: Pick<ContenutoProgresso, "lavori" | "studio_s">, n: number) =>
  c.studio_s ? `studiata per ${testoLetto(c.studio_s)}` : c.lavori?.length ? `${n} ${n === 1 ? "passaggio" : "passaggi"}` : n === 1 ? "usata una volta" : `usata ${n} volte`;

const AUTORE: Record<string, string> = { giocatore: "un giocatore", master: "il Master", sistema: "il programma", modello: "un modello" };

export function DecisioneBox({ t, master, busy, onDecisa, onErrore }: {
  t: Ticket; master: boolean; busy: boolean;
  /** la richiesta dopo la decisione */
  onDecisa: (t: Ticket, esito: EsitoDecisione) => void;
  onErrore: (e: unknown) => void;
}) {
  const tipo = t.decisione_tipo ?? null;
  const abilita = eRichiestaAbilita(tipo);
  const voce = tipo === "voce_catalogo";
  // D254: la missione che un giocatore propone per un suo PG; il Master la accetta (anche ritoccata) e poi la struttura
  const missione = tipo === "missione";
  // D515 (blocco 3): un ramo d'abilità proposto per una fonte si legge e si ritocca come un modulo, con i nomi accanto agli id
  const ramo = tipo === "ramo";
  const combinazione = tipo === "combinazione_status";
  // D541, D712: il progresso che le routine di un salto o i lavori da artigiano propongono; il Master scrive i punti di ogni abilità
  const progresso = tipo === "progresso_routine";
  // D381: il modello di una routine; il Master lo ritocca con lo stesso modulo della pagina Routine
  const routine = tipo === "routine";
  const { scelte: scelteRt, errore: erroreRt } = useScelteRoutine(routine ? t.char_id ?? null : null);
  const [moduloRt, setModuloRt] = useState<BozzaRoutine | null>(null);
  // D543: l'incantesimo improvvisato che un giocatore chiede di lanciare; il Master ne giudica il livello richiesto
  const improvvisato = tipo === "improvvisato";
  const defImp = improvvisato ? ((t.contenuto ?? {}) as { definizione?: { nome?: string; descrizione?: string; livello_lancio?: number; sfere?: unknown[] } }).definizione ?? {} : null;
  const [livelloImp, setLivelloImp] = useState<string | null>(null);
  // D624: un pagamento a scadenza che non è avvenuto; il Master può scrivere un altro importo o confermare il resto che manca (D616)
  const pagamento = tipo === "pagamento";
  const contPag = (pagamento ? t.contenuto ?? {} : {}) as { importo?: number; motivo?: string; resto_mancante_accettato?: boolean; oggetto_id?: number | null };
  // D683: se si paga con un oggetto, le opere che chi paga può dare al suo posto: le indica il Master
  const [operePag, setOperePag] = useState<OperaAlPosto[]>([]);
  const [sceltaPag, setSceltaPag] = useState<SceltaOpere>({});
  const [moduloPag, setModuloPag] = useState<{ importo: string; resto: boolean } | null>(null);
  // D644, D645: il progetto che un artigiano propone, o la ricetta che chiede per ciò che ha già fatto
  const artigiano = tipo === "lavoro" || tipo === "ricetta";
  const [ctxArt, setCtxArt] = useState<ContestoLavoro | null>(null);
  const [catArt, setCatArt] = useState<SezPezzi | null>(null);
  const [moduloArt, setModuloArt] = useState<BozzaArtigiano | null>(null);
  const [moduloP, setModuloP] = useState<ContenutoProgresso | null>(null);
  const [statusCat, setStatusCat] = useState<StatusDef[] | null>(null);
  const [moduloC, setModuloC] = useState<ContenutoCombinazione | null>(null);
  const [vocRami, setVocRami] = useState<VocabolarioRami | null>(null);
  const [moduloR, setModuloR] = useState<ContenutoRamo | null>(null);
  const [moduloM, setModuloM] = useState<ModuloMissione | null>(null);
  const rarita = useAppData().rules?.rarita ?? [];
  const [ctxVoce, setCtxVoce] = useState<ContestoVoce | null>(null);
  const [moduloVoce, setModuloVoce] = useState<ModuloVoce | null>(null);
  const aperta = (t.status === "aperta" || t.status === "in_esame") && !t.archived_at;
  const [ctx, setCtx] = useState<ContestoRichiesta | null>(null);
  const [ctxErr, setCtxErr] = useState<string | null>(null);
  const [modifica, setModifica] = useState(false);
  const [modulo, setModulo] = useState<Modulo | null>(null);
  const [grezzo, setGrezzo] = useState("");
  const [motivo, setMotivo] = useState("");
  const [errore, setErrore] = useState<string | null>(null);
  const [invio, setInvio] = useState(false);
  /** D112, solo il Master su una specializzazione: il catalogo (per leggere e scegliere l'abilità concessa) e
   *  l'abilità del ciclo che si chiude (da lei parte «Vale usando» di un'abilità creata qui) */
  const [cat, setCat] = useState<CatalogoAbilita | null>(null);
  const [nodoId, setNodoId] = useState<number | null>(null);
  const spec = abilita && tipo === "specializzazione";
  const proposta = (t.contenuto ?? null) as Partial<ContenutoSpecializzazione> | null;

  useEffect(() => {
    let vivo = true;
    setCtx(null); setCtxVoce(null); setCtxErr(null); setModifica(false); setModulo(null); setModuloVoce(null); setErrore(null);
    if (abilita) richiesteAbilitaApi.contesto(t.id).then((c) => { if (vivo) setCtx(c); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    if (voce) richiesteCatalogoApi.contesto(t.id).then((c) => { if (vivo) setCtxVoce(c); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    if (ramo && master) fontiApi.vocabolarioRami().then((v) => { if (vivo) setVocRami(v); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    if (combinazione && master) statusApi.catalogo().then((c) => { if (vivo) setStatusCat(c.status); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    setCtxArt(null); setModuloArt(null);
    if (artigiano) lavoroApi.contesto(t.id).then((c) => { if (vivo) setCtxArt(c); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    if (artigiano && master && aperta) lavoroApi.sezione().then((c) => { if (vivo) setCatArt(c); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    setModuloR(null); setModuloC(null);
    return () => { vivo = false; };
  }, [t.id, t.version, abilita, voce, ramo, combinazione, artigiano, aperta, master]);

  useEffect(() => {
    if (!spec || !master) return;
    let vivo = true;
    setNodoId(null);
    abilitaApi.catalogo().then((c) => { if (vivo) setCat(c); }).catch((e) => { if (vivo) setCtxErr(errorText(e)); });
    // se il contesto non dice di quale abilità si chiude il ciclo, la si legge dalle abilità del personaggio
    if (t.char_id != null && proposta?.istanza_id != null) {
      pgAbilitaApi.di("pg", t.char_id).then((r) => {
        const a = r.abilita.find((x) => x.id === proposta.istanza_id || (x.percorsi ?? []).some((p) => p.id === proposta.istanza_id));
        if (vivo && a) setNodoId(a.abilita_id);
      }).catch(() => undefined);  // senza, «Vale usando» parte vuoto: si sceglie a mano
    }
    return () => { vivo = false; };
  }, [t.id, t.version, spec, master]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    setOperePag([]); setSceltaPag({});
    if (!pagamento || !master || !aperta || contPag.oggetto_id == null) return;
    let vivo = true;
    economiaApi.operePerArretrato(t.id).then((x) => { if (vivo) setOperePag(x); }).catch(() => undefined);
    return () => { vivo = false; };
  }, [t.id, t.version, pagamento, master, aperta, contPag.oggetto_id]);

  function apriModifica() {
    setErrore(null);
    if (abilita) setModulo(moduloDa(tipo, t.contenuto ?? {}, ctx && spec ? { ...ctx, nodo_abilita_id: ctx.nodo_abilita_id ?? nodoId } : ctx));
    else if (voce) setModuloVoce(moduloVoceDa((t.contenuto ?? {}) as unknown as ContenutoVoce));
    else if (missione) setModuloM(moduloMissioneDa(t.contenuto));
    else if (ramo) setModuloR(structuredClone((t.contenuto ?? {}) as unknown as ContenutoRamo));
    else if (combinazione) setModuloC(structuredClone((t.contenuto ?? {}) as unknown as ContenutoCombinazione));
    else if (progresso) setModuloP(structuredClone((t.contenuto ?? {}) as unknown as ContenutoProgresso));
    else if (routine) setModuloRt(bozzaRoutine(t.contenuto as unknown as ContenutoRoutine));
    else if (improvvisato) setLivelloImp(String(defImp?.livello_lancio ?? 1));
    else if (artigiano) setModuloArt(tipo === "lavoro" ? { proposta: bozzaProposta((t.contenuto ?? null) as unknown as ContenutoLavoro | null) }
      : { ricetta: bozzaRicetta(t.contenuto as unknown as ContenutoRicetta), progetto: (t.contenuto as unknown as ContenutoRicetta).progetto_id });
    else if (pagamento) setModuloPag({ importo: String(contPag.importo ?? ""), resto: !!contPag.resto_mancante_accettato });
    else setGrezzo(JSON.stringify(t.contenuto ?? {}, null, 2));
    setModifica(true);
  }

  async function decidi(esito: EsitoDecisione) {
    setErrore(null);
    let contenuto: Record<string, unknown> | undefined;
    if (esito === "accettata_modificata") {
      if (abilita) {
        if (!modulo) return;
        const manca = erroreModulo(tipo, modulo);
        if (manca) { setErrore(manca); return; }
        contenuto = contenutoFinale(tipo, t.contenuto ?? {}, modulo);
      } else if (voce) {
        if (!moduloVoce) return;
        const proposta = (t.contenuto ?? {}) as unknown as ContenutoVoce;
        const manca = erroreModuloVoce(moduloVoce, proposta, ctxVoce);
        if (manca) { setErrore(manca); return; }
        contenuto = contenutoVoceFinale(proposta, moduloVoce, ctxVoce?.pezzi) as unknown as Record<string, unknown>;
      } else if (combinazione) {
        if (!moduloC) return;
        if (moduloC.regola_id == null && moduloC.presente_id == null) { setErrore("Scegli che cosa diventano i due status."); return; }
        contenuto = moduloC as unknown as Record<string, unknown>;
      } else if (missione) {
        if (!moduloM) return;
        const lv = moduloM.livello.trim() ? Number(moduloM.livello) : null;
        if (!moduloM.titolo.trim()) { setErrore("Dai un titolo alla missione."); return; }
        if (!moduloM.rarita) { setErrore("Scegli la rarità della missione: senza non nasce."); return; }
        if (lv != null && !(Number.isInteger(lv) && lv >= 1)) { setErrore("Il livello consigliato è un intero da 1 in su, oppure vuoto."); return; }
        contenuto = { ...(t.contenuto ?? {}), titolo: moduloM.titolo.trim(), descrizione: moduloM.descrizione.trim(), rarita: moduloM.rarita, livello_consigliato: lv };
      } else if (ramo) {
        if (!moduloR) return;
        const manca = erroreRamo(moduloR);
        if (manca) { setErrore(manca); return; }
        contenuto = { ...moduloR, nome: moduloR.nome.trim(), descrizione: moduloR.descrizione.trim() } as unknown as Record<string, unknown>;
      } else if (improvvisato) {
        const lv = Number(livelloImp);
        if (!(Number.isInteger(lv) && lv >= 1)) { setErrore("Il livello richiesto è un intero da 1 in su."); return; }
        contenuto = { ...(t.contenuto ?? {}), definizione: { ...(defImp ?? {}), livello_lancio: lv } };
      } else if (pagamento) {
        if (!moduloPag) return;
        const imp = Number(moduloPag.importo.trim().replace(",", "."));
        if (!(Number.isFinite(imp) && imp > 0)) { setErrore("L'importo è un numero maggiore di zero; per non far pagare nulla, rifiuta la richiesta."); return; }
        contenuto = { ...(t.contenuto ?? {}), importo: imp, resto_mancante_accettato: moduloPag.resto,
          copie: Object.entries(sceltaPag).map(([i, n]) => ({ istanza_id: Number(i), quantita: n })) };
      } else if (artigiano) {
        if (!moduloArt) return;
        const c = "proposta" in moduloArt ? corpoProposta(moduloArt.proposta, (t.contenuto as unknown as ContenutoLavoro).pg_id, true)
          : corpoRicetta(moduloArt.ricetta, t.contenuto as unknown as ContenutoRicetta);
        if (typeof c === "string") { setErrore(c); return; }
        contenuto = c as unknown as Record<string, unknown>;
      } else if (routine) {
        if (!moduloRt) return;
        const c = corpoRoutine(moduloRt);
        if (typeof c === "string") { setErrore(c); return; }
        contenuto = { ...(t.contenuto ?? {}), ...c };
      } else if (progresso) {
        if (!moduloP) return;
        if (!moduloP.righe.some((x) => (x.punti ?? 0) > 0)) { setErrore("Scrivi i punti di almeno un'abilità, o rifiuta la richiesta."); return; }
        contenuto = moduloP as unknown as Record<string, unknown>;
      } else {
        try { contenuto = JSON.parse(grezzo) as Record<string, unknown>; } catch { setErrore("Il contenuto non è scritto bene: controlla virgole e parentesi."); return; }
      }
    }
    if (esito === "rifiutata" && !motivo.trim()) { setErrore("Scrivi perché la rifiuti: chi l'ha proposta lo legge come decisione."); return; }
    setInvio(true);
    try {
      onDecisa(await ticketsApi.decide(t.id, { version: t.version, esito, contenuto, motivazione: motivo.trim() }), esito);
    } catch (e) {
      setErrore(errorText(e));
      onErrore(e);
    } finally { setInvio(false); }
  }

  const fermo = busy || invio;
  // D112: una specializzazione senza l'abilità che concede è ancora da definire (la richiesta nata al grado X)
  // D275: una missione proposta senza rarità (una richiesta di prima) non nasce: la rarità si sceglie prima
  const senzaRarita = missione && !((t.contenuto ?? {}) as { rarita?: unknown }).rarita;
  // D447: un incantesimo dal grimorio con le sole parole del giocatore: la definizione la scrive il Master
  const grimorioDaDefinire = tipo === "incantesimo" && (t.contenuto as { oggetto_istanza_id?: number | null; sfere?: unknown[] } | null)?.oggetto_istanza_id != null
    && !((t.contenuto as { sfere?: unknown[] }).sfere ?? []).length;
  // D702: i punti di ciò che si è studiato arrivano già proposti, e allora si può accettare così com'è
  const senzaPunti = progresso && !((t.contenuto ?? {}) as unknown as ContenutoProgresso).righe?.some((x) => (x.punti ?? 0) > 0);
  const serveModifica = (spec && proposta?.abilita_id == null && !proposta?.nuova) || senzaRarita || grimorioDaDefinire || senzaPunti || (tipo === "lavoro" && !!ctxArt?.avviso);
  // l'abilità proposta, con il suo testo: dal contesto se il server la descrive, altrimenti dal catalogo (il Master)
  const scelta = proposta?.abilita_id != null ? cat?.abilita.find((a) => a.id === proposta.abilita_id) ?? null : null;
  const testoProposta = !spec ? "" : ctx?.abilita_proposta
    ? `${ctx.abilita_proposta.nome}${ctx.abilita_proposta.tipo ? ` (${ctx.abilita_proposta.tipo})` : ""}${ctx.abilita_proposta.testo ? `: ${ctx.abilita_proposta.testo}` : ""}`
    : scelta ? testoAbilita(scelta)
      : proposta?.nuova ? `${proposta.nuova.nome} (${tipoBreve(proposta.nuova.tipo).toLowerCase()}, da creare nel catalogo)` : "";
  return (
    <div className="stack rq-dec" role="group" aria-label="Decisione">
      <div className="sysmsg gold">
        <span className="tag">[{(tipo ? DECISIONE_LABELS[tipo] ?? tipo : "Decisione").toUpperCase()}]</span>
        <span className="small muted">Proposta di: {AUTORE[t.autore_tipo ?? ""] ?? "—"}{t.autore_tipo === "giocatore" ? ` (${t.author_name})` : ""}</span>
        {ctx?.righe.map(([k, v]) => <span key={k} className="small rq-pre"><span className="muted">{k}</span> {v}</span>)}
        {ctx?.base_testo && <span className="small"><span className="muted">La base</span> {ctx.base_testo}</span>}
        {testoProposta && <span className="small rq-pre"><span className="muted">Abilità che la specializzazione concede</span> {testoProposta}</span>}
        {spec && serveModifica && ACTIVE_STATUSES.includes(t.status) && <span className="small muted">Ancora da definire: scegli un'abilità del catalogo, passiva o attiva, oppure creane una nuova.</span>}
        {grimorioDaDefinire && <span className="small muted">Ancora da definire: scrivi sfere, meccanica e livello con «Definisci e accetta».</span>}
        {ctx?.mech_testo && !ctx.mech_nelle_righe && <span className="small"><span className="muted">Meccanica</span> {ctx.mech_testo}</span>}
        {ctxVoce?.righe.map(([k, v]) => <span key={k} className="small rq-pre"><span className="muted">{k}</span> {v}</span>)}
        {ctxArt?.righe.map(([k, v], i) => <span key={i} className="small rq-pre"><span className="muted">{k}</span> {v}</span>)}
        {missione && righeMissione(t, rarita).map(([k, v]) => <span key={k} className="small rq-pre"><span className="muted">{k}</span> {v}</span>)}
        {ramo && righeRamo((t.contenuto ?? {}) as unknown as ContenutoRamo, vocRami).map(([k, v]) => <span key={k} className="small rq-pre"><span className="muted">{k}</span> {v}</span>)}
        {combinazione && <RigheCombinazione c={(t.contenuto ?? {}) as unknown as ContenutoCombinazione} cat={statusCat} />}
        {progresso && ((t.contenuto ?? {}) as unknown as ContenutoProgresso).righe?.map((x) => (
          <span key={x.istanza_id} className="small rq-pre"><span className="muted">{x.nome || "Abilità"}</span> {quantoUsata((t.contenuto ?? {}) as unknown as ContenutoProgresso, x.usi)}{x.fonti?.length ? ` ${testoFonti(x.fonti)}` : ""}{x.punti != null ? ` · ${x.punti.toLocaleString("it-IT")} punti` : ""}</span>
        ))}
        {routine && <RigheRoutine c={t.contenuto as unknown as ContenutoRoutine} scelte={scelteRt} />}
        {improvvisato && defImp && <>
          <span className="small rq-pre"><span className="muted">Incantesimo</span> {defImp.nome ?? "—"} · livello richiesto {defImp.livello_lancio ?? "—"} · {(defImp.sfere ?? []).length} {(defImp.sfere ?? []).length === 1 ? "sfera" : "sfere"}</span>
          {defImp.descrizione && <span className="small rq-pre"><span className="muted">Descrizione</span> {defImp.descrizione}</span>}
          <span className="small muted">Accettata, parte subito {((t.contenuto ?? {}) as { scontro_id?: number | null }).scontro_id != null ? "nello scontro" : "fuori dagli scontri"} come se lo lanciassi tu.</span>
        </>}
        {pagamento && <>
          <span className="small rq-pre"><span className="muted">Non pagato</span> {contPag.importo ?? "—"}</span>
          {contPag.motivo && <span className="small rq-pre"><span className="muted">Perché</span> {contPag.motivo}</span>}
          <span className="small muted">Accettata, il pagamento avviene adesso; rifiutata, il dovuto è condonato.</span>
          {operePag.length > 0 && <span className="small muted">Chi paga ha anche opere nate da quell'oggetto: valgono lo stesso, ma partono solo se le indichi tu, accettando con modifiche.</span>}
        </>}
        {!abilita && !voce && !missione && !ramo && !combinazione && !progresso && !improvvisato && !pagamento && !artigiano && !routine && <pre className="rq-json small">{JSON.stringify(t.contenuto ?? {}, null, 2)}</pre>}
      </div>
      {ctx?.confronto && (
        <div className="sysmsg" role="group" aria-label="Confronto con l'incantesimo che c'è già">
          <span className="tag">[{ctx.confronto.esito === "variante" ? "STESSO NOME, ALTRA IDEA: NASCE UNA VARIANTE" : "STESSO NOME, STESSA IDEA: VALE QUELLO CHE C'È"}]</span>
          {([["Nel catalogo", ctx.confronto.originale], ["Proposto", ctx.confronto.proposta]] as const).map(([k, x]) => (
            <span key={k} className="small rq-pre"><span className="muted">{k}</span> <b>{x.nome}</b> · {x.sfere.join(" + ") || "—"}
              {x.livello_lancio != null ? ` · livello ${x.livello_lancio}` : ""}{x.mech_testo ? ` · ${x.mech_testo}` : ""}</span>
          ))}
        </div>
      )}
      {ctxErr && <InlineError message={ctxErr} />}
      {erroreRt && <InlineError message={erroreRt} />}
      {aperta && ctxVoce?.avviso && <div className="sysmsg bad" role="status"><span className="tag">[COSÌ COM'È NON SI PUÒ ESEGUIRE]</span><span className="small">{ctxVoce.avviso}</span></div>}
      {aperta && ctx?.avviso && <div className="sysmsg bad" role="status"><span className="tag">[COSÌ COM'È NON SI PUÒ ESEGUIRE]</span><span className="small">{ctx.avviso}</span></div>}

      {aperta && ctxArt?.avviso && <div className="sysmsg bad" role="status"><span className="tag">[COSÌ COM'È NON SI PUÒ ACCETTARE]</span><span className="small">{ctxArt.avviso}</span></div>}

      {t.esito && (
        <div className={`rq-decision rq-dec-${t.esito.esito === "rifiutata" ? "bad" : "good"}`}>
          <b>{testoEsito(t.esito.esito, t.deciso_da_name)}.</b>{" "}
          {t.esito.esito !== "rifiutata" && (missione ? <RisultatoMissione risultato={t.esito.risultato} master={master} />
            : <span className="small">{artigiano ? testoAccettata(tipo, t.esito.risultato) : voce ? testoRisultatoVoce(t.esito.risultato) : testoRisultato(tipo, t.esito.risultato)}</span>)}
        </div>
      )}

      {master && aperta && (
        <div className="stack rq-dec-form">
          {modifica && abilita && modulo && ctx && <ModuloAbilita tipo={tipo} m={modulo} set={(p) => setModulo({ ...modulo, ...p })} ctx={ctx} cat={cat} />}
          {modifica && voce && moduloVoce && ctxVoce?.tipo && (
            <div className="stack rq-dec-mod">
              <div className="seg" role="group" aria-label="Quale voce">
                <button type="button" aria-pressed={moduloVoce.via === "nuova"} onClick={() => setModuloVoce({ ...moduloVoce, via: "nuova" })}>Una voce nuova</button>
                <button type="button" aria-pressed={moduloVoce.via === "esistente"} onClick={() => setModuloVoce({ ...moduloVoce, via: "esistente" })}>Collega a una del catalogo</button>
              </div>
              {moduloVoce.via === "esistente" ? (
                <label className="field">
                  <span className="label">{nomeTipo(ctxVoce)} del catalogo</span>
                  <select className="input" value={moduloVoce.voceId ?? ""} onChange={(e) => setModuloVoce({ ...moduloVoce, voceId: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {ctxVoce.voci.map((v) => <option key={v.id} value={v.id}>{v.nome}</option>)}
                  </select>
                  <span className="hint">La proposta indica una voce che c'è già, magari con un altro nome: il personaggio riceve quella.</span>
                </label>
              ) : <>
                <label className="field">
                  <span className="label">Nome</span>
                  <input className="input" maxLength={120} value={moduloVoce.nome} onChange={(e) => setModuloVoce({ ...moduloVoce, nome: e.target.value })} />
                </label>
                <label className="field">
                  <span className="label">Descrizione</span>
                  <textarea className="input" rows={2} maxLength={4000} value={moduloVoce.descrizione} onChange={(e) => setModuloVoce({ ...moduloVoce, descrizione: e.target.value })} />
                </label>
                {haMadre(ctxVoce) && (
                  <label className="field">
                    <span className="label">Deriva da</span>
                    <select className="input" value={moduloVoce.parentId ?? ""} onChange={(e) => setModuloVoce({ ...moduloVoce, parentId: e.target.value ? Number(e.target.value) : null })}>
                      <option value="">— nessuna —</option>
                      {(ctxVoce.madri ?? ctxVoce.classi).map((v) => <option key={v.id} value={v.id}>{v.nome}</option>)}
                    </select>
                  </label>
                )}
              </>}
            </div>
          )}
          {modifica && missione && moduloM && (
            <div className="stack rq-dec-mod">
              <div className="field"><label className="label" htmlFor="rq-dec-mt">Titolo</label>
                <input className="input" id="rq-dec-mt" maxLength={120} value={moduloM.titolo} onChange={(e) => setModuloM({ ...moduloM, titolo: e.target.value })} /></div>
              <div className="field"><label className="label" htmlFor="rq-dec-md">Descrizione</label>
                <textarea className="input" id="rq-dec-md" rows={3} maxLength={5000} value={moduloM.descrizione} onChange={(e) => setModuloM({ ...moduloM, descrizione: e.target.value })} /></div>
              <div className="rq-dec-grid">
                <div className="field"><label className="label" htmlFor="rq-dec-mr" title="La difficoltà sulle 8 rarità: è necessaria">Rarità</label>
                  <SceltaRarita id="rq-dec-mr" value={moduloM.rarita} onChange={(rarita) => setModuloM({ ...moduloM, rarita })} /></div>
                <div className="field"><label className="label" htmlFor="rq-dec-ml">Livello consigliato</label>
                  <input className="input num" id="rq-dec-ml" inputMode="numeric" value={moduloM.livello} onChange={(e) => setModuloM({ ...moduloM, livello: e.target.value })} /></div>
              </div>
              <span className="hint">Accettata, nasce la missione con origine il personaggio e una partecipazione aperta per lui. Obiettivi e finali li dai poi in Campagna → Missioni.</span>
            </div>
          )}
          {modifica && ramo && moduloR && <ModuloRamo m={moduloR} set={setModuloR} voc={vocRami} />}
          {modifica && combinazione && moduloC && <ModuloCombinazione c={moduloC} cat={statusCat} set={setModuloC} />}
          {modifica && artigiano && moduloArt && <ModuloArtigiano b={moduloArt} pg={Number((t.contenuto as { pg_id?: number } | null)?.pg_id ?? 0)} set={setModuloArt} dati={catArt} />}
          {modifica && routine && moduloRt && scelteRt && <ModuloRoutine b={moduloRt} set={setModuloRt} scelte={scelteRt} id={`rq-rt-${t.id}`} />}
          {modifica && progresso && moduloP && (
            <div className="stack rq-dec-mod">
              {moduloP.righe.map((x, i) => (
                <div key={x.istanza_id} className="field"><label className="label" htmlFor={`rq-dec-p${i}`}>{x.nome || "Abilità"} ({quantoUsata(moduloP, x.usi)}{x.fonti?.length ? ` ${testoFonti(x.fonti)}` : ""}): punti di progresso</label>
                  <input className="input num" id={`rq-dec-p${i}`} type="number" min={0} step="any" value={x.punti ?? ""}
                    onChange={(e) => { const v = e.target.value.trim().replace(",", "."); const n = v === "" ? null : Number(v);
                      setModuloP({ ...moduloP, righe: moduloP.righe.map((y, j) => j === i ? { ...y, punti: n != null && Number.isFinite(n) ? n : y.punti } : y) }); }} /></div>
              ))}
              <span className="hint">I punti si danno come al tavolo (D66, D89); un'abilità lasciata vuota non avanza.</span>
            </div>
          )}
          {modifica && improvvisato && livelloImp != null && (
            <div className="field"><label className="label" htmlFor={`rq-dec-imp-${t.id}`}>Livello richiesto</label>
              <input className="input num" id={`rq-dec-imp-${t.id}`} inputMode="numeric" value={livelloImp} onChange={(e) => setLivelloImp(e.target.value)} />
              <span className="hint">Lo giudichi tu: accettata con questo livello, parte subito.</span></div>
          )}
          {modifica && pagamento && moduloPag && (
            <div className="stack rq-dec-mod">
              <div className="field"><label className="label" htmlFor={`rq-dec-pag-${t.id}`}>{contPag.oggetto_id != null ? "Quanti ne dà adesso" : "Importo da pagare adesso"}</label>
                <input className="input num" id={`rq-dec-pag-${t.id}`} inputMode="decimal" value={moduloPag.importo} onChange={(e) => setModuloPag({ ...moduloPag, importo: e.target.value })} />
                <span className="hint">Una parte, uno sconto o una mora: lo decidi tu.</span></div>
              {contPag.oggetto_id == null && <label className="row small rq-casella"><input type="checkbox" checked={moduloPag.resto} onChange={(e) => setModuloPag({ ...moduloPag, resto: e.target.checked })} />
                Va bene se chi incassa non ha le monete per tutto il resto: la differenza resta a chi paga</label>}
              <AlPosto chi="chi paga" servono={Math.max(0, Math.trunc(Number(moduloPag.importo.trim().replace(",", ".")) || 0))} opere={operePag} scelta={sceltaPag} onScelta={setSceltaPag} />
            </div>
          )}
          {modifica && !abilita && !voce && !missione && !ramo && !combinazione && !progresso && !improvvisato && !pagamento && !artigiano && !routine && (
            <div className="field">
              <label className="label" htmlFor="rq-dec-json">Contenuto finale</label>
              <textarea className="input rq-json" id="rq-dec-json" rows={8} spellCheck={false} value={grezzo} onChange={(e) => setGrezzo(e.target.value)} />
              <span className="hint">Ogni riferimento è un id. Il server lo verifica con lo schema del tipo.</span>
            </div>
          )}
          <div className="field">
            <label className="label" htmlFor="rq-dec-mot">Motivazione</label>
            <textarea className="input" id="rq-dec-mot" rows={2} maxLength={5000} value={motivo} placeholder="Obbligatoria per rifiutare; chi ha proposto la legge come decisione"
              onChange={(e) => setMotivo(e.target.value)} />
          </div>
          <InlineError message={errore} />
          <div className="row rq-actions">
            {modifica ? <>
              <button type="button" className="btn primary" disabled={fermo} onClick={() => decidi("accettata_modificata")}>Accetta con queste modifiche</button>
              <button type="button" className="btn ghost" disabled={fermo} onClick={() => { setModifica(false); setErrore(null); }}>Annulla le modifiche</button>
            </> : <>
              <button type="button" className="btn primary" disabled={fermo || serveModifica || (abilita && !ctx) || (artigiano && (!ctxArt || !!ctxArt.avviso)) || (voce && (!ctxVoce || !!ctxVoce.avviso))}
                title={artigiano && serveModifica ? "Manca ancora qualcosa: scrivilo con «Definisci e accetta»"
                  : senzaPunti ? "Scrivi i punti di progresso con «Definisci e accetta»"
                  : senzaRarita ? "Manca la rarità della missione: sceglila con «Definisci e accetta»"
                  : serveModifica ? "È ancora da definire: scegli o crea l'abilità che concede con «Definisci e accetta»" : "Applica la proposta così com'è"}
                onClick={() => decidi("accettata")}>Accetta</button>
              <button type="button" className={`btn${serveModifica ? " primary" : ""}`} disabled={fermo || (abilita && !ctx) || (voce && !ctxVoce) || (artigiano && !ctxArt)} onClick={apriModifica}>
                {serveModifica ? "Definisci e accetta" : "Accetta con modifiche"}</button>
            </>}
            <button type="button" className="btn danger" disabled={fermo} onClick={() => decidi("rifiutata")}>Rifiuta</button>
          </div>
          <span className="hint">Accettare applica subito l'effetto. Rifiutare non cambia nulla. Intanto il gioco non è bloccato.</span>
        </div>
      )}
    </div>
  );
}

/* ---------- D254: la missione proposta da un giocatore ---------- */
function righeMissione(t: Ticket, rarita: { chiave: string; nome: string }[]): [string, string][] {
  // accettata con modifiche: vale il contenuto deciso
  const m = moduloMissioneDa(t.esito?.contenuto ?? t.contenuto);
  return [["Per", t.char_name ?? "—"], ["Titolo", m.titolo || "—"],
    ["Rarità", rarita.find((r) => r.chiave === m.rarita)?.nome ?? (m.rarita || "— (da scegliere prima di accettare)")],
    ...(m.livello ? [["Livello consigliato", m.livello] as [string, string]] : []),
    ...(m.descrizione ? [["Descrizione", m.descrizione] as [string, string]] : [])];
}

function RisultatoMissione({ risultato, master }: { risultato: unknown; master: boolean }) {
  const r = (risultato ?? {}) as { missione_id?: number; partecipazione_id?: number };
  return (
    <span className="small">La missione è nata, con una partecipazione aperta per il personaggio.{" "}
      {master && r.missione_id != null && <Link to={`/master/missioni?m=${r.missione_id}${r.partecipazione_id != null ? `&p=${r.partecipazione_id}` : ""}`}>Strutturala: obiettivi e finali</Link>}
    </span>
  );
}

/* ---------- Il modulo delle modifiche per le richieste sulle abilità ---------- */
function ModuloAbilita({ tipo, m, set, ctx, cat }: {
  tipo: TipoRichiestaAbilita; m: Modulo; set: (p: Partial<Modulo>) => void; ctx: ContestoRichiesta;
  /** solo per una specializzazione (D112): il catalogo fra cui scegliere l'abilità concessa */
  cat?: CatalogoAbilita | null;
}) {
  const [voc, setVoc] = useState<{ vocab: MechVocabulary | null; stats: string[] } | null>(null);
  const [vocErr, setVocErr] = useState<string | null>(null);
  const variante = tipo === "variante";
  useEffect(() => {
    if (variante) loadVocab().then(setVoc).catch((e) => setVocErr(errorText(e)));
  }, [variante]);

  if (tipo === "specializzazione") {
    return (
      <div className="stack rq-dec-mod">
        <span className="small muted">La specializzazione di questo ciclo concede al personaggio un'abilità del catalogo, passiva o attiva, oppure un ramo dell'abilità del ciclo con i suoi gradi (una teoria, D396): scegline una, oppure creala qui. Accettando, il ciclo si chiude e l'abilità del ciclo resta al grado X, padroneggiata: per un nuovo ciclo il personaggio torna ai fondamentali.</span>
        {!cat ? <p className="small muted">Caricamento…</p> : (
          <ScegliAbilitaConcessa id="rq-sc" cat={cat} via={m.via} onVia={(via) => set({ via })} abilitaId={m.abilita_id} onAbilita={(abilita_id) => set({ abilita_id })} ramoDi={ctx.nodo_abilita_id ?? null}
            m={m.nuova} set={(p) => set({ nuova: { ...m.nuova, ...p } })} mods={m.modificatori} setMods={(modificatori) => set({ modificatori })}
            flags={m.flags} setFlags={(flags) => set({ flags })} />
        )}
        {ctx.miracolo && (
          <div className="field">
            <label className="label" htmlFor="rq-dec-dio-nota" title="Solo una nota: non ha effetti sulle regole">Il rapporto con il dio (facoltativo)</label>
            <textarea className="input" id="rq-dec-dio-nota" rows={2} maxLength={2000} value={m.contesto_dio} onChange={(e) => set({ contesto_dio: e.target.value })} />
          </div>
        )}
      </div>
    );
  }

  if (tipo === "evoluzione") {
    return (
      <div className="stack rq-dec-mod">
        <div className="seg" role="group" aria-label="Che ramo si apre">
          <button type="button" aria-pressed={m.via === "ramo"} onClick={() => set({ via: "ramo" })}>Un ramo del catalogo</button>
          <button type="button" aria-pressed={m.via === "nuova"} onClick={() => set({ via: "nuova" })}>Una skill nuova</button>
        </div>
        {m.via === "ramo" ? (
          <div className="field">
            <label className="label" htmlFor="rq-dec-ramo">Ramo</label>
            <select className="input" id="rq-dec-ramo" value={m.abilita_id ?? ""} onChange={(e) => set({ abilita_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">{ctx.rami?.length ? "Scegli…" : "Il catalogo non ha rami di questa skill"}</option>
              {(ctx.rami ?? []).map((r) => <option key={r.id} value={r.id} title={r.descrizione}>{r.nome}</option>)}
            </select>
          </div>
        ) : <>
          <div className="field">
            <label className="label" htmlFor="rq-dec-nome">Nome della skill nuova</label>
            <input className="input" id="rq-dec-nome" maxLength={120} value={m.nome} onChange={(e) => set({ nome: e.target.value })} />
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-desc">Descrizione</label>
            <textarea className="input" id="rq-dec-desc" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-cat">Categoria</label>
            <select className="input" id="rq-dec-cat" value={m.categoria_id ?? ""} onChange={(e) => set({ categoria_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">Quella della skill madre</option>
              {(ctx.categorie ?? []).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
            </select>
          </div>
          <div className="field"><span className="label">Meccanica (facoltativa)</span>
            <MechField value={m.mech} onChange={(mech) => set({ mech })} name={m.nome} kindHint="skill" /></div>
          <span className="hint">Nasce nel catalogo come ramo della skill madre: la potranno aprire anche altri personaggi.</span>
        </>}
      </div>
    );
  }
  if (tipo === "incantesimo") {
    // D6, D13: le sfere e gli altri numeri del wizard restano quelli proposti; qui si cambiano nome, testo, meccanica e chi lo impara
    return (
      <div className="stack rq-dec-mod">
        <div className="field">
          <label className="label" htmlFor="rq-dec-nome">Nome dell'incantesimo</label>
          <input className="input" id="rq-dec-nome" maxLength={120} value={m.nome} onChange={(e) => set({ nome: e.target.value })} />
        </div>
        <div className="field">
          <label className="label" htmlFor="rq-dec-desc">Effetto</label>
          <textarea className="input" id="rq-dec-desc" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </div>
        <div className="field">
          <label className="label" htmlFor="rq-dec-pg">Lo impara</label>
          <select className="input" id="rq-dec-pg" value={m.pg_id ?? ""} onChange={(e) => set({ pg_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">Nessuno: solo il catalogo</option>
            {(ctx.personaggi ?? []).map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
          </select>
        </div>
        <div className="field"><span className="label">Meccanica</span>
          <MechField value={m.mech} onChange={(mech) => set({ mech })} name={m.nome} kindHint="incantesimo" /></div>
        {m.grimorio && <>
          <div className="field"><span className="label">Sfere</span>
            <div className="row wrap scroll-y" style={{ maxHeight: 120 }}>
              {(ctx.sfere ?? []).map((x) => (
                <button key={x.id} type="button" className="chip" aria-pressed={m.sfere.includes(x.id)}
                  onClick={() => set({ sfere: m.sfere.includes(x.id) ? m.sfere.filter((y) => y !== x.id) : [...m.sfere, x.id] })}>{x.nome}</button>
              ))}
            </div>
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-liv">Livello richiesto</label>
            <input className="input num" id="rq-dec-liv" inputMode="numeric" value={m.livello} onChange={(e) => set({ livello: e.target.value })} />
          </div>
        </>}
        <span className="hint">{m.grimorio
          ? "Dal grimorio (D447): traduci le parole del giocatore in sfere, meccanica e livello, cercando di accontentarlo. Costo e ricarica non scritti vengono dalle regole. Accettato, il personaggio lo conosce al grado I e occupa uno slot del grimorio."
          : "Le sfere, il livello e il costo restano quelli della proposta. Se il catalogo ha già un incantesimo con questo nome, vale quello."}</span>
      </div>
    );
  }
  if (tipo === "miracolo") {
    return (
      <div className="stack rq-dec-mod">
        <div className="field">
          <label className="label" htmlFor="rq-dec-nome">Nome del miracolo</label>
          <input className="input" id="rq-dec-nome" maxLength={120} value={m.nome} onChange={(e) => set({ nome: e.target.value })} />
        </div>
        <div className="field">
          <label className="label" htmlFor="rq-dec-desc">Descrizione</label>
          <textarea className="input" id="rq-dec-desc" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </div>
        <div className="rq-dec-grid">
          <div className="field">
            <label className="label" htmlFor="rq-dec-dio">Dio che lo concede</label>
            <select className="input" id="rq-dec-dio" value={m.dio_id ?? ""} onChange={(e) => set({ dio_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">Scegli…</option>
              {(ctx.dei ?? []).map((g) => <option key={g.id} value={g.id}>{g.nome}{g.dominio ? ` · ${g.dominio}` : ""}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-a" title="Ciò che il miracolo fa senza Fede">Potenza senza Fede (a)</label>
            <input className="input num" id="rq-dec-a" inputMode="decimal" value={m.potenza_a} onChange={(e) => set({ potenza_a: e.target.value })} />
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-b" title="Quanto aggiunge ogni punto di Fede">Per punto di Fede (b)</label>
            <input className="input num" id="rq-dec-b" inputMode="decimal" value={m.potenza_b} onChange={(e) => set({ potenza_b: e.target.value })} />
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-c" title="Quanto il grado moltiplica la potenza: (1 + c × (grado − 1)). 0 = il grado non conta. Vuoto = 1.">Per grado (c)</label>
            <input className="input num" id="rq-dec-c" inputMode="decimal" placeholder={regolaTesto("miracolo_potenza_grado")} value={m.potenza_c} onChange={(e) => set({ potenza_c: e.target.value })} />
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-dec-pg">Lo riceve</label>
            <select className="input" id="rq-dec-pg" value={m.pg_id ?? ""} onChange={(e) => set({ pg_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">Nessuno: solo il catalogo</option>
              {(ctx.personaggi ?? []).map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
            </select>
          </div>
        </div>
        <div className="field"><span className="label">Meccanica</span>
          <MechField value={m.mech} onChange={(mech) => set({ mech })} name={m.nome} kindHint="miracolo"
            onPotenza={(a, b) => set({ potenza_a: String(a).replace(".", ","), potenza_b: String(b).replace(".", ",") })} /></div>
        <span className="hint">Potenza = (1 + c × (grado − 1)) × (a + b × Fede). Un effetto la usa con la base «Potenza del miracolo». Il tipo di danno si sceglie fra fisico, magico, puro, le sfere, il dominio del dio e il suo ramo; vuoto = il dominio del dio.</span>
      </div>
    );
  }
  return (
    <div className="stack rq-dec-mod">
      <span className="small muted">La variante concede al personaggio un'abilità del catalogo, passiva, che vale usando questa abilità e ha ciò che la variante aggiunge. La base non cambia; l'abilità si può dare anche ad altri.</span>
      <div className="field">
        <label className="label" htmlFor="rq-dec-var-nome">Nome dell'abilità che concede</label>
        <input className="input" id="rq-dec-var-nome" maxLength={120} value={m.nome} placeholder="Vuoto: «‹Abilità›: variante di ‹personaggio›»" onChange={(e) => set({ nome: e.target.value })} />
      </div>
      {vocErr ? <p className="hint bad" role="alert">Vocabolario non disponibile: {vocErr}</p>
        : !voc ? <p className="small muted">Caricamento…</p>
          : !voc.vocab ? <p className="small muted">La meccanica strutturata non è disponibile in questa modalità.</p>
            : <MechEditor value={m.mech} onChange={(x: Mech | null) => x && set({ mech: x })} vocab={voc.vocab} kindHint="passiva" aggiunta />}
      {ctx.miracolo && (
        <div className="field">
          <label className="label" htmlFor="rq-dec-dio-nota" title="Solo una nota: non ha effetti sulle regole">Il rapporto con il dio (facoltativo)</label>
          <textarea className="input" id="rq-dec-dio-nota" rows={2} maxLength={2000} value={m.contesto_dio} onChange={(e) => set({ contesto_dio: e.target.value })} />
        </div>
      )}
    </div>
  );
}

/** D515 (blocco 3): il ramo proposto, da ritoccare prima di accettarlo. La fonte resta quella della proposta. */
function ModuloRamo({ m, set, voc }: { m: ContenutoRamo; set: (m: ContenutoRamo) => void; voc: VocabolarioRami | null }) {
  const tipo = voc?.tipi_fonte.find((x) => x.tipo === m.fonte.tipo);
  const k = m.concessione;
  const conc = (p: Partial<ContenutoRamo["concessione"]>) => set({ ...m, concessione: { ...k, ...p } });
  const intero = (v: string) => (v.trim() === "" ? null : Number(v));
  return (
    <div className="stack rq-dec-mod">
      <div className="rq-dec-grid">
        <div className="field"><label className="label" htmlFor="rq-ramo-madre">Skill madre</label>
          <select className="input" id="rq-ramo-madre" value={m.deriva_da_id} onChange={(e) => set({ ...m, deriva_da_id: Number(e.target.value) })}>
            {!voc?.skill.some((x) => x.deriva_da_id === m.deriva_da_id) && <option value={m.deriva_da_id}>abilità {m.deriva_da_id}</option>}
            {voc?.skill.map((x) => <option key={x.deriva_da_id} value={x.deriva_da_id} title={x.rami.length ? `Rami: ${x.rami.join(", ")}` : undefined}>{x.nome}</option>)}
          </select></div>
        <div className="field"><label className="label" htmlFor="rq-ramo-cat">Categoria</label>
          <select className="input" id="rq-ramo-cat" value={m.categoria_id ?? ""} onChange={(e) => set({ ...m, categoria_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">quella della madre</option>
            {voc?.categorie.map((x) => <option key={x.categoria_id} value={x.categoria_id}>{x.nome}</option>)}
          </select></div>
      </div>
      <div className="field"><label className="label" htmlFor="rq-ramo-nome">Nome del ramo</label>
        <input className="input" id="rq-ramo-nome" maxLength={120} value={m.nome} onChange={(e) => set({ ...m, nome: e.target.value })} /></div>
      <div className="field"><label className="label" htmlFor="rq-ramo-desc">Descrizione</label>
        <textarea className="input" id="rq-ramo-desc" rows={3} maxLength={4000} value={m.descrizione} placeholder="Vuota = il ramo nasce come abbozzo"
                  onChange={(e) => set({ ...m, descrizione: e.target.value })} /></div>
      <span className="small"><span className="muted">Fonte</span> {tipo?.nome ?? m.fonte.tipo} · {voc?.fonti.find((f) => f.tipo === m.fonte.tipo && f.id === m.fonte.id)?.nome ?? `id ${m.fonte.id}`}</span>
      <div className="rq-dec-grid">
        <div className="field"><label className="label" htmlFor="rq-ramo-vinc" title="Vincolata: vale finché si detiene la fonte. Altrimenti si consegna una volta e resta">Durata</label>
          <select className="input" id="rq-ramo-vinc" value={k.vincolata == null ? "" : k.vincolata ? "si" : "no"}
                  onChange={(e) => conc({ vincolata: e.target.value === "" ? null : e.target.value === "si" })}>
            <option value="">come propone il tipo di fonte{tipo ? ` (${tipo.vincolata_proposta ? "finché ha la fonte" : "una volta, e resta"})` : ""}</option>
            <option value="si">finché ha la fonte</option>
            <option value="no">una volta, e resta</option>
          </select></div>
        <div className="field"><label className="label" htmlFor="rq-ramo-grado">Grado di partenza</label>
          <input className="input num" id="rq-ramo-grado" inputMode="numeric" placeholder="I" value={k.grado ?? ""} onChange={(e) => conc({ grado: intero(e.target.value) })} /></div>
        {tipo && tipo.stati.length > 0 && (
          <div className="field"><label className="label" htmlFor="rq-ramo-stato">Quando vale</label>
            <select className="input" id="rq-ramo-stato" value={k.vale_se ?? ""} onChange={(e) => conc({ vale_se: (e.target.value || null) as ContenutoRamo["concessione"]["vale_se"] })}>
              <option value="">{tipo.stati[0].nome}</option>
              {tipo.stati.slice(1).map((x) => <option key={x.vale_se} value={x.vale_se}>{x.nome}</option>)}
            </select></div>
        )}
        <div className="field"><label className="label" htmlFor="rq-ramo-lim" title="Quante volte al massimo si consegna a un personaggio; vuoto = una">Consegne al massimo</label>
          <input className="input num" id="rq-ramo-lim" inputMode="numeric" value={k.limite_consegne ?? ""} onChange={(e) => conc({ limite_consegne: intero(e.target.value) })} /></div>
      </div>
      <span className="hint">Accettata, il ramo nasce nel catalogo (deriva dalla madre) e la fonte comincia a concederlo a chi la detiene e ha la madre.</span>
    </div>
  );
}
