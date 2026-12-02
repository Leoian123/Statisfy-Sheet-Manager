/* Gli inneschi di un regno o il contratto di un vassallaggio (D302, D306; gli inneschi unici, D358): a un'ora o a ricorrenza («ogni 7 anni»),
   con una missione da proporre; per un vassallaggio che cosa si deve (una misura) e quanto (una percentuale del dominio
   del vassallo o una quantità). Il programma propone, il Master registra: «Registra» scrive la storia e porta
   l'innesco alla prossima ricorrenza, nessuno sposta niente da sé. */
import { useState } from "react";
import { inneschiApi, type Innesco, type InnescoCorpo, type Proprietario } from "../../api/inneschi";
import { giornoDi, oraDi, secondiOrologio } from "../../lib/missioni";
import { numero, quando, testoDurata } from "../../lib/regniMaster";
import { DurataLunga, Riga, SceltaId, pezziDi, useAzione, type Dati } from "./Comuni";

/** Di chi sono (D358: gli inneschi unici, filtrati per chi li possiede): un'organizzazione o un vassallaggio. */
type Di = Proprietario & { tipo: "organizzazione" | "vassallaggio" };

export function Inneschi({ inneschi, dati, di, onCambiato }: { inneschi: Innesco[]; dati: Dati; di: Di; onCambiato: () => void }) {
  const { busy, run, toast } = useAzione();
  const [aperto, setAperto] = useState<number | "nuovo" | null>(null);
  // un vassallaggio ha il suo contratto (l'azione «dovuto», D306); un'organizzazione i suoi avvisi (D302)
  const contratto = di.tipo === "vassallaggio";
  const fai = async <T,>(fn: () => Promise<T>, fatto?: string) => {
    const x = await run(fn);
    if (x !== undefined) { onCambiato(); if (fatto) toast("REGNI", [fatto]); }
    return x !== undefined;
  };
  async function registra(i: Innesco) {
    const nota = window.prompt(`Registrare «${i.testo || "l'innesco"}» (${i.scattato} ${i.scattato === 1 ? "volta" : "volte"})? Una nota per la storia (facoltativa):`, "");
    if (nota == null) return;
    const x = await run(() => inneschiApi.registra(i.id, nota.trim()));
    if (x) {
      onCambiato();
      toast("REGNI", [`Registrato (${x.scatti} ${x.scatti === 1 ? "volta" : "volte"}).`,
        ...(x.dovuto ? [`${x.dovuto.vassallo.nome} deve a ${x.dovuto.signore.nome}: ${x.dovuto.totale} ${x.dovuto.misura}. Dallo tu: il programma non sposta niente.`] : []),
        ...(x.innesco.missione ? [`Missione proposta: «${x.innesco.missione.titolo}».`] : [])]);
    }
  }
  return (
    <div className="mi-blocco">
      {inneschi.length === 0 && aperto !== "nuovo" && <p className="small muted">{contratto ? "Nessun contratto: che cosa deve il vassallo, quanto e ogni quanto (D306)." : "Nessun innesco."}</p>}
      {inneschi.length > 0 && (
        <ul className="rg-righe">
          {inneschi.map((i) => (
            <li key={i.id} className="rg-blocco">
              <ul className="rg-righe">
                <Riga titolo={i.testo || (i.dovuto ? `${i.dovuto.misura}` : "Innesco")} className={i.attivo ? undefined : "rg-finita"}
                  sotto={`${i.attivo ? `prossimo ${quando(i.prossima_ora)}` : "fermo"}${i.ogni_s ? ` · ogni ${testoDurata(i.ogni_s)}` : " · una volta"}`}
                  dettaglio={[i.testo, `Prossimo: ${quando(i.prossima_ora)}`, i.ogni_s ? `Ricorre ogni ${testoDurata(i.ogni_s)}` : "Non ricorre",
                    i.misura ? `Si deve: ${i.percentuale != null ? `${i.percentuale}% del dominio del vassallo` : i.quantita} in ${i.misura.nome}` : "",
                    i.dovuto ? `Dovuto adesso: ${i.dovuto.totale} ${i.dovuto.misura} (${i.dovuto.per_volta} per volta)` : "",
                    i.missione ? `Propone la missione «${i.missione.titolo}»` : ""].filter(Boolean).join("\n")}
                  chips={<>{i.scattato > 0 && <span className="chip warn">scattato{i.scattato > 1 ? ` ×${i.scattato}` : ""}</span>}{i.missione && <span className="chip muted" title={i.missione.titolo}>missione</span>}</>}>
                  {i.scattato > 0 && <button type="button" className="btn primary rg-mini" disabled={busy} onClick={() => registra(i)}>Registra</button>}
                  <button type="button" className="btn ghost rg-mini" disabled={busy} aria-expanded={aperto === i.id} onClick={() => setAperto(aperto === i.id ? null : i.id)}>Modifica</button>
                  <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => fai(() => inneschiApi.modifica(i.id, { attivo: !i.attivo }))}>{i.attivo ? "Ferma" : "Riattiva"}</button>
                  <button type="button" className="btn ghost icon" aria-label="Elimina l'innesco" title="Elimina" disabled={busy}
                    onClick={() => { if (window.confirm("Eliminare l'innesco?")) fai(() => inneschiApi.elimina(i.id), "Innesco eliminato."); }}>✕</button>
                </Riga>
              </ul>
              {aperto === i.id && <InnescoForm i={i} dati={dati} contratto={contratto} busy={busy} onAnnulla={() => setAperto(null)}
                onSalva={async (b) => { if (await fai(() => inneschiApi.modifica(i.id, b), "Innesco salvato.")) setAperto(null); }} />}
            </li>
          ))}
        </ul>
      )}
      {aperto === "nuovo"
        ? <InnescoForm dati={dati} contratto={contratto} busy={busy} onAnnulla={() => setAperto(null)}
            onSalva={async (b) => { if (await fai(() => inneschiApi.crea({ ...b, azione: contratto ? "dovuto" : "avviso", proprietario: { tipo: di.tipo, id: di.id } }), contratto ? "Contratto aggiunto." : "Innesco creato.")) setAperto(null); }} />
        : <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setAperto("nuovo")}>{contratto ? "+ Contratto" : "+ Innesco"}</button></div>}
    </div>
  );
}

