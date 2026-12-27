/* Area Master · «Il tempo passa»: fuori dagli scontri il Master sceglie chi, per quanto e facendo cosa (D15).
   Il server applica le rigenerazioni del contesto scelto e fa scalare le durate degli status, in qualsiasi contesto
   (i numeri sono suoi); qui si scelgono solo i tre dati.
   Il dettaglio delle regole di ogni contesto sta nel tooltip, per tenere il pannello su poche righe. */
import { useEffect, useMemo, useState } from "react";
import { secondiUnita, turnoSecondi } from "../lib/vocabolari";
import { errorText } from "../api/client";
import { tempoApi, type Contesto, type PortatoreTempo, type TempoEsito } from "../api/tempo";
import { orologioApi } from "../api/missioni";
import { useAppData } from "../auth/AppData";
import { n, nDelta, nRes } from "../lib/format";
import { testoOrologio } from "../lib/missioni";
import { studioApi, type StudioAperto } from "../api/studio";
import { InlineError } from "./Status";
import { RigaAperto } from "./StudioBox";
import { useToast } from "./Toast";
import { ViaggioProposta } from "./ViaggioProposta";
import { Win } from "./Win";

/** Le unità del modulo: il secondo, e le altre dal server (D524). */
const UNITA = (): { key: string; label: string; secondi: number }[] => [
  { key: "min", label: "minuti", secondi: secondiUnita("minuti") },
  { key: "h", label: "ore", secondi: secondiUnita("ore") },
  { key: "g", label: "giorni", secondi: secondiUnita("giorni") },
  { key: "s", label: "secondi", secondi: 1 },
];

/** «ogni 60 s» → «al minuto»: come lo dice la scheda. */
function ogni(secondi: number, turno: number): string {
  if (secondi === turno) return "a turno";
  if (secondi === secondiUnita("minuti")) return "al minuto";
  if (secondi === secondiUnita("ore")) return "all'ora";
  return `ogni ${n(secondi)} s`;
}

function regole(c: Contesto, turno: number): string {
  if (!c.rigenerazioni.length) return "In questo contesto nessuna risorsa si rigenera.";
  return c.rigenerazioni.map((r) => `${r.risorsa}: ${r.formula} ${ogni(r.ogni_secondi, turno)}`).join("\n");
}

