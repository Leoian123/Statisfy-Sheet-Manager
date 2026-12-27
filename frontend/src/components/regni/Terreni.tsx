/* Regni del Master → Terreni di caccia (D707): i punti da cui nascono i mostri che infestano una zona. Non sono luoghi:
   possono stare nella stessa casella di uno (la miniera di cobalto e, intorno, i goblin minatori). Che cosa ci nasce, a
   che livello e ogni quanto se ne trova; chi lo conosce ci può mandare a caccia il suo personaggio con una routine. */
import { useCallback, useEffect, useState } from "react";
import { catalogoApi } from "../../api/catalogo";
import { errorText } from "../../api/client";
import { terreniApi, type TerrenoCaccia } from "../../api/terreni";
import { conferma } from "../../lib/conferma";
import { bozzaTerreno, brancoNuovo, corpoTerreno, specieNuova, testoSpecie, type BozzaBranco, type BozzaSpecie } from "../../lib/terreni";
import { DurataCampo } from "../missioni/Pezzi";
import { InlineError, Loading } from "../Status";
import { RivelaA } from "../visione/RivelaA";
import { Win } from "../Win";
import { pezziDi, SceltaId, useAzione, type Dati, type Opz } from "./Comuni";

export function TerreniVista({ dati, tid, onApri }: { dati: Dati; tid: number | "nuovo" | null; onApri: (id: number | "nuovo" | null) => void }) {
  const [tutti, setTutti] = useState<TerrenoCaccia[] | null>(null);
  const [specie, setSpecie] = useState<Opz[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const carica = useCallback(() => terreniApi.tutti().then((x) => { setTutti(x); setErr(null); }).catch((e) => setErr(errorText(e))), []);
  useEffect(() => {
    carica();
    catalogoApi.creature().then((b) => setSpecie(b.creature.filter((c) => !c.archiviata).map((c) => ({ id: c.id, nome: c.nome })))).catch((e) => setErr(errorText(e)));
  }, [carica]);
  const aperto = typeof tid === "number" ? tutti?.find((t) => t.id === tid) ?? null : null;
  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <Win title="Terreni di caccia" right={<button type="button" className="btn xs" onClick={() => onApri("nuovo")}>+ Nuovo terreno</button>}>
          <InlineError message={err} />
          {!tutti ? (!err && <Loading />) : tutti.length === 0 ? <p className="small muted">Nessun terreno di caccia.</p> : (
            <ul className="rg-righe scroll-y rg-lunga">
              {tutti.map((t) => (
                <li key={t.id}>
                  <button type="button" className={`ab-riga${t.id === tid ? " attiva" : ""}`} aria-pressed={t.id === tid} onClick={() => onApri(t.id)}
                    title={[t.descrizione, ...t.specie.map((s) => `${s.nome}: ${testoSpecie(s)}`)].filter(Boolean).join("\n") || undefined}>
                    <span className="ab-nome">{t.nome}</span>
                    <span className="ab-sotto small muted">{t.specie.map((s) => s.nome).join(", ") || "non ci nasce niente"}</span>
                    {t.nella_casella.length > 0 && <span className="chip muted" title="Il luogo che sta nella stessa casella">{t.nella_casella.map((x) => x.nome).join(", ")}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Win>
      </div>
      <div className="ab-lato">
        {tid === "nuovo" || aperto
          ? <Scheda key={aperto?.id ?? "nuovo"} t={aperto} dati={dati} specie={specie} chiudi={() => onApri(null)}
              onFatto={async (id) => { await carica(); onApri(id); }} />
          : <Win title="Scheda del terreno">
              <p className="small muted">Scegli un terreno, o creane uno nuovo.</p>
              <p className="hint">È il punto da cui nascono i mostri che infestano la zona. Non è un luogo: può stare nella stessa casella di una miniera o di un villaggio.</p>
            </Win>}
      </div>
    </div>
  );
}

function Scheda({ t, dati, specie, chiudi, onFatto }: {
  t: TerrenoCaccia | null; dati: Dati; specie: Opz[]; chiudi: () => void; onFatto: (id: number | null) => Promise<void>;
}) {
  const { busy, run, toast } = useAzione();
  const [b, setB] = useState(() => bozzaTerreno(t));
  const [errore, setErrore] = useState<string | null>(null);
  const set = (p: Partial<typeof b>) => { setErrore(null); setB((x) => ({ ...x, ...p })); };
  const riga = (k: number, p: Partial<BozzaSpecie>) => set({ specie: b.specie.map((s) => (s.k === k ? { ...s, ...p } : s)) });
  const compagno = (s: BozzaSpecie, k: number, p: Partial<BozzaBranco>) => riga(s.k, { branco: s.branco.map((x) => (x.k === k ? { ...x, ...p } : x)) });
  async function salva(e: React.FormEvent) {
    e.preventDefault();
    const corpo = corpoTerreno(b);
    if (typeof corpo === "string") { setErrore(corpo); return; }
    const x = await run(() => (t ? terreniApi.modifica(t.id, corpo) : terreniApi.crea(corpo)));
    if (x) { toast("TERRENI", [t ? `«${x.nome}» salvato.` : `«${x.nome}» creato.`], { gold: !t }); await onFatto(x.id); }
  }
  async function elimina() {
    if (!t || !await conferma(`Eliminare «${t.nome}»?`)) return;
    if (await run(async () => { await terreniApi.elimina(t.id); return true; })) { toast("TERRENI", [`«${t.nome}» eliminato.`]); await onFatto(null); }
  }
  return (
    <>
      <Win title={t ? `Terreno · ${t.nome}` : "Nuovo terreno di caccia"} right={<button type="button" className="btn ghost icon" aria-label="Chiudi" title="Chiudi" onClick={chiudi}>✕</button>}>
        <form className="stack" onSubmit={salva}>
          <label className="field"><span className="label">Nome</span>
            <input className="input" maxLength={120} value={b.nome} disabled={busy} placeholder="Cunicoli dei goblin minatori" onChange={(e) => set({ nome: e.target.value })} /></label>
          <label className="field"><span className="label">Descrizione</span>
            <textarea className="input" rows={2} maxLength={4000} value={b.descrizione} disabled={busy} onChange={(e) => set({ descrizione: e.target.value })} /></label>
          <div className="field"><span className="label" title="Può essere nella stessa casella di un luogo">Dove</span>
            <div className="mi-veloce">
              <SceltaId opzioni={pezziDi(dati, "piano", b.piano_id)} value={b.piano_id} onChange={(id) => set({ piano_id: id })} label="Piano" vuota="Non sulla mappa" disabled={busy} />
              <input className="input num rg-num" inputMode="decimal" aria-label="x" placeholder="x" value={b.x} disabled={busy} onChange={(e) => set({ x: e.target.value })} />
              <input className="input num rg-num" inputMode="decimal" aria-label="y" placeholder="y" value={b.y} disabled={busy} onChange={(e) => set({ y: e.target.value })} />
            </div>
            {t && t.nella_casella.length > 0 && <span className="xs muted">Nella stessa casella: {t.nella_casella.map((x) => x.nome).join(", ")}.</span>}</div>
          <fieldset className="rt-gruppo" disabled={busy}>
            <legend className="label" title="Il livello di ogni esemplare è a caso fra i due">Che cosa ci nasce</legend>
            {b.specie.length === 0 && <span className="xs muted">Ancora niente.</span>}
            {b.specie.map((s, i) => (
              <div key={s.k} className="tc-specie">
                <SceltaId ricerca opzioni={specie} value={s.specie_id} onChange={(id) => riga(s.k, { specie_id: id })} label={`Specie ${i + 1}`} />
                <button type="button" className="btn ghost xs icon" aria-label={`Togli la specie ${i + 1}`} onClick={() => set({ specie: b.specie.filter((x) => x.k !== s.k) })}>×</button>
                <span className="tc-numeri small">
                  livello <input className="input num" inputMode="numeric" aria-label={`Specie ${i + 1}: livello più basso`} value={s.da} onChange={(e) => riga(s.k, { da: e.target.value })} />
                  – <input className="input num" inputMode="numeric" aria-label={`Specie ${i + 1}: livello più alto`} value={s.a} placeholder={s.da} onChange={(e) => riga(s.k, { a: e.target.value })} />
                  <label htmlFor={`tc-${s.k}`}>una ogni</label>
                  <DurataCampo id={`tc-${s.k}`} valore={s.ogni_s ?? null} onChange={(v) => riga(s.k, { ogni_s: v })} />
                </span>
                {s.branco.map((x, n) => (
                  <span key={x.k} className="tc-numeri small">
                    si presenta con
                    <input className="input num" inputMode="numeric" aria-label={`Specie ${i + 1}, compagno ${n + 1}: quanti al minimo`} value={x.da} onChange={(e) => compagno(s, x.k, { da: e.target.value })} />
                    – <input className="input num" inputMode="numeric" aria-label={`Specie ${i + 1}, compagno ${n + 1}: quanti al massimo`} value={x.a} placeholder={x.da} onChange={(e) => compagno(s, x.k, { a: e.target.value })} />
                    <select className="input" aria-label={`Specie ${i + 1}, compagno ${n + 1}: quale specie`} value={x.specie_id ?? ""} onChange={(e) => compagno(s, x.k, { specie_id: Number(e.target.value) })}>
                      <option value="" disabled>quale…</option>
                      {b.specie.filter((y) => y.specie_id != null).map((y) => <option key={y.k} value={y.specie_id!}>{specie.find((o) => o.id === y.specie_id)?.nome ?? "?"}{y.k === s.k ? " (altri)" : ""}</option>)}
                    </select>
                    <button type="button" className="btn ghost xs icon" aria-label={`Specie ${i + 1}: togli il compagno ${n + 1}`} onClick={() => riga(s.k, { branco: s.branco.filter((y) => y.k !== x.k) })}>×</button>
                  </span>
                ))}
                {s.specie_id != null && <button type="button" className="btn ghost xs rt-piu" title="Quando la si trova ce ne sono altri con lei. Il loro livello è quello della loro riga"
                  onClick={() => riga(s.k, { branco: [...s.branco, brancoNuovo()] })}>+ Con chi si presenta</button>}
              </div>
            ))}
            <button type="button" className="btn ghost xs rt-piu" onClick={() => set({ specie: [...b.specie, specieNuova()] })}>+ Specie</button>
          </fieldset>
          <InlineError message={errore} />
          <div className="row">
            <button type="submit" className="btn primary" disabled={busy}>{t ? "Salva" : "Crea"}</button>
            <span className="spacer" />
            {t && <button type="button" className="btn danger" disabled={busy} onClick={elimina}>Elimina</button>}
          </div>
        </form>
      </Win>
      {t && (
        <Win title="Chi lo conosce" className="mi-sez">
          <p className="hint">Un giocatore può mandare a caccia il suo personaggio solo dove il personaggio sa che si caccia.</p>
          <RivelaA dato={{ tipo: "terreno", id: t.id, nome: t.nome }} />
        </Win>
      )}
    </>
  );
}
