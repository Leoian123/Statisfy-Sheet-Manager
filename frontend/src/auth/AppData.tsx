// Dati condivisi dopo il login: configurazione regole, lista dei PG visibili (per selettore e redirect) e i calendari
// della campagna (D380: lib/calendario.ts scrive le date con quelli).
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, errorText } from "../api/client";
import type { CharacterSummary, RulesConfig } from "../api/types";
import { calendariApi } from "../api/calendari";
import { impostaCalendari } from "../lib/calendario";
import { impostaVocabolari } from "../lib/vocabolari";

interface AppData {
  rules: RulesConfig | null;
  chars: CharacterSummary[] | null;
  error: string | null;
  refreshChars: () => Promise<void>;
  reload: () => void;
  /** D380: riscarica i calendari (dopo che il Master li ha cambiati); le date si riscrivono */
  ricaricaCalendari: () => Promise<void>;
  /** cresce a ogni nuova versione dei calendari: chi scrive date può dipenderne */
  versioneCalendari: number;
  /** D504: il nome della campagna, per l'intestazione (vuoto finché non arriva) */
  campagna: string;
  /** D516: il nome del mondo (vuoto se il Master non l'ha definito) */
  mondo: string;
  /** D516: rilegge nome della campagna e del mondo (dopo che il Master li ha cambiati) */
  ricaricaCampagna: () => Promise<void>;
}

const Ctx = createContext<AppData | null>(null);

export function AppDataProvider({ children }: { children: ReactNode }) {
  const [rules, setRules] = useState<RulesConfig | null>(null);
  const [chars, setChars] = useState<CharacterSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  const [versioneCalendari, setVersioneCalendari] = useState(0);
  const [campagna, setCampagna] = useState("");
  const [mondo, setMondo] = useState("");

  useEffect(() => {
    let alive = true;
    setError(null);
    // i calendari non fermano l'app: senza, le date si leggono come prima («Giorno N»)
    // D504: il nome della campagna non ferma l'app
    api.campagna().then((r) => { if (alive) { setCampagna(r.nome); setMondo(r.mondo ?? ""); } }).catch(() => { /* resta vuoto */ });
    Promise.all([api.rules(), api.characters(), calendariApi.elenco().catch(() => [])])
      .then(([r, c, cal]) => {
        if (alive) { impostaCalendari(cal); impostaVocabolari(r.vocabolari); setVersioneCalendari((v) => v + 1); setRules(r); setChars(c); }
      })
      .catch((e) => { if (alive) setError(errorText(e)); });
    return () => { alive = false; };
  }, [nonce]);

  const refreshChars = useCallback(async () => {
    try { setChars(await api.characters()); } catch { /* il selettore resta com'era */ }
  }, []);
  const reload = useCallback(() => setNonce((x) => x + 1), []);
  const ricaricaCalendari = useCallback(async () => {
    try { impostaCalendari(await calendariApi.elenco()); setVersioneCalendari((v) => v + 1); } catch { /* restano */ }
  }, []);

  const ricaricaCampagna = useCallback(async () => {
    try { const r = await api.campagna(); setCampagna(r.nome); setMondo(r.mondo ?? ""); } catch { /* restano */ }
  }, []);

  const value = useMemo(() => ({ rules, chars, error, refreshChars, reload, ricaricaCalendari, versioneCalendari, campagna, mondo, ricaricaCampagna }),
    [rules, chars, error, refreshChars, reload, ricaricaCalendari, versioneCalendari, campagna, mondo, ricaricaCampagna]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAppData(): AppData {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAppData fuori da AppDataProvider");
  return v;
}
