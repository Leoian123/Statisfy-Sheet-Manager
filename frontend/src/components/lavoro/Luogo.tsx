/* Dove si lavora (D704): finché lavora lì, a chi lavora vale ciò che quel luogo dà a chi ci si trova. I luoghi li manda il
   server: a chi gioca solo quelli che il suo personaggio conosce. */
import { SceltaRicerca } from "../SceltaRicerca";

export type LuogoLavoro = { id: number; nome: string };

export function Luogo({ luoghi, value, onChange, disabled }: { luoghi: LuogoLavoro[]; value: number | null; onChange: (id: number | null) => void; disabled?: boolean }) {
  if (!luoghi.length) return null;
  return (
    <div className="field">
      <span className="label" title="Finché lavora lì, vale ciò che quel luogo dà a chi ci si trova">Dove lavora</span>
      <SceltaRicerca label="Dove lavora" vuota="In nessun posto particolare" placeholder="In nessun posto particolare" disabled={disabled}
        opzioni={luoghi.map((x) => ({ value: String(x.id), nome: x.nome }))} value={value != null ? String(value) : ""} onChange={(v) => onChange(v ? Number(v) : null)} />
    </div>
  );
}
