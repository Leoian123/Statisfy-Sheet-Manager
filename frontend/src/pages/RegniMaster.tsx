/* Campagna → Regni (solo Master, D289–D326): il passo 2 dei regni. In alto gli avvisi (successioni, inneschi scattati,
   relazioni da vedere); sotto cinque viste: i regni con i loro pezzi, seggi, relazioni, inneschi, dominio e storia;
   i possedimenti per titolare con il dominio; i vassallaggi con il contratto; i pezzi del catalogo con la moneta di
   conto; la storia di tutti; «Alla creazione» (D489, D490): da quali regni si parte e gli avvisi per le combinazioni. Solo client delle rotte `/api/regni`: le regole sono del server.
   `?vista=` sceglie la vista; `?r=<id>` apre un regno; `?tit=regno:3&p=<id>` un titolare e un suo possedimento. */
import { useSearchParams } from "react-router-dom";
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { regniApi, type Evento } from "../api/regni";
import { Elenco as ElencoVoci } from "../components/catalogo/Comuni";
import { AvvisiRegni } from "../components/regni/Avvisi";
import { AllaCreazioneVista } from "../components/regni/AvvisiCombinazione";
import { PezziVista } from "../components/regni/Catalogo";
import { Storia, useDati } from "../components/regni/Comuni";
import { PossedimentiVista } from "../components/regni/Possedimenti";
import { TerreniVista } from "../components/regni/Terreni";
import { NuovoRegno, SchedaRegno } from "../components/regni/Regno";
import { VassallaggiVista } from "../components/regni/Vassallaggi";
import { InlineError, Loading } from "../components/Status";
import { Tabs } from "../components/Tabs";
import { Win } from "../components/Win";
import "../styles/abilita.css";
import "../styles/missioni.css";
import "../styles/regniMaster.css";
import "../styles/routine.css";
import { useGuardaCome } from "../lib/guardaCome";
import { Regni } from "./Regni";

type Vista = "regni" | "creazione" | "possedimenti" | "terreni" | "vassallaggi" | "pezzi" | "storia";
const VISTE: Vista[] = ["regni", "creazione", "possedimenti", "terreni", "vassallaggi", "pezzi", "storia"];

/** D354 passo 5: il Master che «guarda come» un PG vede i regni come li vede lui (la pagina del giocatore). */
export function RegniMaster() {
  const guarda = useGuardaCome();
  return guarda != null ? <Regni /> : <RegniEditor />;
}

