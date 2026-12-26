/* Catalogo → Pezzi (solo Master, D645, D684): che cosa sa promettere un lavoro d'artigiano, con quale abilità e
   statistica si fa, che cosa consuma, che cosa cambia nell'oggetto. Dal primo lavoro un pezzo resta com'è: per cambiarlo
   se ne fa un altro che deriva da lui. Qui sta anche quanto due abilità si aiutano (D643, D664). */
import { useState, type FormEvent } from "react";
import { lavoroApi, type CompatibilitaAbilita, type PezzoDef, type SezPezzi } from "../../api/lavoro";
import { Attesa, Azioni, Campo, Elenco, NotaCopia, Scheda, altezza, useBozza, useScelta, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { CampiPezzo } from "../../components/lavoro/Campi";
import { Togli, opzioni } from "../../components/lavoro/Righe";
import { SceltaRicerca } from "../../components/SceltaRicerca";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { bozzaPezzo, corpoPezzo, type BozzaPezzo } from "../../lib/lavoro";
import { regolaTesto, voc } from "../../lib/vocabolari";
import "../../styles/lavoro.css";

export function Pezzi() {
  const { dati, errore, busy, error, setError, fai } = useSezione(lavoroApi.sezione);
  const sc = useScelta(setError);
  if (!dati) return <Attesa titolo="Pezzi" errore={errore} pronto={false} />;
  const aperto = typeof sc.scelta === "number" ? dati.pezzi.find((p) => p.id === sc.scelta) ?? null : null;
  const modello = sc.modello != null ? dati.pezzi.find((p) => p.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo="Pezzi" voci={dati.pezzi.map((p) => ({ ...p, alias: [], archiviata: p.archiviato }))} scelta={sc.scelta} onScegli={sc.apri}
              onNuova={() => sc.apri("nuova")} nuova="Nuovo pezzo" blocco={false}
              vuoto="Nessun pezzo: un pezzo è una parte del lavoro, con la sua promessa («Filo da rasoio», «Manico più corto»)."
              altro={(p) => [p.descrizione, p.abilita_nome]}
              riga={(p) => ({ sotto: [p.abilita_nome, p.statistica_nome, ...p.effetti.map((e) => e.testo)].join(" · "),
                dettaglio: [p.descrizione, ...p.materiali.map((m) => `${m.nome} × ${m.quantita}`)].filter(Boolean).join("\n") || p.nome })} />
      <div className="ab-lato">
        {sc.scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `p${aperto.id}-${aperto.archiviato}-${aperto.usato}` : sc.chiaveNuova} pezzo={aperto} modello={modello} dati={dati} busy={busy}
                    errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} duplica={sc.duplica} />
          : <Compatibilita dati={dati} busy={busy} errore={error} fai={fai} />}
      </div>
    </div>
  );
}

