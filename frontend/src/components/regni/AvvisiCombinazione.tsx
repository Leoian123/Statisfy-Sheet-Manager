/* Campagna → Regni → «Alla creazione» (solo Master, D489, D490): da quali regni si parte (l'accesso di ognuno, che si
   cambia nella riga e si salva subito, D495; il motivo e la carta nella scheda del regno) e gli avvisi per le combinazioni poco adatte (una classe, un regno o entrambi, e il
   testo che chi crea un PG legge prima di confermare; un avviso non vieta). Solo client di `/api/avvisi-combinazione`:
   le stesse rotte sono il contratto per il modello linguistico che verrà (D490). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { avvisiApi, type AvvisiMaster, type AvvisoMaster } from "../../api/avvisiCombinazione";
import { regniApi } from "../../api/regni";
import { ACCESSI, combinazione, erroreAvviso, ordinaPartenza, type AccessoRegno } from "../../lib/regniPartenza";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { Riga, useAzione, type Dati } from "./Comuni";
import { BarraBlocco, Casella, CasellaTutti, useScelta } from "../SceltaMultipla";
import { conferma } from "../../lib/conferma";

type Modulo = { classe: string; regno: string; testo: string };
const VUOTO: Modulo = { classe: "", regno: "", testo: "" };

export function AllaCreazioneVista({ dati, onApri, onCambiato }: { dati: Dati; onApri: (regnoId: number) => void; onCambiato: () => void }) {
  const [x, setX] = useState<AvvisiMaster | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [aperto, setAperto] = useState<number | "nuovo" | null>(null);
  const { busy, run, toast } = useAzione();
  const s = useScelta();
  const ricarica = () => avvisiApi.elenco().then((v) => { setX(v); setErr(null); }).catch((e) => setErr(errorText(e)));
  useEffect(() => { ricarica(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const regni = ordinaPartenza(dati.regni.filter((r) => !r.archiviato));
  const salva = async (m: Modulo, a: AvvisoMaster | null) => {
    const corpo = { classe_id: m.classe ? Number(m.classe) : null, regno_id: m.regno ? Number(m.regno) : null, testo: m.testo.trim() };
    const fatto = await run(() => (a ? avvisiApi.modifica(a.id, corpo) : avvisiApi.crea(corpo)));
    if (fatto) { toast("REGNI", [a ? "Avviso salvato." : "Avviso scritto."]); setAperto(null); ricarica(); }
  };
  /** D495: l'accesso si cambia nella riga e si salva subito, senza conferma. */
  const cambiaAccesso = async (id: number, nome: string, accesso: AccessoRegno) => {
    if (await run(() => regniApi.modifica(id, { accesso }))) {
      toast("REGNI", [`«${nome}»: ${ACCESSI.find((y) => y.valore === accesso)?.etichetta ?? accesso}.`]);
      onCambiato();
    }
  };
  const inBlocco = async (ids: number[], campi: Record<string, unknown>) => {
    const esito = await run(() => regniApi.inBlocco(ids, campi));
    if (esito) { toast("REGNI", [`${esito.testo}.`]); onCambiato(); }
    return !!esito;
  };
  const togli = async (a: AvvisoMaster) => {
    if (!await conferma(`Togliere l'avviso «${combinazione(a)}»?`)) return;
    if (await run(() => avvisiApi.togli(a.id).then(() => true))) { toast("REGNI", ["Avviso tolto."]); ricarica(); }
  };

  return (
    <div className="grid-2 rg-creazione">
      <Win title="Da dove si parte" right={<span className="chip muted" title="L'accesso si cambia qui, nella riga, e si salva subito; motivo e carta nella scheda del regno">{regni.filter((r) => r.accesso === "aperto" || r.accesso === "consigliato").length} sceglibili</span>}>
        <CasellaTutti s={s} ids={regni.map((r) => r.id)} />
        <ul className="rg-righe scroll-y">
          {regni.map((r) => {
            const a = ACCESSI.find((y) => y.valore === r.accesso);
            return (
              <Riga key={r.id} titolo={<><Casella s={s} id={r.id} nome={r.nome} /><button type="button" className="cr-linkbtn" onClick={() => onApri(r.id)}>{r.nome}</button></>}
                sotto={r.accesso === "chiuso" ? (r.motivo || "senza motivo scritto") : r.stile || undefined}
                dettaglio={[`${a?.etichetta ?? r.accesso}: ${a?.aiuto ?? ""}`, r.motivo ? `Motivo: ${r.motivo}` : "", r.stile ? `Stile: ${r.stile}` : "",
                  r.atmosfera, r.adatto_a ? `Adatto a: ${r.adatto_a}` : ""].filter(Boolean).join("\n")}
                chips={
                  <select className={`input rg-accesso ${r.accesso === "consigliato" ? "gold" : r.accesso === "aperto" ? "" : "warn"}`} value={r.accesso} disabled={busy}
                    aria-label={`Accesso di ${r.nome}`} title={a?.aiuto}
                    onChange={(e) => cambiaAccesso(r.id, r.nome, e.target.value as AccessoRegno)}>
                    {ACCESSI.map((y) => <option key={y.valore} value={y.valore} title={y.aiuto}>{y.etichetta}</option>)}
                  </select>} />
            );
          })}
        </ul>
        <BarraBlocco s={s} busy={busy} onApplica={inBlocco} campi={[
          { chiave: "accesso", etichetta: "accesso", valori: ACCESSI.map((y) => ({ valore: y.valore, etichetta: y.etichetta, corpo: y.valore })) },
          { chiave: "archiviato", etichetta: "archivio", valori: [{ valore: "si", etichetta: "Archiviati", corpo: true }] },
        ]} />
        <p className="hint">Consigliato: in evidenza. Chiuso: si vede con il motivo. Nascosto: un posto «????». Nessuno dei due si sceglie.</p>
      </Win>
      <Win title="Avvisi per le combinazioni" right={aperto !== "nuovo" && <button type="button" className="btn rg-mini" onClick={() => setAperto("nuovo")}>+ Avviso</button>}>
        <InlineError message={err} />
        {!x ? !err && <Loading /> : (
          <>
            {aperto === "nuovo" && <ModuloAvviso x={x} busy={busy} iniziale={VUOTO} onSalva={(m) => salva(m, null)} onAnnulla={() => setAperto(null)} />}
            {x.avvisi.length === 0 && aperto !== "nuovo"
              ? <p className="small muted">Nessun avviso. Un avviso dice a chi crea un personaggio che una scelta è poco adatta, per esempio un Chierico a Valheim; non la vieta.</p>
              : (
                <ul className="rg-righe scroll-y">
                  {x.avvisi.map((a) => aperto === a.id
                    ? <li key={a.id}><ModuloAvviso x={x} busy={busy} onSalva={(m) => salva(m, a)} onAnnulla={() => setAperto(null)}
                        iniziale={{ classe: a.classe ? String(a.classe.id) : "", regno: a.regno ? String(a.regno.id) : "", testo: a.testo }} /></li>
                    : (
                      <Riga key={a.id} titolo={combinazione(a)} sotto={a.testo} dettaglio={`${combinazione(a)}\n${a.testo}`}
                        chips={a.classe?.archiviato || a.regno?.archiviato ? <span className="chip muted" title="Una voce dell'avviso è archiviata: non compare più alla creazione">archiviato</span> : undefined}>
                        <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setAperto(a.id)}>Modifica</button>
                        <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => togli(a)}>Togli</button>
                      </Riga>
                    ))}
                </ul>
              )}
            <p className="hint">Vale per chi sceglie tutte le voci indicate; una voce vuota vale per qualunque scelta. Si legge prima della conferma.</p>
          </>
        )}
      </Win>
    </div>
  );
}

