/* Catalogo → Progetti (solo Master, D645, D670): quali pezzi, su quale oggetto, con quale ambizione. Un progetto senza
   oggetto di base rielabora una copia che qualcuno ha già (D651). Dal primo lavoro resta com'è, come i pezzi. */
import { useState, type FormEvent } from "react";
import { lavoroApi, type ProgettoDef, type SezPezzi } from "../../api/lavoro";
import { Attesa, Azioni, Campo, Elenco, NotaCopia, Scheda, useBozza, useScelta, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { RigheMateriali, RigheVoci, Togli, opzioni } from "../../components/lavoro/Righe";
import { SceltaRicerca } from "../../components/SceltaRicerca";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { bozzaProgetto, campiRicetta, corpoProgetto, type BozzaProgetto } from "../../lib/lavoro";
import "../../styles/lavoro.css";

export function Progetti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(lavoroApi.sezione);
  const sc = useScelta(setError);
  if (!dati) return <Attesa titolo="Progetti" errore={errore} pronto={false} />;
  const aperto = typeof sc.scelta === "number" ? dati.progetti.find((p) => p.id === sc.scelta) ?? null : null;
  const modello = sc.modello != null ? dati.progetti.find((p) => p.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo="Progetti" voci={dati.progetti.map((p) => ({ ...p, alias: [], archiviata: p.archiviato }))} scelta={sc.scelta} onScegli={sc.apri}
              onNuova={() => sc.apri("nuova")} nuova="Nuovo progetto" blocco={false} vuoto="Nessun progetto: un progetto mette insieme dei pezzi su un oggetto."
              altro={(p) => [p.descrizione, p.oggetto_nome, ...p.pezzi.map((x) => x.nome)]}
              riga={(p) => ({ sotto: [p.oggetto_nome ? `da ${p.oggetto_nome}` : "rielabora una copia", p.rarita_nome, `${p.pezzi.length} ${p.pezzi.length === 1 ? "pezzo" : "pezzi"}`].join(" · "),
                dettaglio: [p.descrizione, p.pezzi.map((x) => x.nome).join(", "), ...p.requisiti.map((r) => `Chiede ${r.nome} ${r.valore}`), ...p.materiali.map((m) => `${m.nome} × ${m.quantita}`)].filter(Boolean).join("\n") })} />
      <div className="ab-lato">
        {sc.scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `p${aperto.id}-${aperto.archiviato}-${aperto.usato}` : sc.chiaveNuova} progetto={aperto} modello={modello} dati={dati} busy={busy}
                    errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} duplica={sc.duplica} />
          : <Win title="Scheda del progetto"><p className="small muted">Per mettere qualcuno al banco con un progetto vai in Mondo → Lavori.</p></Win>}
      </div>
    </div>
  );
}

