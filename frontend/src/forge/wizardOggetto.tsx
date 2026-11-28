/* Forgia · gruppo "Mondo": Oggetto (oggetti, pacchetto C: D6, D163, D168).
   Il wizard crea una definizione del catalogo degli oggetti (Mondo → Catalogo → Oggetti), con gli stessi campi
   dell'editor: basta il nome, ogni altro campo vuoto vuol dire «non definito». Alla fine il Master può darne copie a
   un PG. Categorie, slot e statistiche si scelgono per id; nessuna categoria decide nulla (D159). Che cosa
   l'oggetto concede e il suo uso arrivano con il pacchetto B, nell'editor del catalogo. */
import { useState } from "react";
import type { Draft, ForgeMeta } from "../api/forge";
import type { SlotKey } from "../api/types";
import { cerca } from "../lib/catalogo";
import { albero, percorso, slotTesto } from "../lib/oggetti";
import {
  CheckF, DASH, GroupF, Lines, NameOr, NumF, PvRow, PvSec, PvText, PvWin, Ref, SelF, TextF, charOpts, filled, nf, useW,
  type WizardDef,
} from "./engine";
import "../styles/oggetti.css";

const vuoti = (meta: ForgeMeta) => meta.oggetti ?? { categorie: [], slot: [], statistiche: [], quantita_max: 1e9, copie_max: 100 };

/** Le categorie, ad albero, con una casella per ognuna; cercando, l'elenco piatto con il percorso. */
function ScegliCategorie() {
  const x = useW();
  const o = vuoti(x.meta);
  const [testo, setTesto] = useState("");
  const scelte: number[] = (x.d.categorie as number[]) ?? [];
  const per = (id: number) => o.categorie.find((c) => c.id === id);
  const voci = testo.trim()
    ? cerca(o.categorie.map((c) => ({ ...c, alias: [] })), testo, false).map((c) => ({ cat: c, livello: 0, chiave: String(c.id) }))
    : albero(o.categorie);
  const cambia = (id: number, on: boolean) => x.set("categorie", on ? [...scelte, id] : scelte.filter((c) => c !== id));
  return (
    <GroupF label={`Categorie · ${scelte.length ? scelte.map((c) => per(c)?.nome ?? c).join(", ") : "nessuna"}`}>
      <input className="input" type="search" value={testo} placeholder="Cerca una categoria" aria-label="Cerca una categoria" onChange={(e) => setTesto(e.target.value)} />
      <ul className="ogg-righe scroll-y" style={{ "--scroll-max": "220px" } as React.CSSProperties} aria-label="Categorie del catalogo">
        {voci.map((r) => (
          <li key={r.chiave} className="ogg-riga" style={{ paddingLeft: 4 + r.livello * 16 }} title={percorso(r.cat.id, o.categorie)}>
            <label className="wz-check"><input type="checkbox" checked={scelte.includes(r.cat.id)} onChange={(e) => cambia(r.cat.id, e.target.checked)} />
              <span>{r.cat.nome}</span></label>
          </li>
        ))}
        {!voci.length && <li className="small muted">{o.categorie.length ? "Nessuna categoria corrisponde." : "Nessuna categoria nel catalogo."}</li>}
      </ul>
      <span className="hint">Classificano soltanto (D159); anche più d'una (D160). Nessuna = non classificato.</span>
    </GroupF>
  );
}

