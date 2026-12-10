/* Avviso «scontro in corso» per le plance: link alla plancia di scontro e, se tocca a te, lo dice. */
import { useCallback, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { battleApi, type Battle } from "../../api/scontri";
import { usePolling } from "../../lib/usePolling";
import "../../styles/combat.css";

/** `onRound` (D503): il round dello scontro in corso in cui il PG `charId` combatte, o null se non ce n'è uno: la
    plancia lo mostra al posto del suo contatore di turni, che fuori da uno scontro non si legge come tale. */
export function BattleBanner({ charId, onRound }: { charId?: number; onRound?: (round: number | null) => void }) {
  const [b, setB] = useState<Battle | null>(null);
  const roundRef = useRef(onRound);
  roundRef.current = onRound;
  const load = useCallback(async () => {
    try {
      const s = (await battleApi.active()).scontro;
      setB(s);
      const dentro = !!s && charId != null && Object.values(s.state.combattenti).some((x) => x.rif === `pg:${charId}` && !x.uscito);
      roundRef.current?.(dentro ? s!.state.round : null);
    } catch { /* la plancia funziona anche senza */ }
  }, [charId]);
  usePolling(load, 8000, [load]);
  if (!b) return null;
  const st = b.state;
  const mine = charId != null ? b.mine.filter((id) => st.combattenti[id]?.rif === `pg:${charId}`) : b.mine;
  if (!b.master && !mine.length) return null;
  const cur = st.combattenti[st.ordine[st.turno]];
  const myTurn = cur && (charId != null ? cur.rif === `pg:${charId}` : false);
  return (
    <div className={`sysmsg ${myTurn ? "gold" : ""} cb-banner`} role="status">
      <span className="tag">[SCONTRO]</span>
      <span><b>{b.name}</b> · round {st.round} · {myTurn ? <b>tocca a te</b> : <>turno di {cur?.nome ?? "—"}</>}</span>
      <Link className="btn primary" to="/scontro">Apri la plancia di scontro</Link>
    </div>
  );
}
