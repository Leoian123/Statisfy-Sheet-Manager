// Mock in memoria del backend, attivo solo con VITE_MOCK=1 (npm run dev:mock).
// Simula il server: qui (e solo qui) le regole sono replicate dal mockup per poter sviluppare senza backend.
import type {
  Campaign, Character, CharacterSummary, ClassDef, Derived, DerivedFmt, Issue, Npc,
  OwnedResource, RegnoBreve, RegnoPartenza, Resources, Roll, RollCall, RollCrit, RollMod, RollRequest, RulesConfig, SlotDef, StatRow, User,
} from "./types";

/* La modalità dimostrativa non ha il catalogo degli oggetti (revisione 0049, pacchetti A e C): la scheda esce con
   `oggetti` vuoto e nessuna formula legge un oggetto. «Difesa equip» e «Blocco scudo» restano nelle formule e valgono
   0, come nel server (scelta 3043). */
type Equip = { difesa: number; difesaMagica: number; blocco: number };
const SENZA_EQUIP: Equip = { difesa: 0, difesaMagica: 0, blocco: 0 };

type Res = { status: number; data: unknown };

/* ---------- Regole (copia di mockup/rules.js) ---------- */
const SOURCES = ["iniziale", "creazione", "investiti", "levelup", "altro", "titoli", "oggetti"] as const;
const statTotal = (r: Partial<StatRow>) => SOURCES.reduce((s, k) => s + (Number(r[k]) || 0), 0);

type Calc = { t: Record<string, number>; eq: Equip; mg: Character["magia"]; has: (code: string) => boolean };
interface Def {
  key: string; label: string; fmt: DerivedFmt; src: string; cap?: number; disputed?: boolean;
  /** derivata di una statistica avanzata: vale solo se il PG ha quella statistica */
  onlyIf?: string;
  calc: (x: Calc) => number; formula: (x: Calc) => string; explain?: (x: Calc) => string; note?: (x: Calc) => string;
}
const div = (mg: Calc["mg"]) => Math.max(10, 100 - 10 * ((mg.nucleo || 0) + (mg.talenti || 0)));
const f = (s: string) => () => s;
const DEFS: Def[] = [
  { key: "hp", label: "Vita (HP) max", fmt: "int", src: "Regole", calc: ({ t }) => 100 + t.VIT * 15, formula: f("100 + VIT×15") },
  { key: "mp", label: "Mana (MP) max", fmt: "int", src: "Regole", calc: ({ t }) => 50 + t.INT * 10, formula: f("50 + INT×10") },
  { key: "sp", label: "Stamina (SP) max", fmt: "int", src: "Regole (confermata il 19/11/2026)", calc: ({ t }) => 50 + (t.STR + t.DEX) * 5, formula: f("50 + (STR+DEX)×5") },
  { key: "carico", label: "Carico massimo", fmt: "kg", src: "Regole", calc: ({ t }) => 50 + t.STR * 2, formula: f("50 + STR×2 kg") },
  // Con la Fortuna (LCK) l'Evasione è (DEX + LCK)/20
  { key: "evasione", label: "Evasione", fmt: "pct", src: "Regole", calc: ({ t }) => (t.DEX + (t.LCK ?? 0)) / 20,
    formula: ({ has }) => (has("LCK") ? "(DEX + LCK) / 20 %" : "DEX / 20 %"),
    explain: ({ t, has }) => (has("LCK") ? `(${t.DEX} + ${t.LCK}) / 20` : `${t.DEX} / 20`) },
  { key: "precisione", label: "Precisione", fmt: "pct", src: "Regole", calc: ({ t }) => 70 + t.DEX / 10, formula: f("70 + DEX/10 %") },
  { key: "regen", label: "Regen HP", fmt: "permin", src: "Regole", calc: ({ t }) => t.VIT / 10, formula: f("VIT / 10 HP/min") },
  { key: "bonusExp", label: "Bonus EXP", fmt: "pct", src: "Regole", calc: ({ t }) => t.INT / 20, formula: f("INT / 20 %") },
  { key: "moltFis", label: "Molt. danno fisico", fmt: "mult", src: "Regole", calc: ({ t }) => 1 + t.STR / 100, formula: f("1 + STR/100") },
  { key: "moltMag", label: "Molt. danno magico", fmt: "mult", src: "Regole (decisa il 19/11/2026)",
    calc: ({ t, mg }) => 1 + t.INT / div(mg), formula: ({ mg }) => `1 + INT/${div(mg)}`, explain: ({ t, mg }) => `1 + ${t.INT}/${div(mg)}`,
    note: ({ mg }) => `Divisore base 100, −10 per ogni grado di nucleo e talento magico (nucleo ${mg.nucleo}, talenti ${mg.talenti}).` },
  { key: "difesa", label: "Difesa", fmt: "int1", src: "Regole (decisa il 19/11/2026)",
    calc: ({ t, eq }) => t.VIT / 10 + eq.difesa * (1 + t.VIT / 100), formula: f("VIT/10 + Difesa equip × (1 + VIT/100)"),
    explain: ({ t, eq }) => `${t.VIT}/10 + ${eq.difesa} × (1 + ${t.VIT}/100)`, note: f("Si sottrae al danno fisico subito (minimo 1).") },
  { key: "difesaMag", label: "Difesa magica", fmt: "int1", src: "Regole (decisa il 19/11/2026)",
    calc: ({ t, eq }) => t.INT / 10 + eq.difesaMagica * (1 + t.INT / 100), formula: f("INT/10 + Difesa magica equip × (1 + INT/100)"),
    explain: ({ t, eq }) => `${t.INT}/10 + ${eq.difesaMagica} × (1 + ${t.INT}/100)`, note: f("Riduce gli effetti magici ostili; il danno magico diretto ignora la Difesa fisica.") },
  { key: "iniziativa", label: "Iniziativa", fmt: "dec", src: "Regole (decisa il 19/11/2026)", calc: ({ t }) => 10 + t.DEX / 10, formula: f("10 + DEX/10"),
    note: f("Ordine di turno decrescente; a parità agisce chi ha più DEX.") },
  { key: "critico", label: "Prob. critico", fmt: "pct", src: "Regole (decisa il 19/11/2026)", cap: 75, calc: ({ t }) => 5 + t.DEX / 40,
    formula: f("5 + DEX/40 % (max 75%)"), note: f("Il critico raddoppia il danno. I bonus degli oggetti si sommano, sempre entro il 75%.") },
  { key: "blocco", label: "Prob. blocco", fmt: "pct", src: "Regole (decisa il 19/11/2026)", cap: 75,
    calc: ({ t, eq }) => (eq.blocco > 0 ? eq.blocco + t.STR / 40 : 0), formula: f("Blocco scudo + STR/40 % (solo con scudo, max 75%)"),
    explain: ({ t, eq }) => (eq.blocco > 0 ? `${eq.blocco} + ${t.STR}/40` : "nessuno scudo equipaggiato → 0"), note: f("Un blocco riuscito annulla il colpo.") },
  { key: "attacchi", label: "Attacchi per turno", fmt: "dec", src: "Regole", calc: ({ t }) => 1 + t.DEX * 0.005, formula: f("1 + DEX×0.005") },
  { key: "velocita", label: "Velocità movimento", fmt: "pct", src: "Regole", calc: ({ t }) => 100 + t.DEX / 5, formula: f("100 + DEX/5 %") },
  { key: "resVeleni", label: "Res. veleni", fmt: "pct", src: "Regole", calc: ({ t }) => t.VIT / 5, formula: f("VIT / 5 %") },
  { key: "resElementi", label: "Res. elementi", fmt: "pct", src: "Regole", calc: ({ t }) => t.VIT / 10, formula: f("VIT / 10 %") },
  // Derivate delle statistiche avanzate
  { key: "bonusFortuna", label: "Bonus Fortuna sui tiri", fmt: "dec", src: "Regole", onlyIf: "LCK", calc: ({ t }) => t.LCK / 100, formula: f("LCK / 100") },
  { key: "ki", label: "KI max", fmt: "int", src: "Regole", onlyIf: "KI", calc: ({ t }) => 100 + t.KI * 8, formula: f("100 + KI×8"),
    note: f("Risorsa come Vita e Mana: si spende in combattimento e rigenera a fine turno.") },
  { key: "kiCombat", label: "Regen KI in combattimento", fmt: "dec", src: "Regole", onlyIf: "KI", calc: ({ t }) => t.VIT / 30, formula: f("VIT / 30 a turno") },
  { key: "kiFuori", label: "Regen KI fuori combattimento", fmt: "permin", src: "Regole", onlyIf: "KI", calc: ({ t }) => t.VIT / 15, formula: f("VIT / 15 al minuto") },
  { key: "kiMeditazione", label: "Regen KI in meditazione", fmt: "permin", src: "Regole", onlyIf: "KI", calc: ({ t }) => t.VIT / 5, formula: f("VIT / 5 al minuto") },
];

