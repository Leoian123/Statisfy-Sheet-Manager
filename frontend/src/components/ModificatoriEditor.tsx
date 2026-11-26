/* L'editor dei modificatori di uno status o di una specializzazione (passo 8). Una riga = un solo bersaglio, scelto
   dal catalogo per id (statistica, risorsa, miracolo) o dall'elenco chiuso delle derivate, più il tipo e il valore.
   Righe compatte: il testo intero di ognuna («STR −10%») compare passandoci sopra. Qui non si calcola nulla. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { modificatoriApi, type BersaglioMod, type Modificatore, type TipoMod, type VocabolarioMod } from "../api/modificatori";
import { abilitaAmmesse, bersagliAmmessi, bozzaVuota, conBersaglio, derivateAmmesse, parametriDi, testoBozza, type Bozza, type Limiti } from "../lib/modificatori";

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

const TIPO_BREVE: Record<TipoMod, string> = { imposta: "imposta a", somma: "somma", aumenta: "aumenta del %" };
const TIPO_AIUTO: Record<TipoMod, string> = {
  imposta: "Sostituisce il valore di partenza. Se più effetti impostano lo stesso valore, uno attivo prevale su uno passivo e fra pari vince l'ultimo attivato",
  somma: "Un bonus fisso, sommato dopo l'eventuale «imposta»",
  aumenta: "Una percentuale: tutte le percentuali si sommano e si applicano una volta sola, alla fine",
};

export function ModificatoriEditor({ righe, onChange, limiti, ereditati, disabled, id = "mod" }: {
  righe: Bozza[]; onChange: (righe: Bozza[]) => void; limiti: Limiti;
  /** uno status derivato: le righe del genitore, che porta anche lui (si cambiano sul genitore) */
  ereditati?: Modificatore[]; disabled?: boolean; id?: string;
}) {
  const { voc, errore } = useVocabolarioMod();
  if (errore) return <p className="hint bad" role="alert">Elenco dei bersagli non disponibile: {errore}</p>;
  if (!voc) return <p className="small muted">Caricamento…</p>;
  const cambia = (i: number, p: Partial<Bozza>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const voci = (lista: { id: number; codice?: string; nome: string; archiviata: boolean }[], scelto: number | null) =>
    lista.filter((v) => !v.archiviata || v.id === scelto);
  // D105: una specializzazione propone solo ciò che un'azione legge per chi agisce. Una riga di prima che indica
  // altro resta visibile con la sua scelta (va tolta: lo dice l'errore sotto l'editor)
  const bersagli = bersagliAmmessi(voc, limiti);
  const derivate = derivateAmmesse(voc, limiti);
  const abilita = abilitaAmmesse(voc, limiti);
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
                        onChange={(e) => onChange(righe.map((r, k) => (k === i ? conBersaglio(r, e.target.value as BersaglioMod, voc, limiti) : r)))}>
                  {[...bersagli, ...voc.bersagli.filter((x) => x.v === b.bersaglio_tipo && !bersagli.some((y) => y.v === x.v))]
                    .map((x) => <option key={x.v} value={x.v}>{x.nome}</option>)}
                </select>
                {b.bersaglio_tipo === "statistica" && (
                  <select className="input md-quale" value={b.statistica_id ?? ""} aria-label={`Modificatore ${i + 1}: statistica`} disabled={disabled}
                          onChange={(e) => cambia(i, { statistica_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.statistiche, b.statistica_id).map((s) => <option key={s.id} value={s.id} title={s.nome}>{s.codice} · {s.nome}</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "risorsa_max" && (
                  <select className="input md-quale" value={b.risorsa_id ?? ""} aria-label={`Modificatore ${i + 1}: risorsa`} disabled={disabled}
                          onChange={(e) => cambia(i, { risorsa_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {voci(voc.risorse, b.risorsa_id).map((r) => <option key={r.id} value={r.id} title={r.nome}>{r.codice} max</option>)}
                  </select>
                )}
                {b.bersaglio_tipo === "derivata" && <>
                  <select className="input md-quale" value={b.derivata} aria-label={`Modificatore ${i + 1}: valore derivato`} disabled={disabled}
                          onChange={(e) => cambia(i, { derivata: e.target.value, parametro: "" })}>
                    {[...derivate, ...voc.derivate.filter((d) => d.chiave === b.derivata && !derivate.some((y) => y.chiave === d.chiave))]
                      .map((d) => <option key={d.chiave} value={d.chiave}>{d.nome}</option>)}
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
                {b.bersaglio_tipo === "potenza" && (limiti.potenza === "tutti" ? (
                  <select className="input md-quale" value={b.abilita_id ?? ""} aria-label={`Modificatore ${i + 1}: miracolo`} disabled={disabled}
                          onChange={(e) => cambia(i, { abilita_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">tutti i miracoli</option>
                    {voc.miracoli.filter((m) => !m.archiviata || m.id === b.abilita_id).map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}
                  </select>
                ) : <span className="small muted md-quale">di questo miracolo</span>)}
                {b.bersaglio_tipo === "usi_ricarica" && (
                  <select className="input md-quale" value={b.abilita_id ?? ""} aria-label={`Modificatore ${i + 1}: abilità`} disabled={disabled}
                          title="Quante volte l'abilità si usa prima che parta la ricarica: di base 1, per ogni abilità"
                          onChange={(e) => cambia(i, { abilita_id: e.target.value ? Number(e.target.value) : null })}>
                    <option value="">Scegli…</option>
                    {[...abilita, ...(voc.abilita ?? []).filter((a) => a.id === b.abilita_id && !abilita.some((y) => y.id === a.id))]
                      .filter((a) => !a.archiviata || a.id === b.abilita_id).map((a) => <option key={a.id} value={a.id} title={a.tipo}>{a.nome}</option>)}
                  </select>
                )}
                <select className="input md-tipo" value={b.tipo} aria-label={`Modificatore ${i + 1}: come`} title={TIPO_AIUTO[b.tipo]} disabled={disabled}
                        onChange={(e) => cambia(i, { tipo: e.target.value as TipoMod })}>
                  {voc.tipi.map((t) => <option key={t.v} value={t.v} title={TIPO_AIUTO[t.v]}>{TIPO_BREVE[t.v]}</option>)}
                </select>
                <input className="input num md-val" inputMode="decimal" value={b.istanza && limiti.valoreIstanza ? "" : b.valore}
                       disabled={disabled || (b.istanza && limiti.valoreIstanza)} aria-label={`Modificatore ${i + 1}: valore`}
                       placeholder={b.istanza && limiti.valoreIstanza ? "valore" : b.tipo === "aumenta" ? "es. −10" : "numero"}
                       onChange={(e) => cambia(i, { valore: e.target.value })} />
                {limiti.valoreIstanza && (
                  <label className="ab-check xs md-ist" title="Il valore è l'intensità scelta da chi applica lo status («Potenziato al 20%»), non un numero fisso">
                    <input type="checkbox" checked={b.istanza} disabled={disabled} onChange={(e) => cambia(i, { istanza: e.target.checked })} /> di chi applica
                  </label>
                )}
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli il modificatore ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} id={`${id}-nuovo`}
                onClick={() => onChange([...righe, bozzaVuota(voc, limiti)])}>+ Modificatore</button>
        {limiti.valoreIstanza && voc.statistiche.length > 1 && (
          <button type="button" className="btn ghost tv-mini" disabled={disabled}
                  title="Una riga per ogni statistica del catalogo, con lo stesso tipo e valore: poi le ritocchi. Una statistica creata dopo viene coperta da sola"
                  onClick={() => {
                    const gia = new Set(righe.filter((r) => r.bersaglio_tipo === "statistica").map((r) => r.statistica_id));
                    const modello = righe.find((r) => r.bersaglio_tipo === "statistica") ?? bozzaVuota(voc);
                    onChange([...righe, ...voc.statistiche.filter((s) => !s.archiviata && !gia.has(s.id))
                      .map((s) => ({ ...modello, id: null, statistica_id: s.id }))]);
                  }}>A tutte le statistiche</button>
        )}
        <span className="xs muted">Ordine del calcolo: base → imposta → somma → percentuali sommate.</span>
      </div>
      {limiti.specializzazione && (
        <p className="xs muted" title="Un miglioramento generale del personaggio è una passiva generale: un'abilità passiva del catalogo, sempre attiva, che il Master concede quando vuole, anche alla chiusura di un ciclo, insieme alla specializzazione o al suo posto">
          Una specializzazione cambia solo ciò che un'azione legge per chi agisce con questo nodo: precisione, critico, danno, potenza, usi. Per statistiche, massimi e difese crea una passiva generale.
        </p>
      )}
    </div>
  );
}
