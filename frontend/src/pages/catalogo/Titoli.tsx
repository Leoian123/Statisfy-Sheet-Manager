/* Catalogo → Titoli (solo Master, passo 9). Un titolo è una voce del catalogo: rarità (scala chiusa), unico (un solo
   possessore), le statistiche che dà (D113: bonus fissi, per id) e ciò che concede (abilità e status del catalogo,
   per id): vincolato, finché lo si possiede, oppure no, consegnato una volta (D80). Una modifica vale
   subito per chi lo possiede. Dare o togliere un titolo a un personaggio si fa dalla sua scheda. */
import { useState } from "react";
import { titoliApi, type SezTitoli, type TitoloDef } from "../../api/titoli";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, NotaCopia, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniPerTipo, StatisticheFonte } from "../../components/StatisticheFonte";
import { BonusEditor } from "../../components/BonusEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { erroreBozze, righeDa, type BozzaModificatore } from "../../lib/modificatori";
import { AIUTO_BONUS, bozzaStatDa, erroreStatistiche, perGruppo, righeStatDa, testiStatistiche } from "../../lib/statisticheFonte";
import { bonusDa, bonusDi, bonusTesti, bozzaConcDa, senzaId, dettaglioTitolo, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Titoli";

export function Titoli() {
  const { dati, errore, busy, error, setError, fai } = useSezione(titoliApi.catalogo);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.titoli.find((t) => t.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.titoli.find((t) => t.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.titoli} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} chipAbbozzo nuova="Nuovo titolo"
              vuoto="Il catalogo dei titoli è vuoto: crea il primo, oppure salvane uno dalla Forgia."
              altro={(t) => [t.descrizione, t.rarita_nome, ...t.possessori.map((p) => p.nome)]}
              riga={(t) => ({
                sotto: [t.rarita_nome || "rarità da definire", t.possessori.length ? t.possessori.map((p) => p.nome).join(", ") : "nessuno lo ha"].join(" · "),
                chips: <>
                  {t.unico && <span className="chip gold ab-chip" title="Titolo unico: un solo possessore">unico</span>}
                  {t.statistiche.length > 0 && (
                    <span className="chip violet ab-chip" title={`Statistiche che dà: ${testiStatistiche(t.statistiche).join(" · ")}`}>{testiStatistiche(t.statistiche)[0]}{t.statistiche.length > 1 ? " …" : ""}</span>
                  )}
                  {bonusDi(t.concessioni).length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi lo possiede: ${bonusTesti(t.concessioni).join(" · ")}`}>±{bonusDi(t.concessioni).length}</span>
                  )}
                  {t.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}`}>+{t.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioTitolo(t),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `t${aperto.id}-${aperto.archiviata}` : sc.chiaveNuova} dati={dati} titolo={aperto} modello={aperto ? null : modello}
                    busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda del titolo">
              <p className="small muted">Scegli un titolo dall'elenco, oppure creane uno nuovo. Lo dai a un personaggio dalla sua scheda, nella sezione «Titoli».</p>
              <p className="hint">Ciò che un titolo concede in modo vincolato vale finché il personaggio lo possiede: chi lo perde lo perde. Il resto gli viene consegnato una volta, e resta suo. Un bonus fisso a una statistica è una riga delle «Statistiche che dà»; tutto il resto è un'abilità che il titolo concede.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, titolo, modello, busy, errore, fai, chiudi, creato, nuova, duplica }: {
  dati: SezTitoli; titolo: TitoloDef | null; busy: boolean; errore: string | null; fai: Fai<SezTitoli>;
  chiudi: () => void; creato: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la voce da cui nasce la copia (modulo nuovo) */
  modello: TitoloDef | null;
}) {
  const toast = useToast();
  const src = titolo ?? modello;
  const [m, setM] = useState(() => ({
    nome: titolo?.nome ?? (modello ? nomeCopia(modello.nome, dati.titoli.map((x) => x.nome)) : ""), descrizione: src?.descrizione ?? "", rarita: src?.rarita ?? "", unico: src?.unico ?? false,
    // gli altri nomi sono unici nel catalogo: la copia non li prende
    alias: (titolo?.alias ?? []).join(", "), mods: [] as BozzaModificatore[], bonusNome: "", bonusVinc: false,
    stat: (src?.statistiche ?? []).map(bozzaStatDa), gruppi: perGruppo((src?.concessioni ?? []).map(bozzaConcDa).map((b) => (titolo ? b : senzaId(b))), dati.concedibili),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("titoli", titolo?.id ?? "nuova", m, setM);
  const conc = [...m.gruppi.passive, ...m.gruppi.attive, ...m.gruppi.altro];
  const guasto = !m.nome.trim() ? "Dai un nome al titolo."
    : m.unico && (titolo?.possessori.length ?? 0) > 1 ? "Lo possiedono in più di uno: toglilo prima a chi non deve averlo."
    : erroreBozze(m.mods) || erroreStatistiche(m.stat, dati.statistiche_catalogo) || erroreConcessioni(conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, rarita: m.rarita || null, unico: m.unico,
      alias: elencoAlias(m.alias), bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc), statistiche: righeStatDa(m.stat), concessioni: righeConcDa(conc),
    };
    const r = await fai(() => (titolo ? titoliApi.modifica(titolo.id, corpo) : titoliApi.crea(corpo)));
    if (!r) return;
    const salvato = r.titoli.find((x) => x.id === (titolo?.id ?? r.id));
    if (salvato) set({ stat: salvato.statistiche.map(bozzaStatDa), gruppi: perGruppo(salvato.concessioni.map(bozzaConcDa), r.concedibili), mods: [], bonusNome: "", bonusVinc: false });
    bozza.salvato();
    toast("CATALOGO", [titolo ? `«${corpo.nome}» aggiornato: vale subito per chi lo possiede.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !titolo });
    if (poi) nuova();
    else if (!titolo && r.id != null) creato(r.id);
  }

  return (
    <Scheda titolo={titolo ? `Scheda · ${titolo.nome}` : "Nuovo titolo"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" largo title="Se lo cambi, chi lo possiede lo segue: il titolo è indicato per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Rarità" title="Vuota = non ancora definita">
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— non definita —</option>
            {dati.rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
          </select>
        </Campo>
        <label className="ab-check small" title="Un titolo unico ha un solo possessore: il programma rifiuta di darlo a un secondo personaggio">
          <input type="checkbox" checked={m.unico} onChange={(e) => set({ unico: e.target.checked })} /> unico
        </label>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo" title="Bonus fissi alle statistiche, senza condizioni: la statistica dal catalogo, il valore, vincolata o no. Tutto ciò che ha una condizione o cambia altro è un'abilità passiva concessa">
          <legend className="label">Statistiche che dà</legend>
          <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={dati.statistiche_catalogo} fonte="il titolo" disabled={busy} />
        </fieldset>
        <ConcessioniPerTipo gruppi={m.gruppi} onChange={(gruppi) => set({ gruppi })} cat={dati.concedibili} fonte="il titolo" disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi lo possiede (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e il titolo la concede. Un bonus fisso a una statistica si scrive in «Statistiche che dà»">
          <legend className="label">Aggiungi un'abilità passiva che cambia i numeri</legend>
          <BonusEditor id="tt-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={titolo?.concessioni ?? []}
                       fonte="il titolo" disabled={busy} />
          <p className="xs muted">{AIUTO_BONUS}</p>
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {titolo && (
          <p className="hint ab-largo" title={titolo.possessori.map((p) => p.nome).join(", ")}>
            {titolo.possessori.length ? `Lo possiede: ${titolo.possessori.map((p) => p.nome).join(", ")}.` : "Non lo possiede nessuno."} Si dà e si toglie dalla scheda del personaggio.
          </p>
        )}
        <Azioni esiste={!!titolo} archiviata={!!titolo?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={titolo ? () => duplica(titolo.id) : undefined}
                onArchivia={() => titolo && fai(() => titoliApi.archivia(titolo.id, !titolo.archiviata))} />
      </form>
    </Scheda>
  );
}
