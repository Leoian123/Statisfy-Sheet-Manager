/* D357: i campi dei wizard Classe, Razza e Titolo che scelgono dal catalogo, per id, ciò che la voce concede
   (abilità, lingue, oggetti). Si cerca scrivendo (SceltaRicerca); un nome che non c'è si crea al volo con «+ Crea»
   (un'abilità, una lingua o un oggetto abbozzo, come nell'editor delle concessioni). Il nome della voce nata resta
   nella bozza (`_nuove`) finché la Forgia non rilegge il catalogo. Le funzioni pure in lib/forgiaConcessioni.ts. */
import { useRef } from "react";
import { abilitaApi } from "../api/abilita";
import type { Draft } from "../api/forge";
import { oggettiApi } from "../api/oggetti";
import { SceltaRicerca, type Crea } from "../components/SceltaRicerca";
import { etichettaCrea, idsDi, nomeConcesso, opzioniConcesse, type CosaConcessa, type VoceNuova } from "../lib/forgiaConcessioni";
import { useW, type WCtx } from "./engine";

export const nuoveDi = (d: Draft): VoceNuova[] => (Array.isArray(d._nuove) ? d._nuove as VoceNuova[] : []);
export const nomeDi = (x: Pick<WCtx, "meta" | "d">, id: unknown) => nomeConcesso(x.meta.concedibili, id, nuoveDi(x.d));

/** «+ Crea» del campo, e la voce nata: chi sceglie la registra nella bozza nello stesso aggiornamento. */
function useCrea(cosa: CosaConcessa) {
  const x = useW();
  const nata = useRef<VoceNuova | null>(null);
  const crea: Crea | undefined = x.mode !== "forge" ? undefined : {
    etichetta: (t) => etichettaCrea(cosa, t),
    fai: async (nome) => {
      const r = cosa === "oggetto" ? await oggettiApi.creaOggetto({ nome, abbozzo: true })
        : cosa === "lingua" ? await abilitaApi.crea({ tipo: "skill", nome, ...(x.meta.concedibili?.lingua ? { categoria_id: x.meta.concedibili.lingua } : {}) })
        : await abilitaApi.crea({ tipo: cosa, nome, abbozzo: true });  // D6: da completare (la lingua no: ha solo il nome)
      if (r.id == null) return undefined;
      nata.current = { id: r.id, nome, cosa };
      return String(r.id);
    },
  };
  /** Aggiorna la bozza con `fn` e, se l'id scelto è appena nato, ne tiene il nome. */
  const scegli = (id: number | null, fn: (d: Draft, id: number | null) => void) => x.upd((d) => {
    if (id != null && nata.current?.id === id) d._nuove = [...nuoveDi(d), nata.current];
    nata.current = null;
    fn(d, id);
  });
  return { x, crea, scegli };
}

/** Una voce sola (l'abilità iniziale di una classe, l'abilità di un titolo, l'oggetto di una riga). */
export function ScegliConcessa({ cosa, value, onScegli, label, vuota, hint }: {
  cosa: CosaConcessa; value: unknown; label: string; vuota?: string; hint?: string;
  /** scrive la scelta nella bozza (`id` null = nessuna) */
  onScegli: (d: Draft, id: number | null) => void;
}) {
  const { x, crea, scegli } = useCrea(cosa);
  const id = Number(value) > 0 ? Number(value) : null;
  return (
    <div className="field wz-grow">
      <span className="label">{label}</span>
      <SceltaRicerca label={label} opzioni={opzioniConcesse(x.meta.concedibili, cosa, nuoveDi(x.d), id ? [id] : [])}
                     value={id ? String(id) : ""} vuota={vuota} crea={crea} placeholder="Scrivi per cercare…"
                     onChange={(v) => scegli(v ? Number(v) : null, onScegli)} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

/** Più voci (i talenti razziali, le lingue): chip con ✕ e un campo per aggiungerne. `path` = un elenco di id.
    `nascondiEtichetta`: il gruppo intorno ha già lo stesso titolo; l'etichetta resta per chi legge con lo screen reader. */
export function ScegliConcesse({ cosa, path, label, hint, nascondiEtichetta }: { cosa: CosaConcessa; path: string; label: string; hint?: string; nascondiEtichetta?: boolean }) {
  const { x, crea, scegli } = useCrea(cosa);
  const scelte = idsDi(x.d[path]);
  return (
    <div className="field">
      <span className={nascondiEtichetta ? "sr-only" : "label"}>{label}</span>
      {scelte.length > 0 && (
        <div className="wz-picks">
          {scelte.map((i) => (
            <span key={i} className="chip violet">
              {nomeDi(x, i) || `#${i}`}
              <button type="button" className="btn icon ghost tv-mini" aria-label={`Togli ${nomeDi(x, i) || i}`}
                      onClick={() => x.upd((d) => { d[path] = idsDi(d[path]).filter((j) => j !== i); })}>✕</button>
            </span>
          ))}
        </div>
      )}
      <SceltaRicerca label={`Aggiungi a ${label.toLowerCase()}`} opzioni={opzioniConcesse(x.meta.concedibili, cosa, nuoveDi(x.d), scelte)
        .filter((o) => !scelte.includes(Number(o.value)))} value="" crea={crea} placeholder="Scrivi per cercare o crearne una…"
                     onChange={(v) => { if (v) scegli(Number(v), (d, id) => { d[path] = [...idsDi(d[path]), id]; }); }} />
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}
