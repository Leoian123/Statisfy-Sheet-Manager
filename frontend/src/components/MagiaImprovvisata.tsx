/* Gli incantesimi improvvisati di un PG (D401–D404, D447): gli usi da consolidare (con la pratica o in uno slot libero
   di un grimorio: tutte e due sono una richiesta al Master), i grimori con i loro slot e ciò che il PG ha visto
   lanciare, da imitare. D447: il grimorio insegna a creare un incantesimo: il giocatore lo descrive a parole e il
   Master lo contestualizza. Righe compatte, il dettaglio passando sopra; le liste scorrono nel loro pannello. */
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
  /** D447: l'incantesimo nuovo da scrivere nel grimorio, a parole */
  const [nuovo, setNuovo] = useState<{ g: number; nome: string; parole: string } | null>(null);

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
      setOk(modo === "grimorio" ? `Richiesta #${r.richiesta.id} inviata al Master: lo slot è tenuto; accettata, lo conoscerai al Grado I, 1%.`
        : `Richiesta #${r.richiesta.id} inviata al Master: accettata, lo conoscerai al Grado I, 1%.`);
      carica();
    } catch (e) { setErr(errorText(e)); } finally { setLavoro(false); }
  }

  async function scriviNuovo() {
    if (!nuovo) return;
    setLavoro(true); setOk(null);
    try {
      const t = await improvvisatiApi.grimorio(pgId, nuovo.g, nuovo.parole.trim(), nuovo.nome.trim());
      setOk(`Richiesta #${t.id} inviata: il Master traduce le tue parole in un incantesimo (sfere, effetti, livello).`);
      setNuovo(null); carica();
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
                    title={liberi.length ? "In uno slot libero del grimorio: una richiesta al Master; accettata, Grado I all'1%" : "Nessun grimorio con slot liberi"}>Scrivi nel grimorio</button>
                </span>
              </li>
            ))}
          </ul>
        </details>
      )}
      {dati.grimori.length > 0 && (
        <ul className="xs">
          {dati.grimori.map((g) => (
            <li key={g.oggetto_istanza_id} className="row-between" title={g.scritti.map((s) => `${s.nome} · ${quando(s.scritto_at)}`).join("\n") || "Nessuno slot pieno"}>
              <span><b>{g.nome}</b> <span className="muted">· slot {g.slot - g.liberi}/{g.slot}{g.in_attesa ? ` (${g.in_attesa} in attesa)` : ""}{g.scritti.length ? ` · ${g.scritti.map((s) => s.nome).join(", ")}` : ""}</span></span>
              <button type="button" className="btn ghost tv-mini" disabled={lavoro || g.liberi <= 0}
                title={g.liberi > 0 ? "Il grimorio insegna a creare un incantesimo: descrivilo a parole, il Master lo contestualizza" : "Nessuno slot libero"}
                onClick={() => setNuovo({ g: g.oggetto_istanza_id, nome: "", parole: "" })}>Crea un incantesimo</button>
            </li>
          ))}
        </ul>
      )}
      {nuovo && (
        <div className="stack" role="group" aria-label="Un incantesimo nuovo dal grimorio" style={{ gap: 4 }}>
          <label className="field"><span className="label">Nome (facoltativo)</span>
            <input className="input" maxLength={120} value={nuovo.nome} onChange={(e) => setNuovo({ ...nuovo, nome: e.target.value })} /></label>
          <label className="field"><span className="label">Che cosa vuoi che faccia, a parole</span>
            <textarea className="input" rows={3} maxLength={4000} value={nuovo.parole} onChange={(e) => setNuovo({ ...nuovo, parole: e.target.value })} /></label>
          <div className="row">
            <button type="button" className="btn primary tv-mini" disabled={lavoro || nuovo.parole.trim().length < 3} onClick={scriviNuovo}>Invia al Master</button>
            <button type="button" className="btn ghost tv-mini" onClick={() => setNuovo(null)}>Annulla</button>
          </div>
        </div>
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
