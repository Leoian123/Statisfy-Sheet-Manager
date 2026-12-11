/* Gli avvisi dei regni per il Master (D301, D302): un mandato scaduto, chi siede morto, un seggio rimasto vuoto (con
   la proposta di successione), un innesco scattato (con il dovuto di un vassallaggio), una relazione cominciata o
   finita da vedere. Calcolati dal server in lettura; qui una riga per avviso, il dettaglio al passaggio del mouse, e
   i gesti brevi (vista, registra). Sulla plancia un blocco discreto che si aggiorna da solo. */
import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { inneschiApi } from "../../api/inneschi";
import { regniApi, type AvvisoRegno } from "../../api/regni";
import { chiediTesto } from "../../lib/conferma";
import { ordinaAvvisiRegni } from "../../lib/regniMaster";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";
import { useAzione } from "./Comuni";
import "../../styles/missioni.css";
import "../../styles/regniMaster.css";

const CHIP: Record<AvvisoRegno["tipo"], { t: string; c: string }> = {
  occupante_morto: { t: "successione", c: "bad" }, mandato_scaduto: { t: "mandato", c: "warn" }, seggio_vacante: { t: "seggio vuoto", c: "warn" },
  innesco: { t: "innesco", c: "violet" }, relazione: { t: "relazione", c: "muted" },
};

/** Gli avvisi; `plancia` = il blocco compatto della plancia del Master. `onFatto` dopo un gesto (la pagina si rilegge). */
export function AvvisiRegni({ plancia, onFatto }: { plancia?: boolean; onFatto?: () => void }) {
  const [avvisi, setAvvisi] = useState<AvvisoRegno[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { busy, run, toast } = useAzione();
  const carica = useCallback(async () => {
    try { setAvvisi(await regniApi.avvisi()); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, []);
  usePolling(carica, 30000, [carica], true);
  const fatto = async () => { await carica(); onFatto?.(); };

  async function registra(a: AvvisoRegno) {
    if (a.innesco_id == null) return;
    const nota = await chiediTesto("Registrare l'innesco nella storia? Una nota (facoltativa):", "");
    if (nota == null) return;
    const x = await run(() => inneschiApi.registra(a.innesco_id as number, nota.trim()));
    if (x) {
      toast("REGNI", [`Registrato (${x.scatti} ${x.scatti === 1 ? "volta" : "volte"}).`, ...(x.dovuto ? ["Il dovuto lo dai tu: il programma non sposta niente."] : [])]);
      fatto();
    }
  }
  async function vista(a: AvvisoRegno) {
    if (a.relazione_id == null) return;
    if (await run(() => regniApi.modificaRelazione(a.relazione_id as number, { vista: true }))) fatto();
  }

  const righe = ordinaAvvisiRegni(avvisi ?? []);
  const elenco = (
    <>
      <InlineError message={err} />
      {!avvisi ? (!err && <Loading />) : righe.length === 0 ? <p className="small muted">Nessun avviso dei regni.</p> : (
        <ul className="rg-avvisi scroll-y">
          {righe.map((a, i) => {
            const s = a.successione;
            const dettaglio = [a.testo, s && s.candidati.length ? `Candidati: ${s.candidati.map((c) => c.nome).join(", ")}` : ""].filter(Boolean).join("\n");
            return (
              <li key={`${a.tipo}-${a.seggio_id ?? a.innesco_id ?? a.relazione_id ?? i}`} className={`mi-avv rg-avv-${CHIP[a.tipo].c}`} title={dettaglio}>
                <span className={`chip ${CHIP[a.tipo].c}`}>{CHIP[a.tipo].t}</span>
                <span className="small rg-taglia">{a.testo}</span>
                <span className="mi-avv-act">
                  {a.tipo === "innesco" && <button type="button" className="btn primary rg-mini" disabled={busy} onClick={() => registra(a)}>Registra</button>}
                  {a.tipo === "relazione" && <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => vista(a)}>Vista</button>}
                  {a.regno_id != null && <Link className="btn ghost rg-mini" to={`/master/regni?r=${a.regno_id}`} title={a.seggio_id != null ? "Apri il regno: «Insedia» nel seggio" : "Apri il regno"}>Apri</Link>}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
  if (!plancia) return elenco;
  return (
    <section className="win pl-sec rg-plancia" data-sec="altro" aria-labelledby="pl-rg">
      <header className="win-h" id="pl-rg">Regni
        <span className="spacer" />
        {righe.length > 0 && <span className="chip warn" title="Avvisi dei regni da decidere">{righe.length}</span>}
        <Link className="btn ghost rg-mini" to="/master/regni">Apri i regni</Link>
      </header>
      <div className="win-b">{elenco}</div>
    </section>
  );
}
