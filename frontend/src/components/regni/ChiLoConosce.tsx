/* D595 — Chi conosce un luogo (solo il Master): «Ci è passato» lascia a chi lo ha visto il ricordo di com'è adesso, che
   non si aggiorna; «Rivela a…» gli dà un permesso, sempre aggiornato, o una notizia. */
import { useState } from "react";
import { luoghiApi } from "../../api/luoghi";
import type { Chi } from "../../api/ricordi";
import { gradiDi } from "../../lib/visione";
import { voc } from "../../lib/vocabolari";
import { RivelaA } from "../visione/RivelaA";
import { chiDa, SceltaChi, useAzione, type Dati } from "./Comuni";

/** Chi passa da un luogo ne vede tutto, e i numeri all'incirca: si cambia prima di dirlo. */
const PASSANDO: Record<string, number> = { "": 3, dove: 3, governo: 3, numeri: 2 };

export function ChiLoConosce({ luogo, dati }: { luogo: { id: number; nome: string }; dati: Dati }) {
  const { busy, run, toast } = useAzione();
  const [chi, setChi] = useState<string[]>([]);
  const [parti, setParti] = useState(PASSANDO);
  const nome = (k: string) => { const c = chiDa(k); return (c?.tipo === "pg" ? dati.pg : dati.npc).find((x) => x.id === c?.id)?.nome ?? k; };
  async function visto() {
    const ok = await run(async () => { await luoghiApi.visto(luogo.id, chi.map((k) => chiDa(k) as Chi), parti); return true; });
    if (ok) { toast("LUOGHI", [`${chi.map(nome).join(", ")}: ${chi.length > 1 ? "ricordano" : "ricorda"} «${luogo.nome}» com'è adesso.`]); setChi([]); }
  }
  return (
    <div className="stack">
      <p className="hint">Chi ci passa ricorda com'è adesso. Se poi cambia padrone e non lo viene a sapere, ricorda quello di prima.</p>
      <div className="mi-veloce">
        <SceltaChi dati={dati} tipi={["pg", "npc"]} value="" onChange={(k) => { if (k && !chi.includes(k)) setChi([...chi, k]); }} vuota="Chi ci è passato…" label="Chi ci è passato" disabled={busy} />
      </div>
      {chi.length > 0 && (
        <div className="mi-chips">
          {chi.map((k) => (
            <span key={k} className="chip">{nome(k)} <button type="button" className="btn ghost icon" aria-label={`Togli ${nome(k)}`} onClick={() => setChi(chi.filter((x) => x !== k))}>✕</button></span>
          ))}
        </div>
      )}
      {voc().visione.luogo.map((p) => (
        <label key={p.v} className="vi-campo">
          <span className="label">{p.nome}</span>
          <select className="input" value={parti[p.v] ?? 0} disabled={busy} onChange={(e) => setParti({ ...parti, [p.v]: Number(e.target.value) })}>
            {gradiDi("luogo", p.v).map((x) => <option key={x.g} value={x.g}>{x.nome}</option>)}
          </select>
        </label>
      ))}
      <div className="row">
        <button type="button" className="btn primary rg-mini" disabled={busy || !chi.length || !Object.values(parti).some(Boolean)} onClick={visto}>
          {chi.length > 1 ? "Ci sono passati" : "Ci è passato"}</button>
        <span className="spacer" />
        <RivelaA dato={{ tipo: "luogo", id: luogo.id, nome: luogo.nome }} />
      </div>
    </div>
  );
}
