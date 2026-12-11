/* Campagna → Missioni (solo Master): l'editor delle missioni (D244–D274). A sinistra l'elenco, a destra la scheda della
   missione scelta: la definizione con gli allegati, gli obiettivi e i finali del modello (vanno alle partecipazioni
   che si aprono dopo, D260), ciò che concede finché è aperta (D253), chi la conosce (D250, D266), le partecipazioni
   con i loro obiettivi, finali, concessioni (D273) e la chiusura (D252, D257, D262). Le partecipazioni chiuse di
   missioni eliminate restano come storia (D263). Solo client delle rotte: le regole sono del server.
   `?m=<id>` apre una missione, `&p=<id>` una sua partecipazione (dal promemoria della plancia). */
import type { TipoPortatore } from "../lib/portatori";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { errorText } from "../api/client";
import { missioniApi, type ConNota, type ElencoMissioni, type Missione, type Partecipazione } from "../api/missioni";
import type { Concedibili, Concessione, RigaConcessione } from "../api/titoli";
import { Elenco as ElencoVoci, Scheda } from "../components/catalogo/Comuni";
import { ConcessioniEditor } from "../components/ConcessioniEditor";
import {
  EsitiChiusure, FinaleForm, FinaleRiga, FinaliInBlocco, NuovoObiettivo, ObiettivoRiga, PartecipazioneVista, SceltaPersona, SceltaRarita,
  SceltaTitolare, chiaveDi, useAzione, useMondo, type EsitoChiuso, type Mondo,
} from "../components/missioni/Pezzi";
import { RarityChip } from "../components/RarityChip";
import { InlineError, Loading } from "../components/Status";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import { bozzaConcDa, erroreConcessioni, righeConcDa, type BozzaConc } from "../lib/titoli";
import { chiave, daChiave, fatti, nomeEntita, testoOrologio } from "../lib/missioni";
import "../styles/abilita.css";
import "../styles/missioni.css";
import { useAppData } from "../auth/AppData";
import { MissioniPg, useMissioniPg } from "../components/missioni/Giocatore";
import { useGuardaCome } from "../lib/guardaCome";
import { RivelaA } from "../components/visione/RivelaA";
import { conferma } from "../lib/conferma";

/** D354 passo 5: il Master che «guarda come» un PG vede le missioni come le vede lui (la stessa tab della scheda). */
function MissioniCome({ pgId }: { pgId: number }) {
  const { chars } = useAppData();
  const missioni = useMissioniPg(pgId);
  const nome = (chars ?? []).find((c) => c.id === pgId)?.name ?? `PG #${pgId}`;
  return <Win title={`Missioni come le vede ${nome}`}><MissioniPg pgId={pgId} nome={nome} master {...missioni} /></Win>;
}

export function Missioni() {
  const guarda = useGuardaCome();
  return guarda != null ? <MissioniCome pgId={guarda} /> : <MissioniEditor />;
}

