/* L'editor dei modificatori di un'abilità passiva o di uno status (passo 8, D112, D113). Una riga = un solo
   bersaglio, scelto dal catalogo per id (statistica, contributo di una statistica, risorsa, miracolo, abilità, status)
   o dall'elenco chiuso delle derivate, più il tipo e il valore. Un solo comportamento per tutti: nessuna regola dipende
   da chi la concede (un titolo, uno status, una specializzazione). Quando l'abilità vale lo dice la sua condizione
   d'uso («Vale usando»), non questo editor: qui compare solo un avviso se una riga, con quella condizione, non avrebbe
   mai effetto, e uno se una riga supera un limite del gioco (il tetto di critico e blocco, D116). Avvisi, non blocchi.
   Righe compatte: il testo intero di ognuna («STR −10%») compare passandoci sopra. Qui non si calcola nulla. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { modificatoriApi, type BersaglioMod, type Modificatore, type ParametroContributo, type TipoMod, type VocabolarioMod } from "../api/modificatori";
import {
  AIUTO_CONTRIBUTO, AVVISO_LIMITE, PARAMETRI_CONTRIBUTO, avvisiCondizione, avvisoLimite, bozzaVuota, conBersaglio, parametriDi, sugliOggetti, testoBozza, type BozzaModificatore,
} from "../lib/modificatori";

/** Il vocabolario dell'editor: letto una volta, condiviso da tutti gli editor della pagina. */
export function useVocabolarioMod(): { voc: VocabolarioMod | null; errore: string | null } {
  const [voc, setVoc] = useState<VocabolarioMod | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    modificatoriApi.vocabolario().then((v) => { if (vivo) setVoc(v); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  return { voc, errore };
}

const TIPO_BREVE: Record<TipoMod, string> = { imposta: "imposta a", somma: "somma", aumenta: "aumenta del %", tetto: "al massimo" };
const TIPO_AIUTO: Record<TipoMod, string> = {
  imposta: "Sostituisce il valore di partenza. Se più effetti impostano lo stesso valore, uno in corso (uno status) prevale su uno permanente (un'abilità passiva); fra pari vince l'ultimo attivato",
  somma: "Un bonus fisso, sommato dopo l'eventuale «imposta»",
  aumenta: "Una percentuale: tutte le percentuali si sommano e si applicano una volta sola, alla fine",
  tetto: "Un tetto: per ultimo, dopo ogni altra operazione, il valore non lo supera. Con più tetti vale il più basso (D395)",
};
const DALLA_FONTE = "Il valore non è scritto qui: è l'intensità di ciò che concede l'abilità. Per uno status è l'intensità scelta da chi lo applica («Potenziato al 20%»); per un titolo o un'altra fonte è il valore scritto nella concessione. Senza un'intensità la riga non dà nulla. Il numero accanto, se lo scrivi, moltiplica l'intensità: −1 la toglie invece di aggiungerla (D395)";

/** D611: la riga su Commercio di ciò che dipende dal guadagno non vale. Che cosa ne dipende cambia salvando un'altra voce
 *  (la passiva che legge il guadagno), quindi qui si rilegge dal server. */
function AvvisoGuadagno({ voce }: { voce: number }) {
  const [motivo, setMotivo] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    modificatoriApi.vocabolario(true).then((v) => { if (vivo) setMotivo(v.dal_guadagno.voci.includes(voce) ? v.dal_guadagno.motivo : null); }).catch(() => undefined);
    return () => { vivo = false; };
  }, [voce]);
  return motivo ? <p className="hint warn-t" role="status">La riga su Commercio non vale: {motivo}</p> : null;
}

