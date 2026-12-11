/* I pezzi del catalogo dei regni (D289): forme di governo con i modificatori che danno al dominio (D290), tipi di
   possedimento con emergenza, soglia e portata (D294, D295), tipi di relazione (D296), leggi di successione con i loro
   flag (D300), misure, piani. Più la moneta di conto della campagna (D323–D326) e il vocabolario delle facoltà dei
   seggi (D322, un elenco chiuso del programma). */
import { ConcessioniFonte } from "../ConcessioniFonte";
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { regniApi, type MonetaDiConto, type Pezzo, type TipoPezzo } from "../../api/regni";
import { numero, testoModificatore } from "../../lib/regniMaster";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { Campo, altezza } from "../catalogo/Comuni";
import { SceltaId, pezziDi, useAzione, type Dati } from "./Comuni";
import { conferma } from "../../lib/conferma";

const TIPI: { k: TipoPezzo; nome: string; title: string }[] = [
  { k: "forma_governo", nome: "Forme di governo", title: "Bonus e malus al dominio del regno" },
  { k: "tipo_possedimento", nome: "Tipi di possedimento", title: "Città, castello, nave…; un tipo può emergere da un altro (la provincia)" },
  { k: "tipo_relazione", nome: "Relazioni", title: "Alleanza, guerra, occupazione…" },
  { k: "legge_successione", nome: "Leggi di successione", title: "Chi può succedere e chi sceglie" },
  { k: "misura", nome: "Misure", title: "Abitanti, produzione, ricchezza…: i numeri dei possedimenti" },
  { k: "piano", nome: "Piani", title: "Dove sta una posizione (il continente, il fondo del mare, il cielo)" },
];
const FLAG: { k: string; nome: string; title: string }[] = [
  { k: "rieleggibile", nome: "rieleggibile", title: "Chi siede è fra i candidati" },
  { k: "candidati_elettori", nome: "candidati gli elettori", title: "Gli elettori stessi sono i candidati" },
];

