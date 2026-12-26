/* Catalogo → Qualità (solo Master, D647, D648): la scala di com'è riuscito ciò che si crea, dalla peggiore alla migliore.
   I numeri sono di partenza: li cambia il Master. Le opere già fatte non cambiano. */
import { useState, type FormEvent } from "react";
import { oggettiApi, type QualitaDef, type SezQualita } from "../../api/oggetti";
import { Attesa, Azioni, Campo, Elenco, Scheda, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { numero, testoNumero } from "../../lib/catalogo";

const riga = (q: QualitaDef) => `${q.punti_minimi == null ? "senza un minimo" : `da ${testoNumero(q.punti_minimi)} punti`} · potenza ×${testoNumero(q.moltiplicatore)}`;

export function Qualita() {
  const { dati, errore, busy, error, setError, fai } = useSezione(oggettiApi.qualita);
  const sc = useScelta(setError);
  if (!dati) return <Attesa titolo="Qualità" errore={errore} pronto={false} />;
  const aperta = typeof sc.scelta === "number" ? dati.qualita.find((q) => q.id === sc.scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo="Qualità" voci={dati.qualita.map((q) => ({ ...q, alias: [] as string[] }))} scelta={sc.scelta} onScegli={sc.apri}
              onNuova={() => sc.apri("nuova")} nuova="Nuova qualità" blocco={false} inOrdine vuoto="Nessuna qualità: una promessa non si può scrivere."
              altro={(q) => [q.descrizione]} riga={(q) => ({ sotto: riga(q), dettaglio: q.descrizione || q.nome })} />
      <div className="ab-lato">
        {sc.scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `q${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} q={aperta} dati={dati} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} />
          : (
            <Win title="Scheda della qualità">
              <p className="small muted">La scala va dalla peggiore alla migliore. Un difetto fa scendere una promessa di un gradino.</p>
              <p className="hint">Punti e potenza li userà il lavoro dell'artigiano, che non c'è ancora: per ora li scegli tu sull'opera.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ q, dati, busy, errore, fai, chiudi, creata, nuova }: {
  q: QualitaDef | null; dati: SezQualita; busy: boolean; errore: string | null; fai: Fai<SezQualita>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({ nome: q?.nome ?? "", descrizione: q?.descrizione ?? "", punti: testoNumero(q?.punti_minimi), molt: testoNumero(q?.moltiplicatore ?? 1) }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("qualita", q?.id ?? "nuova", m, setM);
  const punti = numero(m.punti), molt = numero(m.molt);
  const guasto = !m.nome.trim() ? "Dai un nome alla qualità."
    : punti != null && !Number.isFinite(punti) ? "I punti minimi sono un numero, anche sotto zero, oppure vuoti."
    : molt == null || !(molt >= 0) ? "Quanto conta sulla potenza è un numero da 0 in su." : "";
  const posto = q ? dati.qualita.findIndex((x) => x.id === q.id) : -1;
  const sposta = (id: number, di: -1 | 1) => void fai(() => oggettiApi.modificaQualita(id, { sposta: di }));
  async function salva(e: FormEvent) {
    e.preventDefault();
    if (guasto || molt == null) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, punti_minimi: punti, moltiplicatore: molt };
    const r = await fai(() => (q ? oggettiApi.modificaQualita(q.id, corpo) : oggettiApi.creaQualita(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [q ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è in cima alla scala.`], { gold: !q });
    if (poi) nuova();
    else if (!q && r.id != null) creata(r.id);
  }
  return (
    <Scheda titolo={q ? `Qualità · ${q.nome}` : "Nuova qualità"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo><input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} /></Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} /></Campo>
        <Campo label="Da quanti punti" title="I punti del lavoro da cui si raggiunge, anche sotto zero: sotto la qualità più bassa il pezzo si rompe. Vuoto = senza un minimo">
          <input className="input num" inputMode="decimal" value={m.punti} placeholder="senza un minimo" onChange={(e) => set({ punti: e.target.value })} /></Campo>
        <Campo label="Potenza ×" title="Quanto conta sulla potenza della promessa: 1 non la cambia">
          <input className="input num" inputMode="decimal" value={m.molt} onChange={(e) => set({ molt: e.target.value })} /></Campo>
        {q && <div className="field"><span className="label">Posto nella scala</span><span className="row">
          <button className="btn ghost icon" type="button" disabled={busy || posto <= 0} aria-label="Sposta verso la peggiore" title="Verso la peggiore" onClick={() => sposta(q.id, -1)}>↑</button>
          <button className="btn ghost icon" type="button" disabled={busy || posto === dati.qualita.length - 1} aria-label="Sposta verso la migliore" title="Verso la migliore" onClick={() => sposta(q.id, 1)}>↓</button></span></div>}
        <Azioni esiste={!!q} archiviata={!!q?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onArchivia={() => q && fai(() => oggettiApi.modificaQualita(q.id, { archiviata: !q.archiviata }))} />
      </form>
    </Scheda>
  );
}
