/* Catalogo → Risorse (solo Master). Una risorsa ha un massimo che è una formula-dato (anche un numero fisso) e, per
   ogni contesto, una regola di rigenerazione: «formula ogni tot». Senza regola in un contesto, lì non si rigenera;
   una regola negativa la fa disperdere. Statistiche, risorse e contesti si scelgono dall'elenco, mai scritti.
   I contesti (combattimento, fuori, meditazione, riposo…) si curano nella stessa pagina. */
import { ConcessioniFonte } from "../../components/ConcessioniFonte";
import { useEffect, useState } from "react";
import { catalogoApi, type Aspetto, type ContestoDef, type RigenerazioneDef, type RisorsaDef, type SezRisorse } from "../../api/catalogo";
import {
  Attesa, Azioni, BottoneArchivio, Campo, CampoAlias, Elenco, FormulaEditor, NotaCopia, Scelte, Scheda, altezza, invio, nomeCopia, useBozza, useScelta,
  useSezione, vuoleNuova, type Fai,
} from "../../components/catalogo/Comuni";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import {
  dettaglioRisorsa, durataParti, durataTesto, elencoAlias, formulaCorpo, formulaModulo, formulaVuota, numero, problemaFormula, secondiDi,
  sottoContesto, type FormulaModulo, type Unita,
} from "../../lib/catalogo";

const TITOLO = "Risorse";
const COLORI: [string, string][] = [
  ["", "predefinito"], ["var(--hp)", "rosso (Vita)"], ["var(--mp)", "blu (Mana)"], ["var(--sp)", "verde (Stamina)"],
  ["var(--ki)", "arancio (KI)"], ["var(--violet)", "viola"], ["var(--gold)", "oro"],
];
const TEMPI: Unita[] = ["secondi", "minuti", "ore"];

/** Ciò fra cui si sceglie un termine di formula: statistiche e massimi delle risorse non archiviati, più quelli già usati. */
function riferimenti(dati: SezRisorse, usati: string[], senza: number | null) {
  const stat = dati.statistiche.filter((s) => !s.archiviata || usati.includes(`s:${s.id}`))
    .map((s) => ({ ref: `s:${s.id}`, codice: s.codice, label: `${s.codice} · ${s.nome}`, gruppo: "Statistiche" }));
  const ris = dati.risorse.filter((r) => r.id !== senza && (!r.archiviata || usati.includes(`r:${r.id}`)))
    .map((r) => ({ ref: `r:${r.id}`, codice: r.codice, label: `${r.codice} max · ${r.nome}`, gruppo: "Massimo di una risorsa" }));
  return [...stat, ...ris];
}

