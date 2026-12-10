/* La scheda di un regno per il Master (D289–D326): identità, l'accesso alla creazione e la carta (D489), governo e moneta (D290, D311, D323), popoli e culti con la
   quota (D289, D314), mercato e cambi (D299, D325), seggi e successione (D297, D300, D301), relazioni con la storia
   (D296), i possedimenti e i vassallaggi del regno, gli inneschi (D302), il dominio (D292) e la storia. Cambiare un
   regno è cambiare un pezzo: ogni blocco ha la sua rotta. */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { regniApi, type RegnoDettaglio, type Relazione } from "../../api/regni";
import { chiConTipo, numero, quando, testoModificatore } from "../../lib/regniMaster";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { Campo } from "../catalogo/Comuni";
import { QuoteEditor, Riga, SceltaId, Storia, pezziDi, useAzione, vociDi, type Dati } from "./Comuni";
import { Inneschi } from "./Inneschi";
import { DominioVista } from "./Possedimenti";
import { Seggi } from "./Seggi";
import { RivelaA } from "../visione/RivelaA";
import { IconaClasse, ICONE_DISEGNATE } from "../IconaClasse";
import { ACCESSI, type AccessoRegno } from "../../lib/regniPartenza";
import BarraSalva, { diverso } from "../BarraSalva";
import { conferma } from "../../lib/conferma";

