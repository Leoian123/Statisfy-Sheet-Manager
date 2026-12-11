/* Catalogo → Magia (solo Master): le sfere con i giudizi di compatibilità, gli dei e i domini divini.
   Una sfera e un dominio sono anche tipi di danno. I domini sono un albero (D152): ogni dio nasce con il suo, che
   deriva da un altro dominio scelto dall'elenco (il danno del Sole è anche Luce); non si toglie né si scambia.
   L'altra sfera di un giudizio e il genitore di un dominio si scelgono dall'elenco: sono riferimenti per id.
   Il dio è una fonte, come una classe (D137): la sua scheda scrive anche le statistiche che dà e ciò che concede (miracoli, abilità, status), vincolati o no; chi gli è devoto
   lo riceve. La devozione si assegna dalla scheda del personaggio o dall'archivio dei PNG.
   Dio e dominio si archiviano separati (D156): archiviando o ripristinando l'uno, l'editor propone di fare lo stesso
   con l'altro, e decide il Master. Il nome del dominio è obbligatorio per creare un dio (D158); da quale dominio deriva
   parte da quello che il server indica (D157). È originario il dio il cui dominio non deriva da nessuno (D155). */
import { segnoPossessore } from "../../lib/portatori";
import { useEffect, useState } from "react";
import { catalogoApi, type DioDef, type DominioDef, type Giudizio, type SezMagia, type SferaDef } from "../../api/catalogo";
import {
  Attesa, Azioni, BottoneArchivio, Campo, CampoAlias, Elenco, NotaCopia, Scelte, Scheda, altezza, invio, lasciare, nomeCopia, useBozza, useScelta, useSezione,
  vuoleNuova, type Fai,
} from "../../components/catalogo/Comuni";
import { BonusEditor } from "../../components/BonusEditor";
import { ConcessioniPerTipo, StatisticheFonte } from "../../components/StatisticheFonte";
import { InlineError } from "../../components/Status";
import { Tabs } from "../../components/Tabs";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { dettaglioDio, dettaglioSfera, elencoAlias, giudizioDi, originario, propostaArchivio } from "../../lib/catalogo";
import { erroreBozze, righeDa, type BozzaModificatore } from "../../lib/modificatori";
import { AIUTO_BONUS, bozzaStatDa, erroreStatistiche, perGruppo, righeStatDa } from "../../lib/statisticheFonte";
import { bonusDa, bozzaConcDa, erroreConcessioni, righeConcDa, senzaId } from "../../lib/titoli";
import { conferma } from "../../lib/conferma";

type Vista = "sfere" | "dei";

