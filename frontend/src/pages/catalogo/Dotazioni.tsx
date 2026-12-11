/* Catalogo → Dotazioni (solo Master, D527). Una dotazione è ciò che ogni personaggio ha dalla nascita, qualunque sia
   la sua classe (il kit comune): nome, descrizione e le concessioni di ogni fonte (ConcessioniFonte). */
import { useState } from "react";
import { catalogoApi, type DotazioneDef, type SezDotazioni } from "../../api/catalogo";
import { Attesa, Azioni, Campo, Elenco, Scheda, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniFonte } from "../../components/ConcessioniFonte";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";

const TITOLO = "Dotazioni";

export function Dotazioni() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.dotazioni);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.dotazioni.find((d) => d.id === scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.dotazioni.map((d) => ({ ...d, alias: [] }))} scelta={scelta} onScegli={sc.apri}
              onNuova={() => sc.apri("nuova")} nuova="Nuova dotazione" chipAbbozzo
              vuoto="Nessuna dotazione: i personaggi ricevono solo ciò che dà la loro classe."
              altro={(d) => [d.descrizione]}
              riga={(d) => ({ sotto: "", dettaglio: d.descrizione || d.nome })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `d${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dotazione={aperta} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} />
          : (
            <Win title="Scheda della dotazione">
              <p className="small muted">Scegli una dotazione dall'elenco, oppure creane una nuova.</p>
              <p className="hint">Ogni personaggio la ha dalla nascita, qualunque sia la sua classe. Ciò che si aggiunge arriva anche a chi c'è già.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dotazione, busy, errore, fai, chiudi, creata, nuova }: {
  dotazione: DotazioneDef | null; busy: boolean; errore: string | null; fai: Fai<SezDotazioni>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({ nome: dotazione?.nome ?? "", descrizione: dotazione?.descrizione ?? "" }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("dotazioni", dotazione?.id ?? "nuova", m, setM);
  const guasto = !m.nome.trim() ? "Dai un nome alla dotazione." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null };
    const r = await fai(() => (dotazione ? catalogoApi.modificaDotazione(dotazione.id, corpo) : catalogoApi.creaDotazione(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [dotazione ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è nel catalogo.`], { gold: !dotazione });
    if (poi) nuova();
    else if (!dotazione && r.id != null) creata(r.id);
  }
  async function archivia() {
    if (!dotazione) return;
    const r = await fai(() => catalogoApi.archiviaDotazione(dotazione.id, !dotazione.archiviata));
    if (r?.note?.length) toast("CATALOGO", r.note);
  }

  return (
    <Scheda titolo={dotazione ? `Scheda · ${dotazione.nome}` : "Nuova dotazione"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo title="Se lo cambi, resta la stessa dotazione">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo title="Solo da leggere">
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <Azioni esiste={!!dotazione} archiviata={!!dotazione?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onArchivia={archivia} />
      </form>
      {dotazione
        ? <ConcessioniFonte fonte={{ tipo: "dotazione", id: dotazione.id }} titolo="Ciò che ogni personaggio riceve" />
        : <p className="hint">Ciò che dà si scrive dopo averla salvata.</p>}
    </Scheda>
  );
}
