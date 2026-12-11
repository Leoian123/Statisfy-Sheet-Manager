/* L'editor di ciò che una fonte concede (titoli, talenti, classi, razze, status): abilità e status del catalogo, per
   id. Ogni concessione è **vincolata** (vale solo finché il personaggio ha la fonte) oppure no (gli viene consegnata
   una volta, e resta sua): un solo campo, predefinito «non vincolata» (D80), «vincolata» per le abilità e gli status
   di un oggetto (D172, `vincolataProposta`). Le righe sono bozze di testo
   (lib/titoli.ts); che cosa una concessione fa lo decide solo il server.
   D113: le stesse regole per ogni fonte. Un'abilità passiva concessa ha il campo «intensità» chiunque la conceda.
   D170: si concede anche un oggetto del catalogo, con la quantità: si consegna una volta, mai vincolato.
   D164: una fonte con stati (un oggetto, `stati`) dice per ogni riga quando vale: mentre è indossato (proposto) o
   mentre è posseduto (anche dalla borsa: l'editor lo segnala).
   Studio sull'inserimento (piano A): «che cosa» si cerca scrivendo; un nome nuovo si crea al volo quando il server lo
   crea con il solo nome (un'abilità del tipo del gruppo, un oggetto, come abbozzo). Uno status no (D4). */
import { useState } from "react";
import { abilitaApi, type TipoAbilita } from "../api/abilita";
import { oggettiApi } from "../api/oggetti";
import type { Concedibili, ValeSe } from "../api/titoli";
import { norm } from "../lib/catalogo";
import { AVVISO_POSSEDUTO, avvisoSenzaLimite, bozzaConcVuota, NOMI_STATO, oggettoDi, vincolataDopoScelta, type BozzaConc } from "../lib/titoli";
import { altezza } from "./catalogo/Comuni";
import { SceltaRicerca, type Crea, type Opzione } from "./SceltaRicerca";
import { regola } from "../lib/vocabolari";

/** Che cosa dice il campo «intensità» di una passiva concessa, uguale per ogni fonte (D113). */
const AIUTO_INTENSITA = "L'intensità con cui la fonte concede l'abilità: è il valore delle sue righe di modificatore scritte «dalla fonte» e dei suoi comportamenti con un numero. Vuota: una riga senza valore prende l'intensità della fonte, se ne ha una (l'istanza di uno status), altrimenti non dà nulla";

/** `fonte` = come si chiama chi concede, con l'articolo: «il titolo», «il talento». `riapplicabile` = la fonte può
 *  arrivare di nuovo sullo stesso personaggio (uno status riapplicato): una consegna senza limite viene segnalata
 *  (D90: ogni nuovo arrivo consegna di nuovo). */
