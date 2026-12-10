/* Catalogo → Calendari (solo Master, D380). Un calendario è una lettura dell'orologio della campagna (i secondi di gioco
   dall'apertura dell'MMO): quanto corre rispetto al gioco (Aethermoor 1/1, il mondo reale 1/3), la data all'apertura,
   i mesi, la settimana (se c'è) e le ere. Cambiare un calendario non sposta nessuna scadenza: cambia come si legge.
   I mesi, i giorni e le ere hanno un id che resta quando li rinomini o li riordini. Il principale è quello con cui lo
   schermo scrive le date; gli altri si leggono al passaggio. */
import { useEffect, useState, type ReactNode } from "react";
import { calendariApi, type CalendarioApi, type CalendarioIn } from "../../api/calendari";
import { orologioApi } from "../../api/missioni";
import { useAppData } from "../../auth/AppData";
import { Attesa, Azioni, Campo, Elenco, Scheda, useBozza, useScelta, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { annoS, data, type Calendario } from "../../lib/calendario";
import { secondiGiorno } from "../../lib/vocabolari";
import "../../styles/datagioco.css";

const TITOLO = "Calendari";

type Voce = CalendarioApi & { alias: string[]; archiviata: boolean };

export function Calendari() {
  const { dati, errore, busy, error, setError, fai } = useSezione(() => calendariApi.elenco(true));
  const sc = useScelta(setError);
  const [adesso, setAdesso] = useState<number | null>(null);
  useEffect(() => {
    let vivo = true;
    orologioApi.leggi().then((o) => { if (vivo) setAdesso(o.ora_gioco); }).catch(() => undefined);
    return () => { vivo = false; };
  }, []);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const voci: Voce[] = dati.map((c) => ({ ...c, alias: [], archiviata: c.archiviato }));
  const scelta = sc.scelta;
  const aperto = typeof scelta === "number" ? voci.find((c) => c.id === scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={voci} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuovo calendario" blocco={false}
              vuoto="Nessun calendario: le date si leggono come giorni dall'apertura dell'MMO."
              altro={(c) => [c.descrizione]}
              riga={(c) => ({
                sotto: adesso != null ? data(c, adesso).testo : c.apertura.testo,
                chips: c.principale ? <span className="chip gold ab-chip" title="Lo schermo scrive le date con questo calendario">principale</span> : undefined,
                dettaglio: [`Apertura dell'MMO: ${c.apertura.testo}`, `${c.rapporto.num}/${c.rapporto.den} del tempo di gioco`,
                            c.descrizione ?? ""].filter(Boolean).join("\n"),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `c${aperto.id}-${aperto.archiviato}-${aperto.principale}` : sc.chiaveNuova} cal={aperto} adesso={adesso}
                    busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} />
          : (
            <Win title="Scheda del calendario">
              <p className="small muted">Scegli un calendario dall'elenco, oppure creane uno nuovo.</p>
              <p className="hint">L'orologio della campagna conta i secondi di gioco dall'apertura dell'MMO: ogni calendario lo legge a modo suo. Cambiarne uno non sposta nessuna scadenza.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

interface Mese { id?: number; nome: string; giorni: string }
interface Giorno { id?: number; nome: string }
interface Era { id?: number; nome: string; dall: string; all: string }
/** D510: una luna; `fasi` = i nomi separati da virgole (vuoto: quelli di partenza) */
interface LunaM { id?: number; nome: string; ciclo: string; zero: string; fasi: string }
interface Mod {
  nome: string; descrizione: string; num: string; den: string; principale: boolean;
  anno: string; mese: number; giorno: string; ora: string;
  mesi: Mese[]; settimana: Giorno[]; apertura: number; ere: Era[]; lune: LunaM[];
}

const due = (n: number) => String(n).padStart(2, "0");
const intero = (s: string): number | null => (/^\s*-?\d+\s*$/.test(s) ? Number(s) : null);
const decimale = (s: string): number | null => (/^\s*\d+(?:[.,]\d+)?\s*$/.test(s) ? Number(s.trim().replace(",", ".")) : null);
const HHMM = /^(\d{1,2})(?:[:.](\d{1,2}))?$/;

function iniziale(c: CalendarioApi | null): Mod {
  if (!c) {
    return { nome: "", descrizione: "", num: "1", den: "1", principale: false, anno: "1", mese: 0, giorno: "1", ora: "00:00",
             mesi: [{ nome: "", giorni: "30" }], settimana: [], apertura: 0, ere: [], lune: [] };
  }
  const a = c.apertura;
  return {
    nome: c.nome, descrizione: c.descrizione ?? "", num: String(c.rapporto.num), den: String(c.rapporto.den), principale: c.principale,
    anno: String(a.anno), mese: a.mese.ordine, giorno: String(a.giorno), ora: `${due(a.ora)}:${due(a.minuto)}`,
    mesi: c.mesi.map((m) => ({ id: m.id, nome: m.nome, giorni: String(m.giorni) })),
    settimana: c.settimana.map((g) => ({ id: g.id, nome: g.nome })),
    apertura: Math.max(0, c.settimana.findIndex((g) => g.id === a.settimana?.id)),
    ere: c.ere.map((e) => ({ id: e.id, nome: e.nome, dall: String(e.dall_anno), all: e.all_anno == null ? "" : String(e.all_anno) })),
    lune: (c.lune ?? []).map((l) => ({ id: l.id, nome: l.nome, ciclo: String(l.ciclo_giorni), zero: String(l.fase_zero), fasi: (l.fasi ?? []).join(", ") })),
  };
}

/** Il modulo come lo vuole il server, oppure il primo guasto da dire. */
function corpo(m: Mod): CalendarioIn | string {
  if (!m.nome.trim()) return "Dai un nome al calendario.";
  const num = intero(m.num), den = intero(m.den);
  if (num == null || den == null || num < 1 || den < 1) return "Il rapporto con il tempo di gioco è fatto di due interi da 1 in su.";
  if (!m.mesi.length) return "Serve almeno un mese.";
  const mesi = [];
  for (const x of m.mesi) {
    const g = intero(x.giorni);
    if (!x.nome.trim()) return "Ogni mese ha un nome.";
    if (g == null || g < 1) return `«${x.nome.trim()}»: i giorni sono un intero da 1 in su.`;
    mesi.push({ ...(x.id ? { id: x.id } : {}), nome: x.nome.trim(), giorni: g });
  }
  if (m.settimana.some((g) => !g.nome.trim())) return "Ogni giorno della settimana ha un nome.";
  const ere = [];
  for (const e of m.ere) {
    const da = intero(e.dall), a = e.all.trim() ? intero(e.all) : null;
    if (!e.nome.trim()) return "Ogni era ha un nome.";
    if (da == null || (e.all.trim() && a == null)) return `«${e.nome.trim()}»: gli anni sono interi (la fine vuota = ancora in corso).`;
    ere.push({ ...(e.id ? { id: e.id } : {}), nome: e.nome.trim(), dall_anno: da, all_anno: a });
  }
  const lune = [];
  for (const l of m.lune ?? []) {
    const ciclo = decimale(l.ciclo), zero = l.zero.trim() ? decimale(l.zero) : 0;
    const fasi = l.fasi.split(",").map((x) => x.trim()).filter(Boolean);
    if (!l.nome.trim()) return "Ogni luna ha un nome.";
    if (ciclo == null || ciclo <= 0) return `«${l.nome.trim()}»: il ciclo è un numero di giorni maggiore di zero.`;
    if (zero == null || zero < 0 || zero >= 1) return `«${l.nome.trim()}»: la fase all'apertura è una frazione del ciclo da 0 a 1 escluso (0 nuova, 0,5 piena).`;
    if (fasi.length === 1) return `«${l.nome.trim()}»: le fasi sono almeno due nomi (o nessuno: quelle di partenza).`;
    lune.push({ ...(l.id ? { id: l.id } : {}), nome: l.nome.trim(), ciclo_giorni: ciclo, fase_zero: zero, fasi: fasi.length ? fasi : null });
  }
  const anno = intero(m.anno), giorno = intero(m.giorno), h = HHMM.exec(m.ora.trim());
  if (anno == null || giorno == null || !h) return "La data dell'apertura: anno e giorno interi, l'ora come 08:30.";
  if (m.mese >= mesi.length || giorno < 1 || giorno > mesi[m.mese].giorni) return "Quel giorno non c'è nel mese dell'apertura.";
  return {
    nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, rapporto: { num, den },
    inizio: { anno, mese: m.mese, giorno, ora: Number(h[1]), minuto: Number(h[2] ?? 0) },
    mesi, settimana: m.settimana.map((g) => ({ ...(g.id ? { id: g.id } : {}), nome: g.nome.trim() })),
    settimana_apertura: m.settimana.length ? Math.min(m.apertura, m.settimana.length - 1) : null, ere, lune,
  };
}

/** Il calendario del modulo, per leggerlo prima di salvare (la stessa lettura del server). */
function bozzaCalendario(id: number, b: CalendarioIn): Calendario {
  const mesi = b.mesi!.map((x, i) => ({ id: x.id ?? -1 - i, nome: x.nome, giorni: x.giorni }));
  const prima = mesi.slice(0, b.inizio!.mese).reduce((s, x) => s + x.giorni, 0);
  const d: Calendario = {
    id, nome: b.nome!, rapporto: b.rapporto!, settimana_scarto: 0, mesi,
    inizio: { anno: b.inizio!.anno, giorno: prima + b.inizio!.giorno - 1, secondi: b.inizio!.ora * 3600 + b.inizio!.minuto * 60 },
    settimana: b.settimana!.map((g, i) => ({ id: g.id ?? -1 - i, nome: g.nome })),
    ere: b.ere!.map((e, i) => ({ id: e.id ?? -1 - i, nome: e.nome, dall_anno: e.dall_anno, all_anno: e.all_anno })),
  };
  const n = d.settimana.length;
  if (n) {
    const giorni = Math.floor((d.inizio.anno * annoS(d) + d.inizio.giorno * secondiGiorno() + d.inizio.secondi) / secondiGiorno());
    d.settimana_scarto = (((b.settimana_apertura ?? 0) - giorni) % n + n) % n;
  }
  return d;
}

function Modulo({ cal, adesso, busy, errore, fai, chiudi, creato }: {
  cal: CalendarioApi | null; adesso: number | null; busy: boolean; errore: string | null; fai: Fai<CalendarioApi[]>;
  chiudi: () => void; creato: (id: number) => void;
}) {
  const toast = useToast();
  const { ricaricaCalendari } = useAppData();
  const [m, setM] = useState<Mod>(() => iniziale(cal));
  const set = (p: Partial<Mod>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("calendari", cal?.id ?? "nuova", m, setM);
  const b = corpo(m);
  const guasto = typeof b === "string" ? b : "";
  const prova = typeof b === "string" ? null : bozzaCalendario(cal?.id ?? 0, b);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (typeof b === "string") return;
    const dati: CalendarioIn = { ...b, ...(cal && m.principale !== cal.principale ? { principale: m.principale } : {}),
                                 ...(!cal && m.principale ? { principale: true } : {}) };
    let id = cal?.id ?? null;
    const r = await fai(async () => {
      const c = cal ? await calendariApi.modifica(cal.id, dati) : await calendariApi.crea(dati);
      id = c.id;
      return calendariApi.elenco(true);
    });
    if (!r) return;
    bozza.salvato();
    await ricaricaCalendari();
    toast("CATALOGO", [cal ? `«${b.nome}» aggiornato: l'orologio resta dov'era, cambia come si legge.` : `«${b.nome}» è fra i calendari.`], { gold: !cal });
    if (!cal && id != null) creato(id);
  }

  const archivia = () => cal && fai(async () => {
    await calendariApi.modifica(cal.id, { archiviato: !cal.archiviato });
    const r = await calendariApi.elenco(true);
    await ricaricaCalendari();
    return r;
  });

  return (
    <Scheda titolo={cal ? `Scheda · ${cal.nome}` : "Nuovo calendario"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo>
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo title="Solo da leggere">
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <Campo label="Rapporto" title="Quanto corre rispetto al tempo di gioco: 1/1 come il gioco, 1/3 = un'ora qui ogni tre ore di gioco">
          <span className="cal-rapporto">
            <input className="input num" aria-label="Numeratore" inputMode="numeric" value={m.num} onChange={(e) => set({ num: e.target.value })} />
            <span>/</span>
            <input className="input num" aria-label="Denominatore" inputMode="numeric" value={m.den} onChange={(e) => set({ den: e.target.value })} />
          </span>
        </Campo>
        <label className="ab-check small" title={cal?.principale ? "Per cambiare il principale, rendi principale un altro calendario" : "Lo schermo scriverà le date con questo calendario"}>
          <input type="checkbox" checked={m.principale} disabled={!!cal?.principale} onChange={(e) => set({ principale: e.target.checked })} /> principale
        </label>
        <Campo label="Apertura dell'MMO" largo title="Che data è in questo calendario quando l'orologio della campagna segna zero">
          <span className="dg-data">
            <input className="input num mi-q" aria-label="Giorno dell'apertura" inputMode="numeric" value={m.giorno} onChange={(e) => set({ giorno: e.target.value })} />
            <select className="input dg-mese" aria-label="Mese dell'apertura" value={m.mese} onChange={(e) => set({ mese: Number(e.target.value) })}>
              {m.mesi.map((x, i) => <option key={x.id ?? `n${i}`} value={i}>{x.nome || `(mese ${i + 1})`}</option>)}
            </select>
            <input className="input num dg-anno" aria-label="Anno dell'apertura" inputMode="numeric" value={m.anno} onChange={(e) => set({ anno: e.target.value })} />
            <input className="input mi-ora" aria-label="Ora dell'apertura" value={m.ora} placeholder="00:00" onChange={(e) => set({ ora: e.target.value })} />
          </span>
        </Campo>

        <Righe titolo="Mesi" title="In ordine: l'anno è la somma dei loro giorni" righe={m.mesi} nuova={{ nome: "", giorni: "30" }}
               onChange={(mesi) => set({ mesi, mese: Math.min(m.mese, Math.max(0, mesi.length - 1)) })} minimo={1}
               riga={(x, cambia) => <>
                 <input className="input cal-nome" aria-label="Nome del mese" value={x.nome} maxLength={40} onChange={(e) => cambia({ nome: e.target.value })} />
                 <input className="input num" aria-label="Giorni" inputMode="numeric" title="Giorni" value={x.giorni} onChange={(e) => cambia({ giorni: e.target.value })} />
               </>} />
        <Righe titolo="Settimana" title="Vuota = nessuna settimana" righe={m.settimana} nuova={{ nome: "" }}
               onChange={(settimana) => set({ settimana, apertura: Math.min(m.apertura, Math.max(0, settimana.length - 1)) })}
               riga={(x, cambia, i) => <>
                 <input className="input cal-nome" aria-label="Nome del giorno" value={x.nome} maxLength={40} onChange={(e) => cambia({ nome: e.target.value })} />
                 <label className="small" title="Il giorno della settimana all'apertura dell'MMO">
                   <input type="radio" name="apertura" checked={m.apertura === i} onChange={() => set({ apertura: i })} /> all'apertura
                 </label>
               </>} />
        <Righe titolo="Ere" title="Per anni, senza sovrapporsi: un'era finisce nell'anno in cui comincia la dopo (0–500, 500–800); la fine vuota = ancora in corso" righe={m.ere} nuova={{ nome: "", dall: "", all: "" }}
               onChange={(ere) => set({ ere })}
               riga={(x, cambia) => <>
                 <input className="input cal-nome" aria-label="Nome dell'era" value={x.nome} maxLength={80} onChange={(e) => cambia({ nome: e.target.value })} />
                 <input className="input num" aria-label="Dall'anno" placeholder="dal" inputMode="numeric" value={x.dall} onChange={(e) => cambia({ dall: e.target.value })} />
                 <input className="input num" aria-label="All'anno" placeholder="al" inputMode="numeric" value={x.all} onChange={(e) => cambia({ all: e.target.value })} />
               </>} />

        <Righe titolo="Lune" title="Facoltative (D510): il ciclo in giorni di questo calendario e la fase all'apertura dell'MMO, come frazione del ciclo (0 nuova, 0,5 piena). Le fasi: i nomi dalla luna nuova, separati da virgole; vuote, quelle di partenza. Il calendario dice la fase di una data e la prossima luna nuova o piena"
               righe={m.lune ?? []} nuova={{ nome: "Luna", ciclo: "29.5", zero: "0", fasi: "" }}
               onChange={(lune) => set({ lune })}
               riga={(x, cambia) => <>
                 <input className="input cal-nome" aria-label="Nome della luna" value={x.nome} maxLength={40} onChange={(e) => cambia({ nome: e.target.value })} />
                 <input className="input num" aria-label="Ciclo in giorni" title="Giorni del ciclo (anche con i decimali)" placeholder="giorni" inputMode="decimal" value={x.ciclo} onChange={(e) => cambia({ ciclo: e.target.value })} />
                 <input className="input num" aria-label="Fase all'apertura" title="La fase all'apertura dell'MMO: frazione del ciclo (0 nuova, 0,25 primo quarto, 0,5 piena)" placeholder="0" inputMode="decimal" value={x.zero} onChange={(e) => cambia({ zero: e.target.value })} />
                 <input className="input" aria-label="Nomi delle fasi" title="I nomi delle fasi dalla luna nuova, separati da virgole (vuoto: quelli di partenza)" placeholder="fasi di partenza" value={x.fasi} onChange={(e) => cambia({ fasi: e.target.value })} />
               </>} />

        {prova && (
          <div className="ab-largo" title="Come si legge con le modifiche, prima di salvare">
            <span className="label">Si legge così</span>
            <ul className="cal-letture small">
              <li>Apertura: {data(prova, 0).testo}</li>
              {adesso != null && <li>Adesso: {data(prova, adesso).testo}{data(prova, adesso).era ? ` (${data(prova, adesso).era!.nome})` : ""}</li>}
            </ul>
          </div>
        )}
        <Azioni esiste={!!cal} archiviata={!!cal?.archiviato} busy={busy} guasto={guasto} errore={errore} sporco={bozza.sporco}
                fissa={cal?.principale ? "Il calendario principale non si archivia: rendi principale un altro" : ""}
                onArchivia={() => { void archivia(); }} />
      </form>
    </Scheda>
  );
}

/** Un elenco breve modificabile sul posto: una riga per voce, spostabile su e giù, da togliere. */
function Righe<T>({ titolo, title, righe, nuova, onChange, riga, minimo = 0 }: {
  titolo: string; title: string; righe: T[]; nuova: T; onChange: (r: T[]) => void; minimo?: number;
  riga: (x: T, cambia: (p: Partial<T>) => void, i: number) => ReactNode;
}) {
  const sposta = (i: number, j: number) => { const r = [...righe]; [r[i], r[j]] = [r[j], r[i]]; onChange(r); };
  return (
    <div className="ab-largo cal-righe">
      <div className="row"><span className="label" title={title}>{titolo}</span><span className="spacer" />
        <button className="btn ghost" type="button" onClick={() => onChange([...righe, { ...nuova }])}>Aggiungi</button></div>
      <ul className="ct-regole scroll-y" style={{ "--scroll-max": "min(40vh, 320px)" } as React.CSSProperties}>
        {righe.map((x, i) => (
          <li key={i} className="ct-regola">
            {riga(x, (p) => onChange(righe.map((y, k) => (k === i ? { ...y, ...p } : y))), i)}
            <button className="btn ghost" type="button" aria-label="Su" title="Su" disabled={i === 0} onClick={() => sposta(i, i - 1)}>↑</button>
            <button className="btn ghost" type="button" aria-label="Giù" title="Giù" disabled={i === righe.length - 1} onClick={() => sposta(i, i + 1)}>↓</button>
            <button className="btn ghost" type="button" aria-label="Togli" title="Togli" disabled={righe.length <= minimo} onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
