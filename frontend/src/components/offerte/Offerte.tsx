/*
 * L'offerta come pezzo (D500; tavolo simulato del 7 dicembre: il pane di Marta, le corone a Elena e il lavoro di
 * Piero passavano a voce). Chi offre scrive ciò che dà e ciò che chiede in cambio; il destinatario accetta e tutto
 * passa insieme, tutto o niente. Per un PNG decide il Master.
 *
 * - Giocatore (`pg`): offre a nome del suo PG gli oggetti che ha, chiede valute; vede le offerte fatte e ricevute.
 * - Master: offre a nome di un PNG o di un PG, dal catalogo e con una missione; decide per i PNG.
 * - D554: il Master può offrire a un PG anche voci del catalogo che non sono oggetti (una razza, un titolo…), e il
 *   destinatario può rimandare: l'offerta resta aperta.
 * - D691, D724: chi sa una ricetta, o che cosa porta un materiale, lo insegna con un'offerta, a un PG o a un PNG; chi lo dà lo sa ancora.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi } from "../../api/lavoro";
import { missioniApi } from "../../api/missioni";
import { offerteApi, type DestinatariOfferta, type AccettaCorpo, type EsitoOfferta, type Lato, type Offerta, type Parte, type VoceOfferta } from "../../api/offerte";
import { aggiungiDono, doniTesto, opzioniDoni, saperiDaDare, togliDono, type DonoScelto, type VoceDono } from "../../lib/offerteDoni";
import { conQualita, copieScelte, testoAlPosto, type SceltaOpere } from "../../lib/alPosto";
import { SceltaRicerca } from "../SceltaRicerca";
import { AlPosto } from "./AlPosto";
import { oggettiApi } from "../../api/oggetti";
import type { Character } from "../../api/types";
import { usePolling } from "../../lib/usePolling";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import "../../styles/offerte.css";

type Scelta = { id: number; nome: string; max?: number };
const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");
const daChiave = (k: string): Parte | null => {
  const [t, i] = k.split(":");
  return (t === "pg" || t === "npc") && Number(i) ? { tipo: t, id: Number(i) } : null;
};

/** «2 × Corona» … con il valore in corone, se l'oggetto lo dice */
function vociTesto(vv: VoceOfferta[]): string {
  return vv.map((v) => [`${v.quantita} × ${conQualita(v)}${v.dal_catalogo ? " (dal catalogo)" : ""}`, testoAlPosto(v.date_al_posto)].filter(Boolean).join(" → ")).join(", ");
}
function valoreDi(vv: VoceOfferta[]): number | null {
  if (!vv.length || vv.some((v) => v.valore == null)) return null;
  return vv.reduce((s, v) => s + (v.valore ?? 0) * v.quantita, 0);
}

function RigaOfferta({ o, onDecidi }: { o: Offerta; onDecidi: (o: Offerta, e: EsitoOfferta, altro?: AccettaCorpo) => void }) {
  const [scelte, setScelte] = useState<Record<number, SceltaOpere>>({});  // D683: le opere date al posto di ciò che è chiesto
  const dai = o.voci.filter((v) => v.lato === "dai"), chiedi = o.voci.filter((v) => v.lato === "chiedi");
  const vd = valoreDi(dai), vc = valoreDi(chiedi);
  return (
    <div className={`off-riga is-${o.stato}`}>
      <div className="off-chi small"><b>{o.da.nome}</b> → <b>{o.a.nome}</b>
        {o.stato !== "aperta" && <span className={`chip ${o.stato === "accettata" ? "good" : "muted"}`}>{o.stato}</span>}
        {o.al_prezzo && <span className="chip gold" title="Le monete le calcola il prezzo: il suo perché si legge in Economia → Scambio (D619)">al prezzo</span>}
        {o.stato === "aperta" && o.rimandata_at && <span className="chip muted" title="Il destinatario ci sta pensando: l'offerta resta aperta">rimandata</span>}</div>
      {dai.length > 0 && <div className="small">Dà: {vociTesto(dai)}{vd != null && <span className="xs muted"> · vale {nf(vd)}</span>}</div>}
      {o.doni.length > 0 && <div className="small">Dà anche: {doniTesto(o.doni)}</div>}
      {o.missione && <div className="small">Missione: <b>{o.missione.titolo}</b></div>}
      {chiedi.length > 0 && <div className="small">Chiede: {vociTesto(chiedi)}{vc != null && <span className="xs muted"> · vale {nf(vc)}</span>}</div>}
      {/* al prezzo si sceglie in Economia, dove si legge quanto costa */}
      {o.puoi.decidere && !o.al_prezzo && chiedi.map((v) => v.id != null && (
        <AlPosto key={v.id} nome={v.nome ?? ""} servono={v.quantita} comuni={v.comuni} opere={v.opere ?? []} scelta={scelte[v.id] ?? {}}
          onScelta={(s) => setScelte((x) => ({ ...x, [v.id as number]: s }))} />))}
      {o.nota && <div className="xs muted">«{o.nota}»</div>}
      {(o.puoi.decidere || o.puoi.ritirare) && (
        <div className="row off-azioni">
          {o.puoi.decidere && <>
            <button type="button" className="btn primary tv-mini" onClick={() => onDecidi(o, "accetta", { copie: copieScelte(chiedi, scelte) })}>Accetta</button>
            <button type="button" className="btn ghost tv-mini" onClick={() => onDecidi(o, "rifiuta")}>Rifiuta</button>
            <button type="button" className="btn ghost tv-mini" title="Ci pensi: l'offerta resta aperta" onClick={() => onDecidi(o, "rimanda")}>Rimanda</button></>}
          {o.puoi.ritirare && <button type="button" className="btn ghost tv-mini" onClick={() => onDecidi(o, "ritira")}>Ritira</button>}
        </div>)}
    </div>
  );
}

