/* I campi di un pezzo, di un progetto e di una ricetta (D645, D670): gli stessi nel catalogo del Master, nella proposta di un
   giocatore e quando il Master la ritocca. Con `parole` scrive un giocatore: difficoltà e difetto non si vedono, perché li
   decide il Master, e ciò che resta vuoto lo sceglie lui. */
import type { ReactNode } from "react";
import type { ProgettoDef, SezPezzi } from "../../api/lavoro";
import { conStatistica, senzaValore, type BozzaPezzo, type BozzaProgetto, type BozzaRicetta, type CosaPezzo, type RigaEffetto } from "../../lib/lavoro";
import { voc } from "../../lib/vocabolari";
import { Campo } from "../catalogo/Comuni";
import { SceltaRicerca, type Crea } from "../SceltaRicerca";
import { RigheMateriali, RigheVoci, Togli, opzioni } from "./Righe";
import "../../styles/abilita.css";
import "../../styles/lavoro.css";

type Voci = { id: number; nome: string }[];
/** Fra che cosa si sceglie: tutto il catalogo per il Master, ciò che il personaggio conosce o ha per un giocatore. */
export interface ScelteCampi {
  abilita: Voci; statistiche: Voci; oggetti: Voci; passive?: Voci;
  /** D716: gli status che un pezzo può togliere, e le categorie di oggetti che un progetto rielabora */
  stati: Voci; categorie: Voci;
  /** le abilità che un pezzo può dare, se non sono le stesse con cui si fa */
  concede?: Voci;
  /** D692: ciò che si può nominare anche se il catalogo non ce l'ha */
  crea?: { mestiere: Crea; passiva: Crea; attiva: Crea; oggetto: Crea };
}
const AL_MASTER = "la sceglie il Master";

