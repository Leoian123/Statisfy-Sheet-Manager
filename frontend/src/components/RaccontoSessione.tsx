/* D409: il racconto di una sessione del tavolo — chi c'era, quanto tempo è passato, i gesti, gli scontri con l'esito,
   le pagine del diario (D450: nella sessione della loro data), l'EXP e il bottino; D450: cadute e rialzi,
   improvvisati e backlash avvenuti. Il Master vede tutto; il giocatore ciò che riguarda i suoi PG, filtrato
   dalla visione (chi il suo PG non conosce è «qualcuno»). Ogni lista scorre nel suo riquadro. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { calendarioApi, type RaccontoSessione as Racconto, type SessioneTavolo } from "../api/calendario";
import { durataCirca } from "../lib/format";
import { InlineError, Loading } from "./Status";
import { Win } from "./Win";

const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");
const ESITO: Record<Racconto["scontri"][number]["esito"], string> = {
  vittoria: "good", sconfitta: "bad", chiuso: "muted", "in corso": "gold", "in attesa": "warn",
};

export function RaccontoSessione({ pgId }: { pgId?: number | null }) {
  const [sessioni, setSessioni] = useState<SessioneTavolo[] | null>(null);
  const [numero, setNumero] = useState<number | null>(null);
  const [r, setR] = useState<Racconto | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    calendarioApi.sessioni().then((el) => {
      if (!alive) return;
      setSessioni(el);
      setNumero((n) => n ?? el.find((s) => s.corrente)?.numero ?? el[el.length - 1]?.numero ?? null);
    }).catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, []);
  useEffect(() => {
    if (numero == null) return;
    let alive = true;
    setR(null);
    calendarioApi.racconto(numero, pgId).then((x) => { if (alive) { setR(x); setErr(null); } })
      .catch((e) => { if (alive) setErr(errorText(e)); });
    return () => { alive = false; };
  }, [numero, pgId]);

  const scelta = sessioni && (
    <select className="input" style={{ width: "auto", padding: "2px 6px" }} value={numero ?? ""} aria-label="Sessione"
      onChange={(e) => setNumero(Number(e.target.value))}>
      {[...sessioni].reverse().map((s) => <option key={s.numero} value={s.numero}>Sessione {s.numero}{s.corrente ? " (in corso)" : ""}</option>)}
    </select>
  );

  return (
    <Win title="Racconto della sessione" right={scelta || undefined}>
      <InlineError message={err} />
      {!r ? (!err && <Loading text="Si ricostruisce la serata…" />) : (
        <div className="stack" style={{ gap: 10 }}>
          <p className="small">
            {r.data ? <>Dal <b>{r.data.testo}</b></> : "Inizio non segnato"}
            {r.data_fine ? <> al <b>{r.data_fine.testo}</b></> : r.corrente ? " a adesso" : ""}
            {r.tempo_passato_s != null && <span className="muted"> · {durataCirca(r.tempo_passato_s)} di gioco</span>}
          </p>
          <p className="small">
            <span className="label">Al tavolo </span>
            {r.presenti.length ? r.presenti.map((p) => <span key={p.id} className="chip">{p.nome}</span>) : <span className="muted">non segnato</span>}
          </p>

          <Sezione titolo="Scontri" vuota="Nessuno scontro." n={r.scontri.length}>
            {r.scontri.map((s) => (
              <li key={s.id} className="small" title={[
                s.sconfitti.length ? `Caduti: ${s.sconfitti.join(", ")}` : "",
                s.fuggiti.length ? `Fuggiti: ${s.fuggiti.join(", ")}` : "",
                s.in_piedi.length ? `In piedi: ${s.in_piedi.join(", ")}` : "",
                `Gruppo: ${s.alleati.map((a) => a.nome + (a.a_terra ? " (inerme)" : a.uscito ? " (uscito)" : "")).join(", ")}`,
              ].filter(Boolean).join("\n")}>
                <span className={`chip ${ESITO[s.esito]}`}>{s.esito}</span> <b>{s.nome || `Scontro ${s.id}`}</b>
                <span className="muted"> · {s.sconfitti.length} caduti{s.fuggiti.length ? `, ${s.fuggiti.length} fuggiti` : ""}
                  {s.durata_s != null ? ` · ${durataCirca(s.durata_s)}` : ""}</span>
              </li>
            ))}
          </Sezione>

          <Sezione titolo="Cadute e rialzi" vuota="Nessuno è rimasto inerme." n={r.cadute.length}>
            {r.cadute.map((x, i) => (
              <li key={i} className="small" title={`${x.scontro || `Scontro ${x.scontro_id}`}${x.round != null ? `, round ${x.round}` : ""}`}>
                {x.evento === "a_terra"
                  ? <><b>{x.chi}</b> resta inerme{x.da ? <> per mano di {x.da}</> : null}</>
                  : <><b>{x.chi}</b> si rialza{x.da ? <> grazie a {x.da}</> : null}</>}
              </li>
            ))}
          </Sezione>

          <Sezione titolo="Incantesimi improvvisati" vuota="Nessun improvvisato." n={r.improvvisati.length}>
            {r.improvvisati.map((x) => (
              <li key={x.id} className="small" title={x.data?.testo}>
                <b>{x.chi}</b> improvvisa «{x.abilita}»{x.livello != null ? <span className="muted"> · livello {x.livello}</span> : null}
              </li>
            ))}
          </Sezione>

          <Sezione titolo="Backlash" vuota="Nessun backlash." n={r.backlash.length}>
            {r.backlash.map((x) => (
              <li key={x.id} className="small" title={[x.data?.testo, x.gravita != null ? `gravità ${nf(x.gravita)}` : "", x.tiro != null ? `tiro ${x.tiro}` : ""].filter(Boolean).join(" · ")}>
                <b>{x.chi}</b>: «{x.abilita}» → <span className="chip bad">{x.fascia_nome}</span>
              </li>
            ))}
          </Sezione>

          <Sezione titolo="Gesti" vuota="Nessun gesto fuori dagli scontri." n={r.gesti.length}>
            {r.gesti.map((g) => (
              <li key={g.id} className="small" title={[g.data?.testo, g.esito].filter(Boolean).join(" · ")}>
                <b>{g.chi}</b> usa «{g.abilita}»{g.bersagli.length ? <> su {g.bersagli.join(", ")}</> : null}
                {g.presente ? <span className="xs muted"> (visto al tavolo)</span> : null}
              </li>
            ))}
          </Sezione>

          <Sezione titolo="EXP e bottino" vuota="Nessuna ricompensa." n={r.ricompense.length}>
            {r.ricompense.map((x) => (
              <li key={x.id} className="small" title={x.scontro ? `Dallo scontro «${x.scontro}»` : x.incontro_id ? "Da un incontro della Forgia" : undefined}>
                <b>{x.pg}</b> {x.exp_pct != null ? <>+{nf(x.exp_pct)}% EXP</> : <>riceve «{x.oggetto}»{(x.quantita ?? 1) > 1 ? ` × ${x.quantita}` : ""}</>}
              </li>
            ))}
          </Sezione>

          {r.regole && (
            <Sezione titolo="Regole cambiate" vuota="Nessuna regola cambiata." n={r.regole.length}>
              {r.regole.map((x) => (
                <li key={x.id} className="small" title={`${x.utente ?? "il sistema"} · ${x.at}`}>
                  <b>{x.nome}</b> {x.prima != null ? nf(x.prima) : "—"} → {nf(x.dopo)}
                </li>
              ))}
            </Sezione>
          )}

          <Sezione titolo="Diario" vuota="Nessuna pagina." n={r.diario.length}>
            {r.diario.map((d) => (
              <li key={d.id} className="small" title={d.data?.testo}>
                {d.titolo}{d.pg ? <span className="muted"> · {d.pg}</span> : null}{d.visibilita !== "gruppo" ? <span className="xs muted"> (privata)</span> : null}
                {d.scritta_nella_sessione != null ? <span className="xs muted"> (scritta nella sessione {d.scritta_nella_sessione})</span> : null}
              </li>
            ))}
          </Sezione>
        </div>
      )}
    </Win>
  );
}

function Sezione({ titolo, vuota, n, children }: { titolo: string; vuota: string; n: number; children: React.ReactNode }) {
  return (
    <div className="stack" style={{ gap: 2 }}>
      <span className="label">{titolo}{n ? ` · ${n}` : ""}</span>
      {n ? <ul className="scroll-y" style={{ maxHeight: 160, margin: 0, paddingLeft: 18 }}>{children}</ul> : <span className="xs muted">{vuota}</span>}
    </div>
  );
}
