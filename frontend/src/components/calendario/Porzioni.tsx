/* Le porzioni del calendario (D387; studio del calendario, passo 6, C6), solo per il Master. Una porzione è una
   finestra (fissa, o relativa all'adesso: «gli ultimi 30 giorni») più un filtro (generi, entità, come un PG), con un
   nome. Aperta, dice che cosa è successo per entità (il riepilogo: le voci per genere e i delta che le fonti
   conoscono) e le sue voci; con «Confronta con» si affianca a un'altra, entità per entità, con la differenza B − A.
   I conti li fa il server (app/porzioni.py); i testi lib/porzioni.ts.
   D389 (passo 8): una porzione può essere una sessione del tavolo, o «l'ultima»; sotto le porzioni, le sessioni con
   l'ora di gioco a cui sono cominciate, che il Master scrive o corregge (anche per le passate). */
import { useCallback, useEffect, useMemo, useState } from "react";
import { secondiGiorno } from "../../lib/vocabolari";
import { errorText } from "../../api/client";
import {
  calendarioApi, type ConfrontoPorzioni, type GenereVoce, type LetturaPorzione, type Porzione, type PorzioneCorpo,
  type RigaRiepilogo, type SessioneTavolo, type VoceCalendario,
} from "../../api/calendario";
import { useAppData } from "../../auth/AppData";
import { entitaDelleVoci, generiDi, nomeEntita, sceglibili, segno, testoFinestra, testoGenere, testoMisura, type EntitaScelta } from "../../lib/porzioni";
import { NOMI_GENERE } from "../../lib/vistaCalendario";
import { DataGioco } from "../DataGioco";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import "../../styles/calendario.css";
import { conferma } from "../../lib/conferma";

const GENERI = Object.keys(NOMI_GENERE) as GenereVoce[];
const chiave = (e: { tipo: string; id: number | null }) => `${e.tipo}:${e.id}`;

