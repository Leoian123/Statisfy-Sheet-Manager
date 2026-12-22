/* I presenti dei PG sulla plancia del Master (D468–D474): l'orologio (l'ora del mondo), la frontiera (il presente più
   indietro fra chi conta), ogni PG come un cursore sullo stesso asse, il fermo nel tempo, la conta della frontiera,
   gli avvisi degli eventi con partecipanti e i contatti da decidere. Righe compatte, il dettaglio al passaggio. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { backlashApi, type FasciaBacklash } from "../../api/backlash";
import { presentiApi, type Contatto, type QuadroPresenti, type SceltaContatto } from "../../api/presenti";
import { posizioni, scartoBreve, testoContatto, testoRecupero } from "../../lib/presenti";
import { conferma } from "../../lib/conferma";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import "../../styles/missioni.css";
import "../../styles/presenti.css";

export function Presenti() {
  const toast = useToast();
  const [q, setQ] = useState<QuadroPresenti | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [fasce, setFasce] = useState<FasciaBacklash[]>([]);
  const carica = useCallback(async () => {
    try { setQ(await presentiApi.quadro()); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, []);
  usePolling(carica, 30000, [carica], true);  // un gesto può aver mosso l'orologio
  useEffect(() => { backlashApi.fasce().then((x) => setFasce(x.fasce)).catch(() => setFasce([])); }, []);

  async function run(fn: () => Promise<QuadroPresenti | unknown>) {
    setBusy(true);
    try {
      const out = await fn();
      if (out && typeof out === "object" && "presenti" in out) setQ(out as QuadroPresenti); else await carica();
    } catch (e) { toast("TEMPO", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }

  /** D569: chi rientra nella conta ed è indietro riparte dalla frontiera: non si disfa, quindi si chiede. */
  async function cambiaConta(x: QuadroPresenti["presenti"][number], inConta: boolean) {
    const indietro = inConta && q?.frontiera != null && x.ora < q.frontiera.ora;
    if (indietro && !(await conferma(`${x.nome} riparte dalla frontiera (${q?.frontiera?.calendario}) e vive riposando il tempo che gli manca: quei giorni non li potrà più giocare. Rimetterlo nella conta?`))) return;
    await run(() => presentiApi.conta(x.id, inConta));
  }

  if (!q) return (
    <section className="win pl-sec" data-sec="gruppo" aria-labelledby="pl-pr"><header className="win-h" id="pl-pr">Presenti</header>
      <div className="win-b"><InlineError message={err} />{!err && <Loading />}</div></section>
  );
  const ore = [q.orologio.ora, ...q.presenti.map((x) => x.ora), ...(q.frontiera ? [q.frontiera.ora] : [])];
  const pos = posizioni(ore);
  const divergono = new Set(q.presenti.map((x) => x.ora)).size > 1 || q.presenti.some((x) => x.ora !== q.orologio.ora);
  const avvisi = q.avvisi_eventi.length + q.contatti.length;
  return (
    <section className="win pl-sec pr-plancia" data-sec="gruppo" aria-labelledby="pl-pr">
      <header className="win-h" id="pl-pr">Presenti
        <span className="spacer" />
        {avvisi > 0 && <span className="chip warn" title="Avvisi di contatto ed eventi da vedere">{avvisi}</span>}
      </header>
      <div className="win-b">
        <InlineError message={err} />
        <p className="xs muted pr-righe">
          <span title="L'ora del mondo: la muove il Master per gli eventi del mondo (D468)">Orologio: {q.orologio.calendario}</span>
          <span title="Il presente più indietro fra i PG che contano: sotto, la storia è fissata (D470)">
            Frontiera: {q.frontiera ? q.frontiera.calendario : "nessuno conta"}</span>
        </p>
        {divergono && (
          <div className="pr-asse" role="img" aria-label="I presenti sullo stesso asse">
            <span className="pr-mark pr-orologio" style={{ left: `${pos(q.orologio.ora)}%` }} title={`Orologio: ${q.orologio.calendario}`} />
            {q.frontiera && <span className="pr-mark pr-frontiera" style={{ left: `${pos(q.frontiera.ora)}%` }} title={`Frontiera: ${q.frontiera.calendario}`} />}
            {q.presenti.map((x) => (
              <span key={x.id} className={`pr-cursore${x.fermo ? " fermo" : ""}${x.conta ? "" : " fuori"}`} style={{ left: `${pos(x.ora)}%` }}
                title={`${x.nome}: ${x.calendario}`}>{x.nome.slice(0, 2)}</span>
            ))}
          </div>
        )}
        <ul className="pr-lista scroll-y">
          {q.presenti.map((x) => (
            <li key={x.id} className="pr-riga" title={[`${x.nome}: ${x.calendario}`, x.gruppo ? `Gruppo: ${x.gruppo.nome}` : "",
              x.escluso_da ? `Non conta durante «${x.escluso_da.testo || "l'evento"}» (non partecipa)` : ""].filter(Boolean).join("\n")}>
              <span className="small pr-nome">{x.nome}</span>
              {/* rilievo 12 del 16/12: lo scarto dice rispetto a che cosa */}
              <span className="xs muted mono" title="Distanza dalla frontiera: il presente più indietro fra chi conta (D470)">
                {x.scarto != null && scartoBreve(x.scarto) !== "—" ? `${scartoBreve(x.scarto)} ${x.scarto < 0 ? "dietro" : "oltre"} la frontiera` : scartoBreve(x.scarto)}</span>
              {x.fermo && <span className="chip violet" title="Fermo nel tempo: non vive tempo (D471)">fermo</span>}
              {x.escluso_da && <span className="chip muted">evento</span>}
              <label className="xs row" title="Conta per la frontiera (D470): togli chi è assente a lungo. Chi rientra ed è indietro riparte dalla frontiera (D569)">
                <input type="checkbox" checked={x.in_conta} disabled={busy} onChange={(e) => cambiaConta(x, e.target.checked)} /> conta</label>
              <button type="button" className="btn ghost xs" disabled={busy} onClick={() => run(() => presentiApi.fermo(x.id, !x.fermo))}
                title={x.fermo ? "Toglie «Fermo nel tempo»" : "Concede «Fermo nel tempo»: non vivrà tempo finché non lo sblocchi"}>
                {x.fermo ? "Sblocca" : "Ferma"}</button>
              {x.ora < q.orologio.ora && !x.fermo && (
                <button type="button" className="btn ghost xs" disabled={busy} onClick={() => run(async () => {
                  const out = await presentiApi.recupero(x.id, q.orologio.ora);
                  if (out.esito) toast("RECUPERO", [`${x.nome}:`, ...testoRecupero(out.esito)]);
                  return null;
                })} title="D541: salta a forfait fino all'ora del mondo, riposando e con le sue routine approvate">Recupera</button>
              )}
            </li>
          ))}
        </ul>
        {q.avvisi_eventi.length > 0 && (
          <ul className="mi-avvisi pr-avvisi">
            {q.avvisi_eventi.map((a) => (
              <li key={a.evento.id} className="mi-avv" title={a.testo}>
                <span className="chip warn">evento</span>
                <span className="small">{a.testo}</span>
                <span className="mi-avv-act">
                  {a.avanti.filter((x) => !x.fermo).map((x) => (
                    <button key={x.id} type="button" className="btn ghost xs" disabled={busy} onClick={() => run(() => presentiApi.fermo(x.id, true))}>Ferma {x.nome}</button>
                  ))}
                </span>
              </li>
            ))}
          </ul>
        )}
        {q.contatti.length > 0 && (
          <ul className="mi-avvisi pr-avvisi scroll-y">
            {q.contatti.map((c) => <RigaContatto key={c.id} c={c} fasce={fasce} busy={busy}
              decidi={(s, f, n) => run(() => presentiApi.decidi(c.id, s, f, n))} />)}
          </ul>
        )}
      </div>
    </section>
  );
}

