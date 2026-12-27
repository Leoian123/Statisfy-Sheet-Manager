/* Oggetti, pacchetto C (D168): il Master dà un oggetto del catalogo a un portatore (PG, PNG, esemplare di creatura),
   sposta una copia (o una parte della pila) a un altro portatore, toglie una copia (o una quantità).
   Pezzi a sé, da montare dove il Master lavora: la plancia, l'archivio dei PNG, la scheda del PG, il catalogo.
   Nessuno di loro sa che cosa è un oggetto «di una categoria»: tutto per id, le regole le applica il server
   (app/oggetti.py). L'inventario del PG (components/Inventory.tsx) li può montare per riga con <AzioniIstanza>.
   D180: il giocatore passa ad altri PG e butta le copie del suo PG con <AzioniGiocatore> (rotte della scheda). */
import { TIPI_PORTATORE, nomePortatore, type Portatore, type TipoPortatore } from "../../lib/portatori";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { RielaboraIstanza } from "./RielaboraIstanza";
import { StatusCopia } from "./StatusCopia";
import { SchedaOggetto } from "./SchedaOggetto";
import { errorText } from "../../api/client";
import { gruppiApi } from "../../api/gruppi";
import { oggettiApi, type DefinizioneOggetto, type IstanzeDi, type SezOggetti } from "../../api/oggetti";
import type { Character, IstanzaOggetto, SlotDef } from "../../api/types";
import { cerca } from "../../lib/catalogo";
import {
  altriPortatori, chiavePortatore, daChiave, dettaglioIstanza, dettaglioOggetto, inCategoria,
  opzioniCategorie, quantita, quotaRequisitiTesto, requisitiMancantiTesto, requisitiTesto, slotTesto, tolteIndossando,
} from "../../lib/oggetti";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import "../../styles/abilita.css";
import "../../styles/oggetti.css";

const MAX_PILA = 1_000_000_000;  // app/oggetti.QUANTITA_MAX
const MAX_COPIE = 100;           // app/oggetti.COPIE_MAX: copie separate di un oggetto che non si impila, per volta

export interface PortatoreRif { tipo: TipoPortatore; id: number; nome?: string }
/** Dopo un gesto riuscito: le copie di adesso dei portatori toccati (quelle che il server rimanda). */
export type DopoGesto = (toccati: IstanzeDi[]) => void;

/* ---------------------------------------------------------------- finestra */

export function Finestra({ titolo, chiudi, children, piede }: { titolo: string; chiudi: () => void; children: ReactNode; piede: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);
  return createPortal(
    <dialog ref={ref} className="mc-dlg ogg-dlg" aria-label={titolo} onCancel={(e) => { e.preventDefault(); chiudi(); }}>
      <div className="mc-dlgh">
        <h3 className="mc-dlgt">{titolo}</h3>
        <button type="button" className="btn icon ghost" aria-label="Chiudi" onClick={chiudi}>✕</button>
      </div>
      <div className="mc-dlgb stack">{children}</div>
      <div className="row mc-dlgf">{piede}</div>
    </dialog>,
    document.body,
  );
}

