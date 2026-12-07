/* La posizione nello scontro (D501, layout stabile): un pulsante che apre l'elenco delle posizioni e scrive solo
   quando se ne sceglie una. Il menu a tendina del browser non mostrava la lista nel riquadro del tavolo, e con le
   frecce cambiava la posizione (e la scriveva nel registro) a ogni tasto. */
import { useEffect, useRef, useState } from "react";

export function PosizionePicker({ value, positions, disabled, onChange }: {
  value: string; positions: string[]; disabled?: boolean; onChange: (p: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const fuori = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", fuori);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fuori); document.removeEventListener("keydown", esc); };
  }, [open]);
  const voci = positions.includes(value) ? positions : [value, ...positions];
  return (
    <div className="pos-pick" ref={box}>
      <button type="button" className="input pos-pick-b" disabled={disabled} aria-haspopup="listbox" aria-expanded={open}
        aria-label={`Posizione: ${value}`} title="Posizione" onClick={() => setOpen((x) => !x)}>
        <span className="sr-only">Posizione: </span>{value}<span aria-hidden="true"> ▾</span>
      </button>
      {open && (
        <div className="pos-pick-l" role="listbox" aria-label="Posizione">
          {voci.map((p) => (
            <button key={p} type="button" role="option" aria-selected={p === value} className={p === value ? "on" : undefined}
              onClick={() => { setOpen(false); if (p !== value) onChange(p); }}>{p}</button>
          ))}
        </div>
      )}
    </div>
  );
}
