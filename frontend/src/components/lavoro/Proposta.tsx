/* L'artigiano propone, il Master approva (D644, D645): il modulo di un progetto con le sue promesse. Lo scrive un giocatore
   per il suo personaggio, con le parole e con ciò che il personaggio sa; il Master lo riapre, completo, per accettarlo con
   modifiche. Ciò che il giocatore può indicare lo dice il server (`/richieste-lavoro/scelte`). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type ScelteProposta } from "../../api/lavoro";
import { bozzaProposta, corpoProposta, promessaDa, promessaNuova, propostaDa, type BozzaPromessa, type BozzaProposta } from "../../lib/lavoro";
import { Campo, useBozza } from "../catalogo/Comuni";
import { Finestra } from "../oggetti/GestioneOggetti";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { CampiPezzo, CampiProgetto, type ScelteCampi } from "./Campi";
import { Togli, opzioni } from "./Righe";
import { StimaBozza } from "./Stima";
import { VociNuove, conLeNuove } from "./VociNuove";

type PezzoScelta = { id: number; nome: string; effetti: string[] };

export function ModuloProposta({ m, set, pg, scelte: note, pezzi, master = false }: {
  m: BozzaProposta; set: (p: Partial<BozzaProposta>) => void; pg: number; scelte: ScelteCampi; pezzi: PezzoScelta[]; master?: boolean;
}) {
  const cambia = (i: number, p: Partial<BozzaPromessa>) => set({ promesse: m.promesse.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  const scelte = conLeNuove(note, m, set);
  const liberi = pezzi.filter((p) => !m.promesse.some((x) => x.pezzoId === String(p.id)));
  return (
    <div className="ab-form">
      <Campo label="Nome del progetto" largo title="È anche il nome dell'oggetto finito, se non se ne scrive un altro">
        <input className="input" value={m.nome} maxLength={120} onChange={(e) => set({ nome: e.target.value })} /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} maxLength={4000} value={m.descrizione} placeholder={master ? "" : "Che cosa vuoi fare, da che cosa parti"}
        onChange={(e) => set({ descrizione: e.target.value })} /></Campo>
      <CampiProgetto m={m} set={set} scelte={scelte} parole={!master}>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Ogni promessa è un pezzo del lavoro: si tenta per conto suo, e può non riuscire">Promesse</legend>
          {m.promesse.map((p, i) => {
            const c = p.pezzoId ? pezzi.find((x) => String(x.id) === p.pezzoId) : null;
            return (
              <div key={i} className="lv-pezzo">
                <div className="lv-testa">
                  {p.pezzoId ? <><b title={c?.effetti.join("\n") || undefined}>{c?.nome ?? "Un pezzo che non c'è più"}</b><span className="chip muted">c'è già</span></>
                    : <span className="label">Promessa nuova</span>}
                  <span className="spacer" />
                  <Togli che={`la promessa ${i + 1}`} onClick={() => set({ promesse: m.promesse.filter((_, j) => j !== i) })} />
                </div>
                {!p.pezzoId && <>
                  <input className="input" value={p.nome} maxLength={120} aria-label={`Che cosa promette ${i + 1}`} placeholder="Lama più leggera" onChange={(e) => cambia(i, { nome: e.target.value })} />
                  <textarea className="input" rows={2} maxLength={4000} value={p.descrizione} aria-label={`Come si ottiene ${i + 1}`} placeholder="Come la ottieni, e che cosa cambia per chi la usa"
                            onChange={(e) => cambia(i, { descrizione: e.target.value })} />
                  <details open={master}>
                    <summary className="small">{master ? "Come si fa e che cosa cambia" : "Come si fa e che cosa cambia (se lo sai già)"}</summary>
                    <div className="lv-campi"><CampiPezzo m={p} set={(x) => cambia(i, x)} scelte={scelte} parole={!master} /></div>
                  </details>
                </>}
              </div>
            );
          })}
          <div className="row wrap">
            <button type="button" className="btn" onClick={() => set({ promesse: [...m.promesse, promessaNuova()] })}>＋ Promessa nuova</button>
            {liberi.length > 0 && <div className="lv-largo"><SceltaRicerca label="Aggiungi un pezzo che c'è già" opzioni={opzioni(liberi)} value="" placeholder={master ? "＋ Dal catalogo…" : "＋ Un pezzo che conosci…"}
              onChange={(v) => { if (v) set({ promesse: [...m.promesse, promessaDa(v)] }); }} /></div>}
          </div>
        </fieldset>
      </CampiProgetto>
      <StimaBozza m={m} pg={pg} />
      <VociNuove m={m} set={set} mestieri={note.abilita} master={master} />
      {master && <Campo label="Grado richiesto" title="Per lavorarci, nell'abilità del primo pezzo. Vuoto = chiunque lo conosca">
        <input className="input num" inputMode="numeric" value={m.grado} placeholder="nessuno" onChange={(e) => set({ grado: e.target.value })} /></Campo>}
    </div>
  );
}

/** La finestra del giocatore: scrive la proposta e la manda al Master. */
export function ProponiProgetto({ pg, scelte, chiudi, fatto }: { pg: number; scelte: ScelteProposta; chiudi: () => void; fatto: () => void }) {
  const toast = useToast();
  const [m, setM] = useState<BozzaProposta>(() => ({ ...bozzaProposta(null), promesse: [promessaNuova()] }));
  const [perche, setPerche] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const bozza = useBozza("proposta", pg, m, setM);
  const corpo = corpoProposta(m, pg);
  async function invia() {
    if (typeof corpo === "string") return;
    setBusy(true); setErr(null);
    try {
      await lavoroApi.proponi({ ...corpo, motivazione: perche.trim() });
      bozza.salvato();
      toast("PROPOSTA", [`«${corpo.nome}» è dal Master: la risposta arriva in Richieste.`]);
      fatto();
    } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  return (
    <Finestra titolo="Proponi un progetto" chiudi={chiudi} piede={<>
      {bozza.sporco && typeof corpo === "string" && <span className="hint bad">{corpo}</span>}
      <span className="spacer" />
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || typeof corpo === "string"} onClick={invia}>Manda al Master</button>
    </>}>
      {bozza.avviso}
      <p className="small muted">Racconta che cosa vuoi fare: ciò che lasci vuoto lo sceglie il Master. Se un mestiere o un materiale non c'è, scrivi il suo nome. Se accetta, ci lavori quanto vuoi senza chiedere di nuovo.</p>
      {scelte.progetti.length > 0 && <div className="field"><span className="label" title="Riempie il modulo con ciò che quel progetto ha già: poi cambi quello che vuoi">Parti da</span>
        <SceltaRicerca label="Parti da un progetto che conosci" opzioni={opzioni(scelte.progetti)} value={m.deriva} vuota="da zero" placeholder="da zero"
                       onChange={(v) => { const p = scelte.progetti.find((x) => String(x.id) === v); setM(p ? propostaDa(p, m) : { ...m, deriva: "" }); }} /></div>}
      <ModuloProposta m={m} pg={pg} set={(p) => setM((x) => ({ ...x, ...p }))} scelte={scelte} pezzi={scelte.pezzi} />
      <Campo label="Due parole al Master (facoltative)"><textarea className="input" rows={2} maxLength={2000} value={perche} onChange={(e) => setPerche(e.target.value)} /></Campo>
      <InlineError message={err} />
    </Finestra>
  );
}