function MissioniEditor() {
  const [cerca, setCerca] = useSearchParams();
  const [dati, setDati] = useState<ElencoMissioni | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { mondo, errore: errMondo } = useMondo();
  const m0 = Number(cerca.get("m")) || null;
  const [scelta, setScelta] = useState<number | "nuova" | null>(m0);
  const pAperta = Number(cerca.get("p")) || null;

  const carica = () => missioniApi.elenco().then((r) => { setDati(r); setErr(null); }).catch((e) => setErr(errorText(e)));
  useEffect(() => { carica(); }, []);
  useEffect(() => { if (m0) setScelta(m0); }, [m0]);

  const sostituisci = (m: Missione) => setDati((d) => d && { ...d, missioni: d.missioni.some((x) => x.id === m.id) ? d.missioni.map((x) => (x.id === m.id ? m : x)) : [...d.missioni, m] });
  const scegli = (v: number | "nuova" | null) => { setScelta(v); setCerca(typeof v === "number" ? { m: String(v) } : {}, { replace: true }); };

  if (!dati || !mondo) return <Win title="Missioni">{err || errMondo ? <InlineError message={err ?? errMondo} /> : <Loading />}</Win>;
  const voci = dati.missioni.map((m) => ({ ...m, nome: m.titolo, alias: [] as string[], archiviata: false }));
  const m = typeof scelta === "number" ? dati.missioni.find((x) => x.id === scelta) ?? null : null;
  const titoli = dati.missioni.map((x) => ({ id: x.id, titolo: x.titolo }));

  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <ElencoVoci titolo="Missioni" voci={voci} scelta={scelta} onScegli={scegli} onNuova={() => scegli("nuova")} nuova="Nuova missione"
          vuoto="Nessuna missione. Creane una, o aprila al volo dal promemoria della plancia."
          altro={(v) => [v.descrizione, nomeEntita(v.origine), ...v.partecipazioni.map((p) => nomeEntita(p.titolare))]}
          riga={(v) => {
            const aperte = v.partecipazioni.filter((p) => p.stato === "aperta").length;
            return {
              sotto: `${nomeEntita(v.origine)} · ${aperte} aperte su ${v.partecipazioni.length}`,
              chips: <RarityChip rarity={v.rarita_nome} />,
              dettaglio: [v.descrizione, v.livello_consigliato ? `Livello consigliato ${v.livello_consigliato}` : "",
                v.max_chiusure ? `Si chiude al più ${v.max_chiusure} volte (ora ${v.chiusure})` : "", v.pubblica ? "Pubblica" : ""].filter(Boolean).join("\n") || v.titolo,
            };
          }} />
        {(dati.storico ?? []).length > 0 && <Storico storico={dati.storico ?? []} />}
      </div>
      <div className="ab-lato">
        {scelta === "nuova"
          ? <Scheda titolo="Nuova missione" chiudi={() => scegli(null)}>
              <Definizione mondo={mondo} onSalvata={(x) => { sostituisci(x); scegli(x.id); }} />
            </Scheda>
          : m ? <SchedaMissione key={m.id} m={m} mondo={mondo} missioni={titoli} pAperta={pAperta} onMissione={sostituisci}
                  onEliminata={() => { scegli(null); carica(); }} chiudi={() => scegli(null)} />
            : (
              <Win title="Scheda della missione">
                <p className="small muted">Scegli una missione dall'elenco, oppure creane una nuova.</p>
                <p className="hint">Una missione è una definizione: ogni titolare che la prende ha la sua partecipazione, con i suoi obiettivi spuntati, il suo tempo e il suo finale. Obiettivi e finali del modello vanno alle partecipazioni che si aprono dopo.</p>
              </Win>
            )}
      </div>
    </div>
  );
}

