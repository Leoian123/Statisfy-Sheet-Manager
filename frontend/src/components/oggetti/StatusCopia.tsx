/* Gli status messi su una copia sola (D714, D715), solo Master: una trappola fra le pagine di quel libro, la maledizione di
   quella spada. Valgono le regole di ogni status (accumuli, soglia, combinazioni), e l'usura è uno di loro (D716). Ciò che concedono va a chi quella copia la
   ha, la indossa o la studia, e lo si scrive in Catalogo → Status. Qui si dice anche quanto sono nascosti. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../../api/client";
import { oggettiApi } from "../../api/oggetti";
import { statusApi } from "../../api/status";
import type { IstanzaOggetto } from "../../api/types";
import type { Risposte } from "../../api/generated/tipi";
import { durataBreve } from "../../lib/missioni";
import { occultaDa, testoOcculta } from "../../lib/oggetti";
import { DurataCampo } from "../missioni/Pezzi";
import { SceltaRicerca } from "../SceltaRicerca";
import { RivelaA } from "../visione/RivelaA";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { Finestra, type DopoGesto } from "./GestioneOggetti";

type Def = Risposte["SezStatus"]["status"][number];
type Modo = "tutti" | "lettura" | "nessuno";

/** Quanto è nascosto: per tutti, per chi ha una certa Lettura, per nessuno. */
function Nascosto({ id, modo, n, set, disabled }: { id: string; modo: Modo; n: string; set: (m: Modo, n: string) => void; disabled?: boolean }) {
  return (
    <span className="row" style={{ gap: 6 }}>
      <select className="input" id={id} aria-label="Chi se ne accorge" value={modo} disabled={disabled} onChange={(e) => set(e.target.value as Modo, n)}>
        <option value="nessuno">nessuno</option>
        <option value="lettura">Lettura almeno</option>
        <option value="tutti">tutti</option>
      </select>
      {modo === "lettura" && <input className="input num md-val" inputMode="numeric" aria-label="Lettura che serve" placeholder="20" value={n} disabled={disabled} onChange={(e) => set(modo, e.target.value)} />}
    </span>
  );
}

