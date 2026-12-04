/* Gli incantesimi improvvisati di un PG (D401–D404): gli usi da consolidare (con la pratica, una richiesta al
   Master, oppure subito in uno slot libero di un grimorio), i grimori con i loro slot e ciò che il PG ha visto
   lanciare, da imitare. Righe compatte, il dettaglio passando sopra; le liste scorrono nel loro pannello. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../api/client";
import { improvvisatiApi, type ImprovvisatiPg, type Visto } from "../api/improvvisati";

const quando = (at: string) => at.slice(0, 16).replace("T", " ");

export function MagiaImprovvisata({ pgId }: { pgId: number }) {
  const [dati, setDati] = useState<ImprovvisatiPg | null>(null);
  const [visti, setVisti] = useState<Visto[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [lavoro, setLavoro] = useState(false);
  const [dove, setDove] = useState<Record<number, string>>({});

  const carica = useCallback(() => {
    Promise.all([improvvisatiApi.pg(pgId), improvvisatiApi.visti(pgId)])
      .then(([d, v]) => { setDati(d); setVisti(v.visti); setErr(null); })
      .catch((e) => setErr(errorText(e)));
  }, [pgId]);
  useEffect(carica, [carica]);

  async function consolida(usoId: number, modo: "pratica" | "grimorio") {
    setLavoro(true); setOk(null);
    try {
      const g = dove[usoId] ? Number(dove[usoId]) : dati?.grimori.find((x) => x.liberi > 0)?.oggetto_istanza_id;
      const r = await improvvisatiApi.consolida(usoId, modo, modo === "grimorio" ? g : undefined);
      setOk(r.richiesta ? "Richiesta inviata al Master: accettata, lo conoscerai al Grado I, 1%." : `Scritto nel grimorio: conosci «${r.grimorio?.nome}» al Grado I, 1%.`);
      carica();
    } catch (e) { setErr(errorText(e)); } finally { setLavoro(false); }
  }

  if (!dati) return err ? <p className="hint bad" role="alert">{err}</p> : null;
  if (!dati.usi.length && !dati.grimori.length && !visti.length) return null;
  const liberi = dati.grimori.filter((g) => g.liberi > 0);
  return (
    <div className="stack" style={{ gap: 6 }}>
      <span className="label">Magia improvvisata</span>
      {err && <p className="hint bad" role="alert">{err}</p>}
      {ok && <p className="hint" role="status">{ok}</p>}
      {dati.usi.length > 0 && (
        <details open>
          <summary className="small">Improvvisati lanciati <small className="muted">{dati.usi.length}</small></summary>
          <ul className="scroll-y xs" style={{ maxHeight: 180 }}>
            {dati.usi.map((u) => (
              <li key={u.id} className="row-between" title={`${u.definizione.descrizione || ""}\nLanciato ${quando(u.at)}${u.overcast ? " · overcast" : ""}`}>
                <span><b>{u.definizione.nome}</b> <span className="muted">L{u.livello_lancio ?? u.definizione.livello_lancio}</span></span>
                <span className="row">
                  <button type="button" className="btn ghost tv-mini" disabled={lavoro} onClick={() => consolida(u.id, "pratica")}
                    title="Con la pratica: una richiesta al Master; accettata, Grado I all'1%">Pratica</button>
                  {liberi.length > 1 && (
                    <select className="input" aria-label="In quale grimorio" value={dove[u.id] ?? String(liberi[0].oggetto_istanza_id)} onChange={(e) => setDove({ ...dove, [u.id]: e.target.value })}>
                      {liberi.map((g) => <option key={g.oggetto_istanza_id} value={g.oggetto_istanza_id}>{g.nome} ({g.liberi})</option>)}
                    </select>
                  )}
                  <button type="button" className="btn ghost tv-mini" disabled={lavoro || !liberi.length} onClick={() => consolida(u.id, "grimorio")}
                    title={liberi.length ? "Subito, in uno slot libero del grimorio: Grado I all'1%" : "Nessun grimorio con slot liberi"}>Scrivi nel grimorio</button>
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}
      {dati.grimori.length > 0 && (
        <ul className="xs">
          {dati.grimori.map((g) => (
            <li key={g.oggetto_istanza_id} title={g.scritti.map((s) => `${s.nome} · ${quando(s.scritto_at)}`).join("\n") || "Nessuno slot pieno"}>
              <b>{g.nome}</b> <span className="muted">· slot {g.slot - g.liberi}/{g.slot}{g.scritti.length ? ` · ${g.scritti.map((s) => s.nome).join(", ")}` : ""}</span>
            </li>
          ))}
        </ul>
      )}
      {visti.length > 0 && (
        <details>
          <summary className="small">Visti lanciare <small className="muted">{visti.length}</small></summary>
          <ul className="scroll-y xs" style={{ maxHeight: 160 }}>
            {visti.map((v) => (
              <li key={v.id} title={`${v.descrizione}\nSfere riconosciute: ${v.sfere.map((s) => s.nome).join(", ") || "nessuna"}`}>
                <b>{v.nome}</b> <span className="muted">· da {v.chi.nome || "?"} · {quando(v.at)}</span>
              </li>
            ))}
          </ul>
          <p className="xs muted">Per imitarne uno: «Improvvisa» → «Parti da una bozza».</p>
        </details>
      )}
    </div>
  );
}
