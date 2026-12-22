/*
 * Economia · Scadenze (D612, D624–D627). I pagamenti che scattano sull'orologio: paga, debito, tributo e affitto
 * sono la stessa cosa con dati diversi. Il Master li crea, li registra quando scattano, li ferma e li chiude; il
 * giocatore vede quelli che toccano i suoi personaggi. Che cosa si deve, lo stato, il tesoriere di una cassa e gli
 * arretrati (le richieste aperte) arrivano dal server.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../../api/client";
import { economiaApi, type LuogoScambio, type Scadenza } from "../../api/economia";
import { offerteApi, type DestinatariOfferta } from "../../api/offerte";
import { oggettiApi } from "../../api/oggetti";
import { useAppData } from "../../auth/AppData";
import { conferma } from "../../lib/conferma";
import { testoOrologio } from "../../lib/missioni";
import { NOMI_UNITA } from "../../lib/regniMaster";
import { MODULO_VUOTO, MONDO, contoScadenza, corpoScadenza, esitoRegistrazione, quantoScadenza, rigaScadenza, testoArretrato, type ModuloScadenza } from "../../lib/scadenze";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";

function Parte({ id, etichetta, valore, set, dest, luoghi }: {
  id: string; etichetta: string; valore: string; set: (v: string) => void; dest: DestinatariOfferta | null; luoghi: LuogoScambio[];
}) {
  return (
    <div className="field"><label className="label" htmlFor={id}>{etichetta}</label>
      <select className="input" id={id} value={valore} onChange={(e) => set(e.target.value)}>
        <option value="">Scegli…</option>
        <option value={MONDO}>Il mondo (nessuno)</option>
        <optgroup label="Personaggi">{(dest?.pg ?? []).map((p) => <option key={p.id} value={`pg:${p.id}`}>{p.nome}</option>)}</optgroup>
        <optgroup label="PNG">{(dest?.npc ?? []).map((p) => <option key={p.id} value={`npc:${p.id}`}>{p.nome}</option>)}</optgroup>
        <optgroup label="La cassa di un luogo">{luoghi.map((l) => <option key={l.id} value={`luogo:${l.id}`}>{l.nome}</option>)}</optgroup>
      </select></div>
  );
}

function Durata({ id, etichetta, quanto, unita, set, aiuto }: {
  id: string; etichetta: string; quanto: string; unita: string; set: (quanto: string, unita: string) => void; aiuto: string;
}) {
  return (
    <div className="field"><label className="label" htmlFor={id} title={aiuto}>{etichetta}</label>
      <div className="row ec-sc-dur">
        <input className="input num" id={id} inputMode="decimal" value={quanto} onChange={(e) => set(e.target.value, unita)} />
        <select className="input" aria-label={`${etichetta}: unità`} value={unita} onChange={(e) => set(quanto, e.target.value)}>
          {NOMI_UNITA.map((u) => <option key={u.k} value={u.k}>{u.nome}</option>)}</select>
      </div></div>
  );
}

function Nuova({ onFatta }: { onFatta: () => void }) {
  const [m, setM] = useState<ModuloScadenza>(MODULO_VUOTO);
  const [dest, setDest] = useState<DestinatariOfferta | null>(null);
  const [luoghi, setLuoghi] = useState<LuogoScambio[]>([]);
  const [oggetti, setOggetti] = useState<{ id: number; nome: string }[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    offerteApi.destinatari(null).then(setDest, (e) => setErr(errorText(e)));
    economiaApi.luoghi().then(setLuoghi, () => undefined);
    oggettiApi.sezione().then((s) => setOggetti(s.oggetti.filter((o) => o.stato !== "archiviata").map((o) => ({ id: o.id, nome: o.nome }))), () => undefined);
  }, []);
  const p = (x: Partial<ModuloScadenza>) => setM({ ...m, ...x });

  async function crea() {
    const corpo = corpoScadenza(m);
    if (typeof corpo === "string") { setErr(corpo); return; }
    setErr(null); setBusy(true);
    try { await economiaApi.creaScadenza(corpo); setM(MODULO_VUOTO); onFatta(); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  return (
    <details className="ec-sc-nuova">
      <summary className="label">＋ Nuova scadenza</summary>
      <div className="ec-sc-form">
        <div className="field ec-sc-largo"><label className="label" htmlFor="ec-sc-testo">Che cos'è</label>
          <input className="input" id="ec-sc-testo" maxLength={500} placeholder="Paga di bottega, affitto, tributo, rata del debito…" value={m.testo} onChange={(e) => p({ testo: e.target.value })} /></div>
        <Parte id="ec-sc-da" etichetta="Chi paga" valore={m.da} set={(da) => p({ da })} dest={dest} luoghi={luoghi} />
        <Parte id="ec-sc-a" etichetta="Chi incassa" valore={m.a} set={(a) => p({ a })} dest={dest} luoghi={luoghi} />
        <div className="field"><label className="label" htmlFor="ec-sc-cosa">In che cosa</label>
          <select className="input" id="ec-sc-cosa" value={m.oggetto} onChange={(e) => p({ oggetto: e.target.value })}>
            <option value="">Monete (un importo)</option>{oggetti.map((o) => <option key={o.id} value={o.id}>{o.nome}</option>)}</select></div>
        <div className="field"><label className="label" htmlFor="ec-sc-quanto">Quanto per volta</label>
          <input className="input num" id="ec-sc-quanto" inputMode="decimal" value={m.quanto} onChange={(e) => p({ quanto: e.target.value })} /></div>
        <Durata id="ec-sc-ogni" etichetta="Ogni" quanto={m.ogniQuanto} unita={m.ogniUnita} set={(ogniQuanto, ogniUnita) => p({ ogniQuanto, ogniUnita })}
          aiuto="Ogni quanto ricorre; vuoto = una volta sola" />
        <Durata id="ec-sc-tra" etichetta="La prima fra" quanto={m.traQuanto} unita={m.traUnita} set={(traQuanto, traUnita) => p({ traQuanto, traUnita })}
          aiuto="Fra quanto scatta la prima volta; vuoto = alla prima ricorrenza" />
        <div className="field"><label className="label" htmlFor="ec-sc-res" title="Un debito: quanto si deve in tutto. Ogni pagamento lo abbassa; a zero la scadenza è finita. Vuoto = senza fine">Totale da pagare</label>
          <input className="input num" id="ec-sc-res" inputMode="decimal" placeholder="senza fine" value={m.residuo} onChange={(e) => p({ residuo: e.target.value })} /></div>
      </div>
      <InlineError message={err} />
      <div className="row"><button type="button" className="btn primary" disabled={busy} onClick={crea}>Crea la scadenza</button></div>
    </details>
  );
}

function Riga({ s, master, busy, onRegistra, onAttiva, onChiudi }: {
  s: Scadenza; master: boolean; busy: boolean; onRegistra: (s: Scadenza) => void; onAttiva: (s: Scadenza) => void; onChiudi: (s: Scadenza) => void;
}) {
  const conto = contoScadenza(s), arretrato = testoArretrato(s);
  return (
    <li className={`ec-reg-riga ec-sc-riga${s.stato === "finita" ? " is-finita" : ""}`}>
      <div className="ec-reg-h">
        <span className="ec-reg-t small"><b>{s.testo || "Pagamento"}</b></span>
        {s.stato !== "attiva" && <span className={`chip ${s.stato === "ferma" ? "warn" : "muted"}`}>{s.stato_nome.toLowerCase()}</span>}
        {s.attivo && <span className="xs muted ec-reg-q" title={s.calendario.testo}>prossima: {testoOrologio(s.prossima_ora)}</span>}
      </div>
      <div className="small ec-sc-chi">{rigaScadenza(s)}</div>
      {conto && <div className="xs muted">{conto}</div>}
      {s.scattato > 0 && s.dovuto != null && (
        <div className="row ec-sc-scattata">
          <span className="small" title={s.avviso ?? undefined}>Scattata{s.scattato > 1 ? ` ${s.scattato} volte` : ""}: si devono {quantoScadenza(s, s.dovuto)}.</span>
          {master && <button type="button" className="btn primary tv-mini" disabled={busy} onClick={() => onRegistra(s)}>Registra il pagamento</button>}
        </div>)}
      {arretrato && <div className="xs ec-sc-arr" title={s.arretrati.map((a) => a.motivo).filter(Boolean).join("\n")}>{arretrato}
        {master && <> · <Link to="/richieste">decidi nelle richieste</Link></>}</div>}
      {master && <div className="row ec-sc-azioni">
        {s.stato !== "finita" && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => onAttiva(s)}>{s.attivo ? "Ferma" : "Riprendi"}</button>}
        <button type="button" className="btn ghost tv-mini" disabled={busy} title="La scadenza sparisce; ciò che ha pagato resta nel registro" onClick={() => onChiudi(s)}>Chiudi</button>
      </div>}
    </li>
  );
}

export function Scadenze({ pgId, master, onFatto }: { pgId: number | null; master: boolean; onFatto: () => void }) {
  const { chars, refreshChars } = useAppData();
  const toast = useToast();
  const [voci, setVoci] = useState<Scadenza[] | null>(null);
  const [filtro, setFiltro] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const di = master ? (filtro ? Number(filtro) : null) : pgId;

  const leggi = useCallback(async () => {
    try { setVoci((await economiaApi.scadenze(di)).scadenze); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [di]);
  usePolling(leggi, 15000, [leggi]);

  async function fai(azione: () => Promise<unknown>) {
    setErr(null); setBusy(true);
    try { await azione(); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); void leggi(); }
  }
  const registra = (s: Scadenza) => fai(async () => {
    const r = await economiaApi.registraScadenza(s.id);
    toast("SCADENZA", esitoRegistrazione(r), { gold: r.pagamento.manca === 0 });
    refreshChars(); onFatto();
  });
  const attiva = (s: Scadenza) => fai(() => economiaApi.modificaScadenza(s.id, { attivo: !s.attivo }));
  const chiudi = async (s: Scadenza) => {
    if (await conferma(`Chiudere «${s.testo || "Pagamento"}»? Ciò che ha pagato resta nel registro.`)) void fai(() => economiaApi.chiudiScadenza(s.id));
  };

  if (!master && pgId == null) return <p className="small muted">Serve un personaggio per leggere le sue scadenze.</p>;
  return (
    <div className="ec-scadenze stack">
      {master && <Nuova onFatta={() => void leggi()} />}
      {master && <div className="field ec-filtro"><label className="label" htmlFor="ec-sc-pg">Di chi</label>
        <select className="input" id="ec-sc-pg" value={filtro} onChange={(e) => setFiltro(e.target.value)}>
          <option value="">tutti</option>{(chars ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>}
      <InlineError message={err} />
      {voci == null ? <Loading /> : voci.length === 0
        ? <p className="small muted">{master ? "Nessuna scadenza: una paga, un affitto, un tributo o un debito si creano qui sopra." : "Nessun pagamento che ricorre o scade ti riguarda."}</p>
        : <ul className="ec-reg scroll-y">{voci.map((s) => <Riga key={s.id} s={s} master={master} busy={busy} onRegistra={registra} onAttiva={attiva} onChiudi={chiudi} />)}</ul>}
    </div>
  );
}
