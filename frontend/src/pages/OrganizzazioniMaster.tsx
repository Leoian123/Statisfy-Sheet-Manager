/* Campagna → Organizzazioni (solo Master, D329–D336): il passo 2 delle organizzazioni e della reputazione. Tre viste:
   le organizzazioni di ogni tipo (regni, party, associazioni, gilde, casati) con dati, ranghi, membri e requisiti; i
   tipi con i loro flag e requisiti; la reputazione (le righe di un PG con rettifica e storia, gli inneschi, le scale).
   I regni restano composti in Campagna → Regni: da qui un collegamento. Solo client delle rotte
   `/api/organizzazioni` e `/api/reputazione`: le regole sono del server.
   `?vista=` sceglie la vista; `?o=<id>` apre un'organizzazione (`nuova` per crearne una); `?tipo=<id>` filtra per
   tipo; `?pg=<id>` sceglie il PG della reputazione. */
import { useSearchParams } from "react-router-dom";
import { Elenco as ElencoVoci } from "../components/catalogo/Comuni";
import { useDatiOrg } from "../components/organizzazioni/Comuni";
import { NuovaOrganizzazione, SchedaOrganizzazione } from "../components/organizzazioni/Organizzazione";
import { ReputazioneVista } from "../components/organizzazioni/Reputazione";
import { TipiVista } from "../components/organizzazioni/Tipi";
import { InlineError, Loading } from "../components/Status";
import { Tabs } from "../components/Tabs";
import { Win } from "../components/Win";
import { perTipo, testoFlag } from "../lib/organizzazioniMaster";
import "../styles/abilita.css";
import "../styles/missioni.css";
import "../styles/regniMaster.css";
import "../styles/organizzazioniMaster.css";

type Vista = "organizzazioni" | "tipi" | "reputazione";
const VISTE: Vista[] = ["organizzazioni", "tipi", "reputazione"];

export function OrganizzazioniMaster() {
  const [cerca, setCerca] = useSearchParams();
  const { dati, errore, ricarica } = useDatiOrg();
  const v = cerca.get("vista");
  const vista: Vista = VISTE.includes(v as Vista) ? (v as Vista) : "organizzazioni";
  const o = cerca.get("o") === "nuova" ? "nuova" : Number(cerca.get("o")) || null;
  const tipo = Number(cerca.get("tipo")) || null;
  const pg = Number(cerca.get("pg")) || null;

  const vai = (x: Record<string, string | number | null>) => {
    const q = new URLSearchParams();
    for (const [k, val] of Object.entries(x)) if (val != null && val !== "") q.set(k, String(val));
    setCerca(q, { replace: true });
  };

  if (!dati) return <Win title="Organizzazioni">{errore ? <InlineError message={errore} /> : <Loading />}</Win>;
  const attive = dati.organizzazioni.filter((x) => !x.archiviata);
  // l'elenco per tipo: nell'ordine dei tipi, poi per nome
  const ordinate = perTipo(dati.organizzazioni, dati.tipi).flatMap((g) => g.org);
  const tipoDi = (id: number) => dati.tipi.find((t) => t.id === id);

  return (
    <div className="rg-pagina">
      <Tabs<Vista> label="Sezione delle organizzazioni" active={vista} onChange={(k) => vai({ vista: k === "organizzazioni" ? null : k })}
        tabs={[
          { key: "organizzazioni", label: "Organizzazioni", count: attive.length },
          { key: "tipi", label: "Tipi" },
          { key: "reputazione", label: "Reputazione" },
        ]}>
        {vista === "organizzazioni" && (
          <div className="ab-pagina mi-pagina">
            <div className="ab-lato">
              <ElencoVoci titolo="Organizzazioni" scelta={o} onScegli={(id) => vai({ o: id, tipo })} onNuova={() => vai({ o: "nuova", tipo })} nuova="Nuova"
                voci={ordinate.map((x) => ({ ...x, alias: [] }))}
                mostra={tipo != null ? (x) => x.tipo.id === tipo : undefined}
                filtri={(
                  <select className="input og-filtro" aria-label="Tipo" value={tipo ?? ""} onChange={(e) => vai({ o, tipo: e.target.value || null })}>
                    <option value="">Tutti i tipi</option>
                    {dati.tipi.filter((t) => !t.archiviato).map((t) => <option key={t.id} value={t.id}>{t.nome} ({t.organizzazioni})</option>)}
                  </select>
                )}
                vuoto="Nessuna organizzazione. Creane una: nasce senza ranghi né membri."
                altro={(x) => [x.tipo.nome]}
                riga={(x) => ({
                  sotto: x.tipo.nome ?? "",
                  chips: x.tipo.flag.includes("cittadinanza") ? <span className="chip muted" title="Un regno: si compone anche in Campagna → Regni">regno</span> : undefined,
                  dettaglio: [x.nome, `Tipo: ${x.tipo.nome}`, `Flag: ${testoFlag(tipoDi(x.tipo.id)?.flag ?? x.tipo.flag)}`, x.archiviata ? "Archiviata" : ""].filter(Boolean).join("\n"),
                })} />
            </div>
            <div className="ab-lato">
              {o === "nuova"
                ? <NuovaOrganizzazione dati={dati} tipoIniziale={tipo} chiudi={() => vai({ tipo })} onTipoCreato={ricarica} onCreata={(id) => { ricarica(); vai({ o: id, tipo }); }} />
                : o != null
                  ? <SchedaOrganizzazione key={o} id={o} dati={dati} onCambiata={ricarica} chiudi={() => vai({ tipo })} />
                  : (
                    <Win title="Scheda dell'organizzazione">
                      <p className="small muted">Scegli un'organizzazione dall'elenco, oppure creane una nuova.</p>
                      <p className="hint">Regni, party, associazioni, gilde e casati sono la stessa entità con un tipo (D329). Membri PG, PNG ed esemplari, con un rango; i limiti (esclusiva, requisiti, numeri) li applica il programma, il Master può forzare i requisiti (D331).</p>
                    </Win>
                  )}
            </div>
          </div>
        )}
        {vista === "tipi" && <TipiVista dati={dati} onCambiato={ricarica} />}
        {vista === "reputazione" && <ReputazioneVista dati={dati} pg={pg} onPg={(id) => vai({ vista, pg: id })} />}
      </Tabs>
    </div>
  );
}
