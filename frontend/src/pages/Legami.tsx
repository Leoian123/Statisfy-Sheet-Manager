/* Mappa dei legami (alla «relationship map» di Vampire: the Masquerade).
   - Giocatore (Diario → Legami): compone la mappa del suo PG. Frecce verso PG, PNG che conosce e persone che scrive.
     I PNG che il suo PG ha incontrato ci sono già, senza frecce (D586).
     I suoi legami li vedono lui e il Master: chi altro li vede lo decide il Master.
   - Master (Mondo → Legami): vede tutte le mappe, decide la visibilità di ogni legame, aggiunge verità nascoste
     (rotte a parte, /api/legami/segreti), crea PNG sul momento e collega le persone dei giocatori ai PNG veri.
     «Guarda come…» (il selettore unico nella barra del Master, D354 passo 5) mostra la mappa esattamente come la vede
     un PG.
   - Mappa: trascina le persone (la disposizione resta salvata per te), rotella con Ctrl o pulsanti per lo zoom,
     trascina lo sfondo per spostarti, «Schermo intero» per lavorarci comodi (lì anche dita e rotella), «Trova» per
     saltare a una persona nelle mappe grandi.
   Un solo modulo per creare e modificare, che si legge come una frase: «[Kelvin] [ha un debito con] [Bram]».
   Chi vede cosa lo decide il server (routers/legami.py): la pagina mostra solo quello che riceve. */
import { useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as RPointerEvent } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, errorText } from "../api/client";
import { legamiApi, segretiApi, type Legame, type LegameIn, type Mappa, type Nodo, type Posizioni, type TipoNodo, type Visibilita } from "../api/legami";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { Loading } from "../components/Status";
import { TipRow } from "../components/TipRow";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import { useCurrentCharId } from "../layout/AppShell";
import {
  TONO_VAR, cercaNodi, corto, curvature, disponi, filtra, frase, inizialiUniche, inquadraTutto, nomiDi, percorso, riquadro,
  tipoDi, viewBox, visLabel, vicini, zoomA, type Filtro, type Inquadra, type Punto,
} from "../lib/legami";
import { useGuardaCome } from "../lib/guardaCome";
import { Incontrati } from "../components/png/Incontrati";
import { Ricordi } from "../components/Ricordi";
import { RivelaA } from "../components/visione/RivelaA";
import "../styles/legami.css";

const ETICHETTA: Record<TipoNodo, string> = { pg: "PG", png: "PNG", ese: "Creatura", persona: "Persona", org: "Organizzazione", pos: "Possedimento" };

const NUOVA = "__nuova";

/** Schermo stretto (telefono): la mappa si dispone in piedi. */
function useStretto(): boolean {
  const q = "(max-width: 600px)";
  const [v, setV] = useState(() => typeof window !== "undefined" && !!window.matchMedia?.(q).matches);
  useEffect(() => {
    const mq = window.matchMedia?.(q);
    if (!mq) return;
    const f = () => setV(mq.matches);
    mq.addEventListener?.("change", f);
    return () => mq.removeEventListener?.("change", f);
  }, []);
  return v;
}

/** Ultima disposizione calcolata di ogni vista: tornando da «Guarda come…» le persone sono dove le avevi lasciate. */
const DISPOSIZIONI = new Map<string, Record<string, Punto>>();

/** Gettoni dei PNG (immagine principale del ritratto), per versione: si chiedono una volta sola per sessione. */
const GETTONI = new Map<string, string>();
/** Solo immagini incorporate (come le accetta il server): niente URL esterni né «javascript:» nell'href dei gettoni. */
const IMMAGINE = /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/;
const soloImmagine = (src: unknown): string => (typeof src === "string" && src.length <= 400_000 && IMMAGINE.test(src) ? src : "");
const IN_VOLO = new Set<string>();

function useGettoni(m: Mappa): Record<string, string> {
  const [, ridisegna] = useState(0);
  const voluti = m.nodi.filter((n) => n.tipo === "png" && n.gettone);
  const firma = voluti.map((n) => `${n.key}@${n.gettone}`).join(",");
  useEffect(() => {
    const mancano = voluti.filter((n) => !GETTONI.has(`${n.key}@${n.gettone}`) && !IN_VOLO.has(`${n.key}@${n.gettone}`)).slice(0, 60);
    if (!mancano.length) return;
    const ids = mancano.map((n) => `${n.key}@${n.gettone}`);
    ids.forEach((x) => IN_VOLO.add(x));
    const chi = m.vista === "giocatore" ? (m.anteprima ? { come: m.pg } : { char_id: m.pg }) : {};
    legamiApi.gettoni(mancano.map((n) => n.key), chi)
      .then((r) => { mancano.forEach((n, i) => GETTONI.set(ids[i], soloImmagine(r[n.key]))); ridisegna((x) => x + 1); })
      .catch(() => { /* senza gettoni restano le iniziali */ })
      .finally(() => ids.forEach((x) => IN_VOLO.delete(x)));
  }, [firma]); // eslint-disable-line react-hooks/exhaustive-deps
  const out: Record<string, string> = {};
  for (const n of voluti) {
    const src = GETTONI.get(`${n.key}@${n.gettone}`);
    if (src) out[n.key] = src;
  }
  return out;
}

type Modulo = { legame: Legame | null; da?: string; a?: string } | null;

