/* Mondo → PNG (solo Master). Preset a strati come voci del catalogo (Catalogo › Preset), motore in backend/app/png/: qui si compone, si pesca,
   si riscrive a mano e si salva. Lo stesso motore e gli stessi pezzi servono il wizard PNG della Forgia.
   Vita e danno non si salvano mai: «Calcola combattimento» li chiede al server.
   Pensata per una partita in corso: la bozza sopravvive al cambio di pagina, i campi dell'archivio si salvano da soli
   quando si esce dal campo, niente finestre del browser. */
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { errorText } from "../api/client";
import {
  pngApi, type BozzaPng, type CatalogoPng, type Combattimento, type Comparsa, type Controllo, type NuovoOut, type Ritratto, type Strati,
} from "../api/png";
import type { Npc } from "../api/types";
import { AbilitaPng } from "../components/AbilitaPersonaggio";
import { TalentiPng } from "../components/TalentiPersonaggio";
import { MaledizioniPortatore } from "../components/Maledizioni";
import { OggettiPortatore } from "../components/oggetti/GestioneOggetti";
import { StatusPortatore } from "../components/StatusAddosso";
import { Avatar, Avvisi, ComposizioneView, RitrattoPanel, SchedaView, StratiForm, useCatalogo } from "../components/png/PngParts";
import { Loading } from "../components/Status";
import { Tabs } from "../components/Tabs";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import { attLabel, ATT_TONE, affinitaLabel, bozzaNuova, conStrato, idStrato, nuovoSeme, parola } from "../lib/png";
import { RivelaA } from "../components/visione/RivelaA";
import { BarraBlocco, Casella, CasellaTutti, useScelta } from "../components/SceltaMultipla";
import { regniApi } from "../api/regni";
import { InBlocco } from "../components/png/InBlocco";
import { AliasPng } from "../components/png/PersonePng";
import { DatiBrevi, PersonalitaPng } from "../components/png/PersonalitaPng";
import { rigaPersonalita, senzaCorpo } from "../lib/personalita";
import { Incontrati } from "../components/png/Incontrati";
import { Luoghi } from "../components/Luoghi";
import { Ricordi } from "../components/Ricordi";
import { conferma } from "../lib/conferma";

type Tab = "nuovo" | "comparse" | "in-blocco" | "archivio" | "preset" | "controlla";
const TABS: Tab[] = ["nuovo", "comparse", "in-blocco", "archivio", "preset", "controlla"];

/** Stato che resta per la sessione del browser (cambio di pagina, ricarica), mai sul server. */
function useSessione<T>(chiave: string, iniziale: () => T): [T, (v: T) => void] {
  const [v, setV] = useState<T>(() => {
    try { const s = sessionStorage.getItem(chiave); return s ? (JSON.parse(s) as T) : iniziale(); } catch { return iniziale(); }
  });
  const set = (x: T) => { setV(x); try { sessionStorage.setItem(chiave, JSON.stringify(x)); } catch { /* storage non disponibile */ } };
  return [v, set];
}

const haScritto = (b: BozzaPng) => Object.values(b.campi).some((v) => v.trim()) || !!b.nome?.trim();

export function Png() {
  const { cat, err } = useCatalogo();
  const [params, setParams] = useSearchParams();
  const tab = (TABS.includes(params.get("tab") as Tab) ? params.get("tab") : "nuovo") as Tab;
  const apri = Number(params.get("id")) || null;
  const vai = (t: Tab, id?: number) => setParams(id ? { tab: t, id: String(id) } : { tab: t }, { replace: true });
  const [bozza, setBozza] = useSessione<BozzaPng>("png-bozza", () => bozzaNuova());
  const [comparse, setComparse] = useSessione<ComparseStato>("png-comparse", () => ({ righe: null, seme: null, salvate: false }));
  if (err) return <Win title="PNG"><p className="hint bad">{err}</p></Win>;
  if (!cat) return <Loading text="Leggo i preset dei PNG…" />;
  const tabs = [
    { key: "nuovo" as const, label: "Nuovo" }, { key: "comparse" as const, label: "Comparse" }, { key: "in-blocco" as const, label: "In blocco" },
    { key: "archivio" as const, label: "Archivio" }, { key: "preset" as const, label: "Preset" }, { key: "controlla" as const, label: "Controlla" },
  ];
  return (
    <div className="png-page">
      <Tabs tabs={tabs} active={tab} onChange={(t) => vai(t)} label="Sezione PNG">
        {tab === "nuovo" && <Nuovo cat={cat} bozza={bozza} setBozza={setBozza} onSalvato={(id) => vai("archivio", id)} />}
        {tab === "comparse" && <Comparse cat={cat} stato={comparse} setStato={setComparse} onApri={async (b) => {
          if (haScritto(bozza) && !await conferma("Nella scheda Nuovo c'è un PNG con campi scritti a mano. Lo sostituisco con questa comparsa?")) return;
          setBozza(b);
          vai("nuovo");
        }} />}
        {tab === "in-blocco" && <InBlocco onCreati={() => undefined} />}
        {tab === "archivio" && <Archivio cat={cat} apri={apri} onApri={(id) => vai("archivio", id)} />}
        {tab === "preset" && <Preset cat={cat} />}
        {tab === "controlla" && <Controlla />}
      </Tabs>
    </div>
  );
}

