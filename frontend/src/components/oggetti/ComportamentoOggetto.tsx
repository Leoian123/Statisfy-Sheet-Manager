/* Ciò che un oggetto fa (pacchetto B degli oggetti; D113, D164, D166), nella scheda dell'oggetto del catalogo:
   - «Statistiche che dà» e «Che cosa concede», gli stessi editor di ogni fonte (titoli, classi, dei), con in più per
     ogni riga «quando vale»: mentre è indossato (proposto) oppure mentre è posseduto (anche dalla borsa, segnalato);
     ciò che concede può valere anche mentre lo si studia (D703: così si scrive una trappola su un libro);
   - «Uso»: l'abilità del catalogo che usarlo esegue (bere, leggere, colpire: un'attiva, una skill o un incantesimo;
     costi, ricarica, bersagli e tipo di danno sono dell'abilità), il grado a cui la esegue (D174: una pergamena lancia
     l'incantesimo a quel grado, qualunque sia quello di chi la usa), se consuma una copia, se si usa indossato o dalla
     borsa.
   D172: una concessione nuova di abilità o status parte da «vincolata» (lo dice il server); il Master può toglierla.
   Si salva a parte dal resto della scheda (`PATCH /catalogo/oggetti/{id}/comportamenti`). Che cosa fanno ai numeri lo
   decide solo il server. */
import { useState } from "react";
import { oggettiApi, type DefinizioneOggetto, type SezOggetti } from "../../api/oggetti";
import type { ValeSe } from "../../api/titoli";
import { bozzaStatDa, erroreStatistiche, righeStatDa } from "../../lib/statisticheFonte";
import { NESSUNA_AGGIUNTA, bozzaConcDa, corpoAggiunte, erroreAggiunte, erroreConcessioni, NOMI_STATO, righeConcDa, vuote, type Aggiunte } from "../../lib/titoli";
import { EffettiFonte } from "../EffettiFonte";
import { GRADO_USO_MAX, gradoUso, caricheUso } from "../../lib/oggetti";
import { ConcessioniEditor } from "../ConcessioniEditor";
import { StatisticheFonte } from "../StatisticheFonte";
import type { Fai } from "../catalogo/Comuni";
import { useToast } from "../Toast";
import { Win } from "../Win";

const STATI_BASE: ValeSe[] = ["indossato", "posseduto"];

/** Il pannello «Ciò che dà e l'uso» sotto la scheda di una definizione (il posto lasciato dal pacchetto C). `dati`,
 *  `busy` e `fai` sono quelli della sezione del catalogo: salvando, l'elenco si aggiorna con la risposta. */
