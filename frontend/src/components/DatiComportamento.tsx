/* I pezzi dell'editor di un'abilità passiva che parlano di dati e di status:
   - D121, «il dato di un comportamento»: un comportamento che chiede un dato (i tipi di danno di una resistenza, le
     statistiche di «Statistica modificata») si sceglie **insieme** al suo dato, in un gesto. Il dato è una lista, con
     almeno un elemento; per la resistenza c'è anche «ogni tipo di danno», da scegliere apposta. Il danno a turno e
     il danno riflesso (D127, D128) chiedono il tipo del danno che infliggono, uno solo;
   - D120, «effetto aggiunto»: quando chi possiede la passiva applica uno status, l'istanza porta anche ciò che fa un
     altro status; non ciò che concede (D132: un avviso lo dice, se lo status aggiunto concede qualcosa);
   - D122, l'eccezione «si unisce comunque» che la passiva dà agli status applicati da chi la possiede.
   Nessuna regola qui: decide il server. */
import { useState } from "react";
import type { AggiuntaRiga, CatalogoAbilita, Dati, ElementoDato, EccezioneRiga, TipoDatoAbilita } from "../api/abilita";
import { conOgniTipo, datiRichiesti, ogniTipo, unSolo as unSoloDelServer, aggiungiDato, avvisiAggiunte, chiaveDato, conDato, togliDato } from "../lib/datiComportamento";

/** Il nome da mostrare di un elemento del dato. */
function nomeDato(cat: CatalogoAbilita, e: ElementoDato): string {
  if (e.tipo_danno != null) return e.tipo_danno === ogniTipo() ? "ogni tipo di danno" : cat.tipi_danno?.find((t) => t.rif === e.tipo_danno)?.nome ?? e.nome ?? e.tipo_danno;
  if (e.statistica_id != null) return cat.statistiche?.find((s) => s.id === e.statistica_id)?.nome ?? e.nome ?? `statistica ${e.statistica_id}`;
  if (e.status_id != null) return cat.status?.find((s) => s.id === e.status_id)?.nome ?? e.nome ?? `status ${e.status_id}`;
  if (e.abilita_id != null) return cat.abilita?.find((a) => a.id === e.abilita_id)?.nome ?? e.nome ?? `abilità ${e.abilita_id}`;
  if (e.campo != null) return `${cat.campi_visione?.find((c) => c.v === e.campo)?.nome ?? (e.campo || "tutto")} · ${cat.gradi_visione?.find((g) => g.v === e.grado)?.nome ?? e.grado}`;
  return cat.derivate?.find((d) => d.key === e.derivata)?.nome ?? e.nome ?? e.derivata ?? "";
}

/** D121: per ogni comportamento scelto che chiede un dato, la lista del suo dato. */
export function DatiComportamento({ cat, flags, dati, onChange, disabled, id = "dc" }: {
  cat: CatalogoAbilita; flags: string[]; dati: Dati; onChange: (d: Dati) => void; disabled?: boolean; id?: string;
}) {
  const richiesti = cat.dati_richiesti ?? datiRichiesti();
  const unSolo = cat.un_solo ?? unSoloDelServer();
  const nomi = Object.fromEntries((cat.flag ?? []).map((f) => [f.v, f.nome]));
  const voci = conDato(flags, richiesti);
  if (!voci.length) return null;
  return (
    <fieldset className="ab-largo ab-gruppo" title="Ciò su cui il comportamento agisce fa parte dell'abilità: «Resistenza al Fuoco» e «Resistenza al Gelo» sono due abilità. Almeno un elemento per comportamento">
      <legend className="label">Su che cosa agisce</legend>
      {voci.map((f) => (
        <RigaDato key={f} id={`${id}-${f}`} cat={cat} f={f} nome={nomi[f] ?? f} tipo={richiesti[f]} lista={dati[f] ?? []}
                  solo={unSolo.includes(f)} aggiungi={(e) => onChange(aggiungiDato(dati, f, e, unSolo))}
                  togli={(e) => onChange(togliDato(dati, f, e))} disabled={disabled} />
      ))}
    </fieldset>
  );
}

