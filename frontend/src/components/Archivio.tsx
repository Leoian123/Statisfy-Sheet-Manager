/* D593 — L'archivio di un'organizzazione: ciò che i membri vi hanno depositato, anche il falso. Chi ne fa parte scorre
   l'indice; leggere una voce la fa ricordare al PG, che la tiene anche se poi esce. Il Master (senza `pgId`) legge tutto,
   vede da dove viene ogni voce e può toglierla. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { ricordiApi, type VoceArchivio } from "../api/ricordi";
import { testoBreve } from "../lib/calendario";
import { Catena } from "./Catena";
import { InlineError, Loading } from "./Status";

export function Archivio({ orgId, pgId }: { orgId: number; pgId?: number }) {
  const [voci, setVoci] = useState<VoceArchivio[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setVoci(null);
    ricordiApi.archivio(orgId, pgId).then((x) => { if (vivo) setVoci(x.voci); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [orgId, pgId]);
  const fai = async (f: () => Promise<VoceArchivio[]>) => {
    setBusy(true);
    setErr(null);
    try { setVoci(await f()); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };
  const leggi = (ids: number[]) => void fai(async () => (await ricordiApi.leggi(orgId, pgId!, ids)).voci);
  const daLeggere = (voci ?? []).filter((v) => !v.letta).map((v) => v.id);
  return (
    <div className="stack">
      <div className="row">
        <span className="label" style={{ flex: 1 }} title="Ciò che i membri vi hanno depositato. Ciò che un personaggio legge lo ricorda anche se poi esce (D593)">
          Archivio {voci && <span className="mono xs muted">{voci.length}</span>}</span>
        {daLeggere.length > 1 && <button type="button" className="btn" disabled={busy} onClick={() => leggi(daLeggere)}>Leggi tutto ({daLeggere.length})</button>}
      </div>
      <InlineError message={err} />
      {!voci && !err && <Loading />}
      {voci?.length === 0 && <p className="xs muted">Vuoto. Vi si deposita un ricordo con «Racconta», scegliendo l'organizzazione.</p>}
      {voci && voci.length > 0 && (
        <ul className="lu-list scroll-y" style={{ maxHeight: "min(50vh, 360px)" }} aria-label="Voci dell'archivio">
          {voci.map((v) => (
            <li key={v.id}>
              <span style={{ flex: 1, minWidth: 0 }}>
                <b>{v.nome}</b> <span className="label">{v.campo_nome}</span>
                {v.testo && <> {v.testo}</>}
                <br /><span className="muted xs">del {testoBreve(v.ora)} · depositato il {testoBreve(v.saputo)}{v.da ? ` da ${v.da}` : ""}</span>
                {v.catena && <Catena righe={v.catena} />}
              </span>
              {!v.letta && <button type="button" className="btn" disabled={busy} aria-label={`Leggi: ${v.nome}, ${v.campo_nome}`} onClick={() => leggi([v.id])}>Leggi</button>}
              {pgId == null && (
                <button type="button" className="btn ghost" disabled={busy} aria-label={`Togli dall'archivio: ${v.nome}, ${v.campo_nome}`}
                  title="La toglie dall'archivio; chi l'ha già letta la ricorda"
                  onClick={() => void fai(async () => { await ricordiApi.togli(v.id); return (voci ?? []).filter((x) => x.id !== v.id); })}>×</button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
