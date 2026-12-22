/* D589, D590 — Le personalità di un PNG, nell'archivio del Master: aggiungerne una (nuova, o un PNG che c'è già),
   scegliere quale è in scena, dire a un PG che sono la stessa persona, separarle. Chi gioca non vede niente di tutto
   questo finché il Master non glielo rivela. */
import { useEffect, useState } from "react";
import { pngApi } from "../../api/png";
import type { Npc } from "../../api/types";
import { useAppData } from "../../auth/AppData";
import { nomiDi, note, senzaCorpo } from "../../lib/personalita";

type Fai = <T>(f: () => Promise<T>, ok?: (r: T) => void) => Promise<void>;

export function PersonalitaPng({ n, altri, busy, fai, onCambio, onApri }: {
  n: Npc; altri: Npc[]; busy: boolean; fai: Fai; onCambio: () => void; onApri: (id: number) => void;
}) {
  const { chars } = useAppData();
  const [nome, setNome] = useState("");
  const [unito, setUnito] = useState("");
  const [pg, setPg] = useState("");
  const [quali, setQuali] = useState<number[]>([]);
  const p = n.personalita ?? null;
  useEffect(() => { setNome(""); setUnito(""); setPg(""); }, [n.id]);
  const scegliPg = (v: string) => { setPg(v); setQuali(p && v ? (note(p, Number(v)).length ? note(p, Number(v)) : p.tutte.map((x) => x.id)) : []); };
  const rivela = (pgId: number, ids: number[]) => void fai(() => pngApi.identita(n.id, pgId, ids), () => { setPg(""); onCambio(); });
  const nomePg = (id: number) => (chars ?? []).find((c) => c.id === id)?.name ?? `PG ${id}`;
  const daUnire = altri.filter((x) => !x.personalita && x.id !== n.id);
  return (
    <div className="stack">
      <span className="label" title="Chi ne incontra una non sa delle altre: sulla sua mappa sono persone diverse. Vita, statistiche, abilità, oggetti e memoria sono in comune (D589, D590)">Personalità</span>
      {p && (
        <ul className="lu-list" aria-label={`Personalità di ${p.corpo.nome}`}>
          {p.tutte.map((x) => (
            <li key={x.id}>
              <span style={{ flex: 1 }}>
                {x.id === n.id ? <b>{x.nome}</b>
                  : <button type="button" className="btn ghost" title={`Apre la scheda di ${x.nome}`} onClick={() => onApri(x.id)}>{x.nome}</button>}
                {x.id === p.corpo.id && <span className="muted small"> · ha il corpo</span>}
              </span>
              {x.id === p.in_scena_id
                ? <span className="chip good" title="Chi incontra questo PNG adesso incontra questa personalità">in scena</span>
                : <button type="button" className="btn" disabled={busy} onClick={() => void fai(() => pngApi.inScena(x.id), onCambio)}>Metti in scena</button>}
              {x.id !== p.corpo.id && (
                <button type="button" className="btn ghost" disabled={busy} title="Torna un PNG a sé, con un corpo suo" aria-label={`Separa ${x.nome}`}
                  onClick={() => void fai(() => pngApi.separa(x.id), onCambio)}>Separa</button>
              )}
            </li>
          ))}
        </ul>
      )}
      {p && (
        <>
          <span className="label">Chi sa che sono la stessa persona</span>
          {p.sanno.length > 0 ? (
            <ul className="lu-list">
              {p.sanno.map((s) => (
                <li key={s.pg_id}>
                  <span style={{ flex: 1 }}>{nomePg(s.pg_id)} <span className="muted small">· {nomiDi(p, s.npc_ids)}</span></span>
                  <button type="button" className="btn ghost" disabled={busy} aria-label={`${nomePg(s.pg_id)} non lo sa più`} onClick={() => rivela(s.pg_id, [])}>×</button>
                </li>
              ))}
            </ul>
          ) : <p className="xs muted">Ancora nessuno.</p>}
          <div className="row">
            <select className="input" value={pg} disabled={busy} aria-label="A chi rivelare che sono la stessa persona" onChange={(e) => scegliPg(e.target.value)}>
              <option value="">A chi lo riveli?</option>
              {(chars ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <button type="button" className="btn" disabled={busy || !pg || quali.length < 2} onClick={() => rivela(Number(pg), quali)}>Rivela</button>
          </div>
          {pg && p.tutte.length > 2 && (
            <div className="row" role="group" aria-label="Quali personalità">
              {p.tutte.map((x) => (
                <label key={x.id} className="small"><input type="checkbox" checked={quali.includes(x.id)}
                  onChange={(e) => setQuali(e.target.checked ? [...quali, x.id] : quali.filter((i) => i !== x.id))} /> {x.nome}</label>
              ))}
            </div>
          )}
        </>
      )}
      {!senzaCorpo(n) && (
        <>
          <div className="row">
            <input className="input" maxLength={100} value={nome} placeholder="Un'altra personalità (es. Diapason)" aria-label={`Nuova personalità di ${n.name}`}
              onChange={(e) => setNome(e.target.value)} />
            <button type="button" className="btn" disabled={busy || !nome.trim()}
              onClick={() => void fai(() => pngApi.nuovaPersonalita(n.id, { nome: nome.trim() }), () => { setNome(""); onCambio(); })}>Aggiungi</button>
          </div>
          {daUnire.length > 0 && (
            <div className="row">
              <select className="input" value={unito} disabled={busy} aria-label={`Un PNG che in realtà è ${n.name}`} onChange={(e) => setUnito(e.target.value)}>
                <option value="">…oppure un PNG che c'è già</option>
                {daUnire.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
              </select>
              <button type="button" className="btn" disabled={busy || !unito} title="Vita, statistiche e oggetti diventano quelli di questo PNG; i suoi restano da parte e tornano se le separi"
                onClick={() => void fai(() => pngApi.nuovaPersonalita(n.id, { npc_id: Number(unito) }), () => { setUnito(""); onCambio(); })}>È la stessa persona</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

/** Un PNG senza scheda della sezione PNG (una personalità nata qui, un PNG scritto a mano): ciò che si scrive di lui. */
export function DatiBrevi({ n, posti, busy, fai, onCambio }: {
  n: Npc; posti: { id: number; nome: string }[]; busy: boolean; fai: Fai; onCambio: (x: Npc) => void;
}) {
  const [campi, setCampi] = useState({ name: n.name, role: n.role, note: n.note });
  useEffect(() => { setCampi({ name: n.name, role: n.role, note: n.note }); }, [n.id, n.name, n.role, n.note]);
  const salva = (k: "name" | "role" | "note") => {
    const v = campi[k].trim();
    if (v === n[k]) return;
    if (k === "name" && !v) { setCampi({ ...campi, name: n.name }); return; }
    void fai(() => pngApi.correggi(n.id, { [k]: v }), onCambio);
  };
  const campo = (k: "name" | "role" | "note") => ({ value: campi[k], onBlur: () => salva(k),
    onChange: (e: { target: { value: string } }) => setCampi({ ...campi, [k]: e.target.value }) });
  return (
    <div className="stack">
      <label className="png-f"><span className="label">Nome</span><input className="input" maxLength={100} {...campo("name")} /></label>
      <label className="png-f"><span className="label">Ruolo</span><input className="input" maxLength={200} {...campo("role")} /></label>
      <label className="png-f"><span className="label">Aspetto e note</span><textarea className="input" rows={3} maxLength={4000} {...campo("note")} /></label>
      {posti.length > 0 && (
        <label className="png-f png-vive"><span className="label">Vive a</span>
          <select className="input" disabled={busy} value={n.possedimento?.id ?? ""} aria-label={`Dove vive ${n.name}`}
            onChange={(e) => void fai(() => pngApi.correggi(n.id, { possedimento_id: e.target.value ? Number(e.target.value) : null }), onCambio)}>
            <option value="">— nessun possedimento</option>
            {posti.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
          </select>
        </label>
      )}
      <p className="xs muted">I campi si salvano da soli quando esci dal campo.</p>
    </div>
  );
}