function ModuloAvviso({ x, iniziale, busy, onSalva, onAnnulla }: {
  x: AvvisiMaster; iniziale: Modulo; busy: boolean; onSalva: (m: Modulo) => void; onAnnulla: () => void;
}) {
  const [m, setM] = useState(iniziale);
  const errore = erroreAvviso(m);
  return (
    <form className="rg-avviso-mod" onSubmit={(e) => { e.preventDefault(); if (!errore) onSalva(m); }}>
      <div className="rg-riga-mod">
        <select className="input" aria-label="Classe" title="La classe dell'avviso; vuota = qualunque classe" value={m.classe} onChange={(e) => setM({ ...m, classe: e.target.value })}>
          <option value="">Qualunque classe</option>
          {x.classi.map((k) => <option key={k.id} value={k.id}>{k.nome}{k.scelta_creazione ? "" : " (non alla creazione)"}</option>)}
        </select>
        <select className="input" aria-label="Regno" title="Il regno dell'avviso; vuoto = qualunque regno" value={m.regno} onChange={(e) => setM({ ...m, regno: e.target.value })}>
          <option value="">Qualunque regno</option>
          {x.regni.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}
        </select>
      </div>
      <textarea className="input" rows={2} maxLength={1000} aria-label="Testo dell'avviso" placeholder="Es. A Valheim un Chierico ha poco da spartire: le chiese sono altrove."
        value={m.testo} onChange={(e) => setM({ ...m, testo: e.target.value })} />
      <div className="row">
        {errore && <span className="hint">{errore}</span>}
        <span className="spacer" />
        <button type="button" className="btn ghost rg-mini" onClick={onAnnulla}>Annulla</button>
        <button type="submit" className="btn primary rg-mini" disabled={busy || !!errore}>Salva</button>
      </div>
    </form>
  );
}
