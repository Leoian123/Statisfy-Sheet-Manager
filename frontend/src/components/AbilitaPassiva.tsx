/* I pezzi dell'editor di un'abilità che servono in più posti (D112): il campo «Vale usando» di un'abilità passiva e il
   modulo compatto con cui si crea un'abilità passiva o attiva senza passare da Mondo → Abilità (chiudendo un ciclo:
   nasce nel catalogo e la specializzazione la concede, in un solo gesto). Nessuna regola qui: decide il server. */
import { useEffect, useState } from "react";
import type { AbilitaDef, CatalogoAbilita, TipoAbilita } from "../api/abilita";
import { tipoBreve, TIPO_CHIP, avvisoAlLancio, avvisoColpito, avvisoSenzaRicarica, dettaglio, norm, possibiliCondizioni, possibiliDoni, sotto, testoAbilita, type Modulo } from "../lib/abilita";
import type { BozzaModificatore } from "../lib/modificatori";
import { concedibiliDaSpecializzazione } from "../lib/pgAbilita";
import { Scelte } from "./catalogo/Comuni";
import { DatiComportamento, EffettiSuStatus } from "./DatiComportamento";
import { MechField } from "./mech/MechField";
import { ModificatoriEditor } from "./ModificatoriEditor";

/** Il nome dell'abilità scelta in «Vale usando»; null se vale sempre. */
export const nomeCondizione = (lista: AbilitaDef[], id: number | null): string | null =>
  id == null ? null : lista.find((a) => a.id === id)?.nome ?? "un'altra abilità";

