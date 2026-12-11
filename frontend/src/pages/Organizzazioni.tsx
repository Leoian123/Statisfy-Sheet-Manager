/* Le organizzazioni di un personaggio (D330, D531): la pagina del giocatore. Il PG è quello scelto (?pg=), altrimenti
   quello corrente; il Master che «guarda come» un PG guarda con lui. Che cosa il giocatore sa lo decide il server. */
import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { LeMieOrganizzazioni } from "../components/organizzazioniGiocatore/Organizzazioni";
import { SysMsg } from "../components/Status";
import { useCurrentCharId } from "../layout/AppShell";
import { impostaGuardaCome, useGuardaCome } from "../lib/guardaCome";
import { idDaQuery } from "../lib/regni";
import "../styles/regni.css";

export function Organizzazioni() {
  const { user } = useAuth();
  const { chars } = useAppData();
  const [params, setParams] = useSearchParams();
  const current = useCurrentCharId();
  const isMaster = user?.role === "master";
  const propri = useMemo(() => (chars ?? []).filter((c) => isMaster || c.owner_id === user?.id), [chars, isMaster, user?.id]);
  const guarda = useGuardaCome(isMaster);
  const pgId = guarda ?? idDaQuery(params.get("pg")) ?? current;
  const scegli = (id: number) => {
    if (guarda != null) { impostaGuardaCome(id); return; }
    const p = new URLSearchParams(params);
    p.set("pg", String(id));
    setParams(p, { replace: true });
  };
  if (pgId == null) return <SysMsg lines={["Non hai ancora un personaggio."]} />;
  return (
    <div className="rg-root">
      {propri.length > 1 && (
        <label className="rg-pick">
          <span className="sh-sr">Personaggio</span>
          <select className="input" value={pgId} onChange={(e) => scegli(Number(e.target.value))}>
            {!propri.some((c) => c.id === pgId) && <option value={pgId}>PG #{pgId}</option>}
            {propri.map((c) => <option key={c.id} value={c.id}>{c.name}{isMaster ? ` · ${c.owner_name}` : ""}</option>)}
          </select>
        </label>
      )}
      <LeMieOrganizzazioni key={pgId} pgId={pgId} nome={propri.find((c) => c.id === pgId)?.name ?? `PG #${pgId}`} />
    </div>
  );
}
