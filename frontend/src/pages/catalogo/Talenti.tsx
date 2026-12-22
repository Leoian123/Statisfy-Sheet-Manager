/* Catalogo → Talenti (solo Master, passo 10). Un talento è una voce del catalogo: descrizione (i suoi effetti, D18) e
   rarità (scala chiusa). Di suo è un testo. Se il Master lo vuole, cambia anche i numeri (effetti permanenti)
   e concede abilità e status del catalogo, per id, con lo stesso meccanismo dei titoli. Una modifica vale subito per
   chi lo possiede. Dare o togliere un talento a un personaggio si fa dalla sua scheda. Il catalogo nasce vuoto. */
import { useState } from "react";
import { talentiApi, type SezTalenti, type TalentoDef } from "../../api/talenti";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, NotaCopia, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniPerTipo, StatisticheFonte } from "../../components/StatisticheFonte";
import { BonusEditor } from "../../components/BonusEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { erroreBozze, righeDa, type BozzaModificatore } from "../../lib/modificatori";
import { AIUTO_BONUS, bozzaStatDa, erroreStatistiche, perGruppo, righeStatDa, testiStatistiche } from "../../lib/statisticheFonte";
import { dettaglioTalento, possessoriTesto } from "../../lib/talenti";
import { bonusDa, bonusDi, bonusTesti, bozzaConcDa, senzaId, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Talenti";

export function Talenti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(talentiApi.catalogo);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.talenti.find((t) => t.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.talenti.find((t) => t.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.talenti} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} chipAbbozzo nuova="Nuovo talento"
              vuoto="Il catalogo dei talenti è vuoto: creali uno per uno. I talenti scritti sulle schede prima del catalogo non si convertono."
              altro={(t) => [t.descrizione, t.rarita_nome, ...t.possessori.map((p) => p.nome)]}
              riga={(t) => ({
                sotto: [t.rarita_nome || "rarità da definire", t.possessori.length ? possessoriTesto(t) : "nessuno lo ha"].join(" · "),
                chips: <>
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
                dettaglio: dettaglioTalento(t),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `t${aperto.id}-${aperto.archiviata}` : sc.chiaveNuova} dati={dati} talento={aperto} modello={aperto ? null : modello}
                    busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda del talento">
              <p className="small muted">Scegli un talento dall'elenco, oppure creane uno nuovo. Lo dai a un personaggio dalla sua scheda, nella sezione «Talenti».</p>
              <p className="hint">Un talento è la sua descrizione: di suo non fa nulla in automatico. Se compili le statistiche che dà o ciò che concede, ogni riga vale come dice la sua casella «vincolata».</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, talento, modello, busy, errore, fai, chiudi, creato, nuova, duplica }: {
  dati: SezTalenti; talento: TalentoDef | null; busy: boolean; errore: string | null; fai: Fai<SezTalenti>;
  chiudi: () => void; creato: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la voce da cui nasce la copia (modulo nuovo) */
  modello: TalentoDef | null;
}) {
  const toast = useToast();
  const src = talento ?? modello;
  const [m, setM] = useState(() => ({
    nome: talento?.nome ?? (modello ? nomeCopia(modello.nome, dati.talenti.map((x) => x.nome)) : ""), descrizione: src?.descrizione ?? "", rarita: src?.rarita ?? "",
    alias: (talento?.alias ?? []).join(", "), mods: [] as BozzaModificatore[], bonusNome: "", bonusVinc: true,  // D548: vincolato, così un cambio vale per chi lo ha già
    stat: (src?.statistiche ?? []).map(bozzaStatDa), gruppi: perGruppo((src?.concessioni ?? []).map(bozzaConcDa).map((b) => (talento ? b : senzaId(b))), dati.concedibili),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("talenti", talento?.id ?? "nuova", m, setM);
  const conc = [...m.gruppi.passive, ...m.gruppi.attive, ...m.gruppi.altro];
  const guasto = !m.nome.trim() ? "Dai un nome al talento."
    : erroreBozze(m.mods) || erroreStatistiche(m.stat, dati.statistiche_catalogo) || erroreConcessioni(conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, rarita: m.rarita || null,
      alias: elencoAlias(m.alias), bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc), statistiche: righeStatDa(m.stat), concessioni: righeConcDa(conc),
    };
    const r = await fai(() => (talento ? talentiApi.modifica(talento.id, corpo) : talentiApi.crea(corpo)));
    if (!r) return;
    const salvato = r.talenti.find((x) => x.id === (talento?.id ?? r.id));
    if (salvato) set({ stat: salvato.statistiche.map(bozzaStatDa), gruppi: perGruppo(salvato.concessioni.map(bozzaConcDa), r.concedibili), mods: [], bonusNome: "", bonusVinc: true });
    bozza.salvato();
    toast("CATALOGO", [talento ? `«${corpo.nome}» aggiornato: vale subito per chi lo possiede.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !talento });
    if (poi) nuova();
    else if (!talento && r.id != null) creato(r.id);
  }

  return (
    <Scheda titolo={talento ? `Scheda · ${talento.nome}` : "Nuovo talento"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" largo title="Se lo cambi, chi lo possiede lo segue: il talento è indicato per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Rarità" title="La rarità della definizione. Vuota = non ancora definita. Chi lo possiede lo possiede a una rarità sua, che parte da questa">
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— non definita —</option>
            {dati.rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Effetto (descrizione)" largo title="Che cosa fa il talento, a parole: è ciò che si legge sulla scheda">
          <textarea className="input" rows={4} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo" title="Bonus fissi alle statistiche, senza condizioni: la statistica dal catalogo, il valore, vincolata o no. Tutto ciò che ha una condizione o cambia altro è un'abilità passiva concessa">
          <legend className="label">Statistiche che dà</legend>
          <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={dati.statistiche_catalogo} fonte="il talento" disabled={busy} />
        </fieldset>
        <ConcessioniPerTipo gruppi={m.gruppi} onChange={(gruppi) => set({ gruppi })} cat={dati.concedibili} fonte="il talento" disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi lo possiede (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e il talento la concede. Un bonus fisso a una statistica si scrive in «Statistiche che dà»">
          <legend className="label">Effetto sui numeri</legend>
          <BonusEditor id="tl-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={talento?.concessioni ?? []}
                       fonte="il talento" disabled={busy} />
          <p className="xs muted">{AIUTO_BONUS}</p>
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {talento && (
          <p className="hint ab-largo" title={possessoriTesto(talento)}>
            {talento.possessori.length ? `Lo possiede: ${possessoriTesto(talento)}.` : "Non lo possiede nessuno."} Si dà e si toglie dalla scheda del personaggio.
          </p>
        )}
        <Azioni esiste={!!talento} archiviata={!!talento?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={talento ? () => duplica(talento.id) : undefined}
                onArchivia={() => talento && fai(() => talentiApi.archivia(talento.id, !talento.archiviata))} />
      </form>
    </Scheda>
  );
}