export function StatusCopia({ istanza, chiudi, onFatto }: { istanza: IstanzaOggetto; chiudi: () => void; onFatto?: DopoGesto }) {
  const toast = useToast();
  const [defs, setDefs] = useState<Def[] | null>(null);
  const [righe, setRighe] = useState(istanza.status ?? []);
  const [copia, setCopia] = useState(istanza.id);
  const [status, setStatus] = useState("");
  const [durata, setDurata] = useState<number | null | undefined>(null);
  const [modo, setModo] = useState<Modo>("nessuno");
  const [n, setN] = useState("");
  const [stack, setStack] = useState("1");
  const [valore, setValore] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    statusApi.catalogo().then((r) => { if (vivo) setDefs(r.status.filter((s) => !s.archiviata)); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  // prima quelli che da una copia fanno qualcosa
  const daCopia = (s: Def) => [...s.concessioni, ...s.concessioni_ereditate].some((c) => c.vale_se) || !!s.soglia || !!s.alla_scadenza || ["rotto", "non_si_vende", "non_si_cede"].some((f) => s.flags.includes(f));
  const opzioni = useMemo(() => (defs ?? []).map((s) => ({ value: String(s.id), nome: s.nome, dettaglio: s.descrizione || undefined, gruppo: daCopia(s) ? "Fanno qualcosa da un oggetto" : "Gli altri" }))
    .sort((a, b) => a.gruppo.localeCompare(b.gruppo) || a.nome.localeCompare(b.nome, "it")), [defs]);
  const def = defs?.find((s) => String(s.id) === status);
  const occulta = occultaDa(modo, n);
  const nStack = Number(stack), nValore = valore.trim() === "" ? 0 : Number(valore.replace(",", "."));
  const guasto = !def ? "" : !Number.isInteger(nStack) || nStack < 1 ? "Gli accumuli sono un intero da 1 in su." : !Number.isFinite(nValore) ? "L'intensità è un numero." : durata === undefined ? "La durata non è scritta bene." : occulta === undefined ? "La Lettura che serve è un intero da 1 in su." : "";

  function scegli(v: string) {
    setStatus(v);
    setDurata(defs?.find((s) => String(s.id) === v)?.durata_suggerita_s ?? null);
  }
  async function fai(gesto: () => Promise<Risposte["OggettiStatusEsito"]>, testo: string) {
    setBusy(true); setErr(null);
    try {
      const r = await gesto();
      setRighe(r.a.istanze.find((x) => x.id === r.id)?.status ?? []);
      setCopia(r.id);
      toast("OGGETTI", [testo, ...r.note]);
      onFatto?.([r.a]);
      return true;
    } catch (e) { setErr(errorText(e)); return false; } finally { setBusy(false); }
  }
  async function metti() {
    if (!def || guasto || durata === undefined || occulta === undefined) return;
    if (await fai(() => oggettiApi.mettiStatus(copia, { status_id: def.id, ...(durata ? { durata_s: durata } : {}), stack: nStack, valore: nValore, occulta }), `«${def.nome}» è su «${istanza.nome}».`)) {
      setStatus(""); setDurata(null); setStack("1"); setValore("");
    }
  }
  return (
    <Finestra titolo={`Status su «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{busy ? "" : guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Chiudi</button>
      <button type="button" className="btn primary" disabled={busy || !def || !!guasto} onClick={metti}>Metti</button>
    </>}>
      <p className="small muted ogg-testo">Vale solo per questa copia{copia === istanza.id && istanza.quantita > 1 ? `: ne prende una delle ${istanza.quantita} della pila` : ""}. Ciò che lo status concede va a chi ha, indossa o studia l'oggetto.</p>
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={{ maxHeight: 200 }}>
          {righe.map((r) => (
            <li key={r.id} className="md-riga">
              <b className="small" title={r.descrizione || undefined}>{r.nome}{r.stack > 1 ? ` ×${r.stack}` : ""}{r.valore ? ` (${r.valore.toLocaleString("it-IT")})` : ""}</b>
              <span className="xs muted">{r.finche_origine ? "finché chi l'ha messo lo mantiene" : r.durata_s != null ? `ancora ${durataBreve(r.durata_s)}` : "finché non lo togli"}{r.messo_da ? ` · messo da ${r.messo_da}` : ""} · {testoOcculta(r)}</span>
              {r.occulta !== 0 && <button type="button" className="btn ghost tv-mini" disabled={busy} title="Da adesso lo vede chiunque abbia questa copia" onClick={() => fai(() => oggettiApi.cambiaStatus(r.id, { occulta: 0 }), `«${r.nome}»: ora si vede.`)}>Mostra a tutti</button>}
              {r.occulta !== null && <button type="button" className="btn ghost tv-mini" disabled={busy} title="Da adesso non se ne accorge nessuno" onClick={() => fai(() => oggettiApi.cambiaStatus(r.id, { occulta: null }), `«${r.nome}»: ora è nascosto.`)}>Nascondi</button>}
              {r.occulta !== 0 && <RivelaA dato={{ tipo: "status", id: r.id, nome: r.nome }} />}
              <button type="button" className="btn icon ghost" disabled={busy} aria-label={`Togli ${r.nome}`} title="Togli" onClick={() => fai(() => oggettiApi.togliStatus(r.id), `«${r.nome}» tolto.`)}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <div className="ogg-campi">
        <div className="field">
          <label className="label">Status</label>
          <SceltaRicerca label="Quale status" placeholder={defs ? "Cerca uno status…" : "Carico…"} value={status} opzioni={opzioni} onChange={scegli} />
        </div>
        <div className="field">
          <label className="label" htmlFor="sc-durata" title="Passa con il tempo di chi ha la copia">Quanto dura</label>
          <DurataCampo key={status} id="sc-durata" valore={durata ?? null} placeholder="sempre" onChange={setDurata} />
        </div>
        <div className="field">
          <label className="label" htmlFor="sc-stack" title="Se ce l'ha già, si sommano">Accumuli</label>
          <input className="input num md-val" id="sc-stack" inputMode="numeric" value={stack} onChange={(e) => setStack(e.target.value)} />
        </div>
        <div className="field">
          <label className="label" htmlFor="sc-valore">Intensità</label>
          <input className="input num md-val" id="sc-valore" inputMode="decimal" placeholder="0" value={valore} onChange={(e) => setValore(e.target.value)} />
        </div>
        <div className="field">
          <label className="label" htmlFor="sc-occ" title="Chi ha la copia lo vede prima di aprirla, indossarla o studiarla">Chi se ne accorge</label>
          <Nascosto id="sc-occ" modo={modo} n={n} set={(m, x) => { setModo(m); setN(x); }} />
        </div>
      </div>
      {def && !daCopia(def) && <p className="hint warn">«{def.nome}» da un oggetto non concede niente: scrivi in Catalogo → Status che cosa dà «su un oggetto».</p>}
      <InlineError message={err} />
    </Finestra>
  );
}