export function SchedaRegno({ id, dati, onCambiato, chiudi }: { id: number; dati: Dati; onCambiato: () => void; chiudi: () => void }) {
  const [r, setR] = useState<RegnoDettaglio | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { busy, run, toast } = useAzione();
  const ricarica = () => regniApi.dettaglio(id).then((x) => { setR(x); setErr(null); }).catch((e) => setErr(errorText(e)));
  useEffect(() => { setR(null); ricarica(); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Una modifica che risponde con il regno intero. */
  const aggiorna = async (fn: () => Promise<RegnoDettaglio>, fatto?: string) => {
    const x = await run(fn);
    if (x) { setR(x); onCambiato(); if (fatto) toast("REGNI", [fatto]); }
    return !!x;
  };
  /** Una modifica che risponde con un pezzo solo: poi si rilegge il regno. */
  const poi = async <T,>(fn: () => Promise<T>, fatto?: string) => {
    const x = await run(fn);
    if (x !== undefined) { await ricarica(); onCambiato(); if (fatto) toast("REGNI", [fatto]); }
    return x;
  };

  if (!r) return <Win title="Regno" right={<Chiudi chiudi={chiudi} />}>{err ? <InlineError message={err} /> : <Loading />}</Win>;
  return (
    <>
      <Win title={`Regno · ${r.nome}`} right={<>{r.archiviato && <span className="chip muted">archiviato</span>}<Chiudi chiudi={chiudi} /></>}>
        <Identita key={`i${r.id}`} r={r} busy={busy} onSalva={(b, fatto) => aggiorna(() => regniApi.modifica(r.id, b), fatto)} />
      </Win>

      <Win title="Alla creazione" className="mi-sez" right={<>
        {/* D489: un regno nascosto resta «????» per chi non ne conosce l'esistenza; qui il Master lo rivela (o lo nega) */}
        {r.accesso === "nascosto" && <RivelaA dato={{ tipo: "regno", id: r.id, nome: r.nome }} className="btn ghost rg-mini" />}
        <span className={`chip ${r.accesso === "consigliato" ? "gold" : r.accesso === "aperto" ? "muted" : "warn"}`}
             title="Se chi crea un personaggio può partire da qui (D489)">{ACCESSI.find((a) => a.valore === r.accesso)?.etichetta ?? r.accesso}</span></>}>
        <AllaCreazione key={`a${r.id}-${r.accesso}-${r.motivo}-${r.stile}-${r.atmosfera}-${r.adatto_a}-${r.colore}-${r.icona}`} r={r} busy={busy}
          onSalva={(b) => aggiorna(() => regniApi.modifica(r.id, b), "Accesso e carta salvati.")} />
      </Win>

      <Win title="Governo e moneta" className="mi-sez">
        <Governo key={`g${r.id}-${r.forma_governo?.id}-${r.moneta?.id}-${r.baratto}-${r.moneta_definita}`} r={r} dati={dati} busy={busy}
          onSalva={(b) => aggiorna(() => regniApi.modifica(r.id, b), "Governo e moneta salvati.")} />
      </Win>

      <Win title="Popoli e culti" className="mi-sez" right={<span className="chip muted" title="Il culto con la quota più alta; con due alla pari in testa nessuno">maggioritario: {r.culto?.nome ?? "nessuno"}</span>}>
        <QuoteEditor key={`p${r.id}-${r.popoli.map((p) => `${p.razza_id}:${p.quota}`).join()}`} titolo="Popoli" cosa="Popolo" opzioni={vociDi(dati, "razza")} busy={busy}
          iniziali={r.popoli.map((p) => ({ id: p.razza_id, quota: String(p.quota) }))}
          onSalva={(righe) => aggiorna(() => regniApi.popoli(r.id, righe.map((x) => ({ razza_id: x.id, quota: x.quota }))), "Popoli salvati.")} />
        <QuoteEditor key={`c${r.id}-${r.culti.map((c) => `${c.dio_id}:${c.quota}`).join()}`} titolo="Culti" cosa="Culto" opzioni={vociDi(dati, "dio")} busy={busy}
          iniziali={r.culti.map((c) => ({ id: c.dio_id, quota: String(c.quota) }))}
          onSalva={(righe) => aggiorna(() => regniApi.culti(r.id, righe.map((x) => ({ dio_id: x.id, quota: x.quota }))), "Culti salvati.")} />
      </Win>

      <Win title="Mercato e cambi" className="mi-sez" right={<span className="chip muted" title="La simulazione dei prezzi è un contratto">solo i dati</span>}>
        <Mercato key={`m${r.id}-${r.mercato.map((m) => m.id).join()}-${r.cambi.map((c) => `${c.id}:${c.tasso}`).join()}`} r={r} dati={dati} busy={busy}
          onSalva={(b) => aggiorna(() => regniApi.mercato(r.id, b), "Mercato salvato.")} />
      </Win>

      <Seggi r={r} dati={dati} poi={poi} busy={busy} />

      <Win title="Relazioni" className="mi-sez" right={<span className="chip muted">{r.relazioni.filter((x) => x.in_corso).length} in corso</span>}>
        <Relazioni r={r} dati={dati} busy={busy} poi={poi} />
      </Win>

      <Win title="Possedimenti e vassalli" className="mi-sez" right={<Link className="xs" to={`/master/regni?vista=possedimenti&tit=regno:${r.id}`}>Gestisci</Link>}>
        {r.possedimenti.length === 0 ? <p className="small muted">Il regno non tiene possedimenti (può non avere geografia).</p> : (
          <ul className="rg-righe scroll-y">
            {r.possedimenti.map((p) => (
              <Riga key={p.id} titolo={<Link to={`/master/regni?vista=possedimenti&tit=regno:${r.id}&p=${p.id}`}>{p.nome}</Link>} sotto={p.tipo.nome}
                dettaglio={[p.descrizione, p.contenitore ? `Dentro ${p.contenitore.nome}` : "", p.amministratore ? `Amministra ${chiConTipo(p.amministratore)}` : "",
                  ...p.misure.map((m) => `${m.nome}: ${m.valore}`)].filter(Boolean).join("\n") || p.nome}
                chips={p.capitale ? <span className="chip gold">capitale</span> : undefined} />
            ))}
          </ul>
        )}
        {r.vassallaggi.length > 0 && (
          <div className="mi-blocco">
            <span className="label">Vassallaggi</span>
            <ul className="rg-righe">
              {r.vassallaggi.map((v) => (
                <Riga key={v.id} titolo={`${chiConTipo(v.vassallo)} → ${chiConTipo(v.signore)}`} sotto={v.in_corso ? "in corso" : `rotto ${quando(v.all_ora)}`}
                  dettaglio={`Dal ${quando(v.dall_ora)}${v.all_ora != null ? ` al ${quando(v.all_ora)}` : ""}${v.nota ? `\n${v.nota}` : ""}`} />
              ))}
            </ul>
            <Link className="xs" to="/master/regni?vista=vassallaggi">Contratti e rotture: Vassallaggi</Link>
          </div>
        )}
      </Win>

      <Win title="Inneschi" className="mi-sez" right={<span className="chip muted" title="Propongono al Master, che decide">a un'ora o a ricorrenza</span>}>
        <Inneschi inneschi={r.inneschi} dati={dati} di={{ tipo: "organizzazione", id: r.id }} onCambiato={() => { ricarica(); onCambiato(); }} />
      </Win>

      <Win title="Dominio" className="mi-sez" right={<span className="chip muted" title="Emerge dai possedimenti e dai vassalli, più i modificatori dei pezzi">emergente</span>}>
        <DominioVista d={r.dominio} />
      </Win>

      <Win title="Storia" className="mi-sez">
        <Storia eventi={r.storia} />
      </Win>
    </>
  );
}

function Chiudi({ chiudi }: { chiudi: () => void }) {
  return <button className="btn ghost icon" type="button" aria-label="Chiudi la scheda" title="Chiudi" onClick={chiudi}>✕</button>;
}

/* ---------------- identità ---------------- */
type Corpo = Parameters<typeof regniApi.modifica>[1];
function Identita({ r, busy, onSalva }: { r: RegnoDettaglio; busy: boolean; onSalva: (b: Corpo, fatto: string) => Promise<boolean> }) {
  const [nome, setNome] = useState(r.nome);
  const [chiave, setChiave] = useState(r.chiave ?? "");
  const [descrizione, setDescrizione] = useState(r.descrizione);
  const [opportunita, setOpportunita] = useState(r.opportunita);
  const sporco = diverso([nome, chiave, descrizione, opportunita], [r.nome, r.chiave ?? "", r.descrizione, r.opportunita]);
  return (
    <form className="mi-def" onSubmit={(e) => {
      e.preventDefault();
      onSalva({ nome: nome.trim(), chiave: chiave.trim() || null, descrizione: descrizione.trim() || null, opportunita: opportunita.trim() }, `«${nome.trim()}» salvato.`);
    }}>
      <Campo label="Nome"><input className="input" value={nome} maxLength={120} required onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Chiave" title="Solo ciò che le bozze della Forgia salvano per indicarlo («valeria»); facoltativa">
        <input className="input" value={chiave} maxLength={40} onChange={(e) => setChiave(e.target.value)} />
      </Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <Campo label="Opportunità" largo title="Ciò che il giocatore legge scegliendo il regno di partenza. Nessun bonus">
        <textarea className="input" rows={2} value={opportunita} onChange={(e) => setOpportunita(e.target.value)} />
      </Campo>
      <BarraSalva sporco={sporco} className="ab-largo">
        <button type="button" className={`btn ${r.archiviato ? "" : "danger"}`} disabled={busy}
          title={r.archiviato ? "Torna fra i regni" : "Un regno che sparisce non si cancella; la storia resta, i suoi possedimenti diventano terra di nessuno"}
          onClick={async () => {
            if (!r.archiviato && !await conferma(`Archiviare «${r.nome}»? I suoi possedimenti diventano terra di nessuno; la storia resta.`)) return;
            onSalva({ archiviato: !r.archiviato }, r.archiviato ? `«${r.nome}» è tornato fra i regni.` : `«${r.nome}» archiviato.`);
          }}>{r.archiviato ? "Riporta fra i regni" : "Archivia"}</button>
        {r.alias.length > 0 && <span className="xs muted" title="Altri nomi del catalogo">anche: {r.alias.join(", ")}</span>}
        <span className="spacer" />
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Salva</button>
      </BarraSalva>
    </form>
  );
}

/* ---------------- l'accesso alla creazione e la carta (D489) ---------------- */
function AllaCreazione({ r, busy, onSalva }: { r: RegnoDettaglio; busy: boolean; onSalva: (b: Corpo) => Promise<boolean> }) {
  const [m, setM] = useState({ accesso: r.accesso, motivo: r.motivo, stile: r.stile, atmosfera: r.atmosfera, adatto_a: r.adatto_a,
    colore: r.colore, icona: r.icona });
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const sporco = diverso(m, { accesso: r.accesso, motivo: r.motivo, stile: r.stile, atmosfera: r.atmosfera, adatto_a: r.adatto_a, colore: r.colore, icona: r.icona });
  return (
    <form className="mi-def" onSubmit={(e) => { e.preventDefault(); onSalva({ ...m }); }}>
      <Campo label="Accesso" title="Se chi crea un personaggio può partire da questo regno">
        <select className="input" value={m.accesso} onChange={(e) => set({ accesso: e.target.value as AccessoRegno })}>
          {ACCESSI.map((a) => <option key={a.valore} value={a.valore} title={a.aiuto}>{a.etichetta}</option>)}
        </select>
      </Campo>
      <Campo label="Motivo" title="Si legge sulla carta di un regno chiuso: «solo ghiaccio». Non serve agli altri stati">
        <input className="input" value={m.motivo} maxLength={200} disabled={m.accesso !== "chiuso"} placeholder={m.accesso === "chiuso" ? "Es. solo ghiaccio" : "solo per un regno chiuso"}
          onChange={(e) => set({ motivo: e.target.value })} />
      </Campo>
      <fieldset className="ab-largo ab-gruppo" title="Come il regno si mostra a chi crea un personaggio, come le carte delle classi. Un regno nascosto non mostra la carta. Vuoti = non ancora scritti">
        <legend className="label">La carta del regno</legend>
        <div className="rg-carta-aspetto">
          <IconaClasse icona={m.icona} nome={r.nome} colore={m.colore} size={40} />
          <div className="stack" style={{ gap: 6, flex: 1 }}>
            <Campo label="Stile di gioco" title="Due o tre parole: «Intrighi e commercio», «Sopravvivenza»">
              <input className="input" value={m.stile} maxLength={40} placeholder="Es. Intrighi e commercio" onChange={(e) => set({ stile: e.target.value })} />
            </Campo>
            <Campo label="Icona" title="Fra quelle che il programma disegna (le stesse delle classi). Vuota = l'iniziale del nome">
              <select className="input" value={m.icona} onChange={(e) => set({ icona: e.target.value })}>
                <option value="">— l'iniziale —</option>
                {ICONE_DISEGNATE.map((i) => <option key={i} value={i}>{i}</option>)}
              </select>
            </Campo>
            <Campo label="Colore" title="Il colore della carta">
              <span className="row" style={{ gap: 6 }}>
                <input type="color" value={m.colore || "#888888"} onChange={(e) => set({ colore: e.target.value })} aria-label="Colore" />
                {m.colore && <button type="button" className="btn ghost xs" onClick={() => set({ colore: "" })}>Nessuno</button>}
              </span>
            </Campo>
          </div>
        </div>
        <Campo label="Frase d'atmosfera" largo title="Una frase sola: si legge sotto la carta del regno scelto">
          <input className="input" value={m.atmosfera} maxLength={200} onChange={(e) => set({ atmosfera: e.target.value })} />
        </Campo>
        <Campo label="Adatto a" largo title="Per chi è: risponde alla domanda «fa per me?»">
          <input className="input" value={m.adatto_a} maxLength={200} onChange={(e) => set({ adatto_a: e.target.value })} />
        </Campo>
      </fieldset>
      <BarraSalva sporco={sporco} className="ab-largo">
        <span className="hint">Gli avvisi per le combinazioni (una classe in questo regno) stanno in «Avvisi alla creazione».</span>
        <span className="spacer" />
        <button className="btn primary" type="submit" disabled={busy}>Salva</button>
      </BarraSalva>
    </form>
  );
}

/* ---------------- governo e moneta ---------------- */
function Governo({ r, dati, busy, onSalva }: { r: RegnoDettaglio; dati: Dati; busy: boolean; onSalva: (b: Corpo) => Promise<boolean> }) {
  const [forma, setForma] = useState<number | null>(r.forma_governo?.id ?? null);
  const [moneta, setMoneta] = useState(r.baratto ? "baratto" : r.moneta_definita && r.moneta ? `o:${r.moneta.id}` : "nd");
  const pezzo = dati.pezzi.forma_governo.find((p) => p.id === forma);
  const corpo = (): Corpo => {
    const m = moneta === "baratto" ? { baratto: true } : moneta === "nd" ? { moneta_id: null, baratto: false } : { moneta_id: Number(moneta.slice(2)) };
    return { forma_governo_id: forma, ...m };
  };
  return (
    <div className="mi-def">
      <Campo label="Forma di governo" title="Dà bonus e malus al dominio del regno, non ai PG">
        <SceltaId opzioni={pezziDi(dati, "forma_governo", forma)} value={forma} onChange={setForma} vuota="Nessuna" label="Forma di governo" disabled={busy} />
      </Campo>
      <Campo label="Moneta" title="Una valuta (un oggetto di Valori), il baratto, o non definita (vale la moneta di conto)">
        <select className="input" value={moneta} disabled={busy} onChange={(e) => setMoneta(e.target.value)}>
          <option value="nd">Non definita: la moneta di conto</option>
          <option value="baratto">Baratto</option>
          <optgroup label="Valute (oggetti di Valori)">
            {dati.valute.map((o) => <option key={o.id} value={`o:${o.id}`}>{o.nome}</option>)}
          </optgroup>
        </select>
      </Campo>
      <p className="hint ab-largo">
        {pezzo && pezzo.modificatori.length > 0 ? `Sul dominio: ${pezzo.modificatori.map(testoModificatore).join(", ")}. ` : ""}
        {r.baratto ? "Il regno baratta." : r.moneta_definita ? `Moneta: ${r.moneta?.nome}.` : `Moneta non definita: vale la moneta di conto${r.moneta ? ` (${r.moneta.nome})` : ""}.`}
        {r.capitale ? ` Capitale: ${r.capitale.nome}.` : ""}
      </p>
      <div className="row ab-largo"><span className="spacer" /><button type="button" className="btn primary" disabled={busy} onClick={() => onSalva(corpo())}>Salva</button></div>
    </div>
  );
}

/* ---------------- mercato ---------------- */
interface VoceM { verso: "produce" | "cerca"; cosa: string; nota: string }
interface CambioM { moneta: number | null; in_moneta: number | null; tasso: string }
function Mercato({ r, dati, busy, onSalva }: { r: RegnoDettaglio; dati: Dati; busy: boolean; onSalva: (b: Parameters<typeof regniApi.mercato>[1]) => Promise<boolean> }) {
  const [voci, setVoci] = useState<VoceM[]>(r.mercato.map((m) => ({ verso: m.verso, cosa: m.oggetto_id != null ? `o:${m.oggetto_id}` : `c:${m.categoria_id}`, nota: m.nota })));
  const [cambi, setCambi] = useState<CambioM[]>(r.cambi.map((c) => ({ moneta: c.moneta_id, in_moneta: c.in_moneta_id, tasso: String(c.tasso) })));
  const oggetti = vociDi(dati, "oggetto"), categorie = vociDi(dati, "categoria_oggetto");
  const errV = voci.findIndex((v) => !v.cosa);
  const errC = cambi.findIndex((c) => c.moneta == null || c.in_moneta == null || !numero(c.tasso) || (numero(c.tasso) ?? 0) <= 0);
  const errore = errV >= 0 ? `Voce ${errV + 1}: scegli un oggetto o una categoria.` : errC >= 0 ? `Cambio ${errC + 1}: due valute e un tasso maggiore di zero.` : "";
  const cv = (i: number, x: Partial<VoceM>) => setVoci((xs) => xs.map((v, j) => (j === i ? { ...v, ...x } : v)));
  const cc = (i: number, x: Partial<CambioM>) => setCambi((xs) => xs.map((v, j) => (j === i ? { ...v, ...x } : v)));
  function salva() {
    onSalva({
      voci: voci.map((v) => ({ verso: v.verso, oggetto_id: v.cosa.startsWith("o:") ? Number(v.cosa.slice(2)) : null, categoria_id: v.cosa.startsWith("c:") ? Number(v.cosa.slice(2)) : null, nota: v.nota.trim() })),
      cambi: cambi.map((c) => ({ moneta_id: c.moneta as number, in_moneta_id: c.in_moneta as number, tasso: numero(c.tasso) as number })),
    });
  }
  return (
    <>
      <div className="mi-blocco">
        <span className="label">Che cosa produce e che cosa cerca</span>
        {voci.length === 0 && <p className="small muted">Nessuna voce.</p>}
        {voci.map((v, i) => (
          <div key={i} className="rg-riga-mod">
            <select className="input rg-corto" aria-label="Verso" value={v.verso} disabled={busy} onChange={(e) => cv(i, { verso: e.target.value as VoceM["verso"] })}>
              <option value="produce">produce</option><option value="cerca">cerca</option>
            </select>
            <select className="input" aria-label="Oggetto o categoria" value={v.cosa} disabled={busy} onChange={(e) => cv(i, { cosa: e.target.value })}>
              <option value="" disabled>Oggetto o categoria…</option>
              <optgroup label="Categorie">{categorie.map((o) => <option key={o.id} value={`c:${o.id}`}>{o.nome}</option>)}</optgroup>
              <optgroup label="Oggetti">{oggetti.map((o) => <option key={o.id} value={`o:${o.id}`}>{o.nome}</option>)}</optgroup>
            </select>
            <input className="input" aria-label="Nota" placeholder="nota" maxLength={300} value={v.nota} disabled={busy} onChange={(e) => cv(i, { nota: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setVoci((xs) => xs.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setVoci((xs) => [...xs, { verso: "produce", cosa: "", nota: "" }])}>+ Voce</button></div>
      </div>
      <div className="mi-blocco">
        <span className="label" title="Una moneta vale «tasso» dell'altra (l'aurum 1,1 corone); tutte e due valute di Valori">Cambi</span>
        {cambi.length === 0 && <p className="small muted">Nessun cambio.</p>}
        {cambi.map((c, i) => (
          <div key={i} className="rg-riga-mod">
            <span className="xs muted">1</span>
            <SceltaId opzioni={dati.valute} value={c.moneta} onChange={(id) => cc(i, { moneta: id })} label="Moneta" disabled={busy} />
            <span className="xs muted">=</span>
            <input className="input num mi-q" aria-label="Tasso" inputMode="decimal" value={c.tasso} disabled={busy} onChange={(e) => cc(i, { tasso: e.target.value })} />
            <SceltaId opzioni={dati.valute} value={c.in_moneta} onChange={(id) => cc(i, { in_moneta: id })} label="In moneta" disabled={busy} />
            <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setCambi((xs) => xs.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setCambi((xs) => [...xs, { moneta: null, in_moneta: null, tasso: "1" }])}>+ Cambio</button></div>
      </div>
      <div className="row">
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="button" className="btn primary rg-mini" disabled={busy || !!errore} onClick={salva}>Salva il mercato</button>
      </div>
    </>
  );
}

/* ---------------- relazioni ---------------- */
function Relazioni({ r, dati, busy, poi }: {
  r: RegnoDettaglio; dati: Dati; busy: boolean; poi: <T>(fn: () => Promise<T>, fatto?: string) => Promise<T | undefined>;
}) {
  const [altro, setAltro] = useState<number | null>(null);
  const [tipo, setTipo] = useState<number | null>(null);
  const [pubblica, setPubblica] = useState(true);
  const [nota, setNota] = useState("");
  const altri = dati.regni.filter((x) => x.id !== r.id && !x.archiviato).map((x) => ({ id: x.id, nome: x.nome }));
  const ordinate = [...r.relazioni].sort((a, b) => Number(b.in_corso) - Number(a.in_corso) || b.dall_ora - a.dall_ora);
  async function inizia() {
    if (altro == null || tipo == null) return;
    const x = await poi(() => regniApi.iniziaRelazione(r.id, { altro_id: altro, tipo_id: tipo, pubblica, nota: nota.trim() }), "Relazione cominciata.");
    if (x) { setAltro(null); setTipo(null); setNota(""); }
  }
  return (
    <>
      {ordinate.length === 0 ? <p className="small muted">Nessuna relazione.</p> : (
        <ul className="rg-righe scroll-y">
          {ordinate.map((x) => <RelazioneRiga key={x.id} x={x} busy={busy} poi={poi} />)}
        </ul>
      )}
      <div className="mi-veloce">
        <SceltaId opzioni={altri} value={altro} onChange={setAltro} label="Con il regno" disabled={busy} />
        <SceltaId opzioni={pezziDi(dati, "tipo_relazione", tipo)} value={tipo} onChange={setTipo} label="Tipo di relazione" disabled={busy} />
        <input className="input" placeholder="nota" aria-label="Nota della relazione" maxLength={500} value={nota} disabled={busy} onChange={(e) => setNota(e.target.value)} />
        <label className="mi-check small" title="Le relazioni pubbliche in corso le sanno i giocatori">
          <input type="checkbox" checked={pubblica} disabled={busy} onChange={(e) => setPubblica(e.target.checked)} /> pubblica
        </label>
        <button type="button" className="btn primary rg-mini" disabled={busy || altro == null || tipo == null} onClick={inizia}>Comincia</button>
      </div>
    </>
  );
}

function RelazioneRiga({ x, busy, poi }: { x: Relazione; busy: boolean; poi: <T>(fn: () => Promise<T>, fatto?: string) => Promise<T | undefined> }) {
  const titolo = `${x.altro?.nome ?? "?"} · ${x.tipo?.nome ?? "?"}`;
  return (
    <Riga titolo={titolo} className={x.in_corso ? undefined : "rg-finita"}
      sotto={x.in_corso ? `dal ${quando(x.dall_ora)}` : `${quando(x.dall_ora)} → ${quando(x.all_ora)}`}
      dettaglio={`${titolo}\nDal ${quando(x.dall_ora)}${x.all_ora != null ? ` al ${quando(x.all_ora)}` : " (in corso)"}${x.nota ? `\n${x.nota}` : ""}\n${x.pubblica ? "Pubblica: la sanno i giocatori" : "Segreta: solo il Master"}`}
      chips={<>{!x.pubblica && <span className="chip muted">segreta</span>}{!x.vista && <span className="chip warn" title="Non l'hai ancora vista: è fra gli avvisi">nuova</span>}</>}>
      {!x.vista && <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => poi(() => regniApi.modificaRelazione(x.id, { vista: true }))}>Vista</button>}
      <button type="button" className="btn ghost rg-mini" disabled={busy} title={x.pubblica ? "Rendila segreta" : "Rendila pubblica"}
        onClick={() => poi(() => regniApi.modificaRelazione(x.id, { pubblica: !x.pubblica }))}>{x.pubblica ? "Segreta" : "Pubblica"}</button>
      <RivelaA dato={{ tipo: "relazione", id: x.id, nome: titolo }} className="btn ghost rg-mini" />
      {x.in_corso && <button type="button" className="btn ghost rg-mini" disabled={busy} title="Finisce adesso sull'orologio; resta come storia"
        onClick={async () => { if (await conferma(`Finire «${titolo}» adesso?`)) poi(() => regniApi.fineRelazione(x.id), "Relazione finita: resta nella storia."); }}>Fine</button>}
      <button type="button" className="btn ghost icon" aria-label="Elimina la relazione" title="Elimina (anche dalla storia: per un errore)" disabled={busy}
        onClick={async () => { if (await conferma(`Eliminare «${titolo}» anche dalla storia? Per una relazione che finisce usa «Fine».`)) poi(() => regniApi.eliminaRelazione(x.id), "Relazione eliminata."); }}>✕</button>
    </Riga>
  );
}

/* ---------------- un regno nuovo ---------------- */
export function NuovoRegno({ onCreato }: { onCreato: (id: number) => void }) {
  const { busy, run, toast } = useAzione();
  const [nome, setNome] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [opportunita, setOpportunita] = useState("");
  return (
    <form className="mi-def" onSubmit={async (e) => {
      e.preventDefault();
      const x = await run(() => regniApi.crea({ nome: nome.trim(), descrizione: descrizione.trim() || null, opportunita: opportunita.trim() }));
      if (x) { toast("REGNI", [`«${x.nome}» creato: ora componi i suoi pezzi.`], { gold: true }); onCreato(x.id); }
    }}>
      <Campo label="Nome" largo><input className="input" value={nome} maxLength={120} required onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <Campo label="Opportunità" largo title="Ciò che il giocatore legge scegliendo il regno di partenza"><textarea className="input" rows={2} value={opportunita} onChange={(e) => setOpportunita(e.target.value)} /></Campo>
      <p className="hint ab-largo">Un regno nasce senza pezzi: governo, moneta, popoli, seggi e possedimenti si compongono dopo. Può non avere geografia.</p>
      <div className="row ab-largo"><span className="spacer" /><button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Crea</button></div>
    </form>
  );
}
