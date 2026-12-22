/* D595 — I luoghi che un PG o un PNG conosce: di ognuno che cosa sa, e se lo vede adesso, l'ha visto o gliel'hanno detto.
   Si raccontano dai ricordi (Diario). Nessun disegno: la mappa come pagina è futura. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { luoghiApi, type LuogoNoto } from "../api/luoghi";
import type { Chi } from "../api/ricordi";
import { daDoveLuogo, filtraLuoghi, vociLuogo } from "../lib/luoghi";
import { InlineError, Loading } from "./Status";

export function Luoghi({ chi }: { chi: Chi }) {
  const [luoghi, setLuoghi] = useState<LuogoNoto[] | null>(null);
  const [q, setQ] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const { tipo, id } = chi;
  useEffect(() => {
    let vivo = true;
    setLuoghi(null);
    setErr(null);
    luoghiApi.di({ tipo, id }).then((x) => { if (vivo) setLuoghi(x); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [tipo, id]);
  const visibili = useMemo(() => filtraLuoghi(luoghi ?? [], q), [luoghi, q]);
  if (err) return <InlineError message={err} />;
  if (!luoghi) return <Loading />;
  if (!luoghi.length) return <p className="small muted">Non conosce ancora nessun luogo.</p>;
  return (
    <div className="stack">
      {luoghi.length > 8 && (
        <input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Cerca un luogo…" aria-label="Cerca un luogo" />
      )}
      {visibili.length === 0 && <p className="small muted">Nessun luogo con queste parole.</p>}
      <div className="stack scroll-y" style={{ maxHeight: "min(60vh, 480px)" }}>
        {visibili.map((l) => (
          <section key={l.id ?? `?${l.nome}`} className="stack" aria-label={l.nome}>
            <span><b>{l.nome}</b>{" "}{l.id == null && <span className="chip muted xs" title="Non sa di quale luogo si parlasse davvero">solo sentito dire</span>}</span>
            <ul className="lu-list">
              {vociLuogo(l).map((v, i) => (
                <li key={i}>
                  <span style={{ flex: 1, minWidth: 0 }}>
                    <span className="label">{v.campo_nome}</span> {v.testo || "Ne conosce il nome."}
                    <br /><span className="muted xs">{daDoveLuogo(v)}</span>
                  </span>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
