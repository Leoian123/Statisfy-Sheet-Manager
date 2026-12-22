/*
 * Economia · Guadagno (D610, D632; A011 §5). Le voci del guadagno di un portatore, riletto dal registro: quanto valgono
 * adesso, su quale periodo, di che cosa sono fatte e da quali scambi vengono. Sceglierne una lascia solo i suoi scambi.
 * Sotto, quanto è costato ciò che ha. Il giocatore legge i suoi personaggi, il Master chiunque.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { economiaApi, type Guadagno as Dati } from "../../api/economia";
import { offerteApi, type DestinatariOfferta } from "../../api/offerte";
import { chiaveParte, importo, parteDaChiave } from "../../lib/economia";
import { fattiDi, testoCose, testoFuori, testoGrandezze, testoValoreVoce, testoVoceLetta } from "../../lib/guadagno";
import { testoOrologio } from "../../lib/missioni";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";

export function Guadagno({ pgId, master }: { pgId: number | null; master: boolean }) {
  const [dest, setDest] = useState<DestinatariOfferta | null>(null);
  const [scelta, setScelta] = useState("");
  const [letto, setLetto] = useState<{ di: string; dati: Dati } | null>(null);
  const [voce, setVoce] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { if (master) offerteApi.destinatari(null).then(setDest, (e) => setErr(errorText(e))); }, [master]);
  const primo = dest?.pg[0];
  const di = master ? scelta || (primo ? chiaveParte({ tipo: "pg", id: primo.id }) : "") : pgId != null ? `pg:${pgId}` : "";

  const leggi = useCallback(async () => {
    const p = parteDaChiave(di);
    if (!p) return;
    try { const dati = await economiaApi.guadagno(p); setLetto({ di, dati }); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [di]);
  usePolling(leggi, 15000, [leggi]);

  if (!master && pgId == null) return <p className="small muted">Serve un personaggio per leggere il suo guadagno.</p>;
  const dati = letto?.di === di ? letto.dati : null;  // mai i numeri di chi era scelto prima
  const aperta = dati?.voci.find((v) => v.id === voce) ?? null;
  const fatti = dati ? fattiDi(dati, aperta?.id ?? null) : [];
  return (
    <div className="stack">
      {master && <div className="field ec-filtro"><label className="label" htmlFor="ec-gu-di">Di chi</label>
        <select className="input" id="ec-gu-di" value={di} onChange={(e) => { setScelta(e.target.value); setVoce(null); }}>
          <optgroup label="Personaggi">{(dest?.pg ?? []).map((p) => <option key={p.id} value={`pg:${p.id}`}>{p.nome}</option>)}</optgroup>
          <optgroup label="PNG">{(dest?.npc ?? []).map((p) => <option key={p.id} value={`npc:${p.id}`}>{p.nome}</option>)}</optgroup></select></div>}
      <InlineError message={err} />
      {dati == null ? (err ? null : <Loading />) : <>
        {dati.voci.length === 0
          ? <p className="small muted">Nessuna voce del guadagno.{master && <> Si scrivono in <Link to="/master/catalogo/guadagno">Catalogo → Guadagno</Link>.</>}</p>
          : <ul className="ec-gu-voci">{dati.voci.map((v) => (
            <li key={v.id}><button type="button" className={`ec-gu-voce${v.id === aperta?.id ? " attiva" : ""}`} aria-pressed={v.id === aperta?.id} title={v.descrizione || v.nome}
              onClick={() => setVoce(v.id === aperta?.id ? null : v.id)}>
              <span className="ec-gu-n small">{v.nome}</span><span className="ec-gu-v">{testoValoreVoce(v.valore)}</span>
              <span className="xs muted">{testoVoceLetta(v)}</span>
              {v.grandezze.length > 0 && <span className="xs">{testoGrandezze(v.grandezze)}</span>}
              {testoFuori(v.fuori) && <span className="xs warn-t">{testoFuori(v.fuori)}</span>}
            </button></li>))}</ul>}
        <span className="label">{aperta ? `Da dove viene: ${aperta.nome}` : "Da quali scambi"} ({fatti.length})</span>
        {fatti.length === 0 ? <p className="small muted">{aperta ? "Nessuno scambio nel periodo." : "Nessuno scambio."}</p>
          : <ul className="ec-reg scroll-y">{fatti.map((f, i) => (
            <li key={f.scambio_id != null ? `s${f.scambio_id}` : `m${i}`} className="ec-reg-riga">
              <div className="ec-reg-h"><span className="ec-reg-t small">{f.controparte ? `${f.controparte.nome}: ` : ""}{testoCose(f)}</span>
                <span className="xs muted ec-reg-q">{f.ora_gioco != null ? testoOrologio(f.ora_gioco) : "senza data"}</span></div>
              <div className="xs muted">{f.scambio_id != null ? `n. ${f.scambio_id} · ` : ""}{f.causa_nome}
                {f.grandezze.length > 0 && ` · ${testoGrandezze(f.grandezze)}`}{f.fuori > 0 && ` · ${testoFuori(f.fuori)}`}</div>
            </li>))}</ul>}
        {dati.altri > 0 && <p className="xs muted">Altri {dati.altri} più vecchi non sono nell'elenco; i valori li contano.</p>}
        {dati.costi.length > 0 && <details className="ec-gu-costi"><summary className="label" title="Quanto è costata in media una copia: ciò che si è pagato, o il valore di ciò che è arrivato in dono">Quanto è costato ciò che ha ({dati.costi.length})</summary>
          <ul className="ec-mov scroll-y">{dati.costi.map((c) => (
            <li key={c.oggetto_id} className="ec-riga small"><span className="ec-riga-t">{c.copie + c.ignote} × {c.nome}
              {c.ignote > 0 && <span className="xs muted"> · {c.ignote === 1 ? "1 dal costo non definito" : `${c.ignote} dal costo non definito`}</span>}</span>
              <span className="ec-num">{c.medio != null ? importo(c.medio) : "—"}</span></li>))}</ul></details>}
      </>}
    </div>
  );
}
