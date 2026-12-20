/* D591 — Solo per il Master: da quale ricordo viene un racconto, e quello da quale. Accanto, com'era per chi parlava. */
import type { Ricordo } from "../api/ricordi";
import { testoBreve } from "../lib/calendario";

export function Catena({ righe }: { righe: NonNullable<Ricordo["catena"]> }) {
  if (!righe.length) return null;
  return (
    <details>
      <summary className="xs muted" title="Lo vede solo il Master">Da dove viene ({righe.length})</summary>
      <ol className="xs" style={{ margin: 0, paddingLeft: 18 }}>
        {righe.map((x) => (
          <li key={x.id}><span><b>{x.chi}</b> ricorda di {x.nome}{x.testo ? `: ${x.testo}` : ""} <span className="muted">({testoBreve(x.ora)}, {x.come})</span></span></li>
        ))}
      </ol>
    </details>
  );
}