function totalsOf(stats: Partial<StatRow>[]): Record<string, number> {
  const o: Record<string, number> = { STR: 0, DEX: 0, VIT: 0, INT: 0 };
  for (const r of stats) if (r.code) o[r.code] = statTotal(r);
  return o;
}
function derivedOf(stats: Partial<StatRow>[], ib: Record<string, number> = {}, eq?: Partial<Equip>, mg?: Partial<Character["magia"]>): Derived[] {
  const x: Calc = {
    t: totalsOf(stats),
    eq: { ...SENZA_EQUIP, ...(eq || {}) },
    mg: { nucleo: 0, talenti: 0, ...(mg || {}) },
    has: (code) => stats.some((r) => r.code === code),
  };
  return DEFS.filter((d) => !d.onlyIf || x.has(d.onlyIf)).map((d) => {
    const raw = d.calc(x);
    const base = d.cap != null ? Math.min(d.cap, raw) : raw;
    const bonus = Number(ib[d.key]) || 0;
    const value = d.cap != null ? Math.min(d.cap, base + bonus) : base + bonus;
    const formula = d.formula(x);
    const explain = d.explain ? d.explain(x)
      : formula.replace(/ \(.*\)$/, "").replace(/ %$/, "").replace(/\b(STR|DEX|VIT|INT|LCK|KI)\b/g, (m) => String(x.t[m] ?? m));
    return { key: d.key, label: d.label, fmt: d.fmt, base, bonus, value, formula, explain, src: d.src, note: d.note ? d.note(x) : null, cap: d.cap ?? null, disputed: false };
  });
}


/* ---------- Gli slot (copia di backend/app/rules.SLOTS) ---------- */
const SLOT_DEFS: SlotDef[] = [
  { key: "testa", label: "Testa", side: "left" }, { key: "collo", label: "Collo", side: "left" },
  { key: "spalle", label: "Spalle", side: "left" }, { key: "mantello", label: "Mantello", side: "left" },
  { key: "torso", label: "Torso", side: "left" }, { key: "polsi", label: "Polsi", side: "left" },
  { key: "mani", label: "Mani", side: "right" }, { key: "cintura", label: "Cintura", side: "right" },
  { key: "gambe", label: "Gambe", side: "right" }, { key: "piedi", label: "Piedi", side: "right" },
  { key: "anello1", label: "Anello", side: "right" }, { key: "anello2", label: "Anello", side: "right" },
  { key: "ninnolo1", label: "Ninnolo", side: "bottom" }, { key: "ninnolo2", label: "Ninnolo", side: "bottom" },
  { key: "manoPrincipale", label: "Mano principale", side: "bottom" }, { key: "manoSecondaria", label: "Mano secondaria", side: "bottom" },
];
type RulesIn = { stats: StatRow[]; magia: Character["magia"]; level: number };
/** Le statistiche con la colonna «Oggetti» a 0: nessun oggetto dà statistiche finché non arriva il pacchetto B. */
const applied = (c: RulesIn) => ({ stats: c.stats.map((r) => ({ ...r, oggetti: 0 })) });
const derivedFor = (c: RulesIn) => derivedOf(applied(c).stats, {}, SENZA_EQUIP, c.magia);

const POWER_RANKS = [
  { min: 1, name: "Soldato Semplice" }, { min: 100, name: "Guerriero Scelto" }, { min: 200, name: "Guerriero Importante" },
  { min: 300, name: "Eroe" }, { min: 400, name: "Leggenda" }, { min: 500, name: "Mito" }, { min: 600, name: "Divinità" },
];
const powerRank = (lvl: number) => [...POWER_RANKS].reverse().find((r) => lvl >= r.min)!.name;

const RULES: RulesConfig = {
  creation: { base: 10, bonus_points: 20, min: 1, name_min: 3, name_max: 15 },
  level: { auto_per_level: 1, free_per_level: 10, talent_every: 5 },
  sources: [
    { key: "iniziale", label: "Iniziale", help: "Valore di partenza della statistica" },
    { key: "creazione", label: "Creazione", help: "Punti bonus assegnati in creazione (20 da distribuire)" },
    { key: "investiti", label: "Investiti", help: "Punti liberi del level up investiti dal giocatore (+10 per livello)" },
    { key: "levelup", label: "Level up", help: "Incremento automatico: +1 a ogni statistica per livello" },
    { key: "altro", label: "Altro", help: "Bonus da talenti, oggetti permanenti o eventi" },
    { key: "titoli", label: "Titoli", help: "Somma dei bonus dei titoli posseduti" },
  ],
  grades: ["Assoluto Novizio", "Novizio", "Praticante", "Amatore", "Dilettante", "Specializzando", "Abile", "Esperto", "Professionista", "Maestro"],
  rarities: [
    ["Comune", 1, 15, 30], ["Non Comune", 2, 30, 60], ["Raro", 3, 60, 120], ["Epico", 4, 120, 250], ["Unico", 5, 250, 500],
    ["Leggendario", 6, 500, 1000], ["Mitico", 7, 1000, 2000], ["Divino", 8, 2000, null],
  ].map(([name, grade, a, b]) => ({
    name: name as string, key: String(name).toLowerCase().replace(/\s+/g, ""), grade: grade as number,
    weapon_base: [a as number, b as number | null], creature_mult: Math.pow(grade as number, 3),
  })),
  positions: ["Mischia", "Media distanza", "Lunga distanza", "Elevato", "Coperto"],
  power_ranks: POWER_RANKS,
  slots: SLOT_DEFS,
};
/* Le classi della modalità dimostrativa: qui non c'è il catalogo, quindi restano un elenco (con un id numerico,
   come le classi del catalogo vere). */
