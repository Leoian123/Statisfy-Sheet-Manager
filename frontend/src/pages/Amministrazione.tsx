/* Amministrazione (solo Master): account e ruoli, password provvisorie, link di rientro (D505), inviti (D487),
   assegnazione dei personaggi, registro.
   Righe compatte con i dettagli al passaggio del mouse; un account si gestisce aprendo la sua riga.
   Il server applica comunque tutte le regole (ultimo Master, sé stessi, account usati): qui servono solo ad avvisare prima. */
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { adminApi, type AdminLogEntry, type AdminUser, type Invito } from "../api/admin";
import { api, errorText } from "../api/client";
import type { Role } from "../api/types";
import { useAppData } from "../auth/AppData";
import { InlineError, Loading } from "../components/Status";
import { useToast } from "../components/Toast";
import { Win } from "../components/Win";
import {
  ACTION_LABELS, blockReason, counts, lastSeen, matches, passwordError, userState, usernameError,
} from "../lib/admin";
import { GIORNI_MAX, GIORNI_MIN, GIORNI_PREDEFINITI, giorniValidi, linkInvito, scadenza } from "../lib/invito";
import "../styles/admin.css";
import { conferma } from "../lib/conferma";

const ROLE_LABEL: Record<Role, string> = { master: "Master", player: "Giocatore" };
const fullDate = (iso: string) => (iso && Number.isFinite(Date.parse(iso)) ? new Date(iso).toLocaleString("it-IT") : "—");

interface Temp { name: string; username: string; password: string }

