/* D591 — Raccontare un ricordo: a chi, e che cosa (com'è, o come vuole chi parla: chi ascolta non riceve nessun segno).
   Scegliendo un'organizzazione lo si deposita nel suo archivio (D593). Chi può ascoltare lo dice il server. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { ricordiApi, type Ascoltatore, type Chi, type Ricordo } from "../api/ricordi";
import { cambiato, GRUPPI_ASCOLTO } from "../lib/ricordi";
import { DataGioco, erroreData } from "./DataGioco";
import { InlineError } from "./Status";

export function Racconta({ chi, r, chiudi, onFatto }: { chi: Chi; r: Ricordo; chiudi: () => void; onFatto: (a: string) => void }) {
  const [tutti, setTutti] = useState<Ascoltatore[] | null>(null);
  const [a, setA] = useState("");
  const [nome, setNome] = useState(r.nome);
  const [testo, setTesto] = useState(r.testo);
  const [ora, setOra] = useState<number | null>(r.vista_fino);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { tipo, id } = chi;
  useEffect(() => {
    let vivo = true;
    ricordiApi.ascoltatori({ tipo, id }).then((x) => { if (vivo) setTutti(x); }, (e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [tipo, id]);
  const scelto = tutti?.find((x) => `${x.tipo}:${x.id}` === a);
  async function racconta() {
    if (!scelto) return;
    if (ora === null) { setErr(erroreData()); return; }
    setBusy(true);
    setErr(null);
    try {
      await ricordiApi.racconta(r.id, chi, scelto, cambiato(r, { nome, testo, ora }));
      onFatto(scelto.tipo === "organizzazione" ? `Depositato nell'archivio: ${scelto.nome}.` : `Raccontato a ${scelto.nome}.`);
    } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  if (tutti?.length === 0) {
    return (
      <div className="row" style={{ flexBasis: "100%" }}>
        <p className="xs muted" style={{ flex: 1 }}>Non conosce ancora nessuno a cui raccontarlo.</p>
        <button type="button" className="btn ghost" onClick={chiudi}>Chiudi</button>
      </div>
    );
  }
  return (
    <div className="stack" style={{ flexBasis: "100%" }} role="group" aria-label={`Racconta: ${r.nome}`}>
      <label className="small">A chi
        <select className="input" value={a} disabled={busy || !tutti} onChange={(e) => setA(e.target.value)}>
          <option value="">{tutti ? "Scegli…" : "Carico…"}</option>
          {GRUPPI_ASCOLTO.map(([t, titolo]) => {
            const xs = (tutti ?? []).filter((x) => x.tipo === t);
            return xs.length > 0 && (
              <optgroup key={t} label={titolo}>
                {xs.map((x) => <option key={x.id} value={`${x.tipo}:${x.id}`}>{x.nome}</option>)}
              </optgroup>
            );
          })}
        </select>
      </label>
      <label className="small">Di chi o di che cosa
        <input className="input" value={nome} maxLength={250} disabled={busy} onChange={(e) => setNome(e.target.value)} />
      </label>
      <label className="small">{r.campo_nome}
        <textarea className="input" rows={2} value={testo} maxLength={500} disabled={busy} onChange={(e) => setTesto(e.target.value)}
          placeholder={r.campo ? "" : "Facoltativo: che cosa ne dici"} />
      </label>
      <div className="row"><span className="small">Di che giorno è</span>
        <DataGioco ora={r.vista_fino} disabled={busy} etichetta="Di che giorno è la notizia" onChange={setOra} /></div>
      <p className="hint">Puoi raccontarlo com'è o cambiarlo: chi ascolta vede chi gliel'ha detto, e nessun avviso. Il Master vede tutto.</p>
      <InlineError message={err} />
      <div className="row">
        <button type="button" className="btn gold" disabled={busy || !scelto || !nome.trim() || (!!r.campo && !testo.trim())}
          onClick={() => void racconta()}>{scelto?.tipo === "organizzazione" ? "Deposita" : "Racconta"}</button>
        <button type="button" className="btn ghost" disabled={busy} onClick={chiudi}>Annulla</button>
      </div>
    </div>
  );
}