export function Risorse() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.risorse);
  const sc = useScelta(setError);
  const scelta = sc.scelta, apri = sc.apri;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.risorse.find((r) => r.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.risorse.find((r) => r.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <div className="ab-lato">
        <Elenco titolo={TITOLO} voci={dati.risorse} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova risorsa"
                vuoto="Il catalogo è vuoto." altro={(r) => [r.codice, r.descrizione]} max="min(40vh, 360px)"
                riga={(r) => ({
                  prima: <span className="chip ab-chip ct-codice" style={r.colore ? { color: r.colore } : undefined}>{r.codice}</span>,
                  sotto: `max ${r.max.testo}`,
                  chips: <>
                    {r.aspetto === "tacche" && <span className="chip muted ab-chip" title="Si mostra come contatore a tacche">tacche</span>}
                    {r.di_sistema && <span className="chip muted ab-chip" title="Ogni PG la ha">sistema</span>}
                    {r.segue_statistica && <span className="chip gold ab-chip" title="La possiede chi ha la statistica della sua formula">segue</span>}
                  </>,
                  dettaglio: dettaglioRisorsa(r, dati.contesti, dati.turno_secondi),
                })} />
        <Contesti dati={dati} busy={busy} fai={fai} errore={scelta == null ? error : null} />
      </div>
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <>
            <Modulo key={aperta ? `r${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dati={dati} risorsa={aperta} modello={aperta ? null : modello} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
            {aperta && <Rigenerazioni key={`g${aperta.id}`} dati={dati} risorsa={aperta} busy={busy} fai={fai} />}
            {aperta && !aperta.di_sistema && <Possessori dati={dati} risorsa={aperta} busy={busy} fai={fai} />}
          </>
          : (
            <Win title="Scheda della risorsa">
              <p className="small muted">Scegli una risorsa dall'elenco, oppure creane una nuova: una barra come il KI, o un contatore a tacche che si accumula e si spende (Furia, Cariche…).</p>
              <p className="hint">I valori qui sono quelli di partenza: cambiali quando vuoi. Il massimo non si salva sulle schede: è sempre la formula, più i bonus degli oggetti.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, risorsa, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezRisorse; risorsa: RisorsaDef | null; busy: boolean; errore: string | null; fai: Fai<SezRisorse>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la risorsa da cui nasce la copia (formula, aspetto, colore; il codice si scrive di nuovo) */
  modello: RisorsaDef | null;
}) {
  const toast = useToast();
  const src = risorsa ?? modello;
  const [m, setM] = useState(() => ({
    codice: risorsa?.codice ?? "", nome: risorsa?.nome ?? (modello ? nomeCopia(modello.nome, dati.risorse.map((r) => r.nome)) : ""), descrizione: src?.descrizione ?? "", colore: src?.colore ?? "",
    aspetto: (src?.aspetto ?? "barra") as Aspetto, segue: modello?.di_sistema ? false : src?.segue_statistica ?? false, alias: (risorsa?.alias ?? []).join(", "),
    max: src ? formulaModulo(src.max) : formulaVuota("10"),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("risorse", risorsa?.id ?? "nuova", m, setM);
  const sistema = !!risorsa?.di_sistema;
  const codice = m.codice.trim().toUpperCase();
  const tema = COLORI.some(([v]) => v === m.colore);
  const guasto = !m.nome.trim() ? "Dai un nome alla risorsa."
    : !risorsa && !/^[A-Z][A-Z0-9]{0,9}$/.test(codice) ? "Il codice ha da 1 a 10 lettere maiuscole o cifre (es. KI)."
    : problemaFormula(m.max);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, colore: m.colore || null, aspetto: m.aspetto,
                    alias: elencoAlias(m.alias), max: formulaCorpo(m.max), ...(sistema ? {} : { segue_statistica: m.segue }) };
    const r = await fai(() => (risorsa ? catalogoApi.modificaRisorsa(risorsa.id, corpo) : catalogoApi.creaRisorsa({ ...corpo, codice, nome: corpo.nome })));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [risorsa ? `«${corpo.nome}» aggiornata: vale subito per chi la possiede.` : `«${corpo.nome}» è nel catalogo: dalle una rigenerazione e assegnala.`], { gold: !risorsa });
    if (poi) nuova();
    else if (!risorsa && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={risorsa ? `Scheda · ${risorsa.nome}` : "Nuova risorsa"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} nota="il codice è unico: scrivine uno; le rigenerazioni e i possessori si danno dopo" />
        <Campo label="Nome">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Codice" title={risorsa ? "Il codice non cambia: è ciò che le meccaniche salvate scrivono per indicare la risorsa" : "La sigla della risorsa (es. KI): poi non cambia"}>
          <input className="input" value={risorsa ? m.codice : codice} maxLength={10} disabled={!!risorsa} required onChange={(e) => set({ codice: e.target.value })} />
        </Campo>
        <Campo label="Aspetto" title="Solo come si mostra: una barra, oppure un contatore a tacche per ciò che si accumula e si spende">
          <select className="input" value={m.aspetto} onChange={(e) => set({ aspetto: e.target.value as Aspetto })}>
            {dati.aspetti.map((a) => <option key={a} value={a}>{a === "barra" ? "Barra" : "Tacche"}</option>)}
          </select>
        </Campo>
        <Campo label="Colore">
          <span className="ct-colore">
            <select className="input" value={tema ? m.colore : "altro"} onChange={(e) => set({ colore: e.target.value === "altro" ? "#8f6ff2" : e.target.value })}>
              {COLORI.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              <option value="altro">un altro…</option>
            </select>
            {!tema && <input type="color" className="ct-tinta" aria-label="Colore della risorsa" value={/^#[0-9a-fA-F]{6}$/.test(m.colore) ? m.colore : "#8f6ff2"}
                             onChange={(e) => set({ colore: e.target.value })} />}
          </span>
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <FormulaEditor legenda="Massimo" title="Il massimo è questa formula, più i bonus degli oggetti. Senza termini è un numero fisso"
                       value={m.max} onChange={(max) => set({ max })}
                       riferimenti={riferimenti(dati, m.max.termini.map((t) => t.ref), risorsa?.id ?? null)} />
        <label className="ab-check small ab-largo" title="Come il KI: chi ha la statistica emergente scritta nella formula del massimo possiede la risorsa, e viceversa">
          <input type="checkbox" checked={m.segue} disabled={sistema} onChange={(e) => set({ segue: e.target.checked })} />
          {sistema ? "Risorsa di sistema: ogni PG la ha" : "La possiede chi ha la statistica emergente della formula"}
        </label>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!risorsa} archiviata={!!risorsa?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={risorsa ? () => duplica(risorsa.id) : undefined}
                fissa={sistema ? "Una risorsa di sistema non si archivia" : undefined}
                onArchivia={() => risorsa && fai(() => catalogoApi.archiviaRisorsa(risorsa.id, !risorsa.archiviata))} />
      </form>
    </Scheda>
  );
}

function Rigenerazioni({ dati, risorsa, busy, fai }: { dati: SezRisorse; risorsa: RisorsaDef; busy: boolean; fai: Fai<SezRisorse> }) {
  const [aperto, setAperto] = useState<number | null>(null);
  const contesti = dati.contesti.filter((c) => !c.archiviata || risorsa.rigenerazioni.some((g) => g.contesto_id === c.id));
  return (
    <Win title={`Rigenerazione · ${risorsa.codice}`}>
      <p className="hint">Una regola per contesto: «formula ogni tot». Senza regola, in quel contesto la risorsa non si rigenera. Una formula negativa la fa disperdere; non scende mai sotto zero.</p>
      <ul className="ct-regole">
        {contesti.map((c) => {
          const g = risorsa.rigenerazioni.find((x) => x.contesto_id === c.id) ?? null;
          return (
            <li key={c.id}>
              <div className="ct-regola" title={[c.nome, sottoContesto(c, dati.turno_secondi), c.descrizione].filter(Boolean).join("\n")}>
                <span className={`ab-nome${c.archiviata ? " ct-archiviata" : ""}`}>{c.nome}</span>
                <span className="ab-sotto small muted">{g ? `${g.formula.testo} ogni ${durataTesto(g.ogni_secondi, dati.turno_secondi, false)}` : "non si rigenera"}</span>
                {g?.mostra && <span className="chip muted ab-chip" title={`Compare sulla scheda come «${g.etichetta || `Regen ${risorsa.codice}`}»`}>sulla scheda</span>}
                <button type="button" className="btn ghost" aria-expanded={aperto === c.id} onClick={() => setAperto(aperto === c.id ? null : c.id)}>
                  {g ? "Modifica" : "Aggiungi"}
                </button>
              </div>
              {aperto === c.id && <Regola dati={dati} risorsa={risorsa} contesto={c} regola={g} busy={busy} fai={fai} chiudi={() => setAperto(null)} />}
            </li>
          );
        })}
      </ul>
    </Win>
  );
}

function Regola({ dati, risorsa, contesto, regola, busy, fai, chiudi }: {
  dati: SezRisorse; risorsa: RisorsaDef; contesto: ContestoDef; regola: RigenerazioneDef | null; busy: boolean; fai: Fai<SezRisorse>; chiudi: () => void;
}) {
  const parti = durataParti(regola?.ogni_secondi ?? (contesto.turno_scontro ? dati.turno_secondi : 60), dati.turno_secondi, false);
  const [f, setF] = useState<FormulaModulo>(() => (regola ? formulaModulo(regola.formula) : formulaVuota("1")));
  const [ogni, setOgni] = useState(parti.valore);
  const [unita, setUnita] = useState<Unita>(parti.unita);
  const [mostra, setMostra] = useState(regola?.mostra ?? false);
  const [etichetta, setEtichetta] = useState(regola?.etichetta ?? "");
  const [misura, setMisura] = useState(regola?.unita ?? "");
  const secondi = secondiDi(numero(ogni), unita, dati.turno_secondi);
  const guasto = problemaFormula(f) || (secondi == null ? "«Ogni quanto» è un numero intero di secondi maggiore di zero." : "");

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto || secondi == null) return;
    const r = await fai(() => catalogoApi.rigenerazione(risorsa.id, contesto.id, { ...formulaCorpo(f), ogni_secondi: secondi, mostra, etichetta: etichetta.trim(), unita: misura.trim() }));
    if (r) chiudi();
  }
  return (
    <form className="ab-form ct-sotto" onSubmit={salva}>
      <FormulaEditor legenda={`Quanto, in «${contesto.nome}»`} title="Può riferirsi al massimo della risorsa stessa («15% del massimo»: MP max × 15 / 100)"
                     value={f} onChange={setF} riferimenti={riferimenti(dati, f.termini.map((t) => t.ref), null)} />
      <Campo label="Ogni" title="Il ritmo: la formula vale per questo tempo, e si applica in proporzione al tempo trascorso">
        <span className="ct-colore">
          <input className="input num" inputMode="numeric" value={ogni} onChange={(e) => setOgni(e.target.value)} />
          <select className="input" value={unita} aria-label="Unità di tempo" onChange={(e) => setUnita(e.target.value as Unita)}>
            {TEMPI.map((u) => <option key={u} value={u}>{u}</option>)}
          </select>
        </span>
      </Campo>
      <label className="ab-check small" title="La regola compare fra i valori derivati della scheda, e un oggetto può darle un bonus. Togliendola, i bonus degli oggetti che la indicavano non valgono più">
        <input type="checkbox" checked={mostra} onChange={(e) => setMostra(e.target.checked)} /> mostra sulla scheda
      </label>
      {mostra && <>
        <Campo label="Come si chiama sulla scheda">
          <input className="input" value={etichetta} maxLength={120} placeholder={`Regen ${risorsa.codice}`} onChange={(e) => setEtichetta(e.target.value)} />
        </Campo>
        <Campo label="Unità mostrata" title="Il testo dopo il numero: «HP/min», «a turno»">
          <input className="input" value={misura} maxLength={40} placeholder="es. al minuto" onChange={(e) => setMisura(e.target.value)} />
        </Campo>
      </>}
      <div className="row ab-largo ab-azioni">
        {regola && (
          <button type="button" className="btn danger" disabled={busy} title="Senza regola, in questo contesto la risorsa non si rigenera"
                  onClick={() => fai(() => catalogoApi.togliRigenerazione(risorsa.id, contesto.id)).then((r) => { if (r) chiudi(); })}>Togli la regola</button>
        )}
        <span className="spacer" />
        <span className="hint bad" role="alert">{guasto}</span>
        <button type="submit" className="btn primary" disabled={busy || !!guasto}>Salva la regola</button>
      </div>
    </form>
  );
}

function Possessori({ dati, risorsa, busy, fai }: { dati: SezRisorse; risorsa: RisorsaDef; busy: boolean; fai: Fai<SezRisorse> }) {
  const hanno = dati.personaggi.filter((p) => p.risorse.includes(risorsa.id)).map((p) => String(p.id));
  function cambia(nuovi: string[]) {
    const dato = nuovi.find((x) => !hanno.includes(x)), tolto = hanno.find((x) => !nuovi.includes(x));
    if (dato) fai(() => catalogoApi.assegnaRisorsa(risorsa.id, Number(dato), true));
    else if (tolto) fai(() => catalogoApi.assegnaRisorsa(risorsa.id, Number(tolto), false));
  }
  return (
    <Win title={`Chi possiede ${risorsa.codice}`} right={<span className="small muted">{hanno.length} su {dati.personaggi.length}</span>}>
      {dati.personaggi.length === 0
        ? <p className="small muted">Non ci sono ancora personaggi.</p>
        : <Scelte legenda="Personaggi" scelte={hanno} onChange={cambia} disabled={busy || risorsa.archiviata}
                  opzioni={dati.personaggi.map((p) => ({ key: String(p.id), label: p.nome }))} />}
      <p className="hint">{risorsa.segue_statistica
        ? "Segue una statistica: chi ha la statistica la possiede già. Darla o toglierla qui dà o toglie anche la statistica."
        : "Chi la riceve parte dal massimo. Toglierla cancella il suo valore attuale."}{risorsa.archiviata ? " È archiviata: riportala nel catalogo per assegnarla." : ""}</p>
    </Win>
  );
}

function Contesti({ dati, busy, fai, errore }: { dati: SezRisorse; busy: boolean; fai: Fai<SezRisorse>; errore: string | null }) {
  const [nome, setNome] = useState("");
  // D515: ciò che un contesto concede a chi è in quell'attività mentre il tempo passa
  const [concede, setConcede] = useState<number | null>(null);
  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim()) return;
    if (await fai(() => catalogoApi.creaContesto({ nome: nome.trim() }))) setNome("");
  }
  return (
    <Win title="Contesti" right={<span className="small muted">{dati.contesti.filter((c) => !c.archiviata).length} in uso</span>}>
      <p className="hint">Ciò che un personaggio sta facendo mentre il tempo passa. Uno solo è quello del turno di scontro, uno solo quello del «Riposo del gruppo».</p>
      <ul className="ab-cat scroll-y" style={altezza("min(40vh, 320px)")}>
        {dati.contesti.map((c) => <ContestoRiga key={c.id} c={c} turno={dati.turno_secondi} busy={busy} fai={fai} />)}
      </ul>
      <form className="ab-nuova" onSubmit={aggiungi}>
        <input className="input" value={nome} maxLength={120} placeholder="Contesto nuovo" aria-label="Nome del contesto nuovo" onChange={(e) => setNome(e.target.value)} />
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Aggiungi</button>
      </form>
      <InlineError message={errore} />
      <div className="row" title="Ciò che riceve chi è in questa attività mentre il tempo passa (Viaggio, Veglia…): vincolata vale solo finché dura">
        <select className="input" value={concede ?? ""} aria-label="Contesto di cui vedere le concessioni" onChange={(e) => setConcede(e.target.value ? Number(e.target.value) : null)}>
          <option value="">Concessioni di un contesto…</option>
          {dati.contesti.filter((c) => !c.archiviata).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
        </select>
      </div>
      {concede != null && <ConcessioniFonte key={concede} fonte={{ tipo: "contesto", id: concede }} titolo="Ciò che dà a chi è in questa attività" />}
    </Win>
  );
}

function ContestoRiga({ c, turno, busy, fai }: { c: ContestoDef; turno: number; busy: boolean; fai: Fai<SezRisorse> }) {
  const ore = (s: number | null) => (s == null ? "" : String(Math.round((s / 3600) * 100) / 100).replace(".", ","));
  const [nome, setNome] = useState(c.nome);
  const [durata, setDurata] = useState(ore(c.riposo_secondi));
  const toast = useToast();
  useEffect(() => { setNome(c.nome); setDurata(ore(c.riposo_secondi)); }, [c.nome, c.riposo_secondi]);
  function rinomina() {
    const v = nome.trim();
    if (!v || v === c.nome) { setNome(c.nome); return; }
    fai(() => catalogoApi.modificaContesto(c.id, { nome: v })).then((r) => { if (!r) setNome(c.nome); else toast("CATALOGO", [`Contesto «${c.nome}» → «${v}».`]); });
  }
  function salvaDurata() {
    const n = numero(durata), s = n == null ? null : Math.round(n * 3600);
    if (s == null || !Number.isFinite(s) || s <= 0 || s === c.riposo_secondi) { setDurata(ore(c.riposo_secondi)); return; }
    fai(() => catalogoApi.modificaContesto(c.id, { riposo_secondi: s })).then((r) => { if (!r) setDurata(ore(c.riposo_secondi)); else toast("CATALOGO", [`«${c.nome}»: riposo di ${ore(s)} ore.`]); });
  }
  return (
    <li className={`ab-cat-r ct-contesto${c.archiviata ? " archiviata" : ""}`} title={[sottoContesto(c, turno), c.descrizione, c.alias.length ? `Altri nomi: ${c.alias.join(", ")}` : ""].filter(Boolean).join("\n")}>
      <input className="input ab-cat-nome" value={nome} maxLength={120} aria-label={`Nome del contesto ${c.nome}`} disabled={busy}
             title="Clicca per rinominare" onChange={(e) => setNome(e.target.value)} onBlur={rinomina} onKeyDown={invio} />
      <button type="button" className={`chip ct-ruolo${c.turno_scontro ? " gold" : " muted"}`} aria-pressed={c.turno_scontro} disabled={busy || c.archiviata}
              title={c.turno_scontro ? "È il contesto del turno di scontro: clicca per toglierglielo (a fine turno nulla si rigenera più)" : "Fanne il contesto del turno di scontro: a fine turno valgono le sue regole"}
              onClick={() => fai(() => catalogoApi.modificaContesto(c.id, { turno_scontro: !c.turno_scontro }))}>turno</button>
      <button type="button" className={`chip ct-ruolo${c.riposo ? " gold" : " muted"}`} aria-pressed={c.riposo} disabled={busy || c.archiviata}
              title={c.riposo ? "È il contesto del «Riposo del gruppo»: clicca per toglierglielo (il riposo non si potrà fare finché non ne scegli un altro)" : "Fanne il contesto del «Riposo del gruppo» (durata proposta: 8 ore)"}
              onClick={() => fai(() => catalogoApi.modificaContesto(c.id, { riposo_secondi: c.riposo ? null : 8 * 3600 }))}>riposo</button>
      {c.riposo && <>
        <input className="input num ct-ore" inputMode="decimal" value={durata} aria-label="Durata proposta del riposo, in ore" disabled={busy}
               title={`Durata proposta del riposo: ${durataTesto(c.riposo_secondi, turno, false)}`} onChange={(e) => setDurata(e.target.value)} onBlur={salvaDurata} onKeyDown={invio} />
        <span className="small muted">ore</span>
      </>}
      <span className="chip muted ab-chip" title={`${c.regole} risorse hanno una regola in questo contesto`}>{c.regole}</span>
      <BottoneArchivio nome={c.nome} archiviata={c.archiviata} busy={busy} onClick={() => fai(() => catalogoApi.archiviaContesto(c.id, !c.archiviata))} />
    </li>
  );
}
