import { useEffect, useRef, useSyncExternalStore } from "react";
import { ascolta, domandaAperta, rispondi, tasto } from "../lib/conferma";

/** D513: la domanda di `conferma()` o di `chiediTesto()` (lib/conferma.ts) dentro la pagina, come le conferme dello
 *  scontro (D503). Il fuoco va su «No» (o sul campo del testo), Esc vale «No» («Annulla»); chiusa la domanda, il fuoco torna dove era. Montato una volta in App. */
export function Conferme() {
  const d = useSyncExternalStore(ascolta, domandaAperta);
  const no = useRef<HTMLButtonElement>(null);
  const campo = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!d) return;
    const prima = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    (campo.current ?? no.current)?.focus();
    campo.current?.select();
    const suTasto = (e: KeyboardEvent) => { if (tasto(e.key)) { e.preventDefault(); e.stopPropagation(); } };
    document.addEventListener("keydown", suTasto, true);
    return () => {
      document.removeEventListener("keydown", suTasto, true);
      if (prima?.isConnected) prima.focus();
    };
  }, [d]);

  if (!d) return null;
  if (d.iniziale !== undefined) {
    return (
      <div className="conferma" role="dialog" aria-label="Domanda" aria-describedby={`conferma-${d.id}`}>
        <form key={d.id} className="sysmsg anim-in stack" style={{ gap: 6 }} onSubmit={(e) => { e.preventDefault(); rispondi(campo.current?.value ?? ""); }}>
          <label htmlFor={`conferma-t-${d.id}`} id={`conferma-${d.id}`} style={{ whiteSpace: "pre-line" }}>{d.testo}</label>
          <input id={`conferma-t-${d.id}`} className="input" ref={campo} maxLength={500} autoComplete="off" defaultValue={d.iniziale} />
          <div className="row">
            <button type="submit" className="btn primary">Ok</button>
            <button type="button" className="btn ghost" onClick={() => rispondi(false)}>Annulla</button>
          </div>
        </form>
      </div>
    );
  }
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