/* ---------------- la scheda ---------------- */
function SchedaMissione({ m, mondo, missioni, pAperta, onMissione, onEliminata, chiudi }: {
  m: Missione; mondo: Mondo; missioni: { id: number; titolo: string }[]; pAperta: number | null;
  onMissione: (m: Missione) => void; onEliminata: () => void; chiudi: () => void;
}) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [finale, setFinale] = useState<number | "nuovo" | "blocco" | null>(null);
  const altre = missioni.filter((x) => x.id !== m.id);
  const aggiorna = async (fn: () => Promise<Missione>) => { const r = await run(fn); if (r) onMissione(r); return !!r; };

  async function elimina() {
    if (!await conferma(`Eliminare «${m.titolo}»? Le partecipazioni aperte se ne vanno (con ciò che concedevano); quelle chiuse restano come storia.`)) return;
    const ok = await run(async () => { await missioniApi.elimina(m.id); return true; });
    if (ok) { toast("MISSIONI", [`«${m.titolo}» eliminata.`]); onEliminata(); }
  }

  return (
    <>
      <Scheda titolo={`Missione · ${m.titolo}`} chiudi={chiudi}>
        <p className="row"><RivelaA dato={{ tipo: "missione", id: m.id, nome: m.titolo }} etichetta="Rivela a… (chi la conosce)" /></p>
        <Definizione key={`${m.id}`} m={m} mondo={mondo} onSalvata={onMissione} />
      </Scheda>

      <Win title="Obiettivi e finali del modello" className="mi-sez" right={<span className="chip muted" title="Chi ha già la missione tiene i suoi; a lui li aggiungi nella sua partecipazione">per le partecipazioni nuove</span>}>
        <div className="mi-blocco">
          <span className="label">Obiettivi</span>
          {m.obiettivi.length === 0 && <p className="small muted">Nessun obiettivo: si aggiungono anche in corso d'opera.</p>}
          {m.obiettivi.map((o) => (
            <ObiettivoRiga key={o.id} o={o} modifica={false} pieno busy={busy}
              onPatch={(b) => aggiorna(() => missioniApi.modificaObiettivo(o.id, b))}
              onTogli={async () => { if (await conferma(`Togliere «${o.testo}» dal modello?`)) aggiorna(() => missioniApi.eliminaObiettivo(o.id)); }} />
          ))}
          <NuovoObiettivo busy={busy} onAggiungi={(b) => aggiorna(() => missioniApi.obiettivo({ missione_id: m.id, ...b }))} />
        </div>
        <div className="mi-blocco">
          <span className="label">Finali</span>
          {m.finali.length === 0 && <p className="small muted">Nessun finale. Anche il fallimento è un finale.</p>}
          {m.finali.map((f) => (
            <div key={f.id}>
              <FinaleRiga f={{ ...f, stato: "aperto", pronto: false }} obiettivi={m.obiettivi}>
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-expanded={finale === f.id} onClick={() => setFinale(finale === f.id ? null : f.id)}>Modifica</button>
                <button type="button" className="btn ghost icon" disabled={busy} aria-label={`Togli il finale ${f.titolo}`} title="Togli"
                  onClick={async () => { if (await conferma(`Togliere il finale «${f.titolo}» dal modello?`)) aggiorna(() => missioniApi.eliminaFinale(f.id)); }}>✕</button>
              </FinaleRiga>
              {finale === f.id && <FinaleForm mondo={mondo} missioni={altre} obiettivi={m.obiettivi} finale={f} proprietario={{ missione_id: m.id }}
                onSalvato={(x) => { onMissione(x); setFinale(null); }} onAnnulla={() => setFinale(null)} />}
            </div>
          ))}
          {finale === "nuovo"
            ? <FinaleForm mondo={mondo} missioni={altre} obiettivi={m.obiettivi} proprietario={{ missione_id: m.id }}
                onSalvato={(x) => { onMissione(x); setFinale(null); }} onAnnulla={() => setFinale(null)} />
            : finale === "blocco"
              ? <FinaliInBlocco proprietario={{ missione_id: m.id }} busy={busy} run={run} onMissione={onMissione} chiudi={() => setFinale(null)} />
              : <div className="row"><button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => setFinale("nuovo")}>+ Finale</button>
                <button type="button" className="btn ghost tv-mini" disabled={busy} title="Più finali insieme: uno per riga" onClick={() => setFinale("blocco")}>Più righe</button></div>}
        </div>
      </Win>

      <Partecipazioni m={m} mondo={mondo} missioni={altre} pAperta={pAperta} onMissione={onMissione} />

      <Win title="Ciò che concede" className="mi-sez" right={<span className="chip muted" title="Vale per chi tiene una partecipazione aperta, finché è aperta">finché è aperta</span>}>
        <ConcessioniBox key={`c${m.id}`} righe={m.concessioni ?? []} cat={mondo.concedibili} fonte="la missione"
          onSalva={(r) => run(() => missioniApi.concessioni(m.id, { concessioni: r }))} onFatto={onMissione} />
      </Win>

      <OffriDaPng m={m} mondo={mondo} onMissione={onMissione} />

      <Conoscenza m={m} mondo={mondo} onMissione={onMissione} />

      <div className="row">
        <span className="xs muted">Creata il {new Date(m.creata_at).toLocaleDateString("it-IT")} · chiusa con successo {m.chiusure} {m.chiusure === 1 ? "volta" : "volte"}</span>
        <span className="spacer" />
        <button type="button" className="btn danger" disabled={busy} onClick={elimina}>Elimina la missione</button>
      </div>
    </>
  );
}