/** Le alternative di slot: ciascuna l'insieme di slot che l'oggetto occupa tutti insieme (scelta 3010). */
function ScegliSlot() {
  const x = useW();
  const o = vuoti(x.meta);
  const alt: SlotKey[][] = (x.d.slot as SlotKey[][]) ?? [];
  const metti = (i: number, k: SlotKey, on: boolean) => x.upd((d) => {
    const a = (d.slot as SlotKey[][])[i];
    (d.slot as SlotKey[][])[i] = on ? [...a, k] : a.filter((s) => s !== k);
  });
  return (
    <GroupF label={`Slot · ${alt.some((a) => a.length) ? slotTesto(alt.filter((a) => a.length), o.slot) : "non si indossa"}`}>
      <Lines items={alt} what="l'alternativa" onRemove={(i) => x.upd((d) => { (d.slot as SlotKey[][]).splice(i, 1); })} render={(a, i) => (
        <div className="stack" style={{ minWidth: 0 }}>
          <span className="xs muted">Alternativa {i + 1}</span>
          <div className="wz-picks">
            {o.slot.map((s) => (
              <button key={s.key} type="button" className="pick" aria-pressed={a.includes(s.key)} title={s.key} onClick={() => metti(i, s.key, !a.includes(s.key))}>
                <span>{s.label}</span>
              </button>
            ))}
          </div>
        </div>
      )} />
      <div className="row">
        <button type="button" className="btn" disabled={alt.length >= o.slot.length} onClick={() => x.upd((d) => { d.slot = [...((d.slot as SlotKey[][]) ?? []), []]; })}>＋ Alternativa di slot</button>
      </div>
      <span className="hint">Un anello: due alternative di uno slot (Anello, Anello). A due mani: un'alternativa con le due mani. Nessuna alternativa = non si indossa.</span>
    </GroupF>
  );
}