function Modulo({ progetto, modello, dati, busy, errore, fai, chiudi, creato, duplica }: {
  progetto: ProgettoDef | null; modello: ProgettoDef | null; dati: SezPezzi; busy: boolean; errore: string | null; fai: Fai<SezPezzi>;
  chiudi: () => void; creato: (id: number) => void; duplica: (id: number) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState<BozzaProgetto>(() => (modello && !progetto ? { ...bozzaProgetto(modello), nome: `${modello.nome} (nuovo)`, opera: "", deriva: String(modello.id) } : bozzaProgetto(progetto)));
  const bozza = useBozza("progetti", progetto?.id ?? "nuova", m, setM);
  const set = (p: Partial<BozzaProgetto>) => setM((x) => ({ ...x, ...p }));
  const requisito = (i: number, p: Partial<BozzaProgetto["requisiti"][number]>) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  const corpo = corpoProgetto(m);
  const fermo = !!progetto?.usato;
  const s = dati.scelte;
  async function salva(e: FormEvent) {
    e.preventDefault();
    if (typeof corpo === "string") return;
    const r = await fai(() => (progetto ? lavoroApi.modificaProgetto(progetto.id, { ...(fermo ? { nome: corpo.nome, descrizione: corpo.descrizione } : { ...corpo, opera_id: undefined }), ...campiRicetta(corpo, progetto) }) : lavoroApi.creaProgetto({ ...corpo, opera_id: undefined })));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [`Progetto «${corpo.nome}» ${progetto ? "aggiornato" : "nel catalogo"}.`]);
    if (!progetto && r.id != null) creato(r.id);
  }
  return (
    <Scheda titolo={progetto ? `Progetto · ${progetto.nome}` : "Nuovo progetto"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        {!progetto && <NotaCopia da={modello?.nome} />}
        {fermo && <p className="hint ab-largo">È già servito a un lavoro: cambiano solo il nome, la descrizione e la ricetta. Per il resto premi «Duplica» e fanne uno nuovo.</p>}
        <Campo label="Nome" largo title="È anche il nome dell'oggetto finito, se non ne scrivi un altro">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} /></Campo>
        <Campo label="Descrizione" largo><textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} /></Campo>
        <fieldset className="lv-campi ab-largo" disabled={fermo}>
          <label className="row small ab-largo"><input type="checkbox" checked={m.rielabora} onChange={(e) => set({ rielabora: e.target.checked })} /> Rielabora un oggetto che qualcuno ha già</label>
          {!m.rielabora && <div className="field ab-largo"><span className="label">Oggetto di base</span>
            <SceltaRicerca label="Oggetto di base" opzioni={opzioni(s.oggetti)} value={m.oggetto} disabled={fermo} placeholder="Scegli l'oggetto…" onChange={(oggetto) => set({ oggetto })} /></div>}
          <Campo label="Ambizione" title="Decide la difficoltà, la fatica e quanto possono pesare le promesse tutte insieme">
            <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
              <option value="">— scegli —</option>{s.rarita.map((r) => <option key={r.id} value={r.id}>{r.nome}</option>)}</select></Campo>
          {!m.rielabora && <Campo label="Quanti ne escono"><input className="input num" inputMode="numeric" value={m.quanti} onChange={(e) => set({ quanti: e.target.value })} /></Campo>}
          <Campo label="Livello richiesto" title="Vuoto = quello dell'oggetto di base">
            <input className="input num" inputMode="numeric" value={m.livello} placeholder="dalla base" onChange={(e) => set({ livello: e.target.value })} /></Campo>
          <RigheVoci legenda="Pezzi" title="Ogni pezzo è una promessa e si lavora per conto suo" voci={m.pezzi} set={(pezzi) => set({ pezzi })} max={20} aggiungi="＋ Pezzo"
                     scelte={opzioni(dati.pezzi.filter((p) => !p.archiviato || m.pezzi.includes(String(p.id))))} />
          <fieldset className="ab-largo ab-gruppo">
            <legend className="label" title="Nessuna riga = quelli dell'oggetto di base. Chiedere meno rende il lavoro più difficile">Requisiti dell'oggetto finito</legend>
            {m.requisiti.map((r, i) => (
              <div key={i} className="lv-riga">
                <select className="input" value={r.statistica_id} aria-label={`Statistica del requisito ${i + 1}`} onChange={(e) => requisito(i, { statistica_id: e.target.value })}>
                  <option value="">— statistica —</option>{s.statistiche.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}</select>
                <input className="input num" inputMode="decimal" value={r.valore} aria-label={`Valore del requisito ${i + 1}`} onChange={(e) => requisito(i, { valore: e.target.value })} />
                <Togli che={`il requisito ${i + 1}`} onClick={() => set({ requisiti: m.requisiti.filter((_, j) => j !== i) })} />
              </div>
            ))}
            <div className="row"><button type="button" className="btn" onClick={() => set({ requisiti: [...m.requisiti, { statistica_id: "", valore: "" }] })}>＋ Requisito</button></div>
          </fieldset>
          <RigheMateriali righe={m.materiali} set={(materiali) => set({ materiali })} oggetti={opzioni(s.oggetti)} title="Quelli della base: si consumano quando il lavoro si apre. Ogni pezzo ha i suoi" />
          <div className="field ab-largo"><span className="label">Deriva da</span>
            <SceltaRicerca label="Deriva da" opzioni={opzioni(dati.progetti.filter((p) => p.id !== progetto?.id))} value={m.deriva} disabled={fermo} vuota="nessuno" placeholder="nessuno" onChange={(deriva) => set({ deriva })} /></div>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Chi conosce questo progetto deve avere questo grado e questa classe per usarlo. Vuoti = chiunque lo conosca">Come ricetta</legend>
          <div className="lv-campi">
            <Campo label="Grado richiesto" title={progetto?.mestiere_nome ? `In «${progetto.mestiere_nome}», l'abilità del primo pezzo` : "Nell'abilità del primo pezzo"}>
              <input className="input num" inputMode="numeric" value={m.grado} placeholder={progetto?.grado_suggerito ? `consigliato ${progetto.grado_suggerito}` : "nessuno"} onChange={(e) => set({ grado: e.target.value })} /></Campo>
            <div className="field"><span className="label">Classe richiesta</span>
              <SceltaRicerca label="Classe richiesta" opzioni={opzioni(s.classi)} value={m.classe} vuota="nessuna" placeholder="nessuna" onChange={(classe) => set({ classe })} /></div>
            <Campo label="Qualità che ne esce"><select className="input" value={m.qualita} onChange={(e) => set({ qualita: e.target.value })}>
              <option value="">quella di base</option>{s.qualita.map((q) => <option key={q.id} value={q.id}>{q.nome}</option>)}</select></Campo>
            {!!progetto?.opere.length && !m.rielabora && <Campo label="Che cosa ne esce" title="Ogni copia fatta con la ricetta è questo oggetto"><select className="input" value={m.opera} onChange={(e) => set({ opera: e.target.value })}>
              <option value="">nasce la prossima volta</option>{progetto.opere.map((o) => <option key={o.id} value={o.id}>{o.nome}</option>)}</select></Campo>}
          </div>
        </fieldset>
        <Azioni esiste={!!progetto} archiviata={!!progetto?.archiviato} busy={busy} guasto={typeof corpo === "string" ? corpo : ""} errore={errore} sporco={bozza.sporco}
                onDuplica={progetto ? () => duplica(progetto.id) : undefined}
                onArchivia={() => { if (progetto) void fai(() => lavoroApi.modificaProgetto(progetto.id, { archiviato: !progetto.archiviato })); }} />
      </form>
    </Scheda>
  );
}
