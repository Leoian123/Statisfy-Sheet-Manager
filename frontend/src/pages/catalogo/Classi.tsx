/* Catalogo → Classi (solo Master, passo 11). Una classe è una voce del catalogo: la classe madre (albero: una
   specializzazione eredita i tratti della madre), la rarità (scala chiusa), i flag, ciò che cambia ai numeri
   (modificatori, fonte passiva) e ciò che concede (abilità e status del catalogo, per id). Una modifica vale subito
   per chi la possiede. Dare o togliere una classe a un personaggio si fa dalla sua scheda. */
import { useMemo, useState } from "react";
import { classiApi, type ClasseDef, type SezClassi } from "../../api/classi";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scelte, Scheda, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { BonusEditor, LIMITI_BONUS } from "../../components/BonusEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { dettaglioClasse, ereditatiTesto, possibiliMadri } from "../../lib/classi";
import { erroreBozze, righeDa, type Bozza } from "../../lib/modificatori";
import { bonusDa, bonusDi, bonusTesti, bozzaConcDa, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Classi";

export function Classi() {
  const { dati, errore, busy, error, setError, fai } = useSezione(classiApi.catalogo);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  const nomiFlag = useMemo(() => Object.fromEntries((dati?.flag ?? []).map((f) => [f.v, f.nome])), [dati]);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.classi.find((k) => k.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.classi} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova classe"
              vuoto="Il catalogo delle classi è vuoto: crea la prima."
              altro={(k) => [k.descrizione, k.madre, k.rarita_nome, ...k.possessori.map((p) => p.nome)]}
              riga={(k) => ({
                sotto: [k.madre ? `specializzazione di ${k.madre}` : "", k.rarita_nome || "rarità da definire",
                        k.possessori.length ? k.possessori.map((p) => p.nome).join(", ") : "nessuno la ha"].filter(Boolean).join(" · "),
                chips: <>
                  {k.abbozzo && <span className="chip gold ab-chip" title="Nata da un nome scritto al volo: da completare">abbozzo</span>}
                  {k.flags.includes("scelta_creazione") && <span className="chip muted ab-chip" title={nomiFlag.scelta_creazione}>creazione</span>}
                  {bonusDi(k.concessioni).length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi la possiede: ${bonusTesti(k.concessioni).join(" · ")}`}>±{bonusDi(k.concessioni).length}</span>
                  )}
                  {k.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${k.concessioni.map((c) => c.testo).join(" · ")}`}>+{k.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioClasse(k, nomiFlag),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `k${aperta.id}-${aperta.archiviata}` : "nuova"} dati={dati} classe={aperta} nomiFlag={nomiFlag} busy={busy} errore={error}
                    fai={fai} chiudi={() => setScelta(null)} creata={apri} />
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

function Modulo({ dati, classe, nomiFlag, busy, errore, fai, chiudi, creata }: {
  dati: SezClassi; classe: ClasseDef | null; nomiFlag: Record<string, string>; busy: boolean; errore: string | null; fai: Fai<SezClassi>;
  chiudi: () => void; creata: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: classe?.nome ?? "", descrizione: classe?.descrizione ?? "", madre: classe?.parent_id != null ? String(classe.parent_id) : "",
    rarita: classe?.rarita ?? "", flags: classe?.flags ?? [], alias: (classe?.alias ?? []).join(", "),
    mods: [] as Bozza[], bonusNome: "", bonusVinc: false, conc: (classe?.concessioni ?? []).map(bozzaConcDa),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const madri = possibiliMadri(dati.classi, classe?.id ?? null, classe?.parent_id ?? null);
  const guasto = !m.nome.trim() ? "Dai un nome alla classe." : erroreBozze(m.mods, LIMITI_BONUS) || erroreConcessioni(m.conc, dati.concedibili);
  const ereditati = classe ? ereditatiTesto(classe, nomiFlag) : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, parent_id: m.madre ? Number(m.madre) : null, rarita: m.rarita || null,
      flags: m.flags, alias: elencoAlias(m.alias), bonus: bonusDa(righeDa(m.mods, LIMITI_BONUS), m.bonusNome, m.bonusVinc), concessioni: righeConcDa(m.conc),
    };
    const r = await fai(() => (classe ? classiApi.modifica(classe.id, corpo) : classiApi.crea(corpo)));
    if (!r) return;
    const salvato = r.classi.find((x) => x.id === (classe?.id ?? r.id));
    if (salvato) set({ conc: salvato.concessioni.map(bozzaConcDa), mods: [], bonusNome: "", bonusVinc: false });
    toast("CATALOGO", [classe ? `«${corpo.nome}» aggiornata: vale subito per chi la possiede.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !classe });
    if (!classe && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={classe ? `Scheda · ${classe.nome}` : "Nuova classe"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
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
        <Scelte legenda="Che cosa fa il programma" title="Ogni voce è un comportamento del programma. Quelle ereditate dalla classe madre non si tolgono qui"
                opzioni={dati.flag.map((f) => ({ key: f.v, label: f.nome }))} scelte={m.flags} onChange={(flags) => set({ flags })}
                fisse={classe?.ereditati.flags ?? []} disabled={busy} />
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi la possiede (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e la classe la concede: è il solo modo in cui la classe cambia i numeri">
          <legend className="label">Aggiungi un bonus ai numeri</legend>
          <BonusEditor id="cl-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={classe?.concessioni ?? []}
                       fonte="la classe" disabled={busy} />
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Abilità e status del catalogo che la classe dà a chi la possiede">
          <legend className="label">Che cosa concede</legend>
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="la classe" disabled={busy} />
        </fieldset>
        {ereditati && <p className="hint ab-largo">{ereditati}.</p>}
        {classe && classe.equip_iniziale.length > 0 && (
          <p className="hint ab-largo" title="Gli oggetti non sono ancora voci del catalogo: l'equipaggiamento iniziale per ora si legge soltanto">
            Equipaggiamento iniziale (alla creazione): {classe.equip_iniziale.map((e) => e.name).join(", ")}.
          </p>
        )}
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {classe && (
          <p className="hint ab-largo" title={classe.possessori.map((p) => p.nome).join(", ")}>
            {classe.possessori.length ? `La hanno: ${classe.possessori.map((p) => p.nome).join(", ")}.` : "Non la ha nessuno."} Si dà e si toglie dalla scheda del personaggio.
          </p>
        )}
        <Azioni esiste={!!classe} archiviata={!!classe?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => classe && fai(() => classiApi.archivia(classe.id, !classe.archiviata))} />
      </form>
    </Scheda>
  );
}
