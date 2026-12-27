/* Aprire un lavoro: chi, quale progetto, e se rielabora quale delle sue copie. Il Master sceglie fra tutti; chi lavora parte
   da un progetto che conosce, già scelto. */
import { useEffect, useState, type ReactNode } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type SezLavori, type Versione } from "../../api/lavoro";
import { oggettiApi, type IstanzeDi } from "../../api/oggetti";
import { altriPortatori, chiavePortatore, daChiave } from "../../lib/oggetti";
import { copieMateriali, mancanoAncora, type MaterialeDaAvere, type SceltaMateriali } from "../../lib/lavoro";
import type { RifPortatore } from "../../lib/portatori";
import { Finestra, ScegliPortatore, usePortatori } from "../oggetti/GestioneOggetti";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { Luogo, type LuogoLavoro } from "./Luogo";
import { Materiali } from "./Materiali";

export function ApriLavoro({ chi, progetti, fisso, bottone = false, materiali = [], copie, cerca = null, luogo: dove = null, smonta = false, versione, guasto: altro = "", children, chiudi, onAperto }: { /** D718: l'oggetto si perde */ smonta?: boolean; /** D671: la versione che si cerca, con che cosa manca per sceglierla e i suoi campi */ versione?: Versione; guasto?: string; children?: ReactNode; chi?: RifPortatore; progetti: SezLavori["progetti"]; fisso?: number; bottone?: boolean; materiali?: MaterialeDaAvere[]; /** D716: le sole copie su cui si può; l'oggetto che si va a raccogliere */ copie?: number[]; cerca?: number | null; luogo?: number | null; chiudi: () => void; onAperto: (id: number) => void }) {
  const toast = useToast();
  const { tutti } = usePortatori();
  const [k, setK] = useState(chi ? chiavePortatore(chi) : "");
  const [pr, setPr] = useState(fisso ? String(fisso) : "");
  const [copia, setCopia] = useState("");
  const [borsa, setBorsa] = useState<IstanzeDi | null>(null);
  const [scelta, setScelta] = useState<SceltaMateriali>({});
  const [luogo, setLuogo] = useState<number | null>(dove);
  const [luoghi, setLuoghi] = useState<LuogoLavoro[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const progetto = progetti.find((p) => String(p.id) === pr);
  const rielabora = !!progetto?.rielabora;
  useEffect(() => {
    const p = daChiave(k);
    setCopia(""); setBorsa(null);
    if (!p || !rielabora) return;
    let vivo = true;
    oggettiApi.istanze(p.tipo, p.id).then((r) => { if (vivo) setBorsa(r); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [k, rielabora]);
  useEffect(() => {
    const p = daChiave(k);
    if (!p) return;
    let vivo = true;
    lavoroApi.saFare(p).then((r) => { if (vivo) setLuoghi(r.luoghi); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [k]);
  const qui = cerca != null ? luoghi.filter((x) => x.produce.includes(cerca)) : luoghi;
  const guasto = altro ? altro : !k ? "Scegli chi lavora." : !progetto ? "Scegli il progetto." : rielabora && !copia ? `Scegli l'oggetto da ${smonta ? "smontare" : "rielaborare"}.` : cerca != null && !qui.some((x) => x.id === luogo) ? "Scegli dove si raccoglie." : mancanoAncora(materiali, scelta);
  async function apri() {
    const p = daChiave(k);
    if (guasto || !p) return;
    setBusy(true); setErr(null);
    try {
      const r = await lavoroApi.apri({ portatore: p, progetto_id: Number(pr), istanza_id: rielabora ? Number(copia) : null, possedimento_id: luogo, bottone, versione, copie: copieMateriali(scelta) });
      toast("LAVORO", [...(bottone && smonta ? [] : [bottone ? `Fatto: «${r.lavoro.opera_nome}».` : `«${r.lavoro.nome}» è sul banco di ${r.lavoro.chi.nome}.`]), ...r.note]);
      onAperto(r.lavoro.id);
      chiudi();
    } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  return (
    <Finestra titolo={versione ? `Una versione · ${progetto?.nome ?? ""}` : fisso ? progetto?.nome ?? "" : "Apri un lavoro"} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={apri}>{versione ? "Comincia" : bottone ? "Usa la ricetta" : "Apri"}</button>
    </>}>
      {children}
      {!chi && <div className="field"><label className="label" htmlFor="lv-chi">Chi lavora</label>
        <ScegliPortatore id="lv-chi" value={k} onChange={setK} scelte={tutti ? altriPortatori(tutti) : []} vuoto="— scegli chi lavora —" /></div>}
      {!fisso && <div className="field"><span className="label">Progetto</span>
        <SceltaRicerca label="Progetto" opzioni={progetti.map((p) => ({ value: String(p.id), nome: p.nome }))} value={pr} placeholder="Scegli il progetto…" onChange={setPr} /></div>}
      {progetti.length === 0 && <p className="small muted">Nessun progetto: si scrivono in Catalogo → Progetti.</p>}
      {rielabora && <div className="field"><label className="label" htmlFor="lv-copia">Quale oggetto</label>
        <select className="input" id="lv-copia" value={copia} onChange={(e) => setCopia(e.target.value)}>
          <option value="">— scegli —</option>
          {(borsa?.istanze ?? []).filter((i) => !copie || copie.includes(i.id)).map((i) => <option key={i.id} value={i.id}>{i.nome}{i.quantita > 1 ? ` × ${i.quantita}` : ""}{i.rotta ? " · rotto" : i.durabilita != null ? ` · regge ${i.durabilita} / ${i.durabilita_max}` : ""}</option>)}
        </select></div>}
      <Luogo luoghi={qui} value={luogo} onChange={setLuogo} raccoglie={cerca != null} />
      <Materiali righe={materiali} scelta={scelta} onScelta={setScelta} />
      {progetto && !rielabora && cerca == null && <p className="small muted">I materiali della base escono subito dalla borsa di chi lavora.</p>}
      {smonta && <p className="small muted">L'oggetto si perde comunque vada. Chi lavora ne impara la base; quanti materiali tornano dipende da come va.</p>}
      <InlineError message={err} />
    </Finestra>
  );
}