export function Magia() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.magia);
  const [vista, setVista] = useState<Vista>(() => (new URLSearchParams(window.location.search).get("vista") === "dei" ? "dei" : "sfere"));
  const sc = useScelta(setError);
  const scelta = sc.scelta, apri = sc.apri;
  if (!dati) return <Attesa titolo="Magia" errore={errore} pronto={false} />;
  const nomiGiudizi = Object.fromEntries(dati.giudizi.map((g) => [g.key, g.nome]));
  const nature = Object.fromEntries(dati.nature.map((n) => [n.key, n.nome]));
  const sfera = vista === "sfere" && typeof scelta === "number" ? dati.sfere.find((s) => s.id === scelta) ?? null : null;
  const dio = vista === "dei" && typeof scelta === "number" ? dati.dei.find((g) => g.id === scelta) ?? null : null;
  const sferaModello = vista === "sfere" && sc.modello != null ? dati.sfere.find((s) => s.id === sc.modello) ?? null : null;
  const dioModello = vista === "dei" && sc.modello != null ? dati.dei.find((g) => g.id === sc.modello) ?? null : null;
  const attive = dati.sfere.filter((s) => !s.archiviata).length, attivi = dati.dei.filter((g) => !g.archiviata).length;
  return (
    <Tabs label="Magia" active={vista} onChange={async (v) => { if (!await lasciare()) return; setVista(v); sc.azzera(); }}
          tabs={[{ key: "sfere", label: "Sfere", count: attive }, { key: "dei", label: "Dei e domini", count: attivi }]}>
      <div className="ab-pagina">
        {vista === "sfere"
          ? <Elenco titolo="Sfere della magia" voci={dati.sfere} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova sfera"
                    vuoto="Non ci sono sfere." altro={(s) => [s.codice, s.elemento, s.campo]}
                    riga={(s) => ({
                      prima: <span className="chip violet ab-chip ct-codice">{s.codice}</span>,
                      sotto: [s.elemento, s.campo].filter(Boolean).join(" · "),
                      chips: s.pura && <span className="chip gold ab-chip" title="Sfera pura: un incantesimo che la usa ha più rischio di backlash (il peso è una regola della campagna)">pura</span>,
                      dettaglio: dettaglioSfera(s, dati.sfere, nomiGiudizi),
                    })} />
          : <Elenco titolo="Dei" voci={dati.dei} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuovo dio"
                    vuoto="Non ci sono dei." altro={(g) => [g.epiteto, g.dominio, g.ambito]}
                    riga={(g) => ({
                      sotto: g.epiteto || g.ambito,
                      chips: <>
                        {originario(g, dati.domini) && <span className="chip muted ab-chip" title="Il suo dominio non deriva da nessuno">originario</span>}
                        <span className={`chip ab-chip ${g.dominio ? "gold" : "muted"}`}>{g.dominio || "senza dominio"}</span>
                      </>,
                      dettaglio: dettaglioDio(g, nature, dati.domini),
                    })} />}
        <div className="ab-lato">
          {vista === "sfere" && (scelta === "nuova" || sfera) && (
            <ModuloSfera key={sfera ? `s${sfera.id}-${sfera.archiviata}` : sc.chiaveNuova} dati={dati} sfera={sfera} modello={sfera ? null : sferaModello}
                         busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          )}
          {vista === "dei" && (scelta === "nuova" || dio) && (
            <ModuloDio key={dio ? `g${dio.id}-${dio.archiviata}` : sc.chiaveNuova} dati={dati} dio={dio} modello={dio ? null : dioModello}
                       busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          )}
          {vista === "sfere" && scelta == null && (
            <Win title="Scheda della sfera">
              <p className="small muted">Scegli una sfera dall'elenco, oppure creane una nuova: diventa subito un tipo di danno e riceve la sua skill di conoscenza (in Mondo → Abilità).</p>
              <p className="hint">La compatibilità è il giudizio di una sfera sulle altre: se due sfere si giudicano in modo diverso vale il più severo.</p>
            </Win>
          )}
          {vista === "dei" && scelta == null && (
            <Win title="Scheda del dio">
              <p className="small muted">Scegli un dio dall'elenco, oppure creane uno nuovo: nasce con il suo dominio, che è il tipo di danno dei suoi miracoli. Da quale dominio deriva si sceglie qui sotto o nella scheda del dio.</p>
            </Win>
          )}
          {vista === "dei" && <Domini dati={dati} busy={busy} fai={fai} errore={scelta == null ? error : null} />}
        </div>
      </div>
    </Tabs>
  );
}