function RegniEditor() {
  const [cerca, setCerca] = useSearchParams();
  const { dati, errore, ricarica } = useDati();
  const v = cerca.get("vista");
  const vista: Vista = VISTE.includes(v as Vista) ? (v as Vista) : "regni";
  const r = cerca.get("r") === "nuovo" ? "nuovo" : Number(cerca.get("r")) || null;
  const tit = cerca.get("tit") ?? "";
  const pRaw = cerca.get("p");
  const p = pRaw === "nuovo" ? "nuovo" : Number(pRaw) || null;
  const [nonce, setNonce] = useState(0);  // gli avvisi cambiano con un gesto fatto nella pagina

  const vai = (x: Record<string, string | number | null>) => {
    const q = new URLSearchParams();
    for (const [k, val] of Object.entries(x)) if (val != null && val !== "") q.set(k, String(val));
    setCerca(q, { replace: true });
  };
  const cambiato = () => { ricarica(); setNonce((n) => n + 1); };

  if (!dati) return <Win title="Regni">{errore ? <InlineError message={errore} /> : <Loading />}</Win>;
  const attivi = dati.regni.filter((x) => !x.archiviato).length;

  return (
    <div className="rg-pagina">
      <Win title="Avvisi dei regni" className="rg-avvisi-win">
        <AvvisiRegni key={nonce} onFatto={cambiato} />
      </Win>
      <Tabs<Vista> label="Sezione dei regni" active={vista} onChange={(k) => vai({ vista: k === "regni" ? null : k })}
        tabs={[
          { key: "regni", label: "Regni", count: attivi },
          { key: "creazione", label: "Alla creazione" },
          { key: "possedimenti", label: "Possedimenti" },
          { key: "terreni", label: "Terreni di caccia" },
          { key: "vassallaggi", label: "Vassallaggi" },
          { key: "pezzi", label: "Pezzi e moneta" },
          { key: "storia", label: "Storia" },
        ]}>
        {vista === "regni" && (
          <div className="ab-pagina mi-pagina">
            <div className="ab-lato">
              <ElencoVoci titolo="Regni" scelta={r === "nuovo" ? "nuova" : r} onScegli={(id) => vai({ r: id })} onNuova={() => vai({ r: "nuovo" })} nuova="Nuovo regno"
                voci={dati.regni.map((x) => ({ ...x, archiviata: x.archiviato }))}
                vuoto="Nessun regno. Creane uno: nasce senza pezzi, si compone dopo."
                altro={(x) => [x.descrizione, x.forma_governo?.nome, x.chiave]}
                riga={(x) => {
                  const siede = x.seggi.find((s) => s.occupante)?.occupante?.nome;
                  return {
                    sotto: [x.forma_governo?.nome ?? "senza governo", x.baratto ? "baratto" : x.moneta?.nome, siede].filter(Boolean).join(" · "),
                    chips: <>
                      {x.accesso !== "aperto" && <span className={`chip ${x.accesso === "consigliato" ? "gold" : "warn"}`} title={x.accesso === "chiuso" && x.motivo ? `Alla creazione: chiuso (${x.motivo})` : "Alla creazione (D489)"}>{x.accesso}</span>}
                      {x.relazioni.some((y) => !y.vista) && <span className="chip warn" title="Una relazione da vedere">nuova</span>}
                    </>,
                    dettaglio: [x.descrizione, x.opportunita ? `Opportunità: ${x.opportunita}` : "",
                      x.popoli.length ? `Popoli: ${x.popoli.map((y) => `${y.nome} ${y.quota}`).join(", ")}` : "",
                      x.culto ? `Culto maggioritario: ${x.culto.nome}` : "",
                      x.seggi.length ? `Seggi: ${x.seggi.map((s) => `${s.nome}${s.occupante ? ` (${s.occupante.nome})` : " (vuoto)"}`).join(", ")}` : "",
                      x.capitale ? `Capitale: ${x.capitale.nome}` : ""].filter(Boolean).join("\n") || x.nome,
                  };
                }} />
            </div>
            <div className="ab-lato">
              {r === "nuovo"
                ? <Win title="Nuovo regno" right={<button className="btn ghost icon" type="button" aria-label="Chiudi" title="Chiudi" onClick={() => vai({})}>✕</button>}>
                    <NuovoRegno onCreato={(id) => { ricarica(); vai({ r: id }); }} />
                  </Win>
                : r != null
                  ? <SchedaRegno key={r} id={r} dati={dati} onCambiato={cambiato} chiudi={() => vai({})} />
                  : (
                    <Win title="Scheda del regno">
                      <p className="small muted">Scegli un regno dall'elenco, oppure creane uno nuovo.</p>
                      <p className="hint">Un regno è una composizione di pezzi: governo, moneta, popoli e culti, mercato, seggi, relazioni, possedimenti. Cambiarlo è cambiare un pezzo. Un regno che sparisce si archivia: la storia resta.</p>
                    </Win>
                  )}
            </div>
          </div>
        )}
        {vista === "creazione" && <AllaCreazioneVista dati={dati} onApri={(id) => vai({ r: id })} onCambiato={ricarica} />}
        {vista === "possedimenti" && (
          <PossedimentiVista dati={dati} tit={tit} pid={p} onPezzi={ricarica} onTit={(k) => vai({ vista, tit: k })} onApri={(x) => vai({ vista, tit, p: x })} />
        )}
        {vista === "terreni" && <TerreniVista dati={dati} tid={p} onApri={(x) => vai({ vista, p: x })} />}
        {vista === "vassallaggi" && <VassallaggiVista dati={dati} onCambiato={cambiato} />}
        {vista === "pezzi" && <PezziVista dati={dati} onCambiato={ricarica} />}
        {vista === "storia" && <StoriaVista dati={dati} />}
      </Tabs>
    </div>
  );
}

/** La storia di tutti i regni (D296, D301), filtrabile per regno. */
function StoriaVista({ dati }: { dati: NonNullable<ReturnType<typeof useDati>["dati"]> }) {
  const [regno, setRegno] = useState<number | null>(null);
  const [eventi, setEventi] = useState<Evento[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setEventi(null);
    regniApi.storia(regno != null ? { regno_id: regno } : {}).then((x) => { setEventi(x); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, [regno]);
  return (
    <Win title="Storia dei regni" right={
      <select className="input rg-corto" aria-label="Regno" value={regno ?? ""} onChange={(e) => setRegno(e.target.value ? Number(e.target.value) : null)}>
        <option value="">Tutti i regni</option>
        {dati.regni.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
      </select>
    }>
      <InlineError message={err} />
      {eventi ? <div className="rg-storia-tutta"><Storia eventi={eventi} /></div> : !err && <Loading />}
      <p className="hint">Passaggi di mano, insediamenti, inneschi registrati: dal più recente. L'ora è quella dell'orologio della campagna.</p>
    </Win>
  );
}
