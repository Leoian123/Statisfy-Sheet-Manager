/* Catalogo → Status (solo Master). È l'unico posto in cui uno status nasce: gli altri editor lo scelgono dall'elenco.
   Uno status può derivare da un altro: ne eredita i flag e i campi lasciati vuoti, e per il motore è anche il suo
   genitore. Genitore, «diventa», tipo di danno e i tre status di una combinazione si scelgono: sono riferimenti.
   D113: lo status agisce in proprio. Ciò che succede da solo a chi lo porta sta sullo status: i comportamenti sono
   caselle fra i suoi flag, i numeri sono le sue righe (ModificatoriEditor, con quelle ereditate in sola lettura).
   Uno status può anche concedere abilità (ConcessioniEditor), con le regole di ogni concessione: ciò che concede è
   del personaggio.
   D122: niente categorie. Se due status possono stare insieme lo decide il ramo da cui discendono («Ciò che ne
   deriva si unisce»), con la priorità e l'eccezione «si unisce comunque»; uno status può avere più genitori. Una
   combinazione può non dare nulla: i due status si annullano.
   D131: «Alla scadenza applica» è un'applicazione di status completa, la forma di ogni veicolo (ApplicazioneEditor).
   D717: uno status può mostrare qualcosa di chi lo porta a chi glielo ha messo, finché dura. */
import { useState } from "react";
import { voc } from "../../lib/vocabolari";
import { catalogoApi, type Polarita, type SezStatus, type StatusCat } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, NotaCopia, Scelte, Scheda, altezza, lasciare, nomeCopia, useBozza, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ApplicazioneEditor } from "../../components/ApplicazioneEditor";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { ModificatoriEditor } from "../../components/ModificatoriEditor";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { voceDaRicerca } from "../../lib/daCompletare";
import { bozzaDa, erroreBozze, righeDa, testoModificatori } from "../../lib/modificatori";
import { bozzaConcDa, erroreConcessioni, righeConcDa, senzaId } from "../../lib/titoli";
import {
  UNITA, applicazioneDa, bozzaApplicazione, dettaglioStatus, durataParti, durataTesto, elencoAlias, flagEreditati, flagPropri, norm,
  numeriStatus, numero, possibiliAltriGenitori, possibiliGenitori, secondiDi, sottoStatus, testoApplicazione, testoRamo, type Unita,
} from "../../lib/catalogo";
import { conMostra, testoMostra } from "../../lib/visione";

const TITOLO = "Status";
const PROPRIO = "__proprio";
const NULLA = "__nulla";
// D127, D128: i comportamenti che infliggono danno (`app/tipi_danno.py::FLAG_DANNO`, dal server, D524): chiedono il tipo

