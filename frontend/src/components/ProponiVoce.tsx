/* Proponi una voce del catalogo (D6, pacchetto B): un titolo, un talento, una statistica, un oggetto, una specie…
   Ogni tipo passa per la stessa richiesta `voce_catalogo`; quali campi servono lo dicono i pezzi del tipo, che manda il
   server (`GET /richieste-catalogo/tipi`): nessun caso per nome di tipo qui. Il Master la accetta, la collega a una
   voce esistente o la rifiuta, dalla pagina della richiesta. Classi e razze si propongono anche dalla scheda. */
import { useEffect, useState, type FormEvent } from "react";
import { errorText } from "../api/client";
import { richiesteCatalogoApi, type TipoProponibile } from "../api/classi";
import type { Ticket } from "../api/tickets";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import { Win } from "./Win";

export function ProponiVoce({ onCreated }: { onCreated: (t: Ticket) => void }) {
  const { user } = useAuth();
  const { chars } = useAppData();
  const toast = useToast();
  const [aperto, setAperto] = useState(false);
  const [tipi, setTipi] = useState<TipoProponibile[] | null>(null);
  const [tipo, setTipo] = useState("");
  const [nome, setNome] = useState("");
  const [codice, setCodice] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [motivo, setMotivo] = useState("");
  const [pg, setPg] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const mine = (chars ?? []).filter((c) => user?.role === "master" || c.owner_id === user?.id);

  useEffect(() => {
    if (!aperto || tipi) return;
    richiesteCatalogoApi.tipi().then((r) => { setTipi(r.tipi); setTipo((t) => t || r.tipi[0]?.tipo || ""); })
      .catch((e) => setErr(errorText(e)));
  }, [aperto, tipi]);

  const t = tipi?.find((x) => x.tipo === tipo) ?? null;

  async function invia(e: FormEvent) {
    e.preventDefault();
    if (!t) return;
    if (!nome.trim()) { setErr("Dai un nome alla voce."); return; }
    if (t.codice && !codice.trim()) { setErr("Questa voce ha bisogno di un codice (fino a 10 caratteri)."); return; }
    if (t.si_da && user?.role !== "master" && !pg) { setErr("Scegli per quale dei tuoi personaggi la proponi."); return; }
    setBusy(true); setErr(null);
    try {
      const r = await richiesteCatalogoApi.proponi({
        tipo: t.tipo, nome: nome.trim(), descrizione: descrizione.trim(), ...(t.codice ? { codice: codice.trim() } : {}),
        pg_id: t.si_da && pg ? Number(pg) : null, motivazione: motivo.trim(),
      });
      toast("RICHIESTE", [`Proposta inviata: ${t.nome.toLowerCase()} «${nome.trim()}».`, "Esiste solo se il Master la accetta."], { gold: true });
      setNome(""); setCodice(""); setDescrizione(""); setMotivo(""); setAperto(false);
      onCreated(r);
    } catch (ex) { setErr(errorText(ex)); } finally { setBusy(false); }
  }

  if (!aperto) {
    return <button type="button" className="btn rq-new-open" onClick={() => setAperto(true)}
      title="Proponi al Master una voce nuova del catalogo: un titolo, un talento, una statistica, un oggetto…">＋ Proponi una voce del catalogo</button>;
  }
  return (
    <Win title="Proponi una voce del catalogo" gold>
      <form className="stack rq-new" onSubmit={invia}>
        {!tipi ? <p className="small muted">Caricamento…</p> : <>
          <div className="field">
            <label className="label" htmlFor="rq-voce-tipo">Che cosa</label>
            <select className="input" id="rq-voce-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              {tipi.map((x) => <option key={x.tipo} value={x.tipo}>{x.nome}</option>)}
            </select>
          </div>
          <div className="field">
            <label className="label" htmlFor="rq-voce-nome">Nome</label>
            <input className="input" id="rq-voce-nome" maxLength={120} value={nome} onChange={(e) => setNome(e.target.value)} />
            <span className="hint">Se il catalogo ce l'ha già, anche con un altro nome, il server la riconosce: va scelta, non proposta.</span>
          </div>
          {t?.codice && (
            <div className="field">
              <label className="label" htmlFor="rq-voce-codice">Codice</label>
              <input className="input" id="rq-voce-codice" maxLength={10} value={codice} onChange={(e) => setCodice(e.target.value)} />
            </div>
          )}
          <div className="field">
            <label className="label" htmlFor="rq-voce-desc">Descrizione</label>
            <textarea className="input" id="rq-voce-desc" rows={2} maxLength={4000} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} />
          </div>
          {t?.si_da ? (
            <div className="field">
              <label className="label" htmlFor="rq-voce-pg">Per</label>
              <select className="input" id="rq-voce-pg" value={pg} onChange={(e) => setPg(e.target.value)}>
                <option value="">{user?.role === "master" ? "Solo il catalogo" : "Scegli…"}</option>
                {mine.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
          ) : t && <span className="hint">Questa voce non si dà a un personaggio: se accettata, resta nel catalogo.</span>}
          <div className="field">
            <label className="label" htmlFor="rq-voce-mot">Motivazione (facoltativa)</label>
            <textarea className="input" id="rq-voce-mot" rows={2} maxLength={2000} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
          </div>
        </>}
        <InlineError message={err} />
        <div className="row">
          <button type="submit" className="btn primary" disabled={busy || !t}>Invia al Master</button>
          <button type="button" className="btn ghost" onClick={() => { setAperto(false); setErr(null); }}>Chiudi</button>
        </div>
      </form>
    </Win>
  );
}
