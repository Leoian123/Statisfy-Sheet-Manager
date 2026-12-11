/* Catalogo → Razze (solo Master, passo 11). Una razza è una voce del catalogo: nome, descrizione, altri nomi («Umano»,
   «Umana», «Umani» sono una razza sola), ciò che cambia ai numeri (effetti permanenti) e ciò che concede
   (abilità e status del catalogo, per id). Una modifica vale subito per chi è di quella razza. La razza di un
   personaggio si sceglie dalla sua scheda, quella di un PNG dall'archivio dei PNG. */
import { useState } from "react";
import { razzeApi, type RazzaDef, type SezRazze } from "../../api/classi";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, NotaCopia, Scheda, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniPerTipo, StatisticheFonte } from "../../components/StatisticheFonte";
import { BonusEditor } from "../../components/BonusEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { dettaglioRazza } from "../../lib/classi";
import { erroreBozze, righeDa, type BozzaModificatore } from "../../lib/modificatori";
import { AIUTO_BONUS, bozzaStatDa, erroreStatistiche, perGruppo, righeStatDa, testiStatistiche } from "../../lib/statisticheFonte";
import { bonusDa, bonusDi, bonusTesti, bozzaConcDa, senzaId, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Razze";

export function Razze() {
  const { dati, errore, busy, error, setError, fai } = useSezione(razzeApi.catalogo);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.razze.find((r) => r.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.razze.find((x) => x.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.razze} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova razza"
              vuoto="Il catalogo delle razze è vuoto: crea la prima."
              altro={(r) => [r.descrizione, ...r.possessori.map((p) => p.nome)]}
              riga={(r) => ({
                sotto: [r.alias.length ? `anche ${r.alias.join(", ")}` : "", r.possessori.length ? `${r.possessori.length} fra PG e PNG` : "nessuno"].filter(Boolean).join(" · "),
                chips: <>
                  {r.di_partenza && <span className="chip good ab-chip" title="Ogni personaggio nasce di questa razza">di partenza</span>}
                  {r.abbozzo && <span className="chip gold ab-chip" title="Nata da un nome scritto al volo: da completare">abbozzo</span>}
                  {r.statistiche.length > 0 && (
                    <span className="chip violet ab-chip" title={`Statistiche che dà: ${testiStatistiche(r.statistiche).join(" · ")}`}>{testiStatistiche(r.statistiche)[0]}{r.statistiche.length > 1 ? " …" : ""}</span>
                  )}
                  {bonusDi(r.concessioni).length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi è di questa razza: ${bonusTesti(r.concessioni).join(" · ")}`}>±{bonusDi(r.concessioni).length}</span>
                  )}
                  {r.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${r.concessioni.map((c) => c.testo).join(" · ")}`}>+{r.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioRazza(r),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `r${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dati={dati} razza={aperta} modello={aperta ? null : modello} busy={busy} errore={error}
                    fai={fai} chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda della razza">
              <p className="small muted">Scegli una razza dall'elenco, oppure creane una nuova. La razza di un personaggio si sceglie dalla sua scheda (sezione «Classi e razza»), quella di un PNG dall'archivio dei PNG: lì puoi anche crearla scrivendone il nome.</p>
              <p className="hint">Gli altri nomi servono a ritrovarla: chi scrive «Umana» trova «Umano».</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, razza, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezRazze; razza: RazzaDef | null; busy: boolean; errore: string | null; fai: Fai<SezRazze>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la voce da cui nasce la copia (modulo nuovo) */
  modello: RazzaDef | null;
}) {
  const toast = useToast();
  const src = razza ?? modello;
  const [m, setM] = useState(() => ({
    partenza: razza?.di_partenza ?? false,
    nome: razza?.nome ?? (modello ? nomeCopia(modello.nome, dati.razze.map((x) => x.nome)) : ""), descrizione: src?.descrizione ?? "", alias: (razza?.alias ?? []).join(", "),
    mods: [] as BozzaModificatore[], bonusNome: "", bonusVinc: false, stat: (src?.statistiche ?? []).map(bozzaStatDa), gruppi: perGruppo((src?.concessioni ?? []).map(bozzaConcDa).map((b) => (razza ? b : senzaId(b))), dati.concedibili),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("razze", razza?.id ?? "nuova", m, setM);
  const conc = [...m.gruppi.passive, ...m.gruppi.attive, ...m.gruppi.altro];
  const guasto = !m.nome.trim() ? "Dai un nome alla razza." : erroreBozze(m.mods) || erroreStatistiche(m.stat, dati.statistiche_catalogo) || erroreConcessioni(conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      ...(m.partenza !== (razza?.di_partenza ?? false) ? { di_partenza: m.partenza } : {}),
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, alias: elencoAlias(m.alias),
      bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc), statistiche: righeStatDa(m.stat), concessioni: righeConcDa(conc),
    };
    const r = await fai(() => (razza ? razzeApi.modifica(razza.id, corpo) : razzeApi.crea(corpo)));
    if (!r) return;
    const salvato = r.razze.find((x) => x.id === (razza?.id ?? r.id));
    if (salvato) set({ stat: salvato.statistiche.map(bozzaStatDa), gruppi: perGruppo(salvato.concessioni.map(bozzaConcDa), r.concedibili), mods: [], bonusNome: "", bonusVinc: false });
    bozza.salvato();
    toast("CATALOGO", [razza ? `«${corpo.nome}» aggiornata: vale subito per chi è di questa razza.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !razza });
    if (poi) nuova();
    else if (!razza && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={razza ? `Scheda · ${razza.nome}` : "Nuova razza"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" largo title="Se lo cambi, chi è di questa razza la segue: la razza è indicata per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <label className="ab-largo small" title="Ogni personaggio nuovo nasce di questa razza. Ce n'è una sola: segnandola qui, quella di prima non lo è più. Chi ha già una razza la conserva">
          <input type="checkbox" checked={m.partenza} disabled={busy || !!razza?.archiviata} onChange={(e) => set({ partenza: e.target.checked })} /> Razza di partenza: ogni personaggio nasce così
        </label>
        <fieldset className="ab-largo ab-gruppo" title="Bonus fissi alle statistiche, senza condizioni: la statistica dal catalogo, il valore, vincolata o no. Tutto ciò che ha una condizione o cambia altro è un'abilità passiva concessa">
          <legend className="label">Statistiche che dà</legend>
          <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={dati.statistiche_catalogo} fonte="la razza" disabled={busy} />
        </fieldset>
        <ConcessioniPerTipo gruppi={m.gruppi} onChange={(gruppi) => set({ gruppi })} cat={dati.concedibili} fonte="la razza" disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi è di questa razza (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e la razza la concede. Un bonus fisso a una statistica si scrive in «Statistiche che dà»">
          <legend className="label">Aggiungi un'abilità passiva che cambia i numeri</legend>
          <BonusEditor id="rz-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={razza?.concessioni ?? []}
                       fonte="la razza" disabled={busy} />
          <p className="xs muted">{AIUTO_BONUS}</p>
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {razza && (
          <p className="hint ab-largo" title={razza.possessori.map((p) => p.nome).join(", ")}>
            {razza.possessori.length ? `Sono di questa razza: ${razza.possessori.map((p) => p.nome).join(", ")}.` : "Nessuno è di questa razza."}
          </p>
        )}
        <Azioni esiste={!!razza} archiviata={!!razza?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={razza ? () => duplica(razza.id) : undefined}
                onArchivia={() => razza && fai(() => razzeApi.archivia(razza.id, !razza.archiviata))} />
      </form>
    </Scheda>
  );
}
