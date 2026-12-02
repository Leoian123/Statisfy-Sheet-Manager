/* Catalogo → Statistiche (solo Master). Il codice di una statistica si sceglie quando nasce e poi non cambia (è ciò
   che oggetti, titoli e razze scrivono ancora per indicarla); le emergenti si creano, si rinominano e ricevono i flag
   Fede e Fortuna, che dicono alle formule quale statistica usare. */
import { useState } from "react";
import { catalogoApi, type SezStatistiche, type StatisticaDef } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scelte, Scheda, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { dettaglioStatistica, elencoAlias } from "../../lib/catalogo";

const TITOLO = "Statistiche";
const maiuscola = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function Statistiche() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.statistiche);
  const sc = useScelta(setError);
  const scelta = sc.scelta, apri = sc.apri;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const testi = Object.fromEntries(dati.flags.map((f) => [f.key, f.testo]));
  const aperta = typeof scelta === "number" ? dati.statistiche.find((s) => s.id === scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.statistiche} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuova statistica"
              vuoto="Il catalogo è vuoto." altro={(s) => [s.codice, s.descrizione]}
              riga={(s) => ({
                prima: <span className="chip muted ab-chip ct-codice">{s.codice}</span>,
                sotto: s.di_sistema ? "di sistema" : `${s.portatori} ${s.portatori === 1 ? "scheda" : "schede"}`,
                chips: s.flags.map((f) => <span key={f} className="chip gold ab-chip" title={testi[f]}>{maiuscola(f)}</span>),
                dettaglio: dettaglioStatistica(s, testi),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `s${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dati={dati} stat={aperta} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} />
          : (
            <Win title="Scheda della statistica">
              <p className="small muted">Scegli una statistica dall'elenco, oppure creane una nuova. Una statistica emergente arriva sulla scheda di un personaggio dalla scheda stessa, come sempre.</p>
              <p className="hint">Fede e Fortuna non si riconoscono dal nome né dal codice: sono la statistica che ha quel flag. Ce n'è una sola per flag.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, stat, busy, errore, fai, chiudi, creata, nuova }: {
  dati: SezStatistiche; stat: StatisticaDef | null; busy: boolean; errore: string | null; fai: Fai<SezStatistiche>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    codice: stat?.codice ?? "", nome: stat?.nome ?? "", descrizione: stat?.descrizione ?? "", flags: stat?.flags ?? [],
    alias: (stat?.alias ?? []).join(", "),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("statistiche", stat?.id ?? "nuova", m, setM);
  const sistema = !!stat?.di_sistema;
  const codice = m.codice.trim();
  const guasto = !m.nome.trim() ? "Dai un nome alla statistica."
    : !codice || codice.length > 10 || /\s/.test(codice) ? "Il codice ha da 1 a 10 caratteri, senza spazi." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, alias: elencoAlias(m.alias),
                    ...(sistema ? {} : { flags: m.flags }) };
    const r = await fai(() => (stat ? catalogoApi.modificaStatistica(stat.id, corpo) : catalogoApi.creaStatistica({ ...corpo, codice, nome: m.nome.trim() })));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [stat ? `«${m.nome.trim()}» aggiornata: vale subito per tutte le schede.` : `«${m.nome.trim()}» è nel catalogo.`], { gold: !stat });
    if (poi) nuova();
    else if (!stat && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={stat ? `Scheda · ${stat.nome}` : "Nuova statistica"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" title="Il nome è del catalogo: cambia su tutte le schede">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Codice" title={stat ? "Il codice non cambia: è ciò che oggetti, titoli e razze scrivono per indicare la statistica. Si può cambiare il nome"
          : "La sigla mostrata sulla scheda. Si sceglie adesso e poi non cambia"}>
          <input className="input" value={m.codice} maxLength={10} disabled={!!stat} required onChange={(e) => set({ codice: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <Scelte legenda="Flag" title="Ciò che il motore fa con questa statistica" disabled={sistema} scelte={m.flags} onChange={(flags) => set({ flags })}
                opzioni={dati.flags.map((f) => ({ key: f.key, label: maiuscola(f.key), title: f.testo }))} />
        {sistema && <p className="hint ab-largo">Statistica di sistema: ogni scheda la ha. Si può rinominare, non archiviare.</p>}
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!stat} archiviata={!!stat?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                fissa={sistema ? "Una statistica di sistema non si archivia" : undefined}
                onArchivia={() => stat && fai(() => catalogoApi.archiviaStatistica(stat.id, !stat.archiviata))} />
      </form>
    </Scheda>
  );
}
