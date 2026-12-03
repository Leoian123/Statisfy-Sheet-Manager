/* Pezzi comuni delle schermate del Master per organizzazioni e reputazione (D329–D336): i dati per i menu (tipi,
   organizzazioni, PG, PNG, esemplari, voci del catalogo), l'azione con l'errore del server leggibile, la scelta di un
   bersaglio per id, l'editor dei requisiti d'ingresso. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { gruppiApi } from "../../api/gruppi";
import { missioniApi, type VoceEditor } from "../../api/missioni";
import { GENERI_REQUISITO, organizzazioniApi, type OrgBreve, type Requisito, type RequisitoIn, type TipoOrg } from "../../api/organizzazioni";
import {
  NOMI_GENERE, VOCE_DEL_GENERE, chiaveBersaglio, erroreRequisiti, requisitiDa, type BozzaRequisito,
} from "../../lib/organizzazioniMaster";
import { SceltaId, type Opz } from "../regni/Comuni";
import { useToast } from "../Toast";

export interface DatiOrg {
  tipi: TipoOrg[]; organizzazioni: OrgBreve[]; pg: Opz[]; npc: Opz[]; creature: Opz[]; voci: VoceEditor[];
}

/** Tutto ciò che serve ai menu. `ricarica` rilegge solo tipi e organizzazioni. */
export function useDatiOrg() {
  const [dati, setDati] = useState<DatiOrg | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([organizzazioniApi.elenco(), gruppiApi.elenco(), missioniApi.voci()])
      .then(([o, g, v]) => {
        if (!vivo) return;
        setDati({ ...o, pg: g.portatori.pg ?? [], npc: g.portatori.npc ?? [], creature: g.portatori.creatura ?? [], voci: v.voci });
        setErrore(null);
      })
      .catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  const ricarica = useCallback(async () => {
    try {
      const o = await organizzazioniApi.elenco();
      setDati((d) => d && { ...d, ...o });
    } catch (e) { setErrore(errorText(e)); }
  }, []);
  return { dati, errore, ricarica };
}

/** Le voci del catalogo di un tipo (razza, titolo, classe, regno, dio). */
export const vociDi = (voci: VoceEditor[], tipo: string): Opz[] => voci.filter((v) => v.tipo === tipo).map((v) => ({ id: v.id, nome: v.nome }));

/** Un'azione: il pulsante si ferma, l'errore del server arriva come messaggio leggibile (nel riquadro e nel toast). */
export function useAzioneOrg() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  async function run<T>(fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(true);
    setErrore(null);
    try { return await fn(); } catch (e) {
      const t = errorText(e);
      setErrore(t);
      toast("ORGANIZZAZIONI", [t], { bad: true });
      return undefined;
    } finally { setBusy(false); }
  }
  return { busy, run, toast, errore, setErrore };
}

/** I bersagli della reputazione (D333): PNG, dei, organizzazioni. */
export interface Bersagli { npc: Opz[]; dei: Opz[]; organizzazioni: Opz[] }
export const bersagliDa = (d: { npc: Opz[]; voci: VoceEditor[]; organizzazioni: OrgBreve[] }): Bersagli => ({
  npc: d.npc, dei: vociDi(d.voci, "dio"),
  organizzazioni: d.organizzazioni.filter((o) => !o.archiviata).map((o) => ({ id: o.id, nome: `${o.nome} (${o.tipo.nome ?? "?"})` })),
});
/** Per chi non ha già i dati (l'editor delle missioni): li legge una volta all'apertura. */
export function useBersagli(): { bersagli: Bersagli | null; errore: string | null } {
  const [bersagli, setB] = useState<Bersagli | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([organizzazioniApi.elenco(), gruppiApi.elenco(), missioniApi.voci()])
      .then(([o, g, v]) => { if (vivo) setB(bersagliDa({ npc: g.portatori.npc ?? [], voci: v.voci, organizzazioni: o.organizzazioni })); })
      .catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  return { bersagli, errore };
}

