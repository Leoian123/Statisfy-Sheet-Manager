/* Catalogo → Import/Export (solo Master, D355). Scarica tutto il catalogo in un file JSON; carica un file, guarda la
   prova a secco (che cosa nasce, che cosa cambia, che cosa non c'è e nasce abbozzo, gli errori voce per voce) e
   conferma: il server scrive tutto in una volta, oppure nulla se una voce ha un errore. Non tocca PG, PNG, istanze,
   scontri: solo il catalogo. */
import { useState } from "react";
import { catalogoJsonApi, type Modo, type Rapporto } from "../../api/catalogoJson";
import { errorText } from "../../api/client";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { contatori, nomeFile, righe, testoApplica } from "../../lib/importExport";
import { conferma } from "../../lib/conferma";

export function ImportExport() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [modo, setModo] = useState<Modo>("aggiorna");
  const [rapporto, setRapporto] = useState<Rapporto | null>(null);

  async function scarica() {
    setBusy(true);
    setErrore(null);
    try {
      const dati = await catalogoJsonApi.esporta();
      const url = URL.createObjectURL(new Blob([JSON.stringify(dati, null, 1)], { type: "application/json" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = nomeFile();
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      const n = Array.isArray(dati.voci) ? dati.voci.length : 0;
      toast("CATALOGO", [`Catalogo scaricato: ${n} voci.`]);
    } catch (e) {
      setErrore(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  async function prova(f: File | null, m: Modo) {
    setRapporto(null);
    setErrore(null);
    if (!f) return;
    setBusy(true);
    try {
      setRapporto(await catalogoJsonApi.importa(f, m, false));
    } catch (e) {
      setErrore(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  async function applica() {
    if (!file || !rapporto) return;
    if (!await conferma(`${testoApplica(rapporto)} nel catalogo? Le voci si scrivono tutte insieme.`)) return;
    setBusy(true);
    setErrore(null);
    try {
      const r = await catalogoJsonApi.importa(file, modo, true);
      setRapporto(r);
      if (r.applicato) toast("CATALOGO", [`Import fatto: ${r.contatori.crea} nuove, ${r.contatori.aggiorna} cambiate, ${r.contatori.abbozzi} abbozzi.`], { gold: true });
      else setErrore("Il file ha errori: non è stato scritto nulla.");
    } catch (e) {
      setErrore(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="ie-pagina">
      <Win title="Esporta">
        <p className="small muted">Tutto il catalogo in un file JSON: statistiche, risorse e formule, sfere, dei e domini, status, titoli, talenti, classi, razze, oggetti e categorie, specie, abilità, tipi di organizzazione e di possedimento, regole del Master. Le voci si indicano per tipo e nome, così il file vale anche su un altro database.</p>
        <button type="button" className="btn" disabled={busy} onClick={scarica}>Scarica il catalogo</button>
      </Win>
      <Win title="Importa">
        <div className="ie-scelte">
          <label className="ie-file" title="Un file scaricato da «Esporta», anche scritto o corretto a mano">
            <span className="small muted">File JSON</span>
            <input type="file" accept="application/json,.json" disabled={busy}
                   onChange={(e) => { const f = e.target.files?.[0] ?? null; setFile(f); void prova(f, modo); }} />
          </label>
          <label title="Cosa fare con le voci che ci sono già (stesso tipo e nome, o un alias)">
            <span className="small muted">Voci che ci sono già</span>
            <select className="input" value={modo} disabled={busy}
                    onChange={(e) => { const m = e.target.value as Modo; setModo(m); void prova(file, m); }}>
              <option value="aggiorna">Aggiorna con il file</option>
              <option value="salta">Lasciale come sono</option>
            </select>
          </label>
        </div>
        <InlineError message={errore} />
        {busy && !rapporto && file && <p className="small muted">Prova a secco in corso…</p>}
        {rapporto && <Anteprima rapporto={rapporto} busy={busy} onApplica={applica} />}
        <p className="hint">Prima si vede la prova a secco; nulla cambia finché non confermi. Le voci indicate che non ci sono nascono come abbozzi, da completare. PG, PNG, istanze e scontri non si toccano.</p>
      </Win>
      <EsempiLavoro />
    </div>
  );
}

/** Gli esempi del crafting in un gioco che c'è già: prima si vede che cosa manca, poi si conferma. */
function EsempiLavoro() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  const [rapporto, setRapporto] = useState<Rapporto | null>(null);

  async function manda(applica: boolean) {
    setBusy(true);
    setErrore(null);
    try {
      const r = await catalogoJsonApi.esempiLavoro(applica);
      setRapporto(r);
      if (r.applicato) toast("CATALOGO", [`Esempi caricati: ${r.contatori.crea} voci nuove.`], { gold: true });
      else if (applica) setErrore("Qualcosa non torna: non è stato scritto nulla.");
    } catch (e) {
      setErrore(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Win title="Esempi di crafting">
      <p className="small muted">Mestieri, materiali, pezzi, progetti e difetti pronti, da usare o da cambiare. Entra solo ciò che manca: le voci che hai già restano come sono.</p>
      <button type="button" className="btn" disabled={busy} onClick={() => manda(false)}>Guarda che cosa manca</button>
      <InlineError message={errore} />
      {rapporto && <Anteprima rapporto={rapporto} busy={busy} rimedio="Con un errore non si scrive nulla: sistemalo nel catalogo e riprova."
                              onApplica={async () => { if (await conferma(`${testoApplica(rapporto)} nel catalogo? Le voci si scrivono tutte insieme.`)) await manda(true); }} />}
    </Win>
  );
}

function Anteprima({ rapporto, busy, onApplica, rimedio = "Correggi il file e ricaricalo: con un errore non si scrive nulla." }: {
  rapporto: Rapporto; busy: boolean; onApplica: () => void; rimedio?: string;
}) {
  const [tutte, setTutte] = useState(false);
  const lista = righe(rapporto, tutte);
  const bloccato = rapporto.applicato || rapporto.contatori.errori > 0 || testoApplica(rapporto) === "Niente da applicare";
  return (
    <div className="ie-anteprima">
      <p className="small">
        {rapporto.applicato ? <strong>Applicato.</strong> : <strong>Prova a secco: non è stato scritto nulla.</strong>}
      </p>
      <ul className="ie-conti" aria-label="Riepilogo">
        {contatori(rapporto).map((c) => (
          <li key={c.chiave} className={`chip${c.grave ? " ie-grave" : ""}`}>{c.n} {c.testo}</li>
        ))}
      </ul>
      {rapporto.errori.length > 0 && <p className="small ie-grave" title={rapporto.errori.join("\n")}>{rimedio}</p>}
      <label className="small ie-tutte">
        <input type="checkbox" checked={tutte} onChange={(e) => setTutte(e.target.checked)} /> Mostra anche le voci uguali
      </label>
      {lista.length > 0 ? (
        <ul className="ie-righe scroll-y" aria-label="Voci del file">
          {lista.map((r) => (
            <li key={r.chiave} className={`ie-riga ie-${r.esito}`}>
              <span className="ie-esito">{r.etichetta}</span>
              <span className="ie-testo">{r.testo}{r.tip && <span className="xs muted" style={{ display: "block", whiteSpace: "pre-line", overflowWrap: "anywhere" }}>{r.tip}</span>}</span>
            </li>
          ))}
        </ul>
      ) : <p className="small muted">Nessuna differenza con il catalogo.</p>}
      <div className="ie-azioni">
        <button type="button" className="btn primary" disabled={busy || bloccato} onClick={onApplica}>
          {rapporto.applicato ? "Applicato" : testoApplica(rapporto)}
        </button>
      </div>
    </div>
  );
}