export function TempoWin() {
  const { chars, refreshChars } = useAppData();
  const toast = useToast();
  const [contesti, setContesti] = useState<Contesto[] | null>(null);
  const [turno, setTurno] = useState(turnoSecondi);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [ctx, setCtx] = useState<number | null>(null);
  const [chi, setChi] = useState<Set<number>>(new Set());
  // D15, D29, D125: PNG ed esemplari di creature del gruppo, per cui il tempo passa per la stessa via
  const [altri, setAltri] = useState<PortatoreTempo[]>([]);
  const [altriScelti, setAltriScelti] = useState<Set<string>>(new Set());
  const [quanto, setQuanto] = useState("1");
  const [unita, setUnita] = useState("h");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [esito, setEsito] = useState<TempoEsito | null>(null);
  // D268: di partenza si muove anche l'orologio della campagna; tolto, il tempo passa solo per chi è scelto
  const [orologio, setOrologio] = useState(true);
  // D504: l'ora del mondo da cui si parte, sempre in vista (null finché non arriva)
  const [ora, setOra] = useState<number | null>(null);
  // D510: chi è al tavolo (dalla sessione, o chi conta nel tempo): la scelta di partenza, da riprendere con «Al tavolo»
  const [proposti, setProposti] = useState<number[]>([]);
  const [origine, setOrigine] = useState<"sessione" | "conta" | null>(null);
  // D719: chi ha un oggetto aperto: per loro questo tempo conta come studio
  const [studiano, setStudiano] = useState<StudioAperto[]>([]);
  const rileggiStudio = () => tempoApi.contesti().then((r) => setStudiano(r.studiano)).catch(() => { /* resta l'elenco di prima */ });

  useEffect(() => {
    let alive = true;
    tempoApi.contesti()
      .then((r) => {
        if (!alive) return;
        setContesti(r.contesti); setTurno(r.turno_secondi); setStudiano(r.studiano);
        // di partenza il primo contesto che non è quello del turno di scontro: qui il tempo passa fuori dagli scontri
        setCtx((r.contesti.find((c) => !c.turno_scontro) ?? r.contesti[0])?.id ?? null);
        // D125, D510: si propongono i PG al tavolo; il Master aggiunge e toglie gli altri
        setProposti(r.proposti ?? []); setOrigine(r.proposti_origine ?? null);
        if (r.proposti?.length) setChi((prev) => (prev.size ? prev : new Set(r.proposti)));
        const fuori = (r.portatori_proposti ?? []).filter((p) => p.tipo !== "pg");
        setAltri(fuori); setAltriScelti(new Set(fuori.map((p) => `${p.tipo}:${p.id}`)));
      })
      .catch((e) => { if (alive) setLoadErr(errorText(e)); });
    orologioApi.leggi().then((o) => { if (alive) setOra(o.ora_gioco); }).catch(() => { /* resta senza */ });
    return () => { alive = false; };
  }, []);

  const list = useMemo(() => (chars ?? []).slice().sort((a, b) => a.name.localeCompare(b.name, "it")), [chars]);
  const scelto = contesti?.find((c) => c.id === ctx) ?? null;
  const secondi = Math.round(Number(quanto) * (UNITA().find((u) => u.key === unita)?.secondi ?? 1));
  const valido = Number.isFinite(secondi) && secondi > 0 && chi.size + altriScelti.size > 0 && ctx != null;
  const tutti = list.length > 0 && chi.size === list.length;
  const alTavolo = proposti.length === chi.size && proposti.every((id) => chi.has(id));
  const perche = origine === "sessione" ? "i PG presenti nella sessione in corso"
    : "i PG del gruppo che contano nel tempo (la sessione non dice chi è al tavolo)";

  function toggle(id: number) {
    setChi((prev) => { const s = new Set(prev); if (s.has(id)) s.delete(id); else s.add(id); return s; });
  }

  async function chiudiStudio(a: StudioAperto) {
    setBusy(true); setError(null);
    try {
      const r = await studioApi.chiudi(a.portatore.id);
      toast("STUDIO", [`${a.portatore.nome} chiude «${a.oggetto}».`, ...r.note]);
      await rileggiStudio(); refreshChars();
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }

  async function avanza() {
    if (!valido || ctx == null) return;
    setBusy(true); setError(null);
    try {
      const out = await tempoApi.avanza([...chi], secondi, ctx,
        altri.filter((p) => altriScelti.has(`${p.tipo}:${p.id}`)).map((p) => ({ tipo: p.tipo, id: p.id })), orologio);
      setEsito(out);
      if (out.ora_gioco != null) setOra(out.ora_gioco);
      const mossi = out.personaggi.filter((p) => Object.keys(p.recuperato).length).length;
      const a_terra = out.personaggi.filter((p) => p.a_terra).map((p) => p.name);
      rileggiStudio();
      if (out.fermata) toast("STUDIO", [out.fermata.testo], { bad: true });
      toast("SISTEMA", [`Il tempo passa per ${n(out.personaggi.length)} ${out.personaggi.length === 1 ? "portatore" : "portatori"} (${out.contesto.nome}).`,
        mossi === 1 ? "Uno ha recuperato risorse." : mossi ? `${n(mossi)} hanno recuperato risorse.` : "Nessuna risorsa da recuperare.",
        ...(a_terra.length ? [`HP a zero: ${a_terra.join(", ")}.`] : []),
        ...(out.inneschi?.length ? [`${out.inneschi.length === 1 ? "Un innesco è scattato" : `${n(out.inneschi.length)} inneschi sono scattati`}: aspettano te.`] : []),
        orologio ? (out.ora_gioco != null ? `Orologio del mondo: ${testoOrologio(out.ora_gioco)}.` : "") : "L'orologio del mondo resta dov'era."].filter(Boolean), { gold: true });
      refreshChars();
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <Win title="Il tempo passa" right={<>
      {ora != null && <span className="xs muted" title="L'orologio del mondo adesso: da qui parte il tempo che passa (D504)">Adesso: {testoOrologio(ora)}</span>}
      <span className="chip muted" title="Negli scontri il tempo passa da solo, a ogni fine turno">fuori dagli scontri</span>
    </>}>
      {loadErr ? <InlineError message={loadErr} /> : !contesti ? <p className="small muted">Caricamento…</p> : (
        <div className="stack" style={{ gap: 10 }}>
          <div className="ms-tempo-chi" role="group" aria-label="Per chi passa il tempo">
            <button type="button" className="btn ghost tv-mini" onClick={() => setChi(tutti ? new Set() : new Set(list.map((c) => c.id)))}>
              {tutti ? "Nessuno" : "Tutti"}
            </button>
            {proposti.length > 0 && (
              <button type="button" className="btn ghost tv-mini" disabled={alTavolo} onClick={() => setChi(new Set(proposti))}
                title={`Di nuovo la scelta di partenza: ${perche} (D510)`}>Al tavolo</button>
            )}
            {list.map((c) => (
              <label key={c.id} className={`chip ${chi.has(c.id) ? "violet" : "muted"} ms-tempo-pg`} title={`${c.name} · Lv ${n(c.level)} · HP ${nRes(c.hp)} / ${n(c.hp_max)} · ${chi.has(c.id) ? "il tempo passa per lui (clic: togli)" : "escluso (clic: includi)"}`}>
                <input type="checkbox" className="sr-only" aria-label={c.name} checked={chi.has(c.id)} onChange={() => toggle(c.id)} />
                {/* D504: acceso o spento si legge, non solo dal colore */}
                <span aria-hidden="true">{chi.has(c.id) ? "✓ " : "○ "}</span>{c.name}
              </label>
            ))}
            {altri.map((p) => {
              const k = `${p.tipo}:${p.id}`;
              return (
                <label key={k} className={`chip ${altriScelti.has(k) ? "violet" : "muted"} ms-tempo-pg`} title={`${p.tipo === "npc" ? "PNG" : "Creatura"} del gruppo`}>
                  <input type="checkbox" className="sr-only" aria-label={p.nome} checked={altriScelti.has(k)}
                    onChange={() => setAltriScelti((s) => { const x = new Set(s); if (x.has(k)) x.delete(k); else x.add(k); return x; })} />
                  <span aria-hidden="true">{altriScelti.has(k) ? "✓ " : "○ "}</span>{p.nome}
                </label>
              );
            })}
            {!list.length && !altri.length && <span className="small muted">Nessun personaggio nella campagna.</span>}
          </div>
          <div className="ms-tempo-row">
            <div className="field ms-tempo-num">
              <label className="label" htmlFor="ms-tempo-q">Quanto</label>
              <input className="input num" id="ms-tempo-q" type="number" min={1} inputMode="numeric" value={quanto} onChange={(e) => setQuanto(e.target.value)} />
            </div>
            <div className="field">
              <label className="label" htmlFor="ms-tempo-u">Unità</label>
              <select className="input" id="ms-tempo-u" value={unita} onChange={(e) => setUnita(e.target.value)}>
                {UNITA().map((u) => <option key={u.key} value={u.key}>{u.label}</option>)}
              </select>
            </div>
            <div className="field ms-tempo-ctx">
              <label className="label" htmlFor="ms-tempo-c">Facendo cosa</label>
              <select className="input" id="ms-tempo-c" value={ctx ?? ""} title={scelto ? regole(scelto, turno) : undefined}
                onChange={(e) => setCtx(Number(e.target.value))}>
                {contesti.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
              </select>
            </div>
            <label className="small row" title="Di partenza il tempo passa anche per il mondo (l'orologio della campagna e le scadenze delle missioni). Tolto, passa solo per chi è scelto: uno dorme mentre gli altri combattono">
              <input type="checkbox" checked={orologio} onChange={(e) => setOrologio(e.target.checked)} /> muove anche l'orologio del mondo</label>
            <button type="button" className="btn primary" disabled={busy || !valido} onClick={avanza}
              title={chi.size ? undefined : "Scegli almeno un personaggio"}>{busy ? "Passa…" : "Fai passare il tempo"}</button>
          </div>
          {studiano.length > 0 && (
            <div className="stack scroll-y" role="group" aria-label="Chi sta studiando" title="Il tempo che passa per loro conta come studio" style={{ gap: 4, ["--scroll-max" as string]: "120px" }}>
              {studiano.map((a) => <RigaAperto key={`${a.portatore.tipo}:${a.portatore.id}`} a={a} nome={a.portatore.nome} busy={busy} onChiudi={() => chiudiStudio(a)} />)}
            </div>
          )}
          {esito?.fermata && <p className="small bad" role="status">{esito.fermata.testo}</p>}
          <ViaggioProposta disabled={busy} onOre={(h) => { setQuanto(String(h)); setUnita("h"); }} />
          {scelto && (
            <p className="footnote" title={regole(scelto, turno)}>
              {scelto.rigenerazioni.length
                ? <>Si rigenerano: {Array.from(new Set(scelto.rigenerazioni.map((r) => r.risorsa))).join(", ")} (passa sopra per le regole). Mai oltre il massimo.</>
                : "In questo contesto nessuna risorsa si rigenera."}
              {" "}Status a tempo e ricariche scalano comunque; veleni, emorragie e rigenerazioni agiscono a ogni turno che passa.
            </p>
          )}
          {error && <InlineError message={error} />}
          {esito && (
            <ul className="lu-list ms-tempo-out scroll-y" aria-label="Cosa è stato recuperato">
              {/* prima chi ha recuperato qualcosa */}
              {esito.personaggi.slice().sort((a, b) => Object.keys(b.recuperato).length - Object.keys(a.recuperato).length).map((p) => {
                const voci = Object.entries(p.recuperato);
                const scaduti = p.scaduti ?? [];
                const pronte = p.pronte ?? [];
                const scatti = (p.scatti ?? []).filter((x) => x.hp);
                const inneschi = p.registro ?? [];
                return (
                  <li key={`${p.tipo ?? "pg"}:${p.id}`} title={Object.keys(p.maxes).map((k) => `${k.toUpperCase()} ${nRes(p.resources[k])} / ${n(p.maxes[k])}`).join(" · ")}>
                    <b>{p.name}</b>
                    <span className="small">{voci.length ? voci.map(([k, v]) => `${k.toUpperCase()} ${nDelta(v)}`).join(", ") : <span className="muted">nulla da recuperare</span>}</span>
                    {scatti.length > 0 && (
                      <span className="small" title={"Danni e cure a turno: agiscono una volta per ogni turno trascorso, fino alla scadenza\n"
                        + scatti.map((x) => `${x.nome}: ${n(x.scatti)} ${x.scatti === 1 ? "scatto" : "scatti"}${x.nascosto ? " (nascosto al giocatore)" : ""}`).join("\n")}>
                        {scatti.map((x) => `${x.nome} ${nDelta(x.hp)} HP`).join(", ")}
                      </span>
                    )}
                    {p.a_terra && <span className="chip bad" title="Gli HP sono arrivati a zero mentre il tempo passava">HP a zero</span>}
                    {scaduti.length > 0 && <span className="small" title="Status terminati mentre il tempo passava">terminati: {scaduti.join(", ")}</span>}
                    {pronte.length > 0 && <span className="small" title="Abilità la cui ricarica è finita mentre il tempo passava">di nuovo pronte: {pronte.join(", ")}</span>}
                    {/* D214: ciò che hanno fatto gli inneschi delle passive; il dettaglio nel tooltip */}
                    {inneschi.length > 0 && (
                      <span className="small" title={"Inneschi delle passive mentre il tempo passava\n" + inneschi.join("\n")}>
                        inneschi: {inneschi.length === 1 ? inneschi[0] : `${n(inneschi.length)} righe`}
                      </span>
                    )}
                  </li>
                );
              })}
              {/* D358: gli inneschi scattati in questo passo; si registrano dove stanno (Regni, Reputazione) */}
              {(esito.inneschi ?? []).length > 0 && (
                <li title={"Inneschi scattati: si registrano in Campagna → Regni o in Reputazione\n" + (esito.inneschi ?? []).map((x) => x.avviso).join("\n")}>
                  <b>Inneschi</b>
                  <span className="small">{(esito.inneschi ?? []).length === 1 ? esito.inneschi![0].avviso : `${n((esito.inneschi ?? []).length)} scattati`}</span>
                </li>
              )}
            </ul>
          )}
        </div>
      )}
    </Win>
  );
}
