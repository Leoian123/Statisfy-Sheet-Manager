/* Il Master ritocca la richiesta di un artigiano prima di accettarla (D13, D644): il progetto proposto, o la ricetta. */
import type { SezPezzi } from "../../api/lavoro";
import type { BozzaProposta, BozzaRicetta } from "../../lib/lavoro";
import { CampiRicetta } from "./Campi";
import { ModuloProposta } from "./Proposta";

export type BozzaArtigiano = { proposta: BozzaProposta } | { ricetta: BozzaRicetta; progetto: number };

export function ModuloArtigiano({ b, pg, set, dati }: { b: BozzaArtigiano; pg: number; set: (f: (b: BozzaArtigiano | null) => BozzaArtigiano | null) => void; dati: SezPezzi | null }) {
  if (!dati) return <p className="small muted">Caricamento…</p>;
  return (
    <div className="stack rq-dec-mod">
      {"proposta" in b ? <>
        <ModuloProposta master pg={pg} m={b.proposta} set={(p) => set((x) => (x && "proposta" in x ? { proposta: { ...x.proposta, ...p } } : x))} scelte={dati.scelte}
          pezzi={dati.pezzi.filter((p) => !p.archiviato).map((p) => ({ id: p.id, nome: p.nome, effetti: p.effetti.map((e) => e.testo) }))} />
        <span className="hint">Accettata, le promesse nuove, le voci nuove e il progetto nascono nel catalogo e il personaggio ne ha il preset.</span>
      </> : <>
        <CampiRicetta m={b.ricetta} set={(p) => set((x) => (x && "ricetta" in x ? { ...x, ricetta: { ...x.ricetta, ...p } } : x))} scelte={dati.scelte} progetto={dati.progetti.find((p) => p.id === b.progetto) ?? null} />
        <span className="hint">Valgono per chiunque la usi. Accettata, il personaggio la rifà col bottone e la può insegnare con un'offerta.</span>
      </>}
    </div>
  );
}