/* ================= Nuovo ================= */
function Nuovo({ cat, bozza, setBozza, onSalvato }: { cat: CatalogoPng; bozza: BozzaPng; setBozza: (b: BozzaPng) => void; onSalvato: (id: number) => void }) {
  const toast = useToast();
  const [out, setOut] = useState<NuovoOut | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [comp, setComp] = useState<NuovoOut["composizione"] | null>(null);
  const [ritratto, setRitratto] = useState<Ritratto>({ descrizione: "", immagini: [] });
  const [descToccata, setDescToccata] = useState(false);
  const [busy, setBusy] = useState(false);
  const [cambiata, setCambiata] = useState<string | null>(null);
  const seq = useRef(0);
  const prima = useRef<{ chiave: string; nome: string; difetto: string | null } | null>(null);

  // anteprima dal server a ogni modifica (composizione + scheda pescata con il seme), risposte vecchie scartate
  useEffect(() => {
    const n = ++seq.current;
    const t = window.setTimeout(() => {
      pngApi.componi(bozza).then((c) => { if (n === seq.current) setComp(c); }).catch(() => undefined);
      pngApi.nuovo(bozza)
        .then((r) => { if (n === seq.current) { setOut(r); setErrore(null); } })
        .catch((e) => { if (n === seq.current) { setOut(null); setErrore(errorText(e)); } });
    }, 200);
    return () => window.clearTimeout(t);
  }, [JSON.stringify(bozza)]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { if (out && !descToccata) setRitratto((r) => ({ ...r, descrizione: out.scheda.ritratto.descrizione })); }, [out, descToccata]);

  // se strati o seme cambiano quando ci sono campi scritti a mano, la persona sotto è un'altra: va detto
  useEffect(() => {
    if (!out) return;
    const chiave = [bozza.ruolo, bozza.eta, bozza.razza, bozza.zona, bozza.regno, bozza.insediamento, bozza.seme, bozza.ritocchi.join("|")].join("/");
    const p = prima.current;
    const scritti = Object.values(bozza.campi).filter((v) => v.trim()).length;
    if (p && p.chiave !== chiave && scritti && (p.nome !== out.scheda.nome || p.difetto !== out.scheda.difetto)) {
      setCambiata(`La persona è stata ripescata (${p.nome} → ${out.scheda.nome}): i ${scritti} campi che hai scritto restano, controlla che tornino ancora (la contraddizione soprattutto).`);
    }
    prima.current = { chiave, nome: out.scheda.nome, difetto: out.scheda.difetto };
  }, [out]); // eslint-disable-line react-hooks/exhaustive-deps

  const s = out?.scheda;
  const campo = (k: string, v: string) => setBozza({ ...bozza, campi: { ...bozza.campi, [k]: v } });
  const senzaNome = !!s && s.nome.startsWith("[") && !bozza.nome?.trim();
  const motivoBlocco = errore ?? (senzaNome ? "Scrivi un nome: per questa razza e questo regno i documenti non danno uno stile di nomi." : null);

  async function salva() {
    setBusy(true);
    try {
      const r = await pngApi.nuovo(bozza, { salva: true, ritratto });
      toast("PNG", [`«${r.scheda.nome}» è nell'archivio.`, ...r.avvisi.slice(0, 2)], { gold: true });
      // D496: il PNG dopo parte pulito (ruolo, età, razza di base); resta solo il luogo, dove si sta popolando
      setBozza(bozzaNuova({ zona: bozza.zona, regno: bozza.regno, insediamento: bozza.insediamento,
                            zona_id: bozza.zona_id, regno_id: bozza.regno_id, insediamento_id: bozza.insediamento_id }));
      setRitratto({ descrizione: "", immagini: [] });
      setDescToccata(false);
      setCambiata(null);
      prima.current = null;
      if (r.npc) onSalvato(r.npc.id);
    } catch (e) {
      toast("PNG", [errorText(e)], { bad: true });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="png-nuovo">
      <Win title="Strati del preset">
        <StratiForm cat={cat} value={bozza} onChange={(v) => setBozza({ ...bozza, ...v })} />
        <div className="png-grid">
          <label className="png-f"><span className="label">Nome</span>
            <input className="input" maxLength={100} value={bozza.nome ?? ""} placeholder={s?.nome ?? ""} aria-invalid={senzaNome || undefined}
              onChange={(e) => setBozza({ ...bozza, nome: e.target.value })} /></label>
          <label className="png-f"><span className="label">Livello</span>
            <input className="input num" type="number" min={1} max={999} value={bozza.livello ?? ""} placeholder={s ? String(s.livello) : ""}
              onChange={(e) => setBozza({ ...bozza, livello: e.target.value })} /></label>
          <label className="png-f"><span className="label">Genere</span>
            <select className="input" value={bozza.genere ?? ""} onChange={(e) => setBozza({ ...bozza, genere: e.target.value as BozzaPng["genere"] })}>
              <option value="">pescato{s ? ` (${s.genere === "f" ? "donna" : "uomo"})` : ""}</option><option value="f">donna</option><option value="m">uomo</option>
            </select></label>
          <div className="png-f"><span className="label">Seme</span>
            <div className="row"><span className="mono small">{bozza.seme}</span>
              <button type="button" className="btn" onClick={() => setBozza({ ...bozza, seme: nuovoSeme() })}>Rigenera</button></div>
            <span className="hint">Nuova pescata: ciò che hai scritto a mano resta.</span></div>
        </div>
        <Avvisi errori={errore ? [errore] : []} avvisi={out?.avvisi ?? []} />
        {cambiata && <p className="hint png-cambiata" role="status">{cambiata} <button type="button" className="btn xs" onClick={() => setCambiata(null)}>Ok</button></p>}
      </Win>
      <div className="png-cols">
        {comp && <Win title="Componi" className="png-col-comp"><ComposizioneView c={comp} /></Win>}
        <Win title={s ? s.nome : "Scheda semplificata"} className="png-col-scheda" right={s && <span className="chip muted">{s.id}</span>}>
          {s ? <SchedaView s={s} campi={bozza.campi} onCampo={campo} combattimento={out?.combattimento} /> : <p className="small muted">{errore ?? "Pesco…"}</p>}
        </Win>
        <Win title="Ritratto e immagini" className="png-col-rit">
          <RitrattoPanel r={ritratto} nome={s?.nome ?? "?"} busy={busy}
            onChange={(r) => { if (r.descrizione !== ritratto.descrizione) setDescToccata(true); setRitratto(r); }} />
        </Win>
      </div>
      <div className="png-barra" role="region" aria-label="Salvataggio">
        <button type="button" className="btn primary" disabled={!s || busy || senzaNome} onClick={salva}>{busy ? "Salvataggio…" : "Salva nell'archivio"}</button>
        <span className={`hint ${motivoBlocco ? "bad" : ""}`}>{motivoBlocco ?? (s ? `${s.nome}, Lv ${s.livello}: finisce nell'archivio come scheda; da lì si promuove a completa.` : "")}</span>
      </div>
    </div>
  );
}

/* ================= Comparse ================= */
interface ComparseStato {
  righe: Comparsa[] | null; seme: number | null; salvate: boolean; quante?: number;
  /** D515 (P-6): il luogo e i ruoli per id; le chiavi accanto vengono da sessioni di prima e si leggono ancora */
  luogo?: Strati; ruoli_id?: number[];
  zona?: string; regno?: string; insediamento?: string;
}

function Comparse({ cat, stato, setStato, onApri }: { cat: CatalogoPng; stato: ComparseStato; setStato: (s: ComparseStato) => void; onApri: (b: BozzaPng) => void }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const base: Strati = stato.luogo ?? { ruolo: "", eta: "", razza: "", zona: stato.zona ?? cat.zone[0]?.chiave ?? "", regno: stato.regno ?? "valeria",
                                        insediamento: stato.insediamento ?? "villaggio", ritocchi: [] };
  const zonaId = base.zona_id != null || base.zona ? idStrato(cat.zone, base.zona_id, base.zona) : null;
  const zona = cat.zone.find((z) => z.id === zonaId);
  const regnoId = zona ? idStrato(cat.regni, null, zona.regno) : idStrato(cat.regni, base.regno_id, base.regno);
  const tipoId = zona ? idStrato(cat.insediamenti, null, zona.insediamento) : idStrato(cat.insediamenti, base.insediamento_id, base.insediamento);
  const quante = stato.quante ?? 6;
  const ruoli = (stato.ruoli_id ?? []).filter((i) => cat.ruoli.some((r) => r.id === i));
  const set = (p: Partial<ComparseStato>) => setStato({ ...stato, ...p });
  const luogo = (k: "zona" | "regno" | "insediamento", v: string) => set({ luogo: conStrato(base, cat, k, v ? Number(v) : null), righe: null, salvate: false });
  const nomeRuolo = (i: number) => cat.ruoli.find((r) => r.id === i)?.nome ?? String(i);
  async function genera(salva = false) {
    setBusy(true);
    try {
      const r = await pngApi.comparse(zona ? { zona_id: zona.id } : { regno_id: regnoId, insediamento_id: tipoId }, quante, salva,
                                      salva ? stato.seme ?? undefined : undefined, ruoli);
      set({ righe: r.comparse, seme: r.seme, salvate: salva });
      if (salva) toast("PNG", [`${r.npc?.length ?? 0} comparse salvate nell'archivio.`], { gold: true });
    } catch (e) {
      toast("PNG", [errorText(e)], { bad: true });
    } finally {
      setBusy(false);
    }
  }
  return (
    <Win title="Comparse">
      <p className="small muted">Righe per riempire una scena: al più un ben disposto se sono tre o più, difetto e voce che non si ripetono (Taratura §3).</p>
      <div className="png-grid">
        <label className="png-f"><span className="label">Zona</span>
          <select className="input" value={zonaId ?? ""} onChange={(e) => luogo("zona", e.target.value)}>
            {cat.zone.map((z) => <option key={z.chiave} value={z.id ?? ""}>{z.nome}</option>)}
            <option value="">Nessuna</option>
          </select></label>
        <label className="png-f"><span className="label">Regno</span>
          <select className="input" disabled={!!zona} value={regnoId ?? ""} onChange={(e) => luogo("regno", e.target.value)}>
            {cat.regni.map((r) => <option key={r.chiave} value={r.id ?? ""}>{r.nome}</option>)}</select></label>
        <label className="png-f"><span className="label">Insediamento</span>
          <select className="input" disabled={!!zona} value={tipoId ?? ""} onChange={(e) => luogo("insediamento", e.target.value)}>
            {cat.insediamenti.map((r) => <option key={r.chiave} value={r.id ?? ""}>{r.nome}</option>)}</select></label>
        <label className="png-f"><span className="label">Quante</span>
          <input className="input num" type="number" min={1} max={30} value={quante} onChange={(e) => set({ quante: Math.max(1, Math.min(30, Number(e.target.value) || 1)) })} /></label>
        <label className="png-f"><span className="label">Ruoli</span>
          <select className="input" value="" title="Le comparse pescano il ruolo fra quelli scelti; nessuno = i soliti di una scena (cittadini, contadini, guardie, viaggiatori…)"
            onChange={(e) => { if (e.target.value) set({ ruoli_id: [...ruoli, Number(e.target.value)], righe: null, salvate: false }); }}>
            <option value="">{ruoli.length ? "Aggiungi un ruolo…" : "I soliti di una scena"}</option>
            {cat.ruoli.filter((r) => r.id != null && !ruoli.includes(r.id)).map((r) => <option key={r.chiave} value={r.id ?? ""} title={r.descrizione ?? undefined}>{r.nome}</option>)}
          </select></label>
      </div>
      {ruoli.length > 0 && (
        <div className="row png-ruoli-scelti">
          {ruoli.map((r) => (
            <button key={r} type="button" className="chip" title="Togli questo ruolo" aria-label={`Togli ${nomeRuolo(r)}`} onClick={() => set({ ruoli_id: ruoli.filter((x) => x !== r), righe: null, salvate: false })}>
              {nomeRuolo(r)} ✕</button>
          ))}
        </div>
      )}
      <div className="row">
        <button type="button" className="btn primary" disabled={busy} onClick={() => genera(false)}>{stato.righe ? "Altre comparse" : "Genera"}</button>
        {stato.righe && <button type="button" className="btn" disabled={busy || stato.salvate} onClick={() => genera(true)}>
          {stato.salvate ? "Salvate nell'archivio ✓" : "Salva tutte nell'archivio"}</button>}
      </div>
      {stato.righe && (
        <ul className="png-comparse scroll-y">
          {stato.righe.map((c) => (
            <li key={c.id} className="png-cmp">
              <Avatar nome={c.nome} size={32} />
              <details className="png-cmp-t">
                <summary><b>{c.nome}</b> <span className="xs muted">{parola(c.ruolo)} · Lv {c.livello} · {c.tratto}</span></summary>
                <span className="xs muted">{parola(c.razza)}, {c.eta}. Difetto: {c.difetto}. Voce: {c.voce}</span>
              </details>
              <span className={`chip ${ATT_TONE[c.atteggiamento]}`}>{attLabel(c.atteggiamento)}</span>
              <button type="button" className="btn xs" title="Apre la comparsa nella scheda Nuovo: stessi strati, seme, nome e livello"
                onClick={() => {
                  const [regno, resto] = c.provenienza.luogo.split("/");
                  const zonaC = cat.zone.some((z) => z.chiave === resto) ? resto : "";
                  onApri({ ...bozzaNuova({ ruolo: c.ruolo, eta: c.eta, razza: c.razza, zona: zonaC, regno: zonaC ? "" : regno, insediamento: zonaC ? "" : resto,
                                           ritocchi: [...c.provenienza.ritocchi] }, c.provenienza.seme),
                           nome: c.nome, livello: c.livello, genere: c.genere });
                }}>Apri come scheda</button>
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}

/* ================= Archivio ================= */
type Filtro = "tutti" | "comparsa" | "scheda" | "completa" | "vivi" | "morti";
const statoDi = (n: Npc) => Object.values(n.scheda?.stato ?? {})[0];

function Archivio({ cat, apri, onApri }: { cat: CatalogoPng; apri: number | null; onApri: (id: number) => void }) {
  const toast = useToast();
  const [npcs, setNpcs] = useState<Npc[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<Filtro>("tutti");
  const [cerca, setCerca] = useState("");
  const [comb, setComb] = useState<Combattimento | null>(null);
  const [busy, setBusy] = useState(false);
  const [giorno, setGiorno] = useSessione<number>("png-giorno", () => 1);
  const [memoria, setMemoria] = useState("");
  const [causa, setCausa] = useState<string | null>(null);
  const [campi, setCampi] = useState<Record<string, string>>({});
  const [ultimi, setUltimi] = useState<string[]>([]);
  const sc = useScelta();

  const [posti, setPosti] = useState<{ id: number; nome: string }[]>([]);
  useEffect(() => { pngApi.schede().then(setNpcs).catch((e) => setErr(errorText(e))); }, []);
  // D496: il luogo per id è un possedimento; senza possedimenti (o senza diritto) il menu resta vuoto
  useEffect(() => { regniApi.possedimenti().then((l) => setPosti(l.map((x) => ({ id: x.id, nome: x.nome })).sort((a, b) => a.nome.localeCompare(b.nome)))).catch(() => setPosti([])); }, []);
  /** D495: lo stesso luogo a più PNG insieme; tutto o niente. */
  const inBlocco = async (ids: number[], campi: Record<string, unknown>) => {
    let ok = false;
    await fai(() => pngApi.inBlocco(ids, campi), async (r) => {
      ok = true;
      toast("PNG", [`${r.testo}.`]);
      setNpcs(await pngApi.schede());
    });
    return ok;
  };
  const lista = useMemo(() => (npcs ?? []).filter((n) => {
    const st = statoDi(n);
    if (cerca.trim() && !`${n.name} ${n.role} ${n.place}`.toLowerCase().includes(cerca.trim().toLowerCase())) return false;
    if (filtro === "morti") return !!st && !st.vivo;
    if (filtro === "vivi") return !st || st.vivo;
    return filtro === "tutti" || n.dettaglio === filtro;
  }), [npcs, filtro, cerca]);
  const n = (npcs ?? []).find((x) => x.id === apri) ?? lista[0] ?? null;
  useEffect(() => { setComb(null); setCampi({}); setUltimi([]); setCausa(null); }, [n?.id]);

  const sostituisci = (x: Npc) => setNpcs((l) => (l ?? []).map((y) => (y.id === x.id ? x : y)));
  async function fai<T>(f: () => Promise<T>, ok?: (r: T) => void) {
    setBusy(true);
    try { const r = await f(); ok?.(r); } catch (e) { toast("PNG", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }
  // i campi scritti si salvano quando il campo perde il fuoco: cambiare PNG o pagina non perde niente
  function salvaCampo(k: string) {
    if (!n || campi[k] == null) return;
    const v = campi[k];
    void fai(() => pngApi.ritocca(n.id, { [k]: v.trim() || null }), (r) => {
      sostituisci(r.npc);
      setCampi((c) => { const x = { ...c }; delete x[k]; return x; });
      if (r.avvisi.length) setUltimi(r.avvisi.map((a) => a.testo));
    });
  }

  if (err) return <p className="hint bad">{err}</p>;
  if (!npcs) return <Loading text="Archivio dei PNG…" />;
  const s = n?.scheda;
  const stato = n ? statoDi(n) : undefined;
  const morto = !!stato && !stato.vivo;
  const aggiorna = (ev: Parameters<typeof pngApi.aggiorna>[1]) => n && fai(() => pngApi.aggiorna(n.id, ev), (r) => { sostituisci(r.npc); setUltimi(r.avvisi); });
  const rileggi = () => void pngApi.schede().then(setNpcs, (e) => toast("PNG", [errorText(e)], { bad: true }));
  // D589: una personalità ha il suo nome e i suoi legami; vita, status, abilità e oggetti sono del PNG che ha il corpo
  const senza = !!n && senzaCorpo(n);
  const personalita = (x: Npc) => <PersonalitaPng n={x} altri={npcs} busy={busy} fai={fai} onCambio={rileggi} onApri={onApri} />;
  return (
    <div className="png-arch">
      <Win title="Archivio" right={<span className="chip muted">{lista.length}/{npcs.length}</span>} className="png-arch-l">
        <div className="png-arch-f">
          <input className="input" type="search" placeholder="Cerca nome, ruolo, luogo…" value={cerca} onChange={(e) => setCerca(e.target.value)} aria-label="Cerca nell'archivio" />
          <select className="input" value={filtro} onChange={(e) => setFiltro(e.target.value as Filtro)} aria-label="Filtro">
            <option value="tutti">Tutti</option><option value="comparsa">Comparse</option><option value="scheda">Schede</option>
            <option value="completa">Complete</option><option value="vivi">Vivi</option><option value="morti">Morti</option>
          </select>
        </div>
        {lista.length > 0 && <CasellaTutti s={sc} ids={lista.map((x) => x.id)} />}
        <ul className="png-lista scroll-y">
          {lista.map((x) => {
            const m = statoDi(x) && !statoDi(x)!.vivo;
            return (
              <li key={x.id} className="sm-li"><Casella s={sc} id={x.id} nome={x.name} /><button type="button" className={`png-li${x.id === n?.id ? " on" : ""}${m ? " morto" : ""}`} onClick={() => onApri(x.id)}
                title={`${x.name} · Lv ${x.level} · ${parola(x.role)} · ${x.place}`}>
                <Avatar nome={x.name} scheda={x.scheda} size={32} />
                <span className="png-li-t"><b>{x.name}</b><span className="xs muted">{[`Lv ${x.level}`, parola(x.role), rigaPersonalita(x)].filter(Boolean).join(" · ")}</span></span>
                <span className={`chip ${m ? "bad" : senzaCorpo(x) || x.dettaglio === "comparsa" ? "muted" : x.dettaglio === "completa" ? "gold" : "violet"}`}>{m ? "morto" : senzaCorpo(x) ? "altro volto" : x.dettaglio}</span>
              </button></li>
            );
          })}
          {!lista.length && <li className="small muted">Nessun PNG con una scheda.</li>}
        </ul>
        <BarraBlocco s={sc} busy={busy} onApplica={inBlocco} campi={[
          { chiave: "luogo", etichetta: "luogo", testo: { segnaposto: "Alba Chiara, Il Gallo Storto" },
            valori: [...new Set((npcs ?? []).map((x) => x.place).filter(Boolean))].sort().map((p) => ({ valore: p, etichetta: p, corpo: p })) },
          ...(posti.length ? [{ chiave: "possedimento_id", etichetta: "vive a", valori: [{ valore: "nessuno", etichetta: "— nessun possedimento", corpo: null }, ...posti.map((x) => ({ valore: String(x.id), etichetta: x.nome, corpo: x.id }))] }] : []),
        ]} />
      </Win>
      {n && s ? (
        <div className="png-arch-r">
          <Win title={n.name} right={<>{morto && <span className="chip bad">morto</span>} <span className="chip muted">{s.id}</span></>}>
            <div className="row png-azioni">
              {n.dettaglio !== "completa" && !morto && <button type="button" className="btn" disabled={busy}
                onClick={() => fai(() => pngApi.promuovi(n.id), (r) => { sostituisci(r.npc); setUltimi(r.avvisi); })}>
                Promuovi a {n.dettaglio === "comparsa" ? "scheda" : "scheda completa"}</button>}
              <button type="button" className="btn" disabled={busy}
                onClick={() => fai(() => pngApi.riga(n.id), async (r) => {
                  try { await navigator.clipboard.writeText(r.markdown); toast("PNG", ["Riga di zona copiata."]); }
                  catch { toast("PNG", ["Copia non riuscita: selezionala qui sotto."], { bad: true }); setUltimi([r.markdown]); }
                })}>Copia riga di zona</button>
              <RivelaA dato={{ tipo: "npc", id: n.id, nome: n.name }} className="btn" />
            </div>
            {posti.length > 0 && (
              <label className="png-f png-vive"><span className="label" title="Il possedimento dove vive (D496): lo trovi anche nella sua scheda, fra «Ci vivono»">Vive a</span>
                <select className="input" disabled={busy} value={n.possedimento?.id ?? ""} aria-label={`Dove vive ${n.name}`}
                  onChange={(e) => {
                    const v = e.target.value ? Number(e.target.value) : null;
                    void fai(() => pngApi.ritocca(n.id, {}, { possedimento_id: v }), (r) => {
                      sostituisci(r.npc);
                      toast("PNG", [v == null ? `${n.name}: in nessun possedimento.` : `${n.name} vive a ${r.npc.possedimento?.nome ?? "?"}.`, ...r.note], { gold: r.note.length > 0 });
                    });
                  }}>
                  <option value="">— nessun possedimento</option>
                  {posti.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
                </select>
              </label>
            )}
            {posti.length > 0 && (
              <label className="png-f png-vive"><span className="label" title="Dove si trova adesso (D508): in custodia, in arresto, di passaggio… Non cambia dove vive">Si trova a</span>
                <select className="input" disabled={busy} value={n.si_trova?.id ?? ""} aria-label={`Dove si trova ${n.name}`}
                  onChange={(e) => {
                    const v = e.target.value ? Number(e.target.value) : null;
                    void fai(() => pngApi.siTrova(n.id, v), (r) => {
                      sostituisci(r.npc);
                      toast("PNG", [v == null ? `${n.name}: dove vive.` : `${n.name} si trova a ${r.npc.si_trova?.nome ?? "?"}.`, ...r.note], { gold: r.note.length > 0 });
                    });
                  }}>
                  <option value="">— dove vive</option>
                  {posti.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
                </select>
              </label>
            )}
            {n.specie && <p className="xs muted">Era un esemplare: {n.specie.nome}.</p>}
            <AliasPng n={n} busy={busy} onCambio={sostituisci} fai={fai} />
            {personalita(n)}
            <Incontrati npcId={n.id} nome={n.name} />
            <Ricordi key={`r${n.id}`} chi={{ tipo: "npc", id: n.id }} titolo="Che cosa ricorda" />
            <details><summary className="label" title="D595: ciò che ne vede, ne ha visto o gli hanno raccontato">Che luoghi conosce</summary><Luoghi key={`l${n.id}`} chi={{ tipo: "npc", id: n.id }} /></details>
            {ultimi.length > 0 && <ul className="png-avvisi png-ultimi" role="status">{ultimi.map((a) => <li key={a} className="warn-t">{a}</li>)}</ul>}
            {s.dettaglio === "comparsa"
              ? <p className="small muted">Una comparsa è una riga: {parola(n.role)}, Lv {n.level}, {s.tratto}. Promuovila a scheda quando il forestiero ci torna o le chiede qualcosa che conta.</p>
              : <SchedaView s={s} campi={campi} onCampo={(k, v) => setCampi({ ...campi, [k]: v })} onBlurCampo={salvaCampo}
                  onStoria={(sez, k, v) => fai(() => pngApi.ritocca(n.id, { completa: { [sez]: { [k]: v } } }), (r) => sostituisci(r.npc))}
                  combattimento={comb} onCombattimento={() => fai(() => pngApi.combattimento(n.id), setComb)} />}
            {n.dettaglio !== "comparsa" && <p className="xs muted">I campi si salvano da soli quando esci dal campo.</p>}
          </Win>
          {n.dettaglio !== "comparsa" && !senza && (
            <Win title="Abilità del catalogo">
              <AbilitaPng key={n.id} id={n.id} nome={n.name} />
            </Win>
          )}
          {n.dettaglio !== "comparsa" && !senza && <TalentiPng key={n.id} id={n.id} nome={n.name} />}
          {n.dettaglio !== "comparsa" && !senza && (
            <Win title="Maledizioni">
              {/* D362: la stessa vista della tab del PG */}
              <MaledizioniPortatore key={n.id} chi={{ tipo: "npc", id: n.id }} master />
            </Win>
          )}
          {!senza && <CorpoPng n={n} />}
          {n.dettaglio !== "comparsa" && stato && (
            <Win title="Dopo la sessione">
              {morto ? (
                <div className="stack">
                  <p className="small">Morto{stato.morte?.giorno != null ? ` il giorno ${stato.morte.giorno}` : ""}: {stato.morte?.causa}. La scheda resta, il suo posto è vuoto finché qualcuno non lo prende.</p>
                  <div className="row"><button type="button" className="btn" disabled={busy} onClick={() => aggiorna({ annulla_morte: true })}>Annulla: era un errore</button></div>
                </div>
              ) : (
                <div className="stack">
                  <p className="small muted">Affinità <b className="num">{stato.affinita > 0 ? "+" : ""}{stato.affinita}</b>{cat.fasce_affinita.length > 0 && ` (${affinitaLabel(stato.affinita, cat.fasce_affinita)})`}. Al massimo +1 per giorno; le perdite valgono doppio.</p>
                  <div className="row">
                    <label className="png-f png-giorno"><span className="label">Giorno di gioco</span>
                      <input className="input num" type="number" min={0} max={100000} value={giorno} onChange={(e) => setGiorno(Math.max(0, Math.min(100000, Number(e.target.value) || 0)))} /></label>
                    <button type="button" className="btn" disabled={busy} onClick={() => aggiorna({ giorno, affinita: -1 })}>Affinità −1</button>
                    <button type="button" className="btn" disabled={busy} onClick={() => aggiorna({ giorno, affinita: 1 })}>Affinità +1</button>
                  </div>
                  <div className="row">
                    <input className="input png-mem" maxLength={300} value={memoria} placeholder="Che cosa ricorda del forestiero…" onChange={(e) => setMemoria(e.target.value)}
                      onKeyDown={(e) => { if (e.key === "Enter" && memoria.trim()) { e.preventDefault(); void aggiorna({ giorno, memoria: [memoria.trim()] }); setMemoria(""); } }} />
                    <button type="button" className="btn" disabled={busy || !memoria.trim()} onClick={() => { void aggiorna({ giorno, memoria: [memoria.trim()] }); setMemoria(""); }}>Ricorda</button>
                  </div>
                  {causa == null
                    ? <div className="row"><button type="button" className="btn danger" disabled={busy} onClick={() => setCausa("")}>È morto…</button></div>
                    : <div className="row png-morte">
                        <input className="input png-mem" autoFocus maxLength={300} value={causa} placeholder="Come è morto? (es. lupi sulla strada delle Rovine)" onChange={(e) => setCausa(e.target.value)} />
                        <button type="button" className="btn danger" disabled={busy || !causa.trim()} onClick={() => { void aggiorna({ giorno, morto: causa.trim() }); setCausa(null); }}>Conferma la morte</button>
                        <button type="button" className="btn" onClick={() => setCausa(null)}>Lascia stare</button>
                      </div>}
                </div>
              )}
            </Win>
          )}
          <Win title="Ritratto e immagini">
            <RitrattoPanel r={s.ritratto ?? { descrizione: "", immagini: [] }} nome={n.name} busy={busy}
              onChange={(r) => fai(() => pngApi.ritocca(n.id, { ritratto: r }), (x) => sostituisci(x.npc))} />
          </Win>
        </div>
      ) : n ? (
        <div className="png-arch-r">
          <Win title={n.name}>
            <div className="row png-azioni"><RivelaA dato={{ tipo: "npc", id: n.id, nome: n.name }} className="btn" /></div>
            <DatiBrevi n={n} posti={posti} busy={busy} fai={fai} onCambio={sostituisci} />
            <AliasPng n={n} busy={busy} onCambio={sostituisci} fai={fai} />
            {personalita(n)}
            <Incontrati npcId={n.id} nome={n.name} />
            <Ricordi key={`r${n.id}`} chi={{ tipo: "npc", id: n.id }} titolo="Che cosa ricorda" />
            <details><summary className="label" title="D595: ciò che ne vede, ne ha visto o gli hanno raccontato">Che luoghi conosce</summary><Luoghi key={`l${n.id}`} chi={{ tipo: "npc", id: n.id }} /></details>
          </Win>
          {!senza && <CorpoPng n={n} />}
        </div>
      ) : null}
    </div>
  );
}

function CorpoPng({ n }: { n: Npc }) {
  return (
    <>
      <Win title="Status">
        <StatusPortatore key={n.id} chi={{ tipo: "npc", id: n.id, nome: n.name }} />
      </Win>
      <Win title="Oggetti">
        <OggettiPortatore key={n.id} chi={{ tipo: "npc", id: n.id, nome: n.name }} />
      </Win>
    </>
  );
}

/* ================= Preset ================= */
function Preset({ cat }: { cat: CatalogoPng }) {
  // D515 (P-6): i preset sono voci del catalogo e si scrivono in Catalogo › Preset; qui solo il collegamento
  const voce = (id: number | null) => `/master/catalogo/preset${id != null ? `?voce=${id}` : ""}`;
  return (
    <div className="png-preset">
      <Win title="Preset" right={<Link className="btn primary" to={voce(null)}>Apri Catalogo › Preset</Link>}>
        <p className="small muted">I preset sono voci del catalogo: si scrivono in <b>Catalogo › Preset</b> (fasce, scale, nomi, spunti, pezzi per id, ambito, FONTE e PROPOSTA). Le varianti di razza di un ruolo sono nella sua scheda. Modello dei numeri: <b>{cat.modello_numeri}</b>.</p>
        <ul className="png-ruoli">
          {cat.ruoli.map((r) => (
            <li key={r.chiave}><Link className="png-li" to={voce(r.id)} title={`Apre «${r.nome}» nell'editor dei preset`}>
              <span className="png-li-t"><b>{r.nome}</b><span className="xs muted">{r.descrizione}{r.eredita_id != null ? ` · eredita da ${cat.ruoli.find((x) => x.id === r.eredita_id)?.nome ?? "un altro preset"}` : ""}</span></span>
            </Link></li>
          ))}
        </ul>
      </Win>
    </div>
  );
}

/* ================= Controlla ================= */
function Controlla() {
  const [r, setR] = useState<Controllo | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [vedi, setVedi] = useState<"avviso" | "proposta" | "null">("avviso");
  useEffect(() => { pngApi.controlla().then(setR).catch((e) => setErr(errorText(e))); }, []);
  if (err) return <p className="hint bad">{err}</p>;
  if (!r) return <Loading text="Controllo preset e schede…" />;
  const conta = (g: string) => r.avvisi.filter((a) => (a.genere ?? "avviso") === g).length;
  return (
    <div className="png-ctrl">
      <Win title="Prove sui PNG già scritti" right={<span className={`chip ${r.prove_ok ? "good" : "bad"}`}>{r.prove_ok ? "tutte ok" : "da correggere"}</span>}>
        <ul className="png-prove">
          {r.prove.map((p) => (
            <li key={p.nome} title={[...p.dettagli, ...p.note].join("\n")}>
              <span className={`chip ${p.ok ? "good" : "bad"}`}>{p.ok ? "ok" : "no"}</span>
              <span className="png-li-t"><b>{p.nome}</b><span className="xs muted">{p.prova} · esito {p.esito}{p.dettagli.length ? ` · ${p.dettagli[0]}` : ""}</span></span>
            </li>
          ))}
        </ul>
      </Win>
      <Win title="Errori" right={<span className={`chip ${r.errori.length ? "bad" : "good"}`}>{r.errori.length}</span>}>
        {r.errori.length ? <ul className="png-note scroll-y">{r.errori.map((e, i) => <li key={i}><span className="mono xs muted">{e.dove}</span> {e.testo}</li>)}</ul>
          : <p className="hint good">Nessun errore nei preset e nelle schede.</p>}
      </Win>
      <Win title="Avvisi">
        <div className="seg" role="group" aria-label="Tipo di avviso">
          <button type="button" aria-pressed={vedi === "avviso"} onClick={() => setVedi("avviso")}>Avvisi {conta("avviso")}</button>
          <button type="button" aria-pressed={vedi === "proposta"} onClick={() => setVedi("proposta")}>Proposte {conta("proposta")}</button>
          <button type="button" aria-pressed={vedi === "null"} onClick={() => setVedi("null")}>I documenti tacciono {conta("null")}</button>
        </div>
        <ul className="png-note scroll-y">
          {r.avvisi.filter((a) => (a.genere ?? "avviso") === vedi).map((a, i) => <li key={i}><span className="mono xs muted">{a.dove}</span> {a.testo}</li>)}
          {!conta(vedi) && <li className="small muted">Niente.</li>}
        </ul>
      </Win>
    </div>
  );
}
