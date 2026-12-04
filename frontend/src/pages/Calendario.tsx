/* Il calendario (D379, passo 4): Campagna → Calendario per il Master, Diario → Calendario per il giocatore. `?pg=`
   sceglie il PG con cui guardare (dal riquadro «Prossimamente» della plancia del PG). */
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { VistaCalendario } from "../components/calendario/Vista";

export function Calendario() {
  const { user } = useAuth();
  const [q] = useSearchParams();
  const pg = Number(q.get("pg"));
  return (
    <div className="cl-pagina">
      <VistaCalendario master={user?.role === "master"} pgIniziale={Number.isInteger(pg) && pg > 0 ? pg : null} />
    </div>
  );
}