export function ConcessioniEditor({ righe, onChange, cat, fonte, disabled, riapplicabile, stati, vincolataProposta, creaAbilita }: {
  righe: BozzaConc[]; onChange: (r: BozzaConc[]) => void; cat: Concedibili; fonte: string; disabled?: boolean; riapplicabile?: boolean;
  /** D164: gli stati in cui la fonte si detiene (un oggetto); assenti per le altre fonti */
  stati?: ValeSe[];
  /** D172: come nasce una concessione nuova di abilità o status (vincolata per un oggetto; assente = non vincolata, D80) */
  vincolataProposta?: boolean;
  /** A: un nome nuovo crea un'abilità di questo tipo (il gruppo «passive» o «attive»); assente = crea un oggetto, se
   *  l'editor ne propone */
  creaAbilita?: Extract<TipoAbilita, "passiva" | "attiva">;
}) {
  const LIMITE = `Quante volte al massimo uno stesso personaggio la riceve da ${fonte}. Vuoto = senza limite. Raggiunto il limite non riceve più nulla, nemmeno un insight`;
  const aiuto = `Vincolata: vale solo finché il personaggio ha ${fonte}, e segue ciò che scrivi qui. Non vincolata: la riceve una volta, quando riceve ${fonte}, e resta sua anche se lo perde`;
  const cambia = (i: number, p: Partial<BozzaConc>) => onChange(righe.map((r, k) => (k === i ? { ...r, ...p } : r)));
  const ord = <T extends { nome: string }>(xs: T[]) => [...xs].sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  // A: ciò che è nato qui al volo, finché chi usa l'editor non ricarica il suo catalogo
  const [creati, setCreati] = useState<Concedibili>({ abilita: [], status: [], oggetti: [] });
  const unisci = <T extends { id: number }>(a: T[], b: T[]) => [...a, ...b.filter((x) => !a.some((y) => y.id === x.id))];
  const tutto: Concedibili = {
    abilita: unisci(cat.abilita, creati.abilita), status: cat.status,
    ...(cat.oggetti ? { oggetti: unisci(cat.oggetti, creati.oggetti ?? []) } : {}),
  };
  const opzioniDi = (attuale: string): Opzione[] => [
    ...ord(tutto.abilita).filter((a) => !a.archiviata || attuale === `a:${a.id}`)
      .map((a) => ({ value: `a:${a.id}`, nome: `${a.nome} (${a.tipo})`, alias: [a.nome], gruppo: "Abilità" })),
    ...ord(tutto.status).filter((s) => !s.archiviata || attuale === `s:${s.id}`).map((s) => ({ value: `s:${s.id}`, nome: s.nome, gruppo: "Status" })),
    ...ord(tutto.oggetti ?? []).filter((x) => !x.archiviata || attuale === `o:${x.id}`).map((x) => ({ value: `o:${x.id}`, nome: x.nome, gruppo: "Oggetti" })),
  ];
  // Si crea al volo solo ciò che il server crea con il solo nome: un'abilità del tipo del gruppo (passiva, attiva) o un
  // oggetto. Uno status no: va creato nel catalogo (D4, domanda aperta).
  const crea: Crea | undefined = creaAbilita
    ? { etichetta: (t) => `+ Crea l'abilità ${creaAbilita} «${t}»`, gruppo: "Abilità", fai: async (nome) => {
        const r = await abilitaApi.crea({ tipo: creaAbilita, nome, abbozzo: true });  // D6: abbozzo, da completare
        if (r.id == null) return undefined;
        const id = r.id;
        setCreati((c) => ({ ...c, abilita: [...c.abilita, { id, nome, tipo: creaAbilita, x: regola("abilita_x_predefinito"), archiviata: false }] }));
        return `a:${id}`;
      } }
    : cat.oggetti
      ? { etichetta: (t) => `+ Crea l'oggetto «${t}»`, gruppo: "Oggetti", fai: async (nome) => {
          const r = await oggettiApi.creaOggetto({ nome, abbozzo: true });
          if (r.id == null) return undefined;
          const id = r.id;
          setCreati((c) => ({ ...c, oggetti: [...(c.oggetti ?? []), { id, nome, archiviata: false }] }));
          return `o:${id}`;
        } }
      : undefined;
  return (
    <div className="stack">
      {righe.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(34vh, 280px)")}>
          {righe.map((b, i) => {
            const o = oggettoDi(b);
            const scelta = o?.tipo === "abilita" ? tutto.abilita.find((a) => a.id === o.id) : undefined;
            const x = scelta?.x ?? regola("abilita_x_predefinito");
            // D112, D113: un'abilità passiva concessa prende l'intensità dalla concessione, da qualunque fonte
            const passiva = scelta?.tipo === "passiva";
            return (
              <li key={b.id ?? `n${i}`} className="md-riga">
                <SceltaRicerca className="md-quale" label={`Concessione ${i + 1}: che cosa`} disabled={disabled} value={b.oggetto}
                               placeholder="Cerca un'abilità, uno status, un oggetto…"
                               opzioni={opzioniDi(b.oggetto)} crea={crea}
                               onChange={(v) => cambia(i, { oggetto: v,
                                 // cambiando voce i numeri di quella di prima non restano attaccati alla riga
                                 ...(v !== b.oggetto ? { grado: "", stack: "", valore: "", durata: "", quantita: "" } : {}),
                                 // D170: un oggetto concesso non è mai vincolato; D172: tornando a un'abilità, la proposta
                                 vincolata: vincolataDopoScelta(b, v, !!vincolataProposta) })} />
                {stati && stati.length > 0 && (
                  <select className="input md-val" value={b.vale_se ?? stati[0]} disabled={disabled} aria-label={`Concessione ${i + 1}: quando vale`}
                          title={stati.includes("vive") ? "Quando vale: a chi ci vive, oppure a chi ci si trova adesso" : "Quando vale: mentre l'oggetto è indossato, oppure mentre è posseduto (anche nella borsa)"}
                          onChange={(e) => cambia(i, { vale_se: e.target.value as ValeSe })}>
                    {stati.map((s) => <option key={s} value={s}>{NOMI_STATO[s] ?? s}</option>)}
                  </select>
                )}
                {stati && b.vale_se === "posseduto" && <span className="chip warn" title={AVVISO_POSSEDUTO}>anche dalla borsa</span>}
                {o?.tipo === "oggetto" ? (
                  <input className="input num md-val" inputMode="numeric" value={b.quantita ?? ""} disabled={disabled} placeholder="× 1"
                         aria-label={`Concessione ${i + 1}: quantità`} title="Quante copie dell'oggetto si consegnano, una volta. Vuoto = 1"
                         onChange={(e) => cambia(i, { quantita: e.target.value })} />
                ) : (
                  <label className="ab-check small" title={aiuto}>
                    <input type="checkbox" checked={b.vincolata} disabled={disabled} aria-label={`Concessione ${i + 1}: vincolata`}
                           onChange={(e) => cambia(i, { vincolata: e.target.checked, ...(e.target.checked ? { durata: "" } : {}) })} /> vincolata
                  </label>
                )}
                {o?.tipo === "abilita" && (
                  <input className="input num md-val" inputMode="numeric" value={b.grado} disabled={disabled} placeholder="grado I"
                         aria-label={`Concessione ${i + 1}: grado di partenza`} title={`Grado di partenza, da 1 a ${x}. Vuoto = I`}
                         onChange={(e) => cambia(i, { grado: e.target.value })} />
                )}
                {o?.tipo === "abilita" && passiva && (
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title={AIUTO_INTENSITA}
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                )}
                {o?.tipo === "status" && <>
                  <input className="input num md-val" inputMode="numeric" value={b.stack} disabled={disabled} placeholder="stack 1"
                         aria-label={`Concessione ${i + 1}: stack`} title="Stack. Vuoto = 1" onChange={(e) => cambia(i, { stack: e.target.value })} />
                  <input className="input num md-val" inputMode="decimal" value={b.valore} disabled={disabled} placeholder="intensità"
                         aria-label={`Concessione ${i + 1}: intensità`} title="L'intensità con cui lo status agisce (se le sue righe la usano)"
                         onChange={(e) => cambia(i, { valore: e.target.value })} />
                  {!b.vincolata && (
                    <input className="input num md-val" inputMode="numeric" value={b.durata} disabled={disabled} placeholder="durata s"
                           aria-label={`Concessione ${i + 1}: durata in secondi`} title="Durata in secondi. Vuota = perenne"
                           onChange={(e) => cambia(i, { durata: e.target.value })} />
                  )}
                </>}
                <input className="input num md-val" inputMode="numeric" value={b.limite ?? ""} disabled={disabled} placeholder="max volte"
                       aria-label={`Concessione ${i + 1}: limite di consegne`} title={LIMITE}
                       onChange={(e) => cambia(i, { limite: e.target.value })} />
                {avvisoSenzaLimite(b, !!riapplicabile) && <span className="chip warn" title={avvisoSenzaLimite(b, !!riapplicabile)}>senza limite</span>}
                <button type="button" className="btn icon ghost" disabled={disabled} aria-label={`Togli la concessione ${i + 1}`}
                        onClick={() => onChange(righe.filter((_, k) => k !== i))}>✕</button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="row">
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaConcVuota(stati, !!vincolataProposta)])}>+ Concessione</button>
        <span className="xs muted" title={aiuto}>Vincolata = solo finché ha {fonte} · non vincolata = la riceve una volta, e resta.</span>
      </div>
    </div>
  );
}
