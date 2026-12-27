/* Catalogo delle abilità (Mondo → Abilità, solo Master). Ogni abilità è la definizione di base, una sola per tutti:
   incantesimi, miracoli, skill, abilità passive e abilità attive. Qui il Master le elenca, le crea, le modifica e le
   archivia, e cura l'elenco delle categorie delle skill. Una modifica vale subito per chiunque conosca l'abilità.
   D112: un'abilità passiva dice da sé quando agisce, con «Vale usando» (un'abilità, e ogni suo discendente) oppure
   sempre. Chi la concede (un titolo, uno status, una specializzazione) non cambia ciò che può fare.
   D121: un comportamento che chiede un dato (i tipi di danno di una resistenza…) si sceglie insieme al dato; «Crea una
   simile» parte da un'abilità esistente. D120, D122: ciò che la passiva dà agli status che applica chi la possiede.
   Righe compatte, dettaglio passando sopra; gli elenchi scorrono dentro il loro pannello. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { abilitaApi, type AbilitaDef, type CatalogoAbilita, type CategoriaSkill, type TipoAbilita } from "../api/abilita";
import { AvvisiCondizione, CampiInflusso, CampoDono, CampoValeUsando, nomeCondizione } from "../components/AbilitaPassiva";
import { DatiComportamento, EffettiSuStatus } from "../components/DatiComportamento";
import { datiRichiesti, unSolo, erroreDati, erroreSuStatus, simile } from "../lib/datiComportamento";
import { MechField } from "../components/mech/MechField";
import { ModificatoriEditor } from "../components/ModificatoriEditor";
import { bozzaDa, erroreBozze, righeDa } from "../lib/modificatori";
import { Scelte } from "../components/catalogo/Comuni";
import { InlineError, Loading } from "../components/Status";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import {
  FILTRO_VUOTO, potenzaC, tipoBreve, TIPO_CHIP, anteprimaPotenzaGradi, conteggi, corpo, corpoGenitori, corpoPassiva, dettaglio, elencoAlias, filtra, moduloDi,
  moduloVuoto, numero, possibiliMadri, problema, sotto, type Filtro, GRUPPI_CAMPI, mostra, type GruppoCampi, type Modulo,
} from "../lib/abilita";
import { voceDaRicerca } from "../lib/daCompletare";
import { useBusy } from "../lib/useCharacter";
import "../styles/abilita.css";

type Fai = (fn: () => Promise<CatalogoAbilita>) => Promise<CatalogoAbilita | undefined>;

export function Abilita() {
  const [cat, setCat] = useState<CatalogoAbilita | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<Filtro>(FILTRO_VUOTO);
  const [scelta, setScelta] = useState<number | "nuova" | null>(() => voceDaRicerca(window.location.search));  // D360: da «Da completare»
  // D121: «Crea una simile» apre un'abilità nuova che parte da quella indicata
  const [base, setBase] = useState<number | null>(null);
  const { busy, error, setError, run } = useBusy();

  useEffect(() => {
    let vivo = true;
    abilitaApi.catalogo().then((r) => { if (vivo) setCat(r); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);

  const fai: Fai = async (fn) => {
    const r = await run(fn);
    if (r) setCat(r);
    return r;
  };

  const visibili = useMemo(() => (cat ? filtra(cat.abilita, filtro) : []), [cat, filtro]);
  if (errore) return <Win title="Catalogo delle abilità"><InlineError message={errore} /></Win>;
  if (!cat) return <Win title="Catalogo delle abilità"><Loading text="Caricamento…" /></Win>;

  const n = conteggi(cat.abilita);
  const nomiFlag = Object.fromEntries((cat.flag ?? []).map((f) => [f.v, f.nome]));
  const aperta = typeof scelta === "number" ? cat.abilita.find((a) => a.id === scelta) ?? null : null;
  const set = (p: Partial<Filtro>) => setFiltro((f) => ({ ...f, ...p }));

  return (
    <div className="ab-pagina">
      <Win title="Catalogo delle abilità" className="ab-elenco"
           right={<button className="btn primary" type="button" onClick={() => { setError(null); setBase(null); setScelta("nuova"); }}>Nuova abilità</button>}>
        <div className="ab-filtri">
          <input className="input" type="search" value={filtro.testo} placeholder="Cerca per nome, alias o descrizione"
                 aria-label="Cerca un'abilità" onChange={(e) => set({ testo: e.target.value })} />
          <select className="input" value={filtro.tipo} aria-label="Tipo di abilità"
                  onChange={(e) => set({ tipo: e.target.value as TipoAbilita | "" })}>
            <option value="">Tutti i tipi</option>
            {cat.tipi.map((t) => <option key={t.key} value={t.key}>{tipoBreve(t.key)} ({n[t.key]})</option>)}
          </select>
          <select className="input" value={String(filtro.categoria)} aria-label="Categoria delle skill"
                  onChange={(e) => set({ categoria: e.target.value === "" || e.target.value === "senza" ? e.target.value : Number(e.target.value) })}>
            <option value="">Tutte le categorie</option>
            {cat.categorie.map((c) => <option key={c.id} value={c.id}>{c.nome}{c.archiviata ? " (archiviata)" : ""}</option>)}
            <option value="senza">Skill senza categoria</option>
          </select>
          <label className="ab-check small" title="Le abilità archiviate non si propongono più; chi le conosce le conserva">
            <input type="checkbox" checked={filtro.archiviate} onChange={(e) => set({ archiviate: e.target.checked })} /> archiviate
          </label>
        </div>
        {visibili.length === 0
          ? <p className="small muted">{cat.abilita.length ? "Nessuna abilità corrisponde al filtro." : "Il catalogo è vuoto: crea la prima abilità, qui o dalla Forgia."}</p>
          : (
            <ul className="ab-righe scroll-y" style={{ "--scroll-max": "min(64vh, 620px)" } as React.CSSProperties}>
              {visibili.map((a) => (
                <li key={a.id}>
                  <button type="button" className={`ab-riga${a.id === scelta ? " attiva" : ""}${a.archiviata ? " archiviata" : ""}`}
                          title={dettaglio(a, cat.x_predefinito, nomiFlag)} aria-pressed={a.id === scelta}
                          onClick={() => { setError(null); setScelta(a.id); }}>
                    <span className="ab-nome">{a.nome}</span>
                    <span className="ab-sotto small muted">{sotto(a)}</span>
                    {!a.mech && (a.tipo === "incantesimo" || a.tipo === "miracolo") && (
                      <span className="chip warn ab-chip" title="La meccanica non è ancora definita">senza meccanica</span>
                    )}
                    <span className={`chip ${TIPO_CHIP[a.tipo]} ab-chip`}>{tipoBreve(a.tipo)}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        <p className="hint">{visibili.length} su {cat.abilita.filter((a) => filtro.archiviate || !a.archiviata).length} · passa sopra a una riga per il dettaglio, clicca per modificarla.</p>
      </Win>

      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Scheda key={aperta ? `a${aperta.id}-${aperta.archiviata}` : `nuova-${base}`} cat={cat} abilita={aperta} busy={busy} errore={error} fai={fai}
                    base={aperta ? null : cat.abilita.find((a) => a.id === base) ?? null}
                    chiudi={() => setScelta(null)} creata={(id) => setScelta(id)}
                    simile={(id) => { setError(null); setBase(id); setScelta("nuova"); }} />
          : (
            <Win title="Scheda dell'abilità">
              <p className="small muted">Scegli un'abilità dall'elenco, oppure creane una nuova. Skill, incantesimi e miracoli creati nella Forgia arrivano qui da soli.</p>
              <p className="hint">Per dare un'abilità a un personaggio apri la sua scheda, tab «Abilità» (per un PNG: Mondo → PNG). Un ramo è una skill che «deriva da» un'altra: creala qui, poi aprila sulla scheda di chi conosce la skill madre.</p>
              <p className="hint">Un'abilità passiva dice da sé quando agisce: sempre, oppure solo «usando» un'altra abilità o un suo discendente. La concedono un titolo, un talento, una classe, una razza, uno status o una specializzazione: per tutti è la stessa abilità.</p>
            </Win>
          )}
        <Categorie cat={cat} busy={busy} fai={fai} errore={scelta == null ? error : null} />
      </div>
    </div>
  );
}

function Scheda({ cat, abilita, base, busy, errore, fai, chiudi, creata, simile: creaSimile }: {
  cat: CatalogoAbilita; abilita: AbilitaDef | null; busy: boolean; errore: string | null; fai: Fai; chiudi: () => void; creata: (id: number) => void;
  /** D121: l'abilità da cui parte una nuova («Crea una simile»): stessi comportamenti, dato, righe ed effetti */
  base?: AbilitaDef | null; simile?: (id: number) => void;
}) {
  const toast = useToast();
  const da = abilita ?? base ?? null;
  const [m, setM] = useState<Modulo>(() => (abilita ? moduloDi(abilita) : base ? simile(moduloDi(base)) : moduloVuoto()));
  const set = (p: Partial<Modulo>) => setM((x) => ({ ...x, ...p }));
  const [mods, setMods] = useState(() => (da?.modificatori ?? []).map(bozzaDa));
  const [flags, setFlags] = useState<string[]>(() => da?.flags ?? []);
  const nomiFlag = Object.fromEntries((cat.flag ?? []).map((f) => [f.v, f.nome]));
  const guasto = problema(m) || (m.tipo === "passiva"
    ? erroreBozze(mods) || erroreDati(flags, m.dati, cat.dati_richiesti ?? datiRichiesti(), nomiFlag, cat.un_solo ?? unSolo()) || erroreSuStatus(m.aggiunte, m.eccezioni)
    : "");
  // D526: i campi valgono per ogni tipo; la scheda parte da quelli del suo
  const [tutti, setTutti] = useState(() => GRUPPI_CAMPI.some((g) => mostra({ ...m, tipo: "attiva" }, g) && !mostra(moduloVuoto(m.tipo), g)));
  const vede = (g: GruppoCampi) => tutti || mostra(m, g);
  const usando = m.tipo === "passiva" ? nomeCondizione(cat.abilita, m.vale_usando_id) : null;
  const madri = possibiliMadri(cat, abilita?.id ?? null);
  const sfereLibere = cat.sfere.filter((s) => !s.archiviata || m.sfere.includes(s.id) || m.sfera_id === s.id);
  const potenza = anteprimaPotenzaGradi(numero(m.potenza_a), numero(m.potenza_b), numero(m.potenza_c));

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    // una passiva cambia i numeri di chi la possiede con le sue righe di modificatore (passo 9), dice che cosa è chi
    // la possiede con i suoi flag (D83: «Incantatore») e quando agisce con la sua condizione d'uso (D112: è in `corpo`)
    // D121: con i comportamenti il loro dato; D120, D122: ciò che dà agli status che applica chi la possiede
    const extra = m.tipo === "passiva" ? { modificatori: righeDa(mods), flags, ...corpoPassiva(m, flags) } : {};
    const r = await fai(() => (abilita ? abilitaApi.modifica(abilita.id, { ...corpo(m, tutti), ...corpoGenitori(m), ...extra })
      : abilitaApi.crea({ ...corpo(m, tutti), ...corpoGenitori(m), ...extra, tipo: m.tipo, nome: m.nome.trim() })));
    if (!r) return;
    toast("ABILITÀ", [abilita ? `«${m.nome.trim()}» aggiornata: vale subito per chi la conosce.` : `«${m.nome.trim()}» è nel catalogo.`], { gold: !abilita });
    if (!abilita && r.id != null) creata(r.id);
  }

  return (
    <Win title={abilita ? `Scheda · ${abilita.nome}` : "Nuova abilità"}
         right={<button className="btn ghost icon" type="button" aria-label="Chiudi la scheda" title="Chiudi" onClick={chiudi}>✕</button>}>
      <form className="ab-form" onSubmit={salva}>
        <label className="field ab-largo">
          <span className="label">Nome</span>
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </label>
        <label className="field" title={abilita ? "Il tipo di un'abilità non cambia" : "Un'abilità passiva o attiva la concede una fonte: un titolo, un talento, una classe, una razza, uno status, una specializzazione"}>
          <span className="label">Tipo</span>
          <select className="input" value={m.tipo} disabled={!!abilita} onChange={(e) => set({ tipo: e.target.value as TipoAbilita })}>
            {cat.tipi.map((t) => <option key={t.key} value={t.key}>{t.nome}</option>)}
          </select>
        </label>
        <label className="field" title={`Il grado che chiude un ciclo. Vuoto = ${cat.x_predefinito}`}>
          <span className="label">Grado X</span>
          <input className="input num" inputMode="numeric" value={m.x_ciclo} placeholder={String(cat.x_predefinito)}
                 onChange={(e) => set({ x_ciclo: e.target.value })} />
        </label>
        {vede("livello") && (
          <label className="field" title="Il livello di lancio dell'incantesimo. Al lancio, se il grado nella sfera del nodo scelto è più basso, conta come overcast: non blocca nulla e il Master può toglierlo dopo. Vuoto = non stimato, nessun overcast.">
            <span className="label">Livello di lancio</span>
            <input className="input num" inputMode="numeric" value={m.livello_lancio} placeholder="non stimato"
                   onChange={(e) => set({ livello_lancio: e.target.value })} />
          </label>
        )}
        {m.tipo === "incantesimo" && abilita?.regola && (
          <p className="hint ab-largo" title="D418, D427: un costo o una ricarica uguali a quelli della regola la seguono quando cambia; un valore diverso resta tuo.">
            Regole della magia per il livello {abilita.livello_lancio}: costo {abilita.regola.costo} MP, ricarica {abilita.regola.ricarica} turni ·
            costo {abilita.costo_dalla_regola ? "dalla regola" : "scritto da te"}, ricarica {abilita.ricarica_dalla_regola ? "dalla regola" : "scritta da te"}.
          </p>
        )}
        {m.tipo !== "passiva" && (
          <label className="field" title="Il moltiplicatore delle formule «× efficacia» (per esempio 15–30 × efficacia). Vuoto = vale il grado con cui l'abilità viene usata.">
            <span className="label">Efficacia</span>
            <input className="input num" inputMode="numeric" value={m.efficacia} placeholder="il grado"
                   onChange={(e) => set({ efficacia: e.target.value })} />
          </label>
        )}
        <label className="field ab-largo">
          <span className="label">Descrizione</span>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </label>

        {vede("sfere") && (
          <fieldset className="ab-largo ab-gruppo">
            <legend className="label" title="Da qui vengono le etichette e i tipi di danno dell'incantesimo">Sfere</legend>
            <div className="ab-chips">
              {sfereLibere.map((s) => (
                <label key={s.id} className={`chip ab-scelta${m.sfere.includes(s.id) ? " violet" : " muted"}`} title={s.nome}>
                  <input type="checkbox" checked={m.sfere.includes(s.id)}
                         onChange={(e) => set({ sfere: e.target.checked ? [...m.sfere, s.id] : m.sfere.filter((x) => x !== s.id) })} />
                  {s.codice}
                </label>
              ))}
            </div>
          </fieldset>
        )}

        {m.tipo === "miracolo" && (
            <label className="field ab-largo">
              <span className="label">Dio che lo concede</span>
              <select className="input" value={m.dio_id ?? ""} onChange={(e) => set({ dio_id: e.target.value ? Number(e.target.value) : null })}>
                <option value="">— scegli —</option>
                {cat.dei.filter((g) => !g.archiviata || g.id === m.dio_id).map((g) => (
                  <option key={g.id} value={g.id}>{g.nome}{g.dominio ? ` · ${g.dominio}` : ""}</option>
                ))}
              </select>
            </label>
        )}
        {vede("potenza") && (
          <>
            <label className="field" title="Ciò che l'abilità fa senza Fede">
              <span className="label">Potenza senza Fede (a)</span>
              <input className="input num" inputMode="decimal" value={m.potenza_a} onChange={(e) => set({ potenza_a: e.target.value })} />
            </label>
            <label className="field" title="Quanto aggiunge ogni punto di Fede">
              <span className="label">Per punto di Fede (b)</span>
              <input className="input num" inputMode="decimal" value={m.potenza_b} onChange={(e) => set({ potenza_b: e.target.value })} />
            </label>
            <label className="field" title="Quanto il grado del miracolo moltiplica la potenza: (1 + c × (grado − 1)). Con 1, il grado I vale ×1 e il grado X ×10. Con 0 il grado non conta. Vuoto = 1.">
              <span className="label">Per grado (c)</span>
              <input className="input num" inputMode="decimal" value={m.potenza_c} placeholder={String(potenzaC())} onChange={(e) => set({ potenza_c: e.target.value })} />
            </label>
            <div className="hint ab-largo" title="Il grado è quello con cui il miracolo viene usato: con più istanze, la somma di quelle padroneggiate.">
              Potenza = (1 + c × (grado − 1)) × (a + b × Fede).{potenza.length ? "" : " Lascia a e b vuoti finché non li hai decisi."}
              {potenza.map((r) => <div key={r} className="num xs">{r}</div>)}
            </div>
          </>
        )}

        {vede("categoria") && (
          <>
            <label className="field">
              <span className="label">Categoria</span>
              <select className="input" value={m.categoria_id ?? ""} onChange={(e) => set({ categoria_id: e.target.value ? Number(e.target.value) : null })}>
                <option value="">— nessuna —</option>
                {cat.categorie.filter((c) => !c.archiviata || c.id === m.categoria_id).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
              </select>
            </label>
            <label className="field" title="Solo per l'abilità che è la conoscenza di una sfera: ce n'è una per sfera">
              <span className="label">È la conoscenza della sfera</span>
              <select className="input" value={m.sfera_id ?? ""} onChange={(e) => set({ sfera_id: e.target.value ? Number(e.target.value) : null })}>
                <option value="">— no —</option>
                {sfereLibere.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
              </select>
            </label>
            {m.tipo === "skill" && <label className="field ab-largo" title="«Spada: Iaido» è un ramo di «Spada». Un ramo eredita la sfera della skill da cui deriva">
              <span className="label">È un ramo di</span>
              <select className="input" value={m.deriva_da_id ?? ""} disabled={m.sfera_id != null}
                      onChange={(e) => set({ deriva_da_id: e.target.value ? Number(e.target.value) : null })}>
                <option value="">— nessuna: è una skill di base —</option>
                {madri.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
              </select>
            </label>}
            {m.tipo === "skill" && m.deriva_da_id != null && m.sfera_id == null && (
              <label className="field ab-largo" title="Le altre skill da cui deriva (la sintesi di due rami). Vale dove è richiesta una qualunque di loro; nell'albero di chi la conosce resta sotto la prima">
                <span className="label">Deriva anche da</span>
                <select className="input" value="" onChange={(e) => e.target.value && set({ altri_genitori: [...m.altri_genitori, Number(e.target.value)] })}>
                  <option value="">{m.altri_genitori.length ? "— aggiungi —" : "— nessun'altra —"}</option>
                  {madri.filter((a) => a.id !== m.deriva_da_id && !m.altri_genitori.includes(a.id)).map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
                </select>
                {m.altri_genitori.filter((g) => g !== m.deriva_da_id).map((g) => (
                  <span key={g} className="chip violet ab-chip">{cat.abilita.find((a) => a.id === g)?.nome ?? g}
                    <button type="button" className="btn ghost icon" aria-label="Togli la skill da cui deriva" onClick={() => set({ altri_genitori: m.altri_genitori.filter((x) => x !== g) })}>✕</button>
                  </span>
                ))}
              </label>
            )}
          </>
        )}

        <label className="field ab-largo" title="Altri nomi con cui la si trova cercando, separati da una virgola">
          <span className="label">Altri nomi</span>
          <input className="input" value={m.alias} placeholder="separati da una virgola" onChange={(e) => set({ alias: e.target.value })} />
        </label>
        <div className="field ab-largo">
          <span className="label">Meccanica</span>
          <MechField value={m.mech} onChange={(mech) => set({ mech })} name={m.nome}
                     kindHint={m.tipo === "attiva" ? "skill" : m.tipo}
                     onPotenza={(a, b) => set({ potenza_a: String(a).replace(".", ","), potenza_b: String(b).replace(".", ",") })} />
        </div>

        {vede("condizione") && <CampoValeUsando value={m.vale_usando_id} onChange={(vale_usando_id) => set({ vale_usando_id })} abilita={cat.abilita}
                           propria={abilita?.id ?? null} disabled={busy} />}
        <div className="field">
          <label className="label" htmlFor="ab-rarita" title="Quanto posto prende quando un pezzo la dà a un'opera, e quanto tempo e fatica chiede metterla: lo stesso per chiunque. Vuoto: conta la bravura di chi la mette">In un'opera vale</label>
          <select className="input" id="ab-rarita" value={m.rarita_id ?? ""} disabled={busy} onChange={(e) => set({ rarita_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">— non detto —</option>
            {cat.rarita.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}
          </select>
        </div>
        {m.tipo === "passiva" && <CampoDono value={m.dona_id} onChange={(dona_id) => set({ dona_id })} abilita={cat.abilita} propria={abilita?.id ?? null} disabled={busy} />}
        {m.tipo === "passiva" && <CampiInflusso m={m} set={set} statistiche={cat.statistiche} disabled={busy} />}
        {m.tipo === "passiva" && <>
          <AvvisiCondizione mech={m.mech} valeUsando={usando} flags={flags} />
          <fieldset className="ab-largo ab-gruppo" title="Ciò che l'abilità cambia ai numeri di chi la possiede: statistiche, valori derivati (anche un parametro della formula, come il divisore del Bonus Fortuna), massimi, potenza dei miracoli, usi per ricarica, costo dell'azione, intensità di uno status applicato. Quando vale lo dice «Vale usando»">
            <legend className="label">Cosa cambia ai numeri</legend>
            <ModificatoriEditor id="ab-mod" righe={mods} onChange={setMods} disabled={busy} valeUsando={usando} voce={abilita?.id ?? null} />
          </fieldset>
        </>}

        {m.tipo === "passiva" && (cat.flag ?? []).length > 0 && (
          <Scelte legenda="Comportamenti" title="Un comportamento del programma che vale per chi possiede questa abilità, da qualunque fonte la abbia: una classe, un titolo, una razza, uno status, una specializzazione, o data a mano"
                  opzioni={(cat.flag ?? []).map((f) => ({ key: f.v, label: f.nome }))} scelte={flags} onChange={setFlags} disabled={busy} />
        )}
        {m.tipo === "passiva" && <>
          <DatiComportamento cat={cat} flags={flags} dati={m.dati} onChange={(dati) => set({ dati })} disabled={busy} id="ab-dato" />
          {abilita && (abilita.senza_dato ?? []).length > 0 && (
            <p className="hint warn-t ab-largo" role="status">Scritta prima che il dato fosse obbligatorio: {(abilita.senza_dato ?? []).map((f) => nomiFlag[f] ?? f).join(", ")} non agisce finché non scegli su che cosa.</p>
          )}
          <EffettiSuStatus cat={cat} aggiunte={m.aggiunte} eccezioni={m.eccezioni} onAggiunte={(aggiunte) => set({ aggiunte })}
                           onEccezioni={(eccezioni) => set({ eccezioni })} disabled={busy} />
        </>}

        {abilita && abilita.tipi_danno.length > 0 && (
          <p className="hint ab-largo">Tipi di danno che le vengono {abilita.tipo === "miracolo" ? "dal dominio del dio" : "dalle sfere"}: {abilita.tipi_danno.join(", ")}.</p>
        )}
        {!tutti && <button type="button" className="btn ghost ab-largo" title="Potenza, sfere, livello di lancio, categoria e «vale usando» valgono per ogni tipo di abilità (D526)" onClick={() => setTutti(true)}>Tutti i campi</button>}
        <div className="row ab-largo ab-azioni">
          {abilita && (
            <button className={`btn ${abilita.archiviata ? "" : "danger"}`} type="button" disabled={busy}
                    title={abilita.archiviata ? "Torna a proporsi nel catalogo" : "Non si propone più; chi la conosce la conserva. Nulla si cancella"}
                    onClick={() => fai(() => abilitaApi.archivia(abilita.id, !abilita.archiviata))}>
              {abilita.archiviata ? "Riporta nel catalogo" : "Archivia"}
            </button>
          )}
          {abilita && creaSimile && (
            <button className="btn ghost" type="button" disabled={busy}
                    title="Un'abilità nuova che parte da questa: stessi comportamenti, dato, numeri ed effetti. Cambia il nome e ciò che serve («Resistenza al Gelo» da «Resistenza al Fuoco»)"
                    onClick={() => creaSimile(abilita.id)}>Crea una simile</button>
          )}
          <span className="spacer" />
          <span className="hint bad" role="alert">{guasto}</span>
          <button className="btn primary" type="submit" disabled={busy || !!guasto}>{abilita ? "Salva" : "Crea"}</button>
        </div>
        <InlineError message={errore} />
      </form>
    </Win>
  );
}

function Categorie({ cat, busy, fai, errore }: { cat: CatalogoAbilita; busy: boolean; fai: Fai; errore: string | null }) {
  const [nome, setNome] = useState("");
  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim()) return;
    if (await fai(() => abilitaApi.creaCategoria({ nome: nome.trim() }))) setNome("");
  }
  return (
    <Win title="Categorie delle skill" right={<span className="small muted">{cat.categorie.filter((c) => !c.archiviata).length} in uso</span>}>
      <p className="hint">Servono a raggruppare e a filtrare: non cambiano le regole. Il testo del Grado I è ciò che la Forgia propone per una skill nuova. Gli altri nomi fanno trovare la categoria anche scritta in un altro modo.</p>
      <ul className="ab-cat scroll-y" style={{ "--scroll-max": "min(40vh, 320px)" } as React.CSSProperties}>
        {cat.categorie.map((c) => <CategoriaRiga key={c.id} c={c} busy={busy} fai={fai} />)}
      </ul>
      <form className="ab-nuova" onSubmit={aggiungi}>
        <input className="input" value={nome} maxLength={120} placeholder="Categoria nuova" aria-label="Nome della categoria nuova"
               onChange={(e) => setNome(e.target.value)} />
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Aggiungi</button>
      </form>
      <InlineError message={errore} />
    </Win>
  );
}

function CategoriaRiga({ c, busy, fai }: { c: CategoriaSkill; busy: boolean; fai: Fai }) {
  const toast = useToast();
  const [nome, setNome] = useState(c.nome);
  const [alias, setAlias] = useState(c.alias.join(", "));
  const [primo, setPrimo] = useState(c.primo_grado);
  useEffect(() => { setNome(c.nome); setAlias(c.alias.join(", ")); setPrimo(c.primo_grado); }, [c.nome, c.alias.join("|"), c.primo_grado]); // eslint-disable-line react-hooks/exhaustive-deps

  function rinomina() {
    const v = nome.trim();
    if (!v || v === c.nome) { setNome(c.nome); return; }
    fai(() => abilitaApi.modificaCategoria(c.id, { nome: v })).then((r) => { if (!r) setNome(c.nome); else toast("ABILITÀ", [`Categoria «${c.nome}» → «${v}».`]); });
  }
  function salvaAlias() {
    const nuovi = elencoAlias(alias);
    if (nuovi.join("|") === c.alias.join("|")) { setAlias(c.alias.join(", ")); return; }
    fai(() => abilitaApi.modificaCategoria(c.id, { alias: nuovi })).then((r) => { if (!r) setAlias(c.alias.join(", ")); else toast("ABILITÀ", [`«${c.nome}»: altri nomi salvati.`]); });
  }
  function salvaPrimo() {
    const v = primo.trim();
    if (v === c.primo_grado) { setPrimo(v); return; }
    fai(() => abilitaApi.modificaCategoria(c.id, { primo_grado: v || null })).then((r) => { if (!r) setPrimo(c.primo_grado); else toast("ABILITÀ", [`«${c.nome}»: come si ottiene il Grado I salvato.`]); });
  }
  const invio = (e: React.KeyboardEvent<HTMLInputElement>) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } };

  return (
    <li className={`ab-cat-r${c.archiviata ? " archiviata" : ""}`} title={c.descrizione || undefined}>
      <input className="input ab-cat-nome" value={nome} maxLength={120} aria-label={`Nome della categoria ${c.nome}`} disabled={busy}
             title="Clicca per rinominare: il nome cambia per tutte le skill" onChange={(e) => setNome(e.target.value)} onBlur={rinomina} onKeyDown={invio} />
      <input className="input ab-cat-alias small" value={alias} placeholder="altri nomi" aria-label={`Altri nomi di ${c.nome}`} disabled={busy}
             title="Altri nomi, separati da una virgola" onChange={(e) => setAlias(e.target.value)} onBlur={salvaAlias} onKeyDown={invio} />
      <input className="input ab-cat-alias small" value={primo} maxLength={4000} placeholder="Grado I: come si ottiene" aria-label={`Come si ottiene il Grado I di una skill di ${c.nome}`} disabled={busy}
             title={`Come si ottiene il Grado I: la Forgia lo propone per una skill nuova di questa categoria${primo ? `\n${primo}` : ""}`} onChange={(e) => setPrimo(e.target.value)} onBlur={salvaPrimo} onKeyDown={invio} />
      <span className="chip muted ab-chip" title={`${c.skill} skill del catalogo in questa categoria`}>{c.skill}</span>
      <button className="btn ghost icon" type="button" disabled={busy} aria-pressed={c.archiviata}
              aria-label={c.archiviata ? `Riporta ${c.nome} fra le categorie` : `Archivia ${c.nome}`}
              title={c.archiviata ? "Archiviata: clicca per rimetterla fra le scelte" : "Archivia: non si propone più, le skill che la usano la conservano"}
              onClick={() => fai(() => abilitaApi.archiviaCategoria(c.id, !c.archiviata))}>
        {c.archiviata ? "◌" : "◉"}
      </button>
    </li>
  );
}