export function StatusCatalogo() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.status);
  const [scelta, setScelta] = useState<number | "nuova" | null>(() => voceDaRicerca(window.location.search));  // D360
  const [polarita, setPolarita] = useState<Polarita | "">("");
  const [derivaDa, setDerivaDa] = useState<number | null>(null);
  const [copiaDa, setCopiaDa] = useState<number | null>(null);
  const [giro, setGiro] = useState(0);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.status.find((s) => s.id === scelta) ?? null : null;
  const modello = copiaDa != null ? dati.status.find((s) => s.id === copiaDa) ?? null : null;
  // B, E: «Salva e nuova» riparte da un modulo vuoto; «Duplica» da una copia; cambiare voce chiede se ci sono modifiche
  const vai = (v: number | "nuova", genitore: number | null = null, copia: number | null = null) => {
    setError(null); setDerivaDa(genitore); setCopiaDa(copia); setScelta(v);
    if (v === "nuova") setGiro((g) => g + 1);
  };
  const apri = async (v: number | "nuova", genitore: number | null = null, copia: number | null = null) => { if (await lasciare()) vai(v, genitore, copia); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.status} scelta={scelta} onScegli={(id) => apri(id)} onNuova={() => apri("nuova")} nuova="Nuovo status"
              vuoto="Il catalogo è vuoto." altro={(s) => [s.descrizione]} mostra={(s) => !polarita || s.polarita === polarita}
              filtri={
                <select className="input" value={polarita} aria-label="Polarità" onChange={(e) => setPolarita(e.target.value as Polarita | "")}>
                  <option value="">Tutti</option>
                  <option value="buono">Positivi</option>
                  <option value="cattivo">Negativi</option>
                  <option value="neutro">Neutri</option>
                </select>
              }
              riga={(s) => ({
                sotto: sottoStatus(s, dati),
                chips: <>
                  {s.flags.length > 0 && <span className="chip muted ab-chip" title={`${s.flags.length} flag: passa sopra alla riga per leggerli`}>{s.flags.length}</span>}
                  {s.concessioni.length + s.concessioni_ereditate.length > 0 && (
                    <span className="chip gold ab-chip" title={`Concede: ${[...s.concessioni_ereditate, ...s.concessioni].map((c) => c.oggetto).join(", ")}`}>
                      {s.concessioni.length + s.concessioni_ereditate.length} conc.</span>
                  )}
                  {numeriStatus(s).length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi lo porta: ${testoModificatori(numeriStatus(s))}`}>
                      ±{numeriStatus(s).length}</span>
                  )}
                  <span className={`chip ab-chip ${s.polarita === "buono" ? "good" : s.polarita === "cattivo" ? "bad" : ""}`}>{s.polarita === "buono" ? "positivo" : s.polarita === "cattivo" ? "negativo" : "neutro"}</span>
                </>,
                dettaglio: dettaglioStatus(s, dati),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `s${aperto.id}-${aperto.archiviata}` : `nuovo-${derivaDa}-${giro}`} dati={dati} status={aperto} derivaDa={derivaDa}
                    modello={aperto ? null : modello} busy={busy} errore={error} fai={fai}
                    chiudi={async () => { if (await lasciare()) setScelta(null); }} creato={(id) => vai(id)} deriva={(id) => apri("nuova", id)}
                    nuova={() => vai("nuova")} duplica={(id) => apri("nuova", null, id)} />
          : (
            <Win title="Scheda dello status">
              <p className="small muted">Scegli uno status dall'elenco, oppure creane uno nuovo. Per una variante («Veleno forte») apri lo status di partenza e scegli «Crea un derivato».</p>
              <p className="hint">Uno status nasce solo qui: nell'editor delle meccaniche e in «Applica status» si sceglie da questo elenco.</p>
              <p className="hint">Uno status agisce da sé su chi lo porta (comportamenti e numeri), e può anche concedere abilità: quelle sono del personaggio, con le regole di ogni concessione.</p>
            </Win>
          )}
        <Combinazioni dati={dati} busy={busy} fai={fai} errore={scelta == null ? error : null} />
      </div>
    </div>
  );
}

function Modulo({ dati, status, derivaDa, modello, busy, errore, fai, chiudi, creato, deriva, nuova, duplica }: {
  dati: SezStatus; status: StatusCat | null; derivaDa: number | null; busy: boolean; errore: string | null; fai: Fai<SezStatus>;
  chiudi: () => void; creato: (id: number) => void; deriva: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: lo status da cui nasce la copia (stesso genitore, stessi flag e campi propri) */
  modello: StatusCat | null;
}) {
  const toast = useToast();
  const madre = derivaDa != null ? dati.status.find((s) => s.id === derivaDa) ?? null : null;
  const src = status ?? modello;
  const durata = durataParti(src?.propri.durata_suggerita_s ?? null, dati.turno_secondi);
  const [m, setM] = useState(() => ({
    nome: status?.nome ?? (modello ? nomeCopia(modello.nome, dati.status.map((x) => x.nome)) : ""), descrizione: src?.descrizione ?? "", polarita: (src?.polarita ?? madre?.polarita ?? "neutro") as Polarita,
    parent_id: src ? src.parent_id : derivaDa,
    // D122: i genitori in più e la regola di ramo come lo status la dichiara ("" = non dichiarata: si eredita)
    altri: (src?.genitori_ids ?? []).filter((g) => g !== src?.parent_id),
    unibile: src?.propri.unibile == null ? "" : src.propri.unibile ? "si" : "no",
    priorita: src?.propri.priorita == null ? "" : String(src.propri.priorita),
    eccezione: src?.propri.eccezione_priorita == null ? "" : String(src.propri.eccezione_priorita),
    flags: src ? flagPropri(dati.status, src) : [],
    stack: src?.propri.stack_max == null ? "" : String(src.propri.stack_max), soglia: src?.propri.soglia == null ? "" : String(src.propri.soglia),
    diventa_id: src?.propri.diventa_id ?? null as number | null, durata: durata.valore, unita: durata.unita as Unita,
    // D124: suggerisce «finché l'origine lo mantiene» ("" = non dichiarato: si eredita)
    origine: src?.propri.durata_suggerita_origine == null ? "" : src.propri.durata_suggerita_origine ? "si" : "no",
    dispellabile: src?.dispellabile ?? madre?.dispellabile ?? true,
    tipo: src?.propri.tipo_danno == null ? "" : src.propri.tipo_danno === `voce:${src.id}` ? PROPRIO : src.propri.tipo_danno,
    alias: (status?.alias ?? []).join(", "),
    conc: (src?.concessioni ?? []).map(bozzaConcDa).map((b) => (status ? b : senzaId(b))),
    mods: (src?.modificatori ?? []).map(bozzaDa).map((b) => (status ? b : { ...b, id: null })),
    // D113 §6, D131: «alla scadenza applica», un'applicazione completa, la sua (vuota = niente, o quella del genitore)
    scad: bozzaApplicazione(src?.propri.alla_scadenza, dati.turno_secondi),
    mostra: src?.propri.mostra ?? [],
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("status", status?.id ?? "nuova", m, setM);
  const genitore = m.parent_id == null ? null : dati.status.find((s) => s.id === m.parent_id) ?? null;
  const ereditati = flagEreditati(dati.status, m.parent_id);
  const stack = numero(m.stack), soglia = numero(m.soglia), tempo = numero(m.durata);
  const priorita = numero(m.priorita), eccezione = numero(m.eccezione);
  const relativo = (n: number | null) => n == null || (Number.isInteger(n) && n >= -1000 && n <= 1000);
  const secondi = m.durata.trim() === "" ? null : secondiDi(tempo, m.unita, dati.turno_secondi);
  const allaScadenza = applicazioneDa(m.scad, dati.turno_secondi);
  // scelto lo status, la durata a tempo vuota parte dalla sua durata suggerita
  const suggerita = (id: number) => {
    const s = dati.status.find((x) => x.id === id)?.durata_suggerita_s ?? null;
    const p = s == null ? null : durataParti(s, dati.turno_secondi);
    return p ? { durata: p.valore, unita: p.unita } : null;
  };
  const intero = (n: number | null) => n == null || (Number.isInteger(n) && n >= 1 && n <= 99);
  // D127, D128: uno status che infligge danno (propri o ereditati) dichiara il tipo, suo o ereditato
  const infligge = voc().comportamenti.flag_danno.some((f) => m.flags.includes(f) || ereditati.includes(f));
  const guasto =!m.nome.trim() ? "Dai un nome allo status."
    : !intero(stack) ? "Gli stack massimi sono un intero da 1 a 99, oppure vuoto."
    : !intero(soglia) ? "La soglia è un intero da 1 a 99, oppure vuota."
    : m.durata.trim() !== "" && secondi == null ? "La durata suggerita è un numero maggiore di zero, oppure vuota."
    : m.diventa_id != null && soglia == null ? "Per trasformarsi in un altro status serve la soglia di stack."
    : !relativo(priorita) || !relativo(eccezione) ? "Le priorità sono numeri interi (più basso = precedenza più alta), oppure vuote."
    : m.altri.length > 0 && m.parent_id == null ? "Un genitore in più si aggiunge a un derivato: scegli prima da quale status deriva."
    : infligge && !m.tipo && !genitore?.tipo_danno ? "Lo status infligge danno (danno a turno o riflesso): scegli il tipo di danno."
    : allaScadenza.errore || erroreBozze(m.mods) || erroreConcessioni(m.conc, dati.concedibili);
  const nomeTipo = (rif: string | null) => dati.tipi_danno.find((t) => t.rif === rif)?.nome ?? rif ?? "";
  const eredita = (v: string | number | null | undefined, testo = (x: string | number) => String(x)) =>
    (genitore && v != null && v !== "" ? `da ${genitore.nome}: ${testo(v)}` : "");
  const basi = status ? Object.entries(dati.basi).filter(([, id]) => id === status.id).map(([f]) => f) : [];
  const figli = status ? dati.status.filter((s) => s.parent_id === status.id || s.genitori_ids.includes(status.id)).length : 0;
  const altri = dati.status.filter((s) => s.id !== status?.id && (!s.archiviata || s.id === m.diventa_id))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  // D113: i comportamenti (ciò che lo status fa a chi lo porta) e le altre regole (quando finisce…) sono flag suoi
  const gruppo = (mod: boolean) => dati.flags.filter((f) => f.modificatore === mod).map((f) => ({ key: f.key, label: f.testo, title: f.key }));
  const ereditate = genitore ? numeriStatus(genitore) : [];

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, polarita: m.polarita, parent_id: m.parent_id,
      genitori_ids: m.parent_id == null ? [] : m.altri.filter((g) => g !== m.parent_id),
      unibile: m.unibile === "" ? null : m.unibile === "si", priorita, eccezione_priorita: eccezione,
      flags: m.flags.filter((f) => !ereditati.includes(f)), stack_max: stack, soglia, diventa_id: m.diventa_id, durata_suggerita_s: secondi,
      durata_suggerita_origine: m.origine === "" ? null : m.origine === "si",
      dispellabile: m.dispellabile, tipo_danno: m.tipo && m.tipo !== PROPRIO ? m.tipo : null, danno_proprio: m.tipo === PROPRIO, alias: elencoAlias(m.alias),
      modificatori: righeDa(m.mods), concessioni: righeConcDa(m.conc), alla_scadenza: allaScadenza.valore,
      mostra: m.mostra,
    };
    const r = await fai(() => (status ? catalogoApi.modificaStatus(status.id, corpo) : catalogoApi.creaStatus(corpo)));
    if (!r) return;
    const salvato = r.status.find((x) => x.id === (status?.id ?? r.id));
    if (salvato) set({ conc: salvato.concessioni.map(bozzaConcDa), mods: salvato.modificatori.map(bozzaDa) });
    bozza.salvato();
    toast("CATALOGO", [status ? `«${corpo.nome}» aggiornato: vale subito per chi lo ha addosso.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !status });
    if (poi) nuova();
    else if (!status && r.id != null) creato(r.id);
  }

  return (
    <Scheda titolo={status ? `Scheda · ${status.nome}` : madre ? `Nuovo derivato di ${madre.nome}` : "Nuovo status"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" title="Se lo cambi, il nome di prima resta fra gli altri nomi: le abilità già scritte lo ritrovano">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Polarità" title="Il motore la usa per dissolvi, ruba e cure: positivo = beneficio, negativo = dannoso, neutro = nessuno dei due">
          <select className="input" value={m.polarita} onChange={(e) => set({ polarita: e.target.value as Polarita })}>
            <option value="cattivo">Negativo</option>
            <option value="buono">Positivo</option>
            <option value="neutro">Neutro</option>
          </select>
        </Campo>
        <Campo label="Deriva da" title="Un derivato eredita i flag e i campi lasciati vuoti, e per il motore è anche il suo genitore: chi resiste a Veleno resiste a Veleno forte">
          <select className="input" value={m.parent_id ?? ""} onChange={(e) => set({ parent_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">— nessuno: è uno status di base —</option>
            {possibiliGenitori(dati.status, status?.id ?? null, m.parent_id).map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
          </select>
        </Campo>
        {m.parent_id != null && (
          <Campo label="Deriva anche da" title="Gli altri genitori («Ustione da freddo» deriva da «Assiderato» e da «Scottato»): per il motore è anche ciascuno di loro">
            <select className="input" value="" onChange={(e) => e.target.value && set({ altri: [...m.altri, Number(e.target.value)] })}>
              <option value="">{m.altri.length ? "— aggiungi —" : "— nessun altro —"}</option>
              {possibiliAltriGenitori(dati.status, status?.id ?? null, m.parent_id).filter((s) => !m.altri.includes(s.id))
                .map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
            </select>
            {m.altri.map((g) => (
              <span key={g} className="chip violet ab-chip">{dati.status.find((s) => s.id === g)?.nome ?? g}
                <button type="button" className="btn ghost icon" aria-label="Togli il genitore" onClick={() => set({ altri: m.altri.filter((x) => x !== g) })}>✕</button>
              </span>
            ))}
          </Campo>
        )}
        <Campo label="Ciò che ne deriva si unisce" title="Se gli status che discendono da questo possono stare insieme sullo stesso portatore. Per due status vale il primo antenato che hanno in comune; uno status che non deriva da nulla e non dichiara vale «no». Senza antenati in comune convivono sempre">
          <select className="input" value={m.unibile} onChange={(e) => set({ unibile: e.target.value as "" | "si" | "no" })}>
            <option value="">{genitore ? `da ${genitore.nome}: ${genitore.unibile ? "sì" : "no"}` : "— non dichiarato: no —"}</option>
            <option value="si">Sì, convivono</option>
            <option value="no">No, ne resta uno</option>
          </select>
        </Campo>
        <Campo label="Priorità" title="Quando due status non possono convivere resta il derivato; altrimenti quello con la priorità più alta (numero più basso); a parità il nuovo arrivato. Vuota = ereditata (1 per uno status che non deriva da nulla)">
          <input className="input num" inputMode="numeric" value={m.priorita} onChange={(e) => set({ priorita: e.target.value })}
                 placeholder={genitore ? `da ${genitore.nome}: ${genitore.priorita}` : "1"} />
        </Campo>
        <Campo label="Si unisce comunque, priorità" title={`L'eccezione: con una priorità più alta (numero più basso) di quella della regola di ramo (${dati.priorita_regola}) lo status convive anche dove il ramo dice «no». A parità vince «no». Vuota = nessuna eccezione`}>
          <input className="input num" inputMode="numeric" value={m.eccezione} onChange={(e) => set({ eccezione: e.target.value })}
                 placeholder={genitore?.eccezione_priorita != null ? `da ${genitore.nome}: ${genitore.eccezione_priorita}` : "nessuna"} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione ?? ""} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <Campo label="Durata suggerita" title="Solo un suggerimento per chi lo applica. Vuota = resta finché non viene rimosso">
          <span className="ct-colore">
            <input className="input num" inputMode="decimal" value={m.durata} onChange={(e) => set({ durata: e.target.value })}
                   placeholder={eredita(genitore?.durata_suggerita_s, (s) => durataTesto(Number(s), dati.turno_secondi)) || "perenne"} />
            <select className="input" value={m.unita} aria-label="Unità della durata" onChange={(e) => set({ unita: e.target.value as Unita })}>
              {UNITA.map((u) => <option key={u} value={u}>{u}</option>)}
            </select>
          </span>
        </Campo>
        <Campo label="Suggerisce «finché lo mantiene»" title="Chi lo applica a mano si vede proporre la durata «finché l'origine lo mantiene» invece dei secondi. Vuoto = come il genitore">
          <select className="input" value={m.origine} onChange={(e) => set({ origine: e.target.value })}>
            <option value="">{genitore ? `come ${genitore.nome} (${genitore.durata_suggerita_origine ? "sì" : "no"})` : "no"}</option>
            <option value="si">sì</option>
            <option value="no">no</option>
          </select>
        </Campo>
        <Campo label="Stack massimi" title="Quanti stack può accumulare. Vuoto = nessun limite">
          <input className="input num" inputMode="numeric" value={m.stack} placeholder={eredita(genitore?.stack_max) || "nessun limite"} onChange={(e) => set({ stack: e.target.value })} />
        </Campo>
        <Campo label="Soglia di stack" title="Raggiunti questi stack lo status sparisce e diventa l'altro, da solo">
          <input className="input num" inputMode="numeric" value={m.soglia} placeholder={eredita(genitore?.soglia) || "nessuna"} onChange={(e) => set({ soglia: e.target.value })} />
        </Campo>
        <Campo label="Alla soglia diventa">
          <select className="input" value={m.diventa_id ?? ""} onChange={(e) => set({ diventa_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">— niente —</option>
            {altri.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Alla scadenza applica" largo title="Quando lo status finisce per durata, chi lo portava riceve un'applicazione di status completa, come da ogni altro veicolo: lo status, la durata (a tempo, perenne, finché l'origine lo mantiene, o la suggerita), gli stack, l'intensità, la probabilità. Lo status che arriva ha l'origine di quello scaduto. Non scatta se lo status si toglie prima, si dissolve o si rompe">
          <ApplicazioneEditor id="st-scad" b={m.scad} set={(p) => set({ scad: { ...m.scad, ...p } })} status={dati.status} suggerita={suggerita}
                              vuoto={genitore?.alla_scadenza ? `da ${genitore.nome}: ${testoApplicazione(genitore.alla_scadenza, dati.turno_secondi)}` : "— niente —"} />
        </Campo>
        <Campo label="Mostra a chi l'ha messo" largo title="Finché dura, chi ha applicato lo status vede questo di chi lo porta, e nessun altro: chi pedina qualcuno ne vede le routine, chi lo marchia la vita. Con la Lettura sotto la Furtività di chi lo porta vede un grado in meno. Le routine: sotto «esatto» sa solo che ne ha, «esatto» quali e quando, «intero» anche com'è andata. Vuoto = come il genitore">
          <span className="ab-chips">
            {m.mostra.map((r) => (
              <span key={r.campo} className="chip violet ab-chip">{testoMostra([r])}
                <button type="button" className="btn ghost icon" aria-label={`Togli ${testoMostra([r])}`} onClick={() => set({ mostra: m.mostra.filter((x) => x.campo !== r.campo) })}>✕</button>
              </span>
            ))}
          </span>
          <select className="input" value="" onChange={(e) => {
            const [campo, grado] = e.target.value.split("|");
            if (grado) set({ mostra: conMostra(m.mostra, { campo, grado: Number(grado) }) });
          }}>
            <option value="">{m.mostra.length ? "— aggiungi —" : genitore?.mostra.length ? `da ${genitore.nome}: ${testoMostra(genitore.mostra)}` : "— niente —"}</option>
            {voc().visione.campi.map((c) => (
              <optgroup key={c.v} label={c.nome}>
                {voc().visione.gradi.map((n, g) => g > 0 && !m.mostra.some((x) => x.campo === c.v && x.grado === g)
                  && <option key={g} value={`${c.v}|${g}`}>{c.nome} · {n}</option>)}
              </optgroup>
            ))}
          </select>
        </Campo>
        <Campo label="Tipo di danno" largo title="Il tipo del danno a turno o del danno riflesso che infligge (obbligatorio: un danno ha sempre un tipo, e «puro» si sceglie apposta), o della resistenza o vulnerabilità che dà">
          <select className="input" value={m.tipo} onChange={(e) => set({ tipo: e.target.value })}>
            <option value="">{genitore?.tipo_danno ? `da ${genitore.nome}: ${nomeTipo(genitore.tipo_danno)}` : infligge ? "— scegli il tipo —" : "— nessuno —"}</option>
            <option value={PROPRIO}>È lui stesso un tipo di danno (come Veleno)</option>
            {dati.tipi_danno.filter((t) => t.rif !== `voce:${status?.id}` && (!t.archiviata || t.rif === m.tipo))
              .map((t) => <option key={t.rif} value={t.rif}>{t.nome} · {t.origine}</option>)}
          </select>
        </Campo>
        <label className="ab-check small ab-largo" title="Un effetto «dissolvi» o «purifica» può toglierlo">
          <input type="checkbox" checked={m.dispellabile} onChange={(e) => set({ dispellabile: e.target.checked })} /> si può dissolvere
        </label>
        <Scelte legenda="Che cosa fa a chi lo porta" title="I comportamenti che il motore di combattimento applica a chi ha addosso lo status. «valore» è l'intensità scelta da chi applica lo status"
                opzioni={gruppo(true)} scelte={m.flags} fisse={ereditati} onChange={(flags) => set({ flags })} />
        <Scelte legenda="Quando finisce e altre regole" opzioni={gruppo(false)} scelte={m.flags} fisse={ereditati} onChange={(flags) => set({ flags })} />
        <fieldset className="ab-largo ab-gruppo" title="Ciò che lo status cambia ai numeri di chi lo ha addosso: statistiche, valori derivati, massimi delle risorse, potenza dei miracoli. Vale finché lo status resta. Una riga senza valore («dalla fonte») prende l'intensità con cui lo status è applicato; una riga con il valore scritto vale per ogni stack">
          <legend className="label">Cosa cambia ai numeri</legend>
          <ModificatoriEditor id="ct-mod" righe={m.mods} onChange={(mods) => set({ mods })} ereditati={ereditate} disabled={busy} chi="status" voce={status?.id ?? null} />
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Le abilità (e gli status) del catalogo che lo status dà a chi lo ha addosso, con le regole di ogni concessione. Vincolata: vale finché lo status dura, e chi ha maturato un progresso suo sull'abilità lo tiene. Non vincolata: la riceve quando lo status arriva, e resta sua">
          <legend className="label">Che cosa concede</legend>
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="lo status" riapplicabile facoltativi={dati.stati_concessione} disabled={busy} />
          {genitore && [...genitore.concessioni_ereditate, ...genitore.concessioni].length > 0 && (
            <p className="hint" title={[...genitore.concessioni_ereditate, ...genitore.concessioni].map((c) => c.testo).join("\n")}>
              Da {genitore.nome} eredita anche: {[...genitore.concessioni_ereditate, ...genitore.concessioni].map((c) => c.oggetto).join(", ")}.
            </p>
          )}
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {basi.length > 0 && (
          <p className="hint ab-largo">È lo status che il motore applica da solo per: {basi.join(", ")}. Vale il più vecchio fra quelli di base non archiviati con quel flag: archiviando questo, passa al successivo.</p>
        )}
        {status && figli > 0 && <p className="hint ab-largo">{figli} {figli === 1 ? "status deriva" : "status derivano"} da questo: ciò che cambi qui vale anche per loro.</p>}
        {status && <p className="hint ab-largo">{testoRamo(status)}.</p>}
        {status && (
          <div className="row ab-largo">
            <button type="button" className="btn ghost" disabled={busy || status.archiviata} title={`Crea una variante di ${status.nome}: eredita flag e campi vuoti`}
                    onClick={() => deriva(status.id)}>Crea un derivato</button>
          </div>
        )}
        <Azioni esiste={!!status} archiviata={!!status?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={status ? () => duplica(status.id) : undefined}
                onArchivia={() => status && fai(() => catalogoApi.archiviaStatus(status.id, !status.archiviata))} />
      </form>
    </Scheda>
  );
}

function Combinazioni({ dati, busy, fai, errore }: { dati: SezStatus; busy: boolean; fai: Fai<SezStatus>; errore: string | null }) {
  const [a, setA] = useState(""), [b, setB] = useState(""), [r, setR] = useState("");
  const scelte = dati.status.filter((s) => !s.archiviata).sort((x, y) => norm(x.nome).localeCompare(norm(y.nome), "it"));
  const guasto = a && b && a === b ? "Servono due status diversi." : "";
  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    if (!a || !b || !r || guasto) return;
    // D122: «nulla» = accettata la combinazione, i due status si tolgono e non nasce niente
    if (await fai(() => catalogoApi.creaCombinazione(Number(a), Number(b), r === NULLA ? null : Number(r)))) { setA(""); setB(""); setR(""); }
  }
  const scegli = (v: string, set: (x: string) => void, label: string, nulla = false) => (
    <select className="input" value={v} aria-label={label} onChange={(e) => set(e.target.value)}>
      <option value="">{label}</option>
      {nulla && <option value={NULLA} title="Accettata la combinazione, i due status si tolgono e non nasce niente">Nulla: si annullano</option>}
      {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
    </select>
  );
  return (
    <Win title="Combinazioni" right={<span className="small muted">{dati.combinazioni.length}</span>}>
      <p className="hint">Chi ha addosso i due status può vederli diventare il terzo, oppure annullarsi. Il programma non lo fa da solo: apre una richiesta e decidi tu. Vale anche per i derivati.</p>
      {dati.combinazioni.length > 0 && (
        <ul className="ab-cat scroll-y" style={altezza("min(30vh, 240px)")}>
          {dati.combinazioni.map((c) => (
            <li key={c.id} className="ab-cat-r">
              <span className="ab-sotto">{c.a_nome} + {c.b_nome} → <strong>{c.risultato == null ? "nulla (si annullano)" : c.risultato_nome}</strong></span>
              <button type="button" className="btn ghost icon" disabled={busy} aria-label={`Togli la combinazione ${c.a_nome} più ${c.b_nome}`}
                      title="Togli la regola. Le richieste già aperte restano" onClick={() => fai(() => catalogoApi.eliminaCombinazione(c.id))}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <form className="ct-combo" onSubmit={aggiungi}>
        {scegli(a, setA, "Primo status")}
        {scegli(b, setB, "Secondo status")}
        {scegli(r, setR, "Diventano", true)}
        <button className="btn primary" type="submit" disabled={busy || !a || !b || !r || !!guasto}>Aggiungi</button>
      </form>
      <span className="hint bad" role="alert">{guasto}</span>
      <InlineError message={errore} />
    </Win>
  );
}
