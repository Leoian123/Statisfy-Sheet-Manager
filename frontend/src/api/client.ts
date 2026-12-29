// Client HTTP: token da localStorage, 401 -> logout, errori `detail` leggibili.
import type { Risposte } from "./generated/tipi";
import type {
  Campaign, Character, CharacterSummary, CreateCharacterRequest, Issue, LoginResponse, LuogoPartenza, RegnoPartenza,
  CharRollRequest, Npc, PreviewRequest, PreviewResponse, Roll, RollCall, RollRequest, RollRequestStatus, RulesConfig, User,
} from "./types";

export type Campagna = Risposte["Campagna"];

export const TOKEN_KEY = "statisfy-token";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
}
export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch { /* storage non disponibile */ }
}

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null): void {
  onUnauthorized = fn;
}

function detailMessage(status: number, body: unknown): string {
  if (body && typeof body === "object" && "detail" in body) {
    const d = (body as { detail: unknown }).detail;
    if (typeof d === "string" && d.trim()) return d;
    if (Array.isArray(d)) {
      // Fallback se arriva la lista Pydantic grezza
      const msgs = d.map((x) => (x && typeof x === "object" && "msg" in x ? String((x as { msg: unknown }).msg) : "")).filter(Boolean);
      if (msgs.length) return msgs.join("; ");
    }
  }
  if (status === 0) return "Server non raggiungibile. Controlla che il backend sia avviato.";
  if (status === 401) return "Sessione scaduta: accedi di nuovo.";
  if (status === 403) return "Non hai i permessi per questa operazione.";
  if (status === 404) return "Elemento non trovato.";
  if (status >= 500) return "Errore del server. Riprova tra poco.";
  return `Richiesta non riuscita (errore ${status}).`;
}

/*
 * Azione «in corso» (tavolo del 7 dicembre: clic che sembravano persi e azioni partite due volte).
 * Ogni scrittura (non GET) ancora in volo dopo un attimo accende `data-in-corso` sulla pagina: una barra in alto,
 * il cursore d'attesa e i pulsanti fermi finché il server non risponde (styles/base.css). Le scritture brevi non
 * accendono niente, le letture (polling compreso) mai.
 */
let scrittureInVolo = 0;
/** Evento della finestra dopo ogni scrittura riuscita da questa pagina (`detail.path`). */
export const SCRITTURA = "statisfy-scrittura";
let accendi: number | undefined;
function segnaInCorso(delta: 1 | -1): void {
  if (typeof document === "undefined") return;
  scrittureInVolo = Math.max(0, scrittureInVolo + delta);
  const radice = document.documentElement;
  if (scrittureInVolo > 0) {
    if (accendi === undefined && !radice.dataset.inCorso) accendi = window.setTimeout(() => { accendi = undefined; if (scrittureInVolo > 0) radice.dataset.inCorso = "1"; }, 200);
  } else {
    window.clearTimeout(accendi);
    accendi = undefined;
    delete radice.dataset.inCorso;
  }
}

// Mentre una scrittura è in volo un secondo clic su un pulsante non parte: fermato qui, prima di ogni gestore
// (un `pointer-events: none` lascerebbe passare il clic alla riga sotto il pulsante).
if (typeof document !== "undefined") {
  document.addEventListener("click", (e) => {
    if (!document.documentElement.dataset.inCorso) return;
    const t = e.target as Element | null;
    if (t?.closest?.("button, [role='button'], input[type='submit']")) { e.preventDefault(); e.stopPropagation(); }
  }, true);
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const scrive = method.toUpperCase() !== "GET";
  if (scrive) segnaInCorso(1);
  try {
    const out = await eseguiRichiesta<T>(method, path, body);
    // D497: chi ascolta sa che da questa pagina è partito un gesto andato a buon fine (le novità lo assorbono)
    if (scrive && typeof window !== "undefined") window.dispatchEvent(new CustomEvent(SCRITTURA, { detail: { path } }));
    return out;
  } finally {
    if (scrive) segnaInCorso(-1);
  }
}

async function eseguiRichiesta<T>(method: string, path: string, body?: unknown): Promise<T> {
  const token = getToken();
  let status: number;
  let data: unknown = null;

  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch {
    throw new ApiError(0, detailMessage(0, null));
  }
  status = res.status;
  if (status !== 204) {
    const text = await res.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = null; }
    }
  }

  if (status === 401 && path !== "/auth/login") {
    try { sessionStorage.setItem("statisfy-expired", "1"); } catch { /* storage non disponibile */ }
    setToken(null);
    onUnauthorized?.();
  }
  if (status < 200 || status >= 300) throw new ApiError(status, detailMessage(status, data));
  return data as T;
}

/** D505: rinnova la sessione (7 giorni da adesso). Fuori da `request`: non accende la barra «in corso» e non conta
 *  come gesto del giocatore per le novità. Un 401 chiude la sessione come ogni altra richiesta. */
export function rinnovaSessione(): Promise<LoginResponse> {
  return eseguiRichiesta<LoginResponse>("POST", "/auth/rinnova");
}

export function errorText(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return "Errore imprevisto.";
}

const enc = encodeURIComponent;

