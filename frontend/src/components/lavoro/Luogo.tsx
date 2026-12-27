/* Dove si lavora (D704): finché lavora lì, a chi lavora vale ciò che quel luogo dà a chi ci si trova. I luoghi li manda il
   server: a chi gioca solo quelli che il suo personaggio conosce. */
import { SceltaRicerca } from "../SceltaRicerca";

import type { SaFare } from "../../api/lavoro";

export type LuogoLavoro = SaFare["luoghi"][number];

export function Luogo({ luoghi, value, onChange, disabled, raccoglie = false }: { luoghi: LuogoLavoro[]; value: number | null; onChange: (id: number | null) => void; disabled?: boolean; raccoglie?: boolean }) {
  if (!luoghi.length) return null;
  const vuota = raccoglie ? "Scegli dove…" : "In nessun posto particolare", nome = raccoglie ? "Dove raccoglie" : "Dove lavora";
  return (
    <div className="field">
      <span className="label" title="Finché lavora lì, vale ciò che quel luogo dà a chi ci si trova">{nome}</span>
      <SceltaRicerca label={nome} vuota={raccoglie ? undefined : vuota} placeholder={vuota} disabled={disabled}
        opzioni={luoghi.map((x) => ({ value: String(x.id), nome: x.nome }))} value={value != null ? String(value) : ""} onChange={(v) => onChange(v ? Number(v) : null)} />
    </div>
  );
}
