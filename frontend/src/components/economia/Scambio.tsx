/*
 * Economia · Scambio (D605, D615, D616, D619, D622; A011 §6). Chi agisce compone «Dai» e «Ricevi»; le monete non le
 * scrive nessuno: il conguaglio lo calcola il server e l'anteprima ne dice il perché, riga per riga. Per scegliere con
 * quali monete pagare, chi agisce le aggiunge a «Dai». Il Master sceglie il luogo e può ritoccare il prezzo con un
 * motivo. Se chi compone decide anche per la controparte lo scambio si esegue subito; altrimenti resta una proposta
 * (un'offerta al prezzo), che la controparte trova qui sotto.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { errorText } from "../../api/client";
import { economiaApi, type LuogoScambio, type Merce } from "../../api/economia";
import { offerteApi, type AnteprimaScambio, type DestinatariOfferta, type MonetaCorpo, type Offerta, type Parte } from "../../api/offerte";
import { oggettiApi } from "../../api/oggetti";
import { useAppData } from "../../auth/AppData";
import { useAuth } from "../../auth/AuthContext";
import {
  aggiungiRiga, avvisoResto, chiaveParte, corpoScambio, decidePer, importo, parteDaChiave, quantitaValida, ritoccoValido, scelteLato,
  testoRicchezza, type RigaScambio, type Scelta,
} from "../../lib/economia";
import { conQualita, copieScelte, type SceltaOpere } from "../../lib/alPosto";
import { usePolling } from "../../lib/usePolling";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { AlPosto } from "../offerte/AlPosto";
import { Anteprima } from "./Anteprima";

export interface Precompilato { da: string; a: string; dai: RigaScambio[]; ricevi: RigaScambio[]; luogo_id: number | null }

function Lato({ titolo, righe, scelte, setRighe, vuoto }: {
  titolo: string; righe: RigaScambio[]; scelte: Scelta[]; setRighe: (r: RigaScambio[]) => void; vuoto: string;
}) {
  const sue = scelte.filter((s) => !s.dal_catalogo), catalogo = scelte.filter((s) => s.dal_catalogo);
  const opzione = (s: Scelta) => <option key={s.id} value={s.id}>{s.nome}{s.max != null ? ` (${s.max})` : ""}</option>;
  return (
    <div className="ec-lato">
      <span className="label">{titolo}</span>
      {righe.map((r, i) => (
        <div key={r.oggetto_id} className="off-voce">
          <span className="small off-voce-n">{r.nome}{r.dal_catalogo && <span className="xs muted"> · dal catalogo</span>}</span>
          <input className="input" type="number" min={1} max={r.max} aria-label={`Quantità di ${r.nome}`} value={r.quantita}
            onChange={(e) => setRighe(righe.map((x, j) => (j === i ? { ...x, quantita: quantitaValida(e.target.value, x.max) } : x)))} />
          {r.max != null && <span className="xs muted">su {r.max}</span>}
          <button type="button" className="btn ghost icon" aria-label={`Togli ${r.nome}`} onClick={() => setRighe(righe.filter((_, j) => j !== i))}>✕</button>
        </div>))}
      {scelte.length > 0 ? (
        <select className="input" value="" aria-label={`Aggiungi a «${titolo}»`}
          onChange={(e) => { const s = scelte.find((x) => x.id === Number(e.target.value)); if (s) setRighe(aggiungiRiga(righe, s)); }}>
          <option value="">+ aggiungi…</option>
          {catalogo.length > 0 ? <><optgroup label="Ciò che ha">{sue.map(opzione)}</optgroup><optgroup label="Dal catalogo">{catalogo.map(opzione)}</optgroup></> : sue.map(opzione)}
        </select>) : !righe.length && <span className="xs muted">{vuoto}</span>}
    </div>
  );
}

const vociTesto = (o: Offerta, lato: "dai" | "chiedi") => o.voci.filter((v) => v.lato === lato).map((v) => `${v.quantita} × ${conQualita(v)}`).join(", ");

/** Un'offerta al prezzo aperta: il suo prezzo di adesso e ciò che chi guarda può farne. */
function Aperta({ o, onFatto }: { o: Offerta; onFatto: () => void }) {
  const { user } = useAuth();
  const { chars } = useAppData();
  const toast = useToast();
  const [an, setAn] = useState<AnteprimaScambio | null>(null);
  const [merce, setMerce] = useState<Merce | null>(null);
  const [paga, setPaga] = useState<RigaScambio[]>([]);
  const [ok, setOk] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const monete: MonetaCorpo[] | null = paga.length ? paga.map((r) => ({ oggetto_id: r.oggetto_id, quantita: r.quantita })) : null;
  // D683: le opere date al posto di ciò che è chiesto; il prezzo è il loro, e si legge prima di eseguire
  const [alPosto, setAlPosto] = useState<Record<number, SceltaOpere>>({});
  const copie = copieScelte(o.voci, alPosto);
  const firma = JSON.stringify({ monete, copie });

  const leggi = useCallback(async () => {
    try { setAn(await offerteApi.anteprimaDi(o.id, JSON.parse(firma))); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [o.id, firma]);
  useEffect(() => { void leggi(); }, [leggi]);

  const pagaLaControparte = !!an?.paga && chiaveParte(an.paga) === chiaveParte(o.a);
  const decide = decidePer(user, an?.paga, chars ?? []);
  // chi accetta e paga sceglie le sue monete (D615): servono quelle che ha
  useEffect(() => {
    if (!pagaLaControparte || !o.puoi.decidere || merce) return;
    economiaApi.merce({ tipo: o.a.tipo, id: o.a.id }).then(setMerce, () => undefined);
  }, [pagaLaControparte, o.puoi.decidere, o.a.tipo, o.a.id, merce]);
  const resto = an ? avvisoResto(an, decide) : null;
  const scelte = scelteLato((merce?.voci ?? []).filter((v) => v.moneta), [], false, paga);

  async function fai(esito: "accetta" | "rifiuta" | "ritira") {
    setErr(null);
    try {
      const r = await offerteApi.decidi(o.id, esito, esito === "accetta" ? { prezzo_visto: an?.prezzo ?? null, monete: pagaLaControparte ? monete : null, resto_mancante_accettato: pagaLaControparte && ok, copie } : {});
      toast("SCAMBIO", [`${o.da.nome} ⇄ ${o.a.nome}: ${r.stato}.`, ...r.note.slice(0, 5)], { gold: esito === "accetta" });
      onFatto();
    } catch (e) { setErr(errorText(e)); void leggi(); }
  }
  async function rivedi() {
    setErr(null);
    try { setAn(await offerteApi.rivedi(o.id, resto?.puoConfermare && !pagaLaControparte ? ok : undefined)); toast("SCAMBIO", ["Prezzo rivisto: ora vale quello di adesso."]); } catch (e) { setErr(errorText(e)); }
  }

  return (
    <div className="ec-aperta">
      <div className="small"><b>{o.da.nome}</b> propone a <b>{o.a.nome}</b>
        {vociTesto(o, "dai") && <> · dà {vociTesto(o, "dai")}</>}{vociTesto(o, "chiedi") && <> · riceve {vociTesto(o, "chiedi")}</>}</div>
      {o.puoi.decidere && o.voci.map((v) => v.id != null && (
        <AlPosto key={v.id} nome={v.nome ?? ""} servono={v.quantita} comuni={v.comuni} opere={v.opere ?? []} scelta={alPosto[v.id] ?? {}}
          onScelta={(s) => setAlPosto((x) => ({ ...x, [v.id as number]: s }))} />))}
      {an && <Anteprima an={an} />}
      {an?.cambiato && copie.length > 0 && <p className="hint warn small">{o.da.nome} non ha visto questo prezzo: per dare quell'opera rifiuta e fai tu una proposta con l'opera.</p>}
      {pagaLaControparte && o.puoi.decidere && merce && (
        <Lato titolo={`${o.a.nome} paga con (vuoto = le monete proposte)`} righe={paga} scelte={scelte} setRighe={setPaga} vuoto="Non ha monete." />)}
      {resto && <label className="small row ec-resto"><input type="checkbox" checked={ok} disabled={!resto.puoConfermare} onChange={(e) => setOk(e.target.checked)} /> {resto.testo}{resto.puoConfermare && " Confermo."}</label>}
      <InlineError message={err} />
      <div className="row off-azioni">
        {o.puoi.decidere && <>
          <button type="button" className="btn primary tv-mini" disabled={!an?.si_puo || (!!resto && pagaLaControparte && !ok)} onClick={() => fai("accetta")}>Esegui</button>
          <button type="button" className="btn ghost tv-mini" onClick={() => fai("rifiuta")}>Rifiuta</button></>}
        {o.puoi.ritirare && <button type="button" className="btn ghost tv-mini" onClick={() => fai("ritira")}>Ritira</button>}
        {o.puoi.ritirare && an && (an.cambiato || (!!resto && !pagaLaControparte && resto.puoConfermare)) &&
          <button type="button" className="btn tv-mini" title="Il prezzo di adesso diventa quello che hai visto" onClick={rivedi}>Rivedi il prezzo</button>}
        {!o.puoi.decidere && <span className="xs muted">In attesa di chi decide per {o.a.nome}.</span>}
      </div>
    </div>
  );
}

export function Scambio({ pgId, pre, onFatto }: { pgId: number | null; pre?: Precompilato | null; onFatto?: () => void }) {
  const { user } = useAuth();
  const { chars, refreshChars } = useAppData();
  const toast = useToast();
  const master = user?.role === "master";
  const [dest, setDest] = useState<DestinatariOfferta | null>(null);
  const [luoghi, setLuoghi] = useState<LuogoScambio[]>([]);
  const [catalogo, setCatalogo] = useState<Scelta[]>([]);
  const [da, setDa] = useState(master ? "" : pgId != null ? `pg:${pgId}` : "");
  const [a, setA] = useState("");
  const [dai, setDai] = useState<RigaScambio[]>([]);
  const [ricevi, setRicevi] = useState<RigaScambio[]>([]);
  const [merceDa, setMerceDa] = useState<Merce | null>(null);
  const [merceA, setMerceA] = useState<Merce | null>(null);
  const [luogo, setLuogo] = useState("");
  const [ritocco, setRitocco] = useState({ valore: "", motivo: "" });
  const [an, setAn] = useState<AnteprimaScambio | null>(null);
  const [ok, setOk] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [aperte, setAperte] = useState<Offerta[]>([]);
  const [giro, setGiro] = useState(0);  // dopo uno scambio le borse si rileggono

  useEffect(() => { if (!master) { setDa(pgId != null ? `pg:${pgId}` : ""); setDai([]); } }, [master, pgId]);
  useEffect(() => {
    if (!master && pgId == null) return;
    offerteApi.destinatari(master ? null : pgId).then(setDest, (e) => setErr(errorText(e)));
  }, [master, pgId]);
  useEffect(() => {
    if (!master) return;
    economiaApi.luoghi().then(setLuoghi, () => undefined);
    oggettiApi.sezione().then((s) => setCatalogo(s.oggetti.filter((o) => o.stato !== "archiviata").map((o) => ({ id: o.id, nome: o.nome }))), () => undefined);
  }, [master]);
  // lo scambio contrario proposto dal registro (D609)
  useEffect(() => {
    if (!pre) return;
    setDa(pre.da); setA(pre.a); setDai(pre.dai); setRicevi(pre.ricevi); setLuogo(master && pre.luogo_id != null ? String(pre.luogo_id) : "");
  }, [pre, master]);

  const daParte = useMemo(() => parteDaChiave(da), [da]);
  const aParte = useMemo(() => parteDaChiave(a), [a]);
  useEffect(() => {
    setMerceDa(null);
    if (daParte) economiaApi.merce(daParte, master ? null : pgId).then(setMerceDa, () => undefined);
  }, [daParte, master, pgId, giro]);
  useEffect(() => {
    setMerceA(null);
    if (aParte) economiaApi.merce(aParte, master ? null : pgId).then(setMerceA, () => undefined);
  }, [aParte, master, pgId, giro]);

  const leggiAperte = useCallback(async () => {
    const tutte = await offerteApi.elenco(master ? null : pgId);
    setAperte(tutte.filter((o) => o.stato === "aperta" && o.al_prezzo));
  }, [master, pgId]);
  usePolling(leggiAperte, 10000, [leggiAperte]);

  // ciò che una parte dà dal catalogo lo scrive il Master, per un PNG (D500)
  const sceltaDai = scelteLato(merceDa?.voci ?? null, catalogo, master && daParte?.tipo === "npc", dai);
  // di chi non si vede la borsa (un altro PG) si chiedono le monete della campagna (D327)
  const valute: Scelta[] = (dest?.valute ?? []).map((v) => ({ id: v.id, nome: v.nome }));
  const sceltaRicevi = merceA ? scelteLato(merceA.voci, catalogo, master && aParte?.tipo === "npc", ricevi)
    : valute.filter((v) => !ricevi.some((r) => r.oggetto_id === v.id));

  const opzioni = useMemo(() => ({ luogo_id: master && luogo ? Number(luogo) : null, ritocco: master ? ritocco : undefined }), [master, luogo, ritocco]);
  const pronto = !!daParte && !!aParte && da !== a && (dai.length > 0 || ricevi.length > 0);
  const firma = pronto ? JSON.stringify(corpoScambio(daParte as Parte, aParte as Parte, dai, ricevi, opzioni)) : "";
  const ultima = useRef(0);
  useEffect(() => {
    if (!firma) { setAn(null); return; }
    const n = ++ultima.current;
    const t = window.setTimeout(() => {
      offerteApi.anteprima(JSON.parse(firma)).then((x) => { if (n === ultima.current) { setAn(x); setErr(null); } },
        (e) => { if (n === ultima.current) { setAn(null); setErr(errorText(e)); } });
    }, 300);
    return () => window.clearTimeout(t);
  }, [firma, giro]);
  useEffect(() => { setOk(false); }, [firma]);

  const esegue = decidePer(user, aParte, chars ?? []);  // decide anche per la controparte: lo scambio avviene subito
  const pagaChiAgisce = !!an?.paga && !!daParte && chiaveParte(an.paga) === chiaveParte(daParte);
  const resto = an ? avvisoResto(an, decidePer(user, an.paga, chars ?? [])) : null;
  const restoDaConfermare = !!resto && resto.puoConfermare && (pagaChiAgisce || esegue) && !ok;
  const ritoccoMonco = master && (ritocco.valore.trim() !== "" || ritocco.motivo.trim() !== "") && !ritoccoValido(ritocco);

  async function invia() {
    if (!daParte || !aParte || !an) return;
    setErr(null); setBusy(true);
    try {
      const o = await offerteApi.crea(corpoScambio(daParte, aParte, dai, ricevi, { ...opzioni, prezzo_visto: an.prezzo, resto_mancante_accettato: pagaChiAgisce && ok }));
      if (esegue) {
        try {
          const r = await offerteApi.decidi(o.id, "accetta", { prezzo_visto: an.prezzo, resto_mancante_accettato: !pagaChiAgisce && ok });
          toast("SCAMBIO", r.note.slice(0, 6), { gold: true });
        } catch (e) {
          setErr(`${errorText(e)} La proposta resta qui sotto, fra quelle in attesa.`);
        }
      } else {
        toast("SCAMBIO", [`Proposta inviata a ${o.a.nome}.`, o.a.tipo === "npc" ? "Per un PNG decide il Master." : "La trova in Economia, fra le proposte in attesa."], { gold: true });
      }
      setDai([]); setRicevi([]); setRitocco({ valore: "", motivo: "" }); setGiro((x) => x + 1);
      void leggiAperte(); refreshChars(); onFatto?.();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }

  const parti = dest ? [...dest.pg.map((x) => ({ k: `pg:${x.id}`, n: x.nome, g: "Personaggi" })), ...dest.npc.map((x) => ({ k: `npc:${x.id}`, n: x.nome, g: "PNG" }))] : [];
  const scelteParti = (escludi: string) => (["Personaggi", "PNG"] as const).map((g) => (
    <optgroup key={g} label={g}>{parti.filter((p) => p.g === g && p.k !== escludi).map((p) => <option key={p.k} value={p.k}>{p.n}</option>)}</optgroup>));
  const nomeDi = (k: string) => parti.find((p) => p.k === k)?.n ?? (chars ?? []).find((c) => `pg:${c.id}` === k)?.name ?? "";
  const ricDa = merceDa?.ricchezza ? testoRicchezza(merceDa.ricchezza) : null;
  const ricA = merceA?.ricchezza ? testoRicchezza(merceA.ricchezza) : null;

  if (!master && pgId == null) return <p className="small muted">Serve un personaggio per scambiare.</p>;
  return (
    <div className="ec-scambio">
      <div className="ec-comp stack">
        <div className="off-parti">
          {master && <div className="field"><label className="label" htmlFor="ec-da">Chi agisce</label>
            <select className="input" id="ec-da" value={da} onChange={(e) => { setDa(e.target.value); setDai([]); }}>
              <option value="">scegli…</option>{scelteParti(a)}</select></div>}
          <div className="field"><label className="label" htmlFor="ec-a">{master ? "Controparte" : "Con chi scambi"}</label>
            <select className="input" id="ec-a" value={a} onChange={(e) => { setA(e.target.value); setRicevi([]); }}>
              <option value="">scegli…</option>{scelteParti(da)}</select></div>
        </div>
        {daParte && aParte && <div className="ec-lati">
          <div>
            <Lato titolo={`${nomeDi(da) || "Chi agisce"} dà`} righe={dai} scelte={sceltaDai} setRighe={setDai} vuoto="Non ha nulla da dare." />
            {ricDa && <p className="xs muted" title={ricDa.dettaglio}>{ricDa.testo}</p>}
          </div>
          <div>
            <Lato titolo={`${nomeDi(da) || "Chi agisce"} riceve`} righe={ricevi} scelte={sceltaRicevi} setRighe={setRicevi}
              vuoto={merceA ? `${nomeDi(a)} non ha nulla in borsa.` : "Scegli la controparte."} />
            {ricA && <p className="xs muted" title={ricA.dettaglio}>{nomeDi(a)} · {ricA.testo}</p>}
          </div>
        </div>}
        {daParte && aParte && <p className="xs muted">Le monete del conguaglio non si scrivono: le calcola il prezzo. Per scegliere con quali monete paghi, aggiungile a ciò che dai; una moneta data o chiesta da sola è un cambio di valuta.</p>}
        {master && daParte && aParte && <div className="ec-master">
          <div className="field"><label className="label" htmlFor="ec-luogo">Luogo</label>
            <select className="input" id="ec-luogo" value={luogo} onChange={(e) => setLuogo(e.target.value)}>
              <option value="">quello della controparte</option>
              {luoghi.map((l) => <option key={l.id} value={l.id}>{l.nome}{l.regno ? ` (${l.regno})` : ""}</option>)}</select></div>
          <div className="field ec-rit"><label className="label" htmlFor="ec-rit">Ritocco %</label>
            <input className="input" id="ec-rit" inputMode="decimal" placeholder="es. 15 o -10" value={ritocco.valore} onChange={(e) => setRitocco({ ...ritocco, valore: e.target.value })} /></div>
          <div className="field ec-mot"><label className="label" htmlFor="ec-mot">Motivo del ritocco</label>
            <input className="input" id="ec-mot" maxLength={200} placeholder="es. fiera delle armi" value={ritocco.motivo} onChange={(e) => setRitocco({ ...ritocco, motivo: e.target.value })} /></div>
        </div>}
        {ritoccoMonco && <p className="hint warn small">Un ritocco è una percentuale diversa da zero con il suo motivo: finché manca uno dei due non vale.</p>}
      </div>
      <div className="ec-prev stack">
        {an ? <Anteprima an={an} /> : <p className="small muted">{pronto ? "Calcolo il prezzo…" : "Scegli le parti e che cosa si scambia: qui compare il prezzo, riga per riga."}</p>}
        {an && resto && <label className="small row ec-resto"><input type="checkbox" checked={ok} disabled={!resto.puoConfermare} onChange={(e) => setOk(e.target.checked)} /> {resto.testo}{resto.puoConfermare && " Confermo."}</label>}
        <InlineError message={err} />
        {an && <div className="row">
          <button type="button" className="btn primary" disabled={busy || !an.si_puo || restoDaConfermare || ritoccoMonco} onClick={invia}>{esegue ? "Esegui" : "Proponi"}</button>
          <span className="xs muted">{esegue ? "Tutto passa insieme; se manca qualcosa non passa niente." : `Decide chi risponde per ${nomeDi(a)}: fino ad allora nulla si muove.`}
            {an.prezzo != null && an.paga && <> Prezzo: {importo(an.pagamento?.dovuto ?? Math.abs(an.prezzo))}.</>}</span>
        </div>}
      </div>
      {aperte.length > 0 && <div className="ec-attesa stack">
        <span className="label">Proposte in attesa ({aperte.length})</span>
        {aperte.map((o) => <Aperta key={o.id} o={o} onFatto={() => { setGiro((x) => x + 1); void leggiAperte(); refreshChars(); onFatto?.(); }} />)}
      </div>}
    </div>
  );
}
