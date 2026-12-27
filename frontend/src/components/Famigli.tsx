/* Scheda · tab «Pet» (D344–D350, revisione 0074): gli esemplari legati al PG dallo status «Legame permanente».
   Righe compatte: nome, specie, livello, le statistiche al livello; tutto il resto (descrizione, crescita, risorse,
   abilità della specie e sue) nel tooltip. In cima il controllo (D350): quanti pet ha su quanti ne può legare.
   Il giocatore legge e cambia solo il nome dei suoi pet (D366). Il Master lega un esemplare nuovo di una specie del bestiario (oltre il controllo solo
   scegliendo «oltre il limite»), apre un pet per correggerlo (D347: nome, livello, esperienza), dargli esperienza,
   dargli o togliergli abilità sue (D346) e scioglie il legame. Statistiche, crescita e abilità della specie si
   scrivono nel bestiario. Le maledizioni del pet (D362) sono la stessa vista della tab «Maledizioni»; i suoi status
   e i suoi oggetti le viste dei PNG (components/StatusAddosso.tsx, components/oggetti/GestioneOggetti.tsx).
   Le stalle (D376): il giocatore (e il Master) affida un pet a una stalla con posto e lo reclama se il controllo ha
   posto (il Master anche oltre); l'affidato resta legato ma non conta nel controllo e non entra in campo.
   Il legame (D377): una risorsa 0–100 che nemmeno il padrone vede; il Master la legge e la corregge, il giocatore la
   vede solo se la visione glielo dà. Sopra la soglia il pet non conta nel controllo. */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { abilitaApi, type AbilitaDef } from "../api/abilita";
import { catalogoApi, type CreaturaDef } from "../api/catalogo";
import { errorText } from "../api/client";
import { famigliApi, type EsemplareFonti, type Stalla } from "../api/famigli";
import type { Character, Esemplare } from "../api/types";
import { abilitaDa, nomePet, posti, rigaStatistiche, testoControllo, tipEsemplare } from "../lib/famigli";
import { MaledizioniPortatore } from "./Maledizioni";
import { OggettiPortatore } from "./oggetti/GestioneOggetti";
import { SceltaRicerca } from "./SceltaRicerca";
import { StatusPortatore } from "./StatusAddosso";
import { InlineError } from "./Status";
import { DevozioniEsemplare } from "./Devozioni";
import { TalentiPortatore } from "./TalentiPersonaggio";
import { TitoliClassiEsemplare } from "./TitoliClassiPng";
import { useToast } from "./Toast";
import { conferma } from "../lib/conferma";

interface Props { c: Character; master: boolean; onReload: () => void }