function Requisiti() {
  const x = useW();
  const o = vuoti(x.meta);
  const righe = (x.d.requisiti as { statistica_id: string; valore: string }[]) ?? [];
  const metti = (i: number, k: "statistica_id" | "valore", v: string) => x.upd((d) => { d.requisiti[i][k] = v; });
  return (
    <GroupF label="Requisiti sulle statistiche">
      <Lines items={righe} what="il requisito" onRemove={(i) => x.upd((d) => { d.requisiti.splice(i, 1); })} render={(r, i) => (
        <div className="row" style={{ minWidth: 0, flex: 1 }}>
          <select className="input" value={r.statistica_id} aria-label={`Statistica del requisito ${i + 1}`} onChange={(e) => metti(i, "statistica_id", e.target.value)}>
            <option value="">— statistica —</option>
            {o.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
          </select>
          <input className="input num" inputMode="decimal" value={r.valore} placeholder="minimo" aria-label={`Valore minimo del requisito ${i + 1}`}
                 onChange={(e) => metti(i, "valore", e.target.value)} />
        </div>
      )} />
      <div className="row"><button type="button" className="btn" onClick={() => x.upd((d) => { d.requisiti = [...(d.requisiti ?? []), { statistica_id: "", valore: "" }]; })}>＋ Requisito</button></div>
      <span className="hint">Si calcolano e si mostrano; non vietano (D10, D30).</span>
    </GroupF>
  );
}

const fresh = (): Draft => ({
  name: "", desc: "", alias: "", categorie: [], slot: [], livello: "", requisiti: [], valore: "", peso: "", durabilita: "",
  impilabile: false, assignTo: "", qty: 1,
});

export const oggetto: WizardDef = {
  id: "oggetto", kind: "items", group: "Mondo", title: "Oggetto",
  desc: "Una voce del catalogo degli oggetti: basta il nome. Se vuoi, alla fine ne dai copie a un PG.",
  heading: "Nuovo oggetto",
  intro: "L'oggetto nasce nel catalogo (Mondo → Catalogo → Oggetti): le copie dei personaggi lo indicano per id e lo seguono. Un campo vuoto vuol dire «non definito». Ciò che concede e il suo uso si scriveranno nell'editor del catalogo.",
  fresh,
  saveLabel: ({ d }) => (filled(d.assignTo) ? "Crea e dai al PG" : "Crea nel catalogo"),
  steps: [
    { render: () => <>
      <TextF path="name" label="Nome" req max={120} hint="Unico nel catalogo degli oggetti: se lo cambi poi, le copie lo seguono." />
      <TextF path="desc" label="Descrizione" area rows={2} max={4000} />
      <TextF path="alias" label="Altri nomi" ph="separati da una virgola" hint="Con questi lo si trova cercando." />
      <ScegliCategorie />
    </> },
    { render: () => <>
      <ScegliSlot />
      <NumF path="livello" label="Livello richiesto" min={1} ph="nessuno" hint="Vuoto = nessun requisito di livello." />
      <Requisiti />
    </> },
    { render: () => <>
      <div className="wz-grid2">
        <NumF path="valore" label="Valore (corone) · non ancora usato" min={0} step={0.01} ph="non definito"
              hint="Contratto: si scrive, il programma non lo legge ancora (D161)." />
        <NumF path="peso" label="Peso (kg)" min={0} step={0.01} ph="non definito" hint="Dato mostrato; il carico arriva dopo (D167)." />
      </div>
      <NumF path="durabilita" label="Durabilità massima" min={1} ph="non definita" hint="Le copie nuove partono da qui (D167)." />
      <CheckF path="impilabile" label="Si impila" hint="Le copie dello stesso portatore stanno in una sola istanza con la quantità (frecce, monete)." />
    </> },
    { render: ({ meta, d }) => <>
      <SelF path="assignTo" label="Dai copie a un PG (facoltativo)" opts={charOpts(meta, "Nessuno: solo nel catalogo")} />
      {filled(d.assignTo) && <NumF path="qty" label="Quantità" min={1} max={d.impilabile ? vuoti(meta).quantita_max : vuoti(meta).copie_max}
        hint={d.impilabile ? "Si impila: vanno nella pila che ha già." : `Non si impila: una copia per unità, al più ${vuoti(meta).copie_max} per volta.`} />}
      <Ref>Dopo, le copie si danno, si spostano e si tolgono dalla plancia, dall'archivio dei PNG, dalla scheda o dal catalogo.</Ref>
    </> },
  ],
  preview: ({ d, c, meta }) => {
    const o = vuoti(meta);
    const cats = ((d.categorie as number[]) ?? []).map((id) => percorso(id, o.categorie)).filter(Boolean);
    const slot = (c.slot as SlotKey[][] | undefined) ?? [];
    const req = (c.requisiti as { statistica_id: number; valore: number }[] | undefined) ?? [];
    const reqTxt = [filled(d.livello) ? `Livello ${d.livello}` : "",
      ...req.map((r) => `${o.statistiche.find((s) => s.id === r.statistica_id)?.codice ?? "?"} ${nf(r.valore)}`)].filter(Boolean).join(" · ");
    const ch = c.char as { name: string } | null | undefined;
    return (
      <PvWin tag="OGGETTO" head={<NameOr s={d.name} ph="Oggetto senza nome" />}>
        <PvText label="Descrizione" text={d.desc} />
        <PvRow label="Categorie" tip={cats.length ? cats.join("\n") : undefined}>{cats.length ? `${cats.length}` : DASH}</PvRow>
        <PvRow label="Si indossa">{slot.length ? slotTesto(slot, o.slot) : DASH}</PvRow>
        <PvRow label="Requisiti">{reqTxt || DASH}</PvRow>
        <PvSec label="Dati" />
        <PvRow label="Valore" tip="Non ancora usato dal programma (D161)">{filled(d.valore) ? `${nf(d.valore)} corone` : DASH}</PvRow>
        <PvRow label="Peso">{filled(d.peso) ? `${nf(d.peso)} kg` : DASH}</PvRow>
        <PvRow label="Durabilità">{filled(d.durabilita) ? String(d.durabilita) : DASH}</PvRow>
        <PvRow label="Si impila">{d.impilabile ? "sì" : "no"}</PvRow>
        <PvSec label="Assegna" />
        <PvRow label="A">{ch ? `${ch.name} ×${c.qty ?? "?"}` : DASH}</PvRow>
      </PvWin>
    );
  },
};