const CLASSI: ClassDef[] = [
    { id: 1, name: "Guerriero", skill: "Attacco Possente", skill_text: "+50% danno fisico", cost: "15 SP", cooldown: 3,
      equip: [
        { name: "Spada di Ferro", type: "Arma", weight: 3, stats_text: "Una mano · Base 20" },
        { name: "Armatura di Cuoio Rinforzato", type: "Armatura", weight: 5, stats_text: "Difesa 5" },
        { name: "Scudo di Legno", type: "Scudo", weight: 4, stats_text: "Blocco 20%" }] },
    { id: 2, name: "Mago", skill: "Dardo Magico", skill_text: "Colpisce sempre", cost: "20 MP", cooldown: 1,
      equip: [
        { name: "Bastone di Frassino", type: "Arma", weight: 3, stats_text: "Due mani · Base 18 · +10% Mana" },
        { name: "Vesti di Stoffa", type: "Armatura", weight: 2, stats_text: "+3 Regen Mana" },
        { name: "Grimorio Basilare", type: "Libro", weight: 1, stats_text: "Dardo Magico + 2 slot liberi" }] },
    { id: 3, name: "Ladro", skill: "Colpo Furtivo", skill_text: "+100% critico se non visto", cost: "10 SP", cooldown: 2,
      equip: [
        { name: "Daga Affilata", type: "Arma", weight: 1, stats_text: "Una mano · Base 15 · +5% Critico" },
        { name: "Armatura di Cuoio Morbido", type: "Armatura", weight: 4, stats_text: "+10% Evasione" },
        { name: "Kit da Scasso", type: "Strumento", weight: 1, stats_text: "Grimaldelli e lime" }] },
    { id: 4, name: "Chierico", skill: "Cura Minore", skill_text: "Ripristina 40–60 HP", cost: "25 MP", cooldown: 1,
      equip: [
        { name: "Mazza Benedetta", type: "Arma", weight: 3, stats_text: "Una mano · Base 20 · +10% vs non-morti" },
        { name: "Vesti Sacre", type: "Armatura", weight: 2, stats_text: "Difesa magica 5" },
        { name: "Simbolo Sacro", type: "Accessorio", weight: 0.5, stats_text: "Tenuto in mano secondaria · Focus divino" }] },
];

/* ---------- Dati ---------- */
const USERS: (User & { password: string })[] = [
  { id: 1, username: "master", password: "master", display_name: "Il Narratore", role: "master" },
  ...[1, 2, 3, 4, 5, 6].map((i) => ({ id: i + 1, username: `giocatore${i}`, password: `giocatore${i}`, display_name: `Giocatore ${i}`, role: "player" as const })),
];

/** D291, D298 (revisione 0067): i regni sono entità per id; la demo ne ha alcuni, con le loro opportunità. */
const REGNI: RegnoPartenza[] = [
  { id: 1, nome: "Valeria", opportunita: "Uno start semplice e frugale: il regno più comune per iniziare. Moneta: la corona." },
  { id: 2, nome: "Qadesh", opportunita: "Terre sconfinate ed esotiche: sole, sabbia e rotte carovaniere." },
  { id: 3, nome: "Mysteria", opportunita: "Essere buttato nella mischia: potere, segreti e dodici famiglie." },
  { id: 4, nome: "Impero Celeste", opportunita: "Il wuxia: le arti marziali e le Tre Vie del continente orientale." },
];
function regnoBreve(id: number | null | undefined): RegnoBreve | null {
  const r = REGNI.find((x) => x.id === id);
  return r ? { id: r.id, nome: r.nome, archiviato: false } : null;
}
function regni(nome: string): Pick<Character, "regno_di_partenza" | "cittadinanza"> {
  const id = REGNI.find((x) => x.nome === nome)?.id;
  return { regno_di_partenza: regnoBreve(id), cittadinanza: regnoBreve(id) };
}
type Stored = Omit<Character, "derived" | "totals" | "free_points" | "power_rank" | "next_talent_level" | "oggetti" | "risorse" | "status" | "abilita" | "titoli" | "talenti" | "classi" | "razza">;

const st = (code: string, name: string, kind: "base" | "avanzata", iniziale: number, creazione: number, investiti: number, levelup: number, altro: number, titoli: number, note?: string): StatRow =>
  ({ code, name, kind, iniziale, creazione, investiti, levelup, altro, titoli, oggetti: 0, note: note ?? null, total: 0 });

const emptyProfile = { eta: "", sesso: "", patria: "", alleanze: "", capelli: "", occhi: "", abbigliamento: "", segni: "", statura: "" };
const emptyLists = { famigli: { controllo: 1, legati: 0, esemplari: [] }, maledizioni: [], reputation: [] };
// D344 (revisione 0074): i pet di Kelvin sono esemplari legati; le specie e le abilità nate dalla conversione sono abbozzi
const specieMock = (id: number, nome: string) => ({ id, nome, rarita: null, rarita_nome: "", cavalcabile: false, livello_riferimento: 1, abbozzo: true });
const abMock = (id: number, abilita_id: number, nome: string, grado: number, pct: number) =>
  ({ id, abilita_id, nome, tipo: "skill", descrizione: "", grado, pct, x: 10, da: "sua" as const });

const kelvin: Stored = {
  id: 1, owner_id: 2, owner_name: "Giocatore 1", name: "Kelvin", classe: "Domatore", level: 77, exp_pct: 0, ...regni("Valeria"), pvp: "Bianco",
  gilda: { nome: "—", ruolo: "Nessuna gilda" }, profile: { ...emptyProfile },
  stats: [
    st("STR", "Forza", "base", 10, 0, 84, 76, 0, 0), st("DEX", "Destrezza", "base", 10, 0, 401, 76, 0, 5),
    st("VIT", "Vitalità", "base", 10, 20, 75, 76, 0, 5), st("INT", "Intelligenza", "base", 10, 0, 0, 76, 0, 0),
    st("FIN", "Finesse", "avanzata", 0, 0, 200, 35, 354, 60, "Altro = talento Finesse IV: (somma+titoli)×1,2"),
    st("AUT", "Autorità", "avanzata", 5, 0, 0, 7, 0, 50, "Sbloccata al livello 70"),
  ],
  magia: { nucleo: 4, talenti: 0 },
  resources: { hp: 2410, mp: 640, sp: 2900 },
  famigli: { controllo: 2, legati: 2, esemplari: [
    { id: 1, nome: "Celsius", nome_proprio: "Celsius", specie: specieMock(901, "Topo dei Ghiacci"), livello: 56, exp_pct: 0, viva: true,
      descrizione: "Passiva: Aura di gelo", statistiche: [], risorse: [], legame_id: 1, maledizioni: [],
      abilita: [abMock(1, 911, "Mimetismo nella neve", 4, 10), abMock(2, 912, "Morso glaciale", 6, 30)] },
    { id: 2, nome: "Fahrenheit", nome_proprio: "Fahrenheit", specie: specieMock(902, "Wyrm del Fuoco"), livello: 3, exp_pct: 0, viva: true,
      descrizione: "Passiva: Immunità alla lava", statistiche: [], risorse: [], legame_id: 2, maledizioni: [], abilita: [abMock(3, 913, "Ignis", 9, 0)] },
  ] },
  // D341, D343 (revisione 0073): la maledizione è uno status del ramo «Maledizione» addosso, con la descrizione di prima
  maledizioni: [{
    id: 1, status_id: 322, nome: "Braccio degli antichi", polarita: "cattivo", durata_s: null, turni: 0, stack: 1, valore: 0,
    descrizione: "Il braccio destro è posseduto da uno spirito antico.\nBonus: +20% FOR nelle prove con il braccio posseduto\nMalus: −2 livelli di skill nei lavori di precisione",
    chiave: "", origine_voce_id: null, applicata_at: "", veicolo: "mano", visibile: true,
    flags: ["maledizione", "non_dissolvibile", "persiste_alla_morte"], effetti: [], concede: [],
  }],
  reputation: [
    { scope: "Regionale", target: "Valeria", value: 340, range: 1000, label: "Benvoluto" },
    { scope: "PNG", target: "Marta la Locandiera", value: 6, range: 10, label: "Fiducia" },
    { scope: "Cosmica", target: "Luxor", value: 0, range: 0, label: "Neutrale" },
  ],
  combat: {
    position: "Media distanza", turn: 1,
    cooldowns: [{ name: "Comando: Battaglia", turns: 2 }, { name: "Comando: Sottomissione", turns: 4 }],
    log: [],
  },
  death: null,
};

const clone = <T,>(x: T): T => JSON.parse(JSON.stringify(x)) as T;
/* Catalogo delle risorse della modalità dimostrativa. Nel programma vero sta nel database (backend/app/risorse.py) e
   il Master può aggiungerne: qui è un elenco di dati di prova, letto come lo leggerebbe il server. Una risorsa è
   posseduta se la scheda ne ha il massimo fra le derivate; `turno` = quanto recupera a fine turno di scontro. */
