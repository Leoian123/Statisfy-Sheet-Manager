/* Catalogo → Bestiario (solo Master). Una specie è una voce del catalogo: bastano id e nome. Gli esemplari che
   entrano negli scontri la indicano per id. Una specie nata da un nome scritto in un incontro è un «abbozzo».
   D344–D346 (revisione 0074): la specie ha statistiche al livello di riferimento (il livello di base; vuoto = 1) con
   la crescita per livello, moltiplicata dalla rarità (il pannello «Crescita per rarità»); se si cavalca; le abilità che
   dà ai suoi esemplari (le concessioni, come per ogni fonte). Le risorse vengono dalle formule di tutti. */
import { useState } from "react";
import { catalogoApi, type CreaturaDef, type SezBestiario } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, NotaCopia, Scheda, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { dettaglioCreatura, elencoAlias, numero, testoScala } from "../../lib/catalogo";
import { erroreStatSpecie, righeStatSpecie, valoreAlLivello, type BozzaStatSpecie } from "../../lib/famigli";
import { bozzaConcDa, erroreConcessioni, righeConcDa, senzaId } from "../../lib/titoli";

const TITOLO = "Bestiario";

export function Bestiario() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.creature);
  // piano B (studio sull'inserimento): «Salva e nuova» e «Duplica», come gli altri editor del catalogo
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.creature.find((c) => c.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.creature.find((c) => c.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.creature} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova creatura"
              vuoto="Il bestiario è vuoto: crea la prima specie, oppure aggiungi una creatura a un incontro e la ritrovi qui."
              altro={(c) => [c.descrizione, c.rarita_nome]}
              riga={(c) => ({
                sotto: [c.livello_base != null && `Lv ${c.livello_base}`, c.rarita_nome, (c.statistiche ?? []).map((s) => s.codice).join(" "), c.cavalcabile && "cavalcabile",
                  `${c.esemplari} ${c.esemplari === 1 ? "esemplare" : "esemplari"}`].filter(Boolean).join(" · "),
                chips: c.abbozzo && <span className="chip warn ab-chip" title="Nata da un nome scritto in un incontro: non ancora curata">abbozzo</span>,
                dettaglio: dettaglioCreatura(c),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `c${aperta.id}-${aperta.stato}` : sc.chiaveNuova} dati={dati} creatura={aperta} modello={aperta ? null : modello}
                    busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda della creatura">
              <p className="small muted">Scegli una specie dall'elenco, oppure creane una nuova. Quando in un incontro scrivi il nome di una creatura che non c'è, nasce qui come abbozzo.</p>
              <p className="hint">Livello e rarità della specie sono il punto di partenza: quelli scritti nella riga di un incontro restano dell'esemplare.</p>
            </Win>
          )}
        <Crescita dati={dati} busy={busy} fai={fai} />
      </div>
    </div>
  );
}