export function Legami() {
  const { user } = useAuth();
  const { chars } = useAppData();
  const isMaster = user?.role === "master";
  const current = useCurrentCharId();
  const [params, setParams] = useSearchParams();
  const miei = useMemo(() => (chars ?? []).filter((c) => isMaster || c.owner_id === user?.id), [chars, isMaster, user?.id]);
  const charParam = Number(params.get("pg")) || null;
  const charId = isMaster ? null : (miei.find((c) => c.id === charParam)?.id ?? (miei.some((c) => c.id === current) ? current : miei[0]?.id ?? null));
  const come = useGuardaCome(isMaster);

  const [m, setM] = useState<Mappa | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);
  const reload = useCallback(() => setNonce((x) => x + 1), []);
  const [sel, setSel] = useState<string | null>(null);
  const [modulo, setModulo] = useState<Modulo>(null);
  const [filtro, setFiltro] = useState<Filtro>("tutti");
  const [testo, setTesto] = useState("");
  const [vistaMobile, setVistaMobile] = useState<"mappa" | "elenco">("mappa");
  const [tolto, setTolto] = useState<Legame | null>(null);
  const toast = useToast();

  const annulla = async () => {
    const l = tolto;
    if (!l) return;
    setTolto(null);
    try {
      const corpo: LegameIn = { char_id: l.char_id, da: l.da, a: l.a, tipo_id: l.tipo_id, nota: l.nota, reciproco: l.reciproco };
      if (isMaster) { corpo.visibilita = l.visibilita; corpo.visibile_a = l.visibile_a; }
      const nuovo = await legamiApi.crea(corpo);
      if (isMaster && l.segreto) {
        await segretiApi.crea({ legame_id: nuovo.id, tipo_id: l.segreto.tipo_id, nota: l.segreto.nota, rivelato_a: l.segreto.rivelato_a ?? [] });
      }
      reload();
    } catch (e) { toast("Legami", [`Non sono riuscito a rimetterlo: ${errorText(e)}`], { bad: true }); reload(); }
  };
  useEffect(() => {
    if (!tolto) return;
    const t = window.setTimeout(() => setTolto(null), 15000);
    return () => window.clearTimeout(t);
  }, [tolto]);

  useEffect(() => {
    if (!isMaster && chars && !charId) { setM(null); setErr(null); return; }
    let alive = true;
    setErr(null);
    legamiApi.mappa(isMaster ? { come } : { char_id: charId })
      .then((x) => { if (alive) setM(x); })
      .catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, [isMaster, charId, come, nonce, chars]);

  // cambiando «guarda come» la selezione e il modulo di prima non valgono più
  useEffect(() => { setSel(null); setModulo(null); }, [come]);

  // su telefono la scheda o il modulo stanno sotto la mappa: ci si porta lì quando si aprono
  const latoRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if ((modulo || sel) && window.innerWidth <= 900) latoRef.current?.scrollIntoView({ block: "start", behavior: "smooth" });
  }, [modulo, sel]);

  // la selezione sparisce se il nodo non c'è più
  useEffect(() => { if (m && sel && !m.nodi.some((n) => n.key === sel)) setSel(null); }, [m, sel]);

  const nomi = useMemo(() => (m ? nomiDi(m.nodi) : {}), [m]);
  const visibili = useMemo(() => (m ? filtra(m.legami, filtro, testo, nomi) : []), [m, filtro, testo, nomi]);

  if (!isMaster && chars && !miei.length) {
    return <Win title="Legami"><p className="muted">Crea prima un personaggio: la mappa dei legami è la sua.</p></Win>;
  }
  if (err) return <Win title="Legami"><p className="hint bad">{err} <button type="button" className="btn ghost" onClick={reload}>Riprova</button></p></Win>;
  if (!m) return <Loading />;

  const anteprima = !!m.anteprima;
  const puoScrivere = !anteprima;
  const selNodo = m.nodi.find((n) => n.key === sel) ?? null;
  const setParam = (k: string, v: string | null) => {
    const p = new URLSearchParams(params);
    if (v) p.set(k, v); else p.delete(k);
    setParams(p, { replace: true });
    setSel(null);
    setModulo(null);
  };

  return (
    <div className="lg-page">
      <div className="lg-top">
        {!isMaster && miei.length > 1 ? (
          <label className="lg-come">
            <span className="label">Mappa di</span>
            <select className="input" value={charId ?? ""} onChange={(e) => setParam("pg", e.target.value)}>
              {miei.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
        ) : null}
      </div>
      <div className="lg-bar">
        {puoScrivere && (
          <button type="button" className="btn primary" onClick={() => setModulo({ legame: null, da: sel ?? (m.pg ? `pg:${m.pg}` : undefined) })}>
            + Nuovo legame
          </button>
        )}
        <span className="lg-spacer" />
        <div className="seg lg-mobile-only" role="group" aria-label="Vista">
          <button type="button" aria-pressed={vistaMobile === "mappa"} onClick={() => setVistaMobile("mappa")}>Mappa</button>
          <button type="button" aria-pressed={vistaMobile === "elenco"} onClick={() => setVistaMobile("elenco")}>Elenco</button>
        </div>
      </div>
      {tolto && (
        <p className="lg-tolto" role="status">
          Legame tolto: {frase(tolto, nomi)}.{" "}
          <button type="button" className="btn" onClick={annulla}>Annulla</button>
          <button type="button" className="btn ghost lg-small" onClick={() => setTolto(null)} aria-label="Chiudi">✕</button>
        </p>
      )}
      {anteprima && (
        <p className="hint">La mappa come la vede {m.pg_tutti.find((c) => c.id === m.pg)?.nome}: solo lettura (per cambiarla, «Torna a vedere tutto» in alto).</p>
      )}

      <div className="lg-cols">
        <div className={`lg-col-mappa${vistaMobile === "elenco" ? " lg-hide-mobile" : ""}`}>
          {m.nodi.length <= (m.pg ? 1 : 0) && !m.legami.length ? (
            <Win title="Mappa">
              <div className="lg-vuota">
                <p><b>{anteprima ? "Questo personaggio non vede ancora nessun legame." : m.vista === "master" ? "Nessun legame ancora." : "La tua mappa è vuota."}</b></p>
                {puoScrivere && <p className="muted small">Comincia da chi conosci: un amico, un nemico, qualcuno a cui devi un favore. Ogni legame è una freccia con un tipo e una nota.</p>}
                {puoScrivere && <button type="button" className="btn primary" onClick={() => setModulo({ legame: null, da: m.pg ? `pg:${m.pg}` : undefined })}>+ Il primo legame</button>}
              </div>
            </Win>
          ) : (
            <MappaViva m={m} legami={visibili} sel={sel} onSel={setSel} onArco={(l) => setModulo({ legame: l })} />
          )}
          <Legenda m={m} />
        </div>

        <div className="lg-col-lato" ref={latoRef}>
          {modulo ? (
            <ModuloLegame key={modulo.legame?.id ?? `n-${modulo.da}-${modulo.a}`} m={m} modulo={modulo} isMaster={isMaster}
                          sola={anteprima || (modulo.legame != null && !modulo.legame.mio)}
                          onChiudi={() => setModulo(null)} onFatto={() => { setModulo(null); reload(); }}
                          onTolto={(l) => { setModulo(null); setTolto(l); reload(); }} />
          ) : selNodo ? (
            <SchedaNodo m={m} n={selNodo} isMaster={isMaster && !anteprima} puoScrivere={puoScrivere} nomi={nomi}
                        onChiudi={() => setSel(null)} onLegame={(l) => setModulo({ legame: l })}
                        onNuovo={(k) => setModulo({ legame: null, da: k === `pg:${m.pg}` || !m.pg ? k : `pg:${m.pg}`, a: k === `pg:${m.pg}` ? undefined : (m.pg ? k : undefined) })}
                        onCambio={reload} />
          ) : null}
          <Win title={`Legami (${visibili.length}${visibili.length !== m.legami.length ? ` di ${m.legami.length}` : ""})`}>
            <div className="lg-filtri">
              <input className="input" type="search" placeholder="Cerca un nome o una nota" value={testo} onChange={(e) => setTesto(e.target.value)} aria-label="Cerca nei legami" />
              {m.vista === "master" && !anteprima && (
                <select className="input" value={filtro} onChange={(e) => setFiltro(e.target.value as Filtro)} aria-label="Filtra i legami">
                  <option value="tutti">Tutti</option>
                  <option value="master">Scritti da me</option>
                  <option value="giocatori">Scritti dai giocatori</option>
                  <option value="nascosti">Nascosti ai giocatori</option>
                  <option value="segreti">Con un segreto</option>
                </select>
              )}
            </div>
            <ElencoLegami m={m} legami={visibili} nomi={nomi} onApri={(l) => setModulo({ legame: l })} />
          </Win>
          {m.vista === "master" && !anteprima && m.da_collegare.length > 0 && (
            <DaCollegare m={m} onCambio={reload} />
          )}
        </div>
      </div>
    </div>
  );
}

/* ---------------- la mappa: trascina, zoom, sposta, schermo intero, trova ---------------- */
type Gesto =
  | { tipo: "nodo"; key: string; dx: number; dy: number; mosso: boolean; x0: number; y0: number }
  | { tipo: "sfondo"; x0: number; y0: number; v0: Inquadra; mosso: boolean }
  | { tipo: "pizzico"; d0: number; v0: Inquadra; mezzo: Punto };

