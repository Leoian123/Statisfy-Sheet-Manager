/* D508 — Le persone dopo il tavolo: gli altri nomi di un PNG (ognuno si rivela come un dato), nell'archivio
   del Master. Gli status addosso (In custodia, In arresto, Fuggito… dal catalogo) sono in components/StatusAddosso.tsx. */
import { useState } from "react";
import { pngApi } from "../../api/png";
import type { Npc } from "../../api/types";
import { RivelaA } from "../visione/RivelaA";

type Fai = <T>(f: () => Promise<T>, ok?: (r: T) => void) => Promise<void>;

/** Gli altri nomi: il giocatore vede «ultimo rivelato (gli altri)», il Master tutti. Un nome parte nascosto. */
export function AliasPng({ n, busy, onCambio, fai }: { n: Npc; busy: boolean; onCambio: (x: Npc) => void; fai: Fai }) {
  const [nome, setNome] = useState("");
  const alias = n.alias ?? [];
  const aggiungi = () => {
    const v = nome.trim();
    if (!v) return;
    void fai(() => pngApi.aggiungiAlias(n.id, v), (r) => { onCambio(r.npc); setNome(""); });
  };
  return (
    <div className="stack">
      <span className="label" title="Ogni nome si rivela come un dato: il giocatore vede per primo l'ultimo che ha scoperto, gli altri fra parentesi (D508)">Altri nomi</span>
      {alias.length > 0 && (
        <ul className="lu-list">
          {alias.map((a) => (
            <li key={a.id} className="row">
              <span style={{ flex: 1 }}>{a.nome}</span>
              <RivelaA dato={{ tipo: "alias", id: a.id, nome: `${a.nome}, altro nome di ${n.name}` }} className="btn ghost" />
              <button type="button" className="btn ghost" disabled={busy} aria-label={`Togli ${a.nome}`}
                onClick={() => void fai(() => pngApi.togliAlias(a.id), (r) => onCambio(r.npc))}>×</button>
            </li>
          ))}
        </ul>
      )}
      <div className="row">
        <input className="input" maxLength={100} value={nome} placeholder="Un altro nome (es. Merrow)" aria-label={`Altro nome di ${n.name}`}
          onChange={(e) => setNome(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); aggiungi(); } }} />
        <button type="button" className="btn" disabled={busy || !nome.trim()} onClick={aggiungi}>Aggiungi</button>
      </div>
    </div>
  );
}
