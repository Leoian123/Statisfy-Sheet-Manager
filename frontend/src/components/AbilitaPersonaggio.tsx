/* Le abilità che un personaggio conosce dal catalogo (passo 7b): l'albero con i rami, grado, percentuale, cicli chiusi,
   varianti e specializzazioni. Ciò che si legge è l'abilità effettiva calcolata dal server (definizione più
   particolarità): qui non si calcola niente e non si salva nessuna copia.
   Righe compatte, dettaglio passando sopra; un clic apre la riga con le sue particolarità. L'elenco scorre dentro il suo
   pannello. Solo il Master dà un'abilità scegliendola dal catalogo, la toglie, corregge grado e percentuale, apre un
   ramo, aggiunge una variante o una specializzazione: le regole (una skill non ha varianti, la specializzazione nasce al
   grado X, il ramo sta sotto la sua skill) le applica il server.
   D112: una specializzazione non ha effetti suoi. Chiudendo un ciclo il Master sceglie un'abilità del catalogo, passiva
   o attiva, oppure la crea lì, e la specializzazione la concede: l'abilità compare fra quelle del personaggio con il
   suo nome e, sotto, da dove viene («dalla specializzazione di Dardo Arcano, ciclo 1»). Si perde togliendo la
   specializzazione. Quando un'abilità passiva vale lo dice la sua condizione d'uso, non chi la concede.
   D62: chiuso un ciclo l'istanza resta al grado X. «Torna ai fondamentali» fa nascere una nuova istanza della stessa
   abilità, al grado I: lo sceglie il giocatore per il suo PG (o il Master), senza approvazione. Più istanze della
   stessa abilità sono righe distinte («Spada (2ª)»), ognuna con il suo storico e la sua specializzazione.
   D81: un'abilità che una fonte concede in modo vincolato mostra il livello concesso e, a parte, il progresso
   personale. Il livello concesso non si corregge da qui: il Master alza l'istanza personale («Progresso personale»),
   che nasce al primo uso o quando lui la apre.
   D88, D89: il Master dà un avanzamento in punti («+%»): il server lo scrive sull'istanza personale con il cambio fra
   il grado a cui il personaggio agisce e il suo (di più in un prestito, di meno in un blocco). Finché vale un
   prestito o un blocco la riga mostra il grado a cui agisce e non la barra personale. Varianti e specializzazioni
   nascono solo sull'istanza personale. Gli insight applicati stanno in cima: il giocatore può preferire riapprendere
   l'abilità da zero, il Master li annulla. */
import type { TipoPortatore } from "../lib/portatori";
import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { errorText } from "../api/client";
import { abilitaApi, type AbilitaDef, type CatalogoAbilita, type TipoAbilita } from "../api/abilita";
import type { Mech, MechVocabulary } from "../api/mech";
import { insightApi, pgAbilitaApi, type AbilitaConosciuta, type BacklashUso, type Conosciute, type Insight, type Particolarita, type Specializza, type UsoAbilita } from "../api/pgAbilita";
import { FILTRO_VUOTO, tipoBreve, TIPO_CHIP, corpoNuova, dettaglio, filtra, moduloDaChiusura, problema, sotto, type Filtro, type Modulo } from "../lib/abilita";
import {
  aggiungeQualcosa, aggiuntaComeMech, alGradoX, dettaglioConosciuta, discendenti, eConcessa, eDaSpecializzazione, gradoNodo, haSpecializzazioni, haVarianti,
  idPerChiudere, lettureGrado, quantiPercorsi,
  maturaProgresso, nomeIstanza, progresso, proposte, provenienza, ramiApribili, rigaGrado, rigaParticolarita, romano, soloAggiunta, sottoRiga, testoAgito,
  sceltaInsight, testoAvanzamento, testoConcesso, testoInsight, testoParticolarita, testoPotenza, avvisoFede, testoQuandoVale, testoSepara,
} from "../lib/pgAbilita";
import { erroreBozze, righeDa, testoModificatori, type BozzaModificatore } from "../lib/modificatori";
import { erroreDati, erroreSuStatus } from "../lib/datiComportamento";
import { ScegliAbilitaConcessa } from "./AbilitaPassiva";
import { ProponiAbilita, type Proposta } from "./ProponiAbilita";
import { testoOraVera } from "../lib/calendario";
import { useBusy } from "../lib/useCharacter";
import { MechEditor } from "./mech/MechEditor";
import { loadVocab } from "./mech/MechField";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import "../styles/abilita.css";
import "../styles/pg-abilita.css";
import { chiediTesto, conferma } from "../lib/conferma";
import { n as num } from "../lib/format";

interface Props {
  tipo: TipoPortatore;
  id: number;
  nome: string;
  lista: AbilitaConosciuta[];
  master: boolean;
  onChange: (lista: AbilitaConosciuta[]) => void;
  /** altezza massima dell'elenco (CSS); l'elenco scorre al suo interno */
  max?: string;
  /** chi guarda è il proprietario del PG (non il Master): può proporre un'evoluzione o una variante al Master */
  proprietario?: boolean;
  /** una specializzazione è nata o sparita: l'abilità che concede può cambiare statistiche, derivate e massimi,
   *  quindi chi mostra la scheda la rilegge (passo 8, D112) */
  onNumeri?: () => void;
  /** gli insight applicati del PG (D88), dalla scheda; dopo un'azione su uno di loro la scheda si rilegge (`onNumeri`) */
  insight?: Insight[];
}
type Scrivi = { a: AbilitaConosciuta; part?: Particolarita };

