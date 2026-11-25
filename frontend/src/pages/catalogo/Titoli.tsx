/* Catalogo → Titoli (solo Master, passo 9). Un titolo è una voce del catalogo: rarità (scala chiusa), unico (un solo
   possessore), ciò che cambia ai numeri (modificatori, fonte passiva) e ciò che concede (abilità e status del catalogo,
   per id): come tratto, finché lo si possiede, o come dotazione, una volta quando lo si riceve. Una modifica vale
   subito per chi lo possiede. Dare o togliere un titolo a un personaggio si fa dalla sua scheda. */
import { useState } from "react";
import { titoliApi, type SezTitoli, type TitoloDef } from "../../api/titoli";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { ModificatoriEditor } from "../../components/ModificatoriEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { bozzaDa, erroreBozze, righeDa, testoModificatori, type Limiti } from "../../lib/modificatori";
import { bozzaConcDa, dettaglioTitolo, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Titoli";
/* Un titolo è sempre attivo: un valore fisso per riga; sulla potenza può scegliere un miracolo o tutti */
const LIMITI_TITOLO: Limiti = { valoreIstanza: false, potenza: "tutti" };

export function Titoli() {
  const { dati, errore, busy, error, setError, fai } = useSezione(titoliApi.catalogo);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.titoli.find((t) => t.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.titoli} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuovo titolo"
              vuoto="Il catalogo dei titoli è vuoto: crea il primo, oppure salvane uno dalla Forgia."
              altro={(t) => [t.descrizione, t.rarita_nome, ...t.possessori.map((p) => p.nome)]}
              riga={(t) => ({
                sotto: [t.rarita_nome || "rarità da definire", t.possessori.length ? t.possessori.map((p) => p.nome).join(", ") : "nessuno lo ha"].join(" · "),
                chips: <>
                  {t.unico && <span className="chip gold ab-chip" title="Titolo unico: un solo possessore">unico</span>}
                  {t.modificatori.length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi lo possiede: ${testoModificatori(t.modificatori)}`}>±{t.modificatori.length}</span>
                  )}
                  {t.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}`}>+{t.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioTitolo(t),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `t${aperto.id}-${aperto.archiviata}` : "nuovo"} dati={dati} titolo={aperto} busy={busy} errore={error} fai={fai}
                    chiudi={() => setScelta(null)} creato={apri} />
          : (
            <Win title="Scheda del titolo">
              <p className="small muted">Scegli un titolo dall'elenco, oppure creane uno nuovo. Lo dai a un personaggio dalla sua scheda, nella sezione «Titoli».</p>
              <p className="hint">Ciò che un titolo cambia ai numeri e ciò che concede come tratto valgono finché il personaggio lo possiede: chi lo perde lo perde. Una dotazione arriva una volta sola, quando lo riceve.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, titolo, busy, errore, fai, chiudi, creato }: {
  dati: SezTitoli; titolo: TitoloDef | null; busy: boolean; errore: string | null; fai: Fai<SezTitoli>;
  chiudi: () => void; creato: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: titolo?.nome ?? "", descrizione: titolo?.descrizione ?? "", rarita: titolo?.rarita ?? "", unico: titolo?.unico ?? false,
    alias: (titolo?.alias ?? []).join(", "), mods: (titolo?.modificatori ?? []).map(bozzaDa),
    conc: (titolo?.concessioni ?? []).map(bozzaConcDa),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const guasto = !m.nome.trim() ? "Dai un nome al titolo."
    : m.unico && (titolo?.possessori.length ?? 0) > 1 ? "Lo possiedono in più di uno: toglilo prima a chi non deve averlo."
    : erroreBozze(m.mods, LIMITI_TITOLO) || erroreConcessioni(m.conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, rarita: m.rarita || null, unico: m.unico,
      alias: elencoAlias(m.alias), modificatori: righeDa(m.mods, LIMITI_TITOLO), concessioni: righeConcDa(m.conc),
    };
    const r = await fai(() => (titolo ? titoliApi.modifica(titolo.id, corpo) : titoliApi.crea(corpo)));
    if (!r) return;
    toast("CATALOGO", [titolo ? `«${corpo.nome}» aggiornato: vale subito per chi lo possiede.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !titolo });
    if (!titolo && r.id != null) creato(r.id);
  }

  return (
    <Scheda titolo={titolo ? `Scheda · ${titolo.nome}` : "Nuovo titolo"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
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
        <fieldset className="ab-largo ab-gruppo" title="Ciò che il titolo cambia ai numeri di chi lo possiede: statistiche, valori derivati, massimi, potenza dei miracoli. Sempre attivo (fonte passiva): uno status che imposta lo stesso valore prevale">
          <legend className="label">Cosa cambia ai numeri</legend>
          <ModificatoriEditor id="tt-mod" righe={m.mods} onChange={(mods) => set({ mods })} limiti={LIMITI_TITOLO} disabled={busy} />
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Abilità e status del catalogo che il titolo dà a chi lo possiede">
          <legend className="label">Che cosa concede</legend>
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="il titolo" disabled={busy} />
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {titolo && (
          <p className="hint ab-largo" title={titolo.possessori.map((p) => p.nome).join(", ")}>
            {titolo.possessori.length ? `Lo possiede: ${titolo.possessori.map((p) => p.nome).join(", ")}.` : "Non lo possiede nessuno."} Si dà e si toglie dalla scheda del personaggio.
          </p>
        )}
        <Azioni esiste={!!titolo} archiviata={!!titolo?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => titolo && fai(() => titoliApi.archivia(titolo.id, !titolo.archiviata))} />
      </form>
    </Scheda>
  );
}
