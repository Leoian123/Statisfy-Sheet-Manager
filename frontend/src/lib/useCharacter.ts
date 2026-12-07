import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorText } from "../api/client";
import type { Character } from "../api/types";
import { useAppData } from "../auth/AppData";

/**
 * Carica un PG per id; `setChar` aggiorna con la risposta di una mutazione.
 * Con `aggiornaOgniMs` la scheda si rilegge da sola mentre la pagina è visibile (i cambi del Master arrivano
 * senza ricaricare: tavolo del 7 dicembre). La rilettura è silenziosa: niente «Caricamento», nessun nuovo
 * disegno se il PG non è cambiato, e non sovrascrive la risposta di una mutazione partita nel frattempo.
 */
export function useCharacter(id: number, aggiornaOgniMs = 0) {
  const [char, setCharRaw] = useState<Character | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  // ogni scrittura dall'esterno (risposta di una mutazione) invalida le riletture già partite
  const seq = useRef(0);
  // una scheda uguale a quella già mostrata non ridisegna niente (i polling della plancia la rimandano ogni 5 s)
  const setChar = useCallback((c: Character) => {
    seq.current += 1;
    setCharRaw((prev) => (prev && prev.id === c.id && JSON.stringify(prev) === JSON.stringify(c) ? prev : c));
  }, []);

  useEffect(() => {
    let alive = true;
    setError(null);
    setCharRaw((c) => (c && c.id === id ? c : null));
    if (!Number.isFinite(id) || id <= 0) { setError("Personaggio non valido."); return; }
    api.character(id)
      .then((c) => { if (alive) setCharRaw(c); })
      .catch((e) => { if (alive) setError(errorText(e)); });
    return () => { alive = false; };
  }, [id, nonce]);

  useEffect(() => {
    if (!aggiornaOgniMs || !Number.isFinite(id) || id <= 0) return;
    let alive = true;
    let busy = false;
    const rileggi = async () => {
      if (busy || document.visibilityState !== "visible") return;
      busy = true;
      const s = seq.current;
      try {
        const fresh = await api.character(id);
        if (alive && s === seq.current) {
          setCharRaw((prev) => (prev && prev.id === fresh.id && JSON.stringify(prev) === JSON.stringify(fresh) ? prev : fresh));
        }
      } catch { /* resta l'ultima scheda letta; l'errore si vede alla prossima azione */ } finally { busy = false; }
    };
    const timer = window.setInterval(rileggi, aggiornaOgniMs);
    const onVis = () => { if (document.visibilityState === "visible") void rileggi(); };
    document.addEventListener("visibilitychange", onVis);
    return () => { alive = false; window.clearInterval(timer); document.removeEventListener("visibilitychange", onVis); };
  }, [id, aggiornaOgniMs]);

  // il selettore in testata («Vesper · Lv 2») segue la scheda: un livello o un nome cambiati lo rileggono
  // (una volta per valore, così un elenco che risponde diverso non gira in tondo)
  const { chars, refreshChars } = useAppData();
  const allineato = useRef("");
  useEffect(() => {
    if (!char || !chars) return;
    const s = chars.find((x) => x.id === char.id);
    const chiave = `${char.id}|${char.level}|${char.name}`;
    if (s && (s.level !== char.level || s.name !== char.name) && allineato.current !== chiave) {
      allineato.current = chiave;
      void refreshChars();
    }
  }, [char, chars, refreshChars]);

  const reload = useCallback(() => setNonce((x) => x + 1), []);
  return { char, setChar, error, reload };
}

/** Esegue una mutazione gestendo stato "in corso" ed errore. */
export function useBusy() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const run = useCallback(async <T,>(fn: () => Promise<T>): Promise<T | undefined> => {
    setBusy(true);
    setError(null);
    try {
      return await fn();
    } catch (e) {
      setError(errorText(e));
      return undefined;
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, error, setError, run };
}
