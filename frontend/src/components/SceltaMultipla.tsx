import { useId, useState } from "react";

/** Scegliere più righe di un elenco del Master e cambiare un campo per tutte (D495). Il cambio è tutto o niente
 *  e lascia un evento solo dove c'è una storia: lo decide il server; qui ci sono le caselle e la barra.
 *  Le righe si riconoscono da una chiave (l'id, o «pg:3» per un membro). */

export interface CampoInBlocco {
  chiave: string;
  etichetta: string;
  /** I valori fra cui scegliere; con `testo` il valore si scrive (i valori diventano suggerimenti). */
  valori: { valore: string; etichetta: string; corpo: unknown }[];
  testo?: { segnaposto: string };
}

type Chiave = string | number;

export function useScelta<K extends Chiave = number>() {
  const [scelti, setScelti] = useState<Set<K>>(new Set());
  return {
    scelti,
    ha: (id: K) => scelti.has(id),
    alterna: (id: K) => setScelti((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; }),
    imposta: (ids: K[]) => setScelti(new Set(ids)),
    nessuno: () => setScelti(new Set()),
  };
}
export type Scelta<K extends Chiave = number> = ReturnType<typeof useScelta<K>>;

/** La casella «tutti» in testa all'elenco: sceglie o toglie tutte le righe visibili. */
export function CasellaTutti<K extends Chiave>({ s, ids }: { s: Scelta<K>; ids: K[] }) {
  const tutti = ids.length > 0 && ids.every((id) => s.ha(id));
  const qualcuno = ids.some((id) => s.ha(id));
  return (
    <label className="sm-tutti small" title="Scegli tutte le righe dell'elenco, per cambiarle insieme">
      <input type="checkbox" checked={tutti} ref={(el) => { if (el) el.indeterminate = qualcuno && !tutti; }}
        onChange={() => s.imposta(tutti ? [] : ids)} /> tutti
    </label>
  );
}

export function Casella<K extends Chiave>({ s, id, nome }: { s: Scelta<K>; id: K; nome: string }) {
  return <input type="checkbox" className="sm-casella" checked={s.ha(id)} aria-label={`Scegli ${nome}`}
    onClick={(e) => e.stopPropagation()} onChange={() => s.alterna(id)} />;
}

/** Con almeno una riga scelta: «Cambia [campo] in [valore] per N righe». */
export function BarraBlocco<K extends Chiave>({ s, campi, busy, onApplica }: {
  s: Scelta<K>; campi: CampoInBlocco[]; busy: boolean; onApplica: (ids: K[], campi: Record<string, unknown>) => Promise<boolean>;
}) {
  const [campo, setCampo] = useState(campi[0]?.chiave ?? "");
  const [valore, setValore] = useState("");
  const lista = useId();
  const n = s.scelti.size;
  if (n === 0) return null;
  const c = campi.find((x) => x.chiave === campo) ?? campi[0];
  const corpo = c.testo ? valore.trim() : c.valori.find((x) => x.valore === valore)?.corpo;
  const pronto = c.testo ? true : corpo !== undefined;
  return (
    <div className="row barra-salva sm-barra" role="region" aria-label="Cambio in blocco">
      <span className="small"><b>{n}</b> {n === 1 ? "riga scelta" : "righe scelte"}</span>
      <span className="small">Cambia</span>
      {campi.length > 1
        ? <select className="input sm-sel" value={c.chiave} aria-label="Campo da cambiare" onChange={(e) => { setCampo(e.target.value); setValore(""); }}>
            {campi.map((x) => <option key={x.chiave} value={x.chiave}>{x.etichetta}</option>)}
          </select>
        : <b className="small">{c.etichetta}</b>}
      <span className="small">in</span>
      {c.testo
        ? <>
            <input className="input sm-sel" list={lista} value={valore} placeholder={c.testo.segnaposto} aria-label="Nuovo valore" maxLength={200}
              onChange={(e) => setValore(e.target.value)} />
            <datalist id={lista}>{c.valori.map((x) => <option key={x.valore} value={x.etichetta} />)}</datalist>
          </>
        : <select className="input sm-sel" value={valore} aria-label="Nuovo valore" onChange={(e) => setValore(e.target.value)}>
            <option value="">— scegli —</option>
            {c.valori.map((x) => <option key={x.valore} value={x.valore}>{x.etichetta}</option>)}
          </select>}
      <span className="spacer" />
      <button type="button" className="btn ghost" disabled={busy} onClick={s.nessuno}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !pronto}
        title="Tutto o niente: se una riga è rifiutata non ne cambia nessuna"
        onClick={async () => { if (pronto && await onApplica([...s.scelti], { [c.chiave]: corpo })) { s.nessuno(); setValore(""); } }}>
        Applica a {n}
      </button>
    </div>
  );
}
