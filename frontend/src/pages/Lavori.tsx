/* Mondo → Lavori (solo Master): i lavori d'artigiano di tutti, oppure uno alla volta con ciò che sa fare: è qui che si
   insegna a un PNG, che non ha una scheda sua come il personaggio. */
import { useState } from "react";
import { Lavori as Elenco } from "../components/lavoro/Lavori";
import { ScegliPortatore, usePortatori } from "../components/oggetti/GestioneOggetti";
import { InlineError } from "../components/Status";
import { Win } from "../components/Win";
import { altriPortatori, daChiave } from "../lib/oggetti";

export function Lavori() {
  const { tutti, err } = usePortatori();
  const [chi, setChi] = useState("");
  const scelte = tutti ? altriPortatori(tutti) : [];
  const p = daChiave(chi);
  return (
    <div className="stack">
      <div className="field lv-dichi"><label className="label" htmlFor="lv-di-chi">Di chi</label>
        <ScegliPortatore id="lv-di-chi" value={chi} onChange={setChi} scelte={scelte} vuoto="tutti gli artigiani" /></div>
      <InlineError message={err} />
      {p ? <Win title={scelte.find((x) => x.tipo === p.tipo && x.id === p.id)?.nome ?? "Artigiano"}><Elenco key={chi} chi={p} master /></Win> : <Elenco master />}
    </div>
  );
}
