/* Catalogo → Razze (solo Master, passo 11). Una razza è una voce del catalogo: nome, descrizione, altri nomi («Umano»,
   «Umana», «Umani» sono una razza sola), ciò che cambia ai numeri (modificatori, fonte passiva) e ciò che concede
   (abilità e status del catalogo, per id). Una modifica vale subito per chi è di quella razza. La razza di un
   personaggio si sceglie dalla sua scheda, quella di un PNG dall'archivio dei PNG. */
import { useState } from "react";
import { razzeApi, type RazzaDef, type SezRazze } from "../../api/classi";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scheda, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { ModificatoriEditor } from "../../components/ModificatoriEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { elencoAlias } from "../../lib/catalogo";
import { dettaglioRazza } from "../../lib/classi";
import { bozzaDa, erroreBozze, righeDa, testoModificatori, type Limiti } from "../../lib/modificatori";
import { bozzaConcDa, erroreConcessioni, righeConcDa } from "../../lib/titoli";

const TITOLO = "Razze";
const LIMITI: Limiti = { valoreIstanza: false, potenza: "tutti" };

export function Razze() {
  const { dati, errore, busy, error, setError, fai } = useSezione(razzeApi.catalogo);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.razze.find((r) => r.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.razze} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova razza"
              vuoto="Il catalogo delle razze è vuoto: crea la prima."
              altro={(r) => [r.descrizione, ...r.possessori.map((p) => p.nome)]}
              riga={(r) => ({
                sotto: [r.alias.length ? `anche ${r.alias.join(", ")}` : "", r.possessori.length ? `${r.possessori.length} fra PG e PNG` : "nessuno"].filter(Boolean).join(" · "),
                chips: <>
                  {r.abbozzo && <span className="chip gold ab-chip" title="Nata da un nome scritto al volo: da completare">abbozzo</span>}
                  {r.modificatori.length > 0 && (
                    <span className="chip violet ab-chip" title={`Cambia i numeri di chi è di questa razza: ${testoModificatori(r.modificatori)}`}>±{r.modificatori.length}</span>
                  )}
                  {r.concessioni.length > 0 && (
                    <span className="chip muted ab-chip" title={`Concede: ${r.concessioni.map((c) => c.testo).join(" · ")}`}>+{r.concessioni.length}</span>
                  )}
                </>,
                dettaglio: dettaglioRazza(r),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `r${aperta.id}-${aperta.archiviata}` : "nuova"} dati={dati} razza={aperta} busy={busy} errore={error} fai={fai}
                    chiudi={() => setScelta(null)} creata={apri} />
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

function Modulo({ dati, razza, busy, errore, fai, chiudi, creata }: {
  dati: SezRazze; razza: RazzaDef | null; busy: boolean; errore: string | null; fai: Fai<SezRazze>;
  chiudi: () => void; creata: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: razza?.nome ?? "", descrizione: razza?.descrizione ?? "", alias: (razza?.alias ?? []).join(", "),
    mods: (razza?.modificatori ?? []).map(bozzaDa), conc: (razza?.concessioni ?? []).map(bozzaConcDa),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const guasto = !m.nome.trim() ? "Dai un nome alla razza." : erroreBozze(m.mods, LIMITI) || erroreConcessioni(m.conc, dati.concedibili);

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, alias: elencoAlias(m.alias),
      modificatori: righeDa(m.mods, LIMITI), concessioni: righeConcDa(m.conc),
    };
    const r = await fai(() => (razza ? razzeApi.modifica(razza.id, corpo) : razzeApi.crea(corpo)));
    if (!r) return;
    toast("CATALOGO", [razza ? `«${corpo.nome}» aggiornata: vale subito per chi è di questa razza.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !razza });
    if (!razza && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={razza ? `Scheda · ${razza.nome}` : "Nuova razza"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" largo title="Se lo cambi, chi è di questa razza la segue: la razza è indicata per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo" title="Ciò che la razza cambia ai numeri di chi ne fa parte: statistiche, valori derivati, massimi, potenza dei miracoli. Sempre attivo (fonte passiva)">
          <legend className="label">Cosa cambia ai numeri</legend>
          <ModificatoriEditor id="rz-mod" righe={m.mods} onChange={(mods) => set({ mods })} limiti={LIMITI} disabled={busy} />
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Abilità e status del catalogo che la razza dà a chi ne fa parte">
          <legend className="label">Che cosa concede</legend>
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="la razza" disabled={busy} />
        </fieldset>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {razza && (
          <p className="hint ab-largo" title={razza.possessori.map((p) => p.nome).join(", ")}>
            {razza.possessori.length ? `Sono di questa razza: ${razza.possessori.map((p) => p.nome).join(", ")}.` : "Nessuno è di questa razza."}
          </p>
        )}
        <Azioni esiste={!!razza} archiviata={!!razza?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => razza && fai(() => razzeApi.archivia(razza.id, !razza.archiviata))} />
      </form>
    </Scheda>
  );
}
