/* D543: nel pannello Master dello scontro, gli incantesimi improvvisati che i giocatori chiedono di lanciare. Ogni
   richiesta si decide con il riquadro di sempre (DecisioneBox): accetta (parte subito), accetta con un altro livello
   richiesto, rifiuta. Sopra, chi lancia e su chi, con i nomi dello scontro. */
import { useEffect, useState } from "react";
import type { Battle } from "../../api/scontri";
import { ticketsApi, type Ticket } from "../../api/tickets";
import { errorText } from "../../api/client";
import { DecisioneBox } from "../DecisioneBox";
import { InlineError } from "../Status";

export function ImprovvisatiDaDecidere({ battle, onDecisa }: { battle: Battle; onDecisa: () => void }) {
  const voci = battle.improvvisati ?? [];
  const chiave = voci.map((x) => x.ticket_id).join(",");
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let vivo = true;
    if (!chiave) { setTickets([]); return; }
    Promise.all(chiave.split(",").map((id) => ticketsApi.get(Number(id))))
      .then((t) => { if (vivo) { setTickets(t); setErr(null); } })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [chiave]);

  if (!voci.length) return null;
  const nome = (id: string) => battle.state.combattenti[id]?.nome ?? id;
  return (
    <div className="stack" style={{ gap: 8 }} aria-label="Improvvisati da decidere">
      <span className="label">Improvvisati chiesti dai giocatori</span>
      <InlineError message={err} />
      {tickets.map((t) => {
        const c = (t.contenuto ?? {}) as { combattente_id?: string; bersagli?: string[] };
        return (
          <div key={t.id} className="stack" style={{ gap: 4 }}>
            <span className="small"><b>{nome(c.combattente_id ?? "")}</b> → {(c.bersagli ?? []).length ? (c.bersagli ?? []).map(nome).join(", ") : "nessun bersaglio scelto"}</span>
            <DecisioneBox t={t} master busy={false} onDecisa={() => onDecisa()} onErrore={() => undefined} />
          </div>
        );
      })}
    </div>
  );
}