/** «Vale usando»: la condizione d'uso di un'abilità passiva. Un'abilità scelta dall'elenco, oppure vuoto (sempre). */
export function CampoValeUsando({ value, onChange, abilita, propria, disabled, id = "ab-usando" }: {
  value: number | null; onChange: (id: number | null) => void; abilita: AbilitaDef[];
  /** l'abilità che si sta modificando: non può indicare sé stessa */
  propria?: number | null; disabled?: boolean; id?: string;
}) {
  return (
    <div className="field ab-largo">
      <label className="label" htmlFor={id}
             title="Quando l'abilità agisce. Vuoto: sempre, sulla scheda e in ogni azione. Con un'abilità scelta: solo mentre chi la possiede agisce usando quell'abilità o un suo discendente, e in ciò che quell'azione crea. Vale per tutta l'abilità: effetti e modificatori">Vale usando</label>
      <select className="input" id={id} value={value ?? ""} disabled={disabled} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
        <option value="">— sempre —</option>
        {possibiliCondizioni(abilita, propria ?? null, value).map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
      </select>
      <span className="hint">{value == null ? "Nessuna condizione d'uso: vale sempre." : "e ogni suo discendente."}</span>
    </div>
  );
}

/** D698: ciò che una passiva dà agli oggetti che crea chi la possiede. Quando, lo dice «Vale usando». */
export function CampoDono({ value, onChange, abilita, propria, disabled, id = "ab-dono" }: {
  value: number | null; onChange: (id: number | null) => void; abilita: AbilitaDef[]; propria?: number | null; disabled?: boolean; id?: string;
}) {
  return (
    <div className="field ab-largo">
      <label className="label" htmlFor={id}
             title="Ogni opera di chi possiede questa abilità ha anche quella scelta qui, senza occupare posto. Con «Vale usando»: solo le opere in cui ha usato quell'abilità, un mestiere o la maestria in una promessa">Agli oggetti che crea</label>
      <select className="input" id={id} value={value ?? ""} disabled={disabled} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
        <option value="">— niente —</option>
        {possibiliDoni(abilita, propria ?? null, value).map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
      </select>
    </div>
  );
}

/** D723: quando quel dono non arriva sempre. Tutto vuoto = arriva sempre. */
export function CampiInflusso({ m, set, statistiche, disabled, id = "ab-dono" }: {
  m: Modulo; set: (p: Partial<Modulo>) => void; statistiche?: CatalogoAbilita["statistiche"]; disabled?: boolean; id?: string;
}) {
  if (m.dona_id == null) return null;
  const segreto = "Chi gioca non lo sa mai: lo vedi tu quando confermi l'opera. Vale solo per i lavori fatti a mano.";
  return <>
    <div className="field">
      <label className="label" htmlFor={`${id}-possibilita`} title={`Un tiro solo, alla fine del lavoro. Vuota: arriva sempre. ${segreto}`}>Possibilità (%)</label>
      <input className="input num" id={`${id}-possibilita`} inputMode="decimal" value={m.dono_possibilita} placeholder="sempre" disabled={disabled} onChange={(e) => set({ dono_possibilita: e.target.value })} />
    </div>
    <div className="field">
      <label className="label" htmlFor={`${id}-volte`} title={`Quante volte chi lavora usa l'abilità di «Vale usando», da quando apre il lavoro a quando lo finisce: anche lontano dal banco. ${segreto}`}>Volte usata</label>
      <input className="input num" id={`${id}-volte`} inputMode="numeric" value={m.dono_volte} placeholder={m.vale_usando_id == null ? "scegli «Vale usando»" : "non conta"}
             disabled={disabled || (m.vale_usando_id == null && !m.dono_volte)} onChange={(e) => set({ dono_volte: e.target.value })} />
    </div>
    <div className="field">
      <label className="label" htmlFor={`${id}-statistica`} title={`Quanto deve avere chi lavora, con ciò che indossa e il luogo in cui sta. ${segreto}`}>Chi lavora ha</label>
      <select className="input" id={`${id}-statistica`} value={m.dono_statistica_id ?? ""} disabled={disabled}
              onChange={(e) => set({ dono_statistica_id: e.target.value ? Number(e.target.value) : null, ...(e.target.value ? {} : { dono_minimo: "" }) })}>
        <option value="">— non conta —</option>
        {(statistiche ?? []).filter((s) => !s.archiviata || s.id === m.dono_statistica_id).map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
      </select>
    </div>
    {m.dono_statistica_id != null && <div className="field">
      <label className="label" htmlFor={`${id}-minimo`}>Quanto</label>
      <input className="input num" id={`${id}-minimo`} inputMode="decimal" value={m.dono_minimo} disabled={disabled} onChange={(e) => set({ dono_minimo: e.target.value })} />
    </div>}
  </>;
}

/** Gli avvisi (non errori: si salva lo stesso) di un'abilità passiva: un effetto «quando vieni colpito» con una
 *  condizione d'uso (D112); un effetto «al lancio» senza condizione, che si aggiunge a ogni azione (D115); uno scudo o
 *  un salvavita senza ricarica, che torna intero subito dopo ogni uso (D119, §13.1). Quelli sui modificatori li
 *  mostra l'editor dei modificatori. */
export function AvvisiCondizione({ mech, valeUsando, flags }: { mech: Modulo["mech"]; valeUsando: string | null; flags?: readonly string[] }) {
  const avvisi = [avvisoColpito(mech, valeUsando), avvisoAlLancio(mech, valeUsando), avvisoSenzaRicarica(mech, flags)].filter(Boolean);
  return avvisi.length ? <>{avvisi.map((a) => <p key={a} className="hint warn-t ab-largo" role="status">{a}</p>)}</> : null;
}

/** D112: l'abilità che una specializzazione concede. Due vie: sceglierla dal catalogo (passiva o attiva), oppure
 *  crearla lì e concederla in un gesto. Nessun elenco di ciò che può o non può fare: è un'abilità come le altre.
 *  D396: con `ramoDi` (l'abilità del ciclo che si chiude) anche un nodo del suo albero, una skill che ne deriva (la
 *  teoria magica di una sfera al Grado X, D392), con i suoi gradi.
 *  Lo stato lo tiene chi chiama (la chiusura del ciclo sulla scheda, la richiesta di specializzazione). */
export function ScegliAbilitaConcessa({ cat, via, onVia, abilitaId, onAbilita, m, set, mods, setMods, flags, setFlags, disabled, id = "sc", ramoDi = null }: {
  cat: CatalogoAbilita; via: "ramo" | "nuova"; onVia: (v: "ramo" | "nuova") => void; abilitaId: number | null; onAbilita: (id: number | null) => void;
  m: Modulo; set: (p: Partial<Modulo>) => void; mods: BozzaModificatore[]; setMods: (r: BozzaModificatore[]) => void;
  flags: string[]; setFlags: (f: string[]) => void; disabled?: boolean; id?: string; ramoDi?: number | null;
}) {
  const [cerca, setCerca] = useState("");
  const tutte = concedibiliDaSpecializzazione(cat.abilita, ramoDi);
  const t = norm(cerca);
  const visibili = tutte.filter((a) => !t || [a.nome, ...a.alias, a.descrizione].some((x) => norm(x).includes(t)));
  const scelta = cat.abilita.find((a) => a.id === abilitaId) ?? null;
  // D698: chiudendo la maestria in una promessa ciò che si sceglie va agli oggetti: a usarlo è chi li porta
  const promessa = cat.abilita.find((a) => a.id === ramoDi)?.maestria_di ?? null;
  const daTogliere = promessa != null && m.vale_usando_id === ramoDi;
  useEffect(() => { if (daTogliere) set({ vale_usando_id: null }); }, [daTogliere]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="stack">
      {promessa != null && <p className="hint" role="note">È la maestria in «{promessa}»: l'abilità che scegli passa a ogni oggetto in cui la mette, e solo ai suoi. Il personaggio riceve la firma che la dà.</p>}
      <div className="seg" role="group" aria-label="Quale abilità concede">
        <button type="button" aria-pressed={via === "ramo"} disabled={disabled} onClick={() => onVia("ramo")}>Un'abilità del catalogo</button>
        <button type="button" aria-pressed={via === "nuova"} disabled={disabled} onClick={() => onVia("nuova")}>Un'abilità nuova</button>
      </div>
      {via === "ramo" ? <>
        <input className="input" type="search" value={cerca} placeholder={ramoDi != null ? "Cerca fra le abilità passive, attive e i rami" : "Cerca fra le abilità passive e attive"} aria-label="Cerca l'abilità da concedere"
               onChange={(e) => setCerca(e.target.value)} />
        {visibili.length > 0 ? (
          <ul className="ab-righe scroll-y pa-scelte">
            {visibili.map((a) => (
              <li key={a.id}>
                <button type="button" className={`ab-riga${a.id === abilitaId ? " attiva" : ""}`} aria-pressed={a.id === abilitaId} disabled={disabled}
                        title={dettaglio(a, cat.x_predefinito)} onClick={() => onAbilita(a.id)}>
                  <span className="ab-nome">{a.nome}</span>
                  <span className="ab-sotto small muted">{sotto(a)}</span>
                  <span className={`chip ${TIPO_CHIP[a.tipo]} ab-chip`}>{tipoBreve(a.tipo)}</span>
                </button>
              </li>
            ))}
          </ul>
        ) : <p className="small muted">{tutte.length ? "Nessuna abilità corrisponde." : "Il catalogo non ha ancora abilità passive o attive: creane una nuova qui."}</p>}
        {scelta && <p className="small" title={dettaglio(scelta, cat.x_predefinito)}><span className="label">Concede</span> {testoAbilita(scelta)}</p>}
      </> : (
        <NuovaAbilita id={id} cat={cat} m={m} set={set} mods={mods} setMods={setMods} flags={flags} setFlags={setFlags} disabled={disabled} nodo={ramoDi != null} />
      )}
    </div>
  );
}

const TIPI_CONCESSI: TipoAbilita[] = ["passiva", "attiva"];

/** Il modulo compatto di un'abilità nuova, passiva o attiva: nome, tipo, descrizione, effetti e, per una passiva,
 *  condizione d'uso, modificatori e comportamenti. È la stessa abilità che si scriverebbe in Mondo → Abilità.
 *  `nodo` (D396): si può creare anche una skill, un nodo dell'albero dell'abilità del ciclo (deriva da lei). */
export function NuovaAbilita({ cat, m, set, mods, setMods, flags, setFlags, disabled, id = "na", nodo = false }: {
  cat: CatalogoAbilita; m: Modulo; set: (p: Partial<Modulo>) => void; mods: BozzaModificatore[]; setMods: (r: BozzaModificatore[]) => void;
  flags: string[]; setFlags: (f: string[]) => void; disabled?: boolean; id?: string; nodo?: boolean;
}) {
  const tipi: TipoAbilita[] = nodo ? [...TIPI_CONCESSI, "skill"] : TIPI_CONCESSI;
  const usando = m.tipo === "passiva" ? nomeCondizione(cat.abilita, m.vale_usando_id) : null;
  return (
    <div className="ab-form">
      <div className="field ab-largo">
        <label className="label" htmlFor={`${id}-nome`}>Nome dell'abilità nuova</label>
        <input className="input" id={`${id}-nome`} value={m.nome} maxLength={120} disabled={disabled} onChange={(e) => set({ nome: e.target.value })} />
      </div>
      <div className="field">
        <label className="label" htmlFor={`${id}-tipo`} title={`Passiva: agisce da sola, secondo la sua condizione. Attiva: si usa, con il suo costo e la sua ricarica${nodo ? ". Ramo: un nodo dell'albero dell'abilità del ciclo (una teoria), con i suoi gradi" : ""}`}>Tipo</label>
        <select className="input" id={`${id}-tipo`} value={m.tipo} disabled={disabled} onChange={(e) => set({ tipo: e.target.value as TipoAbilita })}>
          {cat.tipi.filter((t) => tipi.includes(t.key)).map((t) => <option key={t.key} value={t.key}>{t.key === "skill" ? "Ramo (skill con i suoi gradi)" : t.nome}</option>)}
        </select>
      </div>
      <div className="field ab-largo">
        <label className="label" htmlFor={`${id}-desc`}>Descrizione</label>
        <textarea className="input" id={`${id}-desc`} rows={2} maxLength={4000} value={m.descrizione} disabled={disabled} onChange={(e) => set({ descrizione: e.target.value })} />
      </div>
      {m.tipo === "passiva" && (
        <CampoValeUsando id={`${id}-usando`} value={m.vale_usando_id} onChange={(vale_usando_id) => set({ vale_usando_id })} abilita={cat.abilita} disabled={disabled} />
      )}
      {m.tipo === "passiva" && <CampoDono id={`${id}-dono`} value={m.dona_id} onChange={(dona_id) => set({ dona_id })} abilita={cat.abilita} disabled={disabled} />}
      {m.tipo === "passiva" && <CampiInflusso id={`${id}-dono`} m={m} set={set} statistiche={cat.statistiche} disabled={disabled} />}
      <div className="field ab-largo">
        <span className="label">Effetti</span>
        <MechField value={m.mech} onChange={(mech) => set({ mech })} name={m.nome} kindHint={m.tipo === "attiva" || m.tipo === "skill" ? "skill" : "passiva"} />
      </div>
      {m.tipo === "passiva" && <>
        <AvvisiCondizione mech={m.mech} valeUsando={usando} flags={flags} />
        <fieldset className="ab-largo ab-gruppo" title="Ciò che l'abilità cambia ai numeri di chi la possiede: statistiche, valori derivati, massimi, potenza, usi per ricarica, costo dell'azione, intensità di uno status applicato">
          <legend className="label">Cosa cambia ai numeri</legend>
          <ModificatoriEditor id={`${id}-mod`} righe={mods} onChange={setMods} disabled={disabled} valeUsando={usando} />
        </fieldset>
        {(cat.flag ?? []).length > 0 && (
          <Scelte legenda="Comportamenti" title="Un comportamento del programma che vale per chi possiede questa abilità, da qualunque fonte la abbia"
                  opzioni={(cat.flag ?? []).map((f) => ({ key: f.v, label: f.nome }))} scelte={flags} onChange={setFlags} disabled={disabled} />
        )}
        {/* D121: il dato si sceglie insieme al comportamento; D120, D122: ciò che dà agli status che applica */}
        <DatiComportamento cat={cat} flags={flags} dati={m.dati ?? {}} onChange={(dati) => set({ dati })} disabled={disabled} id={`${id}-dato`} />
        <EffettiSuStatus cat={cat} aggiunte={m.aggiunte ?? []} eccezioni={m.eccezioni ?? []} onAggiunte={(aggiunte) => set({ aggiunte })}
                         onEccezioni={(eccezioni) => set({ eccezioni })} disabled={disabled} />
      </>}
    </div>
  );
}
