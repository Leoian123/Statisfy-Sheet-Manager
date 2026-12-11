import { useEffect, useRef } from "react";
import { SCRITTURA } from "../api/client";

/**
 * Polling leggero: chiama `fn` subito, poi ogni `ms` millisecondi solo con la pagina visibile;
 * quando la pagina torna visibile aggiorna subito, e con `suScrittura` anche dopo ogni gesto salvato in questa pagina. Gli errori restano a `fn` (qui vengono ignorati).
 */
export function usePolling(fn: () => Promise<unknown> | void, ms = 5000, deps: unknown[] = [], suScrittura = false) {
  const ref = useRef(fn);
  ref.current = fn;
  useEffect(() => {
    let timer: number | undefined;
    let alive = true;
    let busy = false;
    const run = async () => {
      window.clearTimeout(timer);
      if (!alive || busy) return;
      busy = true;
      try {
        if (document.visibilityState === "visible") await ref.current();
      } catch { /* il chiamante mostra l'errore */ } finally { busy = false; }
      if (alive) timer = window.setTimeout(run, ms);
    };
    const onVis = () => { if (document.visibilityState === "visible") run(); };
    run();
    document.addEventListener("visibilitychange", onVis);
    let attesa: number | undefined;
    const onScrittura = () => { window.clearTimeout(attesa); attesa = window.setTimeout(() => { void run(); }, 300); };
    if (suScrittura) window.addEventListener(SCRITTURA, onScrittura);
    return () => { alive = false; window.clearTimeout(timer); window.clearTimeout(attesa); window.removeEventListener(SCRITTURA, onScrittura); document.removeEventListener("visibilitychange", onVis); };
  }, [ms, suScrittura, ...deps]); // eslint-disable-line react-hooks/exhaustive-deps
}