function RigaContatto({ c, fasce, busy, decidi }: { c: Contatto; fasce: FasciaBacklash[]; busy: boolean;
  decidi: (s: SceltaContatto, fascia?: string | null, nota?: string) => void }) {
  const [fascia, setFascia] = useState("");
  return (
    <li className="mi-avv" title={`${testoContatto(c)}.\nSolo un avviso: l'azione è già avvenuta (D473).`}>
      <span className="chip warn">contatto</span>
      <span className="small">{testoContatto(c)}</span>
      <span className="mi-avv-act">
        <button type="button" className="btn ghost xs" disabled={busy} onClick={() => decidi("canone")} title="La contraddizione si accetta nel canone">Canone</button>
        <button type="button" className="btn ghost xs" disabled={busy} onClick={() => decidi("paradosso")} title="Resta un paradosso">Paradosso</button>
        <select className="input xs" aria-label="Fascia del backlash di Tempus" value={fascia} disabled={busy} onChange={(e) => setFascia(e.target.value)}>
          <option value="">fascia…</option>
          {fasce.map((f) => <option key={f.chiave} value={f.chiave}>{f.status ?? f.chiave}</option>)}
        </select>
        <button type="button" className="btn ghost xs" disabled={busy || !fascia} onClick={() => decidi("backlash", fascia)}
          title={`Un backlash di Tempus della fascia scelta addosso a ${c.pg.nome}`}>Backlash</button>
      </span>
    </li>
  );
}
