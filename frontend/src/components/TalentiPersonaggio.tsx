/* I talenti di un personaggio, PG o PNG (passo 10; D18, D59; D143: un PNG ha talenti con le stesse regole di un PG,
   un esemplare dalle rotte del Master: D522). Sopra, i talenti del catalogo che possiede: nome, la rarità a cui lo possiede e, passando sopra,
   l'effetto (la descrizione) e, se il talento ne ha, ciò che cambia ai numeri e ciò che concede. Il Master dà un
   talento del catalogo, cambia la rarità a cui il personaggio lo possiede e lo toglie. `TalentiPersonaggio` è la
   scheda del PG, `TalentiPng` la pagina del PNG: tutti e due sono `TalentiPortatore`. */
import type { TipoPossessore } from "../lib/portatori";
import { useEffect, useState } from "react";
import { api, errorText } from "../api/client";
import { talentiApi, type EsitoTalento, type SezTalenti, type TalentoPosseduto } from "../api/talenti";
import { EffettiFonte } from "./EffettiFonte";
import type { Character } from "../api/types";
import { useAppData } from "../auth/AppData";
import { rarityKey } from "../lib/format";
import { NESSUNA_AGGIUNTA, corpoAggiunte, erroreAggiunte, motivoNonDare, possessoriTesto, raritaAmmesse, vuote, type Aggiunte } from "../lib/talenti";
import { bonusDi, bonusTesti } from "../lib/titoli";
import { useBusy } from "../lib/useCharacter";
import { Kv, OgOpts, OgRow, OgTipHead, TipLayer, initials, useOgTip } from "./og";
import { SceltaRicerca } from "./SceltaRicerca";
import { InlineError, SysMsg } from "./Status";
import { useToast } from "./Toast";
import { Win } from "./Win";
import { conferma } from "../lib/conferma";

/* Nel menu «Dai talento»: la rarità a cui lo possiede parte da quella della definizione */
const DELLA_DEFINIZIONE = "=";

export function TalentiPersonaggio({ c, master, onChange }: { c: Character; master: boolean; onChange: (c: Character) => void }) {
  const { rules } = useAppData();
  const rarita = rules?.level.talent_levels.find((t) => t.livello === c.next_talent_level)?.rarita;
  return (
    <div className="og-tab">
      <SysMsg lines={[c.next_talent_level != null
        ? `Prossimo talento al Lv ${c.next_talent_level}${rarita ? ` (${rarita})` : ""}.`
        : "La scala dei talenti non dice altri livelli: decide il Master."]} />
      <TalentiPortatore tipo="pg" id={c.id} nome={c.name} talenti={c.talenti} master={master}
        onEsito={async (r) => {
          if (r.character) onChange(r.character);
          else onChange(await api.character(c.id));  // D548: cambiato il talento, i numeri della scheda si rileggono
        }} />
    </div>
  );
}

