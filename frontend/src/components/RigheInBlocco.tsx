/* Righe in blocco (studio sull'inserimento, piano D): un textarea «uno per riga» che aggiunge le righe una dopo l'altra
   con la stessa chiamata della riga singola. Si ferma alla prima che il server rifiuta: le righe non ancora aggiunte
   restano nel campo, da correggere. Il parsing è in lib/righe.ts. */
import { useState, type ReactNode } from "react";
import { leggiRighe, type RigaLetta } from "../lib/righe";

export function RigheInBlocco({ label, placeholder, aiuto, busy, maxLen = 300, aggiungi, chiudi, extra, cosa = "righe", nomeQuanti = "conteggio" }: {
  label: string; placeholder: string; aiuto: string; busy: boolean; maxLen?: number;
  /** aggiunge una riga; falso = il server l'ha rifiutata (il messaggio lo mostra chi chiama) */
  aggiungi: (r: RigaLetta) => Promise<boolean>;
  chiudi: () => void; extra?: ReactNode;
  /** come si chiamano le righe nel pulsante: «obiettivi», «ranghi» */
  cosa?: string;
  /** che cosa vuol dire «×3» in fondo a una riga: «conteggio», «posti»; null = niente numero, resta nel testo */
  nomeQuanti?: string | null;
}) {
  const [testo, setTesto] = useState("");
  const [lavoro, setLavoro] = useState(false);
  const [esito, setEsito] = useState<string | null>(null);
  const { righe, errori } = leggiRighe(testo, maxLen, nomeQuanti != null);
  async function vai() {
    if (!righe.length || errori.length) return;
    setLavoro(true); setEsito(null);
    let fatte = 0;
    for (const r of righe) {
      if (!(await aggiungi(r))) break;
      fatte++;
    }
    setLavoro(false);
    const restano = righe.slice(fatte);
    setTesto(restano.map((r) => (r.quanti != null ? `${r.testo} ×${r.quanti}` : r.testo)).join("\n"));
    setEsito(restano.length ? `Aggiunte ${fatte} su ${righe.length}: la prima rimasta non è passata, correggila e riprova.` : `Aggiunte ${fatte}.`);
    if (!restano.length) chiudi();
  }
  return (
    <div className="righe-blocco">
      <textarea className="input" rows={Math.min(8, Math.max(3, testo.split("\n").length + 1))} aria-label={label} placeholder={placeholder}
                title={aiuto} value={testo} disabled={busy || lavoro} onChange={(e) => { setTesto(e.target.value); setEsito(null); }} />
      <div className="row">
        {extra}
        <span className="xs muted spacer" title={aiuto}>{righe.length ? `${righe.length} ${righe.length === 1 ? "riga" : "righe"}` : "Una per riga"}{nomeQuanti != null && ` · «×3» in fondo = ${nomeQuanti}`}</span>
        <button type="button" className="btn tv-mini" disabled={busy || lavoro || !righe.length || errori.length > 0} onClick={vai}>
          {lavoro ? "Aggiungo…" : `Aggiungi ${righe.length || ""} ${cosa}`.replace(/\s+/g, " ")}
        </button>
        <button type="button" className="btn ghost tv-mini" disabled={lavoro} onClick={chiudi}>Annulla</button>
      </div>
      {errori.length > 0 && <p className="xs bad" role="alert">{errori.join(" ")}</p>}
      {esito && <p className="xs muted" role="status">{esito}</p>}
    </div>
  );
}
