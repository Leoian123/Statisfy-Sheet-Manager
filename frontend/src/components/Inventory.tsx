// Inventario (oggetti, pacchetto B). Gli oggetti sono istanze di una definizione del catalogo (D163): il manichino
// mostra gli slot e ciò che li occupa, la borsa il resto. Il proprietario del PG o il Master indossa (in una delle
// alternative di slot della definizione: ciò che occupava quegli slot torna nella borsa), toglie e usa (l'abilità
// attiva che la definizione indica, D166; se consuma, si toglie una copia). I requisiti non raggiunti si mostrano e
// non vietano nulla (D10, D30). Dare dal catalogo, spostare e togliere li fa il Master: su ogni riga le azioni del
// pacchetto C (components/oggetti/GestioneOggetti.tsx), «Dai oggetto» nell'intestazione della scheda. Il giocatore
// passa a un altro PG e butta le copie del suo PG (D180: «Passa», «Butta» su ogni riga).
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { economiaApi, type PuntoGuadagno, type Ricchezza } from "../api/economia";
import { oggettiApi, type BersaglioUso } from "../api/oggetti";
import type { Character, IstanzaOggetto, SlotDef } from "../api/types";
import { useAppData } from "../auth/AppData";
import { testoRicchezza } from "../lib/economia";
import { testoPunto } from "../lib/guadagno";
import { alternativaLibera, dettaglioIstanza, nomeStatus, quotaRequisitiTesto, requisitiMancantiTesto, slotOccupati, slotTesto, testoUso, tolteIndossando } from "../lib/oggetti";
import { AzioniGiocatore, AzioniIstanza } from "./oggetti/GestioneOggetti";
import { SchedaOggetto } from "./oggetti/SchedaOggetto";
import { StudioDi } from "./StudioBox";
import { useToast } from "./Toast";

const nf = (v: number) => (Math.round((Number(v) || 0) * 100) / 100).toLocaleString("it-IT");
const LATI: { side: SlotDef["side"] }[] = [{ side: "left" }, { side: "right" }, { side: "bottom" }];  // le colonne del manichino

/** `master` = chi guarda è il Master: su ogni riga anche «Sposta» e «Togli» (pacchetto C); `onReload` rilegge la
 *  scheda dopo uno di quei gesti. */
