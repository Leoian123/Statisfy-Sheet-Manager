/* Ciò che una fonte del mondo concede (D515, blocco 2): un'organizzazione, un rango, un possedimento, un tipo di
   possedimento, un contesto, una dotazione. Si legge e si scrive per tipo e id (`/api/fonti/{tipo}/{id}/concessioni`) con lo stesso
   editor di ogni fonte (ConcessioniEditor). Chiuso finché non lo si apre: il server si legge solo allora.
   «Proponi un ramo» (P-7, solo su richiesta): dalla skill scelta il server scrive l'abbozzo del ramo (D20) con la
   concessione come la propone la fonte; il Master lo ritocca e lo propone: nasce una richiesta di decisione (D13), e il
   ramo entra nel catalogo solo quando la accetta da Richieste. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { fontiApi, type ConcessioniFonte as Dati, type ContenutoRamo, type FonteRif } from "../api/fonti";
import { erroreRamo, madriDelRamo } from "../lib/fonti";
import { bozzaConcDa, erroreConcessioni, NOMI_STATO, righeConcDa, type BozzaConc } from "../lib/titoli";
import { ConcessioniEditor } from "./ConcessioniEditor";
import { SceltaRicerca } from "./SceltaRicerca";
import { InlineError } from "./Status";
import { useToast } from "./Toast";

const AIUTO = "Ciò che riceve chi detiene questa fonte (PG e PNG per la stessa strada). Vincolata: vale solo finché la detiene. Non vincolata: la riceve una volta, e resta";

export function ConcessioniFonte({ fonte, titolo = "Concede" }: { fonte: FonteRif; titolo?: string }) {
  const [aperta, setAperta] = useState(false);
  return (
    <details className="cf-fonte" onToggle={(e) => setAperta((e.target as HTMLDetailsElement).open)}>
      <summary className="small" title={AIUTO}>{titolo}</summary>
      {aperta && <Editor key={`${fonte.tipo}:${fonte.id}`} fonte={fonte} />}
    </details>
  );
}

function Editor({ fonte }: { fonte: FonteRif }) {
  const toast = useToast();
  const [dati, setDati] = useState<Dati | null>(null);
  const [bozze, setBozze] = useState<BozzaConc[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let vivo = true;
    fontiApi.leggi(fonte).then((d) => { if (vivo) { setDati(d); setBozze(d.concessioni.map(bozzaConcDa)); } })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [fonte.tipo, fonte.id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!dati) return err ? <InlineError message={err} /> : <p className="small muted">Carico…</p>;
  const nome = `${dati.fonte.tipo_nome.toLowerCase()} «${dati.fonte.nome}»`;
  async function salva() {
    if (!dati) return;
    setErr(null);
    const e = erroreConcessioni(bozze, dati.concedibili);
    if (e) { setErr(e); return; }
    setBusy(true);
    try {
      const d = await fontiApi.scrivi(fonte, { concessioni: righeConcDa(bozze) });
      setDati(d); setBozze(d.concessioni.map(bozzaConcDa));
      toast("CONCESSIONI", d.note.length ? d.note : ["Concessioni salvate."]);
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }
  return (
    <div className="stack">
      <ConcessioniEditor righe={bozze} onChange={setBozze} cat={dati.concedibili} fonte={nome} disabled={busy}
                         stati={dati.stati.length ? dati.stati.map((s) => s.vale_se) : undefined}
                         vincolataProposta={dati.vincolata_proposta} />
      <div className="row">
        <InlineError message={err} /><span className="spacer" />
        <button type="button" className="btn primary tv-mini" disabled={busy} onClick={salva}>Salva le concessioni</button>
      </div>
      <ProponiRamo fonte={fonte} dati={dati} />
    </div>
  );
}

function ProponiRamo({ fonte, dati }: { fonte: FonteRif; dati: Dati }) {
  const toast = useToast();
  const madri = useMemo(() => madriDelRamo(dati.concedibili), [dati.concedibili]);
  const [madre, setMadre] = useState("");
  const [ramo, setRamo] = useState<ContenutoRamo | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function abbozza() {
    if (!madre) { setErr("Scegli la skill da cui il ramo deriva."); return; }
    setErr(null); setBusy(true);
    try { setRamo(await fontiApi.bozzaRamo(fonte, Number(madre))); } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }
  async function proponi() {
    if (!ramo) return;
    const e = erroreRamo(ramo);
    if (e) { setErr(e); return; }
    setErr(null); setBusy(true);
    try {
      const r = await fontiApi.proponiRami([{ ...ramo, nome: ramo.nome.trim(), descrizione: ramo.descrizione.trim() }]);
      toast("RAMO", [`Richiesta aperta: «${r.richieste[0]?.titolo ?? ramo.nome}». Accettala da Richieste: solo allora il ramo nasce.`]);
      setRamo(null); setMadre("");
    } catch (x) { setErr(errorText(x)); } finally { setBusy(false); }
  }
  const k = ramo?.concessione;
  return (
    <div className="stack cf-ramo">
      <div className="row">
        <SceltaRicerca className="cf-madre" label="Skill da cui deriva il ramo" placeholder="Skill madre…" disabled={busy}
                       value={madre} onChange={setMadre} opzioni={madri.map((m) => ({ value: String(m.id), nome: m.nome }))} />
        <button type="button" className="btn ghost tv-mini" disabled={busy || !madre} onClick={abbozza}
                title="Un'abilità di contesto che il catalogo non ha: un ramo della skill (D20) che questa fonte concede. Nasce solo quando accetti la richiesta">
          Proponi un ramo
        </button>
      </div>
      {ramo && k && (
        <div className="stack cf-bozza">
          <input className="input" maxLength={120} value={ramo.nome} aria-label="Nome del ramo" disabled={busy}
                 onChange={(e) => setRamo({ ...ramo, nome: e.target.value })} />
          <textarea className="input" rows={2} maxLength={4000} value={ramo.descrizione} aria-label="Descrizione del ramo"
                    placeholder="Che cosa sa fare chi ha il ramo (vuota: nasce come abbozzo)" disabled={busy}
                    onChange={(e) => setRamo({ ...ramo, descrizione: e.target.value })} />
          <div className="row">
            <label className="ab-check small" title="Vincolata: vale solo finché detiene la fonte. Non vincolata: la riceve una volta, e resta">
              <input type="checkbox" checked={!!k.vincolata} disabled={busy}
                     onChange={(e) => setRamo({ ...ramo, concessione: { ...k, vincolata: e.target.checked } })} /> vincolata
            </label>
            {dati.stati.length > 0 && (
              <select className="input md-val" value={k.vale_se ?? dati.stati[0].vale_se} aria-label="Quando vale" disabled={busy}
                      onChange={(e) => setRamo({ ...ramo, concessione: { ...k, vale_se: e.target.value as typeof k.vale_se } })}>
                {dati.stati.map((s) => <option key={s.vale_se} value={s.vale_se}>{NOMI_STATO[s.vale_se] ?? s.nome}</option>)}
              </select>
            )}
            <input className="input num md-val" inputMode="numeric" placeholder="grado I" aria-label="Grado di partenza" disabled={busy}
                   value={k.grado ?? ""} title="Il grado di partenza del ramo. Vuoto = I"
                   onChange={(e) => setRamo({ ...ramo, concessione: { ...k, grado: e.target.value.trim() ? Number(e.target.value) : null } })} />
            <span className="spacer" />
            <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => setRamo(null)}>Annulla</button>
            <button type="button" className="btn primary tv-mini" disabled={busy} onClick={proponi}>Apri la richiesta</button>
          </div>
        </div>
      )}
      <InlineError message={err} />
    </div>
  );
}