export function FamigliPersonaggio({ c, master, onReload }: Props) {
  const f = c.famigli ?? { controllo: 1, legati: 0, esemplari: [] };
  const [specie, setSpecie] = useState<CreaturaDef[] | null>(null);
  const [lega, setLega] = useState<{ specie: number | null; nome: string; livello: string; oltre: boolean } | null>(null);
  const [aperto, setAperto] = useState<number | null>(null);
  const [rinomina, setRinomina] = useState<{ id: number; nome: string } | null>(null);
  const [affida, setAffida] = useState<{ id: number; stalla: number | null; stalle: Stalla[] | null } | null>(null);
  const [mosse, setMosse] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function fai(op: () => Promise<unknown>) {
    setBusy(true); setError(null);
    try { await op(); onReload(); return true; } catch (e) { setError(errorText(e)); return false; } finally { setBusy(false); }
  }

  async function apriLega() {
    setError(null);
    setLega({ specie: null, nome: "", livello: "", oltre: false });
    if (specie) return;
    try {
      const r = await catalogoApi.creature();
      const vive = r.creature.filter((s) => !s.archiviata);
      setSpecie(vive);
    } catch (e) { setError(errorText(e)); }
  }

  async function confermaLega() {
    if (!lega || lega.specie == null) return;
    const liv = lega.livello.trim() === "" ? null : Number(lega.livello);
    if (await fai(() => famigliApi.lega(c.id, { specie_id: lega.specie as number, nome: lega.nome.trim() || null, livello: liv, oltre_il_limite: lega.oltre }))) setLega(null);
  }

  async function apriAffida(e: Esemplare) {
    if (affida?.id === e.id) { setAffida(null); return; }
    setError(null);
    setAffida({ id: e.id, stalla: null, stalle: null });
    try {
      const r = await famigliApi.stalle();
      const libere = r.stalle.filter((s) => s.liberi > 0 && s.id !== e.stalla?.id);
      setAffida((a) => a && a.id === e.id ? { ...a, stalle: libere, stalla: libere[0]?.id ?? null } : a);
    } catch (x) { setError(errorText(x)); setAffida(null); }
  }

  async function reclama(e: Esemplare) {
    const oltre = master && pieno;
    if (oltre && !await conferma(`${c.name} ha già tutti i pet che il controllo permette: reclamare ${e.nome} oltre il limite?`)) return;
    void fai(() => famigliApi.reclama(c.id, e.id, oltre));
  }

  const pieno = posti(f) === 0;
  const inAffida = affida ? f.esemplari.find((e) => e.id === affida.id) ?? null : null;
  const inMosse = f.esemplari.find((e) => e.id === mosse) ?? null;
  const sel = f.esemplari.find((e) => e.id === aperto) ?? null;
  return (
    <div className="stack" style={{ gap: 6 }}>
      <div className="row">
        <span className={`chip ${f.legati > f.controllo ? "warn" : "gold"} num`}
          title="Controllo: quanti pet il personaggio può avere legati. È una derivata della scheda (dall'Autorità), poi i modificatori (abilità, titoli, status…).">
          Controllo {testoControllo(f)}
        </span>
        {f.in_campo != null && <span className="chip num" title="Quanti pet può avere in campo insieme in uno scontro: 1, poi le abilità che lo alzano. Li chiama il giocatore, nel turno del personaggio, con l'azione bonus.">
          In campo {f.in_campo}</span>}
        {!!f.affidati && <span className="chip num" title="Pet affidati a una stalla: restano legati, ma non contano nel controllo e non entrano in campo">
          Nelle stalle {f.affidati}</span>}
        <span className="spacer" />
        {master && !lega && <button type="button" className="btn ghost tv-mini" onClick={apriLega}>+ Lega pet</button>}
      </div>
      {f.esemplari.length ? (
        <ul className="lu-list pg-list pg-st-list scroll-y" aria-label="Pet">{f.esemplari.map((e) => (
          <li key={e.id} title={tipEsemplare(e)}>
            <span className="chip gold">{e.nome}</span>
            <span className="chip num">Lv {e.livello}</span>
            {!e.viva && <span className="chip bad" title="È morto e resta legato: lo riporta in vita il Master (in scontro, un effetto di resurrezione)">morto</span>}
            <span className="small pg-list-txt">{[e.nome !== e.specie.nome ? e.specie.nome : "", rigaStatistiche(e) || e.descrizione].filter(Boolean).join(" · ")}</span>
            {e.abilita.length > 0 && <span className="chip good">{e.abilita.length} abilità</span>}
            {e.specie.cavalcabile && <span className="chip muted">cavalcabile</span>}
            {e.maledizioni.length > 0 && <span className="chip bad" title={e.maledizioni.map((m) => m.nome).join("\n")}>{e.maledizioni.length} maledizion{e.maledizioni.length === 1 ? "e" : "i"}</span>}
            {e.legame && <span className={`chip num ${e.legame.conta === false ? "good" : "muted"}`}
              title={e.legame.soglia != null
                ? `Legame con il padrone (solo il Master lo vede, salvo visione). Sopra ${e.legame.soglia} non conta nel controllo${e.legame.conta === false ? ": ora non conta." : "."}`
                : "Legame con il padrone: lo vedi grazie alla visione"}>Legame {e.legame.valore}</span>}
            {e.stalla && <span className="chip muted" title="Affidato a una stalla: non conta nel controllo e non entra in campo">stalla: {e.stalla.nome}</span>}
            <span className="pg-st-azioni">
            {e.stalla && <button type="button" className="btn ghost tv-mini" disabled={busy || (!master && pieno)}
              title={!master && pieno ? "Il controllo è pieno: affida un altro pet prima di reclamare questo" : "Torna con il personaggio"}
              onClick={() => reclama(e)}>Reclama</button>}
            {e.mosse.length > 0 && <button type="button" className="btn ghost tv-mini" disabled={busy} aria-pressed={mosse === e.id}
              title="Che cosa preferisce usare quando va a caccia in una routine" onClick={() => setMosse(mosse === e.id ? null : e.id)}>Mosse</button>}
            <button type="button" className="btn ghost tv-mini" disabled={busy} aria-pressed={affida?.id === e.id}
              title={e.stalla ? "Spostalo in un'altra stalla" : "Affidalo a una stalla con un posto libero"}
              onClick={() => apriAffida(e)}>{e.stalla ? "Sposta" : "Affida"}</button>
            {!master && <button type="button" className="btn icon ghost" aria-label={`Rinomina ${e.nome}`} title="Cambia il nome del tuo pet"
              onClick={() => setRinomina(rinomina?.id === e.id ? null : { id: e.id, nome: e.nome_proprio ?? "" })}>✎</button>}
            {master && <button type="button" className="btn icon ghost" aria-label={`Apri ${e.nome}`} title="Correggi, dai esperienza o abilità"
              onClick={() => setAperto(aperto === e.id ? null : e.id)}>✎</button>}
            {master && <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Sciogli ${e.nome}`}
              title="Scioglie il legame: l'esemplare resta nel mondo, ma non è più del personaggio"
              onClick={async () => await conferma(`Sciogliere il legame con ${e.nome}?`) && fai(() => famigliApi.sciogli(c.id, e.id))}>✕</button>}
            </span>
          </li>
        ))}</ul>
      ) : <div className="sc-empty muted small">Nessun pet.</div>}
      {error && <InlineError message={error} />}
      {inMosse && <MossePet key={inMosse.id} e={inMosse} busy={busy} chiudi={() => setMosse(null)}
        salva={(righe) => fai(() => famigliApi.mosse(c.id, inMosse.id, righe)).then((ok) => { if (ok) setMosse(null); })} />}
      {affida && inAffida && (
        <div className="lu-form pg-st-form anim-in" aria-label={`Affida ${inAffida.nome}`}>
          {affida.stalle == null ? <p className="small muted">Caricamento delle stalle…</p> : !affida.stalle.length
            ? <p className="small muted">Nessuna stalla con posti liberi: una stalla è un possedimento con la misura «Posti per pet».</p> : (
              <div className="field pg-st-chi"><label className="label" htmlFor="fam-stalla">Stalla per {inAffida.nome}</label>
                <select className="input" id="fam-stalla" value={affida.stalla ?? ""} onChange={(x) => setAffida({ ...affida, stalla: Number(x.target.value) })}>
                  {affida.stalle.map((s) => <option key={s.id} value={s.id}>{s.nome} ({s.liberi} liber{s.liberi === 1 ? "o" : "i"} su {s.posti})</option>)}
                </select></div>
            )}
          <div className="row">
            <button type="button" className="btn primary" disabled={busy || affida.stalla == null}
              onClick={() => affida.stalla != null && fai(() => famigliApi.affida(c.id, affida.id, affida.stalla as number)).then((ok) => ok && setAffida(null))}>Affida</button>
            <button type="button" className="btn ghost" onClick={() => setAffida(null)}>Annulla</button>
          </div>
        </div>
      )}
      {!master && rinomina && (
        <div className="lu-form pg-st-form anim-in">
          <div className="field pg-st-chi"><label className="label" htmlFor="fam-rin">Nome del pet</label>
            <input className="input" id="fam-rin" maxLength={80} autoFocus placeholder="quello della specie" value={rinomina.nome}
              onChange={(x) => setRinomina({ ...rinomina, nome: x.target.value })}
              onKeyDown={(x) => { if (x.key === "Enter") { x.preventDefault(); void fai(() => famigliApi.rettifica(c.id, rinomina.id, { nome: nomePet(rinomina.nome) })).then((ok) => ok && setRinomina(null)); } }} /></div>
          <div className="row">
            <button type="button" className="btn primary" disabled={busy}
              onClick={() => fai(() => famigliApi.rettifica(c.id, rinomina.id, { nome: nomePet(rinomina.nome) })).then((ok) => ok && setRinomina(null))}>Rinomina</button>
            <button type="button" className="btn ghost" onClick={() => setRinomina(null)}>Annulla</button>
          </div>
        </div>
      )}
      {master && lega && (
        !specie ? <p className="small muted">Caricamento del bestiario…</p> : !specie.length
          ? <p className="small muted">Il bestiario è vuoto: crea la specie nel <Link to="/master/catalogo/bestiario">bestiario</Link>.</p> : (
            <div className="lu-form pg-st-form anim-in">
              <div className="field pg-st-chi"><label className="label" htmlFor="fam-sp">Specie</label>
                <SceltaRicerca id="fam-sp" label="Specie" placeholder="Scrivi per cercare…" value={lega.specie != null ? String(lega.specie) : ""}
                  opzioni={specie.map((s) => ({ value: String(s.id), nome: `${s.nome}${s.abbozzo ? " (abbozzo)" : ""}`, alias: [s.nome, ...s.alias],
                    dettaglio: [s.livello_base != null ? `Lv ${s.livello_base}` : "", s.rarita_nome, s.descrizione].filter(Boolean).join(" · ") || undefined }))}
                  onChange={(v) => setLega({ ...lega, specie: v ? Number(v) : null })} /></div>
              <div className="field"><label className="label" htmlFor="fam-nome">Nome</label>
                <input className="input" id="fam-nome" maxLength={80} placeholder="quello della specie" value={lega.nome} onChange={(e) => setLega({ ...lega, nome: e.target.value })} /></div>
              <div className="field"><label className="label" htmlFor="fam-liv">Livello</label>
                <input className="input num" id="fam-liv" inputMode="numeric" placeholder="della specie" value={lega.livello} onChange={(e) => setLega({ ...lega, livello: e.target.value })} /></div>
              {pieno && (
                <label className="lu-check small pg-st-vis" htmlFor="fam-oltre" title="Il personaggio ha già tutti i pet che il suo controllo permette: legarne un altro è una scelta del Master">
                  <input type="checkbox" id="fam-oltre" checked={lega.oltre} onChange={(e) => setLega({ ...lega, oltre: e.target.checked })} /> Oltre il limite del controllo
                </label>
              )}
              <div className="row">
                <button type="button" className="btn primary" disabled={busy || lega.specie == null || (pieno && !lega.oltre)} onClick={confermaLega}>Lega</button>
                <button type="button" className="btn ghost" onClick={() => setLega(null)}>Annulla</button>
              </div>
            </div>
          )
      )}
      {master && sel && <PannelloEsemplare key={sel.id} pg={c.id} e={sel} busy={busy} fai={fai} chiudi={() => setAperto(null)} onReload={onReload} />}
    </div>
  );
}

/** D711: le mosse di un pet e quanto le preferisce. Combatte con quelle nelle routine. */
function MossePet({ e, busy, salva, chiudi }: { e: Esemplare; busy: boolean; salva: (righe: { abilita_id: number; priorita: number }[]) => void; chiudi: () => void }) {
  const [m, setM] = useState<Record<number, string>>(() => Object.fromEntries(e.mosse.map((x) => [x.abilita_id, String(x.priorita)])));
  const righe = e.mosse.map((x) => ({ abilita_id: x.abilita_id, priorita: Number((m[x.abilita_id] ?? "").trim() || 0) }));
  const guasto = righe.some((x) => !Number.isInteger(x.priorita) || x.priorita < 0 || x.priorita > 100) ? "La priorità va da 0 a 100." : "";
  return (
    <div className="lu-form pg-st-form anim-in" role="group" aria-label={`Mosse di ${e.nome}`}>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <span className="label" title="Usa la mossa pronta con il numero più alto; a parità, quella che fa più danno; se nessuna è pronta, l'attacco base">Che cosa preferisce usare {e.nome}</span>
        <ul className="lu-list pg-list scroll-y" aria-label={`Priorità delle mosse di ${e.nome}`}>{e.mosse.map((x) => (
          <li key={x.abilita_id} title={x.descrizione || undefined}>
            <span className="small pg-list-txt">{x.nome}</span>
            <input className="input num" style={{ width: 70 }} inputMode="numeric" aria-label={`Priorità di ${x.nome}`} value={m[x.abilita_id] ?? ""}
              onChange={(ev) => setM({ ...m, [x.abilita_id]: ev.target.value })} />
          </li>
        ))}</ul>
        <span className="hint">Vale nelle routine: al tavolo lo comanda chi gioca.</span>
      </div>
      <div className="row">
        <button type="button" className="btn primary" disabled={busy || !!guasto} title={guasto || undefined} onClick={() => salva(righe)}>Salva</button>
        <button type="button" className="btn ghost" onClick={chiudi}>Annulla</button>
        {guasto && <span className="hint bad" role="alert">{guasto}</span>}
      </div>
    </div>
  );
}

function PannelloEsemplare({ pg, e, busy, fai, chiudi, onReload }: {
  pg: number; e: Esemplare; busy: boolean; fai: (op: () => Promise<unknown>) => Promise<boolean>; chiudi: () => void; onReload: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState({ nome: e.nome_proprio ?? "", livello: String(e.livello), exp: String(e.exp_pct), dai: "",
    legame: e.legame ? String(e.legame.valore) : "" });
  const [cat, setCat] = useState<AbilitaDef[] | null>(null);
  const [scelta, setScelta] = useState<number | null>(null);
  const liv = Number(m.livello), exp = Number(m.exp.replace(",", ".")), dai = Number(m.dai.replace(",", "."));
  const leg = Number(m.legame.replace(",", ".")), maxLeg = e.legame?.massimo ?? 100;
  const guasto = !Number.isInteger(liv) || liv < 0 ? "Il livello è un intero da 0 in su."
    : !Number.isFinite(exp) || exp < 0 || exp >= 100 ? "L'esperienza va da 0 a meno di 100 (%)."
    : e.legame && (m.legame.trim() === "" || !Number.isFinite(leg) || leg < 0 || leg > maxLeg) ? `Il legame va da 0 a ${maxLeg}.` : "";

  async function caricaAbilita() {
    if (cat) return;
    try {
      const r = await abilitaApi.catalogo();
      const l = r.abilita.filter((a) => !a.archiviata).sort((a, b) => a.nome.localeCompare(b.nome, "it"));
      setCat(l); setScelta(l[0]?.id ?? null);
    } catch { setCat([]); }
  }

  return (
    <div className="lu-form pg-st-form anim-in" aria-label={`Pet ${e.nome}`}>
      <div className="field pg-st-chi"><label className="label" htmlFor="fe-nome">Nome di {e.specie.nome}</label>
        <input className="input" id="fe-nome" maxLength={80} placeholder="quello della specie" value={m.nome} onChange={(x) => setM({ ...m, nome: x.target.value })} /></div>
      <div className="field"><label className="label" htmlFor="fe-liv">Livello</label>
        <input className="input num" id="fe-liv" inputMode="numeric" value={m.livello} onChange={(x) => setM({ ...m, livello: x.target.value })} /></div>
      <div className="field"><label className="label" htmlFor="fe-exp" title="Verso il livello dopo">EXP %</label>
        <input className="input num" id="fe-exp" inputMode="decimal" value={m.exp} onChange={(x) => setM({ ...m, exp: x.target.value })} /></div>
      {e.legame && <div className="field"><label className="label" htmlFor="fe-leg"
        title={`Il legame con il padrone, da 0 a ${maxLeg}: nemmeno il giocatore lo vede. Sopra ${e.legame.soglia ?? "la soglia"} non conta nel controllo.`}>Legame</label>
        <input className="input num" id="fe-leg" inputMode="decimal" value={m.legame} onChange={(x) => setM({ ...m, legame: x.target.value })} /></div>}
      <div className="row">
        <button type="button" className="btn primary" disabled={busy || !!guasto} title={guasto || "Rettifica del Master"}
          onClick={() => fai(() => famigliApi.rettifica(pg, e.id, { nome: m.nome.trim() || null, livello: liv, exp_pct: exp,
            ...(e.legame && leg !== e.legame.valore ? { legame: leg } : {}) })).then((ok) => ok && toast("FAMIGLI", [`${m.nome.trim() || e.nome_proprio || "Il famiglio"}: corretto.`]))}>Correggi</button>
        <input className="input num" style={{ width: 80 }} aria-label="Esperienza da dare (%)" inputMode="decimal" placeholder="+EXP %" value={m.dai} onChange={(x) => setM({ ...m, dai: x.target.value })} />
        <button type="button" className="btn ghost" disabled={busy || !(dai > 0)} title="Ogni 100% è un livello"
          onClick={() => fai(() => famigliApi.exp(pg, e.id, dai)).then((ok) => { if (ok) { setM((x) => ({ ...x, dai: "" })); toast("FAMIGLI", [`+${dai}% EXP.`]); } })}>Dai EXP</button>
        {!e.viva && <button type="button" className="btn ghost" disabled={busy} title="Torna in vita, con 1 HP se ne aveva 0"
          onClick={() => fai(() => famigliApi.rettifica(pg, e.id, { viva: true }))}>Riporta in vita</button>}
        <span className="spacer" />
        <button type="button" className="btn ghost" onClick={chiudi}>Chiudi</button>
      </div>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <span className="label">Abilità</span>
        {e.abilita.length ? (
          <ul className="lu-list pg-list scroll-y" aria-label={`Abilità di ${e.nome}`}>{e.abilita.map((a) => (
            <li key={`${a.da}-${a.id ?? a.abilita_id}`} title={[a.descrizione, a.da === "specie" ? "Dalla specie: si toglie dal bestiario"
              : a.da === "concessa" ? `Da «${a.fonte}»: vale finché la fonte la concede` : ""].filter(Boolean).join("\n") || undefined}>
              <span className={`chip ${a.da === "specie" ? "muted" : a.da === "concessa" ? "warn" : "good"}`}>{a.da === "specie" ? "specie" : a.da === "concessa" ? "concessa" : "sua"}</span>
              <span className="small pg-list-txt">{a.nome} · {a.tipo} · grado {a.grado}{a.da === "sua" ? ` · ${a.pct}%` : ""}</span>
              {a.da === "sua" && a.id != null && (() => { const id = a.id; return (
                <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli ${a.nome}`} onClick={() => fai(() => famigliApi.togliAbilita(pg, e.id, id))}>✕</button>
              ); })()}
            </li>
          ))}</ul>
        ) : <span className="small muted">Nessuna abilità.</span>}
        <span className="small muted">{abilitaDa(e, "specie").length} dalla specie, {abilitaDa(e, "concessa").length ? `${abilitaDa(e, "concessa").length} concesse, ` : ""}{abilitaDa(e, "sua").length} sue.</span>
        <div className="row">
          {cat == null
            ? <button type="button" className="btn ghost tv-mini" onClick={caricaAbilita}>+ Dai abilità</button>
            : <>
              <select className="input" aria-label="Abilità da dare" value={scelta ?? ""} onChange={(x) => setScelta(Number(x.target.value))}>
                {cat.map((a) => <option key={a.id} value={a.id}>{a.nome} ({a.tipo})</option>)}
              </select>
              <button type="button" className="btn primary" disabled={busy || scelta == null}
                onClick={() => scelta != null && fai(() => famigliApi.daiAbilita(pg, e.id, { abilita_id: scelta }))}>Dai</button>
            </>}
        </div>
      </div>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <FontiEsemplare id={e.id} onCambio={onReload} />
      </div>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <span className="label">Maledizioni</span>
        <MaledizioniPortatore chi={{ tipo: "creatura", id: e.id }} lista={e.maledizioni} master onReload={onReload} />
      </div>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <StatusPortatore chi={{ tipo: "creatura", id: e.id, nome: e.nome }} onCambio={onReload} />
      </div>
      <div className="pg-st-chi stack" style={{ gap: 4 }}>
        <span className="label">Oggetti</span>
        <OggettiPortatore chi={{ tipo: "creatura", id: e.id, nome: e.nome }} onCambio={onReload} max="220px" />
      </div>
    </div>
  );
}

/** D522: le classi, i titoli, i talenti e le devozioni di un esemplare, con le stesse viste dei PNG. Solo Master. */
function FontiEsemplare({ id, onCambio }: { id: number; onCambio: () => void }) {
  const [f, setF] = useState<EsemplareFonti | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    famigliApi.fonti(id).then((r) => { if (vivo) setF(r.creatura); }).catch((x) => { if (vivo) setErrore(errorText(x)); });
    return () => { vivo = false; };
  }, [id]);
  const cambia = (n: EsemplareFonti) => { setF(n); onCambio(); };
  if (errore) return <InlineError message={errore} />;
  if (!f) return <p className="small muted">Caricamento…</p>;
  return (
    <>
      <TitoliClassiEsemplare e={f} onChange={cambia} />
      <TalentiPortatore tipo="creatura" id={id} nome={f.nome} talenti={f.talenti} master onEsito={(r) => cambia({ ...f, talenti: r.talenti })} />
      <DevozioniEsemplare e={f} onChange={cambia} />
    </>
  );
}
