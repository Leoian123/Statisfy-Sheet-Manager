/* I tipi di organizzazione (D329): pezzi del catalogo con i loro flag (esclusiva, viaggiano insieme, cittadinanza,
   incassa chi chiude) e i requisiti d'ingresso che valgono per tutte le organizzazioni del tipo (D331). */
import { useState } from "react";
import { FLAG_TIPO, organizzazioniApi, type FlagTipo, type TipoOrg } from "../../api/organizzazioni";
import { NOMI_FLAG, testoFlag } from "../../lib/organizzazioniMaster";
import { Riga } from "../regni/Comuni";
import { InlineError } from "../Status";
import { Win } from "../Win";
import { RequisitiEditor, useAzioneOrg, type DatiOrg } from "./Comuni";

export function TipiVista({ dati, onCambiato }: { dati: DatiOrg; onCambiato: () => void }) {
  const [aperto, setAperto] = useState<number | "nuovo" | null>(null);
  const [archiviati, setArchiviati] = useState(false);
  const tipi = dati.tipi.filter((t) => archiviati || !t.archiviato);
  return (
    <Win title="Tipi di organizzazione" right={<span className="row">
      <label className="small mi-check"><input type="checkbox" checked={archiviati} onChange={(e) => setArchiviati(e.target.checked)} /> archiviati</label>
      <button type="button" className="btn primary" onClick={() => setAperto("nuovo")}>Nuovo tipo</button></span>}>
      {aperto === "nuovo" && <TipoForm dati={dati} onFatto={() => { onCambiato(); setAperto(null); }} onAnnulla={() => setAperto(null)} />}
      <ul className="rg-righe rg-lunga scroll-y">
        {tipi.map((t) => (
          <li key={t.id} className={`rg-blocco${aperto === t.id ? " aperta" : ""}`}>
            <ul className="rg-righe">
              <Riga titolo={t.nome} className={t.archiviato ? "rg-finita" : undefined}
                sotto={`${testoFlag(t.flag)} · ${t.organizzazioni} ${t.organizzazioni === 1 ? "organizzazione" : "organizzazioni"}`}
                dettaglio={[t.nome, t.descrizione ?? "", ...t.flag.map((f) => `${NOMI_FLAG[f].nome}: ${NOMI_FLAG[f].spiega}`),
                  t.requisiti.length ? `Requisiti: ${t.requisiti.map((q) => q.testo).join(", ")}` : "Nessun requisito d'ingresso"].filter(Boolean).join("\n")}
                chips={t.requisiti.length > 0 ? <span className="chip muted" title={t.requisiti.map((q) => q.testo).join("\n")}>{t.requisiti.length} req.</span> : undefined}>
                <button type="button" className="btn ghost rg-mini" aria-expanded={aperto === t.id} onClick={() => setAperto(aperto === t.id ? null : t.id)}>Modifica</button>
              </Riga>
            </ul>
            {aperto === t.id && <TipoForm key={t.id} t={t} dati={dati} onFatto={onCambiato} onAnnulla={() => setAperto(null)} />}
          </li>
        ))}
      </ul>
      <p className="hint">Un tipo è un pezzo: ciò che un tipo non ha è un pezzo che manca, non un caso speciale (D329). Un tipo archiviato non si propone più per le organizzazioni nuove.</p>
    </Win>
  );
}

function TipoForm({ t, dati, onFatto, onAnnulla }: { t?: TipoOrg; dati: DatiOrg; onFatto: () => void; onAnnulla: () => void }) {
  const { busy, run, toast, errore } = useAzioneOrg();
  const [nome, setNome] = useState(t?.nome ?? "");
  const [descrizione, setDescrizione] = useState(t?.descrizione ?? "");
  const [flag, setFlag] = useState<FlagTipo[]>(t?.flag ?? []);
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim()) return;
    const b = { nome: nome.trim(), descrizione: descrizione.trim() || null, flag };
    const x = await run(() => (t ? organizzazioniApi.modificaTipo(t.id, b) : organizzazioniApi.creaTipo(b)));
    if (x) { onFatto(); toast("ORGANIZZAZIONI", [t ? "Tipo salvato." : "Tipo creato."]); }
  }
  async function archivia() {
    if (!t) return;
    const x = await run(() => organizzazioniApi.modificaTipo(t.id, { archiviato: !t.archiviato }));
    if (x) onFatto();
  }
  const regni = dati.organizzazioni.filter((o) => o.tipo.flag.includes("cittadinanza") && !o.archiviata).map((o) => ({ id: o.id, nome: o.nome }));
  return (
    <div className="og-tipo-form">
      <form className="mi-form" onSubmit={salva}>
        <label className="field"><span className="label">Nome</span>
          <input className="input" maxLength={120} value={nome} disabled={busy} autoFocus={!t} onChange={(e) => setNome(e.target.value)} /></label>
        <label className="field mi-largo"><span className="label">Descrizione</span>
          <textarea className="input" rows={2} maxLength={4000} value={descrizione} disabled={busy} onChange={(e) => setDescrizione(e.target.value)} /></label>
        <fieldset className="mi-largo mi-fs">
          <legend className="label">Flag</legend>
          <div className="mi-chips">
            {FLAG_TIPO.map((f) => (
              <label key={f} className={`chip ${flag.includes(f) ? "violet" : "muted"} mi-check`} title={NOMI_FLAG[f].spiega}>
                <input type="checkbox" checked={flag.includes(f)} disabled={busy} onChange={(e) => setFlag(e.target.checked ? [...flag, f] : flag.filter((x) => x !== f))} /> {NOMI_FLAG[f].nome}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="row mi-largo">
          {t && <button type="button" className="btn ghost" disabled={busy} onClick={archivia}>{t.archiviato ? "Riattiva" : "Archivia"}</button>}
          <InlineError message={errore} />
          <span className="spacer" />
          <button type="button" className="btn ghost" onClick={onAnnulla}>Chiudi</button>
          <button type="submit" className="btn primary" disabled={busy || !nome.trim()}>{t ? "Salva" : "Crea"}</button>
        </div>
      </form>
      {t && (
        <div className="og-req-tipo">
          <span className="label" title="Valgono per ogni organizzazione del tipo, insieme ai suoi (D331)">Requisiti d'ingresso del tipo</span>
          <RequisitiEditor iniziali={t.requisiti} voci={dati.voci} regni={regni} busy={busy}
            onSalva={async (righe) => { const x = await run(() => organizzazioniApi.requisitiTipo(t.id, righe)); if (x) { onFatto(); toast("ORGANIZZAZIONI", ["Requisiti del tipo salvati."]); } }} />
        </div>
      )}
    </div>
  );
}