function InnescoForm({ i, dati, contratto, busy, onSalva, onAnnulla }: {
  i?: Innesco; dati: Dati; contratto: boolean; busy: boolean; onSalva: (b: InnescoCorpo) => void; onAnnulla: () => void;
}) {
  const [testo, setTesto] = useState(i?.testo ?? "");
  const [modo, setModo] = useState<"fra" | "il" | "ricorre">(i ? "il" : "ricorre");
  const [tra, setTra] = useState<number | null | undefined>(null);
  const [giorno, setGiorno] = useState(i ? String(giornoDi(i.prossima_ora)) : "");
  const [ora, setOra] = useState(i ? oraDi(i.prossima_ora) : "00:00");
  const [ogni, setOgni] = useState<number | null | undefined>(i?.ogni_s ?? null);
  const [missione, setMissione] = useState<number | null>(i?.missione?.id ?? null);
  const [misura, setMisura] = useState<number | null>(i?.misura?.id ?? null);
  const [come, setCome] = useState<"percentuale" | "quantita">(i?.quantita != null ? "quantita" : "percentuale");
  const [quanto, setQuanto] = useState(i ? String(i.percentuale ?? i.quantita ?? "") : "");
  const assoluta = modo === "il" ? secondiOrologio(giorno, ora) : null;
  const q = numero(quanto);
  const errore = ogni === undefined ? "La ricorrenza non è valida."
    : modo === "fra" && !tra ? "Fra quanto scatta?"
    : modo === "il" && assoluta == null ? "Giorno e ora non sono validi."
    : modo === "ricorre" && !ogni ? "Senza un'ora serve una ricorrenza: scatta alla prima."
    : contratto && (misura == null || q == null || q === undefined || q < 0) ? "Il contratto dice che cosa (una misura) e quanto (un numero non negativo)."
    : "";
  function salva() {
    const b: InnescoCorpo = { testo: testo.trim(), ogni_s: ogni ?? null, missione_id: missione };
    if (modo === "fra") b.tra_s = tra ?? null;
    if (modo === "il" && (!i || assoluta !== i.prossima_ora)) b.prossima_ora = assoluta;
    if (contratto) Object.assign(b, { misura_id: misura, percentuale: come === "percentuale" ? q : null, quantita: come === "quantita" ? q : null });
    onSalva(b);
  }
  return (
    <form className="mi-form" onSubmit={(e) => { e.preventDefault(); if (!errore) salva(); }}>
      <label className="field mi-largo"><span className="label">Testo</span>
        <input className="input" value={testo} maxLength={500} placeholder={contratto ? "un tributo in grano…" : "le elezioni del consiglio…"} onChange={(e) => setTesto(e.target.value)} /></label>
      <label className="field"><span className="label">Quando scatta</span>
        <select className="input" value={modo} onChange={(e) => setModo(e.target.value as typeof modo)}>
          {!i && <option value="ricorre">alla prima ricorrenza</option>}
          {!i && <option value="fra">fra…</option>}
          <option value="il">il giorno…</option>
        </select>
      </label>
      {modo === "fra" && <label className="field"><span className="label">Fra</span><DurataLunga valore={null} onChange={setTra} label="Fra quanto" /></label>}
      {modo === "il" && (
        <span className="field"><span className="label">Giorno e ora</span>
          <span className="mi-durata">
            <input className="input num" aria-label="Giorno" inputMode="numeric" value={giorno} onChange={(e) => setGiorno(e.target.value)} />
            <input className="input mi-ora" aria-label="Ora" value={ora} onChange={(e) => setOra(e.target.value)} />
          </span>
        </span>
      )}
      <label className="field"><span className="label" title="Vuota = una volta sola">Ogni</span><DurataLunga valore={i?.ogni_s ?? null} onChange={setOgni} placeholder="una volta" label="Ricorrenza" /></label>
      <label className="field"><span className="label" title="D302: l'avviso la propone; aprirla è un gesto del Master">Missione da proporre</span>
        <SceltaId opzioni={dati.missioni.map((m) => ({ id: m.id, nome: m.titolo }))} value={missione} onChange={setMissione} vuota="Nessuna" label="Missione" />
      </label>
      {contratto && (
        <>
          <label className="field"><span className="label">Che cosa si deve</span>
            <SceltaId opzioni={pezziDi(dati, "misura", misura)} value={misura} onChange={setMisura} label="Misura" /></label>
          <span className="field"><span className="label" title="D306: la percentuale si calcola sul dominio del vassallo">Quanto</span>
            <span className="mi-durata">
              <input className="input num" aria-label="Quanto" inputMode="decimal" value={quanto} onChange={(e) => setQuanto(e.target.value)} />
              <select className="input" aria-label="Come" value={come} onChange={(e) => setCome(e.target.value as typeof come)}>
                <option value="percentuale">% del dominio</option><option value="quantita">quantità</option>
              </select>
            </span>
          </span>
        </>
      )}
      <div className="row mi-largo">
        <button type="button" className="btn ghost" onClick={onAnnulla}>Annulla</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="submit" className="btn primary" disabled={busy || !!errore}>{i ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}