export function AbilitaPersonaggio({ tipo, id, nome, lista, master, onChange, max, proprietario, onNumeri, insight }: Props) {
  const toast = useToast();
  const { busy, error, setError, run } = useBusy();
  const [aperta, setAperta] = useState<number | null>(null);
  const [edit, setEdit] = useState<number | null>(null);
  const [gr, setGr] = useState({ grado: "1", pct: "0", cicli: "0" });
  const [punti, setPunti] = useState("");
  const [cat, setCat] = useState<CatalogoAbilita | null>(null);
  /** il pannello «dai un'abilità»: aperto dal catalogo intero, oppure sui rami di un nodo */
  const [dai, setDai] = useState<{ ramoDi: AbilitaConosciuta | null } | null>(null);
  const [scrivi, setScrivi] = useState<Scrivi | null>(null);
  /** D112: la chiusura di un ciclo: si sceglie o si crea l'abilità che la specializzazione concede */
  const [chiudi, setChiudi] = useState<AbilitaConosciuta | null>(null);
  const [proponi, setProponi] = useState<{ a: AbilitaConosciuta; quale: Proposta } | null>(null);

  const fai = async (fn: () => Promise<Conosciute>) => {
    const r = await run(fn);
    if (r) onChange(r.abilita);
    return r;
  };
  async function catalogo(): Promise<CatalogoAbilita | null> {
    if (cat) return cat;
    const r = await run(() => abilitaApi.catalogo());
    if (r) setCat(r);
    return r ?? null;
  }
  async function apriDai(ramoDi: AbilitaConosciuta | null) {
    setError(null);
    if (await catalogo()) setDai({ ramoDi });
  }
  async function apriChiudi(a: AbilitaConosciuta) {
    setError(null);
    if (await catalogo()) setChiudi(a);
  }
  function modifica(a: AbilitaConosciuta) {
    setEdit(edit === a.id ? null : a.id);
    setGr({ grado: String(a.grado), pct: String(a.pct), cicli: String(a.cicli_chiusi) });
  }
  /** D81: apre l'istanza personale di un'abilità concessa (nasce allo 0% se non è mai stata usata) e ne mostra
   *  grado e percentuale da correggere. Il livello concesso resta quello della fonte. */
  async function progressoPersonale(a: AbilitaConosciuta) {
    const r = await fai(() => pgAbilitaApi.personale(a.id));
    const sua = r?.abilita.find((x) => x.id === r.id);
    if (!sua) return;
    setAperta(sua.id);
    setEdit(sua.id);
    setGr({ grado: String(sua.grado), pct: String(sua.pct), cicli: String(sua.cicli_chiusi) });
  }
  async function salva(a: AbilitaConosciuta) {
    const grado = Math.floor(Number(gr.grado)), pct = Number(gr.pct.replace(",", ".")), cicli = Math.floor(Number(gr.cicli));
    if (!(grado >= 1) || !(pct >= 0 && pct <= 100) || !(cicli >= 0)) { setError("Grado da 1 in su, percentuale da 0 a 100, cicli da 0 in su."); return; }
    const r = await fai(() => pgAbilitaApi.imposta(a.id, { grado, pct, cicli_chiusi: cicli }));
    if (!r) return;
    setEdit(null);
    if (r.richiesta_id) toast("CICLO DA CHIUDERE", [`«${a.nome}» è al grado ${romano(a.x)}: fra le richieste c'è la specializzazione da definire.`], { gold: true });
  }
  /** D89: dà un avanzamento in punti percentuali. Il cambio (prestito, blocco, rami) lo applica il server. */
  async function avanza(a: AbilitaConosciuta) {
    const p = Number(punti.replace(",", "."));
    if (!(p > 0)) { setError("L'avanzamento è un numero di punti percentuali sopra 0."); return; }
    const r = await fai(() => pgAbilitaApi.avanza(a.id, p));
    if (!r?.avanzamento) return;
    setPunti("");
    if (r.id != null && r.id !== a.id) setAperta(r.id);
    toast("AVANZAMENTO", [...testoAvanzamento(a.nome, r.avanzamento),
      ...(r.richiesta_id ? [`È al grado ${romano(a.x)}: fra le richieste c'è la specializzazione da definire.`] : [])], { gold: r.avanzamento.avvisi.length > 0 });
  }
  /** D88: al posto dell'insight, riapprendere l'abilità da zero (il giocatore per il suo PG, o il Master). */
  async function riapprendiInvece(i: Insight) {
    if (!await conferma(`Riapprendere «${i.abilita}» da zero al posto dell'insight?\nL'insight si toglie (l'abilità torna al grado ${romano(i.grado_prima)}) `
      + "e nasce una nuova istanza al grado I, accanto a quella che hai.")) return;
    if (await run(() => insightApi.riapprendi(id, i.id))) onNumeri?.();
  }
  /** D103: al posto della salita, tenere separate le due istanze (il giocatore per il suo PG, o il Master). */
  async function separaInvece(i: Insight) {
    if (!await conferma(testoSepara(i))) return;
    if (await run(() => insightApi.separa(id, i.id))) onNumeri?.();
  }
  /** D88: quanto vale l'insight, in punti maturati al grado ricevuto: lo cambia il Master. */
  async function cambiaPunti(i: Insight) {
    const v = await chiediTesto(`Quanti punti vale l'insight su «${i.abilita}»? Sono maturati al grado ${romano(i.grado_concesso)}; l'abilità torna com'era prima e avanza di nuovo.`, String(i.punti).replace(".", ","));
    if (v == null) return;
    const punti = Number(v.trim().replace(",", "."));
    if (!v.trim() || !(punti > 0)) { setError("I punti dell'insight sono un numero sopra 0; per toglierlo, annullalo."); return; }
    if (await run(() => insightApi.modifica(i.id, punti))) onNumeri?.();
  }
  async function annullaInsight(i: Insight) {
    if (!await conferma(`Annullare l'insight su «${i.abilita}»? L'abilità torna al grado ${romano(i.grado_prima)}, com'era.`)) return;
    if (await run(() => insightApi.annulla(i.id))) onNumeri?.();
  }
  async function togli(a: AbilitaConosciuta) {
    const rami = discendenti(lista, a.id);
    const cosa = rami ? `Togliere «${a.nome}» a ${nome}, con ${rami === 1 ? "il suo ramo" : `i suoi ${rami} rami`}?` : `Togliere «${a.nome}» a ${nome}?`;
    if (!await conferma(`${cosa}\nSi perdono grado, cicli, varianti e specializzazioni. La definizione resta nel catalogo.`)) return;
    if (await fai(() => pgAbilitaApi.rimuovi(a.id, rami > 0))) { setAperta(null); setEdit(null); onNumeri?.(); }
  }
  /** D62: una nuova istanza della stessa abilità, al grado I. Il Master per chiunque, il giocatore per il suo PG. */
  async function riapprendi(a: AbilitaConosciuta) {
    if (!await conferma(`Tornare ai fondamentali di «${a.nome}»?\nNasce una nuova istanza al grado I, accanto a questa, che resta com'è (grado ${romano(a.grado)}). `
      + "Ramo e specializzazione nasceranno alla chiusura della nuova, dal suo storico d'uso. Nessun limite e nessuna penalità.")) return;
    if (master) {
      const r = await fai(() => pgAbilitaApi.riapprendi(a.id));
      if (r?.id != null) setAperta(r.id);
    } else {
      const r = await run(() => pgAbilitaApi.riapprendiPg(id, a.id));
      if (r) { onChange(r.character.abilita); setAperta(r.istanza_id); }
    }
  }
  const TITOLO_RIAPPRENDI = "Torna ai fondamentali: nasce una nuova istanza di questa abilità, al grado I. Questa resta com'è. La nuova non dà nulla finché non arriva al grado X: lì si fonde con il nodo padroneggiato (X + X = XX).";
  async function togliParticolarita(p: Particolarita) {
    if (!await conferma(p.tipo === "specializzazione"
      ? `Togliere questa specializzazione?\n${nome} perde l'abilità che concede. Grado e cicli chiusi restano come sono; l'abilità resta nel catalogo.`
      : "Togliere questa variante? Grado e cicli chiusi restano come sono.")) return;
    if (await fai(() => pgAbilitaApi.rimuoviParticolarita(p.id)) && p.tipo === "specializzazione") onNumeri?.();
  }

  return (
    <div className="stack pa" role="group" aria-label={`Abilità di ${nome}`}>
      <div className="row">
        <span className="small muted">{lista.length
          ? `${lista.length} dal catalogo · passa sopra a una riga per il dettaglio, clicca per aprirla`
          : "Non conosce ancora nessuna abilità del catalogo."}</span>
        <span className="spacer" />
        {master && !dai && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apriDai(null)}>+ Dai un'abilità</button>}
      </div>
      {(insight ?? []).length > 0 && (
        <ul className="pa-part" aria-label="Insight ricevuti">
          {(insight ?? []).map((i) => (
            <li key={i.id} title={`${testoInsight(i)}\nUn insight è un avanzamento dato dal programma quando si riceve di nuovo un'abilità che si ha già: resta anche se la fonte si perde.`}>
              <span className="chip gold pa-chip">insight</span>
              <span className="small pa-part-t">{testoInsight(i)}</span>
              {(master || proprietario) && tipo === "pg" && sceltaInsight(i) === "separa" && <button type="button" className="btn ghost tv-mini" disabled={busy || !i.modificabile}
                title={i.modificabile ? `Al posto della salita: tieni la tua istanza com'era (grado ${romano(i.grado_prima)}) e ricevi quella consegnata come istanza a sé, al grado ${romano(i.grado_concesso)}, 0%. Nessun insight` : "L'abilità è cambiata dopo la salita: non si può più separare"}
                onClick={() => separaInvece(i)}>Tieni separate</button>}
              {(master || proprietario) && tipo === "pg" && sceltaInsight(i) === "riapprendi" && <button type="button" className="btn ghost tv-mini" disabled={busy || !i.modificabile}
                title={i.modificabile ? "Al posto dell'insight: riapprendi l'abilità da zero, come nuova istanza al grado I" : "L'abilità è cambiata dopo l'insight: non si può più convertire"}
                onClick={() => riapprendiInvece(i)}>Riapprendi invece</button>}
              {master && <button type="button" className="btn ghost tv-mini" disabled={busy || !i.modificabile}
                title={i.modificabile ? `Vale ${num(i.punti)} punti al grado ${romano(i.grado_concesso)}: cambia quanto vale` : "L'abilità è cambiata dopo l'insight: correggi a mano grado e percentuale"}
                onClick={() => cambiaPunti(i)}>Punti</button>}
              {master && <button type="button" className="btn ghost tv-mini" disabled={busy || !i.modificabile}
                title={i.modificabile ? (i.istanza_nata ? "Toglie l'insight: il nuovo percorso resta aperto, dal grado I" : i.verso === "percorso"
                  ? "Annulla la salita: l'abilità torna al grado che aveva prima di riceverla" : "Toglie l'insight: l'abilità torna com'era") : "L'abilità è cambiata dopo l'insight: correggi a mano grado e percentuale"}
                onClick={() => annullaInsight(i)}>Annulla</button>}
            </li>
          ))}
        </ul>
      )}
      {lista.length > 0 && (
        <ul className="pa-righe scroll-y" style={max ? { "--scroll-max": max } as React.CSSProperties : undefined}>
          {lista.map((a) => {
            const on = aperta === a.id;
            return (
              <li key={a.id} className={`pa-nodo${on ? " on" : ""}`} style={{ "--pa-liv": Math.min(a.profondita, 6) } as React.CSSProperties}>
                <button type="button" className="pa-riga" aria-expanded={on} title={dettaglioConosciuta(a, lista)}
                  onClick={() => { setAperta(on ? null : a.id); setEdit(null); setError(null); setPunti(""); }}>
                  {a.profondita > 0 && <span className="pa-ramo" aria-label="ramo">└</span>}
                  <span className={`pa-nome${a.archiviata ? " archiviata" : ""}`}>{nomeIstanza(a)}</span>
                  <span className="pa-sotto small muted">{sottoRiga(a, lista)}</span>
                  {a.varianti.length > 0 && <span className="chip violet pa-chip" title={a.varianti.map((p) => rigaParticolarita(p, lista)).join("\n")}>{a.varianti.length} var.</span>}
                  {a.specializzazioni.length > 0 && <span className="chip gold pa-chip" title={a.specializzazioni.map((p) => rigaParticolarita(p, lista)).join("\n")}>{a.specializzazioni.length} spec.</span>}
                  {alGradoX(a) && !a.ciclo_chiuso && haSpecializzazioni(a) && <span className="chip warn pa-chip" title="È al grado X: il ciclo si può chiudere. Il Master sceglie o crea l'abilità che la specializzazione concede, dalla richiesta nata da sola.">X</span>}
                  {a.ciclo_chiuso && <span className="chip good pa-chip" title="Ciclo chiuso: resta al grado X, padroneggiata per sempre. Per un nuovo ciclo: «Torna ai fondamentali».">X ✓</span>}
                  {quantiPercorsi(a) > 1 && <span className="chip gold pa-chip" title={`Nodo padroneggiato: ${quantiPercorsi(a)} percorsi al grado ${romano(a.x)} fusi in uno. Ha le specializzazioni di tutti, e ha come rami quelli nati da ognuno.`}>{quantiPercorsi(a)} percorsi</span>}
                  {a.istanze > 1 && <span className="chip muted pa-chip" title={`${a.istanze} istanze di «${a.nome}»: all'uso vale grado ${a.grado_abilita}`}>= {a.grado_abilita}</span>}
                  {a.provvisoria && <span className="chip muted pa-chip" title="Progresso personale su un'abilità concessa, nato dal prestito. Con un qualsiasi progresso dato dal Master resta al personaggio quando la concessione finisce; al grado I e allo 0% se ne va con lei.">personale</span>}
                  {a.blocco?.attivo && <span className="chip bad pa-chip" title={testoAgito(a)}>limitata a {romano(a.blocco.grado)}</span>}
                  {a.progresso_rami != null && <span className="chip warn pa-chip" title={testoAgito(a)}>{a.progresso_rami <= 0 ? "ferma" : "rallentata"}</span>}
                  {eDaSpecializzazione(a) && <span className="chip gold pa-chip"
                    title={`Concessa ${provenienza(a, lista)}: la ha finché ha quella specializzazione`}>spec.</span>}
                  {a.concessa_da && !eDaSpecializzazione(a) && <span className={`chip ${a.concessa_da.vincolata ? "gold" : "muted"} pa-chip`}
                    title={a.concessa_da.vincolata ? `Concessa da «${a.concessa_da.fonte}», vincolata: la ha solo finché ha «${a.concessa_da.fonte}»`
                      : `Ricevuta da «${a.concessa_da.fonte}»: è sua, e resta anche se perde «${a.concessa_da.fonte}»`}>da {a.concessa_da.fonte}</span>}
                  {a.puo_evolvere && <span className="chip good pa-chip" title="Ha chiuso un ciclo senza ancora il suo ramo: si può proporre l'evoluzione">evolve</span>}
                  <span className={`chip ${TIPO_CHIP[a.tipo]} pa-chip pa-tipo`}>{tipoBreve(a.tipo)}</span>
                  <span className="pa-grado num xs" title={a.barra_nascosta ? testoAgito(a) : undefined}>{rigaGrado(a)}</span>
                </button>
                {on && (
                  <div className="pa-dett anim-in">
                    {a.descrizione && <p className="small">{a.descrizione}</p>}
                    {testoConcesso(a)
                      ? <p className="small muted" title="Il livello concesso è della fonte: vale finché la concessione vale. Il progresso personale è del personaggio: lo alza il Master, e con un qualsiasi progresso gli resta.">{testoConcesso(a)}. All'uso vale grado {romano(a.grado_abilita)}.</p>
                      : a.barra_nascosta && !master
                        ? <p className="small muted">Agisce al grado {romano(a.grado_abilita)}. {testoAgito(a)}.</p>
                        : <p className="small muted">{progresso(a)} · il ciclo si chiude al grado {romano(a.x)}.{lettureGrado(a) ? ` ${lettureGrado(a)}.` : ""}
                          {a.barra_nascosta ? " Il giocatore vede solo il grado a cui agisce." : ""}</p>}
                    {eDaSpecializzazione(a) && <p className="small muted">Concessa {provenienza(a, lista)}: resta al personaggio finché ha quella specializzazione.</p>}
                    <p className="small"><span className="label">Meccanica</span> {a.mech ? a.mech_testo || "definita" : <span className="muted">non ancora definita</span>}</p>
                    {a.costo_pagato != null && (
                      <p className="small" title="D418: il costo in Mana che paga lanciandolo, sul suo grado (D395)">
                        <span className="label">Paga</span> {a.costo_pagato} MP
                        {a.livello_costo != null && a.livello_lancio != null && a.livello_costo < a.livello_lancio
                          ? <span className="xs muted"> (come al livello {a.livello_costo}, non al {a.livello_lancio})</span> : null}
                      </p>
                    )}
                    {(a.modificatori ?? []).length > 0 && <p className="small"><span className="label">Ai numeri</span> {testoModificatori(a.modificatori)}</p>}
                    {testoQuandoVale(a) && <p className="small" title="La condizione d'uso è dell'abilità: è la stessa per chiunque la possieda, qualunque fonte la conceda. Si cambia in Mondo → Abilità"><span className="label">Quando vale</span> {testoQuandoVale(a)}.</p>}
                    {a.tipo === "miracolo" && (
                      <p className="small" title="Potenza = (1 + c × (grado − 1)) × (a + b × Fede). La Fede è quella di questo personaggio; il grado è quello del miracolo (con più istanze, la somma di quelle padroneggiate). Nessun requisito.">
                        <span className="label">Potenza</span> {a.potenza ? testoPotenza(a) : <span className="muted">non ancora definita nel catalogo</span>}</p>
                    )}
                    {a.tipo === "miracolo" && avvisoFede(a) && <p className="small muted">{avvisoFede(a)}</p>}
                    {[...a.varianti, ...a.specializzazioni].length > 0 && (
                      <ul className="pa-part">
                        {[...a.varianti, ...a.specializzazioni].map((p) => (
                          <li key={p.id} title={rigaParticolarita(p, lista)}>
                            <span className={`chip ${p.tipo === "variante" ? "violet" : "gold"} pa-chip`}>{p.tipo === "variante" ? "variante" : `spec. ciclo ${p.ciclo_nodo ?? p.ciclo}`}</span>
                            <span className="small pa-part-t">{testoParticolarita(p, lista) || "—"}</span>
                            {master && <>
                              {p.tipo === "variante" && <button type="button" className="btn icon ghost" disabled={busy} aria-label="Modifica la variante" title="Modifica ciò che aggiunge"
                                onClick={() => setScrivi({ a, part: p })}>✎</button>}
                              <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli la ${p.tipo}`}
                                title={p.tipo === "specializzazione" ? "Toglie la specializzazione e l'abilità che concede. Ciò che l'abilità fa si cambia in Mondo → Abilità" : undefined}
                                onClick={() => togliParticolarita(p)}>✕</button>
                            </>}
                          </li>
                        ))}
                      </ul>
                    )}
                    {master ? <UsiIstanza a={a} /> : proprietario && tipo === "pg" && <UsiIstanza a={a} pg={id} />}
                    {master && (
                      <div className="row pa-azioni">
                        {!eConcessa(a)
                          ? <button type="button" className="btn ghost tv-mini" disabled={busy} aria-expanded={edit === a.id} onClick={() => modifica(a)}>Grado e %</button>
                          : maturaProgresso(a) && <button type="button" className="btn ghost tv-mini" disabled={busy}
                              title="Il livello concesso è della fonte e si cambia nella concessione. Qui alzi il progresso del personaggio, sulla sua istanza personale: se non c'è ancora nasce adesso, allo 0%."
                              onClick={() => progressoPersonale(a)}>Progresso personale</button>}
                        {a.tipo === "skill" && <button type="button" className="btn ghost tv-mini" disabled={busy}
                          title="Apre un ramo: una skill del catalogo che deriva da questa" onClick={() => apriDai(a)}>Apri un ramo</button>}
                        {haVarianti(a) && !eConcessa(a) && <button type="button" className="btn ghost tv-mini" disabled={busy}
                          title="Aggiunge qualcosa a come questo personaggio usa l'abilità" onClick={() => setScrivi({ a })}>+ Variante</button>}
                        {haSpecializzazioni(a) && !eConcessa(a) && <button type="button" className="btn ghost tv-mini" disabled={busy || !alGradoX(a) || a.ciclo_chiuso}
                          title={a.ciclo_chiuso ? "Questa istanza ha già chiuso il suo ciclo e ha la sua specializzazione. Per un nuovo ciclo: «Torna ai fondamentali»."
                            : alGradoX(a) ? "Chiude il ciclo: scegli un'abilità del catalogo, passiva o attiva, oppure creane una nuova, e la specializzazione la concede. L'abilità del ciclo resta al grado X, padroneggiata."
                            : `Nasce solo alla chiusura del ciclo: serve il grado ${romano(a.x)}`}
                          onClick={() => apriChiudi(a)}>+ Specializzazione</button>}
                        {haSpecializzazioni(a) && !a.concessa_da?.vincolata && <button type="button" className="btn ghost tv-mini" disabled={busy}
                          title={TITOLO_RIAPPRENDI} onClick={() => riapprendi(a)}>Torna ai fondamentali</button>}
                        <span className="spacer" />
                        {eDaSpecializzazione(a)
                          ? <span className="xs muted" title="Un'abilità concessa da una specializzazione si perde togliendo la specializzazione, dal nodo di cui ha chiuso il ciclo">{provenienza(a, lista)}</span>
                          : a.concessione_id != null && a.concessa_da
                          ? <span className="xs muted" title="Un'abilità vincolata a un titolo, un talento, una classe, una razza o uno status si perde togliendo ciò che la concede, dalla sua sezione della scheda">da «{a.concessa_da.fonte}»</span>
                          : <button type="button" className="btn ghost tv-mini pa-togli" disabled={busy} onClick={() => togli(a)}>Togli</button>}
                      </div>
                    )}
                    {proprietario && !master && (haSpecializzazioni(a)) && (
                      <div className="row pa-azioni">
                        {tipo === "pg" && !a.concessa_da?.vincolata && <button type="button" className="btn ghost tv-mini" disabled={busy}
                          title={TITOLO_RIAPPRENDI} onClick={() => riapprendi(a)}>Torna ai fondamentali</button>}
                        {a.tipo === "skill" && <button type="button" className="btn ghost tv-mini" disabled={!a.puo_evolvere}
                          title={a.puo_evolvere ? "Proponi al Master la skill successiva: un ramo di questa" : `Si propone alla chiusura di un ciclo (grado ${romano(a.x)}), un ramo per ciclo`}
                          onClick={() => setProponi({ a, quale: "evoluzione" })}>Proponi l'evoluzione</button>}
                        {a.tipo === "incantesimo" && <button type="button" className="btn ghost tv-mini"
                          title="Proponi al Master ciò che l'uso ti ha fatto scoprire" onClick={() => setProponi({ a, quale: "variante" })}>Proponi una variante</button>}
                        {a.chiudi_id != null && <button type="button" className="btn ghost tv-mini"
                          title="Al grado X: descrivi la tua concessione unica o passiva, il Master la contestualizza (D448)"
                          onClick={() => setProponi({ a, quale: "specializzazione" })}>Proponi la tua specializzazione</button>}
                      </div>
                    )}
                    {master && maturaProgresso(a) && (
                      <div className="row pa-azioni">
                        <label className="label" htmlFor={`pa-av${a.id}`} title="Dà un avanzamento in punti percentuali. Il programma lo scrive sull'istanza personale: vale di più se il personaggio agisce sopra il suo grado (un prestito), di meno se è limitato sotto (un blocco). «Grado e %» resta la correzione a mano.">Avanzamento +%</label>
                        <input className="input num" style={{ width: 84, flex: "0 1 84px" }} id={`pa-av${a.id}`} type="number" min={0} step="any" inputMode="decimal" value={punti} placeholder="5"
                          onChange={(e) => setPunti(e.target.value)} />
                        <button type="button" className="btn ghost tv-mini" disabled={busy || !(Number(punti.replace(",", ".")) > 0)} onClick={() => avanza(a)}>Dai</button>
                      </div>
                    )}
                    {master && edit === a.id && (
                      <div className="pa-form anim-in">
                        <div className="field"><label className="label" htmlFor={`pa-g${a.id}`}>Grado (1–{a.x})</label>
                          <input className="input num" id={`pa-g${a.id}`} type="number" min={1} max={a.x} inputMode="numeric" value={gr.grado}
                            onChange={(e) => setGr({ ...gr, grado: e.target.value })} /></div>
                        <div className="field"><label className="label" htmlFor={`pa-p${a.id}`}>%</label>
                          <input className="input num" id={`pa-p${a.id}`} type="number" min={0} max={100} step="any" inputMode="decimal" value={gr.pct}
                            onChange={(e) => setGr({ ...gr, pct: e.target.value })} /></div>
                        <div className="field"><label className="label" htmlFor={`pa-c${a.id}`} title="Quanti cicli ha già chiuso. Cresce da solo con ogni specializzazione.">Cicli chiusi</label>
                          <input className="input num" id={`pa-c${a.id}`} type="number" min={0} inputMode="numeric" value={gr.cicli}
                            onChange={(e) => setGr({ ...gr, cicli: e.target.value })} /></div>
                        <div className="row">
                          <button type="button" className="btn primary" disabled={busy} onClick={() => salva(a)}>Salva</button>
                          <button type="button" className="btn ghost" onClick={() => setEdit(null)}>Annulla</button>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {!scrivi && !chiudi && <InlineError message={error} />}
      {proponi && <ProponiAbilita key={`${proponi.a.id}-${proponi.quale}`} a={proponi.a} nome={nome} quale={proponi.quale} chiudi={() => setProponi(null)} />}
      {master && dai && cat && (
        <Dai cat={cat} lista={lista} ramoDi={dai.ramoDi} nome={nome} busy={busy} chiudi={() => setDai(null)}
          onDai={async (def, grado, pct) => {
            const r = await fai(() => pgAbilitaApi.dai(tipo, id, { abilita_id: def.id, grado, pct }));
            if (!r) return;
            setDai(null);
            if (r.id != null) setAperta(r.id);
            toast("ABILITÀ", [`${nome} ora conosce «${def.nome}».`, ...(r.avvisi ?? []),
              ...(r.richiesta_id ? ["È al grado X: fra le richieste c'è la specializzazione da definire."] : [])], { gold: !!r.avvisi?.length });
          }} />
      )}
      {master && scrivi && (
        <ScriviParticolarita s={scrivi} nome={nome} busy={busy} errore={error} chiudi={() => { setScrivi(null); setError(null); }}
          onSalva={async (mech, dio) => {
            const corpo = { mech: soloAggiunta(mech), ...(scrivi.a.tipo === "miracolo" ? { contesto_dio: dio.trim() || null } : {}) };
            const r = await fai(() => scrivi.part ? pgAbilitaApi.modificaParticolarita(scrivi.part.id, corpo) : pgAbilitaApi.variante(scrivi.a.id, corpo));
            if (r) setScrivi(null);
          }} />
      )}
      {master && chiudi && cat && (
        <ChiudiCiclo a={chiudi} cat={cat} nome={nome} busy={busy} errore={error} chiudi={() => { setChiudi(null); setError(null); }}
          onSalva={async (corpo, concessa) => {
            // D100: la specializzazione nasce sul percorso che chiude il suo ciclo
            const r = await fai(() => pgAbilitaApi.specializza(idPerChiudere(chiudi), corpo));
            if (!r) return;
            if (corpo.nuova) setCat(null);  // il catalogo ha un'abilità in più: alla prossima apertura si rilegge
            onNumeri?.();
            toast("CICLO CHIUSO", [`«${chiudi.nome}» di ${nome} ha la specializzazione del ciclo, che concede «${concessa}», e resta al grado ${romano(gradoNodo(chiudi))}, padroneggiata.`,
              "Per un nuovo ciclo: «Torna ai fondamentali»."], { gold: true });
            setChiudi(null);
          }} />
      )}
    </div>
  );
}

/* ---------- Un PNG: le sue abilità non arrivano con la scheda, si leggono quando si apre ---------- */
/** Lo storico d'uso di un'istanza: gli ultimi usi, con il paradigma scelto. Un uso overcast si può correggere:
    l'overcast si calcola al lancio e il Master lo toglie o lo rimette dopo (D30). Si carica a richiesta.
    `pg` = lo legge il giocatore, per il suo PG: ciò che il server gli manda, senza correggere nulla. */
function UsiIstanza({ a, pg }: { a: AbilitaConosciuta; pg?: number }) {
  const [usi, setUsi] = useState<UsoAbilita[] | null>(null);
  const [aperto, setAperto] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!a.usi) return null;
  const carica = () => (pg != null ? pgAbilitaApi.usiPg(pg, a.id) : pgAbilitaApi.usi(a.id)).then((r) => { setUsi(r.usi as UsoAbilita[]); setErrore(null); }).catch((e) => setErrore(errorText(e)));
  async function correggi(u: UsoAbilita, backlash = false) {
    setBusy(true);
    try {
      const r = await (backlash ? pgAbilitaApi.backlashAvvenuto(u.id, !u.backlash?.avvenuto) : pgAbilitaApi.overcast(u.id, !u.overcast));
      setUsi((xs) => (xs ?? []).map((x) => (x.id === u.id ? r.uso : x)));
      setErrore(null);
    } catch (e) { setErrore(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <div className="pa-usi">
      <button type="button" className="btn ghost tv-mini" aria-expanded={aperto}
        onClick={() => { setAperto(!aperto); if (!aperto && !usi) carica(); }}>Usata {a.usi} {a.usi === 1 ? "volta" : "volte"}</button>
      {aperto && usi && (
        <ul className="pa-usi-l scroll-y">
          {usi.map((u) => (
            <li key={u.id} title={[u.esito, `Grado usato ${u.grado}${u.livello_lancio != null ? ` · livello di lancio ${u.livello_lancio}` : ""}`,
              pg == null && u.overcast_calcolato !== u.overcast ? `Il programma aveva calcolato: ${u.overcast_calcolato ? "overcast" : "nessun overcast"}` : ""].filter(Boolean).join("\n")}>
              <span className="xs muted">{testoOraVera(u.at)}{u.scontro_id != null ? ` · round ${u.turno ?? "?"}` : ""}</span>
              <span className="small pa-usi-n"><span className="muted">con</span> {u.nodi.map((n) => n.nome).join(" + ") || "nessun nodo"} <span className="muted">· usata al grado {u.grado}</span></span>
              {pg != null ? u.overcast && <span className="chip warn pa-chip" title="Lanciato oltre il tuo grado">overcast</span> : (u.overcast || u.overcast_calcolato) && (
                <button type="button" className={`chip ${u.overcast ? "warn" : "muted"} pa-chip`} disabled={busy} onClick={() => correggi(u)}
                  title={u.overcast ? "Overcast calcolato al lancio. Tocca per toglierlo." : "Overcast tolto dal Master. Tocca per rimetterlo."}>
                  {u.overcast ? "overcast" : "overcast tolto"}</button>
              )}
              {u.esito && pg != null && <span className="small pa-usi-n pa-usi-esito">{u.esito}</span>}
              {u.backlash && pg == null && <BacklashChip b={u.backlash} busy={busy} onToggle={() => correggi(u, true)} />}
            </li>
          ))}
        </ul>
      )}
      <InlineError message={errore} />
    </div>
  );
}

/** Il backlash di un uso (D391): probabilità, gravità, fascia e d100 nel tooltip; il Master tocca per dire se è
    avvenuto (corregge il registro: lo status della fascia lo mette o lo toglie lui, dalla scheda). */
function BacklashChip({ b, busy, onToggle }: { b: BacklashUso; busy: boolean; onToggle: () => void }) {
  const stato = b.avvenuto == null ? "da decidere" : b.avvenuto ? "avvenuto" : "non avvenuto";
  const tip = [`Backlash: ${b.probabilita}% · gravità ${b.gravita}${b.fascia_nome ? ` · ${b.fascia_nome}` : ""}`,
    ...b.fattori.map((f) => `${f.v >= 0 ? "+" : "−"}${Math.abs(f.v)} ${f.label}`),
    b.tiro != null ? `d100: ${b.tiro}` : "Uso registrato a mano: nessun tiro",
    b.calcolato != null && b.calcolato !== b.avvenuto ? `Il programma aveva calcolato: ${b.calcolato ? "avvenuto" : "non avvenuto"}` : "",
    `Tocca per segnarlo come ${b.avvenuto ? "non avvenuto" : "avvenuto"}.`].filter(Boolean).join("\n");
  return (
    <button type="button" className={`chip ${b.avvenuto ? "bad" : "muted"} pa-chip`} disabled={busy} onClick={onToggle} title={tip}>
      backlash {b.probabilita}% · {stato}</button>
  );
}

export function AbilitaPng({ id, nome }: { id: number; nome: string }) {
  const [lista, setLista] = useState<AbilitaConosciuta[] | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setLista(null); setErrore(null);
    pgAbilitaApi.di("npc", id).then((r) => { if (vivo) setLista(r.abilita); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [id]);
  if (errore) return <InlineError message={errore} />;
  if (!lista) return <p className="small muted">Caricamento…</p>;
  return <AbilitaPersonaggio tipo="npc" id={id} nome={nome} lista={lista} master onChange={setLista} max="320px" />;
}

/* ---------- Dare un'abilità del catalogo (o aprire un ramo) ---------- */
function Dai({ cat, lista, ramoDi, nome, busy, chiudi, onDai }: {
  cat: CatalogoAbilita; lista: AbilitaConosciuta[]; ramoDi: AbilitaConosciuta | null; nome: string; busy: boolean; chiudi: () => void;
  onDai: (def: AbilitaDef, grado: number, pct: number) => void;
}) {
  const [filtro, setFiltro] = useState<Filtro>(FILTRO_VUOTO);
  const [scelta, setScelta] = useState<number | null>(null);
  const [grado, setGrado] = useState("1");
  const [pct, setPct] = useState("0");
  const set = (p: Partial<Filtro>) => setFiltro((f) => ({ ...f, ...p }));
  const righe = useMemo(() => {
    if (ramoDi) return ramiApribili(cat.abilita, lista, ramoDi).map((def) => ({ def, motivo: "" }));
    const visibili = new Set(filtra(cat.abilita, filtro).map((a) => a.id));
    return proposte(cat.abilita, lista).filter((p) => visibili.has(p.def.id));
  }, [cat, lista, ramoDi, filtro]);
  const def = righe.find((r) => r.def.id === scelta && !r.motivo)?.def ?? null;
  const x = def ? def.x_ciclo ?? cat.x_predefinito : cat.x_predefinito;
  const g = Math.floor(Number(grado)), p = Number(pct.replace(",", "."));
  const valido = def != null && g >= 1 && g <= x && p >= 0 && p <= 100;

  return (
    <div className="pa-dai anim-in" role="group" aria-label={ramoDi ? `Apri un ramo di ${ramoDi.nome}` : "Dai un'abilità del catalogo"}>
      <span className="label">{ramoDi ? `Apri un ramo di «${ramoDi.nome}»` : `Dai a ${nome} un'abilità del catalogo`}</span>
      {!ramoDi && (
        <div className="ab-filtri">
          <input className="input" type="search" value={filtro.testo} placeholder="Cerca per nome, alias o descrizione" aria-label="Cerca nel catalogo"
            onChange={(e) => set({ testo: e.target.value })} />
          <select className="input" value={filtro.tipo} aria-label="Tipo di abilità" onChange={(e) => set({ tipo: e.target.value as TipoAbilita | "" })}>
            <option value="">Tutti i tipi</option>
            {cat.tipi.map((t) => <option key={t.key} value={t.key}>{tipoBreve(t.key)}</option>)}
          </select>
          <select className="input" value={String(filtro.categoria)} aria-label="Categoria delle skill"
            onChange={(e) => set({ categoria: e.target.value === "" || e.target.value === "senza" ? e.target.value : Number(e.target.value) })}>
            <option value="">Tutte le categorie</option>
            {cat.categorie.filter((c) => !c.archiviata).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
            <option value="senza">Skill senza categoria</option>
          </select>
        </div>
      )}
      {righe.length ? (
        <ul className="ab-righe scroll-y pa-scelte">
          {righe.map(({ def: d, motivo }) => (
            <li key={d.id}>
              <button type="button" className={`ab-riga${d.id === scelta ? " attiva" : ""}`} disabled={!!motivo} aria-pressed={d.id === scelta}
                title={`${dettaglio(d, cat.x_predefinito)}${motivo ? `\n\nNon si può dare: ${motivo}` : ""}`} onClick={() => setScelta(d.id)}>
                <span className="ab-nome">{d.nome}</span>
                <span className="ab-sotto small muted">{motivo || sotto(d)}</span>
                <span className={`chip ${TIPO_CHIP[d.tipo]} ab-chip`}>{tipoBreve(d.tipo)}</span>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="small muted">{ramoDi
          ? `Nel catalogo non c'è un ramo di «${ramoDi.nome}» che ${nome} non conosca già. Crealo in Mondo → Abilità: una skill che deriva da «${ramoDi.nome}».`
          : "Nessuna abilità del catalogo corrisponde. Si creano in Mondo → Abilità o nella Forgia."}</p>
      )}
      <div className="pa-form">
        <div className="field"><label className="label" htmlFor="pa-dai-g">Grado (1–{x})</label>
          <input className="input num" id="pa-dai-g" type="number" min={1} max={x} inputMode="numeric" value={grado} onChange={(e) => setGrado(e.target.value)} /></div>
        <div className="field"><label className="label" htmlFor="pa-dai-p">%</label>
          <input className="input num" id="pa-dai-p" type="number" min={0} max={100} step="any" inputMode="decimal" value={pct} onChange={(e) => setPct(e.target.value)} /></div>
        <div className="row">
          <button type="button" className="btn primary" disabled={busy || !valido} onClick={() => def && onDai(def, g, p)}>
            {def ? `${ramoDi ? "Apri" : "Dai"} «${def.nome}»` : "Scegli dall'elenco"}</button>
          <button type="button" className="btn ghost" onClick={chiudi}>Annulla</button>
        </div>
      </div>
    </div>
  );
}

/* ---------- Scrivere una variante: solo ciò che aggiunge ---------- */
function ScriviParticolarita({ s, nome, busy, errore, chiudi, onSalva }: {
  s: Scrivi; nome: string; busy: boolean; errore: string | null; chiudi: () => void; onSalva: (m: Mech, dio: string) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [draft, setDraft] = useState<Mech>(() => aggiuntaComeMech(s.part ? JSON.parse(JSON.stringify(s.part.mech)) : null));
  const [dio, setDio] = useState(s.part?.contesto_dio ?? "");
  const [voc, setVoc] = useState<{ vocab: MechVocabulary | null; stats: string[] } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
    loadVocab().then(setVoc).catch((e) => setErr(errorText(e)));
  }, []);

  const titolo = `${s.part ? "Modifica" : "Nuova"} variante · ${s.a.nome} di ${nome}`;
  return createPortal(
    <dialog ref={ref} className="mc-dlg" aria-label={titolo} onCancel={(e) => { e.preventDefault(); chiudi(); }}>
      <div className="mc-dlgh">
        <h3 className="mc-dlgt">{titolo}</h3>
        <button type="button" className="btn icon ghost" aria-label="Chiudi senza salvare" onClick={chiudi}>✕</button>
      </div>
      <div className="mc-dlgb stack">
        <p className="small muted">Una variante aggiunge qualcosa a come questo personaggio usa l'abilità. Non cambia la base: costo, ricarica, durata e gli effetti della definizione restano quelli del catalogo.</p>
        <p className="small"><span className="label">La base</span> {s.a.mech_base ? s.a.mech_testo || "definita" : <span className="muted">senza meccanica</span>}</p>
        {err ? <p className="hint bad" role="alert">Vocabolario non disponibile: {err}</p>
          : !voc ? <p className="small muted">Caricamento…</p>
            : !voc.vocab ? <p className="small muted">La meccanica strutturata non è disponibile in questa modalità.</p>
              : <MechEditor value={draft} onChange={(m) => m && setDraft(m)} vocab={voc.vocab} kindHint="passiva" aggiunta />}
        {s.a.tipo === "miracolo" && (
          <div className="field"><label className="label" htmlFor="pa-dio" title="Solo una nota: non ha effetti sulle regole">Il rapporto con {s.a.dio ?? "il dio"} (facoltativo)</label>
            <textarea className="input" id="pa-dio" rows={2} maxLength={2000} value={dio} onChange={(e) => setDio(e.target.value)} /></div>
        )}
        <InlineError message={errore} />
      </div>
      <div className="row mc-dlgf">
        <span className="xs muted">Il server verifica che aggiunga e basta.</span>
        <button type="button" className="btn" onClick={chiudi}>Annulla</button>
        <button type="button" className="btn primary" disabled={busy || !voc?.vocab || !aggiungeQualcosa(soloAggiunta(draft))}
          onClick={() => onSalva(draft, dio)}>{s.part ? "Salva" : "Concedi la variante"}</button>
      </div>
    </dialog>,
    document.body,
  );
}

/* ---------- Chiudere un ciclo (D112): la specializzazione concede un'abilità, scelta dal catalogo o creata qui ---------- */
function ChiudiCiclo({ a, cat, nome, busy, errore, chiudi, onSalva }: {
  a: AbilitaConosciuta; cat: CatalogoAbilita; nome: string; busy: boolean; errore: string | null; chiudi: () => void;
  /** `concessa` = il nome dell'abilità, per dirlo a chi ha salvato */
  onSalva: (corpo: Specializza, concessa: string) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [via, setVia] = useState<"ramo" | "nuova">("ramo");
  const [abilitaId, setAbilitaId] = useState<number | null>(null);
  // creandola qui «Vale usando» è già sull'abilità del ciclo che si chiude: un aiuto, che si cambia e si toglie
  const [m, setM] = useState<Modulo>(() => moduloDaChiusura(a.abilita_id));
  const [mods, setMods] = useState<BozzaModificatore[]>([]);
  const [flags, setFlags] = useState<string[]>([]);
  const [dio, setDio] = useState("");
  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);

  const guasto = via === "ramo" ? (abilitaId == null ? "Scegli l'abilità dall'elenco, oppure creane una nuova." : "")
    : problema(m) || (m.tipo === "passiva" ? erroreBozze(mods) || erroreDati(flags, m.dati) || erroreSuStatus(m.aggiunte, m.eccezioni) : "");
  const titolo = `Chiudi il ciclo · ${a.nome} di ${nome}`;
  function salva() {
    if (guasto) return;
    const nota = a.tipo === "miracolo" ? { contesto_dio: dio.trim() || null } : {};
    if (via === "ramo") onSalva({ abilita_id: abilitaId, ...nota }, cat.abilita.find((x) => x.id === abilitaId)?.nome ?? "l'abilità scelta");
    else onSalva({ nuova: corpoNuova(m, righeDa(mods), flags), ...nota }, m.nome.trim());
  }
  return createPortal(
    <dialog ref={ref} className="mc-dlg" aria-label={titolo} onCancel={(e) => { e.preventDefault(); chiudi(); }}>
      <div className="mc-dlgh">
        <h3 className="mc-dlgt">{titolo}</h3>
        <button type="button" className="btn icon ghost" aria-label="Chiudi senza salvare" onClick={chiudi}>✕</button>
      </div>
      <div className="mc-dlgb stack">
        <p className="small muted">«{a.nome}» è al grado {romano(a.grado)}: la specializzazione di questo ciclo concede a {nome} un'abilità del catalogo, passiva o attiva, oppure un ramo di «{a.nome}» con i suoi gradi (una teoria, D396). L'abilità compare fra le sue, con il suo nome, e la perde solo se la specializzazione viene tolta. Salvando il ciclo si chiude: «{a.nome}» resta al grado {romano(a.grado)}, padroneggiata per sempre. Per un nuovo ciclo il personaggio torna ai fondamentali.</p>
        <ScegliAbilitaConcessa id="pa-sc" cat={cat} via={via} onVia={setVia} abilitaId={abilitaId} onAbilita={setAbilitaId} ramoDi={a.abilita_id}
          m={m} set={(p) => setM((x) => ({ ...x, ...p }))} mods={mods} setMods={setMods} flags={flags} setFlags={setFlags} disabled={busy} />
        {a.tipo === "miracolo" && (
          <div className="field"><label className="label" htmlFor="pa-dio" title="Solo una nota: non ha effetti sulle regole">Il rapporto con {a.dio ?? "il dio"} (facoltativo)</label>
            <textarea className="input" id="pa-dio" rows={2} maxLength={2000} value={dio} onChange={(e) => setDio(e.target.value)} /></div>
        )}
        <InlineError message={errore} />
      </div>
      <div className="row mc-dlgf">
        <span className="hint bad" role="alert">{guasto}</span>
        <button type="button" className="btn" onClick={chiudi}>Annulla</button>
        <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={salva}>
          {via === "nuova" ? "Crea, concedi e chiudi il ciclo" : "Concedi e chiudi il ciclo"}</button>
      </div>
    </dialog>,
    document.body,
  );
}