/** I portatori fra cui scegliere (PG, PNG, esemplari vivi): quelli di /api/gruppi, già per id. */
export function usePortatori() {
  const [tutti, setTutti] = useState<Record<string, { id: number; nome: string }[]> | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    gruppiApi.elenco().then((r) => { if (vivo) setTutti(r.portatori); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  return { tutti, err };
}

function useCatalogo() {
  const [sez, setSez] = useState<SezOggetti | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    oggettiApi.sezione().then((r) => { if (vivo) setSez(r); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  return { sez, err };
}

/** Tendina dei portatori, raggruppati per tipo. */
export function ScegliPortatore({ id, value, onChange, scelte, vuoto = "— scegli chi lo riceve —" }: {
  id: string; value: string; onChange: (v: string) => void; scelte: Portatore[]; vuoto?: string;
}) {
  const tipi = TIPI_PORTATORE.filter((t) => scelte.some((p) => p.tipo === t));
  return (
    <select className="input" id={id} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">{vuoto}</option>
      {tipi.map((t) => (
        <optgroup key={t} label={nomePortatore(t, true)}>
          {scelte.filter((p) => p.tipo === t).map((p) => <option key={chiavePortatore(p)} value={chiavePortatore(p)}>{p.nome}</option>)}
        </optgroup>
      ))}
    </select>
  );
}

function CampoQuantita({ id, value, onChange, max, title }: { id: string; value: string; onChange: (v: string) => void; max: number; title?: string }) {
  return (
    <div className="field ogg-stretto">
      <label className="label" htmlFor={id} title={title}>Quantità</label>
      <input className="input num" id={id} inputMode="numeric" value={value} onChange={(e) => onChange(e.target.value)}
             aria-describedby={`${id}-h`} />
      <span className="hint" id={`${id}-h`}>da 1 a {max.toLocaleString("it-IT")}</span>
    </div>
  );
}

/* ---------------------------------------------------------------- dare */

/** Dare un oggetto del catalogo (D168). Con `a` il portatore è fisso e si sceglie l'oggetto; con `oggetto` l'oggetto
 *  è fisso e si sceglie il portatore. Le copie di un oggetto che si impila si uniscono alla pila (scelta 3022). */
export function DaiOggetto({ a, oggetto, chiudi, onFatto }: {
  a?: PortatoreRif; oggetto?: DefinizioneOggetto; chiudi: () => void; onFatto?: DopoGesto;
}) {
  const toast = useToast();
  const { sez, err: errCat } = useCatalogo();
  const { tutti, err: errPort } = usePortatori();
  const [testo, setTesto] = useState("");
  const [cat, setCat] = useState("");
  const [scelto, setScelto] = useState<number | null>(oggetto?.id ?? null);
  const [chi, setChi] = useState(a ? chiavePortatore(a) : "");
  const [q, setQ] = useState("1");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const def = oggetto ?? sez?.oggetti.find((o) => o.id === scelto) ?? null;
  const max = def && !def.impilabile ? MAX_COPIE : MAX_PILA;
  const n = quantita(q, max);
  const dest = daChiave(chi);
  const visibili = useMemo(() => {
    if (!sez) return [];
    const base = inCategoria(sez.oggetti.filter((o) => !o.archiviata), cat ? Number(cat) : null, sez.categorie);
    return cerca(base, testo, false, (o) => [o.descrizione]);
  }, [sez, testo, cat]);
  const nomeDest = a?.nome ?? (dest && tutti ? altriPortatori(tutti).find((p) => p.tipo === dest.tipo && p.id === dest.id)?.nome : undefined) ?? "il portatore";
  const guasto = !def ? "Scegli l'oggetto." : !dest ? "Scegli chi lo riceve." : n == null
    ? (def.impilabile ? "La quantità è un intero da 1 in su." : `«${def.nome}» non si impila: da 1 a ${MAX_COPIE} copie per volta.`) : "";

  async function dai() {
    if (guasto || !def || !dest || n == null) return;
    setBusy(true); setErr(null);
    try {
      const r = await oggettiApi.dai(def.id, dest.tipo, dest.id, n);
      toast("OGGETTI", [`«${def.nome}» ×${n} a ${nomeDest}.`]);
      onFatto?.([r.a]);
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  const titolo = oggetto ? `Dai «${oggetto.nome}»` : `Dai un oggetto${a?.nome ? ` a ${a.nome}` : ""}`;
  return (
    <Finestra titolo={titolo} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{busy ? "" : guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={dai}>Dai</button>
    </>}>
      {!oggetto && (errCat ? <InlineError message={errCat} /> : !sez ? <Loading text="Leggo il catalogo…" /> : <>
        <div className="ogg-campi">
          <div className="field">
            <label className="label" htmlFor="ogg-dai-cerca">Cerca nel catalogo</label>
            <input className="input" id="ogg-dai-cerca" type="search" value={testo} placeholder="nome o altro nome" autoFocus onChange={(e) => setTesto(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="ogg-dai-cat" title="Classifica soltanto: mostra anche le sotto categorie">Categoria</label>
            <select className="input" id="ogg-dai-cat" value={cat} onChange={(e) => setCat(e.target.value)}>
              <option value="">tutte</option>
              {opzioniCategorie(sez.categorie).map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
            </select>
          </div>
        </div>
        {visibili.length === 0
          ? <p className="small muted">{sez.oggetti.length ? "Nessun oggetto corrisponde." : "Il catalogo degli oggetti è vuoto: crealo da Mondo → Catalogo → Oggetti o dalla Forgia."}</p>
          : (
            <ul className="ogg-righe scroll-y" style={{ "--scroll-max": "min(40vh, 320px)" } as React.CSSProperties} aria-label="Oggetti del catalogo">
              {visibili.map((o) => (
                <li key={o.id}>
                  <button type="button" className="ogg-scelta" aria-pressed={o.id === scelto} title={dettaglioOggetto(o, sez.categorie, sez.slot)}
                          onClick={() => setScelto(o.id)}>
                    <span className="ogg-nome">{o.nome}</span>
                    <span className="ogg-sotto small muted">{[o.impilabile ? "si impila" : "", requisitiTesto(o)].filter(Boolean).join(" · ")}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
      </>)}
      <div className="ogg-campi">
        {!a && (errPort ? <InlineError message={errPort} /> : !tutti ? <Loading /> : (
          <div className="field">
            <label className="label" htmlFor="ogg-dai-chi">A chi</label>
            <ScegliPortatore id="ogg-dai-chi" value={chi} onChange={setChi} scelte={altriPortatori(tutti)} />
          </div>
        ))}
        <CampoQuantita id="ogg-dai-q" value={q} onChange={setQ} max={max}
                       title="Un oggetto che si impila va nella pila che il portatore ha già; uno che non si impila dà una copia per unità" />
      </div>
      {def && <p className="small muted ogg-testo">{def.impilabile ? "Si impila: le copie si uniscono alla pila che ha già nella borsa." : "Non si impila: ogni unità è una copia a sé."} Arriva nella borsa.</p>}
      <InlineError message={err} />
    </Finestra>
  );
}

/* ---------------------------------------------------------------- spostare */

/** Spostare una copia, o una parte della pila, a un altro portatore (D168: scambio, furto, bottino raccolto). Arriva
 *  nella borsa: chi la indossava se la toglie (scelta 3025). */
export function SpostaIstanza({ istanza, da, chiudi, onFatto }: { istanza: IstanzaOggetto; da: PortatoreRif; chiudi: () => void; onFatto?: DopoGesto }) {
  const toast = useToast();
  const { tutti, err: errPort } = usePortatori();
  const [chi, setChi] = useState("");
  const [q, setQ] = useState(String(istanza.quantita));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const dest = daChiave(chi);
  const n = istanza.quantita > 1 ? quantita(q, istanza.quantita) : 1;
  const nomeDest = dest && tutti ? altriPortatori(tutti).find((p) => p.tipo === dest.tipo && p.id === dest.id)?.nome : undefined;
  const guasto = !dest ? "Scegli chi lo riceve." : n == null ? `La quantità va da 1 a ${istanza.quantita}.` : "";

  async function sposta() {
    if (guasto || !dest || n == null) return;
    setBusy(true); setErr(null);
    try {
      const r = await oggettiApi.sposta(istanza.id, dest.tipo, dest.id, n < istanza.quantita ? n : undefined);
      toast("OGGETTI", [`«${istanza.nome}»${n > 1 ? ` ×${n}` : ""}: da ${da.nome ?? "chi lo aveva"} a ${nomeDest ?? "il nuovo portatore"}.`]);
      onFatto?.([r.da, r.a]);
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Finestra titolo={`Sposta «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{busy ? "" : guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={sposta}>Sposta</button>
    </>}>
      <p className="small muted ogg-testo">Da {da.nome ?? "chi lo ha"}{istanza.quantita > 1 ? ` (ne ha ${istanza.quantita})` : ""}. Arriva nella borsa di chi lo riceve{istanza.indossata.length ? ": adesso è indossato, e chi lo indossa se lo toglie" : ""}.</p>
      <div className="ogg-campi">
        {errPort ? <InlineError message={errPort} /> : !tutti ? <Loading /> : (
          <div className="field">
            <label className="label" htmlFor="ogg-sp-chi">A chi</label>
            <ScegliPortatore id="ogg-sp-chi" value={chi} onChange={setChi} scelte={altriPortatori(tutti, da)} />
          </div>
        )}
        {istanza.quantita > 1 && <CampoQuantita id="ogg-sp-q" value={q} onChange={setQ} max={istanza.quantita} title="Tutta la pila, o una parte" />}
      </div>
      <InlineError message={err} />
    </Finestra>
  );
}

/* ---------------------------------------------------------------- togliere */

/** Togliere una copia o una quantità della pila: a zero la copia sparisce (scelta 3026). Non è un uso. */
export function TogliIstanza({ istanza, da, chiudi, onFatto }: { istanza: IstanzaOggetto; da: PortatoreRif; chiudi: () => void; onFatto?: DopoGesto }) {
  const toast = useToast();
  const [q, setQ] = useState("1");  // D504: si parte da una copia, non da tutta la pila
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const n = istanza.quantita > 1 ? quantita(q, istanza.quantita) : 1;
  const guasto = n == null ? `La quantità va da 1 a ${istanza.quantita}.` : "";
  async function togli() {
    if (n == null) return;
    setBusy(true); setErr(null);
    try {
      const r = await oggettiApi.togli(istanza.id, n < istanza.quantita ? n : undefined);
      toast("OGGETTI", [`«${istanza.nome}»${n > 1 ? ` ×${n}` : ""} tolto a ${da.nome ?? "chi lo aveva"}.`]);
      onFatto?.([r.da]);
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Finestra titolo={`Togli «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn danger" disabled={busy || !!guasto} onClick={togli}>Togli</button>
    </>}>
      <p className="small ogg-testo">Le copie tolte spariscono: non vanno a nessuno e non si recuperano. Per darle a qualcuno usa «Sposta». La definizione resta nel catalogo.</p>
      {istanza.quantita > 1 && <div className="ogg-campi"><CampoQuantita id="ogg-tg-q" value={q} onChange={setQ} max={istanza.quantita} title="Tutta la pila, o una parte" /></div>}
      <InlineError message={err} />
    </Finestra>
  );
}

/* ---------------------------------------------------------------- pezzi da montare */

/** I comandi del Master su una copia (rielabora, status, sposta, togli), con le loro finestre: da montare su ogni riga di un inventario. */
export function AzioniIstanza({ istanza, da, onFatto }: { istanza: IstanzaOggetto; da: PortatoreRif; onFatto?: DopoGesto }) {
  const [aperta, setAperta] = useState<"rielabora" | "status" | "sposta" | "togli" | null>(null);
  return (
    <>
      <button type="button" className="btn ghost icon" aria-label={`Rielabora ${istanza.nome}`} title="Rielabora: cambia i numeri di questa copia sola"
              onClick={() => setAperta("rielabora")}>⚒</button>
      <button type="button" className="btn ghost icon" aria-label={`Status su ${istanza.nome}`}
              title={(istanza.status ?? []).length ? `Su questa copia: ${istanza.status!.map((s) => s.nome).join(", ")}` : "Status: metti una trappola o una maledizione su questa copia sola"}
              onClick={() => setAperta("status")}>{(istanza.status ?? []).length ? "◆" : "◇"}</button>
      <button type="button" className="btn ghost icon" aria-label={`Sposta ${istanza.nome}`} title="Sposta a un altro portatore (anche una parte della pila)"
              onClick={() => setAperta("sposta")}>⇄</button>
      <button type="button" className="btn ghost icon" aria-label={`Togli ${istanza.nome}`} title="Togli (anche una parte della pila)"
              onClick={() => setAperta("togli")}>✕</button>
      {aperta === "rielabora" && <RielaboraIstanza istanza={istanza} chiudi={() => setAperta(null)} onFatto={onFatto} />}
      {aperta === "status" && <StatusCopia istanza={istanza} chiudi={() => setAperta(null)} onFatto={onFatto} />}
      {aperta === "sposta" && <SpostaIstanza istanza={istanza} da={da} chiudi={() => setAperta(null)} onFatto={onFatto} />}
      {aperta === "togli" && <TogliIstanza istanza={istanza} da={da} chiudi={() => setAperta(null)} onFatto={onFatto} />}
    </>
  );
}

/* ---------------------------------------------------------------- il giocatore (D180) */

/** Dopo un gesto del giocatore: la scheda di adesso e le note del server. */
export type DopoGestoPg = (r: { character: Character; note: string[] }) => void;

/** D180: il giocatore passa una copia del suo PG (o una parte della pila) a un altro PG. Arriva nella borsa. */
function PassaIstanza({ pg, istanza, chiudi, onFatto }: { pg: { id: number; nome: string }; istanza: IstanzaOggetto; chiudi: () => void; onFatto: DopoGestoPg }) {
  const [scelte, setScelte] = useState<{ id: number; nome: string }[] | null>(null);
  const [errScelte, setErrScelte] = useState<string | null>(null);
  const [chi, setChi] = useState("");
  const [q, setQ] = useState(String(istanza.quantita));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    oggettiApi.destinatari(pg.id).then((r) => { if (vivo) setScelte(r.pg); }).catch((e) => { if (vivo) setErrScelte(errorText(e)); });
    return () => { vivo = false; };
  }, [pg.id]);
  const n = istanza.quantita > 1 ? quantita(q, istanza.quantita) : 1;
  const guasto = !chi ? "Scegli a chi lo passi." : n == null ? `La quantità va da 1 a ${istanza.quantita}.` : "";
  async function passa() {
    if (guasto || n == null) return;
    setBusy(true); setErr(null);
    try {
      onFatto(await oggettiApi.passa(pg.id, istanza.id, Number(chi), n < istanza.quantita ? n : undefined));
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Finestra titolo={`Passa «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{busy ? "" : guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !!guasto} onClick={passa}>Passa</button>
    </>}>
      <p className="small muted ogg-testo">Da {pg.nome}{istanza.quantita > 1 ? ` (ne ha ${istanza.quantita})` : ""} a un altro PG: arriva nella sua borsa{istanza.indossata.length ? ", e adesso è indossato: te lo togli" : ""}. Ciò che l'oggetto dava segue chi lo ha.</p>
      <div className="ogg-campi">
        {errScelte ? <InlineError message={errScelte} /> : !scelte ? <Loading /> : !scelte.length ? (
          // D504: «A chi» elenca solo i PG che il tuo PG conosce (il gruppo, i legami, ciò che il Master ha rivelato)
          <p className="small muted">{pg.nome} non conosce ancora nessun altro PG: i compagni di gruppo e chi compare nei suoi legami.</p>
        ) : (
          <div className="field" title="Solo i PG che conosci: i compagni di gruppo, chi compare nei tuoi legami, chi il Master ti ha fatto conoscere">
            <label className="label" htmlFor="ogg-pa-chi">A chi</label>
            <select id="ogg-pa-chi" className="input" value={chi} onChange={(e) => setChi(e.target.value)}>
              <option value="">Scegli…</option>
              {scelte.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
            </select>
          </div>
        )}
        {istanza.quantita > 1 && <CampoQuantita id="ogg-pa-q" value={q} onChange={setQ} max={istanza.quantita} title="Tutta la pila, o una parte" />}
      </div>
      <InlineError message={err} />
    </Finestra>
  );
}

/** D180: il giocatore butta una copia del suo PG (o una parte della pila): esce dall'inventario. */
function ButtaIstanza({ pg, istanza, chiudi, onFatto }: { pg: { id: number; nome: string }; istanza: IstanzaOggetto; chiudi: () => void; onFatto: DopoGestoPg }) {
  const [q, setQ] = useState("1");  // D504: si parte da una copia, non da tutta la pila
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const n = istanza.quantita > 1 ? quantita(q, istanza.quantita) : 1;
  const guasto = n == null ? `La quantità va da 1 a ${istanza.quantita}.` : "";
  async function butta() {
    if (n == null) return;
    setBusy(true); setErr(null);
    try {
      onFatto(await oggettiApi.butta(pg.id, istanza.id, n < istanza.quantita ? n : undefined));
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Finestra titolo={`Butta «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn danger" disabled={busy || !!guasto} onClick={butta}>Butta</button>
    </>}>
      <p className="small ogg-testo">Le copie buttate escono dall'inventario di {pg.nome}: non vanno a nessuno e non si recuperano. Per darle a un altro PG usa «Passa».</p>
      {istanza.quantita > 1 && <div className="ogg-campi"><CampoQuantita id="ogg-bu-q" value={q} onChange={setQ} max={istanza.quantita} title="Tutta la pila, o una parte" /></div>}
      <InlineError message={err} />
    </Finestra>
  );
}

/** I due comandi del giocatore su una copia del suo PG (D180): passa a un altro PG, butta. */
export function AzioniGiocatore({ pg, istanza, onFatto, disabled }: {
  pg: { id: number; nome: string }; istanza: IstanzaOggetto; onFatto: DopoGestoPg; disabled?: boolean;
}) {
  const [aperta, setAperta] = useState<"passa" | "butta" | null>(null);
  return (
    <>
      <button type="button" className="btn ghost icon" disabled={disabled} aria-label={`Passa ${istanza.nome}`}
              title="Passa a un altro PG (anche una parte della pila)" onClick={() => setAperta("passa")}>⇄</button>
      <button type="button" className="btn ghost icon" disabled={disabled} aria-label={`Butta ${istanza.nome}`}
              title="Butta (anche una parte della pila)" onClick={() => setAperta("butta")}>✕</button>
      {aperta === "passa" && <PassaIstanza pg={pg} istanza={istanza} chiudi={() => setAperta(null)} onFatto={onFatto} />}
      {aperta === "butta" && <ButtaIstanza pg={pg} istanza={istanza} chiudi={() => setAperta(null)} onFatto={onFatto} />}
    </>
  );
}

/** Il pulsante «Dai oggetto» con la sua finestra: a un portatore fisso (`a`) o di un oggetto fisso (`oggetto`). */
export function BottoneDaiOggetto({ a, oggetto, onFatto, label = "Dai oggetto", className = "btn" }: {
  a?: PortatoreRif; oggetto?: DefinizioneOggetto; onFatto?: DopoGesto; label?: string; className?: string;
}) {
  const [aperta, setAperta] = useState(false);
  return (
    <>
      <button type="button" className={className} onClick={() => setAperta(true)}
              title={oggetto ? "Dai copie di questo oggetto a un PG, a un PNG o a una creatura" : "Dai un oggetto del catalogo"}>{label}</button>
      {aperta && <DaiOggetto a={a} oggetto={oggetto} chiudi={() => setAperta(false)} onFatto={onFatto} />}
    </>
  );
}

/** Le copie che un portatore ha, con dare, indossare, spostare e togliere: per l'archivio dei PNG, la plancia, la scheda.
 *  Righe compatte, il dettaglio passando sopra, l'elenco scorre nel suo riquadro. */
/** Indossa o rimetti nella borsa una copia di qualunque portatore (D163), dal Master. Niente se l'oggetto non si
 *  indossa; con più alternative di slot si sceglie dove. Ciò che occupava quegli slot torna nella borsa. */
function Indossa({ x, lista, slot, chi, onFatto, onErrore }: {
  x: IstanzaOggetto; lista: IstanzaOggetto[]; slot: SlotDef[]; chi: PortatoreRif; onFatto: DopoGesto; onErrore: (e: string | null) => void;
}) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const alt = x.slot ?? [];
  if (!alt.length && !x.indossata.length) return null;
  async function fai(op: () => Promise<{ a: IstanzeDi; note: string[] }>, fatto: string) {
    setBusy(true); onErrore(null);
    try {
      const r = await op();
      toast("OGGETTI", [`${chi.nome ?? "Il portatore"}: ${fatto}.`, ...r.note]);
      onFatto([r.a]);
    } catch (e) { onErrore(errorText(e)); } finally { setBusy(false); }
  }
  const avviso = (n: number) => {
    const via = tolteIndossando(x, n, lista), dove = slotTesto([alt[n - 1] ?? []], slot);
    return via.length ? `Occupa ${dove}: torna nella borsa ${via.map((o) => o.nome).join(", ")}` : `Occupa ${dove}`;
  };
  const indossa = (n: number) => {
    const via = tolteIndossando(x, n, lista);
    return fai(() => oggettiApi.indossaIstanza(x.id, n), `indossa «${x.nome}»${via.length ? `; nella borsa ${via.map((o) => `«${o.nome}»`).join(", ")}` : ""}`);
  };
  if (x.indossata.length > 0) {
    return <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Metti ${x.nome} nella borsa`} title="Torna nella borsa"
      onClick={() => fai(() => oggettiApi.toglidiDossoIstanza(x.id), `«${x.nome}» nella borsa`)}>Nella borsa</button>;
  }
  const manca = requisitiMancantiTesto(x);  // D649
  if (manca) return <span className="chip warn" title={`${chi.nome ?? "Chi lo porta"} non può equipaggiarlo: ${[manca, quotaRequisitiTesto(x)].filter(Boolean).join(" — ")}`}>requisiti</span>;
  if (alt.length === 1) return <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Indossa ${x.nome}`} title={avviso(1)} onClick={() => indossa(1)}>Indossa</button>;
  return (
    <select className="input tv-mini ogg-dove" value="" disabled={busy} aria-label={`Indossa ${x.nome}: dove`} title="Scegli dove indossarlo: occupa tutti gli slot dell'alternativa"
      onChange={(e) => { if (e.target.value) void indossa(Number(e.target.value)); }}>
      <option value="">Indossa…</option>
      {alt.map((a, i) => <option key={i} value={i + 1} title={avviso(i + 1)}>{slotTesto([a], slot)}</option>)}
    </select>
  );
}

export function OggettiPortatore({ chi, onCambio, max = "min(50vh, 360px)" }: { chi: PortatoreRif; onCambio?: () => void; max?: string }) {
  const [lista, setLista] = useState<IstanzaOggetto[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setLista(null); setErr(null);
    oggettiApi.istanze(chi.tipo, chi.id).then((r) => { if (vivo) setLista(r.istanze); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [chi.tipo, chi.id]);
  const dopo: DopoGesto = (toccati) => {
    const mio = toccati.find((t) => t.tipo === chi.tipo && t.id === chi.id);
    if (mio) setLista(mio.istanze);
    onCambio?.();
  };
  const peso = (lista ?? []).reduce((s, x) => s + (x.peso ?? 0) * x.quantita, 0);
  // i nomi degli slot, quando c'è qualcosa da indossare
  const [slot, setSlot] = useState<SlotDef[]>([]);
  const indossabili = (lista ?? []).some((x) => (x.slot?.length ?? 0) > 0);
  useEffect(() => {
    if (!indossabili) return;
    let vivo = true;
    oggettiApi.sezione().then((r) => { if (vivo) setSlot(r.slot); }).catch(() => undefined);  // senza, si leggono le chiavi
    return () => { vivo = false; };
  }, [indossabili]);
  const [errInd, setErrInd] = useState<string | null>(null);
  const [scheda, setScheda] = useState<number | null>(null);
  const inScheda = scheda != null ? (lista ?? []).find((x) => x.id === scheda) ?? null : null;
  return (
    <div className="stack">
      {inScheda && <SchedaOggetto x={inScheda} slot={slot} chiudi={() => setScheda(null)} />}
      <div className="row">
        <span className="small muted">{lista ? `${lista.length} ${lista.length === 1 ? "copia" : "copie"}${peso ? ` · ${(Math.round(peso * 100) / 100).toLocaleString("it-IT")} kg` : ""}` : ""}</span>
        <span className="spacer" />
        <BottoneDaiOggetto a={chi} onFatto={dopo} />
      </div>
      {err ? <InlineError message={err} /> : !lista ? <Loading /> : lista.length === 0
        ? <p className="small muted">{chi.nome ?? "Questo portatore"} non ha oggetti.</p>
        : (
          <ul className="ogg-righe scroll-y" style={{ "--scroll-max": max } as React.CSSProperties} aria-label={`Oggetti di ${chi.nome ?? "questo portatore"}`}>
            {lista.map((x) => (
              <li key={x.id} className="ogg-riga" title={dettaglioIstanza(x)}>
                <span className="ogg-nome"><button type="button" className="ogg-nome-b" onClick={() => setScheda(x.id)}
                  aria-label={`Apri la scheda di ${x.nome}`}>{x.nome}</button>{x.indossata.length > 0 && <span className="chip ab-chip" title={slotTesto([x.indossata], slot)}> indossato</span>}</span>
                <span className="ogg-q small muted num">{x.quantita > 1 ? `×${x.quantita.toLocaleString("it-IT")}` : ""}</span>
                <Indossa x={x} lista={lista} slot={slot} chi={chi} onFatto={dopo} onErrore={setErrInd} />
                <AzioniIstanza istanza={x} da={chi} onFatto={dopo} />
              </li>
            ))}
          </ul>
        )}
      <InlineError message={errInd} />
    </div>
  );
}

/** I comandi del Master sugli oggetti di un portatore, per l'intestazione di un riquadro (la tab Inventario della
 *  scheda): «Dai oggetto» e «Sposta / togli», che apre le sue copie con i comandi di ogni riga. */
export function ComandiOggetti({ chi, onCambio }: { chi: PortatoreRif; onCambio?: () => void }) {
  const [aperta, setAperta] = useState(false);
  return (
    <span className="row">
      <BottoneDaiOggetto a={chi} onFatto={() => onCambio?.()} />
      <button type="button" className="btn ghost" onClick={() => setAperta(true)} title="Sposta a un altro portatore o togli le copie che ha">Sposta / togli</button>
      {aperta && (
        <Finestra titolo={`Oggetti di ${chi.nome ?? "questo portatore"}`} chiudi={() => setAperta(false)}
                  piede={<button type="button" className="btn" onClick={() => setAperta(false)}>Fatto</button>}>
          <OggettiPortatore chi={chi} onCambio={onCambio} />
        </Finestra>
      )}
    </span>
  );
}

/** Le copie di chiunque: si sceglie il portatore (PG, PNG, creatura), poi come <OggettiPortatore>. Per la plancia. */
export function OggettiDiChiunque({ iniziale, onCambio }: { iniziale?: PortatoreRif; onCambio?: () => void }) {
  const { tutti, err } = usePortatori();
  const [chi, setChi] = useState(iniziale ? chiavePortatore(iniziale) : "");
  const scelte = tutti ? altriPortatori(tutti) : [];
  const rif = daChiave(chi);
  const sel = rif ? scelte.find((p) => p.tipo === rif.tipo && p.id === rif.id) : undefined;
  return (
    <div className="stack">
      {err ? <InlineError message={err} /> : !tutti ? <Loading /> : (
        <div className="field">
          <label className="label" htmlFor="ogg-chi">Di chi</label>
          <ScegliPortatore id="ogg-chi" value={chi} onChange={setChi} scelte={scelte} vuoto="— scegli di chi —" />
        </div>
      )}
      {sel ? <OggettiPortatore key={chi} chi={sel} onCambio={onCambio} />
        : <p className="small muted">Scegli un PG, un PNG o una creatura per vedere, dare, spostare o togliere i suoi oggetti.</p>}
    </div>
  );
}
