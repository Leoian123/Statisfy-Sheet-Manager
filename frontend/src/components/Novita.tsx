/*
 * Le novità per il giocatore (D497; tavolo simulato del 7 dicembre). Il server confronta ciò che il giocatore ha già
 * visto di ogni suo PG con ciò che vede adesso (app/novita.py): qui si legge ogni 10 s, si mostra un avviso a comparsa
 * per ciò che è appena arrivato e si tiene l'elenco «Novità» con il contatore nell'intestazione, finché il giocatore
 * non le segna lette.
 *
 * Un gesto del giocatore (Butta, Indossa, Usa…) lo conosce già: dopo ogni sua scrittura riuscita il confronto si
 * rinnova senza novità («assorbi»). Ciò che il Master avesse cambiato proprio in quell'attimo, prima del rinnovo,
 * resta visibile nella scheda ma non diventa una novità.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { SCRITTURA } from "../api/client";
import { novitaApi, type Novita, type NovitaRisposta } from "../api/novita";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { oraMostrata } from "../lib/calendario";
import { usePolling } from "../lib/usePolling";
import { useToast } from "./Toast";

const OGNI_MS = 10000;
const IN_AVVISO = 4;  // righe nell'avviso a comparsa; il resto è nell'elenco

/** L'ora vera in breve, per le novità di prima della revisione 0120 (senza l'ora del mondo). */
function quando(at: string): string {
  const d = new Date(at);
  if (Number.isNaN(d.getTime())) return "";
  const ora = d.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
  return d.toDateString() === new Date().toDateString() ? ora : `${d.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit" })} ${ora}`;
}

export function NovitaGiocatore() {
  const { user } = useAuth();
  const { chars } = useAppData();
  const toast = useToast();
  const miei = useMemo(() => (user && user.role !== "master" ? (chars ?? []).filter((c) => c.owner_id === user.id) : []),
    [chars, user]);
  const chiave = miei.map((c) => c.id).join(",");
  const [dati, setDati] = useState<Record<number, NovitaRisposta>>({});
  const [aperto, setAperto] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  const nomeDi = useCallback((id: number) => miei.find((c) => c.id === id)?.name ?? `PG #${id}`, [miei]);

  const leggi = useCallback(async (assorbi: boolean) => {
    for (const c of miei) {
      try {
        const r = await novitaApi.leggi(c.id, assorbi);
        setDati((d) => ({ ...d, [c.id]: r }));
        const arrivate = r.novita.filter((n) => r.nuove.includes(n.id)).reverse();
        if (!assorbi && arrivate.length) {
          const righe = arrivate.slice(0, IN_AVVISO).map((n) => n.testo);
          if (arrivate.length > IN_AVVISO) righe.push(`…e altre ${arrivate.length - IN_AVVISO}: apri «Novità»`);
          toast(`NOVITÀ · ${c.name}`, righe, { gold: true });
        }
      } catch { /* la prossima lettura riprova */ }
    }
  }, [chiave, toast]); // eslint-disable-line react-hooks/exhaustive-deps

  usePolling(() => leggi(false), OGNI_MS, [leggi]);

  // dopo un gesto del giocatore: rinnova senza novità (un attimo dopo, quando la scrittura è finita davvero)
  useEffect(() => {
    let t: number | undefined;
    const on = (e: Event) => {
      const path = (e as CustomEvent<{ path?: string }>).detail?.path ?? "";
      if (path.startsWith("/novita")) return;
      window.clearTimeout(t);
      t = window.setTimeout(() => { void leggi(true); }, 300);
    };
    window.addEventListener(SCRITTURA, on);
    return () => { window.clearTimeout(t); window.removeEventListener(SCRITTURA, on); };
  }, [leggi]);

  // chiudere: fuori dal riquadro o con Esc
  useEffect(() => {
    if (!aperto) return;
    const fuori = (e: MouseEvent) => { if (box.current && !box.current.contains(e.target as Node)) setAperto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAperto(false); };
    document.addEventListener("mousedown", fuori);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fuori); document.removeEventListener("keydown", esc); };
  }, [aperto]);

  if (!miei.length) return null;
  const tutte: Novita[] = Object.values(dati).flatMap((r) => r.novita).sort((a, b) => b.id - a.id);
  const nonLette = Object.values(dati).reduce((s, r) => s + r.non_lette, 0);
  const piuPg = miei.length > 1;

  async function segnaLette() {
    for (const c of miei) {
      const r = dati[c.id];
      if (!r || !r.non_lette) continue;
      const finoA = Math.max(...r.novita.map((n) => n.id));
      try {
        await novitaApi.lette(c.id, finoA);
        setDati((d) => ({ ...d, [c.id]: { ...r, non_lette: 0, novita: r.novita.map((n) => (n.id <= finoA ? { ...n, letta: true } : n)) } }));
      } catch { /* resta da leggere */ }
    }
    setAperto(false);  // D504: lette, il riquadro si chiude e lascia vedere la scheda
  }

  return (
    <div className="sh-nov" ref={box}>
      <button type="button" className="btn ghost sh-nov-b" aria-expanded={aperto} aria-haspopup="dialog"
              aria-label={nonLette ? `Novità, ${nonLette} da leggere` : "Novità"} onClick={() => setAperto((x) => !x)}
              title="Ciò che è cambiato nei tuoi personaggi dall'ultima volta che hai guardato">
        Novità{nonLette > 0 && <span className="sh-badge num">{nonLette}</span>}
      </button>
      {aperto && (
        <div className="sh-nov-p" role="dialog" aria-label="Novità">
          <div className="sh-nov-h">
            <b>Novità</b>
            <button type="button" className="btn ghost tv-mini" disabled={!nonLette} onClick={segnaLette}>Segna lette</button>
          </div>
          {tutte.length === 0
            ? <p className="small muted sh-nov-vuoto">Niente di nuovo: qui compare ciò che il Master cambia nei tuoi personaggi.</p>
            : (
              <ul className="sh-nov-l scroll-y">
                {tutte.map((n) => {
                  // D504: l'ora del mondo, l'ora vera al passaggio del mouse
                  const o = oraMostrata(n.ora_gioco, n.at, quando);
                  return (
                    <li key={n.id} className={n.letta ? "" : "nuova"}>
                      <span>{n.testo}</span>
                      <span className="xs muted" title={o.title}>{piuPg ? `${nomeDi(n.pg_id)} · ` : ""}{o.testo}</span>
                    </li>
                  );
                })}
              </ul>
            )}
        </div>
      )}
    </div>
  );
}
