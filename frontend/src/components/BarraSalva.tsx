import type { ReactNode } from "react";

/** Il «Salva» sempre visibile (D495): la riga dei pulsanti di una scheda lunga resta fissa in fondo mentre si scorre, e
 *  dice «Modifiche non salvate» quando qualcosa è cambiato. Nata dalla barra della scheda «Nuovo» dei PNG. */
export default function BarraSalva({ sporco, className = "", children }: { sporco?: boolean; className?: string; children: ReactNode }) {
  return (
    <div className={`row barra-salva ${sporco ? "sporca" : ""} ${className}`} role="region" aria-label="Salvataggio">
      {sporco && <span className="hint warn" role="status">Modifiche non salvate</span>}
      {children}
    </div>
  );
}

/** Vero se i valori del modulo differiscono da quelli salvati (confronto per valore). */
export const diverso = (a: unknown, b: unknown) => JSON.stringify(a) !== JSON.stringify(b);
