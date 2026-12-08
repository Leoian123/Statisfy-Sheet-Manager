/* D508 — Le persone dopo il tavolo: gli altri nomi di un PNG (ognuno si rivela come un dato) e gli status addosso
   (In custodia, In arresto, Fuggito… dal catalogo), nell'archivio del Master. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { pngApi } from "../../api/png";
import { durataDi, statusApi, type Addosso, type StatusDef } from "../../api/status";
import type { Npc } from "../../api/types";
import { RivelaA } from "../visione/RivelaA";

type Fai = <T>(f: () => Promise<T>, ok?: (r: T) => void) => Promise<void>;

/** Gli altri nomi: il giocatore vede «ultimo rivelato (gli altri)», il Master tutti. Un nome parte nascosto. */
export function AliasPng({ n, busy, onCambio, fai }: { n: Npc; busy: boolean; onCambio: (x: Npc) => void; fai: Fai }) {
  const [nome, setNome] = useState("");
  const alias = n.alias ?? [];
  const aggiungi = () => {
    const v = nome.trim();
    if (!v) return;
    void fai(() => pngApi.aggiungiAlias(n.id, v), (r) => { onCambio(r.npc); setNome(""); });
  };
  return (
    <div className="stack">
      <span className="label" title="Ogni nome si rivela come un dato: il giocatore vede per primo l'ultimo che ha scoperto, gli altri fra parentesi (D508)">Altri nomi</span>
      {alias.length > 0 && (
        <ul className="lu-list">
          {alias.map((a) => (
            <li key={a.id} className="row">
              <span style={{ flex: 1 }}>{a.nome}</span>
              <RivelaA dato={{ tipo: "alias", id: a.id, nome: `${a.nome}, altro nome di ${n.name}` }} className="btn ghost" />
              <button type="button" className="btn ghost" disabled={busy} aria-label={`Togli ${a.nome}`}
                onClick={() => void fai(() => pngApi.togliAlias(a.id), (r) => onCambio(r.npc))}>×</button>
            </li>
          ))}
        </ul>
      )}
      <div className="row">
        <input className="input" maxLength={100} value={nome} placeholder="Un altro nome (es. Merrow)" aria-label={`Altro nome di ${n.name}`}
          onChange={(e) => setNome(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); aggiungi(); } }} />
        <button type="button" className="btn" disabled={busy || !nome.trim()} onClick={aggiungi}>Aggiungi</button>
      </div>
    </div>
  );
}

/** Gli status addosso al PNG, dal catalogo: si danno perenni (finché il Master non li toglie) e si tolgono. */
export function StatusPng({ id }: { id: number }) {
  const [addosso, setAddosso] = useState<Addosso | null>(null);
  const [catalogo, setCatalogo] = useState<StatusDef[]>([]);
  const [scelto, setScelto] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    statusApi.addosso("npc", id).then(setAddosso).catch((e) => setErr(errorText(e)));
    statusApi.catalogo().then((c) => setCatalogo(c.status.filter((s) => !s.archiviata).sort((a, b) => a.nome.localeCompare(b.nome)))).catch(() => setCatalogo([]));
  }, [id]);
  async function fai(f: () => Promise<Addosso>) {
    setBusy(true); setErr(null);
    try { setAddosso(await f()); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <div className="stack">
      {addosso && (addosso.status.length
        ? <ul className="lu-list scroll-y">
            {addosso.status.map((s, i) => (
              <li key={s.id ?? `t${i}`} className="row" title={s.descrizione}>
                <span style={{ flex: 1 }}>{s.nome}{s.stack > 1 ? ` ×${s.stack}` : ""} <span className="xs muted">{durataDi(s)}</span></span>
                {s.id != null && <button type="button" className="btn ghost" disabled={busy} aria-label={`Togli ${s.nome}`}
                  onClick={() => void fai(() => statusApi.rimuovi(s.id!))}>×</button>}
              </li>
            ))}
          </ul>
        : <p className="small muted">Nessuno status.</p>)}
      <div className="row">
        <select className="input" value={scelto} style={{ flex: 1 }} aria-label="Status da dare" onChange={(e) => setScelto(e.target.value)}>
          <option value="">Dai uno status… (es. In custodia)</option>
          {catalogo.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
        </select>
        <button type="button" className="btn" disabled={busy || !scelto}
          onClick={() => void fai(() => statusApi.applica("npc", id, { status: Number(scelto), perenne: true })).then(() => setScelto(""))}>Dai</button>
      </div>
      {err && <p className="hint bad" role="alert">{err}</p>}
    </div>
  );
}