function ModuloSfera({ dati, sfera, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezMagia; sfera: SferaDef | null; busy: boolean; errore: string | null; fai: Fai<SezMagia>; chiudi: () => void; creata: (id: number) => void;
  nuova: () => void; duplica: (id: number) => void;
  /** B: la sfera da cui nasce la copia (il codice è unico: si scrive di nuovo) */
  modello: SferaDef | null;
}) {
  const toast = useToast();
  const src = sfera ?? modello;
  const [m, setM] = useState(() => ({
    codice: sfera?.codice ?? "", nome: sfera?.nome ?? (modello ? nomeCopia(modello.nome, dati.sfere.map((s) => s.nome)) : ""), elemento: src?.elemento ?? "", campo: src?.campo ?? "", pura: src?.pura ?? false,
    compat: (src?.compat_predefinita ?? "N") as Giudizio, giudizi: { ...(src?.giudizi ?? {}) } as Record<string, Giudizio | "">,
    nota: src?.nota_compat ?? "", metaNome: src?.metamagia_nome ?? "", metaTesto: src?.metamagia_testo ?? "", gradi: src?.note_gradi ?? "",
    alias: (sfera?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("sfere", sfera?.id ?? "nuova", m, setM);
  const altre = dati.sfere.filter((s) => s.id !== sfera?.id && (!s.archiviata || m.giudizi[String(s.id)]));
  const nomeG = Object.fromEntries(dati.giudizi.map((g) => [g.key, g.nome]));
  const codice = m.codice.trim();
  const guasto = !sfera && (!codice || /\s/.test(codice)) ? "Dai un codice alla sfera, senza spazi (es. Lux)."
    : sfera && !m.nome.trim() ? "Dai un nome alla sfera."
    : m.metaTesto.trim() && !m.metaNome.trim() ? "Dai un nome alla metamagia, oppure svuota il suo testo." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const giudizi = Object.fromEntries(altre.map((s) => [String(s.id), m.giudizi[String(s.id)] || null]));
    const corpo = {
      ...(m.nome.trim() ? { nome: m.nome.trim() } : {}), elemento: m.elemento.trim(), campo: m.campo.trim() || null, pura: m.pura,
      compat_predefinita: m.compat, giudizi, nota_compat: m.nota.trim() || null, metamagia_nome: m.metaNome.trim() || null,
      metamagia_testo: m.metaTesto.trim() || null, note_gradi: m.gradi.trim() || null, alias: elencoAlias(m.alias),
    };
    const r = await fai(() => (sfera ? catalogoApi.modificaSfera(sfera.id, corpo) : catalogoApi.creaSfera({ ...corpo, codice })));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [sfera ? `«${sfera.codice}» aggiornata.` : `«${codice}» è una sfera: ha il suo tipo di danno e la sua conoscenza.`], { gold: !sfera });
    if (poi) nuova();
    else if (!sfera && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={sfera ? `Scheda · ${sfera.codice}` : "Nuova sfera"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} nota="il codice è unico: scrivine uno" />
        <Campo label="Codice" title={sfera ? "Il codice non cambia: è ciò che le abilità salvate scrivono per indicare la sfera" : "Il nome breve mostrato sui pulsanti della Forgia (es. Ignis): poi non cambia"}>
          <input className="input" value={m.codice} maxLength={40} disabled={!!sfera} required onChange={(e) => set({ codice: e.target.value })} />
        </Campo>
        <Campo label="Nome" title="Vuoto alla creazione = uguale al codice">
          <input className="input" value={m.nome} maxLength={120} placeholder={codice} onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Elemento" title="Il nome comune: «Fuoco» per Ignis">
          <input className="input" value={m.elemento} maxLength={40} onChange={(e) => set({ elemento: e.target.value })} />
        </Campo>
        <label className="ab-check small" title="Un incantesimo che usa una sfera pura ha più rischio di backlash (il peso è una regola della campagna)">
          <input type="checkbox" checked={m.pura} onChange={(e) => set({ pura: e.target.checked })} /> sfera pura
        </label>
        <Campo label="Cosa governa" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.campo} onChange={(e) => set({ campo: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Come questa sfera giudica la combinazione con ciascuna delle altre. Fra due sfere vale il giudizio più severo">Compatibilità</legend>
          <div className="ct-giudizi">
            <label className="ct-giudizio" title="Il giudizio per tutte le sfere che non ne hanno uno loro, comprese quelle create in futuro">
              <span className="small">Con tutte le altre</span>
              <select className="input" value={m.compat} onChange={(e) => set({ compat: e.target.value as Giudizio })}>
                {dati.giudizi.map((g) => <option key={g.key} value={g.key}>{g.nome}</option>)}
              </select>
            </label>
            {altre.map((s) => (
              <label className="ct-giudizio" key={s.id} title={`${s.codice}${s.elemento ? ` (${s.elemento})` : ""}: ${s.codice} giudica questa sfera «${sfera ? nomeG[giudizioDi(s, sfera.id)] : nomeG[s.compat_predefinita]}»`}>
                <span className="small">{s.codice}</span>
                <select className="input" value={m.giudizi[String(s.id)] ?? ""} onChange={(e) => set({ giudizi: { ...m.giudizi, [String(s.id)]: e.target.value as Giudizio | "" } })}>
                  <option value="">come le altre ({nomeG[m.compat]})</option>
                  {dati.giudizi.map((g) => <option key={g.key} value={g.key}>{g.nome}</option>)}
                </select>
              </label>
            ))}
          </div>
        </fieldset>
        <Campo label="Nota sulla compatibilità" largo title="Il testo che la Forgia mostra accanto alla sfera">
          <input className="input" value={m.nota} maxLength={400} onChange={(e) => set({ nota: e.target.value })} />
        </Campo>
        <Campo label="Metamagia della sfera" title="Il nome della metamagia propria della sfera; vuoto = non ne ha">
          <input className="input" value={m.metaNome} maxLength={80} onChange={(e) => set({ metaNome: e.target.value })} />
        </Campo>
        <Campo label="Cosa fa la metamagia">
          <input className="input" value={m.metaTesto} maxLength={400} onChange={(e) => set({ metaTesto: e.target.value })} />
        </Campo>
        <Campo label="Note sui gradi" largo title="Facoltativo: cosa si sa fare ai vari gradi. Nessuna regola lo legge">
          <textarea className="input" rows={2} maxLength={4000} value={m.gradi} onChange={(e) => set({ gradi: e.target.value })} />
        </Campo>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!sfera} archiviata={!!sfera?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={sfera ? () => duplica(sfera.id) : undefined}
                onArchivia={() => sfera && fai(() => catalogoApi.archiviaSfera(sfera.id, !sfera.archiviata))} />
      </form>
    </Scheda>
  );
}

function ModuloDio({ dati, dio, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezMagia; dio: DioDef | null; busy: boolean; errore: string | null; fai: Fai<SezMagia>; chiudi: () => void; creata: (id: number) => void;
  nuova: () => void; duplica: (id: number) => void;
  /** B: il dio da cui nasce la copia (il dominio è del dio: se ne scrive uno nuovo) */
  modello: DioDef | null;
}) {
  const toast = useToast();
  const src = dio ?? modello;
  const [m, setM] = useState(() => ({
    nome: dio?.nome ?? (modello ? nomeCopia(modello.nome, dati.dei.map((g) => g.nome)) : ""), dominio: dio?.dominio ?? "", genitore: genitoreDi(dati, src),
    epiteto: src?.epiteto ?? "", tono: src?.tono ?? "", ambito: src?.ambito ?? "",
    voti: (src?.voti ?? []).join("\n"), affini: src?.affini ?? [], alias: (dio?.alias ?? []).join(", "),
    mods: [] as BozzaModificatore[], bonusNome: "", bonusVinc: false,
    stat: (src?.statistiche ?? []).map(bozzaStatDa), gruppi: perGruppo((src?.concessioni ?? []).map(bozzaConcDa).map((b) => (dio ? b : senzaId(b))), dati.concedibili),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("dei", dio?.id ?? "nuova", m, setM);
  const conc = [...m.gruppi.passive, ...m.gruppi.attive, ...m.gruppi.altro];
  const suo = dio ? dati.domini.find((d) => d.id === dio.dominio_id) ?? null : null;
  const guasto = !m.nome.trim() ? "Dai un nome al dio."
    : !m.dominio.trim() ? "Dai un nome al suo dominio: senza dominio il dio non si salva."
    : erroreBozze(m.mods) || erroreStatistiche(m.stat, dati.statistiche_catalogo) || erroreConcessioni(conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const genitore = m.genitore === NESSUNO ? null : Number(m.genitore);
    const corpo = {
      nome: m.nome.trim(), epiteto: m.epiteto.trim(), tono: m.tono.trim(), ambito: m.ambito.trim() || null,
      voti: m.voti.split("\n").map((v) => v.trim()).filter(Boolean), affini: m.affini, alias: elencoAlias(m.alias),
      statistiche: righeStatDa(m.stat), concessioni: righeConcDa(conc), bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc),
    };
    const dominioCambiato = suo && (m.dominio.trim() !== suo.nome || genitore !== suo.genitore_id);
    const r = await fai(async () => {
      if (!dio) return catalogoApi.creaDio({ ...corpo, dominio: m.dominio.trim(), dominio_genitore_id: genitore });
      if (suo && dominioCambiato) {
        await catalogoApi.modificaDominio(suo.id, { ...(m.dominio.trim() !== suo.nome ? { nome: m.dominio.trim() } : {}), genitore_id: genitore });
      }
      return catalogoApi.modificaDio(dio.id, corpo);
    });
    if (!r) return;
    const salvato = r.dei.find((x) => x.id === (dio?.id ?? r.id));
    if (salvato) set({ stat: salvato.statistiche.map(bozzaStatDa), gruppi: perGruppo(salvato.concessioni.map(bozzaConcDa), r.concedibili), mods: [], bonusNome: "", bonusVinc: false });
    bozza.salvato();
    toast("CATALOGO", [dio ? `«${corpo.nome}» aggiornato: vale subito per chi gli è devoto.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])], { gold: !dio });
    if (poi) nuova();
    else if (!dio && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={dio ? `Scheda · ${dio.nome}` : "Nuovo dio"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} nota="il dominio è del dio: scrivine uno nuovo" />
        <Campo label="Nome" title="Se lo cambi, il nome di prima resta fra gli altri nomi: i miracoli già salvati lo ritrovano">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Il suo dominio" title="Obbligatorio: il tipo di danno dei miracoli che concede. Ogni dio ha il suo: si rinomina, non si toglie. Se lo rinomini, il nome di prima resta fra gli altri nomi">
          <input className="input" value={m.dominio} maxLength={120} required placeholder={dio ? "" : "es. Alba"}
                 onChange={(e) => set({ dominio: e.target.value })} />
        </Campo>
        <Campo label="Deriva da" title="Il danno del suo dominio è anche danno di questo: una resistenza a quello lo riduce">
          <select className="input" value={m.genitore} onChange={(e) => set({ genitore: e.target.value })}>
            <option value={NESSUNO}>nessuno</option>
            {dati.domini.filter((d) => d.id !== suo?.id && (!d.archiviata || String(d.id) === m.genitore))
              .map((d) => <option key={d.id} value={String(d.id)}>{d.nome}{d.dio ? ` (${d.dio})` : ""}</option>)}
          </select>
        </Campo>
        <Campo label="Epiteto" largo>
          <input className="input" value={m.epiteto} maxLength={120} placeholder="es. Il Padre Luminoso" onChange={(e) => set({ epiteto: e.target.value })} />
        </Campo>
        <Campo label="Su cosa regna" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.ambito} onChange={(e) => set({ ambito: e.target.value })} />
        </Campo>
        <Campo label="Tono" largo title="Come parla e come giudica">
          <input className="input" value={m.tono} maxLength={400} onChange={(e) => set({ tono: e.target.value })} />
        </Campo>
        <Scelte legenda="Nature di miracolo affini" title="Le nature di miracolo del suo dominio" scelte={m.affini} onChange={(affini) => set({ affini })}
                opzioni={dati.nature.map((n) => ({ key: n.key, label: n.nome, title: n.testo }))} />
        <Campo label="Voti" largo title="Uno per riga">
          <textarea className="input" rows={3} maxLength={3000} value={m.voti} placeholder="uno per riga" onChange={(e) => set({ voti: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo" title="Bonus fissi alle statistiche di chi gli è devoto, senza condizioni: la statistica dal catalogo, il valore, vincolata o no. Tutto ciò che ha una condizione o cambia altro è un'abilità che il dio concede">
          <legend className="label">Statistiche che dà</legend>
          <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={dati.statistiche_catalogo} fonte="la devozione al dio" disabled={busy} />
        </fieldset>
        <ConcessioniPerTipo gruppi={m.gruppi} onChange={(gruppi) => set({ gruppi })} cat={dati.concedibili} fonte="la devozione al dio" disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi gli è devoto. Salvando nasce un'abilità passiva che porta il bonus, e il dio la concede. Un bonus fisso a una statistica si scrive in «Statistiche che dà»">
          <legend className="label">Aggiungi un'abilità passiva che cambia i numeri</legend>
          <BonusEditor id="dio-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={dio?.concessioni ?? []}
                       fonte="la devozione al dio" disabled={busy} />
          <p className="xs muted">{AIUTO_BONUS}</p>
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {dio && (
          <p className="hint ab-largo" title={dio.devoti.map((p) => p.nome).join(", ")}>
            {dio.devoti.length ? `Gli è devoto: ${dio.devoti.map((p) => `${p.nome}${segnoPossessore(p.tipo)}`).join(", ")}.` : "Non gli è devoto nessuno."} La devozione si assegna dalla scheda del personaggio o dall'archivio dei PNG.
          </p>
        )}
        <Azioni esiste={!!dio} archiviata={!!dio?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={dio ? () => duplica(dio.id) : undefined}
                onArchivia={() => dio && archiviaConProposta(dati, fai, "dio", dio.id, !dio.archiviata)} />
      </form>
    </Scheda>
  );
}

const NESSUNO = "";

/** Il valore del campo «Deriva da» di un dio: il genitore del suo dominio; per un dio nuovo, il dominio di partenza
 *  che il server indica (D157), che il Master cambia. */
function genitoreDi(dati: SezMagia, dio: DioDef | null): string {
  const g = dio ? dati.domini.find((d) => d.id === dio.dominio_id)?.genitore_id : dati.dominio_di_partenza;
  return g == null ? NESSUNO : String(g);
}

/** D156: archivia (o ripristina) il dio o il dominio, poi propone di fare lo stesso con l'altro; decide il Master. */
async function archiviaConProposta(dati: SezMagia, fai: Fai<SezMagia>, cosa: "dio" | "dominio", id: number, archivia: boolean) {
  const proposta = propostaArchivio(cosa, id, archivia, dati.dei, dati.domini);
  const anche = !!proposta && await conferma(proposta.testo);
  const r = await fai(() => (cosa === "dio" ? catalogoApi.archiviaDio(id, archivia) : catalogoApi.archiviaDominio(id, archivia)));
  if (r && anche && proposta) {
    await fai(() => (cosa === "dio" ? catalogoApi.archiviaDominio(proposta.id, archivia) : catalogoApi.archiviaDio(proposta.id, archivia)));
  }
}

function Domini({ dati, busy, fai, errore }: { dati: SezMagia; busy: boolean; fai: Fai<SezMagia>; errore: string | null }) {
  // D340: un dominio senza dio (il Maleficium): nasce qui, radice; i domini degli dei nascono con il loro dio
  const [nuovo, setNuovo] = useState("");
  const crea = () => fai(() => catalogoApi.creaDominio({ nome: nuovo.trim() })).then((r) => { if (r) setNuovo(""); });
  return (
    <Win title="Domini divini" right={<span className="small muted">{dati.domini.filter((d) => !d.archiviata).length} in uso</span>}>
      <p className="hint">Il contraltare divino della sfera: ogni dio ha il suo dominio, il tipo di danno dei suoi miracoli, e nasce con lui. Un dominio può derivare da un altro: il danno del Sole è anche Luce, e una resistenza alla Luce lo riduce. Rinominandolo, il nome di prima resta fra gli altri nomi.</p>
      <ul className="ab-cat scroll-y" style={altezza("min(40vh, 320px)")}>
        {dati.domini.map((d) => <DominioRiga key={d.id} d={d} dati={dati} busy={busy} fai={fai} />)}
      </ul>
      <div className="row" title="Un dominio che nessun dio ha, come il Maleficium: è un tipo di danno magico come gli altri domini">
        <input className="input" value={nuovo} maxLength={120} aria-label="Nome del nuovo dominio senza dio" placeholder="Nuovo dominio senza dio"
               disabled={busy} onChange={(e) => setNuovo(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && nuovo.trim()) crea(); }} />
        <button type="button" className="btn ghost" disabled={busy || !nuovo.trim()} onClick={crea}>+ Dominio</button>
      </div>
      <InlineError message={errore} />
    </Win>
  );
}

function DominioRiga({ d, dati, busy, fai }: { d: DominioDef; dati: SezMagia; busy: boolean; fai: Fai<SezMagia> }) {
  const domini = dati.domini;
  const toast = useToast();
  const [nome, setNome] = useState(d.nome);
  const [alias, setAlias] = useState(d.alias.join(", "));
  useEffect(() => { setNome(d.nome); setAlias(d.alias.join(", ")); }, [d.nome, d.alias.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps
  function rinomina() {
    const v = nome.trim();
    if (!v || v === d.nome) { setNome(d.nome); return; }
    fai(() => catalogoApi.modificaDominio(d.id, { nome: v })).then((r) => { if (!r) setNome(d.nome); else toast("CATALOGO", [`Dominio «${d.nome}» → «${v}».`]); });
  }
  function salvaAlias() {
    const nuovi = elencoAlias(alias);
    if (nuovi.join("|") === d.alias.join("|")) { setAlias(d.alias.join(", ")); return; }
    fai(() => catalogoApi.modificaDominio(d.id, { alias: nuovi })).then((r) => { if (!r) setAlias(d.alias.join(", ")); else toast("CATALOGO", [`«${d.nome}»: altri nomi salvati.`]); });
  }
  return (
    <li className={`ab-cat-r ct-dominio${d.archiviata ? " archiviata" : ""}`} title={d.descrizione || undefined}>
      <input className="input ab-cat-nome" value={nome} maxLength={120} aria-label={`Nome del dominio ${d.nome}`} disabled={busy}
             title="Clicca per rinominare" onChange={(e) => setNome(e.target.value)} onBlur={rinomina} onKeyDown={invio} />
      <input className="input ab-cat-alias small" value={alias} placeholder="altri nomi" aria-label={`Altri nomi di ${d.nome}`} disabled={busy}
             title="Altri nomi, separati da una virgola" onChange={(e) => setAlias(e.target.value)} onBlur={salvaAlias} onKeyDown={invio} />
      <select className="input ab-cat-alias small" value={d.genitore_id ?? ""} aria-label={`Da quale dominio deriva ${d.nome}`} disabled={busy}
              title="Da quale dominio deriva: il suo danno è anche danno di quello"
              onChange={(e) => fai(() => catalogoApi.modificaDominio(d.id, { genitore_id: e.target.value ? Number(e.target.value) : null }))}>
        <option value="">non deriva</option>
        {domini.filter((x) => x.id !== d.id && (!x.archiviata || x.id === d.genitore_id)).map((x) => <option key={x.id} value={x.id}>da {x.nome}</option>)}
      </select>
      <span className={`chip ab-chip ${d.dio ? "gold" : "muted"}`}
            title={d.dio ? `Il dominio di ${d.dio}` : d.risponde_a ? `Senza un dio suo: risponde a ${d.risponde_a.nome}, il dio del dominio padre (D475)` : "Senza dio"}>
        {d.dio || (d.risponde_a ? `→ ${d.risponde_a.nome}` : "—")}
      </span>
      <BottoneArchivio nome={d.nome} archiviata={d.archiviata} busy={busy} onClick={() => archiviaConProposta(dati, fai, "dominio", d.id, !d.archiviata)} />
    </li>
  );
}