export function ModificatoriEditor({ righe, onChange, ereditati, disabled, id = "mod", valeUsando, chi = "abilita", voce }: {
  righe: BozzaModificatore[]; onChange: (righe: BozzaModificatore[]) => void;
  /** righe che l'abilità riceve da altrove e che qui si leggono soltanto */
  ereditati?: Modificatore[]; disabled?: boolean; id?: string;
  /** D112: il nome dell'abilità della condizione d'uso («Vale usando»), se c'è: serve solo per l'avviso */
  valeUsando?: string | null;
  /** che cosa porta le righe: decide le parole dell'avviso sul limite del gioco (D116) */
  chi?: keyof typeof AVVISO_LIMITE;
  /** l'id di ciò che porta le righe, se esiste già: serve per l'avviso su Commercio e guadagno (D611) */
  voce?: number | null;
}) {
  const { voc, errore } = useVocabolarioMod();
  if (errore) return <p className="hint bad" role="alert">Elenco dei bersagli non disponibile: {errore}</p>;
  if (!voc) return <p className="small muted">Caricamento…</p>;
  const cambia = (i: number, p: Partial<BozzaModificatore>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const voci = <T extends { id: number; archiviata: boolean }>(lista: T[], scelto: number | null) =>
    lista.filter((v) => !v.archiviata || v.id === scelto);
  const limite = avvisoLimite(righe, chi);
  const avvisi = [...(limite ? [`${limite[0].toUpperCase()}${limite.slice(1)}: il tetto di critico e blocco è un limite del gioco. Vale lo stesso, chiunque conceda ${chi === "status" ? "lo status" : "l'abilità"}.`] : []),
                  ...avvisiCondizione(righe, voc, valeUsando)];
  const parContributo = voc.contributo?.parametri.map((p) => p.nome) ?? PARAMETRI_CONTRIBUTO;
  return (
    <div className="stack md-editor">
      {(ereditati?.length ?? 0) > 0 && (
        <p className="small muted" title={ereditati!.map((m) => m.testo).join("\n")}>
          Dal genitore: {ereditati!.map((m) => m.testo).join(" · ")}
        </p>
      )}
      {righe.length > 0 && (
        <ul className="md-righe scroll-y">
          {righe.map((b, i) => {
            const parametri = parametriDi(voc, b.derivata);
            return (
              <li key={b.id ?? `n${i}`} className="md-riga" title={testoBozza(b, voc)}>
                <select className="input md-cosa" value={b.bersaglio_tipo} aria-label={`Modificatore ${i + 1}: che cosa cambia`} disabled={disabled}
                        onChange={(e) => onChange(righe.map((r, k) => (k === i ? conBersaglio(r, e.target.value as BersaglioMod, voc) : r)))}>
                  {voc.bersagli.map((x) => <option key={x.v} value={x.v}>{x.nome}</option>)}
                </select>
                {b.bersaglio_tipo === "statistica" && (
                  <select className="input md-quale" value={b.statistica_id ?? ""} aria-label={`Modificatore ${i + 1}: statistica`} disabled={disabled}
                          onChange={(e) => cambia(i, { statistica_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.statistiche, b.statistica_id).map((s) => <option key={s.id} value={s.id} title={s.nome}>{s.codice} · {s.nome}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "contributo" && <>
                  <select className="input md-quale" value={b.statistica_id ?? ""} aria-label={`Modificatore ${i + 1}: statistica del contributo`} disabled={disabled}
                          title="Il contributo di questa statistica in ogni formula che la legge (Bonus Fortuna, Evasione, difese, massimi…)"
                          onChange={(e) => cambia(i, { statistica_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.statistiche, b.statistica_id).map((s) => <option key={s.id} value={s.id} title={s.nome}>{s.codice} · {s.nome}</option>)}
                  </select>
                  <select className="input md-par" value={b.parametro} aria-label={`Modificatore ${i + 1}: parametro del contributo`} disabled={disabled}
                          title={AIUTO_CONTRIBUTO[b.parametro as ParametroContributo] ?? "Fattore o divisore del contributo"}
                          onChange={(e) => cambia(i, { parametro: e.target.value })}>
                    {parContributo.map((p) => <option key={p} value={p} title={AIUTO_CONTRIBUTO[p]}>{p}</option>)}
                  </select>
                </>}
                {b.bersaglio_tipo === "risorsa_max" && (
                  <select className="input md-quale" value={b.risorsa_id ?? ""} aria-label={`Modificatore ${i + 1}: risorsa`} disabled={disabled}
                          onChange={(e) => cambia(i, { risorsa_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.risorse, b.risorsa_id).map((r) => <option key={r.id} value={r.id} title={r.nome}>{r.codice} max</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "rigenerazione" && (
                  <select className="input md-quale" value={b.risorsa_id ?? ""} aria-label={`Modificatore ${i + 1}: risorsa che rigenera`} disabled={disabled}
                          title="Quanto la risorsa rigenera a ogni tick, per ogni sua regola di rigenerazione (D476)"
                          onChange={(e) => cambia(i, { risorsa_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.risorse, b.risorsa_id).map((r) => <option key={r.id} value={r.id} title={r.nome}>Regen {r.codice}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "derivata" && <>
                  <select className="input md-quale" value={b.derivata} aria-label={`Modificatore ${i + 1}: valore derivato`} disabled={disabled}
                          onChange={(e) => cambia(i, { derivata: e.target.value, parametro: "" })}>
                    {voc.derivate.map((d) => <option key={d.chiave} value={d.chiave}>{d.nome}</option>)}
                  </select>
                  {parametri.length > 0 && (
                    <select className="input md-par" value={b.parametro} aria-label={`Modificatore ${i + 1}: parametro della formula`} disabled={disabled}
                            title="Il valore finale, oppure un numero dentro la formula (per esempio il divisore)"
                            onChange={(e) => cambia(i, { parametro: e.target.value })}>
                      <option value="">valore finale</option>
                      {parametri.map((p) => <option key={p.nome} value={p.nome}>{p.nome} (di base {String(p.predefinito).replace(".", ",")})</option>)}
                    </select>
                  )}
                </>}
                {b.bersaglio_tipo === "potenza" && (
                  <select className="input md-quale" value={b.abilita_id ?? ""} aria-label={`Modificatore ${i + 1}: miracolo`} disabled={disabled}
                          onChange={(e) => cambia(i, { abilita_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">tutti i miracoli</option>
                    {voci(voc.miracoli, b.abilita_id).map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "usi_ricarica" && (
                  <select className="input md-quale" value={b.abilita_id ?? ""} aria-label={`Modificatore ${i + 1}: abilità`} disabled={disabled}
                          title="Quante volte l'abilità si usa prima che parta la ricarica: di base 1, per ogni abilità"
                          onChange={(e) => cambia(i, { abilita_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.abilita ?? [], b.abilita_id).map((a) => <option key={a.id} value={a.id} title={a.tipo}>{a.nome}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "costo" && (
                  <select className="input md-quale" value={b.risorsa_id ?? ""} aria-label={`Modificatore ${i + 1}: risorsa del costo`} disabled={disabled}
                          title="Il costo dell'azione in corso, in quella risorsa. Non scende mai sotto zero. Su quali azioni vale lo dice «Vale usando» dell'abilità: senza, vale per ogni azione"
                          onChange={(e) => cambia(i, { risorsa_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">ogni costo dell'azione</option>
                    {voci(voc.risorse, b.risorsa_id).map((r) => <option key={r.id} value={r.id} title={r.nome}>{r.codice}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "intensita_status" && (
                  <select className="input md-quale" value={b.status_id ?? ""} aria-label={`Modificatore ${i + 1}: status`} disabled={disabled}
                          title="L'intensità di quello status (e dei suoi derivati) nel momento in cui un'azione di chi possiede l'abilità lo applica. Il numero cambiato resta scritto sullo status applicato"
                          onChange={(e) => cambia(i, { status_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.status ?? [], b.status_id).map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
                  </select>
                )}
                <select className="input md-tipo" value={b.tipo} aria-label={`Modificatore ${i + 1}: come`} title={TIPO_AIUTO[b.tipo]} disabled={disabled}
                        onChange={(e) => cambia(i, { tipo: e.target.value as TipoMod })}>
                  {voc.tipi.map((t) => <option key={t.v} value={t.v} title={TIPO_AIUTO[t.v]}>{TIPO_BREVE[t.v]}</option>)}
                </select>
                <input className="input num md-val" inputMode="decimal" value={b.valore}
                       disabled={disabled} aria-label={b.istanza ? `Modificatore ${i + 1}: fattore dell'intensità` : `Modificatore ${i + 1}: valore`}
                       title={b.istanza ? "Il fattore dell'intensità della fonte: vuoto = 1, −1 la toglie (D395)" : undefined}
                       placeholder={b.istanza ? "× 1" : b.tipo === "aumenta" ? "es. −10" : "numero"}
                       onChange={(e) => cambia(i, { valore: e.target.value })} />
                {(voc.etichette?.length ?? 0) > 0 && (
                  <select className="input md-contro" value={b.contro_etichetta_id ?? ""} aria-label={`Modificatore ${i + 1}: contro chi`} disabled={disabled}
                          title="Vale solo contro un bersaglio che porta questa etichetta (la sua specie, la sua razza o uno status che ha addosso): «+10% contro i non-morti» (D477). Agisce sul danno inflitto e, per «Quota dei requisiti», sugli oggetti che portano l'etichetta (D649)"
                          onChange={(e) => cambia(i, { contro_etichetta_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">{sugliOggetti(b) ? "per ogni oggetto" : "contro chiunque"}</option>
                    {voci(voc.etichette ?? [], b.contro_etichetta_id).map((x) => <option key={x.id} value={x.id}>{sugliOggetti(b) ? "per gli oggetti" : "contro"} {x.nome}</option>)}
                  </select>
                )}
                <label className="ab-check xs md-ist" title={DALLA_FONTE}>
                  <input type="checkbox" checked={b.istanza} disabled={disabled} onChange={(e) => cambia(i, { istanza: e.target.checked, valore: "" })} /> dalla fonte
                </label>
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli il modificatore ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} id={`${id}-nuovo`}
                onClick={() => onChange([...righe, bozzaVuota(voc)])}>+ Modificatore</button>
        {voc.statistiche.length > 1 && (
          <button type="button" className="btn ghost tv-mini" disabled={disabled}
                  title="Una riga per ogni statistica del catalogo, con lo stesso tipo e valore: poi le ritocchi"
                  onClick={() => {
                    const gia = new Set(righe.filter((r) => r.bersaglio_tipo === "statistica").map((r) => r.statistica_id));
                    const modello = righe.find((r) => r.bersaglio_tipo === "statistica") ?? bozzaVuota(voc);
                    onChange([...righe, ...voc.statistiche.filter((s) => !s.archiviata && !gia.has(s.id))
                      .map((s) => ({ ...modello, id: null, statistica_id: s.id }))]);
                  }}>A tutte le statistiche</button>
        )}
        <span className="xs muted">Ordine del calcolo: base → imposta → somma → percentuali sommate → tetto.</span>
      </div>
      {voce != null && righe.some((r) => r.bersaglio_tipo === "statistica" && r.statistica_id != null && voc.dal_guadagno.statistiche.includes(r.statistica_id))
        && <AvvisoGuadagno voce={voce} />}
      {avvisi.length > 0 && (
        <ul className="hint warn-t md-avvisi" role="status" aria-label="Avvisi sui modificatori">
          {avvisi.map((a) => <li key={a}>{a}</li>)}
        </ul>
      )}
    </div>
  );
}
