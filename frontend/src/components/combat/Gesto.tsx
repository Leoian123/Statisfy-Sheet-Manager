/* «Usa abilità»: il gesto unico (D224). Chi agisce (il PG della plancia, oppure per il Master chiunque della lista
   unica) → quale abilità → su uno o più bersagli (PG, PNG, esemplari di creature, «a voce») → la stima del server,
   che si aggiorna da sola → «Applica» (tira il server, oppure inserisci i tuoi dadi). Stessa operazione per la
   plancia del giocatore, la plancia del Master e gli oggetti (le loro abilità «ogg:» sono nella lista). */
import { useCallback, useEffect, useMemo, useState } from "react";
import { nomeTipoAbilita } from "../../lib/vocabolari";
import { errorText } from "../../api/client";
import { gestoApi, type AbilitaGesto, type Applicato, type ListaEntita, type Stima } from "../../api/gesto";
import type { Risposte } from "../../api/generated/tipi";
import type { Character } from "../../api/types";
import { durataCirca } from "../../lib/format";
import { alterna, chiaveEntita, copieDaScegliere, latoProposto, serveBersaglio, testoFascia, testoStima, type BersaglioGesto, type LatoAbilita } from "../../lib/gesto";
import { fermaPerRicarica, quantiUsi, testoUsi, usiInRicarica } from "../../lib/ricariche";
import type { Definizione } from "../../api/improvvisati";
import { ComponiImprovvisato } from "./ComponiImprovvisato";
import { useToast } from "../Toast";
import { ParadigmPicker } from "./ParadigmPicker";
import { useGuardaCome } from "../../lib/guardaCome";
import "../../styles/use-ability.css";

const ricaricaResta = (a: AbilitaGesto) => (a.ricarica_secondi ? durataCirca(a.ricarica_secondi) : a.ricarica ? `${a.ricarica} ${a.ricarica === 1 ? "turno" : "turni"}` : "");
const inRicarica = (a: AbilitaGesto) => (fermaPerRicarica(a, !!ricaricaResta(a)) ? ricaricaResta(a) : "");
const usiRimasti = (a: AbilitaGesto) => [ricaricaResta(a) && !inRicarica(a) ? `Ricarica: ancora ${ricaricaResta(a)}.` : "", testoUsi(a, !!ricaricaResta(a))].filter(Boolean).join(" ");
const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");
// i tipi di abilità con il nome del server (D524); attacchi e oggetti sono gruppi del gesto
const KIND_LABEL: Record<string, string> = { attacco: "Attacchi", oggetto: "Oggetti" };
const ORDER = ["incantesimo", "miracolo", "skill", "attacco", "oggetto"];
const gruppo = (a: AbilitaGesto) => (a.id.startsWith("ogg:") ? "oggetto" : a.base ? "attacco" : a.tipo);
const costText = (a: AbilitaGesto) => a.costi.map((k) => `${ni(k.valore)} ${k.risorsa === "stack" ? k.status : k.risorsa}${k.per === "turno" ? "/t" : ""}`).join(" + ");

interface Props {
  /** Chi agisce, fisso (il PG della plancia). Senza, il Master lo sceglie dalla lista. */
  chi?: BersaglioGesto;
  master: boolean;
  busy?: boolean;
  /** Per un PG della plancia: l'applicazione passa da qui, che aggiorna la scheda. */
  apply?: (fn: () => Promise<Character>) => Promise<Character | undefined>;
  /** Dopo un'applicazione (per chi non ha `apply`). */
  onDone?: (out: Applicato) => void;
  /** Cambia quando cambia la scheda: si ricaricano abilità e stima. */
  ver?: string;
}