export function ComportamentoOggetto({ ogg, dati, busy, fai }: {
  ogg: DefinizioneOggetto | null; dati?: SezOggetti; busy?: boolean; fai?: Fai<SezOggetti>;
}) {
  return (
    <Win title="Ciò che dà e l'uso" className="ogg-comportamento">
      {ogg && dati && fai
        ? <Editor ogg={ogg} dati={dati} busy={!!busy} fai={fai} />
        : <p className="small muted">Salva l'oggetto: poi qui si scrive ciò che concede, le statistiche che dà e il suo uso.</p>}
    </Win>
  );
}

function Editor({ dati, ogg, busy, fai }: {
  dati: SezOggetti; ogg: DefinizioneOggetto; busy: boolean; fai: Fai<SezOggetti>;
}) {
  const toast = useToast();
  const stati = dati.stati?.length ? dati.stati : STATI_BASE;
  const cat = dati.concedibili ?? { abilita: [], status: [], oggetti: [] };
  const statCat = dati.statistiche_catalogo ?? [];
  const daOgg = (o: DefinizioneOggetto) => ({
    stat: (o.statistiche ?? []).map(bozzaStatDa), conc: (o.concessioni ?? []).map(bozzaConcDa),
    uso: o.uso ? String(o.uso.abilita_id) : "", consuma: !!o.uso?.consuma,
    grado: o.uso?.grado != null ? String(o.uso.grado) : "",  // D174: vuoto = 1
    // D166: la carica sull'istanza e in quante ore tornano (vuoto = non tornano con il tempo)
    cariche: o.uso?.cariche != null ? String(o.uso.cariche) : "",
    ricarica: o.uso?.ricarica_s != null ? String(o.uso.ricarica_s / 3600).replace(".", ",") : "",
    // D166: vuoto = indossato se l'oggetto si indossa, altrimenti posseduto
    quando: (o.uso?.vale_se ?? (o.slot.length ? "indossato" : "posseduto")) as ValeSe,
    // D506: il numero fisso al posto delle formule («cura 80») e se l'uso paga i costi dell'abilità
    valore: o.uso?.valore != null ? String(o.uso.valore).replace(".", ",") : "", costo: !!o.uso?.costo,
  });
  const [m, setM] = useState(() => daOgg(ogg));
  // D549: un effetto sui numeri o una resistenza, scritti come effetto dell'oggetto: nasce la passiva che concede
  const [agg, setAgg] = useState<Aggiunte>(NESSUNA_AGGIUNTA);
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const grado = gradoUso(m.grado);
  const car = caricheUso(m.cariche, m.ricarica);
  const valore = m.valore.trim() === "" ? null : Number(m.valore.replace(",", "."));
  const valoreOk = valore === null || (Number.isFinite(valore) && valore >= 0 && valore <= 1e9);
  const guasto = erroreStatistiche(m.stat, statCat) || erroreConcessioni(m.conc, cat) || erroreAggiunte(agg) || null
    || (m.uso && grado === undefined ? `Uso: il grado è un intero da 1 a ${GRADO_USO_MAX}, oppure vuoto (1).` : null)
    || (m.uso && typeof car === "string" ? car : null)
    || (m.uso && !valoreOk ? "Uso: il numero fisso è un numero da 0 in su, oppure vuoto (le formule dell'abilità)." : null);

  async function salva() {
    if (guasto) return;
    const r = await fai(() => oggettiApi.comportamenti(ogg.id, {
      statistiche: righeStatDa(m.stat), concessioni: righeConcDa(m.conc), ...(vuote(agg) ? {} : { bonus: corpoAggiunte([], agg).bonus }),
      uso: m.uso ? { abilita_id: Number(m.uso), grado: grado ?? null, consuma: m.consuma, vale_se: m.quando,
                     ...(typeof car === "object" ? car : {}), valore, costo: m.costo } : null,
    }));
    if (!r) return;
    const salvato = r.oggetti.find((o) => o.id === ogg.id);
    if (salvato) setM(daOgg(salvato));
    setAgg(NESSUNA_AGGIUNTA);
    toast("CATALOGO", [`«${ogg.nome}»: ciò che fa vale subito per chi ne ha una copia.`, ...(r.note ?? [])]);
  }

  const usi = (dati.usi ?? []).filter((a) => !a.archiviata || String(a.id) === m.uso);
  return (
    <div className="stack ab-largo">
      <fieldset className="ab-gruppo" title="Bonus fissi alle statistiche, ognuno con «quando vale»">
        <legend className="label">Statistiche che dà</legend>
        <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={statCat} fonte="l'oggetto" disabled={busy} stati={stati} />
      </fieldset>
      <fieldset className="ab-gruppo" title="Abilità, status e oggetti che l'oggetto concede: la stessa abilità da più oggetti è una sola istanza">
        <legend className="label">Che cosa concede</legend>
        <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={cat} fonte="l'oggetto" disabled={busy} stati={dati.stati_concessione ?? stati}
                           vincolataProposta={dati.vincolata_proposta ?? true} />
      </fieldset>
      <fieldset className="ab-gruppo" title="Un effetto sui numeri o una resistenza di chi lo ha: salvando nasce la passiva che lo porta, e l'oggetto la concede">
        <legend className="label">Effetti</legend>
        <EffettiFonte id={`og-${ogg.id}`} nome={`«${ogg.nome}»`} concessioni={ogg.concessioni ?? []} possessori="" a={agg} onChange={setAgg} disabled={busy} />
      </fieldset>
      <fieldset className="ab-gruppo" title="L'uso dell'oggetto è un'abilità del catalogo che si usa (un'attiva, una skill o un incantesimo), con la sua meccanica: costi, ricarica, bersagli, tipo di danno">
        <legend className="label">Uso</legend>
        <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
          <select className="input" value={m.uso} disabled={busy} aria-label="Uso: l'abilità" onChange={(e) => set({ uso: e.target.value })}>
            <option value="">Non si usa</option>
            {usi.map((a) => <option key={a.id} value={String(a.id)}>{a.nome}{a.tipo ? ` (${a.tipo})` : ""}{a.archiviata ? " (archiviata)" : ""}</option>)}
          </select>
          {m.uso && <>
            {/* con un valore scritto il segnaposto sparisce: la parola accanto dice che cos'è il numero */}
            <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>grado
              <input className="input md-val" inputMode="numeric" value={m.grado} placeholder="1" disabled={busy} aria-label="Uso: a che grado"
                     title="Il grado a cui l'oggetto esegue l'abilità: per un incantesimo anche il grado in ogni sua sfera. Il grado e le sfere di chi lo usa non contano. Vuoto = 1"
                     style={{ width: 64 }} onChange={(e) => set({ grado: e.target.value })} />
            </label>
            <label className="ab-check small" title="Usarlo toglie una copia; a zero l'istanza sparisce">
              <input type="checkbox" checked={m.consuma} disabled={busy} onChange={(e) => set({ consuma: e.target.checked })} /> consuma 1
            </label>
            <select className="input" value={m.quando} disabled={busy} aria-label="Uso: quando si usa" title="Si usa mentre è indossato, oppure dalla borsa"
                    onChange={(e) => set({ quando: e.target.value as ValeSe })}>
              {stati.map((s) => <option key={s} value={s}>si usa {NOMI_STATO[s] ?? s}</option>)}
            </select>
            <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
              <input className="input md-val" inputMode="numeric" value={m.cariche} placeholder="—" disabled={busy} aria-label="Uso: cariche di ogni copia"
                     title="La carica sull'istanza: quante cariche ha ogni copia; senza cariche non si usa finché non tornano. Un oggetto con le cariche non si impila: ogni copia ha le sue. Vuoto = nessuna"
                     style={{ width: 72 }} onChange={(e) => set({ cariche: e.target.value })} />cariche
            </label>
            <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>numero fisso
              <input className="input md-val" inputMode="decimal" value={m.valore} placeholder="—" disabled={busy} aria-label="Uso: numero fisso"
                     title="D506: un numero al posto delle formule dell'abilità («cura 80»): danno, cura, scudo o risorsa valgono questo, senza le statistiche di chi lo usa. Vuoto = le formule"
                     style={{ width: 72 }} onChange={(e) => set({ valore: e.target.value })} />
            </label>
            <label className="ab-check small" title="D506: senza, l'uso costa solo l'azione del turno (e la copia, se consuma), non il Mana né altro; con, paga i costi dell'abilità">
              <input type="checkbox" checked={m.costo} disabled={busy} onChange={(e) => set({ costo: e.target.checked })} /> paga i costi dell'abilità
            </label>
            {m.cariche.trim() && (
              <label className="small muted" style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>tornano in
                <input className="input md-val" inputMode="decimal" value={m.ricarica} placeholder="—" disabled={busy} aria-label="Uso: in quante ore tornano le cariche"
                       title="Le cariche tornano tutte dopo queste ore di tempo di gioco, come ogni ricarica: parte al primo uso fatto con tutte le cariche. Vuoto = non tornano con il tempo"
                       style={{ width: 72 }} onChange={(e) => set({ ricarica: e.target.value })} />ore
              </label>
            )}
          </>}
        </div>
        {!usi.length && <p className="xs muted">Nessuna abilità che si usa nel catalogo: creala in Mondo → Abilità, poi sceglila qui.</p>}
      </fieldset>
      <div className="row">
        <button type="button" className="btn" disabled={busy || !!guasto} onClick={salva} title={guasto || undefined}>Salva ciò che fa</button>
        {guasto && <span className="xs muted">{guasto}</span>}
      </div>
    </div>
  );
}
