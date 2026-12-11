/* Catalogo → Classi (solo Master, passo 11). Una classe è una voce del catalogo: la classe madre (albero: una
   specializzazione eredita le concessioni vincolate della madre), la rarità (scala chiusa), «si sceglie alla
   creazione» e ciò che concede (abilità e status del catalogo, per id). Una classe non ha flag né modificatori suoi
   (D82, D83): dà le sue statistiche (D113) e concede abilità, «Incantatore» compreso. Una modifica vale subito per chi la possiede. Dare o togliere una classe a un personaggio si fa dalla sua scheda. */
import { segnoPossessore } from "../../lib/portatori";
import { useState } from "react";
import { classiApi, type ClasseDef, type SezClassi } from "../../api/classi";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, NotaCopia, Scheda, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniPerTipo, StatisticheFonte } from "../../components/StatisticheFonte";
import { BonusEditor } from "../../components/BonusEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { IconaClasse, ICONE_DISEGNATE } from "../../components/IconaClasse";
import { elencoAlias } from "../../lib/catalogo";
import { CREAZIONE, dettaglioClasse, ereditatiTesto, possibiliMadri } from "../../lib/classi";
import { erroreBozze, righeDa, type BozzaModificatore } from "../../lib/modificatori";
import { AIUTO_BONUS, bozzaStatDa, erroreStatistiche, perGruppo, righeStatDa, testiStatistiche } from "../../lib/statisticheFonte";
import { bonusDa, bonusDi, bonusTesti, bozzaConcDa, senzaId, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Classi";

export function Classi() {
  const { dati, errore, busy, error, setError, fai } = useSezione(classiApi.catalogo);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.classi.find((k) => k.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.classi.find((x) => x.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.classi} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova classe"
              vuoto="Il catalogo delle classi è vuoto: crea la prima."
              altro={(k) => [k.descrizione, k.madre, k.rarita_nome, ...k.possessori.map((p) => p.nome)]}
              riga={(k) => ({
                sotto: [k.madre ? `specializzazione di ${k.madre}` : "", k.rarita_nome || "rarità da definire",
                        k.possessori.length ? k.possessori.map((p) => p.nome).join(", ") : "nessuno la ha"].filter(Boolean).join(" · "),
                chips: <>
                  {k.abbozzo && <span className="chip gold ab-chip" title="Nata da un nome scritto al volo: da completare">abbozzo</span>}
                  {k.scelta_creazione && <span className="chip muted ab-chip" title={CREAZIONE}>creazione</span>}
                  {k.statistiche.length > 0 && (
                    <span className="chip violet ab-chip" title={`Statistiche che dà: ${testiStatistiche(k.statistiche).join(" · ")}`}>{testiStatistiche(k.statistiche)[0]}{k.statistiche.length > 1 ? " …" : ""}</span>
                  )}
                  {bonusDi(k.concessioni).length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi la possiede: ${bonusTesti(k.concessioni).join(" · ")}`}>±{bonusDi(k.concessioni).length}</span>
                  )}
                  {k.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${k.concessioni.map((c) => c.testo).join(" · ")}`}>+{k.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioClasse(k),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `k${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dati={dati} classe={aperta} modello={aperta ? null : modello} busy={busy} errore={error}
                    fai={fai} chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda della classe">
              <p className="small muted">Scegli una classe dall'elenco, oppure creane una nuova. La dai a un personaggio dalla sua scheda, nella sezione «Classi»: lì puoi anche crearla scrivendone il nome.</p>
              <p className="hint">Una specializzazione eredita ciò che la classe madre cambia ai numeri e ciò che concede. L'ultima classe che un personaggio ha acquisito è la sua classe attuale.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, classe, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezClassi; classe: ClasseDef | null; busy: boolean; errore: string | null; fai: Fai<SezClassi>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la voce da cui nasce la copia (modulo nuovo) */
  modello: ClasseDef | null;
}) {
  const toast = useToast();
  const src = classe ?? modello;
  const [m, setM] = useState(() => ({
    nome: classe?.nome ?? (modello ? nomeCopia(modello.nome, dati.classi.map((x) => x.nome)) : ""), descrizione: src?.descrizione ?? "", madre: src?.parent_id != null ? String(src.parent_id) : "",
    rarita: src?.rarita ?? "", creazione: src?.scelta_creazione ?? false, alias: (classe?.alias ?? []).join(", "),
    ruolo: src?.ruolo ?? "", atmosfera: src?.atmosfera ?? "", adattoA: src?.adatto_a ?? "", colore: src?.colore ?? "", icona: src?.icona ?? "",
    mods: [] as BozzaModificatore[], bonusNome: "", bonusVinc: false, stat: (src?.statistiche ?? []).map(bozzaStatDa), gruppi: perGruppo((src?.concessioni ?? []).map(bozzaConcDa).map((b) => (classe ? b : senzaId(b))), dati.concedibili),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("classi", classe?.id ?? "nuova", m, setM);
  const conc = [...m.gruppi.passive, ...m.gruppi.attive, ...m.gruppi.altro];
  const madri = possibiliMadri(dati.classi, classe?.id ?? null, src?.parent_id ?? null);
  const guasto = !m.nome.trim() ? "Dai un nome alla classe." : erroreBozze(m.mods) || erroreStatistiche(m.stat, dati.statistiche_catalogo) || erroreConcessioni(conc, dati.concedibili);
  const ereditati = classe ? ereditatiTesto(classe) : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, parent_id: m.madre ? Number(m.madre) : null, rarita: m.rarita || null,
      scelta_creazione: m.creazione, alias: elencoAlias(m.alias),
      ruolo: m.ruolo.trim(), atmosfera: m.atmosfera.trim(), adatto_a: m.adattoA.trim(), colore: m.colore, icona: m.icona, bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc), statistiche: righeStatDa(m.stat), concessioni: righeConcDa(conc),
    };
    const r = await fai(() => (classe ? classiApi.modifica(classe.id, corpo) : classiApi.crea(corpo)));
    if (!r) return;
    const salvato = r.classi.find((x) => x.id === (classe?.id ?? r.id));
    if (salvato) set({ stat: salvato.statistiche.map(bozzaStatDa), gruppi: perGruppo(salvato.concessioni.map(bozzaConcDa), r.concedibili), mods: [], bonusNome: "", bonusVinc: false });
    bozza.salvato();
    toast("CATALOGO", [classe ? `«${corpo.nome}» aggiornata: vale subito per chi la possiede.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !classe });
    if (poi) nuova();
    else if (!classe && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={classe ? `Scheda · ${classe.nome}` : "Nuova classe"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" largo title="Se lo cambi, chi la possiede la segue: la classe è indicata per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Specializzazione di" title="La classe madre: questa classe ne eredita i tratti. Vuota = una classe di base">
          <select className="input" value={m.madre} onChange={(e) => set({ madre: e.target.value })}>
            <option value="">— nessuna —</option>
            {madri.map((k) => <option key={k.id} value={k.id}>{k.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Rarità" title="Vuota = non ancora definita">
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— non definita —</option>
            {dati.rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <label className="ab-largo small" title="Chi crea un personaggio la trova fra le classi da cui partire. Riguarda solo come la classe si propone: ciò che dà a chi la possiede sta nelle statistiche che dà e in ciò che concede">
          <input type="checkbox" checked={m.creazione} disabled={busy} onChange={(e) => set({ creazione: e.target.checked })} /> {CREAZIONE}
        </label>
        <fieldset className="ab-largo ab-gruppo" title="Come la classe si mostra a chi crea un personaggio: la carta, l'illustrazione e la riga «Adatto a». Non cambia ciò che dà">
          <legend className="label">Come si presenta a chi la sceglie</legend>
          <div className="cl-aspetto">
            <IconaClasse icona={m.icona} nome={m.nome} colore={m.colore} size={40} />
            <div className="stack" style={{ gap: 6, flex: 1 }}>
              <Campo label="Ruolo" title="Due o tre parole: «Cura e supporto», «Prima linea»">
                <input className="input" value={m.ruolo} maxLength={40} placeholder="Es. Cura e supporto" onChange={(e) => set({ ruolo: e.target.value })} />
              </Campo>
              <Campo label="Icona" title="Fra quelle che il programma disegna. Vuota = l'iniziale del nome">
                <select className="input" value={m.icona} onChange={(e) => set({ icona: e.target.value })}>
                  <option value="">— l'iniziale —</option>
                  {(dati.icone ?? ICONE_DISEGNATE).map((i) => <option key={i} value={i}>{i}</option>)}
                </select>
              </Campo>
              <Campo label="Colore" title="Il colore della carta e dell'illustrazione">
                <span className="row" style={{ gap: 6 }}>
                  <input type="color" value={m.colore || "#888888"} onChange={(e) => set({ colore: e.target.value })} aria-label="Colore" />
                  {m.colore && <button type="button" className="btn ghost xs" onClick={() => set({ colore: "" })}>Nessuno</button>}
                </span>
              </Campo>
            </div>
          </div>
          <Campo label="Frase d'atmosfera" largo title="Una frase sola: si legge sotto l'illustrazione della classe scelta">
            <input className="input" value={m.atmosfera} maxLength={200} placeholder="Es. Più è forte la luce, più sono lunghe le ombre." onChange={(e) => set({ atmosfera: e.target.value })} />
          </Campo>
          <Campo label="Adatto a" largo title="Per chi è: risponde alla domanda «fa per me?»">
            <input className="input" value={m.adattoA} maxLength={200} placeholder="Es. chi vuole restare in piedi e tenere in piedi gli altri" onChange={(e) => set({ adattoA: e.target.value })} />
          </Campo>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Bonus fissi alle statistiche, senza condizioni: la statistica dal catalogo, il valore, vincolata o no. Tutto ciò che ha una condizione o cambia altro è un'abilità passiva concessa">
          <legend className="label">Statistiche che dà</legend>
          <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={dati.statistiche_catalogo} fonte="la classe" disabled={busy} />
        </fieldset>
        <ConcessioniPerTipo gruppi={m.gruppi} onChange={(gruppi) => set({ gruppi })} cat={dati.concedibili} fonte="la classe" disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi la possiede (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e la classe la concede. Un bonus fisso a una statistica si scrive in «Statistiche che dà»">
          <legend className="label">Aggiungi un'abilità passiva che cambia i numeri</legend>
          <BonusEditor id="cl-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={classe?.concessioni ?? []}
                       fonte="la classe" disabled={busy} />
          <p className="xs muted">{AIUTO_BONUS}</p>
        </fieldset>
        {ereditati && <p className="hint ab-largo">{ereditati}.</p>}
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {classe && (
          <p className="hint ab-largo" title={classe.possessori.map((p) => p.nome).join(", ")}>
            {classe.possessori.length ? `La hanno: ${classe.possessori.map((p) => `${p.nome}${segnoPossessore(p.tipo)}`).join(", ")}.` : "Non la ha nessuno."} Si dà e si toglie dalla scheda del personaggio o dall'archivio dei PNG.
          </p>
        )}
        <Azioni esiste={!!classe} archiviata={!!classe?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={classe ? () => duplica(classe.id) : undefined}
                onArchivia={() => classe && fai(() => classiApi.archivia(classe.id, !classe.archiviata))} />
      </form>
    </Scheda>
  );
}
