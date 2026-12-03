/* Catalogo → Etichette (solo Master, D368). Un'etichetta («Proiettile», «Arma») è una voce del catalogo: nome, altri
   nomi e descrizione. Una meccanica la indica per id (fra le etichette dell'abilità, nel rider, citata con #): se la
   rinomini, ogni abilità la segue, e il nome di prima resta un altro nome. Nasce qui oppure al volo dall'editor delle
   meccaniche, come abbozzo («Da completare»). Le sfere e gli dei usati come etichette restano le loro voci. */
import { useState } from "react";
import { catalogoApi, type EtichettaDef, type SezEtichette } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";

const TITOLO = "Etichette";

export function Etichette() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.etichette);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.etichette.find((e) => e.id === scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.etichette} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova etichetta" chipAbbozzo
              vuoto="Nessuna etichetta: nascono qui oppure scrivendone una nell'editor delle meccaniche."
              altro={(e) => [e.descrizione]}
              riga={(e) => ({ sotto: e.alias.length ? `anche ${e.alias.join(", ")}` : "", dettaglio: e.descrizione || e.nome })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `e${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} etichetta={aperta} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} />
          : (
            <Win title="Scheda dell'etichetta">
              <p className="small muted">Scegli un'etichetta dall'elenco, oppure creane una nuova.</p>
              <p className="hint">Un'abilità con un'etichetta riceve gli effetti agganciati a quell'etichetta (rider) e fa scattare ciò che aspetta «un'abilità con #etichetta». Le abilità la indicano per id: rinominarla non rompe nulla.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ etichetta, busy, errore, fai, chiudi, creata, nuova }: {
  etichetta: EtichettaDef | null; busy: boolean; errore: string | null; fai: Fai<SezEtichette>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: etichetta?.nome ?? "", descrizione: etichetta?.descrizione ?? "", alias: (etichetta?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("etichette", etichetta?.id ?? "nuova", m, setM);
  const guasto = !m.nome.trim() ? "Dai un nome all'etichetta." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, alias: elencoAlias(m.alias) };
    const r = await fai(() => (etichetta ? catalogoApi.modificaEtichetta(etichetta.id, corpo) : catalogoApi.creaEtichetta(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [etichetta ? `«${corpo.nome}» aggiornata: le abilità la indicano per id e la seguono.` : `«${corpo.nome}» è nel catalogo.`], { gold: !etichetta });
    if (poi) nuova();
    else if (!etichetta && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={etichetta ? `Scheda · ${etichetta.nome}` : "Nuova etichetta"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo title="Se lo cambi, le abilità la seguono (per id) e il nome di prima resta un altro nome">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo title="Che cosa indica l'etichetta (a parole): solo da leggere">
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {etichetta?.abbozzo && <p className="hint ab-largo">Nata al volo da un nome scritto: salvandola diventa definita.</p>}
        <Azioni esiste={!!etichetta} archiviata={!!etichetta?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onArchivia={() => etichetta && fai(() => catalogoApi.archiviaEtichetta(etichetta.id, !etichetta.archiviata))} />
      </form>
    </Scheda>
  );
}