export function PezziVista({ dati, onCambiato }: { dati: Dati; onCambiato: () => void }) {
  const [tipo, setTipo] = useState<TipoPezzo>("forma_governo");
  const [aperto, setAperto] = useState<number | "nuovo" | null>(null);
  const [archiviati, setArchiviati] = useState(false);
  const { busy, run, toast } = useAzione();
  const fai = async (fn: () => Promise<Pezzo>, fatto: string) => {
    const x = await run(fn);
    if (x) { onCambiato(); toast("REGNI", [fatto]); setAperto(x.id); }
    return !!x;
  };
  const righe = dati.pezzi[tipo].filter((p) => archiviati || !p.archiviato);
  const t = TIPI.find((x) => x.k === tipo);

  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <Win title="Pezzi del catalogo" right={<button type="button" className="btn primary" onClick={() => setAperto("nuovo")}>Nuovo</button>}>
          <div className="rg-tipi" role="group" aria-label="Tipo di pezzo">
            {TIPI.map((x) => (
              <button key={x.k} type="button" className="chip" aria-pressed={x.k === tipo} title={x.title}
                onClick={() => { setTipo(x.k); setAperto(null); }}>{x.nome} <span className="muted">{dati.pezzi[x.k].filter((p) => !p.archiviato).length}</span></button>
            ))}
          </div>
          <p className="hint">{t?.title}</p>
          {righe.length === 0 ? <p className="small muted">Nessun pezzo.</p> : (
            <ul className="ab-righe scroll-y" style={altezza("min(52vh, 480px)")}>
              {righe.map((p) => (
                <li key={p.id}>
                  <button type="button" className={`ab-riga${p.id === aperto ? " attiva" : ""}${p.archiviato ? " archiviata" : ""}`} aria-pressed={p.id === aperto}
                    onClick={() => setAperto(p.id)} title={[p.descrizione, ...p.modificatori.map(testoModificatore), ...(p.flag ?? []),
                      p.emerge_da_id ? `Emerge da ${dati.pezzi.tipo_possedimento.find((x) => x.id === p.emerge_da_id)?.nome ?? "?"} ogni ${p.emerge_soglia}` : "",
                      p.portata != null ? `Portata ${p.portata}` : ""].filter(Boolean).join("\n") || p.nome}>
                    <span className="ab-nome">{p.nome}</span>
                    <span className="ab-sotto small muted">{p.modificatori.map(testoModificatore).join(", ") || p.descrizione}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <label className="ab-check small"><input type="checkbox" checked={archiviati} onChange={(e) => setArchiviati(e.target.checked)} /> archiviati</label>
        </Win>
        <MonetaDiContoBox dati={dati} onCambiato={onCambiato} />
        <Win title="Facoltà dei seggi" className="mi-sez" right={<span className="chip muted" title="A ogni facoltà corrisponde un comportamento del programma">elenco chiuso</span>}>
          <ul className="rg-righe">{dati.pezzi.facolta.map((f) => <li key={f.codice} className="rg-riga" title={f.descrizione}><span className="mono xs">{f.codice}</span><span className="small rg-taglia">{f.descrizione}</span></li>)}</ul>
        </Win>
      </div>
      <div className="ab-lato">
        {aperto === "nuovo"
          ? <Win title={`Nuovo · ${t?.nome}`}><NuovoPezzo busy={busy} onCrea={(nome, d) => fai(() => regniApi.creaPezzo(tipo, nome, d), `«${nome}» creato.`)} /></Win>
          : aperto != null && dati.pezzi[tipo].some((p) => p.id === aperto)
            ? (() => {
                const p = dati.pezzi[tipo].find((x) => x.id === aperto) as Pezzo;
                return (
                  <Win title={`${t?.nome} · ${p.nome}`} right={<button type="button" className="btn ghost icon" aria-label="Chiudi" title="Chiudi" onClick={() => setAperto(null)}>✕</button>}>
                    <PezzoForm key={`${p.id}-${JSON.stringify(p)}`} p={p} tipo={tipo} dati={dati} busy={busy}
                      onSalva={(b, fatto) => fai(() => regniApi.modificaPezzo(p.id, b), fatto)} />
                  </Win>
                );
              })()
            : <Win title="Pezzo"><p className="small muted">Scegli un pezzo, o creane uno nuovo. Un regno è una composizione di pezzi: cambiare un pezzo cambia ogni regno che lo usa.</p></Win>}
      </div>
    </div>
  );
}

function NuovoPezzo({ busy, onCrea }: { busy: boolean; onCrea: (nome: string, descrizione: string | null) => Promise<boolean> }) {
  const [nome, setNome] = useState("");
  const [descrizione, setDescrizione] = useState("");
  return (
    <form className="mi-def" onSubmit={(e) => { e.preventDefault(); if (nome.trim()) onCrea(nome.trim(), descrizione.trim() || null); }}>
      <Campo label="Nome" largo><input className="input" value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <div className="row ab-largo"><span className="spacer" /><button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Crea</button></div>
    </form>
  );
}

interface RigaMod { misura: number | null; tipo: "somma" | "aumenta"; valore: string }
type Corpo = Parameters<typeof regniApi.modificaPezzo>[1];
function PezzoForm({ p, tipo, dati, busy, onSalva }: { p: Pezzo; tipo: TipoPezzo; dati: Dati; busy: boolean; onSalva: (b: Corpo, fatto: string) => Promise<boolean> }) {
  const [nome, setNome] = useState(p.nome);
  const [descrizione, setDescrizione] = useState(p.descrizione);
  const [emerge, setEmerge] = useState<number | null>(p.emerge_da_id ?? null);
  const [soglia, setSoglia] = useState(p.emerge_soglia != null ? String(p.emerge_soglia) : "");
  const [portata, setPortata] = useState(p.portata != null ? String(p.portata) : "");
  const [flag, setFlag] = useState<string[]>(p.flag ?? []);
  const [mods, setMods] = useState<RigaMod[]>(p.modificatori.map((m) => ({ misura: m.misura_id, tipo: m.tipo, valore: String(m.valore) })));
  const tp = tipo === "tipo_possedimento", legge = tipo === "legge_successione", governo = tipo === "forma_governo" || tp || p.modificatori.length > 0;
  const so = Number(soglia), pt = numero(portata);
  const errMod = mods.findIndex((m) => m.misura == null || numero(m.valore) == null || numero(m.valore) === undefined);
  const errore = !nome.trim() ? "Dai un nome."
    : tp && (emerge == null) !== !soglia.trim() ? "Un tipo emerge da un altro con una soglia: tutti e due, o nessuno."
    : tp && soglia.trim() && (!Number.isInteger(so) || so < 1) ? "La soglia è un intero da 1 in su."
    : tp && (pt === undefined || (pt != null && pt < 0)) ? "La portata è un numero non negativo, o vuota."
    : errMod >= 0 ? `Modificatore ${errMod + 1}: scegli la misura e scrivi un numero.` : "";
  const cm = (i: number, x: Partial<RigaMod>) => setMods((xs) => xs.map((m, j) => (j === i ? { ...m, ...x } : m)));
  function salva() {
    const b: Corpo = { nome: nome.trim(), descrizione: descrizione.trim() || null };
    if (tp) Object.assign(b, { emerge_da_id: emerge, emerge_soglia: soglia.trim() ? so : null, portata: pt ?? null });
    if (legge) b.flag = flag;
    if (governo) b.modificatori = mods.map((m) => ({ misura_id: m.misura as number, tipo: m.tipo, valore: numero(m.valore) as number }));
    onSalva(b, `«${nome.trim()}» salvato.`);
  }
  return (
    <form className="mi-def" onSubmit={(e) => { e.preventDefault(); if (!errore) salva(); }}>
      <Campo label="Nome" largo><input className="input" value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      {tp && (
        <>
          <Campo label="Emerge da" title="Ogni «soglia» possedimenti di quel tipo fanno uno di questo (cinque città fanno una provincia)">
            <SceltaId opzioni={pezziDi(dati, "tipo_possedimento", emerge).filter((x) => x.id !== p.id)} value={emerge} onChange={setEmerge} vuota="Nessuno" label="Emerge da" />
          </Campo>
          <Campo label="Soglia"><input className="input num" inputMode="numeric" value={soglia} onChange={(e) => setSoglia(e.target.value)} /></Campo>
          <Campo label="Portata" title="Quanto lontano arriva (per la mappa emergente); un possedimento può averne una sua">
            <input className="input num" inputMode="decimal" value={portata} onChange={(e) => setPortata(e.target.value)} />
          </Campo>
        </>
      )}
      {legge && (
        <fieldset className="mi-fs ab-largo">
          <legend className="label">Chi può succedere</legend>
          {FLAG.map((f) => (
            <label key={f.k} className="mi-check small" title={f.title}>
              <input type="checkbox" checked={flag.includes(f.k)} onChange={(e) => setFlag((xs) => (e.target.checked ? [...xs, f.k] : xs.filter((x) => x !== f.k)))} /> {f.nome}
            </label>
          ))}
        </fieldset>
      )}
      {governo && (
        <div className="mi-blocco ab-largo">
          <span className="label" title="Sommano alla misura del dominio, poi la aumentano in percentuale">Modificatori sul dominio</span>
          {mods.length === 0 && <p className="small muted">Nessuno.</p>}
          {mods.map((m, i) => (
            <div key={i} className="rg-riga-mod">
              <SceltaId opzioni={pezziDi(dati, "misura", m.misura)} value={m.misura} onChange={(id) => cm(i, { misura: id })} label="Misura" />
              <select className="input rg-corto" aria-label="Come" value={m.tipo} onChange={(e) => cm(i, { tipo: e.target.value as RigaMod["tipo"] })}>
                <option value="somma">somma</option><option value="aumenta">aumenta %</option>
              </select>
              <input className="input num rg-num" inputMode="decimal" aria-label="Valore" value={m.valore} onChange={(e) => cm(i, { valore: e.target.value })} />
              <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" onClick={() => setMods((xs) => xs.filter((_, j) => j !== i))}>✕</button>
            </div>
          ))}
          <div><button type="button" className="btn ghost rg-mini" onClick={() => setMods((xs) => [...xs, { misura: null, tipo: "somma", valore: "" }])}>+ Modificatore</button></div>
        </div>
      )}
      {/* D515: ciò che il tipo dà a chi vive o si trova in un possedimento di quel tipo */}
      {tp && <div className="ab-largo"><ConcessioniFonte fonte={{ tipo: "tipo_possedimento", id: p.id }} titolo="Ciò che dà a chi ci vive o ci si trova" /></div>}
      <div className="row ab-largo">
        <button type="button" className={`btn ${p.archiviato ? "" : "danger"}`} disabled={busy} title={p.archiviato ? "Torna a proporsi" : "Non si propone più; chi lo usa lo conserva"}
          onClick={() => onSalva({ archiviato: !p.archiviato }, p.archiviato ? `«${p.nome}» riportato nel catalogo.` : `«${p.nome}» archiviato.`)}>
          {p.archiviato ? "Riporta nel catalogo" : "Archivia"}</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button className="btn primary" type="submit" disabled={busy || !!errore}>Salva</button>
      </div>
    </form>
  );
}

/* ---------------- la moneta di conto (D323–D326) ---------------- */
function MonetaDiContoBox({ dati, onCambiato }: { dati: Dati; onCambiato: () => void }) {
  const [m, setM] = useState<MonetaDiConto | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [scelta, setScelta] = useState<number | null>(null);
  const { busy, run, toast } = useAzione();
  useEffect(() => { regniApi.monetaDiConto().then((x) => { setM(x); setScelta(x.moneta?.id ?? null); }).catch((e) => setErr(errorText(e))); }, []);
  async function cambia() {
    if (scelta == null || !m) return;
    const nome = dati.voci.find((v) => v.id === scelta)?.nome ?? "la nuova moneta";
    if (!await conferma(`Fare di ${nome} la moneta di conto? I valori degli oggetti e i cambi dei regni si riscalano: il valore relativo di ogni cosa resta lo stesso.`)) return;
    const x = await run(() => regniApi.impostaMonetaDiConto(scelta));
    if (x) { setM(x); onCambiato(); toast("REGNI", [`La moneta di conto è ${x.moneta?.nome ?? nome}.`, ...x.note]); }
  }
  return (
    <Win title="Moneta di conto" className="mi-sez" right={<span className="chip muted" title="Vale sempre 1; per cambiare unità si cambia la moneta di conto">vale 1</span>}>
      <InlineError message={err} />
      {!m ? (!err && <Loading />) : (
        <>
          <p className="small">{m.moneta ? `Oggi: ${m.moneta.nome}` : "Nessuna moneta di conto."}{m.categoria ? ` · valute fra «${m.categoria.nome}»` : ""}. Un regno senza moneta vale questa.</p>
          <div className="mi-veloce">
            <SceltaId opzioni={dati.valute} value={scelta} onChange={setScelta} label="Moneta di conto" disabled={busy} />
            <button type="button" className="btn primary rg-mini" disabled={busy || scelta == null || scelta === m.moneta?.id} onClick={cambia}>Cambia</button>
          </div>
        </>
      )}
    </Win>
  );
}
