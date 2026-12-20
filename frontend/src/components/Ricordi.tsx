/* D587, D588 — Che cosa un PG o un PNG ricorda: ciò che ha visto, com'era, quando e da dove l'ha saputo. Non si aggiorna
   da solo e non dice mai «superato» o «falso»: quello spetta a chi gioca. `su` = solo i ricordi di quella persona.
   Ogni ricordo si può raccontare (D591). Il Master vede da dove viene un racconto, e toglie un ricordo scritto per sbaglio.
   Si carica quando si apre. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { ricordiApi, type Chi, type Esistenza, type Ricordo, type Su } from "../api/ricordi";
import { useAuth } from "../auth/AuthContext";
import { testoBreve } from "../lib/calendario";
import { daDove, daMostrare, diPrima, raggruppa } from "../lib/ricordi";
import { Catena } from "./Catena";
import { Racconta } from "./Racconta";
import { InlineError, Loading } from "./Status";

const quando = (r: Ricordo): string => r.saputo != null
  ? `notizia del ${testoBreve(r.ora)}, saputa il ${testoBreve(r.saputo)}`
  : r.vista_fino > r.ora ? `${testoBreve(r.ora)}, uguale fino a ${testoBreve(r.vista_fino)}` : testoBreve(r.ora);

export function Ricordi({ chi, su, titolo, aperto = false }: { chi: Chi; su?: Su; titolo: string; aperto?: boolean }) {
  const { user } = useAuth();
  const [open, setOpen] = useState(aperto);
  const [righe, setRighe] = useState<Ricordo[] | null>(null);
  const [esistenze, setEsistenze] = useState<Esistenza[]>([]);
  const [cerca, setCerca] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [racconto, setRacconto] = useState<number | null>(null);
  const [fatto, setFatto] = useState<string | null>(null);
  const { tipo, id } = chi;
  const suTipo = su?.tipo, suId = su?.id;
  useEffect(() => {
    if (!open) return;
    let vivo = true;
    setRighe(null);
    setErr(null);
    ricordiApi.di({ tipo, id }, suTipo && suId ? { tipo: suTipo, id: suId } : undefined)
      .then((r) => { if (vivo) setRighe(r); }, (e) => { if (vivo) setErr(errorText(e)); });
    setEsistenze([]);
    if (!suTipo) ricordiApi.esistenze({ tipo, id }).then((r) => { if (vivo) setEsistenze(r); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [open, tipo, id, suTipo, suId]);
  const gruppi = useMemo(() => {
    const t = cerca.trim().toLowerCase();
    return raggruppa(righe ?? []).filter((g) => !t || g.nome.toLowerCase().includes(t)
      || g.voci.some((v) => v.ultimo.testo.toLowerCase().includes(t)));
  }, [righe, cerca]);
  const togli = async (r: Ricordo) => {
    setErr(null);
    try {
      await ricordiApi.togli(r.id);
      setRighe((x) => x?.filter((y) => y.id !== r.id) ?? x);
    } catch (e) { setErr(errorText(e)); }
  };
  const riga = (r: Ricordo, campo: string, nomeGruppo: string) => (
    <li key={r.id}>
      <span style={{ flex: 1, minWidth: 0 }}>
        <span className="label">{campo}</span>{" "}
        {r.testo || (r.campo ? "" : r.nome)}
        {r.campo !== "" && r.nome !== nomeGruppo && <span className="muted small"> · di «{r.nome}»</span>}
        <br /><span className="muted xs">{quando(r)} · {daDove(r)}</span>
        {r.catena && <Catena righe={r.catena} />}
      </span>
      {r.si_racconta && racconto !== r.id && (
        <button type="button" className="btn ghost" aria-label={`Racconta: ${campo} di ${r.nome}`} title="A un altro personaggio, o nell'archivio di una tua organizzazione"
          onClick={() => { setFatto(null); setRacconto(r.id); }}>Racconta</button>
      )}
      {user?.role === "master" && (
        <button type="button" className="btn ghost" aria-label={`Togli il ricordo: ${campo} di ${r.nome}`}
          title="Toglie un ricordo scritto per sbaglio" onClick={() => void togli(r)}>×</button>
      )}
      {racconto === r.id && <Racconta chi={{ tipo, id }} r={r} chiudi={() => setRacconto(null)} onFatto={(t) => { setRacconto(null); setFatto(t); }} />}
    </li>
  );
  return (
    <details className="stack" open={open} onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}>
      <summary className="label" title="Ciò che ha visto, com'era quando l'ha visto: non si aggiorna da solo (D587)">{titolo}</summary>
      <InlineError message={err} />
      {fatto && <p className="small" role="status">{fatto}</p>}
      {open && !righe && !err && <Loading text="Si cerca nella memoria…" />}
      {esistenze.length > 0 && (
        <section className="stack" aria-label="Ciò che sa solo che c'è">
          <b title="D596: sa che c'è, non che cosa">Sa che c'è, non che cosa</b>
          <ul className="lu-list scroll-y" style={{ maxHeight: 160 }}>{esistenze.map((x) => <li key={x.id}>{x.testo}</li>)}</ul>
        </section>
      )}
      {righe && righe.length === 0 && <p className="xs muted">Ancora nessun ricordo.</p>}
      {righe && !su && righe.length > 8 && (
        <input className="input" type="search" value={cerca} onChange={(e) => setCerca(e.target.value)}
          placeholder="Cerca nei ricordi…" aria-label="Cerca nei ricordi" />
      )}
      <div className="stack scroll-y" style={{ maxHeight: "min(60vh, 480px)" }}>
        {gruppi.map((g) => {
          const prima = diPrima(g);
          return (
            <section key={g.chiave} className="stack" aria-label={`Ricordi di ${g.nome}`}>
              {!su && <b>{g.nome}</b>}
              <ul className="lu-list">{daMostrare(g).map((v) => riga(v.ultimo, v.nome, g.nome))}</ul>
              {prima.length > 0 && (
                <details>
                  <summary className="small muted">Prima ({prima.length})</summary>
                  <ul className="lu-list">{prima.map((x) => riga(x.r, x.campo, g.nome))}</ul>
                </details>
              )}
            </section>
          );
        })}
      </div>
    </details>
  );
}