export function CampiPezzo({ m, set, scelte: s, fermo = false, parole = false }: {
  m: BozzaPezzo; set: (p: Partial<BozzaPezzo>) => void; scelte: ScelteCampi; fermo?: boolean; parole?: boolean;
}) {
  const effetto = (i: number, p: Partial<RigaEffetto>) => set({ effetti: m.effetti.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  return (
    <>
      <div className="field"><span className="label">Si fa con</span>
        <SceltaRicerca label="Abilità con cui si fa" opzioni={opzioni(s.abilita)} value={m.abilita} disabled={fermo} vuota={parole ? AL_MASTER : undefined}
                       placeholder={parole ? AL_MASTER : "Scegli l'abilità…"} crea={s.crea?.mestiere} onChange={(abilita) => set({ abilita })} /></div>
      <Campo label="Statistica"><select className="input" value={m.statistica} onChange={(e) => set({ statistica: e.target.value })}>
        <option value="">{parole ? AL_MASTER : "— scegli —"}</option>{s.statistiche.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}</select></Campo>
      {!parole && <Campo label="Difficoltà" title="Vuota = la dice la forza di tutte le promesse insieme">
        <input className="input num" inputMode="decimal" value={m.difficolta} placeholder="dalla forza" onChange={(e) => set({ difficolta: e.target.value })} /></Campo>}
      {!parole && <div className="field" title="La passiva che di solito resta se il pezzo riesce male. La conferma il Master"><span className="label">Difetto tipico</span>
        <SceltaRicerca label="Difetto tipico" opzioni={opzioni(s.passive ?? [])} value={m.difetto} disabled={fermo} vuota="nessuno" placeholder="nessuno" crea={s.crea?.passiva} onChange={(difetto) => set({ difetto })} /></div>}
      <RigheVoci legenda="Altre abilità che aiutano" title="Ciò che chi lavora sa di altri mestieri e serve qui" voci={m.ausiliarie} max={3}
                 set={(ausiliarie) => set({ ausiliarie })} scelte={opzioni(s.abilita).filter((o) => o.value !== m.abilita)} aggiungi="＋ Abilità" crea={s.crea?.mestiere} />
      <fieldset className="ab-largo ab-gruppo">
        <legend className="label" title="Un valore vuoto lo dice la potenza del pezzo: bravura, statistica e qualità di chi lo fa. Al massimo uno">Che cosa cambia nell'oggetto</legend>
        {m.effetti.map((e, i) => (
          <div key={i} className="lv-effetto">
            <select className="input" value={e.cosa} aria-label={`Che cosa cambia ${i + 1}`} onChange={(x) => effetto(i, { cosa: x.target.value as CosaPezzo, rif: "" })}>
              {voc().lavoro.effetti.map((x) => <option key={x.v} value={x.v}>{x.nome}</option>)}</select>
            <Togli che={`la riga ${i + 1}`} onClick={() => set({ effetti: m.effetti.filter((_, j) => j !== i) })} />
            {(conStatistica(e.cosa) || e.cosa === "abilita") && (
              <SceltaRicerca label={conStatistica(e.cosa) ? "Statistica" : "Abilità che dà"} opzioni={opzioni(conStatistica(e.cosa) ? s.statistiche : s.concede ?? s.abilita)} value={e.rif}
                             disabled={fermo} crea={!conStatistica(e.cosa) && s.crea ? [s.crea.passiva, s.crea.attiva] : undefined} onChange={(rif) => effetto(i, { rif })} />)}
            {e.cosa === "toglie" && <SceltaRicerca label="Status da togliere" opzioni={opzioni(s.stati)} value={e.rif} disabled={fermo} placeholder="Quale status…" onChange={(rif) => effetto(i, { rif })} />}
            {!senzaValore(e.cosa) && <input className="input num" inputMode="decimal" value={e.valore} aria-label="Valore" placeholder={{ requisito: "valore", alleggerisce: "% in meno" }[e.cosa as string] ?? "dalla potenza"}
                                            title={e.cosa === "alleggerisce" ? "Quanto toglie al requisito dell'oggetto, su cento. Se l'oggetto non lo chiede, non cambia niente" : undefined}
                                            onChange={(x) => effetto(i, { valore: x.target.value })} />}
          </div>
        ))}
        <div className="row"><button type="button" className="btn" onClick={() => set({ effetti: [...m.effetti, { cosa: "danno", rif: "", valore: "" }] })}>＋ Cambia</button></div>
      </fieldset>
      <RigheMateriali righe={m.materiali} set={(materiali) => set({ materiali })} oggetti={opzioni(s.oggetti)} crea={s.crea?.oggetto} title="Si consumano quando si comincia il pezzo. Se va perso, sono persi anche loro" />
    </>
  );
}

/** `children` = i pezzi, nel posto che hanno nel modulo. */
export function CampiProgetto({ m, set, scelte: s, fermo = false, parole = false, children }: {
  m: BozzaProgetto; set: (p: Partial<BozzaProgetto>) => void; scelte: ScelteCampi; fermo?: boolean; parole?: boolean; children?: ReactNode;
}) {
  const requisito = (i: number, p: Partial<BozzaProgetto["requisiti"][number]>) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  return (
    <>
      <label className="row small ab-largo"><input type="checkbox" checked={m.rielabora} onChange={(e) => set({ rielabora: e.target.checked })} /> {parole ? "Rielabora un oggetto che hai già" : "Rielabora un oggetto che qualcuno ha già"}</label>
      {!m.rielabora && <div className="field ab-largo"><span className="label">Oggetto di base</span>
        <SceltaRicerca label="Oggetto di base" opzioni={opzioni(s.oggetti)} value={m.oggetto} disabled={fermo} vuota={parole ? "lo sceglie il Master" : undefined}
                       placeholder={parole ? "lo sceglie il Master" : "Scegli l'oggetto…"} crea={s.crea?.oggetto} onChange={(oggetto) => set({ oggetto })} /></div>}
      {m.rielabora && <div className="field ab-largo"><span className="label" title="Vale per ogni oggetto di questa categoria, e di quelle sotto">Quali oggetti</span>
        <SceltaRicerca label="Categoria di oggetti" opzioni={opzioni(s.categorie)} value={m.categoria} disabled={fermo} vuota="qualunque oggetto" placeholder="qualunque oggetto" onChange={(categoria) => set({ categoria })} /></div>}
      {!m.rielabora && <Campo label="Quanti ne escono"><input className="input num" inputMode="numeric" value={m.quanti} onChange={(e) => set({ quanti: e.target.value })} /></Campo>}
      <Campo label="Livello richiesto" title="Vuoto = quello dell'oggetto di base">
        <input className="input num" inputMode="numeric" value={m.livello} placeholder="dalla base" onChange={(e) => set({ livello: e.target.value })} /></Campo>
      {children}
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
      <RigheMateriali righe={m.materiali} set={(materiali) => set({ materiali })} oggetti={opzioni(s.oggetti)} crea={s.crea?.oggetto} title="Quelli della base: si consumano quando il lavoro si apre. Ogni pezzo ha i suoi" />
    </>
  );
}

export function CampiRicetta({ m, set, scelte: s, progetto }: {
  m: BozzaRicetta; set: (p: Partial<BozzaRicetta>) => void; scelte: SezPezzi["scelte"]; progetto: ProgettoDef | null;
}) {
  return (
    <fieldset className="ab-largo ab-gruppo">
      <legend className="label" title="Chi conosce questo progetto deve avere questo grado e questa classe per usarlo. Vuoti = chiunque lo conosca">Come ricetta</legend>
      <div className="lv-campi">
        <Campo label="Grado richiesto" title={progetto?.mestiere_nome ? `In «${progetto.mestiere_nome}», l'abilità del primo pezzo` : "Nell'abilità del primo pezzo"}>
          <input className="input num" inputMode="numeric" value={m.grado} placeholder={progetto?.grado_suggerito ? `consigliato ${progetto.grado_suggerito}` : "nessuno"} onChange={(e) => set({ grado: e.target.value })} /></Campo>
        <div className="field"><span className="label">Classe richiesta</span>
          <SceltaRicerca label="Classe richiesta" opzioni={opzioni(s.classi)} value={m.classe} vuota="nessuna" placeholder="nessuna" onChange={(classe) => set({ classe })} /></div>
        <Campo label="Qualità che ne esce"><select className="input" value={m.qualita} onChange={(e) => set({ qualita: e.target.value })}>
          <option value="">quella di base</option>{s.qualita.map((q) => <option key={q.id} value={q.id}>{q.nome}</option>)}</select></Campo>
        {!!progetto?.opere.length && progetto.oggetto_id != null && <Campo label="Che cosa ne esce" title="Ogni copia fatta con la ricetta è questo oggetto"><select className="input" value={m.opera} onChange={(e) => set({ opera: e.target.value })}>
          <option value="">nasce la prossima volta</option>{progetto.opere.map((o) => <option key={o.id} value={o.id}>{o.nome}</option>)}</select></Campo>}
      </div>
    </fieldset>
  );
}