export function Inventory({ c, onChange, master, onReload }: {
  c: Character; onChange?: (c: Character) => void; master?: boolean; onReload?: () => void;
}) {
  const { rules, chars } = useAppData();
  const toast = useToast();
  const slotDefs = rules?.slots ?? [];
  const oggetti = c.oggetti ?? [];
  const occ = slotOccupati(oggetti);
  // D504: nella borsa i più nuovi in cima (la copia arrivata per ultima ha l'id più alto): al tavolo del 7 dicembre
  // gli oggetti ricevuti finivano in fondo a una lista che scorre
  const borsa = oggetti.filter((x) => x.indossata.length === 0).sort((a, b) => b.id - a.id);
  const peso = oggetti.reduce((s, x) => s + (x.peso ?? 0) * x.quantita, 0);
  // D610: la ricchezza si mostra, dicendo quante copie non hanno un valore; la calcola il server e la vede chi decide
  // per il PG (per gli altri la rotta non risponde, e la riga non c'è)
  const [ricchezza, setRicchezza] = useState<Ricchezza | null>(null);
  const firmaBorsa = oggetti.map((x) => `${x.oggetto_id}:${x.quantita}`).join(",");
  const firmaCopie = oggetti.map((x) => `${x.id}:${x.quantita}`).join(",");
  useEffect(() => {
    let vivo = true;
    economiaApi.ricchezza({ tipo: "pg", id: c.id }).then((r) => { if (vivo) setRicchezza(r); }, () => { if (vivo) setRicchezza(null); });
    return () => { vivo = false; };
  }, [c.id, firmaBorsa]);
  const ric = ricchezza ? testoRicchezza(ricchezza) : null;
  // A011: la forza che il guadagno dà adesso, e a quanto arriva il punto dopo; la legge chi legge il guadagno
  const [punti, setPunti] = useState<PuntoGuadagno[]>([]);
  useEffect(() => {
    let vivo = true;
    economiaApi.puntiGuadagno({ tipo: "pg", id: c.id }).then((r) => { if (vivo) setPunti(r); }, () => { if (vivo) setPunti([]); });
    return () => { vivo = false; };
  }, [c.id, firmaBorsa]);
  const [busy, setBusy] = useState(false);
  const [uso, setUso] = useState<IstanzaOggetto | null>(null);
  const [log, setLog] = useState<string[]>([]);
  // la scheda dell'oggetto aperta (per id: dopo un aggiornamento mostra la copia di adesso)
  const [scheda, setScheda] = useState<number | null>(null);
  const inScheda = scheda != null ? oggetti.find((o) => o.id === scheda) ?? null : null;

  async function fai(fn: () => Promise<{ character: Character; note?: string[]; eventi?: string[] }>, titolo: string) {
    if (!onChange) return;
    setBusy(true);
    try {
      const r = await fn();
      onChange(r.character);
      const righe = [...(r.eventi ?? []), ...(r.note ?? [])];
      setLog(righe);
      toast("OGGETTI", [titolo, ...righe]);  // D495 (D): il segno c'è sempre, non solo con eventi o note
    } catch (e) {
      toast("OGGETTI", [errorText(e)], { bad: true });
    } finally {
      setBusy(false);
    }
  }
  const indossa = (x: IstanzaOggetto, alt?: number) => {
    const via = tolteIndossando(x, alt ?? 1, oggetti);
    return fai(() => oggettiApi.indossa(c.id, x.id, alt), `${x.nome}: indossato.${via.length ? ` Nella borsa: ${via.map((o) => o.nome).join(", ")}.` : ""}`);
  };
  const togli = (x: IstanzaOggetto) => fai(() => oggettiApi.toglidiDosso(c.id, x.id), `${x.nome}: nella borsa.`);
  const pronto = !!onChange && !busy;
  // D180: dopo «Passa» o «Butta» del giocatore, la scheda di adesso e ciò che è successo
  const dopoGiocatore = (x: IstanzaOggetto) => (r: { character: Character; note: string[] }) => {
    onChange?.(r.character);
    setLog(r.note);
    toast("OGGETTI", [`${x.nome}: fatto.`, ...r.note]);
  };

  // `azioni` e `riga` sono funzioni chiamate, non componenti: un componente dichiarato qui dentro sarebbe nuovo a ogni
  // disegno e React lo rimonterebbe, chiudendo la finestra «Butta» o «Passa» aperta al primo aggiornamento della
  // scheda (il polling della plancia ogni 5 s: tavolo del 7 dicembre, turni 126, 127, 138)
  function azioni(x: IstanzaOggetto) {
    const alt = x.slot ?? [];
    const altri = (x.status ?? []).filter((s) => !s.usura);
    const manca = requisitiMancantiTesto(x);
    const req = manca && [manca, quotaRequisitiTesto(x)].filter(Boolean).join(" — ");
    return (
      <span className="row" style={{ gap: 4, flexWrap: "wrap", justifyContent: "flex-end" }}>
        {req && <span className="chip warn" title={x.indossata.length ? `Non li raggiungi più: ${req}. Se lo togli, non puoi rimetterlo.` : `Non puoi ancora equipaggiarlo: ${req}`}>requisiti</span>}
        {x.rotta && <span className="chip bad" title="Non si usa e non dà niente, finché chi ha il mestiere non lo aggiusta">rotto</span>}
        {!x.rotta && x.durabilita != null && x.durabilita_max != null && x.durabilita * 4 <= x.durabilita_max && <span className="chip warn" title={`Regge ancora ${x.durabilita} su ${x.durabilita_max}: poi si rompe`}>consumato</span>}
        {altri.length > 0 && <span className="chip warn" title={`Su questa copia: ${altri.map(nomeStatus).join(", ")}`}>{altri.length === 1 ? nomeStatus(altri[0]) : `${altri.length} status`}</span>}
        {x.quantita > 1 && <span className="small muted">×{x.quantita}</span>}
        {x.indossata.length > 0
          ? <button type="button" className="btn ghost tv-mini" disabled={!pronto} onClick={() => togli(x)} aria-label={`Togli ${x.nome}`} title="Torna nella borsa">Togli</button>
          : req ? null  // D649: chi non ha i requisiti non lo indossa; il perché sta nell'etichetta
          : alt.length === 1
            ? <button type="button" className="btn ghost tv-mini" disabled={!pronto} onClick={() => indossa(x, 1)}
                      aria-label={`Indossa ${x.nome}`} title={avvisoTolte(x, 1, oggetti, slotDefs)}>Indossa</button>
            : alt.length > 1 && (
              <select className="input tv-mini" style={{ width: "auto", maxWidth: 104 }} value="" disabled={!pronto} aria-label={`Indossa ${x.nome}: dove`}
                      title="Scegli dove indossarlo: occupa tutti gli slot dell'alternativa"
                      onChange={(e) => e.target.value && indossa(x, Number(e.target.value))}>
                <option value="">Indossa…</option>
                {alt.map((a, i) => (
                  <option key={i} value={i + 1} title={avvisoTolte(x, i + 1, oggetti, slotDefs)}>
                    {slotTesto([a], slotDefs)}{i + 1 === alternativaLibera(x, oggetti) ? " (libero)" : ""}
                  </option>
                ))}
              </select>
            )}
        {x.uso && (
          <button type="button" className="btn tv-mini" disabled={!pronto || !x.uso.usabile || x.uso.cariche_istanza?.disponibili === 0} onClick={() => setUso(x)}
                  title={x.rotta ? "È rotto: prima va aggiustato" : !x.uso.usabile ? "Si usa mentre è indossato: indossalo prima"
                    : x.uso.cariche_istanza?.disponibili === 0 ? `Cariche finite${x.uso.cariche_istanza.ricarica_s ? `: tornano fra ${Math.ceil(x.uso.cariche_istanza.ricarica_s / 60)} min di gioco` : ": non tornano con il tempo"}`
                    : testoUso(x.uso)}>
            Usa{x.uso.consuma ? " (−1)" : ""}{x.uso.cariche_istanza ? ` · ${x.uso.cariche_istanza.disponibili}/${x.uso.cariche_istanza.max}` : ""}
          </button>
        )}
      </span>
    );
  }

  function riga(x: IstanzaOggetto) {
    return (
      <span className="row" title={dettaglioIstanza(x, slotDefs) || undefined} style={{ justifyContent: "space-between", width: "100%", gap: 6 }}>
        <button type="button" className="ogg-nome-b" onClick={() => setScheda(x.id)}
                aria-label={`Apri la scheda di ${x.nome}`}>{x.nome}</button>
        <span className="row" style={{ gap: 4 }}>
          {azioni(x)}
          {master && <AzioniIstanza istanza={x} da={{ tipo: "pg", id: c.id, nome: c.name }} onFatto={() => onReload?.()} />}
          {!master && onChange && <AzioniGiocatore pg={{ id: c.id, nome: c.name }} istanza={x} disabled={busy} onFatto={dopoGiocatore(x)} />}
        </span>
      </span>
    );
  }

  // D504: il pannello «Usa» si apre sotto la riga dell'oggetto, non in fondo alla lista
  const pannelloUso = (x: IstanzaOggetto) => (
    <UsaOggetto c={c} x={x} chars={chars ?? []} busy={busy} chiudi={() => setUso(null)}
                copie={oggetti.filter((o) => o.id !== x.id)}
                usa={(bersaglio, oggetto) => fai(() => oggettiApi.usa(c.id, x.id, { bersaglio, oggetto }), `${x.nome}: usato.`).then(() => setUso(null))} />
  );

  return (
    <div className="stack">
      {inScheda && <SchedaOggetto x={inScheda} slot={slotDefs} chiudi={() => setScheda(null)} />}
      <p className="small muted">{oggetti.length} {oggetti.length === 1 ? "oggetto" : "oggetti"}{peso ? ` · ${nf(peso)} kg` : ""}</p>
      {ric && <p className="small inv-ricchezza" title="Il valore di ciò che ha, nella moneta di conto (D610)">{ric.testo}{ric.dettaglio && <span className="xs muted"> · {ric.dettaglio}</span>}</p>}
      {punti.map((p, i) => <p key={i} className="small inv-ricchezza" title={`«${p.abilita}»: 1 ogni ${p.ogni} di «${p.voce.nome}». Lo status prende questa forza alla conclusione del prossimo scambio.`}>{testoPunto(p)}</p>)}
      {slotDefs.length > 0 && (
        <fieldset className="ab-gruppo" title="Il manichino: dove sono indossati gli oggetti. Uno slot, un'istanza">
          <legend className="label">Indossato</legend>
          <div className="row" style={{ alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
            {LATI.map(({ side }) => (
              <ul key={side} style={{ listStyle: "none", margin: 0, padding: 0, flex: "1 1 180px", minWidth: 0 }}>
                {slotDefs.filter((s) => s.side === side).map((s) => {
                  const x = occ.get(s.key);
                  return (
                    <li key={s.key} className="row" style={{ justifyContent: "space-between", padding: "2px 0", gap: 6 }}>
                      <span className="xs muted" style={{ minWidth: 90 }}>{s.label}</span>
                      {x ? riga(x) : <span className="xs muted">—</span>}
                    </li>
                  );
                })}
              </ul>
            ))}
          </div>
          {uso && uso.indossata.length > 0 && pannelloUso(uso)}
        </fieldset>
      )}
      {onChange && <StudioDi pgId={c.id} master={!!master} ver={firmaCopie} onFatto={() => onReload?.()} />}
      <fieldset className="ab-gruppo">
        <legend className="label">Borsa</legend>
        {borsa.length === 0
          ? <p className="small muted">{oggetti.length ? "Tutto ciò che porta è indossato." : "Nessun oggetto. Gli oggetti li dà il Master dal catalogo (Mondo → Catalogo → Oggetti)."}</p>
          : (
            <ul className="scroll-y inv-lista" style={{ listStyle: "none", margin: 0, padding: 0, maxHeight: 360 }}>
              {borsa.map((x) => <li key={x.id} style={{ padding: "3px 0" }}>{riga(x)}{uso?.id === x.id && pannelloUso(uso)}</li>)}
            </ul>
          )}
      </fieldset>
      {uso && slotDefs.length === 0 && uso.indossata.length > 0 && pannelloUso(uso)}
      {log.length > 0 && (
        <ul className="small scroll-y" style={{ maxHeight: 120, margin: 0, paddingLeft: 16 }} aria-label="Ultimo esito">
          {log.map((r, i) => <li key={i}>{r}</li>)}
        </ul>
      )}
    </div>
  );
}

function avvisoTolte(x: IstanzaOggetto, alt: number, oggetti: IstanzaOggetto[], slotDefs: SlotDef[]): string {
  const via = tolteIndossando(x, alt, oggetti);
  const dove = slotTesto([x.slot?.[alt - 1] ?? []], slotDefs);
  return via.length ? `Occupa ${dove}: torna nella borsa ${via.map((o) => o.nome).join(", ")}` : `Occupa ${dove}`;
}

/** Su chi si usa (come «Usa abilità»): su di sé, su un PG, «a voce». Prima di usarlo si vede la stima del server. */
function UsaOggetto({ c, x, chars, copie, busy, chiudi, usa }: {
  c: Character; x: IstanzaOggetto; chars: { id: number; name: string }[]; busy: boolean; chiudi: () => void;
  /** D714: gli altri oggetti che ha con sé, se l'uso agisce su un oggetto */
  copie: IstanzaOggetto[]; usa: (b: BersaglioUso, oggetto?: number) => void;
}) {
  const [tipo, setTipo] = useState<"nessuno" | "pg" | "voce">("nessuno");
  const [pg, setPg] = useState("");
  const [copia, setCopia] = useState("");
  const [nome, setNome] = useState("Bersaglio");
  const [stima, setStima] = useState<string | null>(null);
  const bersaglio: BersaglioUso = tipo === "pg" ? { tipo, id: Number(pg) } : tipo === "voce" ? { tipo, nome: nome || "Bersaglio" } : { tipo };
  const pronto = !busy && (tipo !== "pg" || !!pg) && (!x.uso?.su_oggetto || !!copia);
  const oggetto = x.uso?.su_oggetto && copia ? Number(copia) : undefined;
  async function anteprima() {
    try {
      const p = await oggettiApi.anteprimaUso(c.id, x.id, { bersaglio, oggetto });
      const righe = Object.entries(p.stima).flatMap(([chi, v]) => Object.entries(v).map(([k, [lo, hi]]) => `${chi} · ${k}: ${nf(lo)}–${nf(hi)}`));
      setStima([...righe, p.colpire != null ? `Per colpire: ${p.colpire}` : ""].filter(Boolean).join("\n") || "Nessun numero da stimare.");
    } catch (e) {
      setStima(errorText(e));
    }
  }
  return (
    <fieldset className="ab-gruppo" title={`${x.uso?.nome ?? ""}: l'abilità dell'uso, con i suoi costi e la sua ricarica`}>
      <legend className="label">Usa · {x.nome}{x.uso?.consuma ? " (consuma 1)" : ""}</legend>
      <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
        {x.uso?.su_oggetto && (
          <select className="input" value={copia} aria-label="Su quale oggetto" onChange={(e) => { setCopia(e.target.value); setStima(null); }}>
            <option value="">{copie.length ? "Su quale oggetto…" : "Non ha altri oggetti"}</option>
            {copie.map((o) => <option key={o.id} value={o.id}>{o.nome}{o.quantita > 1 ? ` ×${o.quantita} (ne prende una)` : ""} · n. {o.id}</option>)}
          </select>
        )}
        <select className="input" value={tipo} aria-label="Su chi" onChange={(e) => { setTipo(e.target.value as typeof tipo); setStima(null); }}>
          <option value="nessuno">Su di sé</option>
          <option value="pg">Su un PG</option>
          <option value="voce">A voce</option>
        </select>
        {tipo === "pg" && (
          <select className="input" value={pg} aria-label="Quale PG" onChange={(e) => { setPg(e.target.value); setStima(null); }}>
            <option value="">Scegli…</option>
            {chars.filter((p) => p.id !== c.id).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        )}
        {tipo === "voce" && <input className="input" value={nome} maxLength={60} aria-label="Nome del bersaglio" onChange={(e) => setNome(e.target.value)} />}
        <button type="button" className="btn ghost tv-mini" disabled={!pronto} onClick={anteprima}>Stima</button>
        <button type="button" className="btn tv-mini" disabled={!pronto} onClick={() => usa(bersaglio, oggetto)}>Usa</button>
        <button type="button" className="btn ghost tv-mini" onClick={chiudi}>Annulla</button>
      </div>
      {stima && <pre className="xs muted scroll-y" style={{ maxHeight: 120, whiteSpace: "pre-wrap", margin: 0 }}>{stima}</pre>}
    </fieldset>
  );
}
