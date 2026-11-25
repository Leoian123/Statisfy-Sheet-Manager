/* Catalogo → Titoli (solo Master, passo 9). Un titolo è una voce del catalogo: rarità (scala chiusa), unico (un solo
   possessore), ciò che cambia ai numeri (modificatori, fonte passiva) e ciò che concede (abilità e status del catalogo,
   per id): come tratto, finché lo si possiede, o come dotazione, una volta quando lo si riceve. Una modifica vale
   subito per chi lo possiede. Dare o togliere un titolo a un personaggio si fa dalla sua scheda. */
import { useState } from "react";
import { titoliApi, type Concedibili, type ModoConcessione, type SezTitoli, type TitoloDef } from "../../api/titoli";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, altezza, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ModificatoriEditor } from "../../components/ModificatoriEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias, norm } from "../../lib/catalogo";
import { bozzaDa, erroreBozze, righeDa, testoModificatori, type Limiti } from "../../lib/modificatori";
import { bozzaConcDa, bozzaConcVuota, dettaglioTitolo, erroreConcessioni, oggettoDi, righeConcDa, type BozzaConc } from "../../lib/titoli";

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
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} disabled={busy} />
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

const AIUTO_MODO: Record<ModoConcessione, string> = {
  tratto: "Vale finché il personaggio possiede il titolo: perdendolo, lo perde",
  dotazione: "La riceve una volta, quando riceve il titolo, e resta sua anche se perde il titolo",
};

function ConcessioniEditor({ righe, onChange, cat, disabled }: {
  righe: BozzaConc[]; onChange: (r: BozzaConc[]) => void; cat: Concedibili; disabled?: boolean;
}) {
  const cambia = (i: number, p: Partial<BozzaConc>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const ord = <T extends { nome: string }>(xs: T[]) => [...xs].sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  return (
    <div className="stack">
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(34vh, 280px)")}>
          {righe.map((b, i) => {
            const o = oggettoDi(b);
            const x = o?.tipo === "abilita" ? cat.abilita.find((a) => a.id === o.id)?.x ?? 10 : 10;
            return (
              <li key={b.id ?? `n${i}`} className="md-riga">
                <select className="input md-quale" value={b.oggetto} aria-label={`Concessione ${i + 1}: che cosa`} disabled={disabled}
                        onChange={(e) => cambia(i, { oggetto: e.target.value })}>
                  <option value="">Scegli…</option>
                  <optgroup label="Abilità">
                    {ord(cat.abilita).filter((a) => !a.archiviata || b.oggetto === `a:${a.id}`)
                      .map((a) => <option key={`a${a.id}`} value={`a:${a.id}`}>{a.nome} ({a.tipo})</option>)}
                  </optgroup>
                  <optgroup label="Status">
                    {ord(cat.status).filter((s) => !s.archiviata || b.oggetto === `s:${s.id}`)
                      .map((s) => <option key={`s${s.id}`} value={`s:${s.id}`}>{s.nome}</option>)}
                  </optgroup>
                </select>
                <select className="input md-tipo" value={b.modo} aria-label={`Concessione ${i + 1}: come`} title={AIUTO_MODO[b.modo]} disabled={disabled}
                        onChange={(e) => cambia(i, { modo: e.target.value as ModoConcessione, ...(e.target.value === "tratto" ? { durata: "" } : {}) })}>
                  {cat.modi.map((mo) => <option key={mo.v} value={mo.v} title={AIUTO_MODO[mo.v]}>{mo.nome}</option>)}
                </select>
                {o?.tipo === "abilita" && (
                  <input className="input num md-val" inputMode="numeric" value={b.grado} disabled={disabled} placeholder="grado I"
                         aria-label={`Concessione ${i + 1}: grado di partenza`} title={`Grado di partenza, da 1 a ${x}. Vuoto = I`}
                         onChange={(e) => cambia(i, { grado: e.target.value })} />
                )}
                {o?.tipo === "status" && <>
                  <input className="input num md-val" inputMode="numeric" value={b.stack} disabled={disabled} placeholder="stack 1"
                         aria-label={`Concessione ${i + 1}: stack`} title="Stack. Vuoto = 1" onChange={(e) => cambia(i, { stack: e.target.value })} />
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title="L'intensità con cui lo status agisce (se le sue righe la usano)"
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                  {b.modo === "dotazione" && (
                    <input className="input num md-val" inputMode="numeric" value={b.durata} disabled={disabled} placeholder="durata s"
                           aria-label={`Concessione ${i + 1}: durata in secondi`} title="Durata in secondi. Vuota = la durata suggerita dello status"
                           onChange={(e) => cambia(i, { durata: e.target.value })} />
                  )}
                </>}
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli la concessione ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaConcVuota()])}>+ Concessione</button>
        <span className="xs muted">Tratto = finché lo possiede · dotazione = una volta, quando lo riceve.</span>
      </div>
    </div>
  );
}
