/* D496: creare più cose insieme da una richiesta strutturata (PNG, persone segnaposto, legami, membri).
   È il passaggio intermedio: la richiesta la scrive chi ha ascoltato il racconto (un assistente oggi, un modello
   domani, o il Master stesso), il programma la controlla con le regole di sempre. Prima «Prova», poi «Crea»:
   tutto o niente. Il vocabolario dice i valori che la richiesta accetta, con le chiavi di chi c'è già. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { pngApi, type CreaInBloccoEsito, type Vocabolario } from "../../api/png";
import { useToast } from "../Toast";
import { Win } from "../Win";

const ESEMPIO = `{
  "png": [
    {"rif": "fabbro", "ruolo": "fabbro", "zona": "alba-chiara", "nome": "Bram Ferraguto", "genere": "m",
     "campi": {"vuole": "un garzone che resti"}}
  ],
  "persone": [{"rif": "moglie", "nome": "la moglie di Bram", "nota": "segnaposto: diventa PNG dalla mappa"}],
  "legami": [{"da": "@fabbro", "a": "@moglie", "tipo": "amicizia", "nota": "sposati", "reciproco": true}],
  "membri": []
}`;

export function InBlocco({ onCreati }: { onCreati: () => void }) {
  const toast = useToast();
  const [testo, setTesto] = useState(() => sessionStorage.getItem("png-in-blocco") ?? ESEMPIO);
  const [esito, setEsito] = useState<CreaInBloccoEsito | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [voc, setVoc] = useState<Vocabolario | null>(null);
  const [vedi, setVedi] = useState(false);

  useEffect(() => { try { sessionStorage.setItem("png-in-blocco", testo); } catch { /* storage non disponibile */ } }, [testo]);
  useEffect(() => { if (vedi && !voc) pngApi.vocabolario().then(setVoc).catch((e) => setErrore(errorText(e))); }, [vedi, voc]);

  async function invia(prova: boolean) {
    let corpo: Record<string, unknown>;
    try { corpo = JSON.parse(testo); } catch (e) { setErrore(`La richiesta non è JSON valido: ${(e as Error).message}`); setEsito(null); return; }
    if (!corpo || typeof corpo !== "object" || Array.isArray(corpo)) { setErrore("La richiesta è un oggetto: {png, persone, legami, membri}."); return; }
    setBusy(true);
    try {
      const r = await pngApi.creaInBlocco({ ...corpo, prova });
      setEsito(r); setErrore(null);
      toast("PNG", [`${r.testo}.`], prova ? {} : { gold: true });
      if (!prova) { onCreati(); setVoc(null); }
    } catch (e) {
      setErrore(errorText(e)); setEsito(null);
    } finally { setBusy(false); }
  }

  return (
    <div className="stack">
      <Win title="Crea in blocco" right={<span className="chip muted" title="Se una riga è rifiutata non nasce niente">tutto o niente</span>}>
        <p className="small muted">
          PNG, persone segnaposto, legami e membri in una richiesta sola. Ogni PNG e persona ha un <code>rif</code>;
          legami e membri li indicano con <code>@rif</code>, chi c'è già con la sua chiave (<code>pg:3</code>,
          <code> png:12</code>, <code>per:4</code>, <code>org:7</code>, <code>pos:2</code>: le trovi nel vocabolario).
          «Prova» controlla tutto e non salva niente.
        </p>
        <textarea className="input mono png-blocco-t" rows={16} spellCheck={false} value={testo} aria-label="Richiesta in blocco (JSON)"
          onChange={(e) => setTesto(e.target.value)} />
        <div className="row">
          <button type="button" className="btn" disabled={busy} onClick={() => invia(true)}>Prova</button>
          <button type="button" className="btn primary" disabled={busy} onClick={() => invia(false)}>Crea</button>
          <span className="spacer" />
          <button type="button" className="btn ghost" onClick={() => setVedi(!vedi)} aria-expanded={vedi}>{vedi ? "Nascondi il vocabolario" : "Vocabolario"}</button>
        </div>
        {errore && <p className="hint bad" role="alert">{errore}</p>}
        {esito && (
          <div className="stack" role="status">
            <p className={`small ${esito.prova ? "" : "good-t"}`}><b>{esito.testo}.</b>{esito.prova && " Nessuna riga è stata salvata."}</p>
            {esito.png.length > 0 && <ul className="small png-blocco-l">{esito.png.map((p) => (
              <li key={p.rif}><code>@{p.rif}</code> {p.nome} · Lv {p.livello} · {p.ruolo}{p.razza ? ` · ${p.razza}` : ""}{p.possedimento ? ` · vive a ${p.possedimento.nome}` : ""}
                {p.avvisi.length > 0 && <span className="warn-t" title={p.avvisi.join("\n")}> · {p.avvisi.length} avvisi</span>}</li>))}</ul>}
            {esito.persone.length > 0 && <ul className="small png-blocco-l">{esito.persone.map((p) => <li key={p.rif}><code>@{p.rif}</code> {p.nome} · segnaposto</li>)}</ul>}
            {esito.legami.length > 0 && <ul className="small png-blocco-l">{esito.legami.map((l, i) => <li key={i}>{l.da_nome} → {l.a_nome} · {l.tipo}</li>)}</ul>}
            {esito.membri.length > 0 && <ul className="small png-blocco-l">{esito.membri.map((m, i) => <li key={i}>{m.nome} entra in {m.organizzazione}</li>)}</ul>}
          </div>
        )}
      </Win>
      {vedi && (
        <Win title="Vocabolario" right={<span className="chip muted">i valori che la richiesta accetta</span>}>
          {!voc ? <p className="small muted">Leggo…</p> : (
            <dl className="small png-voc scroll-y">
              <dt>ruolo</dt><dd>{voc.ruoli.join(", ")}</dd>
              <dt>eta</dt><dd>{voc.eta.join(", ")}</dd>
              <dt>razza</dt><dd>{voc.razze.join(", ")}</dd>
              <dt>regno + insediamento</dt><dd>{voc.regni.join(", ")} · {voc.insediamenti.join(", ")}</dd>
              <dt>zona (al posto di regno e insediamento)</dt><dd>{voc.zone.map((z) => `${z.zona}${z.nome ? ` (${z.nome})` : ""}`).join(", ")}</dd>
              <dt>tipo di legame</dt><dd>{voc.tipi_legame.map((t) => `${t.tipo_id} (${t.nome})`).join(", ")}</dd>
              <dt>organizzazione_id · rango_id</dt><dd>{voc.organizzazioni.map((o) => `${o.organizzazione_id} ${o.nome}${o.ranghi.length ? ` [${o.ranghi.map((r) => `${r.rango_id} ${r.nome}`).join(", ")}]` : ""}`).join("; ")}</dd>
              <dt>possedimento_id</dt><dd>{voc.possedimenti.map((p) => `${p.possedimento_id} ${p.nome}`).join(", ")}</dd>
              <dt>chi c'è già (chiavi)</dt><dd>{[...voc.pg, ...voc.png, ...voc.persone].map((x) => `${x.key} ${x.nome}`).join(", ")}</dd>
            </dl>
          )}
        </Win>
      )}
    </div>
  );
}
