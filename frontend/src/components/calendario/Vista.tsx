/* La vista del calendario (D379, D382, D383; studio del calendario, passo 4): mese, settimana o agenda come in
   Teams, sulla lettura unica `/api/calendario`. Il cursore sull'adesso; i conti alla rovescia in tempo di gioco; le
   voci che durano e sono cominciate prima sopra la griglia. Il Master vede tutto o guarda come un PG; il giocatore
   guarda con un suo PG. Un clic su una voce ne apre il dettaglio (gli eventi si cambiano da lì), un clic su un giorno
   lo sceglie, «Nuovo evento» apre la maschera su quel giorno. La disposizione è di lib/vistaCalendario.ts. */
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { calendarioApi, type LetturaCalendario as Lettura, type GenereVoce, type VoceCalendario } from "../../api/calendario";
import { economiaApi } from "../../api/economia";
import { inneschiApi, type Innesco } from "../../api/inneschi";
import { regniApi } from "../../api/regni";
import { useAppData } from "../../auth/AppData";
import { calendari, principale, righeDate, type Calendario } from "../../lib/calendario";
import { testoDurata } from "../../lib/regniMaster";
import {
  NOMI_GENERE, chiaveGiorno, disponi, finestra, fraQuanto, giornoDi, giorniDi, griglia, hhmm, limiti, nomeGiorno, sposta,
  stessoGiorno, titolo, type Giorno, type Modo, type NelGiorno,
} from "../../lib/vistaCalendario";
import { InlineError, Loading } from "../Status";
import { RivelaA } from "../visione/RivelaA";
import { EsitoRoutine } from "./EsitoRoutine";
import { ConcessioniEvento, EventoGiocatore, EventoMaster, LuoghiEvento, type Scelta } from "./Eventi";
import "../../styles/calendario.css";
import { conferma } from "../../lib/conferma";

const MODI: [Modo, string][] = [["mese", "Mese"], ["settimana", "Settimana"], ["agenda", "Agenda"]];
const GENERI = Object.keys(NOMI_GENERE) as GenereVoce[];

/** Il dettaglio al passaggio di una voce: il testo, quando in tutti i calendari, lo stato, chi tocca. */
export function dettaglio(v: VoceCalendario, adesso: number): string {
  return [
    `${NOMI_GENERE[v.genere]}: ${v.testo}`,
    ...righeDate(v.ora),
    v.fine != null ? `Fino a: ${v.data_fine?.testo ?? ""} (${testoDurata(v.fine - v.ora, "")})` : v.quando === "in_corso" ? "In corso, senza fine" : "",
    v.quando === "in_corso" ? "In corso" : fraQuanto(v.ora, adesso),
    v.stato ? `Stato: ${v.stato}` : "",
    v.entita.length ? `Tocca: ${v.entita.map((e) => e.nome).join(", ")}` : "",
  ].filter(Boolean).join("\n");
}

function Pillola({ c, x, adesso, scelta, onApri, mostraOra = true }: {
  c: Calendario; x: NelGiorno | { voce: VoceCalendario; come: "in_corso" }; adesso: number; scelta: boolean; onApri: (v: VoceCalendario) => void;
  mostraOra?: boolean;
}) {
  const v = x.voce;
  const ora = x.come === "finisce" ? v.fine! : v.ora;
  const segno = x.come === "inizia" ? "▸ " : x.come === "finisce" ? "◂ " : "";
  return (
    <button type="button" className={`cl-voce g-${v.genere} q-${v.quando}${scelta ? " scelta" : ""}`} title={dettaglio(v, adesso)}
      onClick={(e) => { e.stopPropagation(); onApri(v); }}>
      {mostraOra && x.come !== "in_corso" && <span className="cl-ora mono">{hhmm(c, ora)}</span>}
      <span className="cl-testo">{segno}{v.testo}</span>
    </button>
  );
}

