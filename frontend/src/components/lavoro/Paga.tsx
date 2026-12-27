/* Pagare chi ha aiutato (D656, D720): le monete passano subito, e il costo dell'opera le conta. Paga chi ha aperto il lavoro, finché il
   Master non ha confermato. Se chi incassa non ha tutto il resto, il server lo dice (409) e chi paga conferma (D615). */
import { useState } from "react";
import { ApiError } from "../../api/client";
import { lavoroApi, type LavoroEsito, type LavoroIntero } from "../../api/lavoro";
import { conferma } from "../../lib/conferma";
import { numero } from "../../lib/catalogo";
import { testoPaghe } from "../../lib/lavoro";
import { chiavePortatore, daChiave } from "../../lib/oggetti";
import type { RifPortatore } from "../../lib/portatori";

async function manda(id: number, a: RifPortatore | null, quanto: number): Promise<LavoroEsito> {
  try { return await lavoroApi.paga(id, a, quanto); } catch (e) {
    if (e instanceof ApiError && e.status === 409 && await conferma(`${e.message} Paghi lo stesso?`)) return lavoroApi.paga(id, a, quanto, true);
    throw e;
  }
}

export function Paga({ l, busy, fai }: { l: LavoroIntero; busy: boolean; fai: (fn: () => Promise<LavoroEsito>) => Promise<unknown> }) {
  const [a, setA] = useState("");
  const [quanto, setQuanto] = useState("");
  const q = numero(quanto);
  return (
    <div className="stack">
      {l.pagamenti.length > 0 && <p className="small">Ha pagato: {testoPaghe(l.pagamenti)} corone.</p>}
      {l.aiutanti && (
        <form className="lv-comandi" onSubmit={async (e) => { e.preventDefault(); if (q != null && q > 0) { if (await fai(() => manda(l.id, daChiave(a) ?? null, q))) setQuanto(""); } }}>
          <select className="input" aria-label="Chi pagare" value={a} onChange={(e) => setA(e.target.value)}>
            <option value="">Qualcuno fuori dal gioco</option>
            {l.aiutanti.map((x) => <option key={chiavePortatore(x)} value={chiavePortatore(x)}>{x.nome}</option>)}
          </select>
          <input className="input num" aria-label="Quante corone" inputMode="decimal" placeholder="corone" value={quanto} onChange={(e) => setQuanto(e.target.value)} />
          <button type="submit" className="btn" disabled={busy || !(q != null && q > 0)} title="Le monete passano subito ed entrano nel costo. Se il lavoro va male, la paga resta a chi l'ha avuta.">Paga</button>
        </form>
      )}
    </div>
  );
}