function Modulo({ pezzo, modello, dati, busy, errore, fai, chiudi, creato, duplica }: {
  pezzo: PezzoDef | null; modello: PezzoDef | null; dati: SezPezzi; busy: boolean; errore: string | null; fai: Fai<SezPezzi>;
  chiudi: () => void; creato: (id: number) => void; duplica: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState<BozzaPezzo>(() => (modello && !pezzo ? { ...bozzaPezzo(modello), nome: `${modello.nome} (nuovo)`, deriva: String(modello.id) } : bozzaPezzo(pezzo)));
  const bozza = useBozza("pezzi", pezzo?.id ?? "nuova", m, setM);
  const set = (p: Partial<BozzaPezzo>) => setM((x) => ({ ...x, ...p }));
  const corpo = corpoPezzo(m);
  const fermo = !!pezzo?.usato;
  const s = dati.scelte;
  async function salva(e: FormEvent) {
    e.preventDefault();
    if (typeof corpo === "string") return;
    const r = await fai(() => (pezzo ? lavoroApi.modificaPezzo(pezzo.id, fermo ? { nome: corpo.nome, descrizione: corpo.descrizione } : corpo) : lavoroApi.creaPezzo(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [`Pezzo «${corpo.nome}» ${pezzo ? "aggiornato" : "nel catalogo"}.`]);
    if (!pezzo && r.id != null) creato(r.id);
  }
  return (
    <Scheda titolo={pezzo ? `Pezzo · ${pezzo.nome}` : "Nuovo pezzo"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        {!pezzo && <NotaCopia da={modello?.nome} />}
        {fermo && <p className="hint ab-largo">È già servito a un lavoro: cambiano solo la promessa e la descrizione. Per il resto premi «Duplica» e fanne uno nuovo.</p>}
        <Campo label="Che cosa promette" largo title="Resta scritto sull'oggetto finito">
          <input className="input" value={m.nome} maxLength={120} required placeholder="Lama più leggera" onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo><textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} /></Campo>
        <fieldset className="lv-campi ab-largo" disabled={fermo}>
          <CampiPezzo m={m} set={set} scelte={s} fermo={fermo} />
          <div className="field ab-largo"><span className="label">Deriva da</span>
            <SceltaRicerca label="Deriva da" opzioni={opzioni(dati.pezzi.filter((p) => p.id !== pezzo?.id))} value={m.deriva} disabled={fermo} vuota="nessuno" placeholder="nessuno" onChange={(deriva) => set({ deriva })} /></div>
        </fieldset>
        <Azioni esiste={!!pezzo} archiviata={!!pezzo?.archiviato} busy={busy} guasto={typeof corpo === "string" ? corpo : ""} errore={errore} sporco={bozza.sporco}
                onDuplica={pezzo ? () => duplica(pezzo.id) : undefined}
                onArchivia={() => { if (pezzo) void fai(() => lavoroApi.modificaPezzo(pezzo.id, { archiviato: !pezzo.archiviato })); }} />
      </form>
    </Scheda>
  );
}

type RigaLegame = { a: string; b: string; legame: CompatibilitaAbilita["legame"] };

function Compatibilita({ dati, busy, errore, fai }: { dati: SezPezzi; busy: boolean; errore: string | null; fai: Fai<SezPezzi> }) {
  const toast = useToast();
  const [righe, setRighe] = useState<RigaLegame[]>(() => dati.compatibilita.map((c) => ({ a: String(c.abilita_id), b: String(c.altra_id), legame: c.legame })));
  const [sporco, setSporco] = useState(false);
  const set = (r: RigaLegame[]) => { setRighe(r); setSporco(true); };
  const cambia = (i: number, p: Partial<RigaLegame>) => set(righe.map((x, j) => (j === i ? { ...x, ...p } : x)));
  const guasto = righe.some((r) => !r.a || !r.b) ? "Ogni riga ha due abilità." : righe.some((r) => r.a === r.b) ? "Due abilità diverse in ogni riga."
    : new Set(righe.map((r) => [r.a, r.b].sort().join("-"))).size !== righe.length ? "La stessa coppia c'è due volte." : "";
  const ab = opzioni(dati.scelte.abilita);
  async function salva() {
    const r = await fai(() => lavoroApi.compatibilita(righe.map((x) => ({ abilita_id: Number(x.a), altra_id: Number(x.b), legame: x.legame }))));
    if (r) { setSporco(false); toast("CATALOGO", ["Compatibilità fra le abilità aggiornate."]); }
  }
  return (
    <Win title="Mestieri che si aiutano">
      <p className="small muted" title={voc().lavoro.legami.map((l) => `${l.nome}: ${regolaTesto(`lavoro_legame_${l.v}`)}%`).join("\n")}>
        Chi è bravo in un'abilità parte avvantaggiato nelle altre che le somigliano. Una coppia che non c'è non aiuta. Vale nei due sensi.</p>
      <div className="scroll-y lv-legami" style={altezza("46vh")}>
        {righe.map((r, i) => (
          <div key={i} className="lv-legame">
            <SceltaRicerca label={`Prima abilità ${i + 1}`} opzioni={ab} value={r.a} onChange={(a) => cambia(i, { a })} />
            <SceltaRicerca label={`Seconda abilità ${i + 1}`} opzioni={ab} value={r.b} onChange={(b) => cambia(i, { b })} />
            <select className="input" value={r.legame} aria-label={`Quanto si aiutano ${i + 1}`} onChange={(e) => cambia(i, { legame: e.target.value as RigaLegame["legame"] })}>
              {voc().lavoro.legami.map((l) => <option key={l.v} value={l.v}>{l.nome}</option>)}</select>
            <Togli che={`la coppia ${i + 1}`} onClick={() => set(righe.filter((_, j) => j !== i))} />
          </div>
        ))}
      </div>
      <div className="row">
        <button type="button" className="btn" onClick={() => set([...righe, { a: "", b: "", legame: "compatibili" }])}>＋ Coppia</button>
        <span className="spacer" />
        {sporco && <span className="hint bad">{guasto}</span>}
        <button type="button" className="btn primary" disabled={busy || !sporco || !!guasto} onClick={salva}>Salva</button>
      </div>
      <InlineError message={errore} />
    </Win>
  );
}