interface MockRisorsa {
  id: number; code: string; codice: string; name: string; colore: string; di_sistema: boolean;
  turno?: (max: number, d: Record<string, number>) => number;
}
const MOCK_RISORSE: MockRisorsa[] = [
  { id: 1, code: "hp", codice: "HP", name: "Vita", colore: "var(--hp)", di_sistema: true },
  { id: 2, code: "mp", codice: "MP", name: "Mana", colore: "var(--mp)", di_sistema: true, turno: (max) => (max * 15) / 100 },
  { id: 3, code: "sp", codice: "SP", name: "Stamina", colore: "var(--sp)", di_sistema: true, turno: (max) => (max * 25) / 100 },
  { id: 4, code: "ki", codice: "KI", name: "KI", colore: "var(--ki)", di_sistema: false, turno: (_max, d) => d.kiCombat ?? 0 },
];
type ResKey = string;
const derivedMap = (c: RulesIn) => Object.fromEntries(derivedFor(c).map((x) => [x.key, x.value]));
/** Le risorse che la scheda possiede, dal catalogo (come risorse.pubbliche del server). */
function risorseOf(c: RulesIn & { resources?: Resources }): OwnedResource[] {
  const d = derivedMap(c);
  return MOCK_RISORSE.filter((r) => r.code in d).map((r) => ({
    id: r.id, code: r.code, codice: r.codice, name: r.name, colore: r.colore, di_sistema: r.di_sistema,
    value: c.resources?.[r.code] ?? d[r.code], max: d[r.code], aspetto: "barra",
    turno: r.turno ? r.turno(d[r.code], d) : null,  // esatto, come il server: si arrotonda solo quando si mostra
  }));
}
/** Massimi delle risorse possedute: {chiave: massimo} (come serialize.maxes_of). */
function maxesOf(c: RulesIn): Resources {
  return asRes(Object.fromEntries(risorseOf(c).map((r) => [r.code, r.max])));
}
/** Applica `fn` a ogni risorsa presente. */
const asRes = (o: Record<string, number>) => o as unknown as Resources;
const mapRes = (r: Resources, fn: (v: number, k: ResKey) => number) =>
  asRes(Object.fromEntries(Object.entries(r).map(([k, v]) => [k, fn(v, k as ResKey)])));
/** Risorse entro i massimi: una mancante (KI appena sbloccato) parte dal massimo, una non più valida sparisce. */
function clampRes(c: Stored) {
  const mx = maxesOf(c);
  c.resources = mapRes(mx, (m, k) => Math.min(c.resources[k] ?? m, m));
}

/** Gli altri PG: dati reali da backend/app/seed.py (OTHERS), cioè dalle schede Excel STATISFY. */
type RealIn = Pick<Stored, "name" | "classe" | "level" | "exp_pct" | "regno_di_partenza" | "cittadinanza" | "pvp" | "gilda" | "stats"> & Partial<Stored>;
function real(id: number, owner: number, data: RealIn): Stored {
  const c: Stored = {
    id, owner_id: owner + 1, owner_name: `Giocatore ${owner}`,
    magia: { nucleo: 0, talenti: 0 }, resources: { hp: 0, mp: 0, sp: 0 }, ...clone(emptyLists),
    combat: { position: "Mischia", turn: 1, cooldowns: [], log: [] }, death: null, profile: { ...emptyProfile }, ...data,
  };
  if (!data.resources) c.resources = maxesOf(c);
  return c;
}

