/* Richiedi un incantesimo o un miracolo: il wizard Incantesimo o Miracolo della Forgia, per un giocatore
   (/richieste/incanto?k=spells|miracles). Compone e invia; vede solo i suoi PG, non assegna.
   D6, D13: la bozza diventa una **richiesta di decisione** (`incantesimo` o `miracolo`), come ogni altra: il Master la
   accetta, la accetta con modifiche o la rifiuta dalla pagina della richiesta. Finché non è accettata l'abilità non
   esiste. Il Master crea incantesimi e miracoli direttamente nella Forgia. */
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { errorText } from "../api/client";
import type { ForgeMeta } from "../api/forge";
import { ticketsApi, type MagicKind } from "../api/tickets";
import { useAuth } from "../auth/AuthContext";
import { ErrorBox, Loading } from "../components/Status";
import { Win } from "../components/Win";
import { Wizard, type DraftState, type WizardApi, type WizardDef } from "../forge/engine";
import { MAGIC_WIZARDS } from "../forge/wizardsMagic";
import "../styles/forge.css";
import "../styles/richieste.css";

const NOTE_MAX = 2000;
const defOf = (k: MagicKind): WizardDef => MAGIC_WIZARDS.find((w) => w.kind === k)!;

export function Incanto() {
  const { user } = useAuth();
  const master = user?.role === "master";
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const kParam = params.get("k");
  const [meta, setMeta] = useState<ForgeMeta | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [state, setState] = useState<DraftState | null>(null);
  const [note, setNote] = useState("");
  const [nonce, setNonce] = useState(0);
  const sentId = useRef<number | null>(null);  // la richiesta appena inviata: dopo l'invio si apre

  const load = useCallback(async () => {
    setError(null);
    setMeta(await ticketsApi.incantoMeta());
  }, []);

  useEffect(() => { if (!master) load().catch((e) => setError(errorText(e))); }, [load, nonce, master]);

  const back = () => navigate("/richieste");
  const title = "Richiedi un incantesimo";

  if (master) {
    return <ErrorBox title={title} message="Le richieste di incantesimo e di miracolo le compongono i giocatori: arrivano fra le richieste, dove le accetti, le accetti con modifiche o le rifiuti. Il Master crea incantesimi e miracoli nella Forgia."
      action={<Link className="btn" to="/master/forgia">Apri la Forgia</Link>} />;
  }
  if (error) return <ErrorBox title={title} message={error} action={<button type="button" className="btn" onClick={() => setNonce((n) => n + 1)}>Riprova</button>} />;
  if (!meta) return <Loading text="Apro il grimorio…" />;

  const kind: MagicKind | null = kParam === "spells" || kParam === "miracles" ? kParam : null;

  // Prima si sceglie tra incantesimo e miracolo
  if (!kind) {
    return (
      <div className="stack fg-root in-root">
        <button type="button" className="btn ghost fg-back" onClick={back}>← Torna alle richieste</button>
        <Win title="Richiedi un incantesimo" gold>
          {!meta.characters.length ? <p className="ms-empty">Non hai ancora un personaggio: chiedi al Master di assegnartene uno.</p> : (
            <div className="stack">
              <p className="muted small">Componi l'abilità con il sistema di meccanica del gioco, come nella Forgia del Master. Arriva al Master come richiesta: la accetta (anche con modifiche) o la rifiuta. Finché non la accetta non esiste.</p>
              <div className="fg-cards">
                <button type="button" className="fg-card" onClick={() => setParams({ k: "spells" })}>
                  <span className="label">Magia arcana</span>
                  <h3>Incantesimo</h3>
                  <span className="small muted">Il mago compone le sfere: effetto, meccanica, livello, metamagia, costo Mana e backlash.</span>
                </button>
                <button type="button" className="fg-card" onClick={() => setParams({ k: "miracles" })}>
                  <span className="label">Fede</span>
                  <h3>Miracolo</h3>
                  <span className="small muted">Il personaggio chiede a un dio: natura, meccanica, potenza, voti e tabù. Esiste solo se il Master lo accetta.</span>
                </button>
              </div>
            </div>
          )}
        </Win>
      </div>
    );
  }

  const def = defOf(kind);
  if (!meta.characters.length) {
    return <ErrorBox title={title} message="Non hai ancora un personaggio."
      action={<button type="button" className="btn" onClick={back}>Torna alle richieste</button>} />;
  }
  const cur = state ?? { d: def.fresh(meta), step: 0 };

  const api: WizardApi = {
    preview: (k, d) => ticketsApi.incantoPreview(k as MagicKind, d),
    submit: async (k, d) => {
      const t = await ticketsApi.incantoCreate(k as MagicKind, d, note.trim());
      sentId.current = t.id;
      return { tag: "RICHIESTE", messages: [k === "miracles" ? "Richiesta di miracolo inviata: esiste solo se il Master la accetta."
        : "Richiesta di incantesimo inviata: esiste solo se il Master la accetta.", "Ti avviso qui quando decide."] };
    },
    ready: "Pronto: invialo al Master.",
  };

  const extra = (
    <div className="field in-note">
      <label className="label" htmlFor="in-note">Note per il Master (facoltative)</label>
      <textarea className="input" id="in-note" rows={2} maxLength={NOTE_MAX} value={note} placeholder="Es. Lo immagino contro i non morti della cripta."
        onChange={(e) => setNote(e.target.value)} />
    </div>
  );

  return (
    <div className="stack fg-root in-root">
      <button type="button" className="btn ghost fg-back" onClick={back}>← Torna alle richieste</button>
      <Wizard key={kind} def={def} meta={meta} state={cur} setState={setState} mode="player" api={api} footer={extra}
        cancelTitle="Scarta la bozza e torna alle richieste"
        submitLabel={() => "Invia al Master"}
        onCancel={back}
        onSaved={() => navigate(sentId.current ? `/richieste?t=${sentId.current}` : "/richieste")} />
    </div>
  );
}