/** Un bersaglio: «npc:3», «dio:12», «organizzazione:7»; `extra` aggiunge opzioni in cima (es. il committente). */
export function SceltaBersaglio({ bersagli, value, onChange, label, disabled, extra, vuota }: {
  bersagli: Bersagli; value: string; onChange: (k: string) => void; label: string; disabled?: boolean;
  extra?: { value: string; nome: string }[]; vuota?: string;
}) {
  const gruppi: [string, string, Opz[]][] = [["organizzazione", "Organizzazioni", bersagli.organizzazioni], ["npc", "PNG", bersagli.npc], ["dio", "Dei", bersagli.dei]];
  return (
    <select className="input" aria-label={label} title={label} value={value} disabled={disabled} onChange={(e) => onChange(e.target.value)}>
      {!extra?.length && <option value="" disabled>{vuota ?? `${label}…`}</option>}
      {extra?.map((x) => <option key={x.value} value={x.value}>{x.nome}</option>)}
      {gruppi.map(([t, nome, opz]) => opz.length > 0 && (
        <optgroup key={t} label={nome}>{opz.map((o) => <option key={o.id} value={chiaveBersaglio(t, o.id)}>{o.nome}</option>)}</optgroup>
      ))}
    </select>
  );
}

/* ---------------- requisiti d'ingresso (D331) ---------------- */
export const bozzeRequisiti = (rs: Requisito[]): BozzaRequisito[] =>
  rs.map((r) => ({ genere: r.genere, voce_id: r.voce?.id ?? null, livello: r.livello != null ? String(r.livello) : "" }));

/** L'elenco intero dei requisiti d'ingresso di un'organizzazione o di un tipo: si salva tutto insieme. */
export function RequisitiEditor({ iniziali, voci, regni, busy, onSalva }: {
  iniziali: Requisito[]; voci: VoceEditor[]; regni: Opz[]; busy: boolean; onSalva: (righe: RequisitoIn[]) => Promise<unknown>;
}) {
  const [righe, setRighe] = useState<BozzaRequisito[]>(() => bozzeRequisiti(iniziali));
  useEffect(() => setRighe(bozzeRequisiti(iniziali)), [iniziali]);
  const errore = erroreRequisiti(righe);
  const cambia = (i: number, r: Partial<BozzaRequisito>) => setRighe((xs) => xs.map((x, j) => (j === i ? { ...x, ...r } : x)));
  const opzioni = (g: BozzaRequisito["genere"]): Opz[] => (g === "cittadinanza" ? regni : g === "livello" ? [] : vociDi(voci, VOCE_DEL_GENERE[g]));
  return (
    <div className="mi-blocco">
      {righe.length === 0 && <p className="small muted">Nessun requisito: entra chiunque (salvo esclusiva e numeri).</p>}
      {righe.map((r, i) => (
        <div key={i} className="rg-riga-mod">
          <select className="input og-genere" aria-label={`Requisito ${i + 1}: genere`} value={r.genere} disabled={busy}
            onChange={(e) => cambia(i, { genere: e.target.value as BozzaRequisito["genere"], voce_id: null })}>
            {GENERI_REQUISITO.map((g) => <option key={g} value={g}>{NOMI_GENERE[g]}</option>)}
          </select>
          {r.genere === "livello"
            ? <input className="input num" inputMode="numeric" aria-label={`Requisito ${i + 1}: livello minimo`} value={r.livello} disabled={busy}
                onChange={(e) => cambia(i, { livello: e.target.value })} />
            : <SceltaId opzioni={opzioni(r.genere)} value={r.voce_id} onChange={(id) => cambia(i, { voce_id: id })} label={NOMI_GENERE[r.genere]} disabled={busy} />}
          <button type="button" className="btn ghost icon" aria-label="Togli il requisito" title="Togli" disabled={busy}
            onClick={() => setRighe((xs) => xs.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      <div className="row">
        <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setRighe((xs) => [...xs, { genere: "livello", voce_id: null, livello: "" }])}>+ Requisito</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="button" className="btn primary rg-mini" disabled={busy || !!errore} onClick={() => onSalva(requisitiDa(righe))}>Salva i requisiti</button>
      </div>
    </div>
  );
}
