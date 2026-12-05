/* Il giocatore propone al Master, dalla scheda del suo PG (passo 7d; D2, D32):
   - l'evoluzione di una skill che chiude un ciclo: un ramo che il catalogo ha già, oppure una skill nuova;
   - una variante di un incantesimo: ciò che l'uso gli ha fatto scoprire, scritto con l'editor delle meccaniche ridotto;
   - D448: al X, la sua specializzazione (la concessione unica o la passiva), a parole: il Master la contestualizza.
   Nasce una richiesta di decisione: nulla cambia finché il Master non la accetta (anche modificata). Che cosa si può
   proporre lo dice il server (`opzioni`): qui non c'è nessuna regola. */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import type { Mech, MechVocabulary } from "../api/mech";
import type { AbilitaConosciuta } from "../api/pgAbilita";
import { richiesteAbilitaApi, type OpzioniRichieste } from "../api/richiesteAbilita";
import { ticketsApi } from "../api/tickets";
import { aggiungeQualcosa, aggiuntaComeMech, idPerEvolvere, soloAggiunta } from "../lib/pgAbilita";
import { MechEditor } from "./mech/MechEditor";
import { InlineError } from "./Status";
import { useToast } from "./Toast";

export type Proposta = "evoluzione" | "variante" | "specializzazione";