export function Amministrazione() {
  const toast = useToast();
  const { refreshChars } = useAppData();
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [log, setLog] = useState<AdminLogEntry[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [temp, setTemp] = useState<Temp | null>(null);
  const [q, setQ] = useState("");

  const load = useCallback(async () => {
    try {
      const [u, l] = await Promise.all([adminApi.users(), adminApi.log(40)]);
      setUsers(u);
      setLog(l);
      setErr(null);
    } catch (e) {
      setErr(errorText(e));
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  const after = useCallback(async (msg?: string) => {
    await load();
    refreshChars();
    if (msg) toast("AMMINISTRAZIONE", [msg]);
  }, [load, refreshChars, toast]);

  const shown = useMemo(() => (users ?? []).filter((u) => matches(u, q)), [users, q]);

  if (!users) return err ? <Win title="Amministrazione"><InlineError message={err} /></Win> : <Loading />;
  const c = counts(users);

  return (
    <div className="amm-root">
      <div className="amm-main">
        <Win title="Account" right={
          <button type="button" className="btn primary amm-new" aria-expanded={creating} onClick={() => { setCreating((x) => !x); setTemp(null); }}>
            {creating ? "Chiudi" : "＋ Nuovo account"}
          </button>}>
          <div className="stack">
            <p className="amm-sum small" aria-label="Riepilogo">
              <span className="chip gold num">{c.master} Master</span>
              <span className="chip violet num">{c.player} Giocatori</span>
              {c.pending > 0 && <span className="chip warn num" title="Account con la password provvisoria ancora da cambiare">{c.pending} in attesa</span>}
              {c.inactive > 0 && <span className="chip bad num">{c.inactive} disattivati</span>}
            </p>
            {creating && (
              <NewAccount users={users} onCreated={(u, pw) => {
                setCreating(false);
                if (pw) setTemp({ name: u.display_name, username: u.username, password: pw });
                after(`Account «${u.username}» creato.`);
              }} />
            )}
            {temp && <TempCard t={temp} onClose={() => setTemp(null)} />}
            {err && <InlineError message={err} />}
            {users.length > 6 && (
              <input className="input amm-search" type="search" placeholder="Cerca per nome, nome utente o personaggio" aria-label="Cerca account"
                value={q} onChange={(e) => setQ(e.target.value)} />
            )}
            <ul className="amm-list">
              {shown.map((u) => (
                <li key={u.id} className={`amm-li${open === u.id ? " is-open" : ""}`}>
                  <UserRow u={u} open={open === u.id} onToggle={() => setOpen(open === u.id ? null : u.id)} />
                  {open === u.id && (
                    <UserEditor
                      u={u}
                      users={users}
                      onDone={(msg) => after(msg)}
                      onTemp={(pw) => { setTemp({ name: u.display_name, username: u.username, password: pw }); after(); }}
                      onRemoved={() => { setOpen(null); after(`Account «${u.username}» eliminato.`); }}
                    />
                  )}
                </li>
              ))}
              {!shown.length && <li className="muted small">Nessun account corrisponde alla ricerca.</li>}
            </ul>
          </div>
        </Win>
        <Inviti onDone={after} />
      </div>
      <div className="amm-side">
        <CampagnaMondo onDone={after} />
        <Assignments users={users} onDone={after} />
        <Win title="Registro">
          {log.length ? (
            <ol className="amm-log">
              {log.map((e) => (
                <li key={e.id} title={`${fullDate(e.at)} · ${e.actor}${e.detail ? `\n${e.detail}` : ""}`}>
                  <span className="muted xs num amm-log-when">{lastSeen(e.at)}</span>
                  <span className="amm-log-what small">
                    <b>{ACTION_LABELS[e.action] ?? e.action}</b> {e.target}
                    {e.detail && <span className="muted"> · {e.detail}</span>}
                  </span>
                </li>
              ))}
            </ol>
          ) : <p className="muted small">Nessuna operazione registrata.</p>}
        </Win>
      </div>
    </div>
  );
}

function UserRow({ u, open, onToggle }: { u: AdminUser; open: boolean; onToggle: () => void }) {
  const st = userState(u);
  const pgs = u.characters.map((c) => `${c.name} (Lv ${c.level})`).join(", ");
  const tip = [`@${u.username}`, `Ultimo accesso: ${fullDate(u.last_login_at)}`, `Creato: ${fullDate(u.created_at)}`,
    pgs ? `Personaggi: ${pgs}` : "Nessun personaggio",
    ...(u.invito ? [`Entrato con l'invito #${u.invito.id} (creato ${fullDate(u.invito.creato_at)})`] : [])].join("\n");
  return (
    <button type="button" className={`amm-row${u.active ? "" : " is-off"}`} aria-expanded={open} title={tip} onClick={onToggle}>
      <span className="amm-row-main">
        <span className="amm-row-name">{u.display_name}{u.is_self && <span className="muted xs"> (tu)</span>}</span>
        <span className="muted xs amm-mono amm-row-user">@{u.username}</span>
      </span>
      <span className={`chip ${u.role === "master" ? "gold" : "violet"}`}>{ROLE_LABEL[u.role]}</span>
      <span className={`chip ${st.tone} amm-hide-sm`}>{st.label}</span>
      <span className="muted xs num amm-hide-sm amm-row-pg">{u.characters.length ? `${u.characters.length} PG` : "—"}</span>
      <span className="muted xs num amm-row-seen">{lastSeen(u.last_login_at)}</span>
      <i className="caret" aria-hidden="true">▾</i>
    </button>
  );
}

function NewAccount({ users, onCreated }: { users: AdminUser[]; onCreated: (u: AdminUser, temp?: string) => void }) {
  const [username, setUsername] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<Role>("player");
  const [own, setOwn] = useState(false);
  const [pw, setPw] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const uErr = username ? usernameError(username, users) : null;

  async function submit(e: FormEvent) {
    e.preventDefault();
    const local = usernameError(username, users) ?? (own ? passwordError(pw, username) : null);
    if (local) { setErr(local); return; }
    setBusy(true);
    setErr(null);
    try {
      const res = await adminApi.create({ username: username.trim(), display_name: name.trim(), role, ...(own ? { password: pw } : {}) });
      onCreated(res.user, res.temporary_password);
    } catch (ex) {
      setErr(errorText(ex));
      setBusy(false);
    }
  }

  return (
    <form className="amm-panel stack" onSubmit={submit} noValidate aria-label="Nuovo account">
      <div className="amm-grid">
        <div className="field">
          <label className="label" htmlFor="na-user">Nome utente (per accedere)</label>
          <input className="input" id="na-user" autoCapitalize="off" spellCheck={false} autoComplete="off" maxLength={30} autoFocus
            value={username} aria-invalid={uErr ? true : undefined} onChange={(e) => setUsername(e.target.value)} />
          {uErr && <span className="hint bad">{uErr}</span>}
        </div>
        <div className="field">
          <label className="label" htmlFor="na-name">Nome visibile</label>
          <input className="input" id="na-name" maxLength={100} placeholder={username || "es. Luca"} value={name}
            onChange={(e) => setName(e.target.value)} />
        </div>
      </div>
      <div className="row">
        <span className="label" id="na-role">Ruolo</span>
        <RoleSeg value={role} onChange={setRole} labelledBy="na-role" />
      </div>
      <label className="row small amm-check">
        <input type="checkbox" checked={own} onChange={(e) => setOwn(e.target.checked)} />
        Scelgo io la password iniziale (altrimenti ne genero una provvisoria)
      </label>
      {own && (
        <div className="field">
          <label className="label" htmlFor="na-pw">Password iniziale</label>
          <input className="input" id="na-pw" type="password" autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} />
          <span className="hint">Al primo accesso dovrà comunque sceglierne una sua.</span>
        </div>
      )}
      {err && <p className="hint bad" role="alert">{err}</p>}
      <div className="row"><button type="submit" className="btn primary" disabled={busy}>{busy ? "Creazione…" : "Crea account"}</button></div>
    </form>
  );
}

function RoleSeg({ value, onChange, disabled, why, labelledBy }: {
  value: Role; onChange: (r: Role) => void; disabled?: boolean; why?: string | null; labelledBy: string;
}) {
  return (
    <div className="seg amm-seg" role="group" aria-labelledby={labelledBy} title={why ?? undefined}>
      {(["player", "master"] as Role[]).map((r) => (
        <button key={r} type="button" aria-pressed={value === r} disabled={disabled && value !== r} onClick={() => onChange(r)}>{ROLE_LABEL[r]}</button>
      ))}
    </div>
  );
}

function TempCard({ t, onClose }: { t: Temp; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(`Nome utente: ${t.username}\nPassword provvisoria: ${t.password}`);
      setCopied(true);
    } catch { /* appunti non disponibili: si copia a mano */ }
  }
  return (
    <div className="amm-temp" role="status">
      <span className="label">Credenziali per {t.name}</span>
      <dl className="amm-cred">
        <dt>Nome utente</dt><dd className="amm-mono">{t.username}</dd>
        <dt>Password provvisoria</dt><dd className="amm-mono amm-pw">{t.password}</dd>
      </dl>
      <p className="hint">Mostrata una sola volta: comunicala di persona o in privato. Al primo accesso dovrà sceglierne una nuova.</p>
      <div className="row">
        <button type="button" className="btn" onClick={copy}>{copied ? "Copiato ✓" : "Copia"}</button>
        <button type="button" className="btn ghost" onClick={onClose}>Fatto</button>
      </div>
    </div>
  );
}

/** D505: il link di rientro appena creato, mostrato una volta sola. */
function RientroCard({ name, url, scadeAt, onClose }: { name: string; url: string; scadeAt: string; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch { /* appunti non disponibili: si copia a mano */ }
  }
  return (
    <div className="amm-temp" role="status">
      <span className="label">Link di rientro per {name}</span>
      <p className="amm-mono amm-pw amm-link">{url}</p>
      <p className="hint">Mostrato una sola volta: mandalo in privato. Vale una volta sola e {scadenza(scadeAt)} ({fullDate(scadeAt)}).</p>
      <div className="row">
        <button type="button" className="btn" onClick={copy}>{copied ? "Copiato ✓" : "Copia il link"}</button>
        <button type="button" className="btn ghost" onClick={onClose}>Fatto</button>
      </div>
    </div>
  );
}

function UserEditor({ u, users, onDone, onTemp, onRemoved }: {
  u: AdminUser; users: AdminUser[]; onDone: (msg: string) => void; onTemp: (pw: string) => void; onRemoved: () => void;
}) {
  const [name, setName] = useState(u.display_name);
  const [username, setUsername] = useState(u.username);
  const [role, setRole] = useState<Role>(u.role);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // D505: il link di rientro chiede conferma nella pagina, poi si mostra una volta sola
  const [chiediRientro, setChiediRientro] = useState(false);
  const [rientro, setRientro] = useState<{ url: string; scade_at: string } | null>(null);
  useEffect(() => { setName(u.display_name); setUsername(u.username); setRole(u.role); }, [u]);

  const demoteWhy = blockReason(users, u, "demote");
  const offWhy = u.active ? blockReason(users, u, "deactivate") : null;
  const delWhy = blockReason(users, u, "delete");
  const resetWhy = blockReason(users, u, "reset");
  const rientroWhy = resetWhy ?? (u.active ? null : "Account disattivato: riattivalo prima.");
  const uErr = username !== u.username ? usernameError(username, users, u.id) : null;
  const dirty = name.trim() !== u.display_name || username.trim() !== u.username || role !== u.role;

  async function run(fn: () => Promise<void>) {
    setBusy(true);
    setErr(null);
    try { await fn(); } catch (ex) { setErr(errorText(ex)); } finally { setBusy(false); }
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    if (uErr) { setErr(uErr); return; }
    if (!name.trim()) { setErr("Il nome visibile non può essere vuoto."); return; }
    if (role !== u.role && !await conferma(role === "master"
      ? `Rendere ${u.display_name} Master? Vedrà tutte le schede, le richieste e questa pagina.`
      : `Togliere il ruolo di Master a ${u.display_name}?`)) return;
    run(async () => {
      const patch: Record<string, unknown> = {};
      if (name.trim() !== u.display_name) patch.display_name = name.trim();
      if (username.trim() !== u.username) patch.username = username.trim();
      if (role !== u.role) patch.role = role;
      await adminApi.patch(u.id, patch);
      onDone(role !== u.role ? `Ruolo di «${u.username}» cambiato: deve accedere di nuovo.` : "Account aggiornato.");
    });
  }

  return (
    <div className="amm-panel amm-editor">
      <form className="stack" onSubmit={save} noValidate>
        <div className="amm-grid">
          <div className="field">
            <label className="label" htmlFor={`ed-name-${u.id}`}>Nome visibile</label>
            <input className="input" id={`ed-name-${u.id}`} maxLength={100} value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor={`ed-user-${u.id}`}>Nome utente</label>
            <input className="input" id={`ed-user-${u.id}`} maxLength={30} autoCapitalize="off" spellCheck={false} value={username}
              aria-invalid={uErr ? true : undefined} onChange={(e) => setUsername(e.target.value)} />
            {uErr && <span className="hint bad">{uErr}</span>}
          </div>
        </div>
        <div className="row">
          <span className="label" id={`ed-role-${u.id}`}>Ruolo</span>
          <RoleSeg value={role} onChange={setRole} disabled={!!demoteWhy} why={demoteWhy} labelledBy={`ed-role-${u.id}`} />
          {demoteWhy && <span className="hint">{demoteWhy}</span>}
        </div>
        <div className="row"><button type="submit" className="btn primary" disabled={busy || !dirty}>Salva</button></div>
      </form>

      <div className="amm-meta small">
        <span><span className="muted">Personaggi: </span>
          {u.characters.length ? u.characters.map((c, i) => (
            <span key={c.id}>{i > 0 && ", "}<Link to={`/personaggi/${c.id}`}>{c.name}</Link> <span className="muted xs">Lv {c.level}</span></span>
          )) : <span className="muted">nessuno</span>}
        </span>
        <span className="muted xs">Ultimo accesso {fullDate(u.last_login_at)} · creato {fullDate(u.created_at)}</span>
        {u.rientro && !rientro && (
          <span className="muted xs" title={fullDate(u.rientro.scade_at)}>Link di rientro aperto: {scadenza(u.rientro.scade_at)}</span>
        )}
      </div>

      {chiediRientro && (
        <div className="amm-temp" role="group" aria-label="Conferma del link di rientro">
          <span className="label">Link di rientro per {u.display_name}</span>
          <p className="hint">
            Vale 24 ore e una volta sola: chi lo apre sceglie una password nuova ed entra, e i suoi altri dispositivi escono.
            {u.rientro ? " Il link ancora aperto smette di valere." : ""} La password attuale vale finché il link non si usa.
          </p>
          <div className="row">
            <button type="button" className="btn primary" disabled={busy}
              onClick={() => run(async () => {
                const res = await adminApi.rientro(u.id);
                setChiediRientro(false);
                setRientro({ url: linkInvito(window.location.origin, res.percorso), scade_at: res.rientro.scade_at });
                onDone(`Link di rientro per «${u.username}» creato.`);
              })}>
              Genera il link
            </button>
            <button type="button" className="btn ghost" disabled={busy} onClick={() => setChiediRientro(false)}>Annulla</button>
          </div>
        </div>
      )}
      {rientro && <RientroCard name={u.display_name} url={rientro.url} scadeAt={rientro.scade_at} onClose={() => setRientro(null)} />}

      <div className="amm-acts">
        <button type="button" className="btn" disabled={busy || !!resetWhy} title={resetWhy ?? "Genera una password provvisoria e chiude le sue sessioni"}
          onClick={async () => await conferma(`Generare una password provvisoria per ${u.display_name}? Quella attuale smette di funzionare.`)
            && run(async () => { onTemp((await adminApi.resetPassword(u.id)).temporary_password ?? ""); })}>
          Password provvisoria
        </button>
        <button type="button" className="btn" disabled={busy || !!rientroWhy || chiediRientro} aria-expanded={chiediRientro}
          title={rientroWhy ?? "Un link per scegliere una password nuova: vale 24 ore, una volta sola"}
          onClick={() => { setRientro(null); setChiediRientro(true); }}>
          Link di rientro
        </button>
        <button type="button" className="btn" disabled={busy} title="Chiude le sessioni aperte su tutti i suoi dispositivi"
          onClick={() => run(async () => { await adminApi.logoutAll(u.id); onDone(`«${u.username}» disconnesso da tutti i dispositivi.`); })}>
          Disconnetti ovunque
        </button>
        {u.active ? (
          <button type="button" className="btn danger" disabled={busy || !!offWhy} title={offWhy ?? "Non potrà più accedere; i suoi dati restano"}
            onClick={async () => await conferma(`Disattivare ${u.display_name}? Non potrà più accedere; personaggi, diario e richieste restano.`)
              && run(async () => { await adminApi.patch(u.id, { active: false }); onDone(`«${u.username}» disattivato.`); })}>
            Disattiva
          </button>
        ) : (
          <button type="button" className="btn" disabled={busy}
            onClick={() => run(async () => { await adminApi.patch(u.id, { active: true }); onDone(`«${u.username}» riattivato.`); })}>
            Riattiva
          </button>
        )}
        <button type="button" className="btn danger ghost" disabled={busy || !!delWhy}
          title={delWhy ?? "Solo per account mai usati (senza tiri, diario o richieste)"}
          onClick={async () => await conferma(`Eliminare definitivamente l'account «${u.username}»? Non si può annullare.`)
            && run(async () => { await adminApi.remove(u.id); onRemoved(); })}>
          Elimina
        </button>
      </div>
      <InlineError message={err} />
    </div>
  );
}

function Assignments({ users, onDone }: { users: AdminUser[]; onDone: (msg: string) => void }) {
  const [busy, setBusy] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const chars = useMemo(() => users.flatMap((u) => u.characters.map((c) => ({ ...c, owner: u })))
    .sort((a, b) => a.name.localeCompare(b.name, "it")), [users]);
  const owners = users.filter((u) => u.active);

  async function assign(charId: number, charName: string, from: AdminUser, toId: number) {
    const to = users.find((u) => u.id === toId);
    if (!to || to.id === from.id) return;
    if (!await conferma(`Assegnare ${charName} a ${to.display_name}? ${from.display_name} non lo vedrà più.`)) return;
    setBusy(charId);
    setErr(null);
    try {
      await adminApi.assign(charId, toId);
      onDone(`${charName} ora è di ${to.display_name}.`);
    } catch (ex) {
      setErr(errorText(ex));
    } finally {
      setBusy(null);
    }
  }

  return (
    <Win title="Personaggi">
      {chars.length ? (
        <ul className="amm-chars">
          {chars.map((c) => (
            <li key={c.id} className="amm-char" title={`${c.name} · ${c.classe} · Lv ${c.level}\nGiocatore: ${c.owner.display_name} (@${c.owner.username})`}>
              <span className="amm-char-main">
                <Link to={`/personaggi/${c.id}`} className="amm-char-name">{c.name}</Link>
                <span className="muted xs">{c.classe} · Lv {c.level}</span>
              </span>
              <select className="input amm-owner" aria-label={`Giocatore di ${c.name}`} value={c.owner.id} disabled={busy === c.id}
                onChange={(e) => assign(c.id, c.name, c.owner, Number(e.target.value))}>
                {!c.owner.active && <option value={c.owner.id}>{c.owner.display_name} (disattivato)</option>}
                {owners.map((o) => <option key={o.id} value={o.id}>{o.display_name}{o.role === "master" ? " (Master)" : ""}</option>)}
              </select>
            </li>
          ))}
        </ul>
      ) : <p className="muted small">Nessun personaggio nella campagna.</p>}
      <InlineError message={err} />
    </Win>
  );
}

/* Inviti (D487): il Master genera un link che un giocatore nuovo usa una volta sola per crearsi l'account.
   Il link intero si vede solo appena creato; nell'elenco restano gli inviti aperti, con «Ritira». */
function Inviti({ onDone }: { onDone: (msg?: string) => void }) {
  const [list, setList] = useState<Invito[] | null>(null);
  const [creating, setCreating] = useState(false);
  const [link, setLink] = useState<{ url: string; invito: Invito } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | null>(null);

  const load = useCallback(async () => {
    try { setList(await adminApi.inviti()); } catch (e) { setErr(errorText(e)); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function ritira(i: Invito) {
    if (!await conferma(`Ritirare l'invito #${i.id}? Il link smetterà di funzionare.`)) return;
    setBusy(i.id);
    setErr(null);
    try {
      await adminApi.ritiraInvito(i.id);
      if (link?.invito.id === i.id) setLink(null);
      await load();
      onDone(`Invito #${i.id} ritirato.`);
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(null);
    }
  }

  return (
    <Win title="Inviti" right={
      <button type="button" className="btn primary amm-new" aria-expanded={creating} onClick={() => { setCreating((x) => !x); setLink(null); }}>
        {creating ? "Chiudi" : "✉ Invita un giocatore"}
      </button>}>
      <div className="stack">
        {creating && (
          <NewInvito onCreated={(url, invito) => {
            setCreating(false);
            setLink({ url, invito });
            load();
            onDone(`Invito #${invito.id} creato.`);
          }} />
        )}
        {link && <LinkCard url={link.url} invito={link.invito} onClose={() => setLink(null)} />}
        {err && <InlineError message={err} />}
        {list === null ? <Loading /> : list.length ? (
          <ul className="amm-chars" aria-label="Inviti aperti">
            {list.map((i) => (
              <li key={i.id} className="amm-char" title={`Invito #${i.id}\nCreato: ${fullDate(i.creato_at)}${i.creato_da ? ` da ${i.creato_da.display_name}` : ""}\nScade: ${fullDate(i.scade_at)}`}>
                <span className="amm-char-main">
                  <span className="amm-char-name">{i.nome_suggerito || `Invito #${i.id}`}</span>
                  <span className="muted xs">{scadenza(i.scade_at)}</span>
                </span>
                <button type="button" className="btn danger ghost" disabled={busy === i.id} onClick={() => ritira(i)}>Ritira</button>
              </li>
            ))}
          </ul>
        ) : <p className="muted small">Nessun invito aperto.</p>}
      </div>
    </Win>
  );
}

function NewInvito({ onCreated }: { onCreated: (url: string, invito: Invito) => void }) {
  const [giorni, setGiorni] = useState(String(GIORNI_PREDEFINITI));
  const [nome, setNome] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const g = giorniValidi(giorni);
    if (g === null) { setErr(`La scadenza va da ${GIORNI_MIN} a ${GIORNI_MAX} giorni.`); return; }
    setBusy(true);
    setErr(null);
    try {
      const res = await adminApi.invita({ giorni: g, nome_suggerito: nome.trim() });
      onCreated(linkInvito(window.location.origin, res.percorso), res.invito);
    } catch (ex) {
      setErr(errorText(ex));
      setBusy(false);
    }
  }

  return (
    <form className="amm-panel stack" onSubmit={submit} noValidate aria-label="Nuovo invito">
      <div className="amm-grid">
        <div className="field">
          <label className="label" htmlFor="ni-nome">Nome mostrato suggerito (facoltativo)</label>
          <input className="input" id="ni-nome" maxLength={100} placeholder="es. Luca" value={nome} autoFocus
            onChange={(e) => setNome(e.target.value)} />
        </div>
        <div className="field">
          <label className="label" htmlFor="ni-giorni">Scade dopo (giorni)</label>
          <input className="input" id="ni-giorni" type="number" min={GIORNI_MIN} max={GIORNI_MAX} step={1} value={giorni}
            onChange={(e) => setGiorni(e.target.value)} />
        </div>
      </div>
      <span className="hint">Il link vale una volta sola: chi lo apre sceglie nome utente e password, e l'account nasce giocatore.</span>
      {err && <p className="hint bad" role="alert">{err}</p>}
      <div className="row"><button type="submit" className="btn primary" disabled={busy}>{busy ? "Creazione…" : "Crea il link"}</button></div>
    </form>
  );
}

function LinkCard({ url, invito, onClose }: { url: string; invito: Invito; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch { /* appunti non disponibili: si copia a mano */ }
  }
  return (
    <div className="amm-temp" role="status">
      <span className="label">Link d'invito{invito.nome_suggerito ? ` per ${invito.nome_suggerito}` : ""}</span>
      <p className="amm-mono amm-pw amm-link">{url}</p>
      <p className="hint">Mostrato una sola volta: mandalo in privato. Vale per un solo account e {scadenza(invito.scade_at)} ({fullDate(invito.scade_at)}).</p>
      <div className="row">
        <button type="button" className="btn" onClick={copy}>{copied ? "Copiato ✓" : "Copia il link"}</button>
        <button type="button" className="btn ghost" onClick={onClose}>Fatto</button>
      </div>
    </div>
  );
}

/** D516, D726: il nome della campagna e quello del suo mondo, dati del Master. Il mondo vuoto = non definito. */
function CampagnaMondo({ onDone }: { onDone: () => void }) {
  const toast = useToast();
  const { mondo, campagna, ricaricaCampagna } = useAppData();
  const [nome, setNome] = useState(campagna);
  const [testo, setTesto] = useState(mondo);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { setNome(campagna); }, [campagna]);
  useEffect(() => { setTesto(mondo); }, [mondo]);
  const nuovoNome = nome.trim() !== campagna;
  const nuovoMondo = testo.trim() !== mondo;
  const cambiato = (nuovoNome && nome.trim() !== "") || (nuovoMondo && !nuovoNome);

  async function salva(e: FormEvent) {
    e.preventDefault();
    if (!cambiato) return;
    setBusy(true);
    setErr(null);
    try {
      const r = await api.modificaCampagna({
        ...(nuovoNome ? { nome: nome.trim() } : {}), ...(nuovoMondo ? { mondo: testo.trim() || null } : {}),
      });
      await ricaricaCampagna();
      toast("Campagna", [
        ...(nuovoNome ? [`La campagna si chiama «${r.nome}».`] : []),
        ...(nuovoMondo ? [r.mondo ? `Il mondo si chiama «${r.mondo}».` : "Il nome del mondo è tolto."] : []),
      ]);
      onDone();
    } catch (x) {
      setErr(errorText(x));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Win title="Campagna">
      <form className="stack" onSubmit={salva}>
        <label className="field">
          <span className="small">Nome della campagna</span>
          <input className="input" value={nome} maxLength={120} required onChange={(e) => setNome(e.target.value)} />
        </label>
        <label className="field">
          <span className="small">Nome del mondo</span>
          <input className="input" value={testo} maxLength={120} placeholder="Non definito"
            title="Si legge sotto il logo e nel benvenuto di un PG nuovo. Vuoto: non definito."
            onChange={(e) => setTesto(e.target.value)} />
        </label>
        {err && <InlineError message={err} />}
        <div className="row"><button type="submit" className="btn primary" disabled={busy || !cambiato}>{busy ? "Salvo…" : "Salva"}</button></div>
      </form>
    </Win>
  );
}
