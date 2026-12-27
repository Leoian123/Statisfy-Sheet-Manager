/* Le routine di altri in cui questo personaggio è un compagno (D711): il suo giocatore accetta, scegliendo con che cosa
   combatte, o rifiuta; può cambiare idea quando vuole. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { routineApi, type InvitoRoutine } from "../../api/routine";
import { testoQuando } from "../../lib/routine";
import { SceltaRicerca, type Opzione } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { Win } from "../Win";

const CHIP: Record<InvitoRoutine["risposta"], [string, string]> = { invitato: ["da rispondere", "warn"], accettato: ["ci vai", "good"], rifiutato: ["non ci vai", "muted"] };

export function Inviti({ pgId, lista, adesso, onRisposta }: { pgId: number; lista: InvitoRoutine[]; adesso: number; onRisposta: (l: InvitoRoutine[]) => void }) {
  const [mosse, setMosse] = useState<Opzione[]>([]);
  const [scelte, setScelte] = useState<Record<number, string>>({});
  const [errore, setErrore] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let vivo = true;
    routineApi.abilita(pgId).then((r) => { if (vivo) setMosse(r.abilita.filter((a) => a.preda).map((a) => ({ value: String(a.id), nome: a.nome, dettaglio: a.descrizione || undefined }))); })
      .catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, [pgId]);
  async function rispondi(i: InvitoRoutine, accetta: boolean) {
    const a = scelte[i.routine_id] ?? (i.abilita_id == null ? "" : String(i.abilita_id));
    setBusy(true); setErrore(null);
    try { onRisposta(await routineApi.rispondi(i.routine_id, pgId, accetta, accetta && a ? Number(a) : null)); } catch (e) { setErrore(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Win title="A caccia con altri">
      <p className="xs muted" title="Prima vive il suo tempo, con le sue routine; poi resta alla fine della caccia">Se accetti, il tuo personaggio va con loro quando sono allo stesso punto del tempo.</p>
      <InlineError message={errore} />
      <ul className="rt-lista">
        {lista.map((i) => {
          const a = scelte[i.routine_id] ?? (i.abilita_id == null ? "" : String(i.abilita_id));
          const [nome, chip] = CHIP[i.risposta];
          return (
            <li key={i.routine_id} className="rt-riga">
              <div className="rt-testa"><b className="rt-nome">{i.nome}</b><span className={`chip ${chip}`}>{nome}</span><span className="small muted">di {i.di.nome}</span></div>
              {i.passi.map((p, n) => <span key={n} className="small">{p}</span>)}
              <span className="small muted">{testoQuando(i.quando, adesso)}</span>
              <div><SceltaRicerca label={`${i.nome}: come combatti`} vuota="Attacco base" value={a} opzioni={mosse} onChange={(v) => setScelte({ ...scelte, [i.routine_id]: v })} /></div>
              <div className="row">
                {(i.risposta !== "accettato" || a !== (i.abilita_id == null ? "" : String(i.abilita_id))) &&
                  <button type="button" className="btn primary xs" disabled={busy} onClick={() => rispondi(i, true)}>{i.risposta === "accettato" ? "Cambia mossa" : "Accetta"}</button>}
                {i.risposta !== "rifiutato" && <button type="button" className="btn ghost xs" disabled={busy} onClick={() => rispondi(i, false)}>{i.risposta === "accettato" ? "Non ci va più" : "Rifiuta"}</button>}
              </div>
            </li>
          );
        })}
      </ul>
    </Win>
  );
}
