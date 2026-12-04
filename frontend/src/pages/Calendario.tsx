/* Il calendario (D379, passo 4): Campagna → Calendario per il Master, Diario → Calendario per il giocatore. `?pg=`
   sceglie il PG con cui guardare (dal riquadro «Prossimamente» della plancia del PG). Il Master ha anche le porzioni
   e il loro confronto (D387, passo 6): `?vista=porzioni`. */
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Porzioni } from "../components/calendario/Porzioni";
import { VistaCalendario } from "../components/calendario/Vista";

export function Calendario() {
  const { user } = useAuth();
  const [q, setQ] = useSearchParams();
  const pg = Number(q.get("pg"));
  const master = user?.role === "master";
  const porzioni = master && q.get("vista") === "porzioni";
  const vai = (v: string | null) => setQ((x) => { const n = new URLSearchParams(x); if (v) n.set("vista", v); else n.delete("vista"); return n; });
  return (
    <div className="cl-pagina">
      {master && (
        <div className="cl-modi" role="tablist" aria-label="Calendario o porzioni">
          <button type="button" role="tab" aria-selected={!porzioni} className={`btn${!porzioni ? " on" : ""}`} onClick={() => vai(null)}>Calendario</button>
          <button type="button" role="tab" aria-selected={porzioni} className={`btn${porzioni ? " on" : ""}`} onClick={() => vai("porzioni")}
            title="Periodi del calendario con un filtro, per vedere che cosa è successo e confrontarli">Porzioni</button>
        </div>
      )}
      {porzioni ? <Porzioni /> : <VistaCalendario master={master} pgIniziale={Number.isInteger(pg) && pg > 0 ? pg : null} />}
    </div>
  );
}
