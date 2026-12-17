/* D548: ciò che un talento dà, scritto dalla scheda di chi lo riceve. È sempre il dato della definizione: ciò che si
   aggiunge qui si salva sul talento, vincolato, e vale subito per tutti i suoi portatori, PG e PNG (D82: il talento
   concede, la passiva agisce). Il pannello dice che cosa dà già e a chi vale; si aggiunge un'abilità o uno status del
   catalogo, oppure un effetto sui numeri («+5 INT», «MP massimi +10%»), da cui nasce la passiva che il talento concede. */
import type { SezTalenti, TalentoDef } from "../api/talenti";
import { possessoriTesto, type Aggiunte } from "../lib/talenti";
import { ModificatoriEditor } from "./ModificatoriEditor";
import { SceltaRicerca } from "./SceltaRicerca";

export function EffettiTalento({ t, cat, a, onChange, disabled }: {
  t: TalentoDef; cat: SezTalenti; a: Aggiunte; onChange: (a: Aggiunte) => void; disabled?: boolean;
}) {
  const da = t.concessioni.map((c) => c.testo);
  const gia = new Set(t.concessioni.map((c) => `${c.oggetto_tipo === "status" ? "s" : "a"}:${c.oggetto_id}`));
  const opzioni = [
    ...cat.concedibili.abilita.filter((x) => !x.archiviata).map((x) => ({ value: `a:${x.id}`, nome: `${x.nome} (abilità)` })),
    ...cat.concedibili.status.map((x) => ({ value: `s:${x.id}`, nome: `${x.nome} (status)` })),
  ].filter((o) => !gia.has(o.value) && !a.nuove.includes(o.value));
  const nome = (v: string) => [...cat.concedibili.abilita.map((x) => [`a:${x.id}`, x.nome]), ...cat.concedibili.status.map((x) => [`s:${x.id}`, x.nome])]
    .find(([k]) => k === v)?.[1] ?? v;
  return (
    <div className="stack tl-effetti" aria-label={`Che cosa dà ${t.nome}`}>
      <p className="xs" title={da.join("\n")}><b>Dà:</b> {da.length ? da.join(" · ") : "ancora nulla"}</p>
      <p className="xs muted" title={possessoriTesto(t)}>
        {t.possessori.length ? `Lo hanno già: ${possessoriTesto(t)}. ` : ""}Ciò che aggiungi si salva sul talento e vale per chiunque lo abbia, PG e PNG.
      </p>
      <SceltaRicerca label="Aggiungi un'abilità o uno status che dà" placeholder="Cerca un'abilità o uno status del catalogo…" value=""
        disabled={disabled} opzioni={opzioni} onChange={(v) => v && onChange({ ...a, nuove: [...a.nuove, v] })} />
      {a.nuove.length > 0 && (
        <div className="row">
          {a.nuove.map((v) => (
            <button key={v} type="button" className="chip violet" disabled={disabled} title="Toglie dalla scelta"
              onClick={() => onChange({ ...a, nuove: a.nuove.filter((x) => x !== v) })}>{nome(v)} ×</button>
          ))}
        </div>
      )}
      <div title="Un effetto sui numeri di chi lo ha: una statistica, un valore derivato, un massimo. Salvando nasce l'abilità passiva che lo porta, e il talento la dà">
        <span className="xs muted">Oppure un effetto sui numeri</span>
        <ModificatoriEditor id={`tl-eff-${t.id}`} righe={a.mods} onChange={(mods) => onChange({ ...a, mods })} disabled={disabled} />
      </div>
    </div>
  );
}
