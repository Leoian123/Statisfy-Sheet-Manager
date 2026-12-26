/* Mappa della navigazione: poche sezioni per ruolo, sottoschede dentro ogni sezione.
   Una funzione nuova entra come sottoscheda di una sezione esistente, non come voce di menu nuova.
   Giocatore: Personaggio (scheda, level up, routine) · Gioca (tavolo, economia) · Richieste · Diario (pagine, calendario, mappa dei legami, regni)
   Master:    Tavolo (plancia, economia) · Richieste · Personaggi · Mondo (Forgia, Abilità, Catalogo, PNG, Legami, Visione, Simulatore) · Campagna */

export type Role = "master" | "player";
export type Icon = "pg" | "dice" | "inbox" | "book" | "table" | "users" | "world" | "flag";

export interface NavTab {
  label: string;
  to: string;
  /** La scheda è attiva solo con il percorso esatto */
  end?: boolean;
  /** Punto di richiamo (es. scontro in corso) */
  dot?: boolean;
  /** Quante cose da guardare */
  badge?: number;
}
export interface NavSection {
  key: string;
  label: string;
  icon: Icon;
  to: string;
  /** Il percorso appartiene a questa sezione? */
  match: (path: string) => boolean;
  tabs: NavTab[];
  /** Mostra il selettore del personaggio nell'intestazione della sezione */
  charPicker?: boolean;
  badge?: number;
  dot?: boolean;
}

export interface NavCtx {
  role: Role;
  charId: number | null;
  tickets: number;
  battle: boolean;
  /** Lavori d'artigiano da confermare (solo Master) */
  lavori?: number;
}

const isChar = (p: string) => /^\/personaggi\/\d+/.test(p);
const charSub = (p: string) => p.replace(/^\/personaggi\/\d+/, "");

export function sections({ role, charId, tickets, battle, lavori }: NavCtx): NavSection[] {
  const pg = (s = "") => (charId != null ? `/personaggi/${charId}${s}` : "/crea");
  const richieste: NavSection = {
    key: "richieste", label: "Richieste", icon: "inbox", to: "/richieste", badge: tickets,
    match: (p) => p.startsWith("/richieste"), tabs: [],
  };
  if (role === "master") {
    return [
      {
        key: "tavolo", label: "Tavolo", icon: "table", to: "/master/plancia", dot: battle,
        match: (p) => p.startsWith("/master/plancia") || p.startsWith("/scontro") || p.startsWith("/economia"),
        // Lo scontro a turni è facoltativo: la scheda compare solo se ne è stato avviato uno (da un incontro preparato)
        tabs: [{ label: "Plancia", to: "/master/plancia" }, { label: "Economia", to: "/economia" },
          ...(battle ? [{ label: "Scontro", to: "/scontro", dot: true }] : [])],
      },
      richieste,
      {
        key: "personaggi", label: "Personaggi", icon: "users", to: pg(), charPicker: true,
        match: (p) => isChar(p) || p.startsWith("/crea"),
        tabs: charId != null ? [
          { label: "Scheda", to: pg(), end: true },
          { label: "Level up", to: pg("/level-up") },
          { label: "Routine", to: pg("/routine") },
          { label: "Plancia del PG", to: pg("/plancia") },
        ] : [],
      },
      {
        key: "mondo", label: "Mondo", icon: "world", to: "/master/forgia", badge: lavori,
        match: (p) => p.startsWith("/master/forgia") || p.startsWith("/master/simulatore") || p.startsWith("/master/png") || p.startsWith("/master/abilita") || p.startsWith("/master/catalogo") || p.startsWith("/legami") || p.startsWith("/master/visione") || p.startsWith("/master/lavori"),
        tabs: [
          { label: "Forgia", to: "/master/forgia" }, { label: "Abilità", to: "/master/abilita" }, { label: "Catalogo", to: "/master/catalogo" }, { label: "PNG", to: "/master/png" }, { label: "Lavori", to: "/master/lavori", badge: lavori },
          { label: "Legami", to: "/legami" }, { label: "Visione", to: "/master/visione" }, { label: "Simulatore", to: "/master/simulatore" },
        ],
      },
      {
        key: "campagna", label: "Campagna", icon: "flag", to: "/master",
        match: (p) => p === "/master" || p.startsWith("/master/amministrazione") || p.startsWith("/master/missioni") || p.startsWith("/master/regni") || p.startsWith("/master/organizzazioni") || p.startsWith("/master/calendario") || p.startsWith("/diario"),
        tabs: [
          { label: "Sessioni e regole", to: "/master", end: true },
          { label: "Calendario", to: "/master/calendario" },
          { label: "Missioni", to: "/master/missioni" },
          { label: "Regni", to: "/master/regni" },
          { label: "Organizzazioni", to: "/master/organizzazioni" },
          { label: "Diario", to: "/diario" },
          { label: "Amministrazione", to: "/master/amministrazione" },
        ],
      },
    ];
  }
  return [
    {
      key: "personaggio", label: "Personaggio", icon: "pg", to: pg(), charPicker: true,
      match: (p) => (isChar(p) && charSub(p) !== "/plancia") || p.startsWith("/crea"),
      tabs: charId != null ? [{ label: "Scheda", to: pg(), end: true }, { label: "Level up", to: pg("/level-up") }, { label: "Routine", to: pg("/routine") }] : [],
    },
    {
      key: "gioca", label: "Gioca", icon: "dice", to: pg("/plancia"), dot: battle,
      match: (p) => (isChar(p) && charSub(p) === "/plancia") || p.startsWith("/scontro") || p.startsWith("/economia"),
      tabs: [{ label: "Tavolo", to: pg("/plancia") }, { label: "Economia", to: "/economia" },
        ...(battle ? [{ label: "Scontro", to: "/scontro", dot: true }] : [])],
    },
    richieste,
    {
      key: "organizzazioni", label: "Organizzazioni", icon: "flag", to: "/organizzazioni",
      match: (p) => p.startsWith("/organizzazioni"), tabs: [],
    },
    {
      key: "diario", label: "Diario", icon: "book", to: "/diario",
      match: (p) => p.startsWith("/diario") || p.startsWith("/legami") || p.startsWith("/regni") || p.startsWith("/calendario"),
      tabs: [{ label: "Pagine", to: "/diario" }, { label: "Calendario", to: "/calendario" }, { label: "Legami", to: "/legami" }, { label: "Regni", to: "/regni" }],
    },
  ];
}

export function activeSection(list: NavSection[], path: string): NavSection | null {
  return list.find((s) => s.match(path)) ?? null;
}