function Righe({ titolo, lato, righe, scelte, setRighe, catalogo }: {
  titolo: string; lato: Lato; righe: VoceOfferta[]; scelte: Scelta[]; setRighe: (r: VoceOfferta[]) => void; catalogo?: boolean;
}) {
  const libere = scelte.filter((s) => !righe.some((r) => r.oggetto_id === s.id));
  return (
    <div className="off-lato">
      <span className="label">{titolo}</span>
      {righe.map((r, i) => {
        const s = scelte.find((x) => x.id === r.oggetto_id);
        return (
          <div key={r.oggetto_id} className="off-voce">
            <span className="small off-voce-n">{s?.nome ?? r.nome}</span>
            <input className="input" type="number" min={1} max={s?.max} aria-label={`Quantità di ${s?.nome ?? ""}`} value={r.quantita}
              onChange={(e) => setRighe(righe.map((x, j) => (j === i ? { ...x, quantita: Math.max(1, Math.min(s?.max ?? 99999, Math.trunc(Number(e.target.value) || 1))) } : x)))} />
            {s?.max != null && <span className="xs muted">su {s.max}</span>}
            {catalogo && <label className="xs row"><input type="checkbox" checked={!!r.dal_catalogo}
              onChange={(e) => setRighe(righe.map((x, j) => (j === i ? { ...x, dal_catalogo: e.target.checked } : x)))} /> dal catalogo</label>}
            <button type="button" className="btn ghost icon" aria-label={`Togli ${s?.nome ?? ""}`} onClick={() => setRighe(righe.filter((_, j) => j !== i))}>✕</button>
          </div>
        );
      })}
      {libere.length > 0 && (
        <select className="input" value="" aria-label={`Aggiungi a «${titolo}»`}
          onChange={(e) => { const id = Number(e.target.value); if (id) setRighe([...righe, { lato, oggetto_id: id, quantita: 1, dal_catalogo: !!catalogo }]); }}>
          <option value="">+ aggiungi…</option>
          {libere.map((s) => <option key={s.id} value={s.id}>{s.nome}{s.max != null ? ` (${s.max})` : ""}</option>)}
        </select>)}
    </div>
  );
}