/* ---------------- la definizione ---------------- */
/** Titolo, rarità (necessaria, D275), livello consigliato, descrizione, origine, i due limiti, pubblica, allegati (D244). */
function Definizione({ m, mondo, onSalvata }: { m?: Missione; mondo: Mondo; onSalvata: (m: Missione) => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [titolo, setTitolo] = useState(m?.titolo ?? "");
  const [rarita, setRarita] = useState(m?.rarita ?? "");
  const [livello, setLivello] = useState(m?.livello_consigliato ? String(m.livello_consigliato) : "");
  const [descrizione, setDescrizione] = useState(m?.descrizione ?? "");
  const [origine, setOrigine] = useState(m ? chiaveDi(m.origine) : "mondo");
  const [maxC, setMaxC] = useState(m?.max_chiusure ? String(m.max_chiusure) : "");
  const [maxT, setMaxT] = useState(m?.max_per_titolare ? String(m.max_per_titolare) : "");
  const [pubblica, setPubblica] = useState(m?.pubblica ?? false);
  const [allegati, setAllegati] = useState<{ k: string; nota: string; nome: string }[]>(
    () => (m?.allegati ?? []).filter((a) => a.id != null).map((a) => ({ k: chiave(a.tipo, a.id), nota: a.nota, nome: a.nome })));
  const [nuovoAll, setNuovoAll] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const intero = (s: string, max: number) => (s.trim() ? (Number.isInteger(Number(s)) && Number(s) >= 1 && Number(s) <= max ? Number(s) : undefined) : null);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    const lv = intero(livello, 10000), c = intero(maxC, 999), t = intero(maxT, 999);
    if (!titolo.trim()) { setErr("Dai un titolo alla missione."); return; }
    if (!rarita) { setErr("Scegli la rarità della missione."); return; }
    if (lv === undefined || c === undefined || t === undefined) { setErr("Livello e limiti sono interi da 1 in su, oppure vuoti."); return; }
    const o = daChiave(origine);
    const corpo = {
      titolo: titolo.trim(), rarita, livello_consigliato: lv, descrizione: descrizione.trim() || null,
      origine: { tipo: o.tipo as "pg" | "npc" | "mondo", ...(o.id != null ? { id: o.id } : {}) },
      max_chiusure: c, max_per_titolare: t, pubblica,
      allegati: allegati.map((a) => { const x = daChiave(a.k); return { tipo: x.tipo as TipoPortatore | "voce", id: x.id as number, nota: a.nota.trim() }; }),
    };
    const r = await run(() => (m ? missioniApi.modifica(m.id, corpo) : missioniApi.crea(corpo)));
    if (r) { toast("MISSIONI", [m ? `«${r.titolo}» salvata.` : `«${r.titolo}» creata: ora aprila per un titolare.`], { gold: !m }); onSalvata(r); }
  }

  const opzAll: { gruppo: string; k: string; nome: string }[] = [
    ...mondo.pg.map((x) => ({ gruppo: "PG", k: chiave("pg", x.id), nome: x.nome })),
    ...mondo.npc.map((x) => ({ gruppo: "PNG", k: chiave("npc", x.id), nome: x.nome })),
    ...mondo.creature.map((x) => ({ gruppo: "Creature (esemplari)", k: chiave("creatura", x.id), nome: x.nome })),
    ...mondo.voci.map((v) => ({ gruppo: v.tipo_nome, k: chiave("voce", v.id), nome: v.nome })),
  ];
  const gruppiAll = [...new Set(opzAll.map((x) => x.gruppo))];
  const nomeAll = (k: string, prima: string) => opzAll.find((x) => x.k === k)?.nome ?? prima;

  return (
    <form className="mi-def" onSubmit={salva}>
      <label className="field mi-largo"><span className="label">Titolo</span>
        <input className="input" maxLength={120} value={titolo} disabled={busy} onChange={(e) => setTitolo(e.target.value)} autoFocus={!m} /></label>
      <label className="field"><span className="label" title="La difficoltà sulle 8 rarità; è necessaria">Rarità</span>
        <SceltaRarita value={rarita} onChange={setRarita} disabled={busy} /></label>
      <label className="field"><span className="label">Livello consigliato</span>
        <input className="input num" inputMode="numeric" value={livello} placeholder="—" disabled={busy} onChange={(e) => setLivello(e.target.value)} /></label>
      <label className="field mi-largo"><span className="label" title="La trama, con o senza consigli">Descrizione</span>
        <textarea className="input" rows={3} maxLength={5000} value={descrizione} disabled={busy} onChange={(e) => setDescrizione(e.target.value)} /></label>
      <label className="field"><span className="label" title="Chi l'ha aperta: un PNG che dà l'incarico, un PG che se lo prende, o il Mondo">Origine</span>
        <SceltaPersona mondo={mondo} value={origine} onChange={setOrigine} label="Origine" disabled={busy} /></label>
      <label className="field mi-check" title="La conoscono tutti; le eccezioni in «Chi la conosce»"><span className="label">Pubblica</span>
        <span><input type="checkbox" checked={pubblica} disabled={busy} onChange={(e) => setPubblica(e.target.checked)} /> la conoscono tutti</span></label>
      <label className="field"><span className="label" title="Quante partecipazioni si possono chiudere con un finale riuscito (la taglia: 1). Vuoto = senza limite">Chiusure riuscite al più</span>
        <input className="input num" inputMode="numeric" value={maxC} placeholder="senza limite" disabled={busy} onChange={(e) => setMaxC(e.target.value)} /></label>
      <label className="field"><span className="label" title="Quante volte lo stesso titolare la prende, anche fallendo (la chiamata alle armi: 1). Vuoto = senza limite">Per lo stesso titolare al più</span>
        <input className="input num" inputMode="numeric" value={maxT} placeholder="senza limite" disabled={busy} onChange={(e) => setMaxT(e.target.value)} /></label>
      <fieldset className="mi-fs mi-largo">
        <legend className="label" title="PNG, PG, esemplari di creature, voci del catalogo (una specie, un oggetto, un titolo, un dio…), per id. I luoghi arriveranno con le loro entità">Allegati</legend>
        {allegati.length > 0 && (
          <div className="mi-alleg">{allegati.map((a, i) => (
            <span key={a.k} className="chip violet mi-check" title={a.nota || undefined}>
              {nomeAll(a.k, a.nome)}
              <input className="input mi-nota" aria-label={`Nota per ${nomeAll(a.k, a.nome)}`} placeholder="nota" maxLength={200} value={a.nota} disabled={busy}
                onChange={(e) => setAllegati(allegati.map((x, k) => (k === i ? { ...x, nota: e.target.value } : x)))} />
              <button type="button" className="btn ghost icon" aria-label={`Togli ${nomeAll(a.k, a.nome)}`} disabled={busy} onClick={() => setAllegati(allegati.filter((_, k) => k !== i))}>✕</button>
            </span>
          ))}</div>
        )}
        <div className="mi-alleg-n">
          <select className="input" aria-label="Allega" value={nuovoAll} disabled={busy} onChange={(e) => setNuovoAll(e.target.value)}>
            <option value="">Allega…</option>
            {gruppiAll.map((g) => <optgroup key={g} label={g}>{opzAll.filter((x) => x.gruppo === g && !allegati.some((a) => a.k === x.k)).map((x) => <option key={x.k} value={x.k}>{x.nome}</option>)}</optgroup>)}
          </select>
          <button type="button" className="btn ghost tv-mini" disabled={busy || !nuovoAll}
            onClick={() => { setAllegati([...allegati, { k: nuovoAll, nota: "", nome: nomeAll(nuovoAll, "") }]); setNuovoAll(""); }}>Allega</button>
        </div>
      </fieldset>
      <div className="row mi-largo">
        <InlineError message={err} /><span className="spacer" />
        <button type="submit" className="btn primary" disabled={busy}>{m ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}

/* ---------------- partecipazioni ---------------- */
function Partecipazioni({ m, mondo, missioni, pAperta, onMissione }: {
  m: Missione; mondo: Mondo; missioni: { id: number; titolo: string }[]; pAperta: number | null; onMissione: (m: Missione) => void;
}) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [titolare, setTitolare] = useState("");
  const [aperta, setAperta] = useState<number | null>(pAperta);
  const [chiuse, setChiuse] = useState(false);
  // l'esito di una chiusura resta in vista finché il Master non lo toglie (la partecipazione chiusa esce dalla lista)
  const [esiti, setEsiti] = useState<EsitoChiuso[]>([]);
  const lista = m.partecipazioni.filter((p) => chiuse || p.stato === "aperta");
  async function apri(e: React.FormEvent) {
    e.preventDefault();
    if (!titolare) return;
    const t = daChiave(titolare);
    const r = await run(() => missioniApi.apri(m.id, { tipo: t.tipo as "pg" | "gruppo", id: t.id as number }));
    if (r) { onMissione(r); setAperta(r.partecipazione_id); setTitolare(""); toast("MISSIONI", [`«${m.titolo}» aperta: obiettivi e finali del modello copiati.`], { gold: true }); }
  }
  return (
    <Win title="Partecipazioni" className="mi-sez" right={<label className="small mi-check"><input type="checkbox" checked={chiuse} onChange={(e) => setChiuse(e.target.checked)} /> anche le chiuse</label>}>
      <form className="mi-alleg-n" onSubmit={apri}>
        <SceltaTitolare mondo={mondo} value={titolare} onChange={setTitolare} disabled={busy} />
        <button type="submit" className="btn tv-mini" disabled={busy || !titolare} title="Il titolare prende la missione: gli obiettivi e i finali del modello si copiano nella sua partecipazione">Apri per lui</button>
      </form>
      <EsitiChiusure esiti={esiti} onVia={(pid) => setEsiti((xs) => xs.filter((x) => x.pid !== pid))} />
      {lista.length === 0 ? <p className="small muted">{m.partecipazioni.length ? "Nessuna partecipazione aperta." : "Nessuno ha ancora preso la missione."}</p> : (
        <ul className="mi-parti">
          {lista.map((p) => (
            <li key={p.id} className={aperta === p.id ? "aperta" : undefined}>
              <button type="button" className="mi-riga" aria-expanded={aperta === p.id} onClick={() => setAperta(aperta === p.id ? null : p.id)}
                title={`Aperta ${testoOrologio(p.aperta_ora)}${p.chiusa_ora != null ? ` · chiusa ${testoOrologio(p.chiusa_ora)}` : ""}\nMembri all'apertura: ${p.membri_apertura.map((x) => x.nome).join(", ") || "—"}`}>
                <span className="mi-riga-t">{nomeEntita(p.titolare)}</span>
                <span className={`chip ${p.stato === "aperta" ? "good" : "muted"}`}>{p.stato}</span>
                <span className="mono xs muted">{fatti(p.obiettivi)}</span>
                {p.finale_raggiunto && <span className="xs muted">{p.finale_raggiunto.titolo}</span>}
              </button>
              {aperta === p.id && (
                <div className="mi-dentro">
                  <PartecipazioneVista m={m} p={p} mondo={mondo} pieno onMissione={onMissione} missioni={missioni}
                    onChiusa={(x) => setEsiti((xs) => [x, ...xs.filter((y) => y.pid !== x.pid)])}
                    extra={p.stato === "aperta" ? <ConcessioniPartecipazione p={p} cat={mondo.concedibili} onMissione={onMissione} /> : null} />
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}

/** D273: ciò che concede una sola partecipazione (chi ha scoperto il segreto), ai soli suoi titolari. */
function ConcessioniPartecipazione({ p, cat, onMissione }: { p: Partecipazione; cat: Concedibili; onMissione: (m: Missione) => void }) {
  const { run } = useAzione();
  const [apri, setApri] = useState((p.concessioni ?? []).length > 0);
  if (!apri) return <div><button type="button" className="btn ghost tv-mini" onClick={() => setApri(true)} title="Ciò che solo questa partecipazione concede, finché è aperta">Concessioni di questa partecipazione</button></div>;
  return (
    <div className="mi-blocco">
      <span className="label" title="Valgono solo per i titolari di questa partecipazione, finché è aperta">Concede solo a lui</span>
      <ConcessioniBox key={`cp${p.id}`} righe={p.concessioni ?? []} cat={cat} fonte="la partecipazione"
        onSalva={(r) => run(() => missioniApi.concessioniPartecipazione(p.id, { concessioni: r }))} onFatto={onMissione} />
    </div>
  );
}

/** L'editor delle concessioni di ogni fonte, per una missione o una partecipazione: sempre vincolate (D124, D253),
 *  nessun oggetto (si darebbe per sempre: è una ricompensa). */
function ConcessioniBox({ righe, cat, fonte, onSalva, onFatto }: {
  righe: Concessione[]; cat: Concedibili; fonte: string; onSalva: (r: RigaConcessione[]) => Promise<ConNota | undefined>; onFatto: (m: Missione) => void;
}) {
  const toast = useToast();
  const [bozze, setBozze] = useState<BozzaConc[]>(() => righe.map(bozzaConcDa));
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const catM = useMemo(() => ({ abilita: cat.abilita, status: cat.status }), [cat]);
  async function salva() {
    setErr(null);
    const e = erroreConcessioni(bozze, catM) || (bozze.some((b) => !b.vincolata) ? `Ciò che concede ${fonte} vale solo finché è aperta: ogni concessione è vincolata.` : "");
    if (e) { setErr(e); return; }
    setBusy(true);
    const r = await onSalva(righeConcDa(bozze));
    setBusy(false);
    if (r) { toast("MISSIONI", r.note?.length ? r.note : ["Concessioni salvate."]); onFatto(r); }
  }
  return (
    <div className="stack">
      <ConcessioniEditor righe={bozze} onChange={setBozze} cat={catM} fonte={fonte} disabled={busy} vincolataProposta />
      <div className="row">
        <InlineError message={err} /><span className="spacer" />
        <button type="button" className="btn primary tv-mini" disabled={busy} onClick={salva}>Salva le concessioni</button>
      </div>
    </div>
  );
}

/* ---------------- chi conosce ---------------- */
/** D250, D266: di partenza la conoscono i titolari (e chi l'ha aperta, e tutti se è pubblica); qui le eccezioni, per
 *  un PG o per i membri di un gruppo, sulla missione, su un obiettivo o su un finale. La riga del PG vince su quella
 *  del suo gruppo. */
function Conoscenza({ m, mondo, onMissione }: { m: Missione; mondo: Mondo; onMissione: (m: Missione) => void }) {
  const { busy, run } = useAzione();
  const [el, setEl] = useState("m");
  const [chi, setChi] = useState("");
  const [conosce, setConosce] = useState("si");
  const elementi = useMemo(() => {
    const out: { k: string; nome: string; corpo: { missione_id?: number; obiettivo_id?: number; finale_id?: number } }[] = [
      { k: "m", nome: "La missione", corpo: { missione_id: m.id } }];
    for (const o of m.obiettivi) out.push({ k: `o${o.id}`, nome: `Obiettivo (modello): ${o.testo}`, corpo: { obiettivo_id: o.id } });
    for (const f of m.finali) out.push({ k: `f${f.id}`, nome: `Finale (modello): ${f.titolo}`, corpo: { finale_id: f.id } });
    for (const p of m.partecipazioni.filter((x) => x.stato === "aperta")) {
      for (const o of p.obiettivi) out.push({ k: `o${o.id}`, nome: `${nomeEntita(p.titolare)} · obiettivo: ${o.testo}`, corpo: { obiettivo_id: o.id } });
      for (const f of p.finali) out.push({ k: `f${f.id}`, nome: `${nomeEntita(p.titolare)} · finale: ${f.titolo}`, corpo: { finale_id: f.id } });
    }
    return out;
  }, [m]);
  const nomeRiga = (r: { missione_id: number | null; obiettivo_id: number | null; finale_id: number | null }) =>
    elementi.find((x) => x.k === (r.missione_id != null ? "m" : r.obiettivo_id != null ? `o${r.obiettivo_id}` : `f${r.finale_id}`))?.nome ?? "un elemento chiuso";
  const soggetto = (k: string) => { const x = daChiave(k); return x.tipo === "gruppo" ? { gruppo_id: x.id as number } : { pg_id: x.id as number }; };
  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    const x = elementi.find((y) => y.k === el);
    if (!x || !chi) return;
    const r = await run(() => missioniApi.conoscenza({ ...soggetto(chi), ...x.corpo, conosce: conosce === "si" }));
    if (r) { onMissione(r); setChi(""); }
  }
  return (
    <Win title="Chi la conosce" className="mi-sez" right={<span className="chip muted" title="Di partenza: i titolari, chi l'ha aperta e, se è pubblica, tutti. I segreti nessuno finché non li riveli">{m.pubblica ? "pubblica" : "i titolari"}</span>}>
      {(m.conoscenza ?? []).length === 0 ? <p className="small muted">Nessuna eccezione: vale la regola di partenza.</p> : (
        <ul className="mi-con">
          {(m.conoscenza ?? []).map((r) => (
            <li key={r.id}>
              <span className={`chip ${r.conosce ? "good" : "bad"}`}>{r.conosce ? "conosce" : "non conosce"}</span>
              <span className="small"><b>{nomeEntita(r.pg ?? r.gruppo)}</b>{r.gruppo ? " (il gruppo)" : ""} · {nomeRiga(r)}</span>
              <button type="button" className="btn ghost icon" disabled={busy} aria-label="Torna alla regola di partenza" title="Torna alla regola di partenza"
                onClick={async () => {
                  const x = await run(() => missioniApi.conoscenza({ ...(r.pg ? { pg_id: r.pg.id as number } : { gruppo_id: r.gruppo?.id as number }),
                    ...(r.missione_id != null ? { missione_id: r.missione_id } : r.obiettivo_id != null ? { obiettivo_id: r.obiettivo_id } : { finale_id: r.finale_id as number }), conosce: null }));
                  if (x) onMissione(x);
                }}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <form className="mi-con-n" onSubmit={aggiungi}>
        <select className="input" aria-label="Che cosa" value={el} disabled={busy} onChange={(e) => setEl(e.target.value)}>
          {elementi.map((x) => <option key={x.k} value={x.k}>{x.nome}</option>)}
        </select>
        <select className="input" aria-label="Chi" value={chi} disabled={busy} onChange={(e) => setChi(e.target.value)}>
          <option value="">Chi…</option>
          {mondo.gruppi.length > 0 && <optgroup label="Gruppi (i membri PG)">{mondo.gruppi.map((g) => <option key={g.id} value={chiave("gruppo", g.id)}>{g.nome}</option>)}</optgroup>}
          <optgroup label="PG">{mondo.pg.map((p) => <option key={p.id} value={chiave("pg", p.id)}>{p.nome}</option>)}</optgroup>
        </select>
        <select className="input" aria-label="Conosce" value={conosce} disabled={busy} onChange={(e) => setConosce(e.target.value)}>
          <option value="si">conosce</option><option value="no">non conosce</option>
        </select>
        <button type="submit" className="btn tv-mini" disabled={busy || !chi}>Aggiungi</button>
      </form>
    </Win>
  );
}

/* ---------------- offerta da un PNG (D509) ---------------- */
const STATO_OFFERTA: Record<string, string> = { aperta: "gold", accettata: "good", rifiutata: "bad", ritirata: "muted" };

/** D509: il Master offre la missione a un PG da parte di un PNG. Il giocatore la trova fra le «Offerte» con chi la
 *  offre, e la accetta (come «Me la prendo») o la rifiuta; qui si vede com'è andata, e si offre di nuovo. */
function OffriDaPng({ m, mondo, onMissione }: { m: Missione; mondo: Mondo; onMissione: (m: Missione) => void }) {
  const toast = useToast();
  const { busy, run } = useAzione();
  const [pg, setPg] = useState("");
  const [npc, setNpc] = useState("");
  const [nota, setNota] = useState("");
  const righe = m.offerte_png ?? [];
  async function offri(e: React.FormEvent) {
    e.preventDefault();
    if (!pg || !npc) return;
    const r = await run(() => missioniApi.offriDaPng(m.id, { a_pg_id: Number(pg), da_npc_id: Number(npc), nota: nota.trim() }));
    if (r) {
      toast("MISSIONI", [`«${m.titolo}» offerta a ${mondo.pg.find((x) => x.id === Number(pg))?.nome ?? "il PG"}.`, "La trova fra le sue Offerte: la accetta o la rifiuta."], { gold: true });
      setNota(""); onMissione(r);
    }
  }
  async function ritira(id: number) {
    const r = await run(() => missioniApi.decidiOffertaPng(id, "ritira"));
    if (r) { const x = await run(() => missioniApi.dettaglio(m.id)); if (x) onMissione(x); }
  }
  return (
    <Win title="Offerta da un PNG" className="mi-sez" right={<span className="chip muted" title="Finché l'offerta è aperta il PG conosce la missione">fra le Offerte del PG</span>}>
      {righe.length === 0 ? <p className="small muted">Nessuna offerta: la missione arriva al PG da parte di un PNG, con «Accetta» e «Rifiuta».</p> : (
        <ul className="mi-con scroll-y">
          {righe.map((o) => (
            <li key={o.id} title={[o.nota, o.decisa_at ? `Decisa il ${new Date(o.decisa_at).toLocaleString("it-IT")}` : ""].filter(Boolean).join("\n") || undefined}>
              <span className={`chip ${STATO_OFFERTA[o.stato] ?? "muted"}`}>{o.stato}</span>
              <span className="small"><b>{nomeEntita(o.da)}</b> → {nomeEntita(o.a)}{o.ora != null ? <span className="xs muted"> · {testoOrologio(o.ora)}</span> : null}</span>
              {o.stato === "aperta" && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => ritira(o.id)}>Ritira</button>}
              {(o.stato === "rifiutata" || o.stato === "ritirata") && o.a.id != null && o.da.id != null && !righe.some((x) => x.stato === "aperta" && x.a.id === o.a.id) &&
                <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={async () => {
                  const r = await run(() => missioniApi.offriDaPng(m.id, { a_pg_id: o.a.id as number, da_npc_id: o.da.id as number, nota: o.nota }));
                  if (r) onMissione(r);
                }}>Offri di nuovo</button>}
            </li>
          ))}
        </ul>
      )}
      <form className="mi-con-n" onSubmit={offri}>
        <select className="input" aria-label="A quale PG" value={pg} disabled={busy} onChange={(e) => setPg(e.target.value)}>
          <option value="">A quale PG…</option>
          {mondo.pg.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
        </select>
        <select className="input" aria-label="Da parte di quale PNG" value={npc} disabled={busy} onChange={(e) => setNpc(e.target.value)}>
          <option value="">Da parte di…</option>
          {mondo.npc.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
        </select>
        <input className="input" maxLength={300} value={nota} disabled={busy} placeholder="Che cosa dice (facoltativo)" aria-label="Nota dell'offerta" onChange={(e) => setNota(e.target.value)} />
        <button type="submit" className="btn tv-mini" disabled={busy || !pg || !npc}>Offri</button>
      </form>
    </Win>
  );
}

/* ---------------- la storia ---------------- */
/** D263: le partecipazioni chiuse di missioni eliminate, con il titolo e i nomi di allora. */
function Storico({ storico }: { storico: Partecipazione[] }) {
  return (
    <Win title="Storia" right={<span className="chip muted" title="Partecipazioni chiuse di missioni eliminate">{storico.length}</span>}>
      <ul className="mi-con scroll-y">
        {storico.map((p) => (
          <li key={p.id} title={p.resoconto ? `Obiettivi fatti ${p.resoconto.obiettivi_fatti.length} di ${p.resoconto.obiettivi} · incassano ${p.resoconto.incassano.map((x) => x.nome).join(", ") || "nessuno"}` : undefined}>
            <span className="small"><b>{p.missione_titolo}</b> · {nomeEntita(p.titolare)}{p.finale_raggiunto ? ` · ${p.finale_raggiunto.titolo}` : ""}</span>
          </li>
        ))}
      </ul>
    </Win>
  );
}