const db = {
  nextId: 7,
  chars: [
    kelvin,
    real(2, 2, {
      name: "Eric", classe: "Faro della Civiltà", level: 110, exp_pct: 0, ...regni("Valeria"), pvp: "Bianco",
      gilda: {"nome": "Eclissi", "ruolo": "Capo"},
      stats: [
        st("STR", "Forza", "base", 10, 0, 0, 109, 0, 213),
        st("DEX", "Destrezza", "base", 10, 5, 0, 109, 0, 220),
        st("VIT", "Vitalità", "base", 10, 5, 0, 109, 0, 410),
        st("INT", "Intelligenza", "base", 10, 10, 1000, 109, 30, 283),
        st("CHA", "Carisma", "avanzata", 5, 0, 90, 109, 0, 265),
        st("WIS", "Saggezza", "avanzata", 5, 0, 0, 129, 0, 180, "Excel: Punti Level Up 129, più dei 109 level up del livello 110"),
      ],
    }),
    real(3, 3, {
      name: "Corax", classe: "Monaco", level: 181, exp_pct: 0, ...regni("Valeria"), pvp: "Grigio",
      gilda: {"nome": "Pugno di Raijin", "ruolo": "Ufficiale"},
      stats: [
        st("STR", "Forza", "base", 10, -2, 150, 185, 0, 180, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
        st("DEX", "Destrezza", "base", 10, 10, 300, 185, 0, 235, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
        st("VIT", "Vitalità", "base", 10, -3, 100, 185, 20, 193, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
        st("INT", "Intelligenza", "base", 10, 15, 300, 185, 62, 156, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
        st("SHA", "Shadow", "avanzata", 5, 0, 300, 178, 10, 220),
        st("KI", "KI", "avanzata", 5, 10, 430, 144, 0, 140),
        st("CHA", "Carisma", "avanzata", 10, 0, 100, 108, 30, 150, "Titoli: +150 dai bonus CHA dei titoli (nell’Excel la cella Punti Titoli era 0 senza formula)"),
      ],
    }),
    real(4, 4, {
      name: "Deniel", classe: "Guerriero", level: 110, exp_pct: 0, ...regni("Valeria"), pvp: "Bianco",
      gilda: {"nome": "—", "ruolo": ""},
      stats: [
        st("STR", "Forza", "base", 10, 15, 600, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
        st("DEX", "Destrezza", "base", 10, 5, 100, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
        st("VIT", "Vitalità", "base", 10, 0, 390, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
        st("INT", "Intelligenza", "base", 10, 0, 0, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
      ],
    }),
    real(5, 5, {
      name: "Connor", classe: "Guerriero", level: 111, exp_pct: 0, ...regni("Qadesh"), pvp: "Bianco",
      gilda: {"nome": "—", "ruolo": ""},
      stats: [
        st("STR", "Forza", "base", 10, 10, 150, 110, 0, 13),
        st("DEX", "Destrezza", "base", 10, 5, 163, 110, 0, 0),
        st("VIT", "Vitalità", "base", 10, 5, 731, 110, 0, 40),
        st("INT", "Intelligenza", "base", 10, 0, 56, 110, 0, 25),
        st("CHA", "Carisma", "avanzata", 0, 0, 0, 69, 0, 30),
      ],
    }),
    real(6, 6, {
      name: "Dante", classe: "Ladro", level: 120, exp_pct: 0, ...regni("Valeria"), pvp: "Rosso",
      gilda: {"nome": "—", "ruolo": ""},
      stats: [
        st("STR", "Forza", "base", 10, 0, 0, 119, 0, 0),
        st("DEX", "Destrezza", "base", 10, 10, 0, 119, 0, 0),
        st("VIT", "Vitalità", "base", 10, 0, 0, 119, 0, 0),
        st("INT", "Intelligenza", "base", 10, 10, 0, 119, 0, 0),
        st("LCK", "Fortuna", "avanzata", 5, 0, 1190, 113, 25, 0, "Fortuna: la gimmick di Dante. Altro = +25 dal talento Re dei Giochi. Entra nell’Evasione: (DEX + LCK)/20"),
      ],
    }),
  ] as Stored[],
  campaign: {
    id: 1, name: "Campagna di Alba Chiara", session: 15, master_name: "Il Narratore",
  } as Campaign,
  npcs: [
    { id: 1, name: "Marta la Locandiera", level: 12, race: "Umana", place: "Alba Chiara — Il Gallo Storto", role: "Locandiera, informatrice", trust: "Buono",
      knows: "Sa che Kelvin è un Immortale e che cerca uova di Wyrm.", debts: "Kelvin le deve un favore (2 notti non pagate).", last: "Sessione 14 — gli ha venduto una mappa delle grotte.", secret: "Paga una tassa ai contrabbandieri del porto.",
      history: [{ session: 14, text: "Gli ha venduto una mappa delle grotte.", at: "2026-11-10T20:00:00Z" }] },
    { id: 2, name: "Capitano Orsino", level: 95, race: "Umano", place: "Alba Chiara — Caserma", role: "Capitano della guardia", trust: "Neutrale",
      knows: "Conosce Kelvin solo di nome.", debts: "—", last: "Sessione 11 — ha multato Dante per rissa.", secret: "Ha perso il fratello contro un Wyrm del Fuoco.", history: [] },
    { id: 3, name: "Fra' Teodoro", level: 40, race: "Umano", place: "Tempio di Luxor", role: "Chierico, guaritore", trust: "Eccellente",
      knows: "Ha curato la maledizione di Kelvin per due volte.", debts: "Kelvin ha promesso una donazione di 50 Corone.", last: "Sessione 13 — ha studiato il Braccio degli antichi.", secret: "Sospetta che lo spirito nel braccio sia un antico re.", history: [] },
  ] as Npc[],
  issues: [
    { id: 1, title: "Moltiplicatore danno magico", text: "Le schede usano INT/50, INT/60 e INT/80. Serve un divisore unico.", sev: "bad", resolved: true,
      decision: "1 + INT/100. Ogni grado di nucleo magico o talento apposito abbassa il divisore di 10 (90, 80, …, minimo 10)." },
    { id: 2, title: "Stamina assente nell'Excel", text: "Il regolamento definisce SP = 50 + (STR+DEX)×5, ma nessuna scheda la calcola.", sev: "warn", resolved: true,
      decision: "Confermata SP = 50 + (STR+DEX)×5. Va aggiunta al modello e calcolata in automatico." },
    { id: 3, title: "Scala di rarità", text: "Combat unisce Unico/Leggendario, il Crafting li separa e aggiunge Evolutivo; i titoli aggiungono Divino.", sev: "warn", resolved: true,
      decision: "Scala unica a 8 gradi: Comune, Non Comune, Raro, Epico, Unico, Leggendario, Mitico, Divino." },
    { id: 4, title: "Punti Level Up incoerenti", text: "Corax (lv 181) ha 185 punti invece di 180 su STR, DEX, VIT e INT; Deniel (lv 110) ne ha 110 invece di 109; Eric (lv 110) ha 129 punti su WIS, più dei 109 level up.", sev: "warn",
      resolved: true, decision: "Si tengono come nell'Excel (deciso dal Master il 20/11/2026): i punti restano e sono annotati sulla statistica." },
    { id: 5, title: "Formule non definite", text: "Difesa, iniziativa, probabilità di critico e di blocco non hanno formula.", sev: "bad", resolved: true,
      decision: "Difesa = VIT/10 + Difesa equip × (1 + VIT/100); Iniziativa = 10 + DEX/10; Critico = 5 + DEX/40 % (max 75%); Blocco = Blocco scudo + STR/40 % (solo con scudo, max 75%)." },
  ] as Issue[],
};

/* ---------- Helper ---------- */
const ok = (data: unknown, status = 200): Res => ({ status, data: clone(data) });
const err = (status: number, detail: string): Res => ({ status, data: { detail } });
const dmax = (c: Stored, k: string) => derivedFor(c).find((d) => d.key === k)!.value;
const nf = (x: number) => Math.round(x).toLocaleString("it-IT");

function full(c: Stored): Character {
  const a = applied(c);
  const stats = a.stats.map((r) => ({ ...r, total: statTotal(r) }));
  const t = totalsOf(a.stats);
  const used = c.stats.reduce((s, r) => s + (Number(r.investiti) || 0), 0);
  const total = (c.level - 1) * RULES.level.free_per_level;
  const every = RULES.level.talent_every;
  const resto = clone(c);
  return {
    ...resto, stats,
    oggetti: [],  // la modalità dimostrativa non ha il catalogo degli oggetti (revisione 0049)
    risorse: risorseOf(c),
    // la modalità dimostrativa non ha il catalogo degli status: porta solo le maledizioni, che sono status (D341)
    status: clone(c.maledizioni),
    abilita: [],  // né quello delle abilità
    titoli: [],   // né quello dei titoli (passo 9)
    talenti: [],  // né quello dei talenti (passo 10)
    classi: [], razza: null,  // né quelli di classi e razze (passo 11): la classe resta un testo
    derived: derivedFor(c), totals: t,
    free_points: { total, used, left: total - used }, power_rank: powerRank(c.level),
    next_talent_level: (Math.floor(c.level / every) + 1) * every,
  };
}
function summary(c: Stored): CharacterSummary {
  return { id: c.id, owner_id: c.owner_id, owner_name: c.owner_name, name: c.name, classe: c.classe, level: c.level, exp_pct: c.exp_pct,
    regno_di_partenza: c.regno_di_partenza, cittadinanza: c.cittadinanza, pvp: c.pvp, gilda: c.gilda, power_rank: powerRank(c.level), hp: c.resources.hp, hp_max: dmax(c, "hp") };
}
function log(c: Stored, text: string) {
  const n = c.combat.log.length;
  const at = (c.combat.log_at ?? []).slice(n ? -n : 0, n ? undefined : 0);
  c.combat.log_at = [...Array(n - at.length).fill(""), ...at, new Date().toISOString()].slice(-20);
  c.combat.log.push(`T${c.combat.turn} · ${text}`);
  if (c.combat.log.length > 20) c.combat.log = c.combat.log.slice(-20);
}

/* ---------- Tavolo: tiri d100 (come backend/app/routers/table.py) ---------- */
const table = { rolls: [] as (Roll & { secret: boolean })[], requests: [] as Omit<RollRequest, "char_name" | "roll_total" | "roll_natural" | "roll_crit">[], seq: 1 };
const MOD_KINDS = ["Abilità", "Titolo", "Talento", "Fortuna"] as const;
/* Dadi forzati per le prove (solo mock): da console `__mockDice(9, 9)` → il prossimo tiro dà 99 (decine 9, unità 9). */
const forcedDice: number[] = [];
(globalThis as unknown as { __mockDice: (...v: number[]) => void }).__mockDice = (...v: number[]) => { forcedDice.push(...v.map((x) => Math.abs(Math.trunc(x)) % 10)); };
function d10(): number {
  if (forcedDice.length) return forcedDice.shift()!;
  const a = new Uint32Array(1);
  for (;;) { crypto.getRandomValues(a); if (a[0] < 4294967290) return a[0] % 10; }
}
/** Critici del d100 (come table.crit_of): conta il naturale. Sopra: 100 super, 91–99 critico. Sotto: 1 super, 2–9 critico. */
export function critOf(natural: number, call: RollCall | null): RollCrit {
  if (call === "sopra") return natural === 100 ? "supercritico" : natural > 90 ? "critico" : null;
  if (call === "sotto") return natural === 1 ? "supercritico" : natural < 10 ? "critico" : null;
  return null;
}
const isCall = (v: unknown): v is RollCall => v === "sopra" || v === "sotto";
const charName = (id: number) => db.chars.find((c) => c.id === id)?.name ?? "PG eliminato";
function requestOut(q: (typeof table.requests)[number]): RollRequest {
  const r = q.roll_id ? table.rolls.find((x) => x.id === q.roll_id) : undefined;
  return { ...q, char_name: charName(q.char_id), roll_total: r ? r.total : null, roll_natural: r ? r.natural : null, roll_crit: r ? r.crit : null };
}
function checkMods(c: Stored, raw: unknown): RollMod[] | string {
  if (raw == null) return [];
  if (!Array.isArray(raw) || raw.length > 30) return "Dati non validi — mods: deve essere una lista (max 30).";
  const hasLuck = derivedFor(c).some((d) => d.key === "bonusFortuna");
  const names: Record<string, string[]> = {
    // nella modalità di prova non c'è il catalogo: abilità, titoli e talenti (che si allegano per id) non ci sono
    "Abilità": [], Titolo: [], Talento: [], Fortuna: hasLuck ? ["Bonus Fortuna sui tiri"] : [],
  };
  const out: RollMod[] = [];
  for (const m of raw as Record<string, unknown>[]) {
    const kind = m?.kind as (typeof MOD_KINDS)[number];
    if (!MOD_KINDS.includes(kind)) return "Dati non validi — mods.kind: valore non ammesso.";
    if (!Number.isInteger(m.mod) || Math.abs(m.mod as number) > 999) return "Dati non validi — mods.mod: deve essere un intero tra −999 e 999.";
    const name = String(m.name ?? "");
    if (!names[kind].includes(name)) return `«${name}» non è tra le voci di tipo ${kind} nella scheda di ${c.name}.`;
    out.push({ kind, name, mod: m.mod as number, text: String(m.text ?? "").slice(0, 300).trim() });
  }
  return out;
}
function newRoll(charId: number | null, me: User, reason: string, mods: RollMod[], secret: boolean, requestId: number | null, call: RollCall | null) {
  const tens = d10(), units = d10();
  const natural = tens * 10 + units || 100;
  const r = {
    id: table.seq++, char_id: charId, char_name: charId == null ? "Master" : charName(charId), by: charId == null ? "master" as const : "giocatore" as const,
    author_id: me.id, author_name: me.display_name, reason: reason.trim().slice(0, 120), tens, units, natural, mods,
    total: natural + mods.reduce((s, m) => s + m.mod, 0), call, crit: critOf(natural, call), secret, request_id: requestId, created_at: new Date().toISOString(),
  };
  table.rolls.push(r);
  return r;
}

/* ---------- Router ---------- */
export async function handle(method: string, path: string, body: unknown, token: string | null): Promise<Res> {
  await new Promise((r) => setTimeout(r, 120));
  const b = (body || {}) as Record<string, unknown>;

  if (method === "POST" && path === "/auth/login") {
    const u = USERS.find((x) => x.username === b.username && x.password === b.password);
    if (!u) return err(401, "Credenziali non valide.");
    const { password: _pw, ...user } = u;
    void _pw;
    return ok({ token: `mock-${u.id}`, user });
  }
  const uid = token?.startsWith("mock-") ? Number(token.slice(5)) : NaN;
  const found = USERS.find((x) => x.id === uid);
  if (!found) return err(401, "Sessione scaduta: accedi di nuovo.");
  const { password: _p, ...me } = found;
  void _p;
  const isMaster = me.role === "master";

  if (method === "GET" && path === "/auth/me") return ok(me);
  if (method === "GET" && path === "/rules") return ok(RULES);
  if (method === "GET" && path === "/regni/partenza") return ok(REGNI);
  if (method === "GET" && path === "/classi/creazione") {
    return ok(CLASSI.map((k) => ({ id: k.id, nome: k.name, equip: k.equip.map((e) => e.name), concede: [],
      descrizione: `Abilità iniziale: ${k.skill} (${k.cost}, ricarica ${k.cooldown} ${k.cooldown === 1 ? "turno" : "turni"}): ${k.skill_text}.` })));
  }
  if (method === "POST" && path === "/rules/preview") {
    const tolto = ["inventory", "item_bonus", "equip", "classe_id"].find((k) => k in b);
    if (tolto) return err(422, `${tolto}: non c'è più (revisione 0049). Gli oggetti sono copie del catalogo e li dà il Master.`);
    const stats = (b.stats as StatRow[]) || [];
    return ok({ totals: totalsOf(stats), derived: derivedOf(stats, {}, SENZA_EQUIP, b.magia as Character["magia"]) });
  }

  if (path === "/characters" && method === "GET") {
    return ok(db.chars.filter((c) => isMaster || c.owner_id === me.id).map(summary));
  }
  if (path === "/characters" && method === "POST") {
    const name = String(b.name || "").trim();
    const C = RULES.creation;
    if (!/^[A-Za-z0-9]+$/.test(name) || name.length < C.name_min || name.length > C.name_max) return err(422, "Nome non valido: 3–15 caratteri, solo lettere e numeri.");
    if (db.chars.some((c) => c.name.toLowerCase() === name.toLowerCase())) return err(422, `Il nome "${name}" è già in uso su questo server.`);
    const cls = CLASSI.find((x) => x.id === b.classe_id);
    if (!cls) return err(422, "Classe inesistente.");
    const reg = regnoBreve(b.regno_id as number);
    if (!reg) return err(422, "Regno inesistente.");
    const s = (b.stats || {}) as Record<string, number>;
    const codes = ["STR", "DEX", "VIT", "INT"];
    if (codes.some((k) => !(Number(s[k]) >= C.min))) return err(422, "Ogni statistica deve valere almeno 1.");
    if (codes.reduce((a, k) => a + Number(s[k]) - C.base, 0) !== C.bonus_points) return err(422, "Devi distribuire esattamente 20 punti bonus.");
    const names: Record<string, string> = { STR: "Forza", DEX: "Destrezza", VIT: "Vitalità", INT: "Intelligenza" };
    const owner = isMaster && typeof b.owner_id === "number" ? USERS.find((u) => u.id === b.owner_id) || me : me;
    const c: Stored = {
      id: db.nextId++, owner_id: owner.id, owner_name: owner.display_name, name, classe: cls.name, level: 1, exp_pct: 0, regno_di_partenza: reg, cittadinanza: reg, pvp: "Bianco",
      gilda: { nome: "—", ruolo: "Nessuna gilda" }, profile: { ...emptyProfile },
      stats: codes.map((k) => st(k, names[k], "base", C.base, Number(s[k]) - C.base, 0, 0, 0, 0)),
      magia: { nucleo: 0, talenti: 0 }, resources: { hp: 0, mp: 0, sp: 0 },
      ...clone(emptyLists),
      combat: { position: "Mischia", turn: 1, cooldowns: [], log: [] }, death: null,
    };
    c.resources = maxesOf(c);
    db.chars.push(c);
    return ok(full(c), 201);
  }

  // passo 2 del giocatore (D330, D336): organizzazioni e reputazione del PG, ricavate dalla scheda della demo
  const og = method === "GET" ? /^\/(organizzazioni|reputazione)\/pg\/(\d+)$/.exec(path) : null;
  if (og) {
    const c = db.chars.find((x) => x.id === Number(og[2]));
    if (!c || (!isMaster && c.owner_id !== me.id)) return err(404, "Personaggio non trovato.");
    if (og[1] === "organizzazioni") {
      const out: unknown[] = [];
      if (c.gilda?.nome && c.gilda.nome !== "—") out.push({ id: 900 + c.id, nome: c.gilda.nome, archiviata: false,
        tipo: { id: 2, nome: "Gilda di giocatori", flag: ["esclusiva"] }, rango: c.gilda.ruolo ? { id: 1, nome: c.gilda.ruolo } : null,
        // scelta 4280: descrizione, capo e gli altri membri (gli altri PG della demo, senza rango)
        descrizione: "La gilda della demo.", capo: null,
        membri: db.chars.filter((x) => x.id !== c.id && x.gilda?.nome === c.gilda.nome).map((x) => ({ tipo: "pg", id: x.id, nome: x.name, rango: x.gilda.ruolo ? { id: 1, nome: x.gilda.ruolo } : null })) });
      if (c.cittadinanza) out.push({ id: c.cittadinanza.id, nome: c.cittadinanza.nome, archiviata: c.cittadinanza.archiviato,
        tipo: { id: 1, nome: "Regno", flag: ["cittadinanza", "incassa_chi_chiude"] }, rango: null, descrizione: "", capo: null, membri: null });
      return ok(out);
    }
    const FASCE = ["Ostile", "Diffidente", "Neutrale", "Amico", "Venerato"];
    const QUOTE = [-1, -0.6, -0.2, 0.2, 0.6];
    return ok(c.reputation.map((r, i) => {
      const tipo = r.scope === "PNG" ? "npc" : r.scope === "Dio" || r.scope === "Cosmica" ? "dio" : "organizzazione";
      const da = QUOTE.map((q) => Math.round(q * r.range));
      const j = da.findIndex((x, k) => x > r.value && k > 0 && FASCE[k] !== r.label);
      return { id: String(i + 1), bersaglio: { tipo, id: i + 1, nome: r.target }, valore: Math.round(r.value), portata: r.range,
        fascia: r.label, prossima_fascia: r.range && j > 0 ? { nome: FASCE[j], da: da[j] } : null, scope: r.scope };
    }));
  }

  let m = /^\/characters\/(\d+)(\/.*)?$/.exec(path);
  if (m) {
    const c = db.chars.find((x) => x.id === Number(m![1]));
    if (!c) return err(404, "Personaggio non trovato.");
    if (!isMaster && c.owner_id !== me.id) return err(403, "Questo personaggio non ti appartiene.");
    const sub = m[2] || "";
    if (sub === "" && method === "GET") return ok(full(c));
    if (sub === "" && method === "DELETE") {
      if (!isMaster) return err(403, "Solo il Master può eliminare un personaggio.");
      db.chars = db.chars.filter((x) => x !== c);
      return { status: 204, data: null };
    }
    if (sub === "" && method === "PATCH") {
      const tolto = ["inventory", "item_bonus", "equip", "corone", "scellini"].find((k) => k in b);
      if (tolto) return err(422, `${tolto}: non c'è più (revisione 0049). Gli oggetti e le monete sono copie del catalogo: li dà il Master.`);
      if ("regno" in b) return err(422, "Il campo «regno» non esiste più: partenza e cittadinanza sono regni per id.");
      if ("curses" in b) return err(422, "Il campo «curses» non esiste più: una maledizione è uno status del ramo «Maledizione» (revisione 0073).");
      if ("cittadinanza_id" in b) {
        if (!isMaster) return err(403, "Solo il Master può modificare: cittadinanza_id.");
        c.cittadinanza = regnoBreve(b.cittadinanza_id as number | null);
      }
      const masterKeys = ["level", "exp_pct", "pvp", "gilda", "profile", "stats", "magia", "reputation"];
      const sent = Object.keys(b).filter((k) => masterKeys.includes(k));
      if (sent.length && !isMaster) return err(403, `Solo il Master può modificare: ${sent.join(", ")}.`);
      for (const k of sent) {
        const v = clone(b[k]);
        if (k === "stats") (v as Record<string, unknown>[]).forEach((r) => delete r.total);
        (c as unknown as Record<string, unknown>)[k] = v;
      }
      const mx = maxesOf(c);
      if (b.resources) {
        const r = b.resources as Partial<Character["resources"]>;
        const estranea = Object.keys(r).find((k) => r[k] != null && mx[k] == null);
        if (estranea) return err(422, `${estranea.toUpperCase()}: il personaggio non possiede questa risorsa.`);
        for (const k of Object.keys(mx)) {
          if (r[k] != null) c.resources[k] = Math.max(0, Math.min(mx[k]!, Math.round(Number(r[k]))));
        }
      }
      clampRes(c);
      const cb = b.combat as Partial<Character["combat"]> | undefined;
      if (cb?.position) { c.combat.position = cb.position; log(c, `Posizione: ${cb.position}.`); }
      return ok(full(c));
    }
    if (sub === "/level-up" && method === "POST") {
      c.level += 1; c.exp_pct = 0;
      for (const r of c.stats) r.levelup += RULES.level.auto_per_level;
      if (c.level % RULES.level.talent_every === 0) log(c, `Nuovo talento disponibile al livello ${c.level}.`);
      return ok(full(c));
    }
    if (sub === "/distribute" && method === "POST") {
      const alloc = (b.alloc || {}) as Record<string, number>;
      const left = full(c).free_points.left;
      const tot = Object.values(alloc).reduce((a, v) => a + (Number(v) || 0), 0);
      if (tot > left) return err(422, `Punti insufficienti: ne restano ${left}.`);
      for (const [k, v] of Object.entries(alloc)) {
        const r = c.stats.find((x) => x.code === k);
        if (!r) return err(422, `Statistica inesistente: ${k}.`);
        r.investiti += Number(v) || 0;
      }
      return ok(full(c));
    }
    if (sub === "/combat/end-turn" && method === "POST") {
      const r = c.resources;
      // Ogni risorsa posseduta che a fine turno si rigenera recupera la sua quota, entro il massimo
      const parts: string[] = [];
      for (const x of risorseOf(c)) {
        if (x.turno == null) continue;
        const cur = r[x.code] ?? x.max;
        const g = Math.max(0, Math.min(x.max - cur, x.turno));
        r[x.code] = cur + g; parts.push(`${x.codice} +${nf(g)}`);
      }
      log(c, `Fine turno${parts.length ? `: ${parts.join(", ")}` : ""}.`);
      for (const cd of c.combat.cooldowns) cd.turns -= 1;
      const ready = c.combat.cooldowns.filter((x) => x.turns <= 0).map((x) => x.name);
      c.combat.cooldowns = c.combat.cooldowns.filter((x) => x.turns > 0);
      if (ready.length) log(c, `Di nuovo pronte: ${ready.join(", ")}.`);
      c.combat.turn += 1;
      return ok(full(c));
    }
    if (sub === "/combat/reset" && method === "POST") {
      c.combat = { ...c.combat, turn: 1, cooldowns: [], log: [] };
      return ok(full(c));
    }
    if (sub === "/death" && method === "POST") {
      const hubris = !!b.hubris;
      const from = c.level;
      let death: Character["death"];
      if (c.level <= 2) death = { lost: 0, malus: "—", bonus: "—", protected: true };
      else {
        const lost = hubris ? 3 : 1.5;
        const pos = Math.max(1, c.level + c.exp_pct / 100 - lost);
        c.level = Math.floor(pos); c.exp_pct = Math.round((pos - c.level) * 100);
        death = { lost, malus: "−10% a tutte le statistiche per 1 ora", bonus: "+50% EXP per 30 minuti", protected: false };
      }
      const r = c.resources;
      if (b.respawn === "here") r.hp = 1;
      else c.resources = mapRes(maxesOf(c), (m) => Math.round(m / 2));
      c.combat = { ...c.combat, turn: 1, cooldowns: [], log: [] };
      c.death = death;
      log(c, death.protected ? "Morte (livello protetto)." : `Morte: livello ${from} → ${c.level}.`);
      const res = full(c);
      c.death = null;
      return ok(res);
    }
    return err(404, "Rotta non trovata.");
  }

  /* Tavolo */
  m = /^\/table\/characters\/(\d+)\/rolls$/.exec(path);
  if (m && method === "POST") {
    const c = db.chars.find((x) => x.id === Number(m![1]));
    if (!c || (!isMaster && c.owner_id !== me.id)) return err(404, "Personaggio non trovato.");
    if (!isCall(b.call)) return err(422, "Dati non validi — call: campo obbligatorio mancante (ammessi: 'sopra' o 'sotto').");
    const mods = checkMods(c, b.mods);
    if (typeof mods === "string") return err(422, mods);
    const q = typeof b.request_id === "number" ? table.requests.find((x) => x.id === b.request_id && x.char_id === c.id && x.status === "aperta") : undefined;
    const r = newRoll(c.id, me, String(b.reason ?? ""), mods, false, q ? q.id : null, b.call);
    if (q) { q.status = "risolta"; q.roll_id = r.id; }
    return ok(r, 201);
  }
  const mine = () => db.chars.filter((c) => c.owner_id === me.id).map((c) => c.id);
  if (path.startsWith("/table/rolls")) {
    const qs = new URLSearchParams(path.split("?")[1] || "");
    if (method === "POST" && path === "/table/rolls") {
      if (!isMaster) return err(403, "Operazione riservata al Master.");
      if (b.call != null && !isCall(b.call)) return err(422, "Dati non validi — call: valore non ammesso (ammessi: 'sopra' o 'sotto').");
      return ok(newRoll(null, me, String(b.reason ?? ""), [], !!b.secret, null, isCall(b.call) ? b.call : null), 201);
    }
    if (method === "GET") {
      const ids = mine();
      const cid = qs.get("char_id");
      const lim = Math.max(1, Math.min(200, Number(qs.get("limit")) || 50));
      return ok(table.rolls.filter((r) => (isMaster || (r.char_id != null && ids.includes(r.char_id) && !r.secret)) && (cid == null || r.char_id === Number(cid)))
        .slice().reverse().slice(0, lim));
    }
  }
  if (path.startsWith("/table/requests")) {
    const qs = new URLSearchParams(path.split("?")[1] || "");
    if (method === "GET") {
      const ids = mine();
      const stt = qs.get("status");
      return ok(table.requests.filter((q) => (isMaster || ids.includes(q.char_id)) && (!stt || q.status === stt)).slice().reverse().map(requestOut));
    }
    if (!isMaster) return err(403, "Operazione riservata al Master.");
    if (method === "POST" && path === "/table/requests") {
      const c = db.chars.find((x) => x.id === b.char_id);
      if (!c) return err(404, "Personaggio non trovato.");
      const what = String(b.what ?? "").trim();
      if (what.length < 2 || what.length > 80) return err(422, "Dati non validi — what: da 2 a 80 caratteri.");
      const q = { id: table.seq++, char_id: c.id, what, note: String(b.note ?? "").trim().slice(0, 200), status: "aperta" as const, roll_id: null, created_at: new Date().toISOString() };
      table.requests.push(q);
      return ok(requestOut(q), 201);
    }
    m = /^\/table\/requests\/(\d+)$/.exec(path);
    if (m && method === "DELETE") {
      const i = table.requests.findIndex((x) => x.id === Number(m![1]));
      if (i < 0) return err(404, "Richiesta di tiro non trovata.");
      table.requests.splice(i, 1);
      return { status: 204, data: null };
    }
  }

  if (!isMaster && (path.startsWith("/campaign") || path.startsWith("/npcs") || path.startsWith("/issues") || path.startsWith("/png"))) {
    return err(403, "Area riservata al Master.");
  }
  // La sezione PNG compone i preset YAML con il motore del server (app/png): qui non c'è una copia del motore.
  if (path.startsWith("/tempo")) return err(isMaster ? 503 : 403, isMaster
    ? "Il tempo fuori dagli scontri usa le regole di rigenerazione salvate sul server: in modalità finta non è disponibile. Avvia il backend."
    : "Solo il Master.");
  if (path.startsWith("/legami")) return err(503, "La mappa dei legami vive sul server (chi vede cosa lo decide lui): in modalità finta non è disponibile. Avvia il backend.");
  if (path.startsWith("/png")) return err(503, "La sezione PNG usa i preset e il motore del server: in modalità finta non è disponibile. Avvia il backend.");
  if (path === "/campaign" && method === "GET") return ok(db.campaign);
  if (path === "/campaign/session" && method === "POST") { db.campaign.session += 1; return ok(db.campaign); }
  if (path === "/npcs" && method === "GET") return ok(db.npcs);
  m = /^\/npcs\/(\d+)(\/interactions)?$/.exec(path);
  if (m) {
    const n = db.npcs.find((x) => x.id === Number(m![1]));
    if (!n) return err(404, "PNG non trovato.");
    if (m[2] && method === "POST") {
      const text = String(b.text || "").trim();
      if (!text) return err(422, "Scrivi almeno una riga.");
      n.history.push({ session: db.campaign.session, text, at: new Date().toISOString() });
      n.last = `Sessione ${db.campaign.session} — ${text}`;
      return ok(n);
    }
    if (!m[2] && method === "PATCH") { Object.assign(n, b, { id: n.id, history: n.history }); return ok(n); }
  }
  if (path === "/issues" && method === "GET") return ok(db.issues);
  m = /^\/issues\/(\d+)$/.exec(path);
  if (m && method === "PATCH") {
    const it = db.issues.find((x) => x.id === Number(m![1]));
    if (!it) return err(404, "Questione non trovata.");
    if (typeof b.resolved === "boolean") it.resolved = b.resolved;
    if ("decision" in b) it.decision = (b.decision as string | null) || null;
    return ok(it);
  }
  // Catalogo delle abilità (passo 7a): nella modalità di prova c'è solo l'elenco vuoto, senza salvataggio
  if (path === "/abilita" && method === "GET") {
    if (!isMaster) return err(403, "Operazione riservata al Master.");
    return ok({
      abilita: [], categorie: [], sfere: [], dei: [], x_predefinito: 10,
      tipi: [{ key: "incantesimo", nome: "Incantesimo" }, { key: "miracolo", nome: "Miracolo" }, { key: "skill", nome: "Skill" },
             { key: "passiva", nome: "Passiva (di un titolo)" }, { key: "attiva", nome: "Attiva (di un titolo)" }],
    });
  }
  if (path.startsWith("/abilita")) return err(422, "Nella modalità di prova il catalogo delle abilità non si salva.");
  // Oggetti (pacchetto C): nella modalità di prova non c'è il catalogo, quindi non si dà né si sposta nulla
  if (path.startsWith("/oggetti/")) {
    if (!isMaster) return err(403, "Operazione riservata al Master.");
    if (method === "GET") { const mo = /^\/oggetti\/(pg|npc|creatura)\/(\d+)$/.exec(path); if (mo) return ok({ tipo: mo[1], id: Number(mo[2]), istanze: [] }); }
    return err(422, "Nella modalità di prova non ci sono oggetti da dare o spostare.");
  }
  // Editor del catalogo: nella modalità di prova ogni sezione è vuota e non si salva
  if (path.startsWith("/catalogo/") || path === "/status" || /^\/status\/(\d+|combinazioni)/.test(path)) {
    if (!isMaster) return err(403, "Operazione riservata al Master.");
    if (method !== "GET") return err(422, "Nella modalità di prova il catalogo non si salva.");
    if (path === "/catalogo/statistiche") return ok({ statistiche: [], flags: [] });
    if (path === "/catalogo/risorse") return ok({ risorse: [], contesti: [], statistiche: [], personaggi: [], aspetti: ["barra", "tacche"], turno_secondi: 6 });
    if (path === "/catalogo/magia") return ok({ sfere: [], domini: [], dei: [], giudizi: [], nature: [] });
    if (path === "/catalogo/creature") return ok({ creature: [], rarita: [] });
    if (path === "/catalogo/oggetti") return ok({ categorie: [], oggetti: [], slot: SLOT_DEFS, statistiche: [] });
    if (path === "/titoli") return ok({ titoli: [], rarita: [], concedibili: { modi: [], abilita: [], status: [] } });
    if (path === "/talenti") return ok({ talenti: [], rarita: [], concedibili: { modi: [], abilita: [], status: [] } });
    if (path === "/status") return ok({ status: [], combinazioni: [], turno_secondi: 6, flags: [], tipi_danno: [], basi: {}, priorita_regola: 1 });
  }
  return err(404, "Rotta non trovata.");
}