function RigaDato({ cat, f, nome, tipo, lista, solo, aggiungi, togli, disabled, id }: {
  cat: CatalogoAbilita; f: string; nome: string; tipo: TipoDatoAbilita | null; lista: ElementoDato[]; solo?: boolean;
  aggiungi: (e: ElementoDato) => void; togli: (e: ElementoDato) => void;
  disabled?: boolean; id: string;
}) {
  const [scelta, setScelta] = useState("");
  if (tipo == null) {
    return <p className="hint bad">«{nome}» chiede chi ha applicato l'effetto: lo sa solo uno status applicato da un'azione. Un'abilità passiva non lo può dire: descrivilo con uno status.</p>;
  }
  const opzioni: { v: string; nome: string; e: ElementoDato }[] = tipo === "tipo_danno"
    ? [...(conOgniTipo().includes(f) && !solo ? [{ v: `t:${ogniTipo()}`, nome: "Ogni tipo di danno (anche quelli futuri)", e: { tipo_danno: ogniTipo() } }] : []),
       ...(cat.tipi_danno ?? []).filter((t) => !t.archiviata).map((t) => ({ v: `t:${t.rif}`, nome: `${t.nome} · ${t.origine}`, e: { tipo_danno: t.rif } }))]
    : tipo === "status"  // D4, D41: l'immunità, agli status scelti e ai loro derivati
    ? (cat.status ?? []).filter((s) => !s.archiviata).map((s) => ({ v: `st:${s.id}`, nome: s.nome, e: { status_id: s.id } as ElementoDato }))
    : tipo === "visione"  // D372: percepire e celare, un campo della visione con il suo grado
    ? (cat.campi_visione ?? []).flatMap((c) => (cat.gradi_visione ?? []).map((g) => ({ v: `v:${c.v}:${g.v}`, nome: `${c.nome} · ${g.nome}`, e: { campo: c.v, grado: g.v } as ElementoDato })))
    : tipo === "abilita"  // D192: la portata, le abilità che raggiungono chi la possiede ovunque si trovi
    ? (cat.abilita ?? []).filter((a) => !a.archiviata).map((a) => ({ v: `a:${a.id}`, nome: a.nome, e: { abilita_id: a.id } as ElementoDato }))
    : [...(cat.statistiche ?? []).filter((s) => !s.archiviata).map((s) => ({ v: `s:${s.id}`, nome: s.nome, e: { statistica_id: s.id } as ElementoDato })),
       ...(cat.derivate ?? []).map((d) => ({ v: `d:${d.key}`, nome: `${d.nome} · derivata`, e: { derivata: d.key } as ElementoDato }))];
  const presi = new Set(lista.map((e) => (e.campo != null ? `v:${e.campo}:${e.grado}` : chiaveDato(e))));
  return (
    <div className="field">
      <label className="label" htmlFor={id}>{nome}</label>
      <div className="ab-chips">
        {lista.map((e) => (
          <span key={chiaveDato(e)} className="chip violet ab-chip">{nomeDato(cat, e)}
            <button type="button" className="btn ghost icon" disabled={disabled} aria-label={`Togli ${nomeDato(cat, e)}`} onClick={() => togli(e)}>✕</button>
          </span>
        ))}
        {!lista.length && <span className="hint bad">{solo ? "scegli il tipo del danno che infligge" : tipo === "tipo_danno" ? "scegli uno o più tipi di danno" : tipo === "status" ? "scegli uno o più status (vale anche per i loro derivati)" : tipo === "abilita" ? "scegli una o più abilità (vale anche per le loro specializzazioni)" : tipo === "visione" ? (f === "celare" ? "scegli i campi che cela e da che grado li vede chi guarda" : "scegli i campi che percepisce e con che grado") : "scegli una o più statistiche"}</span>}
      </div>
      <select className="input" id={id} value={scelta} disabled={disabled}
              title={solo ? "Un danno ha un tipo solo: quello scelto sostituisce il precedente. «puro» si sceglie apposta" : undefined}
              onChange={(ev) => { const o = opzioni.find((x) => x.v === ev.target.value); if (o) aggiungi(o.e); setScelta(""); }}>
        <option value="">{solo ? (lista.length ? "— cambia tipo —" : "— scegli il tipo —") : "— aggiungi —"}</option>
        {opzioni.filter((o) => !presi.has(o.v)).map((o) => <option key={o.v} value={o.v}>{o.nome}</option>)}
      </select>
    </div>
  );
}