function MappaViva({ m, legami, sel, onSel, onArco }: {
  m: Mappa; legami: Legame[]; sel: string | null; onSel: (k: string | null) => void; onArco: (l: Legame) => void;
}) {
  const toast = useToast();
  const svgRef = useRef<SVGSVGElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const chiave = m.chiave_disposizione;
  const [fissi, setFissiStato] = useState<Posizioni>(m.disposizione);
  const fissiRef = useRef(fissi);
  const setFissi = (f: Posizioni) => { fissiRef.current = f; setFissiStato(f); };
  useEffect(() => setFissi(m.disposizione), [chiave]); // eslint-disable-line react-hooks/exhaustive-deps
  const keys = useMemo(() => m.nodi.map((n) => n.key), [m.nodi]);
  const archi = useMemo(() => m.legami.map((l) => [l.da, l.a] as [string, string]), [m.legami]);
  const centro = m.pg ? `pg:${m.pg}` : null;
  const stretto = useStretto();
  // la disposizione si ricalcola solo quando cambiano nodi o archi (non a ogni trascinamento)
  const base = useMemo(() => {
    const k = `${chiave}:${stretto ? "alto" : "largo"}`;
    const p = disponi(keys, archi, centro, fissi, DISPOSIZIONI.get(k) ?? {}, stretto ? "alto" : "largo");
    DISPOSIZIONI.set(k, p);
    return p;
  }, [keys.join(","), archi.map((a) => a.join(">")).join(","), centro, chiave, stretto]); // eslint-disable-line react-hooks/exhaustive-deps
  const pos = useMemo(() => {
    const out: Record<string, Punto> = { ...base };
    for (const [k, p] of Object.entries(fissi)) if (out[k]) out[k] = p;
    return out;
  }, [base, fissi]);

  const [boxFisso, setBoxFisso] = useState<ReturnType<typeof riquadro> | null>(null);
  const box = boxFisso ?? riquadro(pos);
  const [inq, setInq] = useState<Inquadra | null>(null);   // null = tutta la mappa
  const v = inq ?? inquadraTutto(box);
  const vb = viewBox(box, v);
  const [grande, setGrande] = useState(false);
  const gesto = useRef<Gesto | null>(null);
  const dita = useRef(new Map<number, { x: number; y: number }>());

  const curv = useMemo(() => curvature(legami), [legami]);
  const evid = sel ? vicini(legami, sel) : null;
  const etichette = legami.length <= 14 || v.s >= 1.8;   // con tante frecce: etichette sulla persona scelta o da vicino
  const ini = useMemo(() => inizialiUniche(m.nodi), [m.nodi]);
  const gettoni = useGettoni(m);
  const nomi = useMemo(() => nomiDi(m.nodi), [m.nodi]);

  // Esc esce dallo schermo intero; la pagina sotto non scorre
  useEffect(() => {
    if (!grande) return;
    const f = (e: KeyboardEvent) => { if (e.key === "Escape") setGrande(false); };
    window.addEventListener("keydown", f);
    const prima = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { window.removeEventListener("keydown", f); document.body.style.overflow = prima; };
  }, [grande]);

  const svgPunto = useCallback((e: { clientX: number; clientY: number }): Punto => {
    const ctm = svgRef.current?.getScreenCTM();
    if (!ctm) return { x: 0, y: 0 };
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(ctm.inverse());
    return { x: p.x, y: p.y };
  }, []);

  // Rotella: nello schermo intero sempre, altrimenti con Ctrl (così la pagina continua a scorrere)
  const vRef = useRef(v);
  vRef.current = v;
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const f = (e: WheelEvent) => {
      if (!grande && !e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      setInq(zoomA(vRef.current, e.deltaY < 0 ? 1.15 : 1 / 1.15, svgPunto(e)));
    };
    svg.addEventListener("wheel", f, { passive: false });
    return () => svg.removeEventListener("wheel", f);
  }, [grande, svgPunto]);

  const salva = (f: Posizioni) => {
    legamiApi.disposizione(chiave, f).catch((e) => toast("Legami", [`Disposizione non salvata: ${errorText(e)}`], { bad: true }));
  };

  const giu = (e: RPointerEvent<SVGSVGElement>) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    dita.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (dita.current.size === 2) {
      const [a, b] = [...dita.current.values()];
      gesto.current = { tipo: "pizzico", d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, v0: v, mezzo: svgPunto({ clientX: (a.x + b.x) / 2, clientY: (a.y + b.y) / 2 }) };
      return;
    }
    const t = e.target as Element;
    if (t.closest(".lg-arco")) return;   // le frecce si aprono col clic
    const g = t.closest<SVGGElement>(".lg-nodo");
    const k = g?.dataset.key;
    if (k && pos[k]) {
      const p = svgPunto(e);
      gesto.current = { tipo: "nodo", key: k, dx: pos[k].x - p.x, dy: pos[k].y - p.y, mosso: false, x0: e.clientX, y0: e.clientY };
    } else {
      gesto.current = { tipo: "sfondo", x0: e.clientX, y0: e.clientY, v0: v, mosso: false };
    }
  };
  const muovi = (e: RPointerEvent<SVGSVGElement>) => {
    if (dita.current.has(e.pointerId)) dita.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const g = gesto.current;
    if (!g) return;
    if (g.tipo === "pizzico") {
      if (dita.current.size < 2) return;
      const [a, b] = [...dita.current.values()];
      setInq(zoomA(g.v0, Math.hypot(a.x - b.x, a.y - b.y) / g.d0, g.mezzo));
      return;
    }
    if (!g.mosso) {
      if (Math.hypot(e.clientX - g.x0, e.clientY - g.y0) < 5) return;
      // sul telefono, fuori dallo schermo intero, lo sfondo lascia scorrere la pagina
      if (g.tipo === "sfondo" && e.pointerType === "touch" && !grande) { gesto.current = null; return; }
      g.mosso = true;
      svgRef.current?.setPointerCapture?.(e.pointerId);
      if (g.tipo === "nodo") setBoxFisso(box);
    }
    if (g.tipo === "nodo") {
      const p = svgPunto(e);
      setFissi({ ...fissiRef.current, [g.key]: { x: p.x + g.dx, y: p.y + g.dy } });
    } else {
      const r = svgRef.current?.getBoundingClientRect();
      if (!r) return;
      const k = viewBox(box, g.v0).w / r.width;
      setInq({ ...g.v0, cx: g.v0.cx - (e.clientX - g.x0) * k, cy: g.v0.cy - (e.clientY - g.y0) * k });
    }
  };
  const su = (e: RPointerEvent<SVGSVGElement>) => {
    dita.current.delete(e.pointerId);
    const g = gesto.current;
    if (g?.tipo === "pizzico") { if (dita.current.size === 0) gesto.current = null; return; }
    gesto.current = null;
    if (!g) return;
    if (g.tipo === "nodo") {
      if (g.mosso) {
        setBoxFisso(null);
        salva(fissiRef.current);
      } else onSel(sel === g.key ? null : g.key);
    } else if (!g.mosso) onSel(null);
  };
  const annullaGesto = (e: RPointerEvent<SVGSVGElement>) => { dita.current.delete(e.pointerId); gesto.current = null; setBoxFisso(null); };

  const riordina = () => { setFissi({}); DISPOSIZIONI.delete(`${chiave}:${stretto ? "alto" : "largo"}`); salva({}); setInq(null); };
  const vai = (k: string) => {
    onSel(k);
    const p = pos[k];
    if (p) setInq({ s: Math.max(v.s, 1.8), cx: p.x, cy: p.y });
  };
  const toni = ["positivo", "neutro", "teso", "negativo"] as const;

  return (
    <div ref={wrapRef} className={`lg-mappa-wrap${grande ? " grande" : ""}`} role={grande ? "dialog" : undefined} aria-label={grande ? "Mappa a schermo intero" : undefined}>
      <Win title="Mappa" right={
        <span className="lg-strumenti">
          {Object.keys(fissi).length > 0 && <button type="button" className="btn ghost lg-small" onClick={riordina} title="Dimentica le posizioni spostate a mano">Rimetti in ordine</button>}
          <button type="button" className="btn ghost lg-small" onClick={() => setGrande((x) => !x)} aria-pressed={grande}>{grande ? "Chiudi ✕" : "⛶ Schermo intero"}</button>
        </span>
      }>
        <div className="lg-tela">
          <Trova m={m} onVai={vai} />
          <div className="lg-zoom" role="group" aria-label="Zoom">
            <button type="button" className="btn lg-small" onClick={() => setInq(zoomA(v, 1.3, { x: v.cx, y: v.cy }))} aria-label="Ingrandisci">+</button>
            <button type="button" className="btn lg-small" onClick={() => setInq(zoomA(v, 1 / 1.3, { x: v.cx, y: v.cy }))} aria-label="Rimpicciolisci">−</button>
            <button type="button" className="btn lg-small" onClick={() => setInq(null)} disabled={!inq} title="Tutta la mappa">Adatta</button>
          </div>
          <svg ref={svgRef} className={`lg-svg${grande ? " grande" : ""}`} viewBox={`${vb.x} ${vb.y} ${vb.w} ${vb.h}`}
               style={grande ? undefined : { aspectRatio: `${box.w} / ${box.h}` }} role="group" aria-label="Mappa dei legami"
               onPointerDown={giu} onPointerMove={muovi} onPointerUp={su} onPointerCancel={annullaGesto}
               onKeyDown={(e) => {
                 if (e.key === "+" || e.key === "=") setInq(zoomA(v, 1.3, { x: v.cx, y: v.cy }));
                 else if (e.key === "-") setInq(zoomA(v, 1 / 1.3, { x: v.cx, y: v.cy }));
                 else if (e.key === "0") setInq(null);
               }}>
            <defs>
              {toni.map((t) => (
                <marker key={t} id={`lg-f-${t}`} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                  <path d="M0,0 L10,5 L0,10 z" fill={TONO_VAR[t]} />
                </marker>
              ))}
              {[20, 24].map((r) => <clipPath key={r} id={`lg-clip-${r}`}><circle r={r} /></clipPath>)}
            </defs>
            <rect x={vb.x - vb.w} y={vb.y - vb.h} width={vb.w * 3} height={vb.h * 3} fill="transparent" />
            {legami.map((l) => {
              const p = pos[l.da], q = pos[l.a];
              if (!p || !q) return null;
              // chi conosce la verità (giocatore che l'ha scoperta) vede la freccia per quello che è
              const t = tipoDi(m, m.vista === "giocatore" && l.segreto ? (l.segreto.tipo_id ?? l.tipo_id) : l.tipo_id);
              const { d, mezzo } = percorso(p, q, curv[l.id] ?? 0);
              const spento = evid && !(evid.has(l.da) && evid.has(l.a) && (l.da === sel || l.a === sel));
              const nascosto = m.vista === "master" && l.visibilita === "nessuno";
              const mostra = etichette || (sel && (l.da === sel || l.a === sel));
              return (
                <g key={l.id} className={`lg-arco${spento ? " spento" : ""}`} onClick={() => onArco(l)}>
                  <title>{`${frase(l, nomi)} · ${t.nome}${l.nota ? ` — ${l.nota}` : ""}`}</title>
                  <path d={d} className="lg-hit" />
                  <path d={d} stroke={TONO_VAR[t.tono]} className={`lg-linea${nascosto ? " nascosto" : ""}${l.char_id != null && m.vista === "master" ? " del-pg" : ""}`}
                        markerEnd={`url(#lg-f-${t.tono})`} markerStart={l.reciproco ? `url(#lg-f-${t.tono})` : undefined} />
                  {mostra && (
                    <text x={mezzo.x} y={mezzo.y} className="lg-etichetta" style={{ fill: TONO_VAR[t.tono] }}>
                      {(l.segreto || l.segreto_ignoto ? "🔒 " : "") + t.nome}
                    </text>
                  )}
                </g>
              );
            })}
            {m.nodi.map((n) => {
              const p = pos[n.key];
              if (!p) return null;
              const spento = evid && !evid.has(n.key);
              return (
                <g key={n.key} data-key={n.key} transform={`translate(${p.x.toFixed(1)},${p.y.toFixed(1)})`}
                   className={`lg-nodo lg-${n.tipo}${n.mio ? " mio" : ""}${n.morto ? " morto" : ""}${sel === n.key ? " sel" : ""}${spento ? " spento" : ""}`}
                   role="button" tabIndex={0} aria-label={`${n.nome}${n.sotto ? `, ${n.sotto}` : ""}`} aria-pressed={sel === n.key}
                   onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSel(sel === n.key ? null : n.key); } }}>
                  <title>{`${n.nome}${n.sotto ? `\n${n.sotto}` : ""}`}</title>
                  <circle r={n.mio ? 24 : 20} />
                  {gettoni[n.key] ? (
                    <>
                      <image href={gettoni[n.key] /* gettone-sicuro: solo data:image, vedi soloImmagine */} x={-(n.mio ? 24 : 20)} y={-(n.mio ? 24 : 20)} width={n.mio ? 48 : 40} height={n.mio ? 48 : 40}
                             preserveAspectRatio="xMidYMid slice" clipPath={`url(#lg-clip-${n.mio ? 24 : 20})`} className="lg-gettone" />
                      <circle r={n.mio ? 24 : 20} className="lg-bordo" />
                    </>
                  ) : <text className="lg-ini" dy="0.35em">{ini[n.key]}</text>}
                  <text className="lg-nome" y={n.mio ? 38 : 34}>{(n.morto ? "† " : "") + corto(n.nome)}</text>
                </g>
              );
            })}
          </svg>
        </div>
        {m.nodi.some((n) => !pos[n.key]) && (
          <p className="hint lg-aiuto">{m.nodi.filter((n) => !pos[n.key]).length} persone senza legami non sono disegnate: le trovi con «Trova» e in «+ Nuovo legame».</p>
        )}
        <p className="hint lg-aiuto">
          Tocca una persona per vedere i suoi legami, una freccia per aprirla. Trascina le persone per sistemarle (la disposizione resta salvata);
          trascina lo sfondo per spostarti, {grande ? "rotella o due dita per lo zoom, Esc per uscire." : "Ctrl + rotella o i pulsanti per lo zoom. Sul telefono apri lo schermo intero per spostare e ingrandire con le dita."}
        </p>
      </Win>
    </div>
  );
}

