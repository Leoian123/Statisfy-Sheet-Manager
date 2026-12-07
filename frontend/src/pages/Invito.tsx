/* Il link d'invito (D487): chi lo apre, senza essere entrato, sceglie nome utente, password e nome mostrato.
   L'account nasce giocatore ed entra subito; poi la creazione guidata del personaggio (/crea), come al primo accesso.
   Il server applica comunque tutte le regole: qui servono solo ad avvisare prima. */
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { errorText } from "../api/client";
import { invitoApi, type InvitoInfo } from "../api/invito";
import { useAuth } from "../auth/AuthContext";
import { Loading, SysMsg } from "../components/Status";
import { Win } from "../components/Win";
import { erroreModuloInvito, scadenza } from "../lib/invito";

export function Invito() {
  const { token = "" } = useParams();
  const { replaceSession } = useAuth();
  const navigate = useNavigate();
  const [info, setInfo] = useState<InvitoInfo | null>(null);
  const [invalid, setInvalid] = useState<string | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    invitoApi.info(token)
      .then((i) => { if (alive) { setInfo(i); setName(i.nome_suggerito); } })
      .catch((e) => { if (alive) setInvalid(errorText(e)); });
    return () => { alive = false; };
  }, [token]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const local = erroreModuloInvito({ username, password, password2 });
    if (local) { setError(local); return; }
    setBusy(true);
    setError(null);
    try {
      const res = await invitoApi.usa(token, { username: username.trim(), password, display_name: name.trim() });
      // Prima la pagina, poi la sessione (nello stesso giro): si arriva alla creazione del personaggio
      navigate("/crea", { replace: true });
      replaceSession(res.token, res.user);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-box stack" style={{ gap: 16 }}>
        <div className="stack" style={{ gap: 2 }}>
          <span className="login-brand">STATISFY</span>
          <span className="muted small">Gestionale schede</span>
        </div>
        <Win title="Invito al System" gold>
          {invalid ? (
            <div className="stack" style={{ gap: 14 }}>
              <div className="sysmsg"><span className="tag">[SISTEMA]</span><span>{invalid}</span></div>
              <p className="hint">Chiedi al Master un link nuovo. Se hai già un account, <Link to="/login">accedi</Link>.</p>
            </div>
          ) : !info ? (
            <Loading text="Verifica dell'invito…" />
          ) : (
            <form className="stack" style={{ gap: 14 }} onSubmit={submit} noValidate>
              <div className="sysmsg">
                <span className="tag">[SISTEMA]</span>
                <span>Sei stato invitato nei registri di Aethermoor. Scegli come ti riconoscerà il System.</span>
              </div>
              <div className="field">
                <label className="label" htmlFor="inv-user">Nome utente (per accedere)</label>
                <input className="input" id="inv-user" autoComplete="username" autoCapitalize="off" spellCheck={false}
                  maxLength={30} value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
                <span className="hint">Da 3 a 30 caratteri tra lettere, cifre, punto, trattino e trattino basso.</span>
              </div>
              <div className="field">
                <label className="label" htmlFor="inv-pass">Password</label>
                <input className="input" id="inv-pass" type="password" autoComplete="new-password"
                  value={password} onChange={(e) => setPassword(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="inv-pass2">Ripeti la password</label>
                <input className="input" id="inv-pass2" type="password" autoComplete="new-password"
                  value={password2} onChange={(e) => setPassword2(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="inv-name">Nome mostrato agli altri</label>
                <input className="input" id="inv-name" maxLength={100} placeholder={username || "es. Luca"}
                  value={name} onChange={(e) => setName(e.target.value)} />
              </div>
              {error && <p className="hint bad" role="alert">{error}</p>}
              <div className="row">
                <button type="submit" className="btn primary" disabled={busy}>{busy ? "Creazione…" : "Entra"}</button>
                <span className="muted xs" title={new Date(info.scade_at).toLocaleString("it-IT")}>Invito: {scadenza(info.scade_at)}</span>
              </div>
            </form>
          )}
        </Win>
      </div>
    </div>
  );
}

/** Un link d'invito aperto da chi è già entrato: l'invito non si usa, resta per chi deve riceverlo. */
export function InvitoGiaDentro() {
  const { user } = useAuth();
  return (
    <Win title="Invito">
      <SysMsg lines={[`Sei già entrato come «${user?.display_name ?? ""}»: questo invito è per un giocatore nuovo.`,
        "Per usarlo esci dal tuo account, oppure passa il link a chi deve riceverlo."]} />
    </Win>
  );
}
