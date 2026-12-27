/* Che cosa produce e che cosa cerca un regno (D299) o un singolo luogo (D724): le stesse righe per tutti e due. */
import { vociDi, type Dati } from "./Comuni";

export interface VoceM { verso: "produce" | "cerca"; cosa: string; nota: string }
export type VoceMCorpo = { verso: "produce" | "cerca"; oggetto_id: number | null; categoria_id: number | null; nota: string };

export const vociDaRighe = (righe: { verso: "produce" | "cerca"; oggetto_id: number | null; categoria_id: number | null; nota: string }[]): VoceM[] =>
  righe.map((m) => ({ verso: m.verso, cosa: m.oggetto_id != null ? `o:${m.oggetto_id}` : `c:${m.categoria_id}`, nota: m.nota }));
export const vociCorpo = (voci: VoceM[]): VoceMCorpo[] => voci.map((v) => ({
  verso: v.verso, oggetto_id: v.cosa.startsWith("o:") ? Number(v.cosa.slice(2)) : null, categoria_id: v.cosa.startsWith("c:") ? Number(v.cosa.slice(2)) : null, nota: v.nota.trim(),
}));
export function erroreVoci(voci: VoceM[]): string {
  const i = voci.findIndex((v) => !v.cosa);
  return i >= 0 ? `Voce ${i + 1}: scegli un oggetto o una categoria.` : "";
}

export function VociMercato({ voci, setVoci, dati, busy, vuoto }: { voci: VoceM[]; setVoci: (v: VoceM[]) => void; dati: Dati; busy: boolean; vuoto: string }) {
  const oggetti = vociDi(dati, "oggetto"), categorie = vociDi(dati, "categoria_oggetto");
  const cv = (i: number, x: Partial<VoceM>) => setVoci(voci.map((v, j) => (j === i ? { ...v, ...x } : v)));
  return (
    <>
      {voci.length === 0 && <p className="small muted">{vuoto}</p>}
      {voci.map((v, i) => (
        <div key={i} className="rg-riga-mod">
          <select className="input rg-corto" aria-label="Verso" value={v.verso} disabled={busy} onChange={(e) => cv(i, { verso: e.target.value as VoceM["verso"] })}>
            <option value="produce">produce</option><option value="cerca">cerca</option>
          </select>
          <select className="input" aria-label="Oggetto o categoria" value={v.cosa} disabled={busy} onChange={(e) => cv(i, { cosa: e.target.value })}>
            <option value="" disabled>Oggetto o categoria…</option>
            <optgroup label="Categorie">{categorie.map((o) => <option key={o.id} value={`c:${o.id}`}>{o.nome}</option>)}</optgroup>
            <optgroup label="Oggetti">{oggetti.map((o) => <option key={o.id} value={`o:${o.id}`}>{o.nome}</option>)}</optgroup>
          </select>
          <input className="input" aria-label="Nota" placeholder="nota" maxLength={300} value={v.nota} disabled={busy} onChange={(e) => cv(i, { nota: e.target.value })} />
          <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" disabled={busy} onClick={() => setVoci(voci.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setVoci([...voci, { verso: "produce", cosa: "", nota: "" }])}>+ Voce</button></div>
    </>
  );
}