export const api = {
  login: (username: string, password: string) => request<LoginResponse>("POST", "/auth/login", { username, password }),
  me: () => request<User>("GET", "/auth/me"),
  logout: () => request<void>("POST", "/auth/logout"),
  logoutAll: () => request<void>("POST", "/auth/logout-all"),
  changePassword: (current_password: string, new_password: string) =>
    request<LoginResponse>("POST", "/auth/password", { current_password, new_password }),
  updateProfile: (display_name: string) => request<User>("PATCH", "/auth/me", { display_name }),

  rules: () => request<RulesConfig>("GET", "/rules"),
  preview: (req: PreviewRequest) => request<PreviewResponse>("POST", "/rules/preview", req),

  characters: () => request<CharacterSummary[]>("GET", "/characters"),
  character: (id: number) => request<Character>("GET", `/characters/${enc(id)}`),
  createCharacter: (req: CreateCharacterRequest) => request<Character>("POST", "/characters", req),
  /** D291: i regni fra cui si sceglie alla creazione, con le loro opportunità (per ogni utente) */
  regniPartenza: () => request<RegnoPartenza[]>("GET", "/regni/partenza"),
  /** D527: i luoghi da cui il Master dice che si può partire */
  luoghiPartenza: () => request<LuogoPartenza[]>("GET", "/regni/partenza/luoghi"),
  patchCharacter: (id: number, patch: Record<string, unknown>) => request<Character>("PATCH", `/characters/${enc(id)}`, patch),
  levelUp: (id: number) => request<Character>("POST", `/characters/${enc(id)}/level-up`),
  distribute: (id: number, alloc: Record<string, number>) => request<Character>("POST", `/characters/${enc(id)}/distribute`, { alloc }),

  // D225: niente danno, cura e spese a mano: un colpo è un'abilità (api/gesto.ts), un numero una rettifica del Master
  endTurn: (id: number) => request<Character>("POST", `/characters/${enc(id)}/combat/end-turn`),
  resetCombat: (id: number) => request<Character>("POST", `/characters/${enc(id)}/combat/reset`),
  death: (id: number, hubris: boolean, respawn: "checkpoint" | "here") =>
    request<Character>("POST", `/characters/${enc(id)}/death`, { hubris, respawn }),

  campaign: () => request<Campaign>("GET", "/campaign"),
  /** D406: `presenti` = i PG al tavolo; senza, restano quelli della sessione di prima */
  newSession: (presenti?: number[]) => request<Campaign>("POST", "/campaign/session", presenti ? { presenti } : undefined),
  npcs: () => request<Npc[]>("GET", "/npcs"),
  /** un PNG con il solo nome (creazione al volo, studio sull'inserimento): il resto si completa nell'archivio dei PNG */
  createNpc: (b: { name: string; level?: number }) => request<Npc>("POST", "/npcs", b),
  patchNpc: (id: number, patch: Partial<Npc>) => request<Npc>("PATCH", `/npcs/${enc(id)}`, patch),
  addInteraction: (id: number, text: string) => request<Npc>("POST", `/npcs/${enc(id)}/interactions`, { text }),
  issues: () => request<Issue[]>("GET", "/issues"),
  patchIssue: (id: number, patch: { resolved?: boolean; decision?: string | null }) => request<Issue>("PATCH", `/issues/${enc(id)}`, patch),

  // Tavolo: il d100 lo tira il server
  rollForChar: (id: number, req: CharRollRequest) => request<Roll>("POST", `/table/characters/${enc(id)}/rolls`, req),
  masterRoll: (reason: string, secret: boolean, call: RollCall | null = null) =>
    request<Roll>("POST", "/table/rolls", { reason, secret, ...(call ? { call } : {}) }),
  /** D504: il nome della campagna, per l'intestazione; D516: il nome del mondo (`null` = non definito) */
  campagna: () => request<Campagna>("GET", "/table/campagna"),
  /** D516, D726: solo il Master; `mondo` vuoto lo toglie, un campo assente resta com'è */
  modificaCampagna: (campi: { nome?: string; mondo?: string | null }) => request<Campagna>("PATCH", "/table/campagna", campi),
  rolls: (opts: { charId?: number; limit?: number } = {}) => {
    const q = new URLSearchParams();
    if (opts.charId != null) q.set("char_id", String(opts.charId));
    if (opts.limit != null) q.set("limit", String(opts.limit));
    const qs = q.toString();
    return request<Roll[]>("GET", `/table/rolls${qs ? `?${qs}` : ""}`);
  },
  rollRequests: (status?: RollRequestStatus) => request<RollRequest[]>("GET", `/table/requests${status ? `?status=${enc(status)}` : ""}`),
  createRollRequest: (charId: number, what: string, note: string, soglia: number | null = null, call: RollCall | null = null) =>
    request<RollRequest>("POST", "/table/requests", { char_id: charId, what, note, ...(soglia != null ? { soglia } : {}), ...(call ? { call } : {}) }),
  rettificaRoll: (rollId: number, body: { mod: number; soglia?: number | null; motivo: string }) =>
    request<Roll>("POST", `/table/rolls/${enc(rollId)}/rettifiche`, body),
  cancelRollRequest: (id: number) => request<void>("DELETE", `/table/requests/${enc(id)}`),
};