/** Chiede di fare una ricetta di un progetto già riuscito a mano. */
export function ChiediRicetta({ pg, progetto, chiudi, fatto }: { pg: number; progetto: { id: number; nome: string }; chiudi: () => void; fatto: () => void }) {
  const toast = useToast();
  const [perche, setPerche] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  async function invia() {
    setBusy(true); setErr(null);
    try {
      await lavoroApi.chiediRicetta({ pg_id: pg, progetto_id: progetto.id, motivazione: perche.trim() });
      toast("PROPOSTA", [`La ricetta «${progetto.nome}» è dal Master: la risposta arriva in Richieste.`]);
      fatto();
    } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  return (
    <Finestra titolo={`Ricetta · ${progetto.nome}`} chiudi={chiudi} piede={<>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy} onClick={invia}>Chiedi al Master</button>
    </>}>
      <p className="small muted">Con la ricetta lo rifai premendo un bottone, e la puoi insegnare ad altri con un'offerta. Che cosa serve per usarla lo decide il Master.</p>
      <Campo label="Due parole al Master (facoltative)"><textarea className="input" rows={2} maxLength={2000} value={perche} onChange={(e) => setPerche(e.target.value)} /></Campo>
      <InlineError message={err} />
    </Finestra>
  );
}

/** Ciò che il personaggio può proporre adesso; `null` finché non arriva, o se chi guarda non è il suo giocatore. */
export function useScelteProposta(pg: number | null, versione: number): [ScelteProposta | null, () => void] {
  const [s, setS] = useState<ScelteProposta | null>(null);
  const [giro, setGiro] = useState(0);
  useEffect(() => {
    if (pg == null) { setS(null); return; }
    let vivo = true;
    lavoroApi.scelteProposta(pg).then((r) => { if (vivo) setS(r); }).catch(() => { if (vivo) setS(null); });
    return () => { vivo = false; };
  }, [pg, versione, giro]);
  return [s, () => setGiro((g) => g + 1)];
}