export function ProponiAbilita({ a, nome, quale, chiudi }: { a: AbilitaConosciuta; nome: string; quale: Proposta; chiudi: () => void }) {
  const toast = useToast();
  const [opz, setOpz] = useState<OpzioniRichieste | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [invio, setInvio] = useState(false);
  const [via, setVia] = useState<"ramo" | "nuova">("ramo");
  const [ramo, setRamo] = useState<number | null>(null);
  const [nuovo, setNuovo] = useState({ nome: "", descrizione: "" });
  const [mech, setMech] = useState<Mech>(() => aggiuntaComeMech(null));
  const [motivo, setMotivo] = useState("");
  const [vocab, setVocab] = useState<MechVocabulary | null | undefined>(undefined);
  const [fatta, setFatta] = useState<number | null>(null);

  useEffect(() => {
    let vivo = true;
    richiesteAbilitaApi.opzioni(a.id).then((o) => {
      if (!vivo) return;
      setOpz(o);
      if (!o.evoluzione.rami.length) setVia("nuova");
    }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    // il vocabolario delle meccaniche che il giocatore può leggere: quello del wizard degli incantesimi
    if (quale === "variante") ticketsApi.incantoMeta().then((m) => { if (vivo) setVocab(m.mech ?? null); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [a.id, quale]);

  const stato = opz ? opz[quale] : null;
  const pronta = quale === "evoluzione" ? (via === "ramo" ? ramo != null : nuovo.nome.trim().length >= 2)
    : quale === "specializzazione" ? nuovo.descrizione.trim().length >= 3 : aggiungeQualcosa(soloAggiunta(mech));

  async function invia() {
    setInvio(true); setErrore(null);
    try {
      const t = quale === "evoluzione"
        ? await richiesteAbilitaApi.evoluzione({ istanza_id: idPerEvolvere(a), motivazione: motivo.trim(),
            ...(via === "ramo" ? { abilita_id: ramo } : { nuova: { nome: nuovo.nome.trim(), descrizione: nuovo.descrizione.trim() } }) })
        : quale === "specializzazione"
        ? await richiesteAbilitaApi.specializzazione({ istanza_id: a.chiudi_id ?? a.id, proposta: nuovo.descrizione.trim(), motivazione: motivo.trim() })
        : await richiesteAbilitaApi.variante({ istanza_id: a.id, mech: soloAggiunta(mech), nome: nuovo.nome.trim() || null, motivazione: motivo.trim() });
      setFatta(t.id);
      toast("RICHIESTE", ["Proposta inviata al Master.", "Non cambia nulla finché non la accetta."], { gold: true });
    } catch (e) { setErrore(errorText(e)); } finally { setInvio(false); }
  }

  const titolo = quale === "evoluzione" ? `Proponi l'evoluzione di «${a.nome}»`
    : quale === "specializzazione" ? `Proponi la tua specializzazione di «${a.nome}»` : `Proponi una variante di «${a.nome}»`;
  if (fatta != null) {
    return (
      <div className="pa-dai anim-in" role="status">
        <span className="label">Proposta inviata</span>
        <span className="small">Il Master la trova fra le richieste: può accettarla, accettarla con modifiche o rifiutarla.</span>
        <div className="row"><Link className="btn" to={`/richieste?t=${fatta}`}>Apri la richiesta</Link>
          <button type="button" className="btn ghost" onClick={chiudi}>Chiudi</button></div>
      </div>
    );
  }
  return (
    <div className="pa-dai anim-in" role="group" aria-label={titolo}>
      <span className="label">{titolo}</span>
      {!opz ? (!errore && <span className="small muted">Caricamento…</span>) : !stato?.puo ? <>
        <span className="small">{stato?.motivo}</span>
        {quale === "evoluzione" && opz.evoluzione.in_attesa != null && <Link className="btn" to={`/richieste?t=${opz.evoluzione.in_attesa}`}>Apri la proposta in attesa</Link>}
      </> : quale === "evoluzione" ? <>
        <span className="small muted">{nome} chiude un ciclo di «{a.nome}»: proponi la skill successiva. Un ramo per ciclo; il Master approva.</span>
        <div className="seg" role="group" aria-label="Che ramo proponi">
          <button type="button" aria-pressed={via === "ramo"} disabled={!opz.evoluzione.rami.length} onClick={() => setVia("ramo")}>Un ramo che esiste già</button>
          <button type="button" aria-pressed={via === "nuova"} onClick={() => setVia("nuova")}>Una skill nuova</button>
        </div>
        {via === "ramo" ? (
          <ul className="ab-righe scroll-y pa-scelte">
            {opz.evoluzione.rami.map((r) => (
              <li key={r.id}><button type="button" className={`ab-riga${ramo === r.id ? " attiva" : ""}`} aria-pressed={ramo === r.id} title={r.descrizione || r.nome} onClick={() => setRamo(r.id)}>
                <span className="ab-nome">{r.nome}</span><span className="ab-sotto small muted">{r.descrizione}</span></button></li>
            ))}
          </ul>
        ) : <>
          <div className="field"><label className="label" htmlFor={`pp-n${a.id}`}>Nome della skill</label>
            <input className="input" id={`pp-n${a.id}`} maxLength={120} value={nuovo.nome} placeholder={`Es. ${a.nome}: …`} onChange={(e) => setNuovo({ ...nuovo, nome: e.target.value })} /></div>
          <div className="field"><label className="label" htmlFor={`pp-d${a.id}`}>Che cosa fa</label>
            <textarea className="input" id={`pp-d${a.id}`} rows={2} maxLength={4000} value={nuovo.descrizione} onChange={(e) => setNuovo({ ...nuovo, descrizione: e.target.value })} /></div>
          <span className="hint">La meccanica la scrive il Master, se accetta.</span>
        </>}
      </> : quale === "specializzazione" ? <>
        <span className="small muted">{nome} ha portato «{a.nome}» al grado X: ciò che vale davvero è la sua concessione unica o passiva. Descrivila a parole; il Master la traduce in un'abilità del catalogo (o in un ramo, una teoria) e la approva.</span>
        {opz.specializzazione.proposta && <span className="small"><span className="muted">Hai già proposto:</span> {opz.specializzazione.proposta}</span>}
        <div className="field"><label className="label" htmlFor={`pp-s${a.id}`}>La tua specializzazione</label>
          <textarea className="input" id={`pp-s${a.id}`} rows={3} maxLength={4000} value={nuovo.descrizione} placeholder="Che cosa sa fare, ora, che nessun altro sa"
            onChange={(e) => setNuovo({ ...nuovo, descrizione: e.target.value })} /></div>
      </> : <>
        <span className="small muted">Che cosa {nome} aggiunge a come usa «{a.nome}». La base non cambia: costo, ricarica e durata restano quelli di tutti. Se il Master accetta, la variante concede un'abilità del catalogo con un nome suo, che vale usando «{a.nome}».</span>
        <div className="field"><label className="label" htmlFor={`pp-vn${a.id}`}>Nome della variante (facoltativo)</label>
          <input className="input" id={`pp-vn${a.id}`} maxLength={120} value={nuovo.nome} placeholder={`Es. ${a.nome} che insegue il bersaglio`} onChange={(e) => setNuovo({ ...nuovo, nome: e.target.value })} /></div>
        {vocab === undefined ? <span className="small muted">Caricamento…</span>
          : vocab === null ? <span className="small muted">L'editor delle meccaniche non è disponibile.</span>
            : <MechEditor value={mech} onChange={(m) => m && setMech(m)} vocab={vocab} kindHint="passiva" aggiunta />}
      </>}
      {stato?.puo && (
        <div className="field"><label className="label" htmlFor={`pp-m${a.id}`}>Perché (facoltativo)</label>
          <textarea className="input" id={`pp-m${a.id}`} rows={2} maxLength={2000} value={motivo} placeholder="Come l'hai usata, che cosa è successo in gioco"
            onChange={(e) => setMotivo(e.target.value)} /></div>
      )}
      <InlineError message={errore} />
      <div className="row">
        {stato?.puo && <button type="button" className="btn primary" disabled={invio || !pronta} onClick={invia}>Invia al Master</button>}
        <button type="button" className="btn ghost" onClick={chiudi}>Chiudi</button>
      </div>
    </div>
  );
}