export function Porzioni() {
  const [elenco, setElenco] = useState<Porzione[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [scelta, setScelta] = useState<number | null>(null);
  const [modulo, setModulo] = useState<Porzione | "nuova" | null>(null);
  const [nonce, setNonce] = useState(0);
  const toast = useToast();

  useEffect(() => {
    calendarioApi.porzioni().then((l) => { setElenco(l); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, [nonce]);

  const fatto = (p: Porzione | null) => { setModulo(null); if (p) setScelta(p.id); setNonce((n) => n + 1); };
  async function elimina(p: Porzione) {
    if (!await conferma(`Eliminare la porzione «${p.nome}»? Le voci restano: si toglie solo la porzione.`)) return;
    try { await calendarioApi.eliminaPorzione(p.id); toast("CALENDARIO", [`Porzione «${p.nome}» eliminata.`]); setScelta(null); setNonce((n) => n + 1); }
    catch (e) { setErr(errorText(e)); }
  }
  const aperta = elenco?.find((p) => p.id === scelta) ?? null;
  const altre = useMemo(() => (elenco ?? []).filter((x) => x.id !== scelta), [elenco, scelta]);

  return (
    <div className="cl-corpo con-lato cl-porzioni">
      <div className="cl-centro">
        <InlineError message={err} />
        {modulo ? (
          <ModuloPorzione key={modulo === "nuova" ? "n" : modulo.id} porzione={modulo === "nuova" ? null : modulo} onFatto={fatto} onAnnulla={() => setModulo(null)} />
        ) : aperta ? (
          <DettaglioPorzione key={`${aperta.id}:${nonce}`} p={aperta} altre={altre}
            onCambia={() => setModulo(aperta)} onElimina={() => elimina(aperta)} />
        ) : (
          <p className="small muted">Una porzione è un periodo del calendario con un filtro, con un nome: «la sessione di ieri», «gli ultimi 30 giorni di Kelvin». Aprila per vedere che cosa è successo per entità; confrontane due per vedere che cosa è cambiato.</p>
        )}
      </div>
      <aside className="win cl-lato">
        <header className="win-h">Porzioni<span className="spacer" /><button type="button" className="btn xs" onClick={() => setModulo("nuova")}>Nuova</button></header>
        <div className="win-b scroll-y cl-pz-lista">
          {elenco == null ? (err ? null : <Loading />) : elenco.length ? elenco.map((p) => (
            <button key={p.id} type="button" className={`cl-pz-voce${p.id === scelta ? " on" : ""}`} title={testoFinestra(p)}
              onClick={() => { setScelta(p.id); setModulo(null); }}>
              <span className="small cl-testo">{p.nome}</span>
              <span className="xs muted">{didascalia(p)}</span>
            </button>
          )) : <p className="small muted">Nessuna porzione.</p>}
        </div>
        <Sessioni onCambiate={() => setNonce((n) => n + 1)} />
      </aside>
    </div>
  );
}

const didascalia = (p: Porzione): string =>
  p.modo === "relativa" ? "segue l'adesso"
    : p.modo === "sessione" ? (p.sessione_ultima ? "l'ultima sessione" : `sessione ${p.sessione}`)
      : p.data_da?.testo ?? "";

/* ---------------------------------------------------------------- le sessioni del tavolo (D389) */

function Sessioni({ onCambiate }: { onCambiate: () => void }) {
  const [elenco, setElenco] = useState<SessioneTavolo[] | null>(null);
  const [aperta, setAperta] = useState<number | null>(null);
  const [ora, setOra] = useState<number | null>(null);
  const [adesso, setAdesso] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const toast = useToast();

  useEffect(() => {
    calendarioApi.sessioni().then((l) => setElenco(l)).catch((e) => setErr(errorText(e)));
    calendarioApi.leggi({ da: 0, a: 0 }).then((l) => setAdesso(l.adesso.secondi)).catch(() => {});
  }, []);

  function apri(s: SessioneTavolo) { setAperta(s.numero); setOra(s.ora_inizio ?? adesso); setErr(null); }
  async function salva(numero: number, valore: number | null) {
    setBusy(true); setErr(null);
    try {
      setElenco(await calendarioApi.correggiSessione(numero, valore));
      toast("CALENDARIO", [valore == null ? `Sessione ${numero}: ora d'inizio tolta.` : `Sessione ${numero}: ora d'inizio scritta.`]);
      setAperta(null); onCambiate();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <>
      <header className="win-h" title="L'ora di gioco a cui ogni sessione del tavolo è cominciata: «Nuova sessione» la scrive da sé; le passate le scrivi qui">Sessioni</header>
      <div className="win-b scroll-y cl-pz-lista cl-ss-lista">
        <InlineError message={err} />
        {elenco == null ? (err ? null : <Loading />) : [...elenco].reverse().map((s) => (
          <div key={s.numero} className={`cl-ss-voce${s.corrente ? " on" : ""}`}>
            <div className="cl-ss-riga">
              <span className="small">Sessione {s.numero}{s.corrente ? " (in corso)" : ""}</span>
              <span className="spacer" />
              {aperta !== s.numero && <button type="button" className="btn ghost xs" aria-label={`Scrivi l'ora d'inizio della sessione ${s.numero}`}
                title="Scrivi o correggi l'ora d'inizio" disabled={busy} onClick={() => apri(s)}>✎</button>}
            </div>
            {aperta === s.numero ? (
              <div className="stack cl-modulo">
                <div className="row"><DataGioco ora={s.ora_inizio ?? adesso} onChange={setOra} disabled={busy} etichetta="Cominciata" /></div>
                <div className="cl-azioni">
                  <button type="button" className="btn primary xs" disabled={busy || ora == null} onClick={() => ora != null && salva(s.numero, ora)}>Salva</button>
                  {s.ora_inizio != null && <button type="button" className="btn ghost xs" disabled={busy} onClick={() => salva(s.numero, null)}>Togli l'ora</button>}
                  <button type="button" className="btn ghost xs" disabled={busy} onClick={() => setAperta(null)}>Annulla</button>
                </div>
              </div>
            ) : <span className="xs muted">{s.data ? s.data.testo : "senza ora d'inizio"}</span>}
          </div>
        ))}
      </div>
    </>
  );
}

/* ---------------------------------------------------------------- il modulo */

function ModuloPorzione({ porzione, onFatto, onAnnulla }: { porzione: Porzione | null; onFatto: (p: Porzione) => void; onAnnulla: () => void }) {
  const { chars } = useAppData();
  const toast = useToast();
  const [nome, setNome] = useState(porzione?.nome ?? "");
  const [modo, setModo] = useState<Porzione["modo"]>(porzione?.modo ?? "relativa");
  // la sessione: «ultima» o il numero (D389)
  const [sessione, setSessione] = useState(porzione?.sessione_ultima ? "ultima" : porzione?.sessione != null ? String(porzione.sessione) : "ultima");
  const [sessioni, setSessioni] = useState<SessioneTavolo[]>([]);
  const [da, setDa] = useState<number | null>(porzione?.da ?? null);
  const [a, setA] = useState<number | null>(porzione?.a ?? null);
  const [prima, setPrima] = useState(String(porzione?.prima_s != null ? porzione.prima_s / secondiGiorno() : 30));
  const [dopo, setDopo] = useState(String(porzione?.dopo_s != null ? porzione.dopo_s / secondiGiorno() : 0));
  const [generi, setGeneri] = useState<GenereVoce[]>(porzione?.generi ?? []);
  const [entita, setEntita] = useState<EntitaScelta[]>(() => sceglibili(porzione?.entita ?? []));
  const [pgId, setPgId] = useState<number | null>(porzione?.pg?.id ?? null);
  const [candidate, setCandidate] = useState<EntitaScelta[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // le date di partenza: l'adesso (una porzione fissa nuova va da un mese fa ad adesso)
  useEffect(() => {
    if (da != null && a != null) return;
    calendarioApi.leggi({ da: 0, a: 0 }).then((l) => { setDa(Math.max(0, l.adesso.secondi - 30 * secondiGiorno())); setA(l.adesso.secondi); }).catch((e) => setErr(errorText(e)));
  }, [da, a]);
  useEffect(() => { calendarioApi.sessioni().then(setSessioni).catch(() => setSessioni([])); }, []);
  // le entità che si possono scegliere: quelle che compaiono nelle voci della finestra (o dell'ultimo anno)
  const finestra = useMemo(() => {
    if (modo === "fissa") return da != null && a != null && a >= da ? { da, a } : null;
    return null;
  }, [modo, da, a]);
  useEffect(() => {
    calendarioApi.leggi(finestra ?? {}).then((l) => setCandidate(entitaDelleVoci(l.voci))).catch(() => setCandidate([]));
  }, [finestra]);
  const opzioni = useMemo(() => {
    const scelte = new Set(entita.map(chiave));
    return candidate.filter((e) => !scelte.has(chiave(e))).map((e) => ({ value: chiave(e), nome: e.nome, gruppo: e.tipo }));
  }, [candidate, entita]);

  async function salva() {
    setErr(null);
    const corpo: PorzioneCorpo = { nome: nome.trim(), generi, entita: entita.map((e) => ({ tipo: e.tipo, id: e.id })), pg_id: pgId };
    if (!corpo.nome) { setErr("La porzione ha un nome."); return; }
    if (modo === "fissa") {
      if (da == null || a == null) { setErr("Scrivi l'inizio e la fine."); return; }
      if (a < da) { setErr("La fine viene prima dell'inizio."); return; }
      corpo.da_ora = da; corpo.a_ora = a;
    } else if (modo === "sessione") {
      if (sessione === "ultima") corpo.sessione_ultima = true; else corpo.sessione = Number(sessione);
    } else {
      const p = Number(prima.replace(",", ".")), d = Number(dopo.replace(",", "."));
      if (!(p >= 0) || !(d >= 0)) { setErr("Quanti giorni prima e dopo l'adesso: 0 o più."); return; }
      corpo.prima_s = Math.round(p * secondiGiorno()); corpo.dopo_s = Math.round(d * secondiGiorno());
    }
    setBusy(true);
    try {
      const p = porzione ? await calendarioApi.modificaPorzione(porzione.id, corpo) : await calendarioApi.creaPorzione(corpo);
      toast("CALENDARIO", [porzione ? "Porzione cambiata." : `Porzione creata: «${p.nome}».`], { gold: true });
      onFatto(p);
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <section className="win">
      <header className="win-h">{porzione ? `Cambia «${porzione.nome}»` : "Nuova porzione"}</header>
      <div className="win-b stack cl-modulo">
        <label className="small">Nome <input className="input" value={nome} maxLength={80} disabled={busy} onChange={(e) => setNome(e.target.value)} placeholder="La sessione di ieri" /></label>
        <div className="row" role="radiogroup" aria-label="La finestra">
          <label className="small"><input type="radio" checked={modo === "relativa"} disabled={busy} onChange={() => setModo("relativa")} /> Attorno all'adesso (segue l'orologio)</label>
          <label className="small"><input type="radio" checked={modo === "fissa"} disabled={busy} onChange={() => setModo("fissa")} /> Date fisse</label>
          <label className="small"><input type="radio" checked={modo === "sessione"} disabled={busy} onChange={() => setModo("sessione")} /> Una sessione del tavolo</label>
        </div>
        {modo === "sessione" ? (
          <label className="small">Sessione
            <select className="input" value={sessione} disabled={busy} onChange={(e) => setSessione(e.target.value)}>
              <option value="ultima">L'ultima (segue la sessione in corso)</option>
              {[...sessioni].reverse().map((s) => (
                <option key={s.numero} value={s.numero}>Sessione {s.numero}{s.data ? ` · ${s.data.testo}` : " · senza ora d'inizio"}</option>
              ))}
            </select>
          </label>
        ) : modo === "relativa" ? (
          <div className="row">
            <label className="small">Giorni prima <input className="input num" inputMode="decimal" value={prima} disabled={busy} onChange={(e) => setPrima(e.target.value)} /></label>
            <label className="small">Giorni dopo <input className="input num" inputMode="decimal" value={dopo} disabled={busy} onChange={(e) => setDopo(e.target.value)} /></label>
          </div>
        ) : da != null && a != null ? (
          <>
            <div className="row"><DataGioco ora={da} onChange={setDa} disabled={busy} etichetta="Dal" /></div>
            <div className="row"><DataGioco ora={a} onChange={setA} disabled={busy} etichetta="Al" /></div>
          </>
        ) : <Loading />}
        <span className="small muted">Generi (nessuno = tutti)</span>
        <div className="cl-filtri" aria-label="Generi">
          {GENERI.map((g) => {
            const on = generi.includes(g);
            return <button key={g} type="button" className={`chip cl-g g-${g}${on ? " on" : ""}`} aria-pressed={on} disabled={busy}
              onClick={() => setGeneri((xs) => (on ? xs.filter((x) => x !== g) : [...xs, g]))}>{NOMI_GENERE[g]}</button>;
          })}
        </div>
        <span className="small muted" title="Le entità che compaiono nel calendario (nella finestra, se è fissa)">Entità (nessuna = tutte)</span>
        {entita.length > 0 && (
          <div className="cl-filtri">
            {entita.map((e) => (
              <span key={chiave(e)} className="chip">{e.nome}
                <button type="button" className="btn ghost xs" aria-label={`Togli ${e.nome}`} disabled={busy} onClick={() => setEntita((xs) => xs.filter((x) => chiave(x) !== chiave(e)))}>×</button>
              </span>
            ))}
          </div>
        )}
        <SceltaRicerca label="Aggiungi un'entità" opzioni={opzioni} value="" disabled={busy} placeholder="Cerca un PG, un regno, una missione…"
          onChange={(v) => { const e = candidate.find((x) => chiave(x) === v); if (e) setEntita((xs) => [...xs, e]); }} />
        <label className="small">Guarda come
          <select className="input" value={pgId ?? ""} disabled={busy} onChange={(e) => setPgId(e.target.value ? Number(e.target.value) : null)}>
            <option value="">Tutto (Master)</option>
            {(chars ?? []).map((c) => <option key={c.id} value={c.id}>{c.name} (ciò che sa)</option>)}
          </select>
        </label>
        <InlineError message={err} />
        <div className="cl-azioni">
          <button type="button" className="btn primary" disabled={busy} onClick={salva}>{porzione ? "Salva" : "Crea"}</button>
          <button type="button" className="btn ghost" disabled={busy} onClick={onAnnulla}>Annulla</button>
        </div>
      </div>
    </section>
  );
}

/* ---------------------------------------------------------------- la lettura e il confronto */

function Conti({ r }: { r: RigaRiepilogo | null }) {
  if (!r) return <span className="xs muted">niente</span>;
  return (
    <div className="cl-pz-conti">
      {generiDi(r).map(([g, c]) => <span key={g} className={`chip xs g-${g} cl-g on`}>{testoGenere(g, c)}</span>)}
      {r.misure.map((m, i) => <span key={i} className="xs">{testoMisura(m)} <b className="mono">{segno(m.valore)}</b></span>)}
    </div>
  );
}

function Voci({ voci }: { voci: VoceCalendario[] }) {
  if (!voci.length) return <p className="small muted">Nessuna voce.</p>;
  return (
    <ul className="cl-pz-voci scroll-y">
      {voci.map((v) => (
        <li key={v.chiave} className={`cl-pz-v g-${v.genere}`} title={`${NOMI_GENERE[v.genere]}${v.stato ? ` · ${v.stato}` : ""}${v.entita.length ? `\nTocca: ${v.entita.map((e) => e.nome).join(", ")}` : ""}`}>
          <span className="xs muted mono">{v.data.testo}</span><span className="small cl-testo">{v.testo}</span>
        </li>
      ))}
    </ul>
  );
}

function DettaglioPorzione({ p, altre, onCambia, onElimina }: { p: Porzione; altre: Porzione[]; onCambia: () => void; onElimina: () => void }) {
  const [lettura, setLettura] = useState<LetturaPorzione | null>(null);
  const [conId, setConId] = useState<number | null>(null);
  const [confronto, setConfronto] = useState<ConfrontoPorzioni | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const carica = useCallback(async () => {
    try {
      // A è quella che comincia prima, B quella dopo: B − A dice che cosa è cambiato
      const altra = altre.find((x) => x.id === conId);
      if (conId != null && altra) { setConfronto((altra.da ?? 0) < (p.da ?? 0) ? await calendarioApi.confronta(altra.id, p.id) : await calendarioApi.confronta(p.id, altra.id)); }
      else { setConfronto(null); setLettura(await calendarioApi.leggiPorzione(p.id)); }
      setErr(null);
    } catch (e) { setErr(errorText(e)); }
  }, [p.id, p.da, conId, altre]);
  useEffect(() => { carica(); }, [carica]);

  const filtro = [p.generi.length ? p.generi.map((g) => NOMI_GENERE[g]).join(", ") : "", p.entita.map((e) => e.nome).join(", "),
    p.pg ? `come ${p.pg.nome}` : ""].filter(Boolean).join(" · ");
  return (
    <section className="win">
      <header className="win-h">{p.nome}<span className="spacer" />
        <button type="button" className="btn xs" onClick={onCambia}>Cambia</button>
        <button type="button" className="btn ghost xs" onClick={onElimina}>Elimina</button>
      </header>
      <div className="win-b stack">
        <p className="small">{testoFinestra(p)}</p>
        {filtro && <p className="xs muted">{filtro}</p>}
        <label className="small" title="A è la porzione che comincia prima, B quella dopo: B − A dice che cosa è cambiato">Confronta con
          <select className="input cl-sel" value={conId ?? ""} onChange={(e) => setConId(e.target.value ? Number(e.target.value) : null)}>
            <option value="">—</option>
            {altre.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
          </select>
        </label>
        <InlineError message={err} />
        {conId != null ? (confronto ? <TabellaConfronto c={confronto} /> : err ? null : <Loading />) : lettura ? (
          <>
            {lettura.troncato && <p className="xs muted">Troppe voci: la lettura è tagliata.</p>}
            {lettura.riepilogo.length ? (
              <table className="cl-pz-tab">
                <thead><tr><th>Entità</th><th>Che cosa è successo</th></tr></thead>
                <tbody>{lettura.riepilogo.map((r) => (
                  <tr key={r.entita ? chiave(r.entita) : "-"}><td className="small">{nomeEntita(r.entita)}</td><td><Conti r={r} /></td></tr>
                ))}</tbody>
              </table>
            ) : <p className="small muted">Niente in questa porzione.</p>}
            <h4 className="small">Le voci</h4>
            <Voci voci={lettura.voci} />
          </>
        ) : err ? null : <Loading />}
      </div>
    </section>
  );
}

function TabellaConfronto({ c }: { c: ConfrontoPorzioni }) {
  return (
    <>
      {(c.a.troncato || c.b.troncato) && <p className="xs muted">Troppe voci: una lettura è tagliata.</p>}
      {c.righe.length ? (
        <table className="cl-pz-tab">
          <thead><tr><th>Entità</th><th title={testoFinestra(c.a.porzione)}>A: {c.a.porzione.nome}</th><th title={testoFinestra(c.b.porzione)}>B: {c.b.porzione.nome}</th><th>B − A</th></tr></thead>
          <tbody>{c.righe.map((r) => {
            const generi = (Object.entries(r.differenza.generi) as [GenereVoce, number][]).filter(([, n]) => n !== 0);
            const misure = r.differenza.misure.filter((m) => m.differenza !== 0);
            return (
              <tr key={r.entita ? chiave(r.entita) : "-"}>
                <td className="small">{nomeEntita(r.entita)}</td>
                <td><Conti r={r.a} /></td>
                <td><Conti r={r.b} /></td>
                <td>
                  <div className="cl-pz-conti">
                    {generi.map(([g, n]) => <span key={g} className="xs">{NOMI_GENERE[g]} <b className="mono">{segno(n)}</b></span>)}
                    {misure.map((m, i) => <span key={i} className="xs" title={`A ${segno(m.a)} · B ${segno(m.b)}`}>{testoMisura(m)} <b className="mono">{segno(m.differenza)}</b></span>)}
                    {!generi.length && !misure.length && <span className="xs muted">uguale</span>}
                  </div>
                </td>
              </tr>
            );
          })}</tbody>
        </table>
      ) : <p className="small muted">Niente in nessuna delle due.</p>}
    </>
  );
}
