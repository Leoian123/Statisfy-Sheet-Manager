/* D683: un'opera può fare da materiale al posto della sua base, se chi lavora la sceglie. Si vede solo se ne ha. */
import { AlPosto } from "../offerte/AlPosto";
import type { MaterialeDaAvere, SceltaMateriali } from "../../lib/lavoro";
import "../../styles/offerte.css";

export function Materiali({ righe, scelta, onScelta }: { righe: MaterialeDaAvere[]; scelta: SceltaMateriali; onScelta: (s: SceltaMateriali) => void }) {
  return <>{righe.filter((m) => m.opere.length > 0).map((m) => (
    <AlPosto key={m.oggetto_id} nome={m.nome} servono={m.quantita} comuni={m.ha} opere={m.opere} scelta={scelta[m.oggetto_id] ?? {}}
             onScelta={(s) => onScelta({ ...scelta, [m.oggetto_id]: s })} />))}</>;
}