export function Offerte({ pg, master, onCambio }: { pg?: Character; master?: boolean; onCambio?: () => void }) {
  const toast = useToast();
  const [elenco, setElenco] = useState<Offerta[] | null>(null);
  const [dest, setDest] = useState<DestinatariOfferta | null>(null);
  const [catalogo, setCatalogo] = useState<Scelta[]>([]);
  const [missioni, setMissioni] = useState<Scelta[]>([]);
  const [vociDono, setVociDono] = useState<VoceDono[]>([]);  // D554: le voci del catalogo che si danno e non sono oggetti
  const [doni, setDoni] = useState<DonoScelto[]>([]);
  const [sa, setSa] = useState<VoceDono[]>([]);  // D691, D724: le ricette e i materiali che chi offre può insegnare
  const [ricette, setRicette] = useState<DonoScelto[]>([]);
  const [aperta, setAperta] = useState(false);
  const [da, setDa] = useState("");
  const [a, setA] = useState("");
  const [dai, setDai] = useState<VoceOfferta[]>([]);
  const [chiedi, setChiedi] = useState<VoceOfferta[]>([]);
  const [missione, setMissione] = useState("");
  const [nota, setNota] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [tutte, setTutte] = useState(false);

  const leggi = useCallback(async () => {
    try { setElenco(await offerteApi.elenco(pg?.id)); } catch (e) { setErr(errorText(e)); }
  }, [pg?.id]);
  usePolling(leggi, 10000, [leggi]);

  async function apri() {
    setAperta((x) => !x);
    if (dest) return;
    try {
      setDest(await offerteApi.destinatari(master ? null : pg?.id));
      if (master) {
        const [s, m, v] = await Promise.all([oggettiApi.sezione(), missioniApi.elenco(), missioniApi.voci()]);
        setCatalogo(s.oggetti.filter((o) => o.stato !== "archiviata").map((o) => ({ id: o.id, nome: o.nome })));
        setMissioni(m.missioni.map((x) => ({ id: x.id, nome: x.titolo })));
        setVociDono(v.voci);
      }
    } catch (e) { setErr(errorText(e)); }
  }

  // ciò che il giocatore può dare: le sue copie, per definizione, con la quantità che ha
  const mie = useMemo<Scelta[]>(() => {
    const m = new Map<number, Scelta>();
    for (const o of pg?.oggetti ?? []) {
      const s = m.get(o.oggetto_id);
      m.set(o.oggetto_id, { id: o.oggetto_id, nome: conQualita({ nome: o.nome, qualita: o.opera?.qualita?.nome }), max: (s?.max ?? 0) + o.quantita });
    }
    return [...m.values()].sort((x, y) => x.nome.localeCompare(y.nome));
  }, [pg?.oggetti]);
  const daParte: Parte | null = master ? daChiave(da) : pg ? { tipo: "pg", id: pg.id } : null;
  const aParte = daChiave(a);
  const daTipo = daParte?.tipo, daId = daParte?.id;
  useEffect(() => {
    setSa([]); setRicette([]);
    if (!aperta || !daTipo || daId == null) return;
    let vivo = true;
    lavoroApi.saFare({ tipo: daTipo, id: daId }).then((s) => { if (vivo) setSa(saperiDaDare(s)); }).catch(() => undefined);  // senza, si offre il resto
    return () => { vivo = false; };
  }, [aperta, daTipo, daId]);
  const sceltaDai = master ? catalogo : mie;
  const sceltaChiedi = master ? catalogo : (dest?.valute ?? []).map((v) => ({ id: v.id, nome: v.nome }));

  async function invia(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    if (!daParte || !aParte) { setErr("Scegli chi offre e a chi."); return; }
    if (!dai.length && !chiedi.length && !doni.length && !ricette.length && !missione) { setErr("Scrivi che cosa dai, che cosa chiedi o quale missione offri."); return; }
    const dati = [...(aParte.tipo === "pg" ? doni : []), ...ricette];
    try {
      const o = await offerteApi.crea({ da: daParte, a: aParte, nota: nota.trim(),
        voci: [...dai, ...chiedi].map((v) => ({ lato: v.lato, oggetto_id: v.oggetto_id, quantita: v.quantita,
          dal_catalogo: v.lato === "dai" && daParte.tipo === "npc" && !!v.dal_catalogo })),
        ...(dati.length ? { doni: dati.map((d) => ({ voce_id: d.voce_id, ...(d.sapere ? { sapere: true } : {}) })) } : {}),
        ...(missione ? { missione_id: Number(missione) } : {}) });
      toast("OFFERTA", [`${o.da.nome} → ${o.a.nome}: inviata.`, o.a.tipo === "npc" ? "Per un PNG decide il Master." : "La vede sulla sua plancia."], { gold: true });
      setDai([]); setChiedi([]); setDoni([]); setRicette([]); setMissione(""); setNota(""); setAperta(false);
      leggi();
    } catch (er) { setErr(errorText(er)); }
  }

  async function decidi(o: Offerta, esito: EsitoOfferta, altro?: AccettaCorpo) {
    setErr(null);
    try {
      const r = await offerteApi.decidi(o.id, esito, altro);
      toast("OFFERTA", [esito === "rimanda" ? `${o.da.nome} → ${o.a.nome}: rimandata.` : `${o.da.nome} → ${o.a.nome}: ${r.stato}.`, ...r.note.slice(0, 4)], { gold: esito === "accetta" });
      leggi();
      if (esito === "accetta") onCambio?.();
    } catch (er) { setErr(errorText(er)); }
  }

  const aperte = (elenco ?? []).filter((o) => o.stato === "aperta");
  const chiuse = (elenco ?? []).filter((o) => o.stato !== "aperta");
  const parti = (dest ? [...dest.pg.map((x) => ({ k: `pg:${x.id}`, n: x.nome, g: "Personaggi" })),
    ...dest.npc.map((x) => ({ k: `npc:${x.id}`, n: x.nome, g: "PNG" }))] : []);
  const opzioni = (escludi: string) => (["Personaggi", "PNG"] as const).map((g) => (
    <optgroup key={g} label={g}>{parti.filter((p) => p.g === g && p.k !== escludi).map((p) => <option key={p.k} value={p.k}>{p.n}</option>)}</optgroup>));

  return (
    <div className="off-root">
      <div className="row">
        <button type="button" className="btn tv-mini" aria-expanded={aperta} onClick={apri}>{aperta ? "Chiudi" : "Nuova offerta"}</button>
        {aperte.length > 0 && <span className="chip warn">{aperte.length} apert{aperte.length === 1 ? "a" : "e"}</span>}
      </div>
      {aperta && (
        <form className="stack off-form" onSubmit={invia}>
          <div className="off-parti">
            {master && <div className="field"><label className="label" htmlFor="off-da">Chi offre</label>
              <select className="input" id="off-da" value={da} onChange={(e) => { setDa(e.target.value); setDai([]); }}>
                <option value="">scegli…</option>{opzioni(a)}</select></div>}
            <div className="field"><label className="label" htmlFor="off-a">A chi</label>
              <select className="input" id="off-a" value={a} onChange={(e) => setA(e.target.value)}>
                <option value="">scegli…</option>{opzioni(master ? da : pg ? `pg:${pg.id}` : "")}</select></div>
          </div>
          <Righe titolo="Dà" lato="dai" righe={dai} scelte={sceltaDai} setRighe={setDai} catalogo={master && daParte?.tipo === "npc"} />
          <Righe titolo={master ? "Chiede in cambio" : "Chiede in cambio (valute)"} lato="chiedi" righe={chiedi} scelte={sceltaChiedi} setRighe={setChiedi} />
          {sa.length > 0 && (
            <div className="off-lato">
              <span className="label" title="Accettando, lo impara chi lo riceve; chi lo dà lo sa ancora. Di un materiale passa ciò che chi offre ne legge">Insegna ciò che sa</span>
              {ricette.map((d) => (
                <div key={d.voce_id} className="off-voce">
                  <span className="small off-voce-n">{d.nome} <span className="muted">· {d.tipo_nome.toLowerCase()}</span></span>
                  <button type="button" className="btn ghost icon" aria-label={`Togli ${d.nome}`} onClick={() => setRicette(togliDono(ricette, d.voce_id))}>✕</button>
                </div>))}
              {ricette.length < sa.length && <SceltaRicerca opzioni={opzioniDoni(sa, ricette)} value="" label="Aggiungi ciò che insegna" placeholder="Una ricetta o un materiale…"
                onChange={(v) => setRicette(aggiungiDono(ricette, sa, v))} />}
            </div>)}
          {master && aParte?.tipo === "pg" && (
            <div className="off-lato">
              <span className="label" title="Una razza, un titolo, un talento, uno status…: accettando, il PG la riceve">Dà anche, dal catalogo</span>
              {doni.map((d) => (
                <div key={d.voce_id} className="off-voce">
                  <span className="small off-voce-n">{d.nome} <span className="xs muted">{d.tipo_nome}</span></span>
                  <button type="button" className="btn ghost icon" aria-label={`Togli ${d.nome}`} onClick={() => setDoni(togliDono(doni, d.voce_id))}>✕</button>
                </div>))}
              <SceltaRicerca opzioni={opzioniDoni(vociDono, doni)} value="" label="Aggiungi una voce del catalogo" placeholder="Cerca una razza, un titolo…"
                onChange={(v) => setDoni(aggiungiDono(doni, vociDono, v))} />
            </div>)}
          {master && aParte?.tipo === "pg" && (
            <div className="field"><label className="label" htmlFor="off-m">Missione da prendere (facoltativa)</label>
              <select className="input" id="off-m" value={missione} onChange={(e) => setMissione(e.target.value)}>
                <option value="">nessuna</option>{missioni.map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}</select></div>)}
          <div className="field"><label className="label" htmlFor="off-nota">Nota (facoltativa)</label>
            <input className="input" id="off-nota" maxLength={300} value={nota} placeholder="es. Pane caldo, appena sfornato" onChange={(e) => setNota(e.target.value)} /></div>
          <div className="row"><button type="submit" className="btn primary tv-mini">Invia l'offerta</button>
            <span className="xs muted">Accettando, tutto passa insieme; se manca qualcosa non passa niente.</span></div>
        </form>)}
      <InlineError message={err} />
      {elenco != null && !elenco.length && <p className="small muted">Nessuna offerta.</p>}
      {aperte.map((o) => <RigaOfferta key={o.id} o={o} onDecidi={decidi} />)}
      {chiuse.length > 0 && (
        <button type="button" className="tv-link xs" onClick={() => setTutte((x) => !x)}>{tutte ? "Nascondi le chiuse" : `Le chiuse (${chiuse.length})`}</button>)}
      {tutte && chiuse.slice(0, 20).map((o) => <RigaOfferta key={o.id} o={o} onDecidi={decidi} />)}
    </div>
  );
}
