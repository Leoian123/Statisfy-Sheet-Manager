import { useEffect, useRef, useSyncExternalStore } from "react";
import { ascolta, domandaAperta, rispondi, tasto } from "../lib/conferma";

/** D513: la domanda di `conferma()` (lib/conferma.ts) dentro la pagina, come le conferme dello scontro (D503).
 *  Il fuoco va su «No», Esc vale «No»; chiusa la domanda, il fuoco torna dove era. Montato una volta in App. */
export function Conferme() {
  const d = useSyncExternalStore(ascolta, domandaAperta);
  const no = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!d) return;
    const prima = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    no.current?.focus();
    const suTasto = (e: KeyboardEvent) => { if (tasto(e.key)) { e.preventDefault(); e.stopPropagation(); } };
    document.addEventListener("keydown", suTasto, true);
    return () => {
      document.removeEventListener("keydown", suTasto, true);
      if (prima?.isConnected) prima.focus();
    };
  }, [d]);

  if (!d) return null;
  return (
    <div className="conferma" role="alertdialog" aria-label="Conferma" aria-describedby={`conferma-${d.id}`}>
      <div key={d.id} className="sysmsg anim-in stack" style={{ gap: 6 }}>
        <span id={`conferma-${d.id}`} style={{ whiteSpace: "pre-line" }}>{d.testo}</span>
        <div className="row">
          <button type="button" className="btn danger" onClick={() => rispondi(true)}>Sì</button>
          <button type="button" className="btn ghost" ref={no} onClick={() => rispondi(false)}>No</button>
        </div>
      </div>
    </div>
  );
}
