/* Catalogo → Bestiario (solo Master). Una specie è una voce del catalogo: bastano id e nome. Gli esemplari che
   entrano negli scontri la indicano per id. Una specie nata da un nome scritto in un incontro è un «abbozzo». */
import { useState } from "react";
import { catalogoApi, type CreaturaDef, type SezBestiario } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { dettaglioCreatura, elencoAlias, numero } from "../../lib/catalogo";

const TITOLO = "Bestiario";

export function Bestiario() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.creature);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.creature.find((c) => c.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.creature} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova creatura"
              vuoto="Il bestiario è vuoto: crea la prima specie, oppure aggiungi una creatura a un incontro e la ritrovi qui."
              altro={(c) => [c.descrizione, c.rarita_nome]}
              riga={(c) => ({
                sotto: [c.livello_base != null && `Lv ${c.livello_base}`, c.rarita_nome, `${c.esemplari} ${c.esemplari === 1 ? "esemplare" : "esemplari"}`].filter(Boolean).join(" · "),
                chips: c.abbozzo && <span className="chip warn ab-chip" title="Nata da un nome scritto in un incontro: non ancora curata">abbozzo</span>,
                dettaglio: dettaglioCreatura(c),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `c${aperta.id}-${aperta.stato}` : "nuova"} dati={dati} creatura={aperta} busy={busy} errore={error} fai={fai}
                    chiudi={() => setScelta(null)} creata={setScelta} />
          : (
            <Win title="Scheda della creatura">
              <p className="small muted">Scegli una specie dall'elenco, oppure creane una nuova. Quando in un incontro scrivi il nome di una creatura che non c'è, nasce qui come abbozzo.</p>
              <p className="hint">Livello e rarità della specie sono il punto di partenza: quelli scritti nella riga di un incontro restano dell'esemplare.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, creatura, busy, errore, fai, chiudi, creata }: {
  dati: SezBestiario; creatura: CreaturaDef | null; busy: boolean; errore: string | null; fai: Fai<SezBestiario>;
  chiudi: () => void; creata: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: creatura?.nome ?? "", descrizione: creatura?.descrizione ?? "", livello: creatura?.livello_base == null ? "" : String(creatura.livello_base),
    rarita: creatura?.rarita ?? "", alias: (creatura?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const livello = numero(m.livello);
  const guasto = !m.nome.trim() ? "Dai un nome alla specie."
    : livello != null && (!Number.isInteger(livello) || livello < 0 || livello > 9999) ? "Il livello di base è un intero da 0 in su, oppure vuoto." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, livello_base: livello, rarita: m.rarita || null, alias: elencoAlias(m.alias) };
    const r = await fai(() => (creatura ? catalogoApi.modificaCreatura(creatura.id, corpo) : catalogoApi.creaCreatura(corpo)));
    if (!r) return;
    toast("CATALOGO", [creatura ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è nel bestiario.`], { gold: !creatura });
    if (!creatura && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={creatura ? `Scheda · ${creatura.nome}` : "Nuova creatura"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" largo>
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Livello di base" title="Vuoto = non ancora definito">
          <input className="input num" inputMode="numeric" value={m.livello} placeholder="non definito" onChange={(e) => set({ livello: e.target.value })} />
        </Campo>
        <Campo label="Rarità" title="Vuota = non ancora definita">
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— non definita —</option>
            {dati.rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {creatura?.abbozzo && <p className="hint ab-largo">È un abbozzo: salvando diventa una voce definita.</p>}
        {creatura && creatura.esemplari > 0 && <p className="hint ab-largo">{creatura.esemplari} {creatura.esemplari === 1 ? "esemplare la indica" : "esemplari la indicano"}: archiviarla non li tocca.</p>}
        <Azioni esiste={!!creatura} archiviata={!!creatura?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => creatura && fai(() => catalogoApi.archiviaCreatura(creatura.id, !creatura.archiviata))} />
      </form>
    </Scheda>
  );
}