/** I talenti di un PNG, nella sua pagina (D143). La pagina dei PNG è del Master. */
export function TalentiPng({ id, nome }: { id: number; nome: string }) {
  const [talenti, setTalenti] = useState<TalentoPosseduto[] | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setTalenti(null); setErrore(null);
    talentiApi.di("png", id).then((r) => { if (vivo) setTalenti(r.talenti); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [id]);
  if (errore) return <InlineError message={errore} />;
  if (!talenti) return <p className="small muted">Caricamento…</p>;
  return <TalentiPortatore tipo="png" id={id} nome={nome} talenti={talenti} master onEsito={(r) => setTalenti(r.talenti)} />;
}

export function TalentiPortatore({ tipo, id, nome, talenti, master, onEsito }: {
  tipo: TipoPossessore; id: number; nome: string; talenti: TalentoPosseduto[]; master: boolean; onEsito: (r: EsitoTalento) => void;
}) {
  const toast = useToast();
  const { busy, error, run } = useBusy();
  const { tip, tipId, bind } = useOgTip<number>();
  const [catalogo, setCatalogo] = useState<SezTalenti | null>(null);
  // D548: ciò che il Master aggiunge a ciò che il talento dà; `effettiDi` = il talento posseduto di cui si apre il pannello
  const [agg, setAgg] = useState<Aggiunte>(NESSUNA_AGGIUNTA);
  const [effettiDi, setEffettiDi] = useState<number | null>(null);
  const [aperto, setAperto] = useState(false);
  const [scelto, setScelto] = useState<number | null>(null);
  const [rarita, setRarita] = useState(DELLA_DEFINIZIONE);
  const tipT = tip ? talenti.find((t) => t.id === tip.key) : undefined;
  const sceltoDef = catalogo?.talenti.find((t) => t.id === scelto);

  async function carica() {
    const r = await run(() => talentiApi.catalogo());
    if (r) setCatalogo(r);
    return r;
  }
  async function apri() {
    setAperto(true);
    setRarita(DELLA_DEFINIZIONE);
    setAgg(NESSUNA_AGGIUNTA); setEffettiDi(null);
    const r = await carica();
    // rilievo 30 del 16/12: nessun talento scelto in partenza, così «Dai» senza una scelta non assegna il primo
    if (r) setScelto(null);
  }
  async function dai() {
    if (scelto == null || !sceltoDef) return;
    // D548: ciò che si è aggiunto va prima sulla definizione, così vale anche per chi lo ha già
    if (!vuote(agg) && !await run(() => talentiApi.modifica(scelto, corpoAggiunte(sceltoDef.concessioni, agg)))) return;
    const r = await run(() => talentiApi.dai(tipo, id, scelto, rarita === DELLA_DEFINIZIONE ? undefined : rarita));
    if (!r) return;
    onEsito(r);
    setAperto(false); setAgg(NESSUNA_AGGIUNTA);
    if (!vuote(agg)) await carica();  // D548: il talento è cambiato, «Che cosa dà» deve leggerlo nuovo
    const t = r.talenti.find((x) => x.talento_id === scelto);
    toast("TALENTO", [`${nome} riceve il talento «${t?.nome ?? ""}».`, ...r.note], { gold: true });
  }
  /** D548: aggiunge a ciò che un talento posseduto dà; vale per tutti i suoi portatori */
  async function salvaEffetti(talentoId: number) {
    const def = catalogo?.talenti.find((x) => x.id === talentoId);
    if (!def || vuote(agg)) return;
    if (!await run(() => talentiApi.modifica(talentoId, corpoAggiunte(def.concessioni, agg)))) return;
    const r = await run(() => talentiApi.di(tipo, id));
    if (r) onEsito(r);
    await carica();
    setAgg(NESSUNA_AGGIUNTA); setEffettiDi(null);
    toast("TALENTO", [`«${def.nome}» aggiornato: vale per chiunque lo abbia.`], { gold: true });
  }
  async function cambiaRarita(t: TalentoPosseduto, chiave: string) {
    if (!chiave) return;
    const r = await run(() => talentiApi.rarita(tipo, id, t.talento_id, chiave));
    if (r) onEsito(r);
  }
  async function togli(t: TalentoPosseduto) {
    if (!await conferma(`Togliere «${t.nome}» a ${nome}? Smette di valere ciò che concede in modo vincolato; ciò che gli ha consegnato resta, bonus compresi.`)) return;
    const r = await run(() => talentiApi.togli(tipo, id, t.talento_id));
    if (!r) return;
    onEsito(r);
    toast("TALENTO", [`«${t.nome}» tolto a ${nome}.`, ...r.note]);
  }

  return (
    <>
      <Win og title="Talenti">
        <div className="og-info">
          <Kv k="Talenti posseduti">{talenti.length}</Kv>
        </div>
        <div className="og-list scroll-y">
          {talenti.length ? talenti.map((t) => (
            <OgRow key={t.id} rarity={rarityKey(t.rarita_nome) || undefined} icon={initials(t.nome)} name={t.nome}
              label={`Talento ${t.nome}${t.rarita_nome ? `, ${t.rarita_nome}` : ""}`}
              meta={<>{t.rarita_nome || "rarità da definire"}{t.descrizione ? ` · ${t.descrizione}` : ""}
                {bonusDi(t.concessioni).length > 0 && <> · <span className="og-good">{bonusDi(t.concessioni).map((m) => m.testo).join(" · ")}</span></>}
                {t.concessioni.length > 0 && <> · concede {t.concessioni.map((x) => x.oggetto).join(", ")}</>}</>}
              tipProps={bind(t.id)} />
          )) : <div className="og-empty">Nessun talento del catalogo.</div>}
        </div>
        {master && talenti.length > 0 && (
          <ul className="tt-togli">
            {talenti.map((t) => (
              <li key={t.id} className="row small">
                <span className="spacer">{t.nome}</span>
                {catalogo ? (
                  <select className="input tl-rarita" value={t.rarita ?? ""} disabled={busy} aria-label={`Rarità a cui ${nome} possiede ${t.nome}`}
                    title="La rarità a cui lo possiede: mai sotto quella della definizione. Non cambia la definizione" onChange={(e) => cambiaRarita(t, e.target.value)}>
                    {!t.rarita && <option value="">— non definita —</option>}
                    {raritaAmmesse(catalogo.rarita, catalogo.talenti.find((x) => x.id === t.talento_id)?.rarita ?? null)
                      .map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
                  </select>
                ) : (
                  <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Cambia la rarità a cui possiede ${t.nome}`}
                    title="Cambia la rarità a cui lo possiede" onClick={carica}>{t.rarita_nome || "rarità"}</button>
                )}
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Che cosa dà il talento ${t.nome}`}
                  title="Che cosa dà: aggiungerlo vale per chiunque abbia il talento" onClick={async () => {
                    if (effettiDi === t.talento_id) { setEffettiDi(null); return; }
                    if (!catalogo && !await carica()) return;
                    setAgg(NESSUNA_AGGIUNTA); setAperto(false); setEffettiDi(t.talento_id);
                  }}>Che cosa dà</button>
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli il talento ${t.nome}`}
                  title="Toglie il talento: smette di valere ciò che concede in modo vincolato; ciò che ha consegnato resta" onClick={() => togli(t)}>Togli</button>
              </li>
            ))}
          </ul>
        )}
        {master && effettiDi != null && catalogo && (() => {
          const def = catalogo.talenti.find((x) => x.id === effettiDi);
          if (!def) return null;
          const err = erroreAggiunte(agg);
          return (
            <div className="stack">
              <EffettiFonte id={`tl-${def.id}`} nome={`«${def.nome}»`} concessioni={def.concessioni} possessori={possessoriTesto(def)} concedibili={catalogo.concedibili} a={agg} onChange={setAgg} disabled={busy} />
              <div className="row">
                <span className="hint bad">{err}</span>
                <button type="button" className="btn primary" disabled={busy || vuote(agg) || !!err} onClick={() => salvaEffetti(def.id)}>Salva sul talento</button>
                <button type="button" className="btn ghost" onClick={() => { setEffettiDi(null); setAgg(NESSUNA_AGGIUNTA); }}>Chiudi</button>
              </div>
            </div>
          );
        })()}
        {master && !aperto && <div className="row"><button type="button" className="btn ghost tv-mini" disabled={busy} onClick={apri}>+ Dai talento</button></div>}
        {master && aperto && (
          !catalogo ? <p className="small muted">{error ? "" : "Caricamento del catalogo…"}</p>
          : (
            <div className="row tl-dai">
              {/* A: si cerca scrivendo; un nome nuovo crea il talento nel catalogo come abbozzo (D6), poi «Dai» */}
              <SceltaRicerca label="Talento del catalogo" placeholder="Cerca un talento, o scrivine uno nuovo…" value={scelto == null ? "" : String(scelto)}
                onChange={(v) => { setScelto(v ? Number(v) : null); setRarita(DELLA_DEFINIZIONE); setAgg(NESSUNA_AGGIUNTA); }}
                opzioni={catalogo.talenti.filter((t) => !t.archiviata && !motivoNonDare(t, tipo, id))
                  .map((t) => ({ value: String(t.id), nome: `${t.nome}${t.rarita_nome ? ` (${t.rarita_nome})` : ""}`, alias: [t.nome, ...t.alias], dettaglio: t.descrizione || undefined }))}
                crea={{ etichetta: (t) => `+ Crea il talento «${t}»`, fai: async (nome) => {
                  const r = await talentiApi.crea({ nome, abbozzo: true });
                  setCatalogo(r);
                  toast("CATALOGO", [`«${nome}» è nel catalogo come abbozzo, senza rarità: scegli qui a quale lo possiede, e completalo in Mondo → Catalogo → Talenti.`], { gold: true });
                  return r.id != null ? String(r.id) : undefined;
                } }} />
              {/* D76: si riceve alla rarità della definizione, che è la minima; più in alto lo decide il Master. Se la
                  definizione non ne ha una, va scelta qui */}
              <select className="input tl-rarita" value={rarita} aria-label="Rarità a cui lo possiede"
                title={sceltoDef?.rarita ? "La rarità a cui il personaggio lo possiede: quella del talento, o più alta" : "Questo talento non ha ancora una rarità: scegli a quale lo possiede"}
                onChange={(e) => setRarita(e.target.value)}>
                {sceltoDef?.rarita ? <option value={DELLA_DEFINIZIONE}>rarità del talento</option> : <option value={DELLA_DEFINIZIONE}>— scegli la rarità —</option>}
                {raritaAmmesse(catalogo.rarita, sceltoDef?.rarita ?? null)
                  .filter((r) => r.chiave !== sceltoDef?.rarita).map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
              </select>
              <button type="button" className="btn primary" disabled={busy || scelto == null || (!sceltoDef?.rarita && rarita === DELLA_DEFINIZIONE) || !!erroreAggiunte(agg)} onClick={dai}>Dai</button>
              <button type="button" className="btn ghost" onClick={() => setAperto(false)}>Annulla</button>
            </div>
          )
        )}
        {master && aperto && catalogo && sceltoDef && <EffettiFonte id={`tl-${sceltoDef.id}`} nome={`«${sceltoDef.nome}»`} concessioni={sceltoDef.concessioni} possessori={possessoriTesto(sceltoDef)} concedibili={catalogo.concedibili} a={agg} onChange={setAgg} disabled={busy} />}
        <InlineError message={error} />
        <p className="footnote">Passa sopra un talento per leggerne l'effetto. Un talento è la sua descrizione: cambia i numeri o concede qualcosa solo se la sua definizione lo dice.{master ? " Il catalogo dei talenti è in Mondo → Catalogo → Talenti." : ""}</p>
      </Win>
      {tip && tipT && (
        <TipLayer id={tipId} anchor={tip.el} border={tipT.rarita_nome ? `var(--r-${rarityKey(tipT.rarita_nome)})` : undefined}><TalentoTip t={tipT} /></TipLayer>
      )}
    </>
  );
}

function TalentoTip({ t }: { t: TalentoPosseduto }) {
  const rk = rarityKey(t.rarita_nome);
  return (
    <>
      <OgTipHead name={t.nome} rarity={rk || undefined} />
      <Kv k="Rarità"><span data-rarity={rk || undefined}>{t.rarita_nome || "non definita"}</span></Kv>
      <Kv k="Tipo">Talento{t.archiviato ? " (archiviato)" : ""}</Kv>
      <div className="og-sep">Effetto</div>
      {t.descrizione ? <OgOpts lines={t.descrizione.split(/(?<=\.)\s+/).filter(Boolean)} /> : <span className="muted">Nessun effetto descritto.</span>}
      {bonusDi(t.concessioni).length > 0 && <><div className="og-sep">Ai numeri</div><OgOpts lines={bonusTesti(t.concessioni)} /></>}
      {t.concessioni.length > 0 && <><div className="og-sep">Concede</div><OgOpts lines={t.concessioni.map((x) => x.testo)} /></>}
    </>
  );
}