export function Gesto({ chi: fisso, master, busy = false, apply, onDone, ver = "" }: Props) {
  const toast = useToast();
  // scelta un'abilità da una lista lunga, il passo dopo può restare sopra lo schermo: ci si va
  const passo = useCallback((n: HTMLDivElement | null) => { if (n && n.getBoundingClientRect().top < 0) n.scrollIntoView({ block: "start" }); }, []);
  const [open, setOpen] = useState(false);
  const [lista, setLista] = useState<ListaEntita | null>(null);
  const [chiScelto, setChiScelto] = useState<string>("");
  const [abs, setAbs] = useState<AbilitaGesto[] | null>(null);
  const [copie, setCopie] = useState<Risposte["GestoAbilitaEsito"]["oggetti"]>([]);
  const [copia, setCopia] = useState("");  // D714: su quale oggetto
  const [err, setErr] = useState<string | null>(null);
  const [kid, setKid] = useState<string | null>(null);
  const [nodi, setNodi] = useState<number[]>([]);
  const [scelti, setScelti] = useState<BersaglioGesto[]>([]);
  const [voce, setVoce] = useState<BersaglioGesto>({ tipo: "voce", nome: "Bersaglio", difesa: 0, resistenza: 0 });
  const [pv, setPv] = useState<Stima | null>(null);
  const [pvErr, setPvErr] = useState<string | null>(null);
  const [tiroIo, setTiroIo] = useState(false);
  // regola «Dadi del tavolo»: un giocatore dà i propri tiri solo se il Master lo permette
  const mine = tiroIo && (lista?.tiri_a_mano ?? master);
  const [vals, setVals] = useState<Record<string, string>>({});
  const [last, setLast] = useState<string[]>([]);
  const [lavoro, setLavoro] = useState(false);
  // D401: «Improvvisa», un incantesimo dato al momento (solo un PG; lo applica il Master)
  const [impMode, setImpMode] = useState(false);
  const [imp, setImp] = useState<Definizione | null>(null);

  const chi: BersaglioGesto | null = useMemo(() => {
    if (fisso) return fisso;
    const [t, id] = chiScelto.split(":");
    return t && id ? { tipo: t as BersaglioGesto["tipo"], id: Number(id) } : null;
  }, [fisso, chiScelto]);

  // D354: un giocatore vede i bersagli come li vede il PG che agisce: cambiando chi agisce la lista si rilegge.
  // Il Master che «guarda come» un PG (passo 5) li vede come lui
  const guarda = useGuardaCome(master);
  const comePg = master ? guarda : chi?.tipo === "pg" ? chi.id ?? null : null;
  useEffect(() => {
    if (!open) return;
    gestoApi.entita(comePg).then((l) => { setLista(l); setErr(null); if (!fisso && !chiScelto && l.chi[0]) setChiScelto(chiaveEntita(l.chi[0])); })
      .catch((e) => setErr(errorText(e)));
  }, [open, ver, comePg]); // eslint-disable-line react-hooks/exhaustive-deps

  const loadAbs = useCallback(() => {
    if (!chi || chi.id == null) return;
    gestoApi.abilita(chi.tipo, chi.id).then((r) => { setAbs(r.abilita); setCopie(r.oggetti); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, [chi]);
  useEffect(() => { if (open) loadAbs(); }, [open, loadAbs, ver]);

  const ab = abs?.find((a) => a.id === kid) ?? null;
  const lato = ((ab ? ab.bersaglio?.lato : impMode ? imp?.mech.effetti[0]?.bersaglio?.lato : undefined) ?? "se") as LatoAbilita;
  const bersagli = useMemo(() => scelti.map((b) => (b.tipo === "voce" ? { ...voce, lato: b.lato } : b)), [scelti, voce]);
  const oggettoOk = !ab?.su_oggetto || !!copia;
  const ready = (!!ab || (impMode && !!imp)) && !!chi && oggettoOk && (!serveBersaglio(lato) || bersagli.length > 0 || lato === "alleato" || lato === "pet");
  const corpo = useMemo(() => (!chi ? null : ab ? { chi, abilita: ab.id, nodi, bersagli, ...(ab.su_oggetto && copia ? { oggetto: Number(copia) } : {}) }
    : impMode && imp ? { chi, improvvisato: imp, bersagli } : null), [chi, ab, nodi, bersagli, copia, impMode, imp]);

  useEffect(() => {
    if (!corpo || !ready) { setPv(null); setPvErr(null); return; }
    let alive = true;
    const t = window.setTimeout(() => {
      gestoApi.stima(corpo).then((p) => { if (alive) { setPv(p); setPvErr(null); } })
        .catch((e) => { if (alive) { setPv(null); setPvErr(errorText(e)); } });
    }, 200);
    return () => { alive = false; window.clearTimeout(t); };
  }, [JSON.stringify(corpo), ready, ver]); // eslint-disable-line react-hooks/exhaustive-deps

  function pick(a: AbilitaGesto) {
    setKid(a.id); setNodi([]); setVals({}); setCopia("");
    const s = (a.bersaglio?.lato ?? "se") as LatoAbilita;
    const max = a.max_bersagli;
    setScelti((prev) => (!serveBersaglio(s) ? [] : prev.map((b) => ({ ...b, lato: latoProposto(b.tipo, s) }))
      .slice(max && max > 0 ? -max : 0)));
  }
  function tocca(b: BersaglioGesto) {
    const dopo = alterna(scelti, { ...b, lato: latoProposto(b.tipo, lato) }, ab?.max_bersagli);
    const via = dopo.length < scelti.length + 1 && dopo.some((x) => chiaveEntita(x) === chiaveEntita(b)) ? scelti.find((x) => !dopo.some((y) => chiaveEntita(y) === chiaveEntita(x))) : undefined;
    if (via) toast("BERSAGLI", [`Al massimo ${ab?.max_bersagli}: «${via.nome ?? "il primo scelto"}» non è più fra i bersagli.`]);
    setScelti(dopo);
  }
  function giraLato(k: string) {
    setScelti((prev) => prev.map((b) => (chiaveEntita(b) === k ? { ...b, lato: b.lato === "alleato" ? "nemico" : "alleato" } : b)));
  }

  // D543: l'improvvisato del giocatore non si applica: si chiede al Master
  const chiede = !ab && impMode && !master;
  async function go() {
    if (!corpo) return;
    const tiri: Record<string, number> = {};
    if (mine) for (const [k, v] of Object.entries(vals)) if (v.trim() !== "" && Number.isFinite(Number(v))) tiri[k] = Number(v);
    setLavoro(true);
    let lines: string[] = [];
    try {
      if (chiede && corpo.improvvisato) {  // D543: il giocatore lo chiede al Master, che lo lancia o lo rifiuta
        await gestoApi.chiediImp({ chi: corpo.chi, improvvisato: corpo.improvvisato, bersagli: corpo.bersagli });
        setLast([`«${corpo.improvvisato.nome}»: richiesta mandata al Master. La trovi fra le tue richieste.`]);
        setKid(null); setVals({}); setImpMode(false); setImp(null);
        return;
      }
      if (apply && chi?.tipo === "pg") {
        const out = await apply(async () => { const r = await gestoApi.applica({ ...corpo, tiri }); lines = r.eventi; onDone?.(r); return r.character as Character; });
        if (!out) return;
      } else {
        const r = await gestoApi.applica({ ...corpo, tiri });
        lines = r.eventi;
        onDone?.(r);
      }
      setLast(lines.slice(-4)); setKid(null); setVals({}); setImpMode(false); setImp(null); loadAbs();
    } catch (e) { setPvErr(errorText(e)); } finally { setLavoro(false); }
  }

  if (!open) {
    return (
      <div className="ua-closed">
        <button type="button" className="btn primary" onClick={() => setOpen(true)}>Usa abilità</button>
        {last.length > 0 && <span className="xs muted ua-last" title={last.join("\n")}>{last[last.length - 1]}</span>}
      </div>
    );
  }

  const groups = ORDER.map((k) => ({ k, list: (abs ?? []).filter((a) => a.tipo !== "passiva" && gruppo(a) === k) })).filter((g) => g.list.length);
  const sceltoK = new Set(scelti.map(chiaveEntita));
  const chips = (lista?.bersagli ?? []).filter((e) => !(chi && chi.tipo === e.tipo && chi.id === e.id));
  const nomeDi = (b: BersaglioGesto) => (b.tipo === "voce" ? voce.nome || "Bersaglio" : lista?.bersagli.find((e) => e.tipo === b.tipo && e.id === b.id)?.nome ?? "?");

  return (
    <div className="ua" role="group" aria-label="Usa abilità">
      <div className="ua-h">
        <b>Usa abilità</b>
        <span className="spacer" />
        <button type="button" className="btn ghost tv-mini" onClick={() => { setOpen(false); setKid(null); setImpMode(false); }}>Chiudi</button>
      </div>
      {err && <p className="hint bad" role="alert">{err}</p>}
      {!fisso && lista && (
        <div className="ua-row"><span className="label">Chi</span>
          <select className="input" aria-label="Chi agisce" value={chiScelto} onChange={(e) => { setChiScelto(e.target.value); setKid(null); setAbs(null); setScelti([]); setLast([]); setImpMode(false); setImp(null); }}>
            {lista.chi.map((e) => <option key={chiaveEntita(e)} value={chiaveEntita(e)}>{e.nome}{e.sotto ? ` · ${e.sotto}` : ""}</option>)}
          </select>
        </div>
      )}
      {!abs && !err && <p className="small muted">Carico le abilità…</p>}

      {abs && !ab && !impMode && (
        <div className="ua-list scroll-y">
          {chi?.tipo === "pg" && (
            <div className="ua-g">
              <span className="label">Improvvisa</span>
              <button type="button" className="ua-it" onClick={() => { setImpMode(true); setImp(null); setVals({}); }}
                title="Un incantesimo dato al momento: sfere, meccanica e livello richiesto. Nessuna abilità nasce (D401).">
                <span>Improvvisa un incantesimo</span><small className="muted">{master ? "lo applichi tu" : "lo chiedi al Master"}</small>
              </button>
            </div>
          )}
          {groups.map((g) => (
            <div key={g.k} className="ua-g">
              <span className="label">{KIND_LABEL[g.k] ?? nomeTipoAbilita(g.k, true)}</span>
              {g.list.map((a) => (
                <button key={a.id} type="button" className={`ua-it${inRicarica(a) ? " off" : ""}`} onClick={() => pick(a)}
                  title={[a.descrizione, inRicarica(a) ? `In ricarica: ${inRicarica(a)}` : usiRimasti(a)].filter(Boolean).join("\n")}>
                  <span>{a.nome}</span>
                  <small className="muted">{ricaricaResta(a) ? `⏳ ${ricaricaResta(a)}${usiInRicarica(a, true) ? ` · ${quantiUsi(usiInRicarica(a, true))}` : ""}` : costText(a)}</small>
                </button>
              ))}
            </div>
          ))}
          {!groups.length && <p className="small muted">Nessuna abilità da usare: si usano quelle del catalogo che il personaggio conosce e gli oggetti che ha. Le dà il Master.</p>}
        </div>
      )}

      {abs && (ab || impMode) && (
        <div className="ua-step" ref={passo}>
          {ab ? (
            <div className="ua-row"><span className="label">Abilità</span>
              <span><b>{ab.nome}</b> <small className="muted">{costText(ab)}</small></span>
              <button type="button" className="btn ghost tv-mini" onClick={() => setKid(null)}>Cambia</button></div>
          ) : chi?.id != null && (
            <>
              <div className="ua-row"><span className="label">Improvvisa</span>
                <span className="small muted">Il livello richiesto lo conferma il Master.</span>
                <button type="button" className="btn ghost tv-mini" onClick={() => { setImpMode(false); setImp(null); }}>Cambia</button></div>
              <div className="scroll-y" style={{ maxHeight: "50vh" }}><ComponiImprovvisato pgId={chi.id} onChange={setImp} /></div>
            </>
          )}

          {ab?.su_oggetto && (
            <div className="ua-row"><span className="label">Su quale oggetto</span>
              <select className="input" aria-label="Su quale oggetto" value={copia} onChange={(e) => setCopia(e.target.value)}>
                <option value="">{copieDaScegliere(copie, ab.id).length ? "Scegli…" : "Non ha altri oggetti con sé"}</option>
                {copieDaScegliere(copie, ab.id).map((c) => <option key={c.id} value={c.id}>{c.nome}{c.quantita > 1 ? ` ×${c.quantita} (ne prende una)` : ""} · n. {c.id}</option>)}
              </select>
            </div>
          )}
          {serveBersaglio(lato) && (
            <div className="ua-row ua-targets"><span className="label" title="Uno o più bersagli: clic per scegliere o togliere">Su chi</span>
              <div className="ua-chips scroll-y">
                {chips.map((e) => {
                  const k = chiaveEntita(e);
                  return (
                    <button key={k} type="button" className={`chip${e.tipo === "pg" ? "" : " foe"}`} aria-pressed={sceltoK.has(k)}
                      onClick={() => tocca({ tipo: e.tipo, id: e.id })}
                      title={`${e.nome}${e.sotto ? ` · ${e.sotto}` : ""}${e.livello != null ? ` · Lv ${e.livello}` : e.fascia ? ` · ${testoFascia(e.fascia)}` : ""}${e.hp != null ? ` · Vita ${ni(e.hp)} / ${ni(e.hp_max)}` : e.stato_vita ? ` · ${e.stato_vita}` : ""}`}>{e.nome}</button>
                  );
                })}
                <button type="button" className="chip" aria-pressed={sceltoK.has("voce")} onClick={() => tocca({ tipo: "voce" })}
                  title="Un bersaglio non registrato: dici tu difesa e resistenza">A voce</button>
              </div>
            </div>
          )}
          {scelti.length > 0 && (
            <div className="ua-row"><span className="label">Scelti</span>
              <div className="ua-chips">
                {scelti.map((b) => (
                  <button key={chiaveEntita(b)} type="button" className={`chip${b.lato === "nemico" ? " foe" : ""}`} aria-pressed="true"
                    title="Clic per cambiare lato (alleato / nemico)" onClick={() => giraLato(chiaveEntita(b))}>
                    {nomeDi(b)} · {b.lato === "nemico" ? "nemico" : "alleato"}
                  </button>
                ))}
              </div>
            </div>
          )}
          {sceltoK.has("voce") && (
            <div className="ua-row ua-voce">
              <label><span className="xs muted">Nome</span><input className="input" maxLength={60} value={voce.nome ?? ""}
                onChange={(e) => setVoce({ ...voce, nome: e.target.value })} /></label>
              <label><span className="xs muted">Difesa</span><input className="input num" type="number" min={0} value={voce.difesa ?? 0}
                onChange={(e) => setVoce({ ...voce, difesa: Math.max(0, Number(e.target.value) || 0) })} /></label>
              <label><span className="xs muted">Resistenza %</span><input className="input num" type="number" min={0} max={100} value={voce.resistenza ?? 0}
                onChange={(e) => setVoce({ ...voce, resistenza: Math.max(0, Math.min(100, Number(e.target.value) || 0)) })} /></label>
            </div>
          )}

          {ab && <ParadigmPicker alberi={ab.paradigma} scelti={nodi} onChange={setNodi} livello={ab.livello_lancio} />}
          {pv?.paradigma?.overcast && (
            <p className="hint warn" role="status">Overcast: il grado nella sfera è sotto il livello di lancio {pv.paradigma.livello_lancio}. Si lancia lo stesso; il Master può toglierlo dopo.</p>
          )}

          <div className="ua-res">
            {pv ? (
              <span title={pv.bersagli.map((b) => `${b.nome}: ${testoStima(b.stima) || "nessun numero"}`).join("\n")}>
                <b>{pv.bersagli.map((b) => `${b.nome}: ${testoStima(b.stima) || "—"}`).join(" · ") || "Effetto senza numeri (status o controllo)"}</b>
                {pv.colpire != null && <> · {pv.colpire}% di colpire</>}
              </span>
            ) : pvErr ? <span className="hint bad">{pvErr}</span> : <span className="small muted">{ready ? "Calcolo…" : oggettoOk ? "Scegli su chi." : "Scegli su quale oggetto."}</span>}
          </div>
          {pv?.avviso && <p className="hint warn" role="status">{pv.avviso}</p>}
          {pv?.backlash && pv.backlash.probabilita > 0 && (
            <p className="xs muted" title={pv.backlash.testo_effetto}>
              Backlash: {pv.backlash.probabilita}% · gravità {pv.backlash.gravita}{pv.backlash.fascia_nome ? ` (${pv.backlash.fascia_nome})` : ""}: {pv.backlash.testo_effetto}
            </p>
          )}
          {mine && pv && (
            <div className="ua-rolls">
              {pv.richieste.map((r) => (
                <label key={r.key}><span className="xs">{r.label}<span className="muted"> · {r.tipo === "d100" ? `d100${r.soglia != null ? ` ≤ ${r.soglia}` : ""}` : `${ni(r.min)}–${ni(r.max)}`}</span></span>
                  <input className="input num" type="number" inputMode="numeric" placeholder="server" value={vals[r.key] ?? ""}
                    onChange={(e) => setVals((v) => ({ ...v, [r.key]: e.target.value }))} /></label>
              ))}
            </div>
          )}
          {pv && pv.passi.length > 0 && (
            <details className="ua-steps"><summary className="xs">Come è calcolato</summary>
              <ul className="xs mono scroll-y">{pv.passi.slice(0, 30).map((p, i) => <li key={i}>{p}</li>)}</ul></details>
          )}
          {ab && usiRimasti(ab) && <p className="xs muted">{usiRimasti(ab)}</p>}
          {!ab && !master && <p className="xs muted">Il livello richiesto lo giudica il Master: la stima la vedi, «Chiedi al Master» gli manda la richiesta.</p>}
          <div className="ua-act">
            {(lista?.tiri_a_mano ?? master) && !chiede && (
              <button type="button" className="btn ghost" aria-pressed={mine} onClick={() => setTiroIo((m) => !m)}>{mine ? "Tira il server" : "Tiro io i dadi"}</button>
            )}
            <button type="button" className="btn primary" disabled={busy || lavoro || !ready || (ab ? !!inRicarica(ab) : false) || !!pvErr} onClick={go}
              title={chiede ? "Arriva al Master come richiesta: lui lo lancia, cambia il livello o lo rifiuta" : undefined}>
              {ab && inRicarica(ab) ? `In ricarica (${inRicarica(ab)})` : chiede ? "Chiedi al Master" : mine ? "Applica" : "Tira e applica"}
            </button>
          </div>
          {master && !fisso && <p className="xs muted">Stima e applicazione sono la stessa operazione: «Applica» scrive sulle schede.</p>}
        </div>
      )}
      {last.length > 0 && <ul className="ua-out xs">{last.map((l, i) => <li key={i}>{l}</li>)}</ul>}
    </div>
  );
}