/** Ricerca per saltare a una persona nelle mappe grandi. */
function Trova({ m, onVai }: { m: Mappa; onVai: (k: string) => void }) {
  const [t, setT] = useState("");
  const [i, setI] = useState(0);
  const ris = useMemo(() => cercaNodi(m.nodi, t), [m.nodi, t]);
  const scegli = (k: string) => { onVai(k); setT(""); setI(0); };
  return (
    <div className="lg-trova">
      <input className="input" type="search" value={t} placeholder="Trova…" aria-label="Trova una persona nella mappa"
             onChange={(e) => { setT(e.target.value); setI(0); }}
             onKeyDown={(e) => {
               if (e.key === "ArrowDown") { e.preventDefault(); setI((x) => Math.min(x + 1, ris.length - 1)); }
               else if (e.key === "ArrowUp") { e.preventDefault(); setI((x) => Math.max(x - 1, 0)); }
               else if (e.key === "Enter" && ris[i]) { e.preventDefault(); scegli(ris[i].key); }
               else if (e.key === "Escape") setT("");
             }} />
      {t.trim() && (
        <ul className="lg-trova-ris" role="listbox" aria-label="Persone trovate">
          {ris.length ? ris.map((n, k) => (
            <li key={n.key} role="option" aria-selected={k === i}>
              <button type="button" onMouseDown={(e) => e.preventDefault()} onClick={() => scegli(n.key)}>
                <b>{n.nome}</b> <span className="muted small">{ETICHETTA[n.tipo].toLowerCase()}</span>
              </button>
            </li>
          )) : <li className="muted small lg-trova-vuoto">Nessuno con questo nome.</li>}
        </ul>
      )}
    </div>
  );
}

