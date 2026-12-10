/* D513: la conferma nella pagina al posto di window.confirm (D503 l'aveva fatto solo nello scontro).
   `conferma(testo)` apre la domanda e risolve vero con «Sì», falso con «No» o Esc; la mostra components/Conferme.tsx,
   montato una volta in App. Una domanda nuova mentre un'altra è aperta chiude la prima con «No». */

export interface Domanda { id: number; testo: string }

let aperta: { domanda: Domanda; risolvi: (ok: boolean) => void } | null = null;
let prossimo = 1;
const ascoltatori = new Set<() => void>();
const avvisa = () => ascoltatori.forEach((f) => f());

/** Chiede conferma nella pagina: vero se si risponde «Sì». */
export function conferma(testo: string): Promise<boolean> {
  if (aperta) aperta.risolvi(false);
  return new Promise<boolean>((risolvi) => {
    aperta = { domanda: { id: prossimo++, testo }, risolvi };
    avvisa();
  });
}

/** Risponde alla domanda aperta (se c'è) e la chiude. */
export function rispondi(ok: boolean): void {
  const a = aperta;
  if (!a) return;
  aperta = null;
  a.risolvi(ok);
  avvisa();
}

/** Un tasto premuto mentre la domanda è aperta: Esc vale «No». Vero se il tasto è stato usato. */
export function tasto(key: string): boolean {
  if (!aperta || key !== "Escape") return false;
  rispondi(false);
  return true;
}

export const domandaAperta = (): Domanda | null => aperta?.domanda ?? null;

export function ascolta(f: () => void): () => void {
  ascoltatori.add(f);
  return () => { ascoltatori.delete(f); };
}
