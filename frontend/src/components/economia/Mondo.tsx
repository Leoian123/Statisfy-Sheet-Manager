/*
 * Economia · Mondo (D607; A011 §6). Solo il Master. Per ogni luogo con una taglia e ogni categoria di mercato: il giro
 * d'affari, la scorta, la pressione di adesso, di quanto il prezzo è spostato e fra quanto torna al suo valore. Il
 * Master scrive la pressione (zero = la azzera) con un motivo, e ciò che fa il mercato: quanto pesa ogni misura nella
 * taglia dei luoghi, quanto gira ogni categoria. Ogni riga apre gli scambi e le correzioni che l'hanno mossa, e «Nuovo
 * evento» porta al calendario con il luogo scelto (D641). Nessun conto qui: i numeri arrivano dal server.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { economiaApi, type MercatoRiga, type Mondo as Dati, type MosseMercato } from "../../api/economia";
import { numeroScritto, testoNumero, testoPressione, testoSegue, testoSpostamento, titoloScambio, valoreDiMercato } from "../../lib/economia";
import { durataBreve, testoOrologio } from "../../lib/missioni";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";

const chiave = (r: MercatoRiga) => `${r.luogo.id}:${r.categoria.id}`;

function Scrivi({ r, onScrivi }: { r: MercatoRiga; onScrivi: (valore: number, motivo: string) => void }) {
  const [valore, setValore] = useState(String(Math.round(r.pressione * 100) / 100));
  const [motivo, setMotivo] = useState("");
  const n = numeroScritto(valore);
  const m = motivo.trim();
  return (
    <div className="ec-mondo-scrivi stack">
      <div className="ec-master">
        <div className="field ec-rit"><label className="label" htmlFor={`ec-mp-${chiave(r)}`}>Valore</label>
          <input className="input" id={`ec-mp-${chiave(r)}`} inputMode="decimal" value={valore} onChange={(e) => setValore(e.target.value)} /></div>
        <div className="field"><label className="label" htmlFor={`ec-mm-${chiave(r)}`}>Motivo</label>
          <input className="input" id={`ec-mm-${chiave(r)}`} maxLength={200} value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="una carovana, una carestia…" /></div>
        <button type="button" className="btn tv-mini" disabled={n == null || !m} onClick={() => onScrivi(n ?? 0, m)}>Scrivi</button>
        <button type="button" className="btn tv-mini" disabled={!m || r.pressione === 0} onClick={() => onScrivi(0, m)}>Azzera</button>
      </div>
      <p className="xs muted">Quanto vale la merce mossa, nella moneta di conto. Più di zero = comprata (il prezzo sale); meno di zero = venduta (il prezzo scende). Da qui si riassorbe al ritmo del giro.
        {r.ritocco && <> Ultima correzione: {testoPressione(r.ritocco.valore)} · «{r.ritocco.motivo}»{r.ritocco.ora_gioco != null && <> · {testoOrologio(r.ritocco.ora_gioco)}</>}.</>}</p>
    </div>
  );
}

/** Ciò che ha mosso la riga: gli scambi, con quanto hanno premuto, e le correzioni del Master, dal più recente. */
function Mosse({ r }: { r: MercatoRiga }) {
  const [dati, setDati] = useState<MosseMercato | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    economiaApi.mosse(r.luogo.id, r.categoria.id).then((x) => { if (vivo) setDati(x); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [r.luogo.id, r.categoria.id, r.pressione]);
  if (err) return <InlineError message={err} />;
  if (dati == null) return <Loading />;
  if (dati.mosse.length === 0) return <p className="small muted">Nessuno scambio e nessuna correzione hanno mosso questo mercato.</p>;
  return (
    <div className="stack">
      <ul className="ec-reg scroll-y">{dati.mosse.map((m, i) => m.scambio
        ? <li key={`s${m.scambio.id}`} className="ec-reg-riga">
          <div className="ec-reg-h"><span className="ec-reg-t small">{titoloScambio(m.scambio)}</span>
            <span className="xs muted ec-reg-q">{m.scambio.ora_gioco != null ? testoOrologio(m.scambio.ora_gioco) : ""}</span></div>
          <div className="xs muted">n. {m.scambio.id} · ha premuto di {testoPressione(m.preme ?? 0)}</div></li>
        : m.ritocco && <li key={`r${i}`} className="ec-reg-riga">
          <div className="ec-reg-h"><span className="ec-reg-t small">Correzione del Master: «{m.ritocco.motivo}»</span>
            <span className="xs muted ec-reg-q">{m.ritocco.ora_gioco != null ? testoOrologio(m.ritocco.ora_gioco) : ""}</span></div>
          <div className="xs muted">pressione scritta a {testoPressione(m.ritocco.valore)} · da qui il conto riparte</div></li>)}</ul>
      {dati.altre > 0 && <p className="xs muted">Altri {dati.altre} più vecchi non sono nell'elenco.</p>}
      <p className="xs muted">Ogni scambio si apre per intero nel <Link to="/economia?vista=registro">Registro</Link>, con il suo numero.</p>
    </div>
  );
}

function Numero({ id, nome, valore, etichetta, onSalva }: { id: string; nome: string; valore: number | null; etichetta: string; onSalva: (v: number | null) => void }) {
  const [testo, setTesto] = useState(valore == null ? "" : String(valore));
  const v = valoreDiMercato(testo);
  const cambiato = v.ok && v.valore !== valore;
  return (
    <li className="ec-mondo-num">
      <label className="small ec-riga-t" htmlFor={id}>{nome}</label>
      <input className="input" id={id} inputMode="decimal" aria-label={`${etichetta} di ${nome}`} aria-invalid={!v.ok} value={testo} placeholder="—"
        onChange={(e) => setTesto(e.target.value)} />
      <button type="button" className="btn tv-mini" disabled={!cambiato} onClick={() => v.ok && onSalva(v.valore)}>Salva</button>
    </li>
  );
}

export function Mondo() {
  const toast = useToast();
  const [dati, setDati] = useState<Dati | null>(null);
  const [aperto, setAperto] = useState<string | null>(null);
  const [mosse, setMosse] = useState<string | null>(null);
  const [luogo, setLuogo] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const leggi = useCallback(async () => {
    try { setDati(await economiaApi.mondo()); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, []);
  usePolling(leggi, 15000, [leggi]);

  async function fai(che: () => Promise<Dati>, detto: string) {
    setErr(null);
    try { setDati(await che()); toast("MONDO", [detto], { gold: true }); } catch (e) { setErr(errorText(e)); void leggi(); }
  }

  if (dati == null) return <><InlineError message={err} />{!err && <Loading />}</>;
  const luoghi = [...new Map(dati.righe.map((r) => [r.luogo.id, r.luogo.nome])).entries()];
  const righe = luogo ? dati.righe.filter((r) => String(r.luogo.id) === luogo) : dati.righe;
  const reg = dati.regole;
  return (
    <div className="ec-mondo stack">
      <InlineError message={err} />
      <div className="row">
        <div className="field ec-filtro"><label className="label" htmlFor="ec-mondo-luogo">Luogo</label>
          <select className="input" id="ec-mondo-luogo" value={luogo} onChange={(e) => setLuogo(e.target.value)}>
            <option value="">tutti</option>{luoghi.map(([id, nome]) => <option key={id} value={id}>{nome}</option>)}</select></div>
        <span className="xs muted">Orologio del mondo: {testoOrologio(dati.ora)}</span>
        <Link className="btn tv-mini" to={`/master/calendario?nuovo=${luogo ? `luogo:${luogo}` : "mondo"}`}
          title="Una carestia, una fiera, una peste: un evento che, mentre dura, cambia ciò che il luogo cerca o produce e le sue misure">
          Nuovo evento{luogo ? ` di ${luoghi.find(([id]) => String(id) === luogo)?.[1] ?? "questo luogo"}` : ""}…</Link>
      </div>
      {righe.length === 0
        ? <p className="small muted">Nessun mercato: serve un luogo con una misura che pesa nella taglia, e una categoria con un giro.</p>
        : <div className="ec-mondo-t scroll-y"><table className="ec-mondo-tab">
          <thead><tr><th scope="col">Luogo</th><th scope="col">Categoria</th><th scope="col" className="ec-n" title="Quanto vale la merce che il luogo scambia da solo in un giorno, nella moneta di conto">Giro al giorno</th>
            <th scope="col" className="ec-n" title={`Il giro di ${testoNumero(reg.mercato_scorta_giorni ?? 0)} giorni`}>Scorta</th><th scope="col" className="ec-n">Pressione</th>
            <th scope="col" className="ec-n" title={`Fra −${testoNumero(reg.mercato_tetto ?? 0)}% e +${testoNumero(reg.mercato_tetto ?? 0)}%`}>Prezzo</th><th scope="col" className="ec-n">Torna in</th><th scope="col" aria-label="Azioni" /></tr></thead>
          <tbody>{righe.map((r, i) => {
            const k = chiave(r);
            return [
              <tr key={k} className={r.pressione !== 0 ? "is-mosso" : undefined}>
                <th scope="row" className="small">{r.luogo.nome}{r.segue && righe[i - 1]?.luogo.id !== r.luogo.id && <span className="xs muted ec-mondo-segue" title="Il valore delle merci qui non si scosta da quello del mercato più grande oltre il costo del viaggio">{testoSegue(r.segue)}</span>}</th><td className="small">{r.categoria.nome}</td>
                <td className="ec-n">{testoNumero(r.giro)}</td><td className="ec-n">{testoNumero(r.scorta)}</td>
                <td className="ec-n">{testoPressione(r.pressione)}</td>
                <td className={`ec-n${r.spostamento > 0 ? " ec-su" : r.spostamento < 0 ? " ec-giu" : ""}`}>{testoSpostamento(r.spostamento)}</td>
                <td className="ec-n">{r.torna_in != null ? durataBreve(r.torna_in) : "—"}</td>
                <td><button type="button" className="btn tv-mini" aria-expanded={aperto === k} onClick={() => { setAperto(aperto === k ? null : k); setMosse(null); }}>Pressione</button>
                  <button type="button" className="btn tv-mini" aria-expanded={mosse === k} title="Gli scambi e le correzioni che hanno mosso questo mercato"
                    onClick={() => { setMosse(mosse === k ? null : k); setAperto(null); }}>Scambi</button></td>
              </tr>,
              aperto === k && <tr key={`${k}-s`}><td colSpan={8}><Scrivi r={r} onScrivi={(valore, motivo) => { void fai(() => economiaApi.pressione(r.luogo.id, r.categoria.id, valore, motivo), `${r.luogo.nome}, «${r.categoria.nome}»: ${testoPressione(valore)}`); setAperto(null); }} /></td></tr>,
              mosse === k && <tr key={`${k}-m`}><td colSpan={8}><Mosse r={r} /></td></tr>,
            ];
          })}</tbody></table></div>}

      <details className="ec-mondo-fa">
        <summary className="label">Che cosa fa il mercato</summary>
        <div className="ec-mondo-due">
          <div className="stack">
            <span className="label" title="La taglia di un luogo è la somma delle sue misure, ciascuna per il suo peso. Vuoto = la misura non conta.">Peso delle misure nella taglia</span>
            <ul className="ec-mondo-lista">{dati.misure.map((m) => <Numero key={`${m.id}:${m.peso}`} id={`ec-peso-${m.id}`} nome={m.nome} valore={m.peso} etichetta="Peso"
              onSalva={(v) => void fai(() => economiaApi.peso(m.id, v), `${m.nome}: peso ${v == null ? "tolto" : testoNumero(v)}`)} />)}</ul>
          </div>
          <div className="stack">
            <span className="label" title={`Valore della merce al giorno, nella moneta di conto, in un luogo di taglia ${testoNumero(reg.mercato_taglia_riferimento ?? 0)}. Vuoto = la categoria non ha un mercato.`}>Giro delle categorie</span>
            <ul className="ec-mondo-lista scroll-y">{dati.categorie.map((c) => <Numero key={`${c.id}:${c.giro}`} id={`ec-giro-${c.id}`} nome={c.nome} valore={c.giro} etichetta="Giro"
              onSalva={(v) => void fai(() => economiaApi.giro(c.id, v), `${c.nome}: giro ${v == null ? "tolto" : testoNumero(v)}`)} />)}</ul>
          </div>
        </div>
        <p className="xs muted">Giro di un luogo = taglia × giro della categoria ÷ {testoNumero(reg.mercato_taglia_riferimento ?? 0)}. Scorta = giro × {testoNumero(reg.mercato_scorta_giorni ?? 0)} giorni.
          Il prezzo si sposta di pressione ÷ scorta, fino a ±{testoNumero(reg.mercato_tetto ?? 0)}%. Un luogo con una distanza verso uno più grande ne segue i prezzi, entro {testoNumero(reg.mercato_costo_viaggio ?? 0)}% per ogni ora di viaggio. Questi numeri sono regole dell'economia e si cambiano fra le regole.</p>
        <div className="row"><button type="button" className="btn tv-mini" onClick={async () => {
          setErr(null);
          try { const r = await economiaApi.ricostruisci(); setDati(r.mondo); toast("MONDO", [`Pressione ricostruita dal registro: ${r.righe} ${r.righe === 1 ? "mercato mosso" : "mercati mossi"}`], { gold: true }); } catch (e) { setErr(errorText(e)); }
        }}>Ricostruisci dal registro</button>
          <span className="xs muted">Rifà il conto della pressione dagli scambi e dalle correzioni, in ordine.</span></div>
      </details>
    </div>
  );
}