function Legenda({ m }: { m: Mappa }) {
  return (
    <div className="lg-legenda" aria-label="Legenda">
      {m.toni.map((x) => <span key={x.tono}><i style={{ background: TONO_VAR[x.tono] }} />{x.nome}</span>)}
      <span><i className="lg-l-pg" />PG</span>
      <span><i className="lg-l-png" />PNG</span>
      <span><i className="lg-l-per" />Persona scritta a mano</span>
      {m.vista === "master" && <span><i className="lg-l-nasc" />Nascosto ai giocatori</span>}
      {m.vista === "master" && <span><b className="chip violet">Nome</b> scritto da quel giocatore</span>}
      <span>🔒 segreto</span>
    </div>
  );
}

/* ---------------- elenco ---------------- */
function ElencoLegami({ m, legami, nomi, onApri }: { m: Mappa; legami: Legame[]; nomi: Record<string, string>; onApri: (l: Legame) => void }) {
  if (!legami.length) return <p className="muted small">Nessun legame{m.legami.length ? " con questi filtri" : ""}.</p>;
  const master = m.vista === "master";
  return (
    <div className="lg-elenco scroll-y">
      {legami.map((l) => {
        const t = tipoDi(m, l.tipo_id);
        const st = l.segreto ? tipoDi(m, l.segreto.tipo_id ?? l.tipo_id) : null;
        return (
          <TipRow key={l.id} className="lg-riga" tip={
            <>
              <div><b>{frase(l, nomi)}</b> · {t.nome}</div>
              {l.nota && <div className="lg-pre">{l.nota}</div>}
              {l.segreto && <div className="lg-pre lg-segreto">🔒 {l.scoperto ? "Hai scoperto" : "In realtà"}: {st?.nome}{l.segreto.nota ? ` — ${l.segreto.nota}` : ""}</div>}
              {l.segreto_ignoto && <div className="lg-pre lg-segreto">🔒 C'è un segreto dietro questo legame: non sai quale.</div>}
              <div className="muted">Scritto da {l.autore}{master ? ` · ${visLabel(l.visibilita, true, l.visibile_a.length)}` : ""}</div>
            </>
          }>
            <button type="button" className="lg-riga-b" onClick={() => onApri(l)}>
              <i className="lg-tono" style={{ background: TONO_VAR[t.tono] }} />
              <span className="lg-chi">{frase(l, nomi)}</span>
              <span className="lg-tipo" style={{ color: TONO_VAR[t.tono] }}>{t.nome}</span>
              {(l.segreto || l.segreto_ignoto) && <span title={l.segreto ? "Ha un segreto" : "Ha un segreto: non sai quale"}>🔒</span>}
              {master && l.visibilita === "nessuno" && <span className="chip muted" title="Nessun altro giocatore lo vede">nascosto</span>}
              {master && l.visibilita === "alcuni" && (
                <span className="chip muted" title="Lo vedono solo loro">solo {corto(l.visibile_a.map((id) => m.pg_tutti.find((c) => c.id === id)?.nome ?? "?").join(", "), 16)}</span>
              )}
              {l.char_id != null && (master || !l.mio) && <span className="chip violet" title={`Scritto da ${l.autore}`}>{corto(l.autore, 10)}</span>}
            </button>
          </TipRow>
        );
      })}
    </div>
  );
}

/* ---------------- scheda di un nodo ---------------- */
const TIPO_SU: Partial<Record<Nodo["tipo"], "pg" | "npc" | "creatura">> = { pg: "pg", png: "npc", ese: "creatura" };

function SchedaNodo({ m, n, isMaster, puoScrivere, nomi, onChiudi, onLegame, onNuovo, onCambio }: {
  m: Mappa; n: Nodo; isMaster: boolean; puoScrivere: boolean; nomi: Record<string, string>;
  onChiudi: () => void; onLegame: (l: Legame) => void; onNuovo: (k: string) => void; onCambio: () => void;
}) {
  const toast = useToast();
  const navigate = useNavigate();
  const gettone = useGettoni(m)[n.key];
  const suoi = m.legami.filter((l) => l.da === n.key || l.a === n.key);
  const miaPersona = n.tipo === "persona" && (isMaster || n.char_id === m.pg);
  const [nome, setNome] = useState(n.nome);
  const [nota, setNota] = useState(n.tipo === "persona" ? n.sotto : "");
  const [conferma, setConferma] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setNome(n.nome); setNota(n.tipo === "persona" ? n.sotto : ""); setConferma(false); }, [n.key, n.nome, n.sotto, n.tipo]);

  const salva = async () => {
    setBusy(true);
    try {
      await legamiApi.modificaPersona(n.id, { nome, nota, version: n.version });
      toast("Legami", ["Persona salvata."]);
      onCambio();
    } catch (e) { toast("Legami", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  };
  const elimina = async () => {
    setBusy(true);
    try { await legamiApi.eliminaPersona(n.id); onChiudi(); onCambio(); }
    catch (e) { toast("Legami", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  };
  const annota = () => {
    const p = new URLSearchParams();
    if (m.pg && m.vista === "giocatore") p.set("char", String(m.pg));
    p.set("png", n.key);
    p.set("nome", n.nome);
    navigate(`/diario?${p.toString()}`);
  };

  return (
    <Win title={<span className="lg-nodo-t">{n.nome}</span>} right={<button type="button" className="btn ghost lg-small" onClick={onChiudi} aria-label="Chiudi">✕</button>}>
      <div className="lg-scheda">
        {gettone && <img className="lg-gettone-big" src={gettone} alt={`Gettone di ${n.nome}`} />}
        <div className="lg-chips">
          <span className={`chip ${n.tipo === "pg" ? "violet" : n.tipo === "png" ? "gold" : n.tipo === "org" ? "good" : n.tipo === "pos" ? "warn" : "muted"}`}>{ETICHETTA[n.tipo]}</span>
          {n.mio && <span className="chip good">Il tuo personaggio</span>}
          {n.morto && <span className="chip bad">Morto</span>}
          {n.scritta_da && <span className="chip muted">scritta da {n.scritta_da}</span>}
        </div>
        {n.sotto && n.tipo !== "persona" && <p className="small muted lg-pre">{n.sotto}</p>}
        {miaPersona && puoScrivere ? (
          <div className="lg-form-mini">
            <label className="field"><span className="label">Nome</span>
              <input className="input" value={nome} maxLength={60} onChange={(e) => setNome(e.target.value)} /></label>
            <label className="field"><span className="label">Chi è</span>
              <textarea className="input" rows={2} value={nota} maxLength={300} onChange={(e) => setNota(e.target.value)} placeholder="es. barba rossa, lavora al porto" /></label>
            <div className="lg-azioni">
              <button type="button" className="btn" disabled={busy || !nome.trim() || (nome === n.nome && nota === n.sotto)} onClick={salva}>Salva</button>
              {conferma
                ? <><button type="button" className="btn danger" disabled={busy} onClick={elimina}>Sì, elimina{suoi.length ? ` (e ${suoi.length} legam${suoi.length === 1 ? "e" : "i"})` : ""}</button>
                    <button type="button" className="btn ghost" onClick={() => setConferma(false)}>No</button></>
                : <button type="button" className="btn ghost" onClick={() => setConferma(true)}>Elimina persona</button>}
            </div>
          </div>
        ) : n.tipo === "persona" && n.sotto ? <p className="small lg-pre">{n.sotto}</p> : null}
        {isMaster && n.tipo === "persona" && <CollegaPng m={m} n={n} onCambio={onCambio} />}
        {isMaster && n.tipo === "png" && !!n.alias?.length && <AliasPng n={n} onCambio={onCambio} />}
        {/* D590: del Master, le altre personalità dello stesso PNG; del giocatore, quelle che sa essere la stessa persona */}
        {n.personalita && m.vista === "master" && (
          <p className="small">È la stessa persona di {n.personalita.filter((x) => x.id !== n.id).map((x) => x.nome).join(", ")}. <span className="muted">Lo sa chi decidi tu, dalla sua scheda in Mondo › PNG.</span></p>
        )}
        {isMaster && n.tipo === "png" && <Incontrati npcId={n.id} nome={n.nome} />}
        {/* D587: ciò che il PG con cui si guarda ricorda di questa persona */}
        {m.pg != null && m.vista !== "master" && !(n.tipo === "pg" && n.id === m.pg) && TIPO_SU[n.tipo] && (
          (n.personalita ?? [{ id: n.id, nome: "" }]).map((x) => (
            <Ricordi key={`r${m.pg}${n.key}${x.id}`} chi={{ tipo: "pg", id: m.pg! }} su={{ tipo: TIPO_SU[n.tipo]!, id: x.id }} titolo={x.nome ? `Che cosa ricordi di ${x.nome}` : "Che cosa ricordi"} />
          ))
        )}
        <div className="lg-azioni">
          {puoScrivere && <button type="button" className="btn primary" onClick={() => onNuovo(n.key)}>+ Legame con {corto(n.nome, 18)}</button>}
          {puoScrivere && (n.tipo === "png" || n.tipo === "persona") && <button type="button" className="btn" onClick={annota}>Annota nel diario</button>}
        </div>
        <div>
          <span className="label">Legami ({suoi.length})</span>
          <ElencoLegami m={m} legami={suoi} nomi={nomi} onApri={onLegame} />
        </div>
      </div>
    </Win>
  );
}

function CollegaPng({ m, n, onCambio }: { m: Mappa; n: Nodo; onCambio: () => void }) {
  const toast = useToast();
  const sugg = useMemo(() => {
    const t = n.nome.toLowerCase();
    return m.png_tutti.find((p) => t.includes(p.nome.toLowerCase().split(" ")[0]) || p.nome.toLowerCase().includes(t))?.id ?? "";
  }, [m.png_tutti, n.nome]);
  const [npc, setNpc] = useState<number | "">(n.npc_id ?? sugg);
  const [busy, setBusy] = useState(false);
  const fai = async (cosa: "collega" | "scollega" | "crea") => {
    setBusy(true);
    try {
      if (cosa === "crea") await legamiApi.personaInPng(n.id);
      else await legamiApi.modificaPersona(n.id, cosa === "scollega" ? { scollega: true } : { npc_id: Number(npc) });
      toast("Legami", [cosa === "scollega" ? "Collegamento tolto."
        : cosa === "crea" ? `PNG «${n.nome}» creato nell'archivio e collegato. Il giocatore non vede differenze.`
          : "Collegata: per te ora è quel PNG, il giocatore la vede col suo nome."]);
      onCambio();
    } catch (e) { toast("Legami", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  };
  return (
    <div className="lg-collega">
      <span className="label">È un PNG dell'archivio?</span>
      <div className="lg-collega-r">
        <select className="input" value={npc} onChange={(e) => setNpc(e.target.value ? Number(e.target.value) : "")} aria-label="PNG da collegare">
          <option value="">— scegli il PNG —</option>
          {m.png_tutti.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
        </select>
        <button type="button" className="btn" disabled={busy || npc === ""} onClick={() => fai("collega")}>Collega</button>
        {n.npc_id != null && <button type="button" className="btn ghost" disabled={busy} onClick={() => fai("scollega")}>Scollega</button>}
      </div>
      {n.npc_id == null && (
        <button type="button" className="btn ghost lg-small lg-crea-png" disabled={busy} onClick={() => fai("crea")}>
          Non c'è ancora: crea il PNG «{corto(n.nome, 24)}»
        </button>
      )}
      <p className="hint">{n.char_id != null
        ? "Il giocatore continua a vederla con il nome che le ha dato: il vero nome non trapela."
        : "Da qui in poi è quel PNG: i suoi legami passano sul PNG dell'archivio."}</p>
    </div>
  );
}

/** Persone dei giocatori già collegate a questo PNG: si possono scollegare se il collegamento era sbagliato. */
function AliasPng({ n, onCambio }: { n: Nodo; onCambio: () => void }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const scollega = async (id: number) => {
    setBusy(true);
    try { await legamiApi.modificaPersona(id, { scollega: true }); toast("Legami", ["Collegamento tolto: torna tra le persone da collegare."]); onCambio(); }
    catch (e) { toast("Legami", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  };
  return (
    <div className="lg-collega">
      <span className="label">I giocatori lo chiamano</span>
      {n.alias!.map((p) => (
        <div key={p.id} className="lg-collega-r">
          <span className="small">«{p.nome}» <span className="muted">· {p.scritta_da}</span></span>
          <button type="button" className="btn ghost lg-small" disabled={busy} onClick={() => scollega(p.id)}>Scollega</button>
        </div>
      ))}
    </div>
  );
}

function DaCollegare({ m, onCambio }: { m: Mappa; onCambio: () => void }) {
  return (
    <Win title={`Persone scritte dai giocatori (${m.da_collegare.length})`}>
      <p className="hint">Collegale a un PNG dell'archivio (o creane uno): così i legami dei giocatori finiscono sul PNG giusto nella tua mappa.</p>
      <div className="lg-dacoll scroll-y">
        {m.da_collegare.map((n) => (
          <div key={n.key} className="lg-dacoll-r">
            <div><b>{n.nome}</b> <span className="muted small">· {n.scritta_da}</span>{n.sotto && <div className="small muted">{n.sotto}</div>}</div>
            <CollegaPng m={m} n={n} onCambio={onCambio} />
          </div>
        ))}
      </div>
    </Win>
  );
}

/* ---------------- modulo: nuovo / modifica ---------------- */
function ModuloLegame({ m, modulo, isMaster, sola, onChiudi, onFatto, onTolto }: {
  m: Mappa; modulo: NonNullable<Modulo>; isMaster: boolean; sola: boolean; onChiudi: () => void; onFatto: () => void;
  onTolto: (l: Legame) => void;
}) {
  const toast = useToast();
  const l = modulo.legame;
  const master = isMaster && m.vista === "master";
  const [da, setDa] = useState(l?.da ?? modulo.da ?? "");
  const [a, setA] = useState(l?.a ?? modulo.a ?? "");
  const [nuovoDa, setNuovoDa] = useState("");
  const [nuovoA, setNuovoA] = useState("");
  const [tipo, setTipo] = useState<number | null>(l?.tipo_id ?? null);
  const [nota, setNota] = useState(l?.nota ?? "");
  const [reciproco, setReciproco] = useState(l?.reciproco ?? false);
  const [vis, setVis] = useState<Visibilita>(l?.visibilita ?? "nessuno");
  const [visA, setVisA] = useState<number[]>(l?.visibile_a ?? []);
  const [conSegreto, setConSegreto] = useState(!!l?.segreto);
  const [sTipo, setSTipo] = useState<number | null>(l?.segreto?.tipo_id ?? null);
  const [sNota, setSNota] = useState(l?.segreto?.nota ?? "");
  const [rivA, setRivA] = useState<number[]>(l?.segreto?.rivelato_a ?? []);
  const [errore, setErrore] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [conferma, setConferma] = useState(false);

  const nomi = nomiDi(m.nodi);
  for (const s of m.scelte) nomi[s.key] ??= s.nome;
  const gruppi = useMemo(() => {
    const g: Record<string, { key: string; nome: string; sotto: string }[]> = { pg: [], png: [], ese: [], persona: [], org: [], pos: [] };
    for (const s of m.scelte) g[s.tipo].push(s);
    // un capo già nel legame ma non più tra le scelte resta selezionabile
    for (const k of [l?.da, l?.a]) if (k && !m.scelte.some((s) => s.key === k)) {
      const n = m.nodi.find((x) => x.key === k);
      if (n) g[n.tipo].push({ key: k, nome: n.nome, sotto: "" });
    }
    return g;
  }, [m.scelte, m.nodi, l?.da, l?.a]);
  const t = tipoDi(m, tipo);

  if (sola && l) {
    const st = l.segreto ? tipoDi(m, l.segreto.tipo_id ?? l.tipo_id) : null;
    return (
      <Win title="Legame" right={<button type="button" className="btn ghost lg-small" onClick={onChiudi} aria-label="Chiudi">✕</button>}>
        <div className="lg-scheda">
          <p className="lg-frase"><b>{nomi[l.da]}</b> <span style={{ color: TONO_VAR[t.tono] }}>{t.nome}</span> <b>{nomi[l.a]}</b>{l.reciproco ? " (reciproco)" : ""}</p>
          {l.nota && <p className="lg-pre">{l.nota}</p>}
          {l.segreto && <p className="lg-pre lg-segreto">🔒 {l.scoperto ? "Hai scoperto" : "In realtà"}: {st?.nome}{l.segreto.nota ? ` — ${l.segreto.nota}` : ""}</p>}
          {l.segreto_ignoto && <p className="lg-pre lg-segreto">🔒 C'è un segreto dietro questo legame: non sai quale.</p>}
          <p className="hint">Scritto da {l.autore}. {m.anteprima ? "Anteprima: si guarda soltanto." : "Solo chi l'ha scritto può cambiarlo."}</p>
        </div>
      </Win>
    );
  }

  const toggle = (arr: number[], id: number) => (arr.includes(id) ? arr.filter((x) => x !== id) : [...arr, id]);
  const nomeOk = (k: string, nome: string) => k !== NUOVA || !!nome.trim();
  const stessi = !!da && da === a && da !== NUOVA;
  const pronto = !!da && !!a && !!tipo && nomeOk(da, nuovoDa) && nomeOk(a, nuovoA) && !stessi
    && !(da === NUOVA && a === NUOVA && nuovoDa.trim().toLowerCase() === nuovoA.trim().toLowerCase())
    && (!master || vis !== "alcuni" || visA.length > 0);
  const segretoVoluto = master && conSegreto && (!!sNota.trim() || (!!sTipo && sTipo !== tipo));

  const nuovoNodo = async (nome: string) => (master
    ? legamiApi.nuovoPng({ nome: nome.trim() })
    : legamiApi.nuovaPersona({ char_id: m.pg, nome: nome.trim() })).then((x) => x.key);

  const salva = async () => {
    setErrore(null);
    setBusy(true);
    let creato = false;
    try {
      const daKey = da === NUOVA ? await nuovoNodo(nuovoDa) : da;
      if (da === NUOVA) creato = true;
      const aKey = a === NUOVA ? await nuovoNodo(nuovoA) : a;
      if (a === NUOVA) creato = true;
      if (tipo == null) throw new Error("Scegli che legame è.");
      const corpo: LegameIn = { da: daKey, a: aKey, tipo_id: tipo, nota, reciproco };
      if (master) { corpo.visibilita = vis; corpo.visibile_a = vis === "alcuni" ? visA : []; }
      else corpo.char_id = m.pg;
      let salvato: Legame;
      if (l) {
        const { char_id: _c, ...patch } = corpo;
        salvato = await legamiApi.modifica(l.id, { ...patch, version: l.version });
      } else {
        salvato = await legamiApi.crea(corpo);
      }
      // il segreto ha rotte sue (/api/legami/segreti)
      if (master) {
        const s = l?.segreto;
        if (segretoVoluto) {
          const dati = { tipo_id: sTipo, nota: sNota, rivelato_a: rivA };
          if (s) await segretiApi.modifica(s.id, { ...dati, stesso_tipo: !sTipo, version: s.version });
          else await segretiApi.crea({ legame_id: salvato.id, ...dati });
        } else if (s) {
          await segretiApi.elimina(s.id);
        }
      }
      toast("Legami", [l ? "Legame aggiornato." : "Legame aggiunto alla mappa."]);
      onFatto();
    } catch (e) {
      setErrore(e instanceof ApiError && e.status === 409 && /altrove/.test(e.message) ? "Qualcuno l'ha cambiato nel frattempo: chiudi e riapri il legame." : errorText(e));
      if (creato) onFatto();   // la persona o il PNG nuovo sono stati creati comunque: ricarica per vederli
    } finally { setBusy(false); }
  };
  const elimina = async () => {
    if (!l) return;
    setBusy(true);
    try { await legamiApi.elimina(l.id); onTolto(l); }
    catch (e) { setErrore(errorText(e)); } finally { setBusy(false); }
  };

  const etichettaNuova = master ? "+ PNG nuovo…" : "+ Persona nuova…";
  const sel = (val: string, set: (v: string) => void, label: string) => (
    <select className="input" value={val} onChange={(e) => set(e.target.value)} data-campo={label}>
      <option value="">— scegli —</option>
      {gruppi.pg.length > 0 && <optgroup label="Personaggi">{gruppi.pg.map((s) => <option key={s.key} value={s.key}>{s.nome}{s.key === `pg:${m.pg}` ? " (tu)" : ""}</option>)}</optgroup>}
      {gruppi.png.length > 0 && <optgroup label="PNG">{gruppi.png.map((s) => <option key={s.key} value={s.key}>{s.nome}</option>)}</optgroup>}
      {gruppi.ese.length > 0 && <optgroup label="Creature">{gruppi.ese.map((s) => <option key={s.key} value={s.key}>{s.nome}</option>)}</optgroup>}
      {gruppi.persona.length > 0 && <optgroup label="Persone scritte a mano">{gruppi.persona.map((s) => <option key={s.key} value={s.key}>{s.nome}</option>)}</optgroup>}
      {gruppi.org.length > 0 && <optgroup label="Organizzazioni e regni">{gruppi.org.map((s) => <option key={s.key} value={s.key}>{s.nome}</option>)}</optgroup>}
      {gruppi.pos.length > 0 && <optgroup label="Possedimenti">{gruppi.pos.map((s) => <option key={s.key} value={s.key}>{s.nome}</option>)}</optgroup>}
      <option value={NUOVA}>{etichettaNuova}</option>
    </select>
  );
  const campoNuovo = (val: string, set: (v: string) => void, chi: string) => (
    <label className="field lg-nuovo"><span className="label">{master ? `Nome del PNG nuovo (${chi})` : `Nome della persona nuova (${chi})`}</span>
      <input className="input" autoFocus value={val} maxLength={60} onChange={(e) => set(e.target.value)}
             placeholder={master ? "es. «Gualtiero l'oste»" : "es. «il fabbro con la barba rossa»"} />
      <span className="hint">{master ? "Finisce nell'archivio PNG: completalo dopo in Mondo → PNG."
        : "Non sai come si chiama? Scrivi come lo ricordi: il Master potrà collegarlo al PNG giusto."}</span>
    </label>
  );

  return (
    <Win title={l ? "Modifica legame" : "Nuovo legame"} gold right={<button type="button" className="btn ghost lg-small" onClick={onChiudi} aria-label="Chiudi">✕</button>}>
      <form className="lg-modulo" onSubmit={(e) => { e.preventDefault(); if (pronto && !busy) void salva(); }}>
        <div className="lg-frase-f">
          <label className="lg-fr"><span className="label">Chi</span>{sel(da, setDa, "Chi")}</label>
          {da === NUOVA && campoNuovo(nuovoDa, setNuovoDa, "chi")}
          <label className="lg-fr"><span className="label">Che legame ha</span>
            <select className="input lg-tipo-sel" value={tipo ?? ""} onChange={(e) => setTipo(e.target.value ? Number(e.target.value) : null)} style={tipo != null ? { color: TONO_VAR[t.tono] } : undefined}>
              <option value="">— scegli —</option>
              {m.tipi.filter((x) => !x.archiviata || x.id === tipo).map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
            </select>
          </label>
          <label className="lg-fr"><span className="label">Con chi</span>{sel(a, setA, "Con chi")}</label>
          {a === NUOVA && campoNuovo(nuovoA, setNuovoA, "con chi")}
        </div>
        {stessi && <p className="hint bad">Scegli due persone diverse.</p>}
        <label className="lg-check"><input type="checkbox" checked={reciproco} onChange={(e) => setReciproco(e.target.checked)} /> Vale in entrambi i sensi</label>
        <label className="field"><span className="label">Nota</span>
          <textarea className="input" rows={2} value={nota} maxLength={300} onChange={(e) => setNota(e.target.value)} placeholder="Cosa li lega? es. «gli deve 30 corone dalla notte al porto»" />
        </label>

        {master ? (
          <div className="field">
            <span className="label">Chi lo vede</span>
            <div className="seg lg-seg" role="group" aria-label="Chi lo vede">
              <button type="button" aria-pressed={vis === "nessuno"} onClick={() => setVis("nessuno")}>{l?.char_id != null ? "Solo l'autore" : "Nessun giocatore"}</button>
              <button type="button" aria-pressed={vis === "alcuni"} onClick={() => setVis("alcuni")}>Rivela ad alcuni</button>
            </div>
            {vis === "alcuni" && (
              <div className="lg-chips-sel">
                {m.pg_tutti.filter((c) => c.id !== l?.char_id).map((c) => (
                  <label key={c.id} className="lg-chip-sel"><input type="checkbox" checked={visA.includes(c.id)} onChange={() => setVisA(toggle(visA, c.id))} />{c.nome}</label>
                ))}
              </div>
            )}
            <span className="hint">{vis === "nessuno" ? (l?.char_id != null ? `Lo vedete solo tu e ${l.autore}.` : "Resta tuo: i giocatori non lo vedono.")
              : "Lo vedono anche i personaggi spuntati."}</span>
            {l && (
              <span className="row">
                <RivelaA dato={{ tipo: "legame", id: l.id }} etichetta="Rivela a… (anche a un'organizzazione)" />
                {l.segreto && <RivelaA dato={{ tipo: "segreto", id: l.segreto.id }} etichetta="Rivela il segreto a…" />}
              </span>
            )}
          </div>
        ) : (
          <p className="hint">{l && l.visibilita !== "nessuno"
            ? "Il Master l'ha rivelato ad alcuni personaggi."
            : "Lo vedete tu e il Master: è lui a decidere se mostrarlo ad altri."}</p>
        )}

        {master && (
          <details className="lg-det" open={conSegreto} onToggle={(e) => setConSegreto((e.target as HTMLDetailsElement).open)}>
            <summary>{l?.segreto ? "Verità nascosta" : "Aggiungi una verità nascosta"}</summary>
            <p className="hint">I giocatori vedono la faccia sopra; la verità la vedi tu e chi la scopre.</p>
            <div className="lg-frase-2">
              <span className="small muted">In realtà è</span>
              <select className="input" value={sTipo ?? ""} onChange={(e) => setSTipo(e.target.value ? Number(e.target.value) : null)} aria-label="Tipo vero del legame">
                <option value="">lo stesso legame</option>
                {m.tipi.filter((x) => !x.archiviata || x.id === sTipo).map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
              </select>
            </div>
            <textarea className="input" rows={2} value={sNota} maxLength={300} onChange={(e) => setSNota(e.target.value)} placeholder="es. «lo vende alla Gilda dei Ladri»" aria-label="Nota segreta" />
            <span className="label">L'hanno scoperta</span>
            <div className="lg-chips-sel">
              {m.pg_tutti.map((c) => (
                <label key={c.id} className="lg-chip-sel"><input type="checkbox" checked={rivA.includes(c.id)} onChange={() => setRivA(toggle(rivA, c.id))} />{c.nome}</label>
              ))}
            </div>
            {l?.segreto && !segretoVoluto && <p className="hint bad">Salvando così la verità nascosta viene tolta.</p>}
          </details>
        )}

        {errore && <p className="hint bad" role="alert">{errore}</p>}
        <div className="lg-azioni">
          <button type="submit" className="btn primary" disabled={!pronto || busy}>{l ? "Salva" : "Aggiungi alla mappa"}</button>
          <button type="button" className="btn ghost" onClick={onChiudi}>Annulla</button>
          <span className="lg-spacer" />
          {l && (conferma
            ? <><button type="button" className="btn danger" disabled={busy} onClick={elimina}>Sì, togli</button><button type="button" className="btn ghost" onClick={() => setConferma(false)}>No</button></>
            : <button type="button" className="btn danger" onClick={() => setConferma(true)}>Togli legame</button>)}
        </div>
        {!pronto && !busy && <p className="hint">{!da ? "Scegli da chi parte il legame." : !tipo ? "Scegli che legame è." : !a ? "Scegli con chi."
          : !nomeOk(da, nuovoDa) || !nomeOk(a, nuovoA) ? (master ? "Scrivi il nome del PNG nuovo." : "Scrivi il nome della persona nuova.")
            : master && vis === "alcuni" && !visA.length ? "Spunta chi lo vede, oppure scegli «Tutti i giocatori»." : ""}</p>}
      </form>
    </Win>
  );
}