export function VistaCalendario({ master, pgIniziale, nuovoDi, onNuovoAperto }: {
  master: boolean; pgIniziale?: number | null; nuovoDi?: string | null; onNuovoAperto?: () => void;
}) {
  const { chars, versioneCalendari } = useAppData();
  const [calId, setCalId] = useState<number | null>(null);
  const cal: Calendario | null = useMemo(() => (versioneCalendari >= 0 ? calendari().find((c) => c.id === calId) ?? principale() : null),
    [calId, versioneCalendari]);
  const [modo, setModo] = useState<Modo>("mese");
  const [cursore, setCursore] = useState<Giorno | null>(null);
  const [pgId, setPgId] = useState<number | null>(pgIniziale ?? null);
  const [generi, setGeneri] = useState<GenereVoce[]>([]);
  const [lettura, setLettura] = useState<Lettura | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [aperta, setAperta] = useState<VoceCalendario | null>(null);
  const [modulo, setModulo] = useState<{ evento: Innesco | null; ora: number; chi?: string } | null>(null);
  const [eventi, setEventi] = useState<Innesco[]>([]);  // gli eventi che chi guarda può cambiare
  const [organizzazioni, setOrganizzazioni] = useState<Scelta[]>([]);
  const [luoghi, setLuoghi] = useState<Scelta[]>([]);  // D641: un evento può essere di un luogo
  const [nonce, setNonce] = useState(0);

  const pg: Scelta[] = useMemo(() => (chars ?? []).map((c) => ({ id: c.id, nome: c.name })), [chars]);
  // il giocatore guarda sempre con un suo PG (il primo, se non sceglie)
  const pgVista = master ? pgId : (pgId ?? pg[0]?.id ?? null);

  // il cursore parte dall'adesso
  useEffect(() => {
    if (cursore || !cal) return;
    calendarioApi.leggi({ da: 0, a: 0 }).then((l) => setCursore(giornoDi(cal, l.adesso.secondi))).catch((e) => setErr(errorText(e)));
  }, [cal, cursore]);

  const giorni = useMemo(() => (cal && cursore ? giorniDi(cal, modo, cursore) : []), [cal, modo, cursore]);
  const win = useMemo(() => (cal ? finestra(cal, giorni) : null), [cal, giorni]);

  const carica = useCallback(async () => {
    if (!win) return;
    try {
      setLettura(await calendarioApi.leggi({ da: win.da, a: win.a, pg_id: pgVista ?? undefined, generi: generi.length ? generi : undefined }));
      setErr(null);
    } catch (e) { setErr(errorText(e)); }
  }, [win, pgVista, generi]);
  useEffect(() => { carica(); }, [carica, nonce]);

  useEffect(() => {
    const p = master ? inneschiApi.elenco({ azione: "evento" }).then((r) => r.inneschi) : calendarioApi.eventi();
    p.then(setEventi).catch(() => setEventi([]));
  }, [master, nonce]);
  useEffect(() => {
    if (master) regniApi.elenco().then((r) => setOrganizzazioni(r.filter((x) => !x.archiviato).map((x) => ({ id: x.id, nome: x.nome })))).catch(() => undefined);
    if (master) economiaApi.luoghi().then((r) => setLuoghi(r.map((x) => ({ id: x.id, nome: x.nome })))).catch(() => undefined);
  }, [master]);

  const adesso = lettura?.adesso.secondi ?? 0;
  const oggi = cal && lettura ? giornoDi(cal, adesso) : null;
  const { perGiorno, in_corso } = useMemo(() => (cal && lettura ? disponi(cal, giorni, lettura.voci) : { perGiorno: new Map<string, NelGiorno[]>(), in_corso: [] }),
    [cal, giorni, lettura]);
  const eventoDi = (v: VoceCalendario): Innesco | null =>
    v.genere === "evento" && v.dato.tipo === "innesco" ? eventi.find((i) => i.id === v.dato.id) ?? null : null;

  // un'altra pagina chiede un evento nuovo di qualcuno (`?nuovo=`): la maschera si apre una volta, su adesso
  const pronto = cal != null && cursore != null && lettura != null;
  useEffect(() => {
    if (!nuovoDi || !pronto) return;
    setAperta(null); setModulo({ evento: null, ora: adesso, chi: nuovoDi }); onNuovoAperto?.();
  }, [nuovoDi, pronto]);  // eslint-disable-line react-hooks/exhaustive-deps

  if (!cal) return <p className="small muted">Nessun calendario: il Master li crea in Catalogo → Calendari.</p>;
  if (!cursore) return err ? <InlineError message={err} /> : <Loading />;

  const fatto = () => { setModulo(null); setAperta(null); setNonce((n) => n + 1); };
  const nuovo = () => { const l = limiti(cal, cursore); setAperta(null); setModulo({ evento: null, ora: Math.max(l?.da ?? adesso, 0) + (l ? 8 * 3600 : 0) }); };
  const scegli = (g: Giorno) => { setCursore(g); };

  async function elimina(i: Innesco) {
    if (!await conferma(`Eliminare l'evento «${i.testo}»?`)) return;
    try {
      if (master) await inneschiApi.elimina(i.id); else await calendarioApi.eliminaEvento(i.id);
      fatto();
    } catch (e) { setErr(errorText(e)); }
  }

  const testata = (
    <div className="cl-barra">
      <div className="cl-modi" role="tablist" aria-label="Vista">
        {MODI.map(([k, nome]) => <button key={k} type="button" role="tab" aria-selected={modo === k} className={`btn ghost${modo === k ? " on" : ""}`} onClick={() => setModo(k)}>{nome}</button>)}
      </div>
      <div className="cl-nav">
        <button type="button" className="btn ghost" aria-label="Prima" onClick={() => setCursore(sposta(cal, modo, cursore, -1))}>‹</button>
        <button type="button" className="btn ghost" onClick={() => oggi && setCursore(oggi)} title="Torna all'adesso">Adesso</button>
        <button type="button" className="btn ghost" aria-label="Dopo" onClick={() => setCursore(sposta(cal, modo, cursore, 1))}>›</button>
        <strong className="cl-titolo">{titolo(cal, modo, cursore)}</strong>
      </div>
      <span className="spacer" />
      {calendari().length > 1 && (
        <select className="input cl-sel" aria-label="Calendario" value={cal.id} onChange={(e) => setCalId(Number(e.target.value))}>
          {calendari().map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
        </select>
      )}
      {(master || pg.length > 1) && (
        <select className="input cl-sel" aria-label="Guarda come" value={pgVista ?? ""} onChange={(e) => setPgId(e.target.value ? Number(e.target.value) : null)}
          title={master ? "Il Master vede tutto, o ciò che sa un PG" : "Ciò che sa il PG"}>
          {master && <option value="">Tutto (Master)</option>}
          {pg.map((p) => <option key={p.id} value={p.id}>{master ? `Come ${p.nome}` : p.nome}</option>)}
        </select>
      )}
      <button type="button" className="btn gold" onClick={nuovo}>Nuovo evento</button>
    </div>
  );

  const filtri = (
    <div className="cl-filtri" aria-label="Generi">
      {GENERI.map((g) => {
        const on = generi.includes(g);
        return <button key={g} type="button" className={`chip cl-g g-${g}${on ? " on" : ""}`} aria-pressed={on}
          onClick={() => setGeneri((xs) => (on ? xs.filter((x) => x !== g) : [...xs, g]))}>{NOMI_GENERE[g]}</button>;
      })}
      {generi.length > 0 && <button type="button" className="btn ghost xs" onClick={() => setGeneri([])}>Tutti</button>}
    </div>
  );

  const sopra = in_corso.length > 0 && (
    <div className="cl-incorso" aria-label="In corso in questo periodo">
      <span className="small muted">In corso:</span>
      {in_corso.map((v) => <Pillola c={cal} key={v.chiave} x={{ voce: v, come: "in_corso" }} adesso={adesso} scelta={aperta?.chiave === v.chiave} onApri={setAperta} />)}
    </div>
  );

  const cella = (g: Giorno, max: number) => {
    const xs = perGiorno.get(chiaveGiorno(g)) ?? [];
    const l = limiti(cal, g);
    const cls = `cl-giorno${oggi && stessoGiorno(g, oggi) ? " oggi" : ""}${stessoGiorno(g, cursore) ? " cursore" : ""}${l ? "" : " fuori"}`;
    return (
      <div key={chiaveGiorno(g)} className={cls} role="gridcell" onClick={() => scegli(g)} onDoubleClick={() => { scegli(g); nuovo(); }}
        title={l ? undefined : "Prima dell'apertura dell'MMO"}>
        <div className="cl-num"><span>{g.giorno}</span>{modo === "settimana" && nomeGiorno(cal, g) && <span className="xs muted">{nomeGiorno(cal, g)}</span>}</div>
        <div className="cl-voci">
          {xs.slice(0, max).map((x) => <Pillola c={cal} key={`${x.voce.chiave}:${x.come}`} x={x} adesso={adesso} scelta={aperta?.chiave === x.voce.chiave} onApri={setAperta} />)}
          {xs.length > max && <button type="button" className="cl-altre xs muted" title={xs.slice(max).map((x) => x.voce.testo).join("\n")}
            onClick={(e) => { e.stopPropagation(); scegli(g); setModo("agenda"); }}>+{xs.length - max} altre</button>}
        </div>
      </div>
    );
  };

  const corpo = modo === "mese" ? (
    <div className="cl-mese" role="grid" style={{ ["--cl-col" as string]: String(cal.settimana.length || 7) }}>
      {cal.settimana.length > 0 && <div className="cl-sett" role="row">{cal.settimana.map((s) => <span key={s.id} className="xs muted">{s.nome}</span>)}</div>}
      {griglia(cal, cursore.anno, cursore.mese).map((riga, i) => (
        <div key={i} className="cl-riga-mese" role="row">
          {riga.map((g, j) => (g ? cella(g, 3) : <div key={`v${j}`} className="cl-giorno vuoto" />))}
        </div>
      ))}
    </div>
  ) : modo === "settimana" ? (
    <div className="cl-settimana" role="grid" style={{ ["--cl-col" as string]: String(giorni.length) }}>
      <div className="cl-riga-mese" role="row">{giorni.map((g) => cella(g, 40))}</div>
    </div>
  ) : (
    <div className="cl-agenda">
      {giorni.filter((g) => (perGiorno.get(chiaveGiorno(g)) ?? []).length || (oggi && stessoGiorno(g, oggi))).map((g) => (
        <section key={chiaveGiorno(g)} className={`cl-ag-giorno${oggi && stessoGiorno(g, oggi) ? " oggi" : ""}`}>
          <h4 className="cl-ag-data" onClick={() => scegli(g)}>{nomeGiorno(cal, g)} {g.giorno} {cal.mesi[g.mese].nome} {g.anno}
            {oggi && stessoGiorno(g, oggi) && <span className="chip gold xs">adesso</span>}</h4>
          {(perGiorno.get(chiaveGiorno(g)) ?? []).map((x) => (
            <div key={`${x.voce.chiave}:${x.come}`} className="cl-ag-riga">
              <Pillola c={cal} x={x} adesso={adesso} scelta={aperta?.chiave === x.voce.chiave} onApri={setAperta} />
              <span className="xs muted cl-ag-quando">{x.voce.quando === "in_corso" ? "in corso" : fraQuanto(x.come === "finisce" ? x.voce.fine! : x.voce.ora, adesso)}</span>
            </div>
          ))}
        </section>
      ))}
      {!lettura?.voci.length && <p className="small muted">Niente in questi {giorni.length} giorni.</p>}
    </div>
  );

  const ev = aperta ? eventoDi(aperta) : null;
  const lato = modulo ? (
    <aside className="win cl-lato">
      <header className="win-h">{modulo.evento ? "Cambia l'evento" : "Nuovo evento"}</header>
      <div className="win-b">
        {master
          ? <EventoMaster key={modulo.evento?.id ?? `n${modulo.ora}`} evento={modulo.evento} ora={modulo.ora} pg={pg} organizzazioni={organizzazioni} luoghi={luoghi} chiIniziale={modulo.chi} onFatto={fatto} onAnnulla={() => setModulo(null)} />
          : <EventoGiocatore key={modulo.evento?.id ?? `n${modulo.ora}`} evento={modulo.evento} ora={modulo.ora} pg={pg} pgId={pgVista} onFatto={fatto} onAnnulla={() => setModulo(null)} />}
      </div>
    </aside>
  ) : aperta ? (
    <aside className="win cl-lato">
      <header className="win-h">{NOMI_GENERE[aperta.genere]}<span className="spacer" /><button type="button" className="btn ghost xs" aria-label="Chiudi" onClick={() => setAperta(null)}>×</button></header>
      <div className="win-b cl-dett">
        <p>{aperta.testo}</p>
        <p className="small">{aperta.data.testo}{aperta.data_fine ? ` → ${aperta.data_fine.testo}` : ""}</p>
        {aperta.data.date.length > 1 && <ul className="cl-date xs muted">{aperta.data.date.slice(1).map((d) => <li key={d.calendario_id}>{calendari().find((c) => c.id === d.calendario_id)?.nome}: {d.testo}</li>)}</ul>}
        <p className="small muted">{aperta.quando === "in_corso" ? "In corso" : fraQuanto(aperta.ora, adesso)}{aperta.stato ? ` · ${aperta.stato}` : ""}</p>
        {aperta.entita.length > 0 && <p className="small">Tocca: {aperta.entita.map((e) => e.nome).join(", ")}</p>}
        {aperta.esito && <EsitoRoutine e={aperta.esito} />}
        {ev && (
          <p className="small muted">
            {ev.ogni_s ? `Ogni ${testoDurata(ev.ogni_s, "")}. ` : ""}{ev.pubblico ? "Pubblico. " : ""}{master && ev.avvisa ? "Ti avvisa. " : ""}
          </p>
        )}
        {master && ev && <ConcessioniEvento key={`ce${ev.id}`} evento={ev} onFatto={() => setNonce((n) => n + 1)} />}
        {master && ev && <LuoghiEvento key={`le${ev.id}`} evento={ev} onFatto={() => setNonce((n) => n + 1)} />}
        <div className="cl-azioni">
          {ev && <button type="button" className="btn" onClick={() => setModulo({ evento: ev, ora: ev.prossima_ora })}>Cambia</button>}
          {ev && <button type="button" className="btn ghost" onClick={() => elimina(ev)}>Elimina</button>}
          {master && aperta.genere === "routine" && aperta.dato.tipo === "innesco" && <RivelaA key={aperta.dato.id} className="btn ghost" dato={{ tipo: "innesco", id: aperta.dato.id, nome: aperta.testo, esiti: true }} />}
          {master && <Link className="btn ghost" to="/master/visione" title="Chi lo sa: rivelalo a un PG">Visione</Link>}
        </div>
      </div>
    </aside>
  ) : null;

  return (
    <div className="cl-vista">
      {testata}
      {filtri}
      <InlineError message={err} />
      {lettura?.troncato && <p className="small muted">Troppe voci: ne mostro una parte. Filtra per genere.</p>}
      <div className={`cl-corpo${lato ? " con-lato" : ""}`}>
        <div className="cl-centro">
          {sopra}
          {lettura == null ? <Loading /> : corpo}
        </div>
        {lato}
      </div>
    </div>
  );
}