function Modulo({ dati, creatura, modello, busy, errore, fai, chiudi, creata, nuova, duplica }: {
  dati: SezBestiario; creatura: CreaturaDef | null; busy: boolean; errore: string | null; fai: Fai<SezBestiario>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la specie da cui nasce la copia (modulo nuovo) */
  modello: CreaturaDef | null;
}) {
  const toast = useToast();
  const src = creatura ?? modello;
  const [m, setM] = useState(() => ({
    nome: creatura?.nome ?? (modello ? nomeCopia(modello.nome, dati.creature.map((x) => x.nome)) : ""),
    descrizione: src?.descrizione ?? "", livello: src?.livello_base == null ? "" : String(src.livello_base),
    // gli altri nomi sono unici nel catalogo: la copia non li prende
    rarita: src?.rarita ?? "", alias: (creatura?.alias ?? []).join(", "), cavalcabile: !!src?.cavalcabile,
    stat: (src?.statistiche ?? []).map((s): BozzaStatSpecie => ({ statistica_id: s.statistica_id, base: String(s.base), crescita: String(s.crescita) })),
    fuga: src?.fugge_sotto_pct == null ? "" : String(src.fugge_sotto_pct),
    mosse: Object.fromEntries((src?.mosse ?? []).map((x) => [x.abilita_id, String(x.priorita)])) as Record<number, string>,
    conc: (src?.concessioni ?? []).map(bozzaConcDa).map((b) => (creatura ? b : senzaId(b))),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("bestiario", creatura?.id ?? "nuova", m, setM);
  const livello = numero(m.livello), fuga = numero(m.fuga);
  // D706: le mosse sono le abilità attive che la specie concede; chi non ha un numero vale 0
  const mosse = dati.concedibili.abilita.filter((a) => a.tipo !== "passiva" && m.conc.some((c) => c.oggetto === `a:${a.id}`));
  const priorita = mosse.map((a) => ({ abilita_id: a.id, priorita: Number((m.mosse[a.id] ?? "").trim() || 0) }));
  const guasto = !m.nome.trim() ? "Dai un nome alla specie."
    : livello != null && (!Number.isInteger(livello) || livello < 0 || livello > 9999) ? "Il livello di base è un intero da 0 in su, oppure vuoto."
    : fuga != null && (!Number.isInteger(fuga) || fuga < 1 || fuga > 99) ? "La vita sotto cui fugge va da 1 a 99, oppure vuota."
    : priorita.some((x) => !Number.isInteger(x.priorita) || x.priorita < 0 || x.priorita > 100) ? "La priorità di una mossa va da 0 a 100."
    : erroreStatSpecie(m.stat) || erroreConcessioni(m.conc, dati.concedibili);
  const molt = dati.crescita.find((c) => c.chiave === m.rarita)?.valore ?? 1;
  const rif = livello != null && Number.isInteger(livello) ? livello : 1;

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, livello_base: livello, rarita: m.rarita || null, alias: elencoAlias(m.alias),
      statistiche: righeStatSpecie(m.stat), cavalcabile: m.cavalcabile, concessioni: righeConcDa(m.conc),
      fugge_sotto_pct: fuga, mosse: priorita.filter((x) => x.priorita > 0) };
    const r = await fai(() => (creatura ? catalogoApi.modificaCreatura(creatura.id, corpo) : catalogoApi.creaCreatura(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [creatura ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è nel bestiario.`, ...(r.note ?? [])], { gold: !creatura });
    if (poi) nuova();
    else if (!creatura && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={creatura ? `Scheda · ${creatura.nome}` : "Nuova creatura"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" largo>
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Livello di base" title="Vuoto = non ancora definito">
          <input className="input num" inputMode="numeric" value={m.livello} placeholder="non definito" onChange={(e) => set({ livello: e.target.value })} />
        </Campo>
        <Campo label="Rarità" title="Vuota = non ancora definita">
          <select className="input" value={m.rarita} onChange={(e) => set({ rarita: e.target.value })}>
            <option value="">— non definita —</option>
            {dati.rarita.map((r) => <option key={r.chiave} value={r.chiave}>{r.nome}</option>)}
          </select>
        </Campo>
        {creatura?.scala && (
          <p className="hint ab-largo" title="D427: vita e danno che un esemplare riceve dalle regole della scala quando entra in uno scontro senza numeri scritti nella riga. Cambiano con le regole.">
            {testoScala(creatura.scala)}
          </p>
        )}
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={3} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <label className="lu-check small ab-largo" title="Un esemplare legato si può usare come cavalcatura">
          <input type="checkbox" checked={m.cavalcabile} onChange={(e) => set({ cavalcabile: e.target.checked })} /> Cavalcabile
        </label>
        <div className="ab-largo stack" style={{ gap: 4 }}>
          <span className="label" title={`Il valore al livello ${rif} (il livello di base; vuoto = 1) e quanto sale a ogni livello, moltiplicato dalla rarità (×${molt}). Le risorse vengono dalle formule di tutti.`}>
            Statistiche (al livello {rif}, crescita ×{molt})
          </span>
          {m.stat.length > 0 && (
            <ul className="lu-list pg-list scroll-y" aria-label="Statistiche della specie">{m.stat.map((r, i) => {
              const cambia = (p: Partial<BozzaStatSpecie>) => set({ stat: m.stat.map((x, j) => (j === i ? { ...x, ...p } : x)) });
              const b = Number(r.base.replace(",", ".")), c = Number((r.crescita || "0").replace(",", "."));
              const anteprima = Number.isFinite(b) && Number.isFinite(c)
                ? [rif + 10, rif + 50].map((l) => `Lv ${l}: ${Math.round(valoreAlLivello(b, c, molt, l, rif) * 100) / 100}`).join(" · ") : "";
              return (
                <li key={i} title={anteprima || undefined}>
                  <select className="input" aria-label="Statistica" value={r.statistica_id ?? ""} onChange={(e) => cambia({ statistica_id: Number(e.target.value) })}>
                    <option value="">—</option>
                    {dati.statistiche.filter((s) => !s.archiviata || s.id === r.statistica_id).map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
                  </select>
                  <input className="input num" style={{ width: 70 }} aria-label="Base" inputMode="decimal" value={r.base} onChange={(e) => cambia({ base: e.target.value })} />
                  <input className="input num" style={{ width: 70 }} aria-label="Crescita per livello" placeholder="+/liv" inputMode="decimal" value={r.crescita} onChange={(e) => cambia({ crescita: e.target.value })} />
                  <button type="button" className="btn icon ghost" aria-label="Togli la statistica" onClick={() => set({ stat: m.stat.filter((_, j) => j !== i) })}>✕</button>
                </li>
              );
            })}</ul>
          )}
          <div className="row">
            <button type="button" className="btn ghost tv-mini" onClick={() => set({ stat: [...m.stat, { statistica_id: null, base: "0", crescita: "0" }] })}>+ Statistica</button>
          </div>
        </div>
        <div className="ab-largo">
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="la specie" disabled={busy} />
        </div>
        <Campo label="Fugge sotto il … % della vita" title="Quando una routine la caccia. Vuoto = combatte fino alla fine; se fugge non dà EXP né bottino">
          <input className="input num" inputMode="numeric" value={m.fuga} placeholder="non fugge" onChange={(e) => set({ fuga: e.target.value })} />
        </Campo>
        {mosse.length > 1 && (
          <div className="ab-largo stack" style={{ gap: 4 }}>
            <span className="label" title="In una routine usa la mossa pronta con il numero più alto; a parità, quella che fa più danno; se nessuna è pronta, l'attacco base">Che cosa preferisce usare</span>
            <ul className="lu-list pg-list scroll-y" aria-label="Priorità delle mosse">{mosse.map((a) => (
              <li key={a.id}>
                <span className="small pg-list-txt">{a.nome}</span>
                <input className="input num" style={{ width: 70 }} aria-label={`Priorità di ${a.nome}`} inputMode="numeric" placeholder="0" value={m.mosse[a.id] ?? ""}
                  onChange={(e) => set({ mosse: { ...m.mosse, [a.id]: e.target.value } })} />
              </li>
            ))}</ul>
          </div>
        )}
        {creatura?.abbozzo && <p className="hint ab-largo">È un abbozzo: salvando diventa una voce definita.</p>}
        {creatura && creatura.esemplari > 0 && <p className="hint ab-largo">{creatura.esemplari} {creatura.esemplari === 1 ? "esemplare la indica" : "esemplari la indicano"}: archiviarla non li tocca.</p>}
        <Azioni esiste={!!creatura} archiviata={!!creatura?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={creatura ? () => duplica(creatura.id) : undefined}
                onArchivia={() => creatura && fai(() => catalogoApi.archiviaCreatura(creatura.id, !creatura.archiviata))} />
      </form>
    </Scheda>
  );
}

/** D345: quanto ogni rarità moltiplica la crescita per livello delle specie. È una regola del Master: vale subito per
 *  ogni esemplare. */
function Crescita({ dati, busy, fai }: { dati: SezBestiario; busy: boolean; fai: Fai<SezBestiario> }) {
  const [m, setM] = useState<Record<string, string>>(() => Object.fromEntries(dati.crescita.map((c) => [c.chiave, String(c.valore)])));
  return (
    <Win title="Crescita per rarità">
      <p className="hint">Una statistica della specie sale di «crescita × questo numero» a ogni livello.</p>
      <ul className="lu-list pg-list scroll-y" aria-label="Crescita per rarità">{dati.crescita.map((c) => {
        const nome = dati.rarita.find((r) => r.chiave === c.chiave)?.nome ?? c.chiave;
        const v = Number((m[c.chiave] ?? "").replace(",", "."));
        const ok = Number.isFinite(v) && v > 0 && v <= 100;
        return (
          <li key={c.chiave}>
            <span className="small pg-list-txt">{nome}</span>
            <input className="input num" style={{ width: 70 }} aria-label={`Crescita ${nome}`} inputMode="decimal" value={m[c.chiave] ?? ""}
              onChange={(e) => setM({ ...m, [c.chiave]: e.target.value })} />
            <button type="button" className="btn ghost tv-mini" disabled={busy || !ok || v === c.valore} title={ok ? undefined : "Un numero più di 0, fino a 100"}
              onClick={() => fai(() => catalogoApi.crescita(c.chiave, v))}>Salva</button>
          </li>
        );
      })}</ul>
    </Win>
  );
}
