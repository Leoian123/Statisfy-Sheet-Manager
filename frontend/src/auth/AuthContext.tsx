import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { TOKEN_KEY, api, errorText, getToken, rinnovaSessione, setToken, setUnauthorizedHandler } from "../api/client";
import type { User } from "../api/types";
import { claimDi, daRinnovare, minutiAllaScadenza, stessoUtente } from "../lib/sessione";
import "../styles/sessione.css";

interface AuthState {
  user: User | null;
  /** true finché non si sa se il token salvato è valido */
  checking: boolean;
  login: (username: string, password: string) => Promise<User>;
  logout: () => void;
  /** Dopo il cambio password: il server dà un token nuovo (i vecchi sono revocati). */
  replaceSession: (token: string, user: User) => void;
  /** Aggiorna i dati dell'utente (es. nome visibile) senza toccare il token. */
  setCurrentUser: (user: User) => void;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState<boolean>(() => !!getToken());

  const logout = useCallback(() => {
    // Il server revoca il token (vale anche se qualcuno l'ha copiato); l'uscita locale non aspetta la risposta
    if (getToken()) api.logout().catch(() => { /* già scaduto o server irraggiungibile: si esce comunque */ });
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  // Più schede: il token è condiviso in localStorage. Se un'altra scheda esce o entra con un altro utente,
  // questa scheda non deve restare con l'interfaccia del vecchio utente e il token del nuovo: si ricarica.
  // Un rinnovo della sessione (D505) dello stesso utente non ricarica: il token nuovo si legge alla prossima richiesta.
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key !== TOKEN_KEY && e.key !== null) return; // null = localStorage.clear()
      if (e.newValue === e.oldValue) return;
      if (e.key === TOKEN_KEY && stessoUtente(e.oldValue, e.newValue)) return;
      window.location.reload();
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  useEffect(() => {
    if (!getToken()) return;
    let alive = true;
    api.me()
      .then((u) => { if (alive) setUser(u); })
      .catch(() => { if (alive) { setToken(null); setUser(null); } })
      .finally(() => { if (alive) setChecking(false); });
    return () => { alive = false; };
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const res = await api.login(username, password);
    setToken(res.token);
    setUser(res.user);
    return res.user;
  }, []);

  const replaceSession = useCallback((token: string, u: User) => { setToken(token); setUser(u); }, []);
  const setCurrentUser = useCallback((u: User) => setUser(u), []);

  const value = useMemo(() => ({ user, checking, login, logout, replaceSession, setCurrentUser }),
    [user, checking, login, logout, replaceSession, setCurrentUser]);
  return (
    <Ctx.Provider value={value}>
      {children}
      {user && <SessioneAperta />}
    </Ctx.Provider>
  );
}

/* D505: la sessione resta aperta finché si usa. Ogni gesto dell'utente (clic, tasti, tocchi, rotella) segna
   l'attività; se il token ha più di un'ora e c'è stata attività dopo, si rinnova (7 giorni da adesso, lo decide il
   server). Il polling delle pagine non conta: chi lascia la pagina aperta senza toccarla per 7 giorni vede, 10 minuti
   prima della scadenza, l'avviso con «Resta dentro». */
function SessioneAperta() {
  const ultimaAttivita = useRef(Date.now() / 1000); // aprire la pagina è un gesto
  const inVolo = useRef(false);
  const [minuti, setMinuti] = useState<number | null>(null);
  const [errore, setErrore] = useState<string | null>(null);

  const rinnova = useCallback(async () => {
    if (inVolo.current) return;
    inVolo.current = true;
    try {
      const res = await rinnovaSessione();
      setToken(res.token);
      setErrore(null);
    } catch (e) {
      setErrore(errorText(e)); // un 401 ha già chiuso la sessione; il resto (rete) si riprova al prossimo gesto
    } finally {
      inVolo.current = false;
      setMinuti(minutiAllaScadenza(claimDi(getToken()), Date.now() / 1000));
    }
  }, []);

  const controlla = useCallback(() => {
    const adesso = Date.now() / 1000;
    const c = claimDi(getToken());
    if (daRinnovare(c, adesso, ultimaAttivita.current)) void rinnova();
    else setMinuti(minutiAllaScadenza(c, adesso));
  }, [rinnova]);

  useEffect(() => {
    let ultimoControllo = 0;
    const segna = () => {
      const adesso = Date.now();
      ultimaAttivita.current = adesso / 1000;
      if (adesso - ultimoControllo > 30_000) { ultimoControllo = adesso; controlla(); }
    };
    const visibile = () => { if (document.visibilityState === "visible") segna(); };
    const eventi = ["pointerdown", "keydown", "touchstart", "wheel"] as const;
    for (const ev of eventi) window.addEventListener(ev, segna, { passive: true, capture: true });
    document.addEventListener("visibilitychange", visibile);
    controlla();
    const t = window.setInterval(controlla, 30_000);
    return () => {
      for (const ev of eventi) window.removeEventListener(ev, segna, { capture: true });
      document.removeEventListener("visibilitychange", visibile);
      window.clearInterval(t);
    };
  }, [controlla]);

  if (minuti == null) return null;
  return (
    <div className="sessione-avviso" role="alert">
      <span className="sysmsg gold">
        <span className="tag">[SISTEMA]</span>
        <span>La sessione scade tra {minuti === 1 ? "un minuto" : `${minuti} minuti`}: poi dovrai accedere di nuovo.</span>
      </span>
      {errore && <span className="hint bad">{errore}</span>}
      <button type="button" className="btn primary" onClick={() => void rinnova()}>Resta dentro</button>
    </div>
  );
}

export function useAuth(): AuthState {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth fuori da AuthProvider");
  return v;
}
