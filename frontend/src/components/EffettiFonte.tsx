/* D548, D549: ciò che una fonte dà (un talento, una razza, un oggetto), scritto dove il Master la incontra. È sempre
   il dato della definizione: ciò che si aggiunge qui si salva sulla fonte, vincolato, e vale subito per tutti i suoi
   portatori, PG e PNG (D82: la fonte concede, la passiva agisce). Il pannello dice che cosa dà già e a chi vale; si
   aggiunge un'abilità o uno status del catalogo, un effetto sui numeri («+5 INT», «MP massimi +10%») o una resistenza
   («−20% da Fuoco»), da cui nasce la passiva che la fonte concede. */
import { useEffect, useState } from "react";
import { abilitaApi } from "../api/abilita";
import type { Concedibili, Concessione } from "../api/titoli";
import type { Aggiunte } from "../lib/titoli";
import { ModificatoriEditor } from "./ModificatoriEditor";
import { SceltaRicerca } from "./SceltaRicerca";

type TipoDanno = { rif: string; nome: string };
let tipiInMemoria: TipoDanno[] | null = null;

/** I tipi di danno del catalogo (D121), letti una volta: «puro» non si resiste. */
function useTipiDanno(): TipoDanno[] {
  const [tipi, setTipi] = useState<TipoDanno[]>(tipiInMemoria ?? []);
  useEffect(() => {
    if (tipiInMemoria) return;
    let vivo = true;
    abilitaApi.catalogo().then((c) => {
      tipiInMemoria = (c.tipi_danno ?? []).filter((t) => !t.archiviata && t.rif !== "puro").map((t) => ({ rif: t.rif, nome: t.nome }));
      if (vivo) setTipi(tipiInMemoria);
    }).catch(() => undefined);
    return () => { vivo = false; };
  }, []);
  return tipi;
}

/** `nome` = la fonte come si legge («Mente ampia»); `possessori` = chi la ha già, da leggere; senza `concedibili`
 *  niente ricerca di abilità e status (l'editor della fonte li ha già). */
export function EffettiFonte({ id, nome, concessioni, possessori, concedibili, a, onChange, disabled }: {
  id: string; nome: string; concessioni: Concessione[]; possessori: string; concedibili?: Concedibili;
  a: Aggiunte; onChange: (a: Aggiunte) => void; disabled?: boolean;
}) {
  const tipi = useTipiDanno();
  const da = concessioni.map((c) => c.testo);
  const gia = new Set(concessioni.map((c) => `${c.oggetto_tipo === "status" ? "s" : "a"}:${c.oggetto_id}`));
  const tutte = concedibili ? [
    ...concedibili.abilita.filter((x) => !x.archiviata).map((x) => ({ value: `a:${x.id}`, nome: `${x.nome} (abilità)`, breve: x.nome })),
    ...concedibili.status.map((x) => ({ value: `s:${x.id}`, nome: `${x.nome} (status)`, breve: x.nome })),
  ] : [];
  const opzioni = tutte.filter((o) => !gia.has(o.value) && !a.nuove.includes(o.value));
  const breve = (v: string) => tutte.find((o) => o.value === v)?.breve ?? v;
  return (
    <div className="stack tl-effetti" aria-label={`Che cosa dà ${nome}`}>
      <p className="xs" title={da.join("\n")}><b>Dà:</b> {da.length ? da.join(" · ") : "ancora nulla"}</p>
      <p className="xs muted" title={possessori}>
        {possessori ? `Lo hanno già: ${possessori}. ` : ""}Ciò che aggiungi si salva su {nome} e vale per chiunque lo abbia, PG e PNG.
      </p>
      {concedibili && (
        <SceltaRicerca label="Aggiungi un'abilità o uno status che dà" placeholder="Cerca un'abilità o uno status del catalogo…" value=""
          disabled={disabled} opzioni={opzioni} onChange={(v) => v && onChange({ ...a, nuove: [...a.nuove, v] })} />
      )}
      {a.nuove.length > 0 && (
        <div className="row">
          {a.nuove.map((v) => (
            <button key={v} type="button" className="chip violet" disabled={disabled} title="Toglie dalla scelta"
              onClick={() => onChange({ ...a, nuove: a.nuove.filter((x) => x !== v) })}>{breve(v)} ×</button>
          ))}
        </div>
      )}
      <div title="Un effetto sui numeri di chi lo ha: una statistica, un valore derivato, un massimo. Salvando nasce l'abilità passiva che lo porta, e la fonte la dà">
        <span className="xs muted">Un effetto sui numeri</span>
        <ModificatoriEditor id={`${id}-mod`} righe={a.mods} onChange={(mods) => onChange({ ...a, mods })} disabled={disabled} />
      </div>
      <div className="row ef-res" title="Chi lo ha subisce meno danni di quel tipo: salvando nasce la passiva con la resistenza, e la percentuale va su ciò che la fonte concede">
        <span className="xs muted">Una resistenza: subisce −</span>
        <input className="input ef-pct" inputMode="decimal" value={a.res.valore} disabled={disabled} placeholder="%"
          aria-label="Resistenza: percentuale" onChange={(e) => onChange({ ...a, res: { ...a.res, valore: e.target.value } })} />
        <span className="xs muted">% da</span>
        <select className="input" value={a.res.tipo} disabled={disabled} aria-label="Resistenza: tipo di danno"
          onChange={(e) => onChange({ ...a, res: { ...a.res, tipo: e.target.value } })}>
          <option value="">— tipo di danno —</option>
          {tipi.map((t) => <option key={t.rif} value={t.rif}>{t.nome}</option>)}
        </select>
      </div>
    </div>
  );
}
