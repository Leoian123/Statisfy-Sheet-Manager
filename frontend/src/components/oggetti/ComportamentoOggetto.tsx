/* Ciò che un oggetto fa (pacchetto B degli oggetti; D113, D164, D166), nella scheda dell'oggetto del catalogo:
   - «Statistiche che dà» e «Che cosa concede», gli stessi editor di ogni fonte (titoli, classi, dei), con in più per
     ogni riga «quando vale»: mentre è indossato (proposto) oppure mentre è posseduto (anche dalla borsa, segnalato);
   - «Uso»: l'abilità attiva del catalogo che usarlo esegue (bere, leggere, colpire: costi, ricarica, bersagli e tipo
     di danno sono dell'abilità), se consuma una copia, se si usa indossato o dalla borsa.
   Si salva a parte dal resto della scheda (`PATCH /catalogo/oggetti/{id}/comportamenti`). Che cosa fanno ai numeri lo
   decide solo il server. */
import { useState } from "react";
import { oggettiApi, type DefinizioneOggetto, type SezOggetti } from "../../api/oggetti";
import type { ValeSe } from "../../api/titoli";
import { bozzaStatDa, erroreStatistiche, righeStatDa } from "../../lib/statisticheFonte";
import { bozzaConcDa, erroreConcessioni, NOMI_STATO, righeConcDa } from "../../lib/titoli";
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
    // D166: vuoto = indossato se l'oggetto si indossa, altrimenti posseduto
    quando: (o.uso?.vale_se ?? (o.slot.length ? "indossato" : "posseduto")) as ValeSe,
  });
  const [m, setM] = useState(() => daOgg(ogg));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const guasto = erroreStatistiche(m.stat, statCat) || erroreConcessioni(m.conc, cat);

  async function salva() {
    if (guasto) return;
    const r = await fai(() => oggettiApi.comportamenti(ogg.id, {
      statistiche: righeStatDa(m.stat), concessioni: righeConcDa(m.conc),
      uso: m.uso ? { abilita_id: Number(m.uso), consuma: m.consuma, vale_se: m.quando } : null,
    }));
    if (!r) return;
    const salvato = r.oggetti.find((o) => o.id === ogg.id);
    if (salvato) setM(daOgg(salvato));
    toast("CATALOGO", [`«${ogg.nome}»: ciò che fa vale subito per chi ne ha una copia.`, ...(r.note ?? [])]);
  }

  const usi = (dati.usi ?? []).filter((a) => !a.archiviata || String(a.id) === m.uso);
  return (
    <div className="stack ab-largo">
      <fieldset className="ab-gruppo" title="Bonus fissi alle statistiche, ognuno con «quando vale» (D113, D164)">
        <legend className="label">Statistiche che dà</legend>
        <StatisticheFonte righe={m.stat} onChange={(stat) => set({ stat })} cat={statCat} fonte="l'oggetto" disabled={busy} stati={stati} />
      </fieldset>
      <fieldset className="ab-gruppo" title="Abilità, status e oggetti che l'oggetto concede: la stessa abilità da più oggetti è una sola istanza (D164)">
        <legend className="label">Che cosa concede</legend>
        <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={cat} fonte="l'oggetto" disabled={busy} stati={stati} />
      </fieldset>
      <fieldset className="ab-gruppo" title="L'uso dell'oggetto è un'abilità attiva del catalogo, con la sua meccanica: costi, ricarica, bersagli, tipo di danno (D165, D166)">
        <legend className="label">Uso</legend>
        <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
          <select className="input" value={m.uso} disabled={busy} aria-label="Uso: l'abilità attiva" onChange={(e) => set({ uso: e.target.value })}>
            <option value="">Non si usa</option>
            {usi.map((a) => <option key={a.id} value={String(a.id)}>{a.nome}{a.archiviata ? " (archiviata)" : ""}</option>)}
          </select>
          {m.uso && <>
            <label className="ab-check small" title="Usarlo toglie una copia; a zero l'istanza sparisce (D166)">
              <input type="checkbox" checked={m.consuma} disabled={busy} onChange={(e) => set({ consuma: e.target.checked })} /> consuma 1
            </label>
            <select className="input" value={m.quando} disabled={busy} aria-label="Uso: quando si usa" title="Si usa mentre è indossato, oppure dalla borsa"
                    onChange={(e) => set({ quando: e.target.value as ValeSe })}>
              {stati.map((s) => <option key={s} value={s}>si usa {NOMI_STATO[s] ?? s}</option>)}
            </select>
          </>}
        </div>
        {!usi.length && <p className="xs muted">Nessuna abilità attiva nel catalogo: creala in Mondo → Abilità, poi sceglila qui.</p>}
      </fieldset>
      <div className="row">
        <button type="button" className="btn" disabled={busy || !!guasto} onClick={salva} title={guasto || undefined}>Salva ciò che fa</button>
        {guasto && <span className="xs muted">{guasto}</span>}
      </div>
    </div>
  );
}