/** D120, D122: ciò che la passiva dà agli status che applica chi la possiede. */
export function EffettiSuStatus({ cat, aggiunte, eccezioni, onAggiunte, onEccezioni, disabled }: {
  cat: CatalogoAbilita; aggiunte: AggiuntaRiga[]; eccezioni: EccezioneRiga[]; onAggiunte: (r: AggiuntaRiga[]) => void;
  onEccezioni: (r: EccezioneRiga[]) => void; disabled?: boolean;
}) {
  const scelte = (cat.status ?? []).filter((s) => !s.archiviata);
  const scegli = (v: number | null, set: (id: number | null) => void, label: string) => (
    <select className="input" value={v ?? ""} aria-label={label} disabled={disabled} onChange={(e) => set(e.target.value ? Number(e.target.value) : null)}>
      <option value="">{label}</option>
      {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
    </select>
  );
  const cambiaA = (i: number, p: Partial<AggiuntaRiga>) => onAggiunte(aggiunte.map((r, j) => (j === i ? { ...r, ...p } : r)));
  const cambiaE = (i: number, p: Partial<EccezioneRiga>) => onEccezioni(eccezioni.map((r, j) => (j === i ? { ...r, ...p } : r)));
  return (
    <>
      <fieldset className="ab-largo ab-gruppo" title="Quando chi possiede l'abilità applica il primo status (o un suo derivato), l'istanza porta anche ciò che fa da sé il secondo, con questa intensità (vuota = quella dell'istanza). Vale per chi porta lo status e finisce con lui. Vale con «Vale usando»">
        <legend className="label">Quando applica uno status, aggiunge</legend>
        {aggiunte.map((r, i) => (
          <div key={i} className="row">
            {scegli(r.status_id, (status_id) => cambiaA(i, { status_id }), "Quando applica")}
            {scegli(r.aggiunge_status_id, (aggiunge_status_id) => cambiaA(i, { aggiunge_status_id }), "Porta anche")}
            <input className="input num" inputMode="decimal" aria-label="Intensità" placeholder="dell'istanza" disabled={disabled}
                   value={r.valore == null ? "" : String(r.valore)}
                   onChange={(e) => cambiaA(i, { valore: e.target.value.trim() === "" ? null : Number(e.target.value.replace(",", ".")) })} />
            <button type="button" className="btn ghost icon" disabled={disabled} aria-label="Togli la riga" onClick={() => onAggiunte(aggiunte.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        {avvisiAggiunte(cat, aggiunte).map((a) => <p key={a} className="hint warn-t" role="status">{a}</p>)}
        <button type="button" className="btn ghost" disabled={disabled}
                onClick={() => onAggiunte([...aggiunte, { status_id: null, aggiunge_status_id: null, valore: null }])}>Aggiungi</button>
      </fieldset>
      <fieldset className="ab-largo ab-gruppo" title="Gli status che chi possiede l'abilità applica (lo status scelto e i suoi derivati) si uniscono comunque, anche dove il loro ramo dice «no», se la priorità è più alta (numero più basso) di quella della regola di ramo (1). A parità vince «no»">
        <legend className="label">Status che applica e che si uniscono comunque</legend>
        {eccezioni.map((r, i) => (
          <div key={i} className="row">
            {scegli(r.status_id, (status_id) => cambiaE(i, { status_id }), "Status")}
            <input className="input num" inputMode="numeric" aria-label="Priorità" disabled={disabled} value={String(r.priorita)}
                   onChange={(e) => cambiaE(i, { priorita: Number(e.target.value) })} />
            <button type="button" className="btn ghost icon" disabled={disabled} aria-label="Togli la riga" onClick={() => onEccezioni(eccezioni.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        <button type="button" className="btn ghost" disabled={disabled} onClick={() => onEccezioni([...eccezioni, { status_id: null, priorita: 0 }])}>Aggiungi</button>
      </fieldset>
    </>
  );
}
