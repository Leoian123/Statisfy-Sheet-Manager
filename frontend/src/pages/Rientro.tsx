/* Il link di rientro (D505): chi non riesce più a entrare apre il link che il Master gli ha dato, sceglie una password
   nuova ed entra. Le altre sessioni del suo account si chiudono; nessuna password passa dal Master. Il server applica
   comunque tutte le regole: qui servono solo ad avvisare prima. */
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { errorText } from "../api/client";
import { rientroApi, type RientroInfo } from "../api/rientro";
import { useAuth } from "../auth/AuthContext";
import { Loading } from "../components/Status";
import { Win } from "../components/Win";
import { scadenza } from "../lib/invito";
import { erroreModuloRientro } from "../lib/sessione";

export function Rientro() {
  const { token = "" } = useParams();
  const { replaceSession } = useAuth();
  const navigate = useNavigate();
  const [info, setInfo] = useState<RientroInfo | null>(null);
  const [invalid, setInvalid] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    rientroApi.info(token)
      .then((i) => { if (alive) setInfo(i); })
      .catch((e) => { if (alive) setInvalid(errorText(e)); });
    return () => { alive = false; };
  }, [token]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!info) return;
    const local = erroreModuloRientro(info.username, password, password2);
    if (local) { setError(local); return; }
    setBusy(true);
    setError(null);
    try {
      const res = await rientroApi.usa(token, password);
      navigate("/", { replace: true });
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
        <Win title="Rientro nel System" gold>
          {invalid ? (
            <div className="stack" style={{ gap: 14 }}>
              <div className="sysmsg"><span className="tag">[SISTEMA]</span><span>{invalid}</span></div>
              <p className="hint">Chiedi al Master un link nuovo, oppure <Link to="/login">accedi</Link> con la tua password.</p>
            </div>
          ) : !info ? (
            <Loading text="Verifica del link…" />
          ) : (
            <form className="stack" style={{ gap: 14 }} onSubmit={submit} noValidate>
              <div className="sysmsg">
                <span className="tag">[SISTEMA]</span>
                <span>Bentornato, {info.display_name}. Scegli una password nuova: entri subito, e gli altri dispositivi escono.</span>
              </div>
              <div className="field">
                <label className="label" htmlFor="rie-user">Nome utente (per accedere)</label>
                <input className="input" id="rie-user" autoComplete="username" value={info.username} readOnly />
              </div>
              <div className="field">
                <label className="label" htmlFor="rie-pass">Password nuova</label>
                <input className="input" id="rie-pass" type="password" autoComplete="new-password" autoFocus
                  value={password} onChange={(e) => setPassword(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="rie-pass2">Ripeti la password</label>
                <input className="input" id="rie-pass2" type="password" autoComplete="new-password"
                  value={password2} onChange={(e) => setPassword2(e.target.value)} />
              </div>
              {error && <p className="hint bad" role="alert">{error}</p>}
              <div className="row">
                <button type="submit" className="btn primary" disabled={busy}>{busy ? "Rientro…" : "Entra"}</button>
                <span className="muted xs" title={new Date(info.scade_at).toLocaleString("it-IT")}>Link: {scadenza(info.scade_at)}</span>
              </div>
            </form>
          )}
        </Win>
      </div>
    </div>
  );
}
