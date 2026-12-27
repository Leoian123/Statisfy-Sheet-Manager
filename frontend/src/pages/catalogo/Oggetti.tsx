/* Catalogo → Oggetti e Categorie degli oggetti (solo Master; oggetti, pacchetti A e C).
   Una categoria classifica soltanto (D159) e può stare sotto più categorie (D160): l'elenco è un albero in cui una
   categoria con più genitori compare sotto ciascuno. Una definizione di oggetto è una voce del catalogo (D163):
   categorie, slot che occupa (alternative di insiemi di slot), requisiti per id, valore in corone (contratto, D161),
   peso, durabilità massima, se si impila. Da qui il Master ne dà copie a un PG, a un PNG o a una creatura (D168).
   Ciò che un oggetto concede, le statistiche che dà e il suo uso stanno in components/oggetti/ComportamentoOggetto
   (pacchetto B). Nulla qui dipende dal nome di una categoria. */
import { useMemo, useState } from "react";
import { oggettiApi, type CategoriaOggetto, type DefinizioneOggetto, type SezOggetti } from "../../api/oggetti";
import type { SlotKey } from "../../api/types";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, NotaCopia, Scelte, Scheda, altezza, lasciare, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { SceltaRarita } from "../../components/missioni/Pezzi";
import { ComportamentoOggetto } from "../../components/oggetti/ComportamentoOggetto";
import { EtichetteOggetto } from "../../components/oggetti/EtichetteOggetto";
import { InsegnaOggetto } from "../../components/oggetti/InsegnaOggetto";
import { MaterialeOggetto } from "../../components/oggetti/MaterialeOggetto";
import { PartiTesto } from "../../components/oggetti/PartiTesto";
import { BottoneDaiOggetto } from "../../components/oggetti/GestioneOggetti";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { cerca, elencoAlias, numero } from "../../lib/catalogo";
import {
  albero, alternativeDa, comportamentiDi, dallaRarita, dettaglioOggetto, genitoriPossibili, inCategoria, opzioniCategorie, percorso, requisitiTesto, slotTesto,
} from "../../lib/oggetti";
import "../../styles/oggetti.css";

// ---------------------------------------------------------------- categorie

type SceltaCat = number | { nuova: number | null } | null;

export function CategorieOggetti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(oggettiApi.sezione);
  const [scelta, setScelta] = useState<SceltaCat>(null);
  const [giro, setGiro] = useState(0);
  if (!dati) return <Attesa titolo="Categorie degli oggetti" errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.categorie.find((c) => c.id === scelta) ?? null : null;
  const nuova = scelta != null && typeof scelta === "object" ? scelta : null;
  const vai = (v: SceltaCat) => { setError(null); setScelta(v); if (v != null && typeof v === "object") setGiro((g) => g + 1); };
  const apri = async (v: SceltaCat) => { if (await lasciare()) vai(v); };
  return (
    <div className="ab-pagina">
      <AlberoCategorie categorie={dati.categorie} scelta={typeof scelta === "number" ? scelta : null} onScegli={apri}
                       onNuova={() => apri({ nuova: null })} />
      <div className="ab-lato">
        {nuova || aperta
          ? <ModuloCategoria key={aperta ? `c${aperta.id}-${aperta.archiviata}` : `nuova-${nuova?.nuova ?? ""}-${giro}`} dati={dati} cat={aperta}
                             sotto={nuova?.nuova ?? null} busy={busy} errore={error} fai={fai}
                             chiudi={() => apri(null)} creata={(id) => vai(id)} nuovaSotto={(id) => apri({ nuova: id })}
                             poiNuova={(id) => vai({ nuova: id })} />
          : (
            <Win title="Scheda della categoria">
              <p className="small muted">Le categorie classificano soltanto: nessun comportamento dipende da una categoria. Una categoria può stare sotto più categorie: nell'albero compare sotto ciascuna.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

/** L'albero delle categorie: una riga per via, rientrata per livello; cercando, l'elenco piatto con il percorso. */
function AlberoCategorie({ categorie, scelta, onScegli, onNuova }: {
  categorie: CategoriaOggetto[]; scelta: number | null; onScegli: (id: number) => void; onNuova: () => void;
}) {
  const [testo, setTesto] = useState("");
  const [archiviate, setArchiviate] = useState(false);
  const righe = useMemo(() => albero(categorie, archiviate), [categorie, archiviate]);
  const trovate = useMemo(() => (testo.trim() ? cerca(categorie, testo, archiviate, (c) => [c.descrizione]) : null), [categorie, testo, archiviate]);
  const nome = (id: number) => categorie.find((c) => c.id === id)?.nome ?? String(id);
  const dettaglio = (c: CategoriaOggetto) => [
    percorso(c.id, categorie) + (c.archiviata ? " (archiviata)" : ""), c.descrizione,
    c.genitori.length > 1 ? `Sta sotto: ${c.genitori.map(nome).join(", ")}` : "",
    c.figli ? `${c.figli} sotto categorie` : "", c.oggetti ? `${c.oggetti} oggetti indicati qui` : "",
    c.alias.length ? `Altri nomi: ${c.alias.join(", ")}` : "",
  ].filter(Boolean).join("\n");
  const conta = (c: CategoriaOggetto) => [c.figli ? `${c.figli} sotto` : "", c.oggetti ? `${c.oggetti} oggetti` : ""].filter(Boolean).join(" · ");
  const totale = categorie.filter((c) => archiviate || !c.archiviata).length;
  return (
    <Win title="Categorie degli oggetti" className="ab-elenco" right={<button className="btn primary" type="button" onClick={onNuova}>Nuova categoria</button>}>
      <div className="ab-filtri">
        <input className="input" type="search" value={testo} placeholder="Cerca per nome o altro nome" aria-label="Cerca fra le categorie"
               onChange={(e) => setTesto(e.target.value)} />
        <label className="ab-check small" title="Le categorie archiviate non si propongono più; chi le usa le conserva">
          <input type="checkbox" checked={archiviate} onChange={(e) => setArchiviate(e.target.checked)} /> archiviate
        </label>
      </div>
      {trovate ? (
        trovate.length === 0 ? <p className="small muted">Nessuna categoria corrisponde.</p> : (
          <ul className="ab-righe scroll-y" style={altezza("min(64vh, 620px)")}>
            {trovate.map((c) => (
              <li key={c.id}>
                <button type="button" className={`ab-riga${c.id === scelta ? " attiva" : ""}${c.archiviata ? " archiviata" : ""}`}
                        title={dettaglio(c)} aria-pressed={c.id === scelta} onClick={() => onScegli(c.id)}>
                  <span className="ab-nome">{c.nome}</span>
                  <span className="ab-sotto small muted">{c.genitori.length ? c.genitori.map((g) => percorso(g, categorie)).join(" · ") : "macro categoria"}</span>
                </button>
              </li>
            ))}
          </ul>
        )
      ) : righe.length === 0 ? <p className="small muted">Nessuna categoria.</p> : (
        <ul className="ab-righe scroll-y ogg-albero" style={altezza("min(64vh, 620px)")} aria-label="Albero delle categorie">
          {righe.map((r) => (
            <li key={r.chiave}>
              <button type="button" className={`ab-riga${r.cat.id === scelta ? " attiva" : ""}${r.cat.archiviata ? " archiviata" : ""}`}
                      style={{ "--livello": r.livello } as React.CSSProperties} title={dettaglio(r.cat)} aria-pressed={r.cat.id === scelta}
                      aria-level={r.livello + 1} onClick={() => onScegli(r.cat.id)}>
                <span className="ogg-ramo muted" aria-hidden="true">{r.figli ? "▾" : "·"}</span>
                <span className="ab-nome">{r.cat.nome}</span>
                <span className="ab-sotto small muted">{[conta(r.cat), r.anche.length ? `anche sotto ${r.anche.join(", ")}` : ""].filter(Boolean).join(" · ")}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="hint">{trovate ? trovate.length : totale} su {totale} · una categoria con più genitori compare sotto ciascuno · passa sopra per il dettaglio.</p>
    </Win>
  );
}

function ModuloCategoria({ dati, cat, sotto, busy, errore, fai, chiudi, creata, nuovaSotto, poiNuova }: {
  dati: SezOggetti; cat: CategoriaOggetto | null; sotto: number | null; busy: boolean; errore: string | null; fai: Fai<SezOggetti>;
  chiudi: () => void; creata: (id: number) => void; nuovaSotto: (id: number) => void;
  /** B: «Salva e nuova»: un'altra categoria nuova, sotto la stessa (null = macro categoria) */
  poiNuova: (sotto: number | null) => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => ({
    nome: cat?.nome ?? "", descrizione: cat?.descrizione ?? "", alias: (cat?.alias ?? []).join(", "),
    genitori: (cat?.genitori ?? (sotto != null ? [sotto] : [])).map(String),
  }));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("categorie-oggetti", cat?.id ?? "nuova", m, setM);
  const guasto = !m.nome.trim() ? "Dai un nome alla categoria." : "";
  const possibili = genitoriPossibili(cat?.id ?? null, dati.categorie);
  // un genitore già scelto e poi archiviato resta fra le scelte, per poterlo togliere
  const opz = [...possibili, ...dati.categorie.filter((c) => m.genitori.includes(String(c.id)) && !possibili.includes(c))];

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, genitori: m.genitori.map(Number), alias: elencoAlias(m.alias) };
    const r = await fai(() => (cat ? oggettiApi.modificaCategoria(cat.id, corpo) : oggettiApi.creaCategoria(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [cat ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è fra le categorie degli oggetti.`], { gold: !cat });
    // una dopo l'altra sotto la stessa madre (con più madri: come era aperto il modulo)
    if (poi) poiNuova(corpo.genitori.length === 1 ? corpo.genitori[0] : sotto);
    else if (!cat && r.id != null) creata(r.id);
  }

  const titolo = cat ? `Scheda · ${cat.nome}` : sotto != null ? `Nuova categoria sotto «${dati.categorie.find((c) => c.id === sotto)?.nome ?? ""}»` : "Nuova categoria";
  return (
    <Scheda titolo={titolo} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo title="Se lo cambi, oggetti e sotto categorie la seguono: la indicano per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <div className="ab-largo scroll-y" style={altezza("220px")}>
          <Scelte legenda={`Sta sotto · ${m.genitori.length ? m.genitori.length : "nessuna: macro categoria"}`}
                  title="Nessuna = macro categoria. Una categoria può stare sotto più categorie, alla pari"
                  opzioni={opz.map((c) => ({ key: String(c.id), label: c.nome, title: percorso(c.id, dati.categorie) }))}
                  scelte={m.genitori} onChange={(genitori) => set({ genitori })} />
        </div>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!cat} archiviata={!!cat?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onArchivia={() => cat && fai(() => oggettiApi.archiviaCategoria(cat.id, !cat.archiviata))} />
      </form>
      {cat && !cat.archiviata && (
        <div className="row" style={{ marginTop: 8 }}>
          <span className="small muted">{[cat.figli ? `${cat.figli} sotto categorie` : "", cat.oggetti ? `${cat.oggetti} oggetti` : ""].filter(Boolean).join(" · ") || "Vuota"}</span>
          <span className="spacer" />
          <button type="button" className="btn" onClick={() => nuovaSotto(cat.id)}>＋ Sotto categoria</button>
        </div>
      )}
    </Scheda>
  );
}

// ---------------------------------------------------------------- definizioni

export function Oggetti() {
  const { dati, errore, busy, error, setError, fai } = useSezione(oggettiApi.sezione);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  const [categoria, setCategoria] = useState("");
  const sotto = useMemo(() => {
    if (!dati || !categoria) return null;
    return new Set(inCategoria(dati.oggetti, Number(categoria), dati.categorie).map((o) => o.id));
  }, [dati, categoria]);
  if (!dati) return <Attesa titolo="Oggetti" errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.oggetti.find((o) => o.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.oggetti.find((o) => o.id === sc.modello) ?? null : null;
  const nomeCat = (id: number) => dati.categorie.find((x) => x.id === id)?.nome ?? String(id);
  return (
    <div className="ab-pagina">
      <Elenco titolo="Oggetti" voci={dati.oggetti} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuovo oggetto" chipAbbozzo
              vuoto="Il catalogo degli oggetti è vuoto: crea il primo oggetto."
              altro={(o) => [o.descrizione, ...o.categorie.map((c) => percorso(c, dati.categorie))]}
              mostra={sotto ? (o) => sotto.has(o.id) : undefined}
              filtri={(
                <select className="input" value={categoria} aria-label="Filtra per categoria" title="Mostra anche gli oggetti delle sotto categorie"
                        onChange={(e) => setCategoria(e.target.value)}>
                  <option value="">tutte le categorie</option>
                  {opzioniCategorie(dati.categorie).map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}
                </select>
              )}
              riga={(o) => ({
                sotto: [o.categorie.map(nomeCat).join(", "), requisitiTesto(o),
                  o.impilabile ? "si impila" : "", `${o.copie} ${o.copie === 1 ? "copia" : "copie"}`].filter(Boolean).join(" · "),
                dettaglio: dettaglioOggetto(o, dati.categorie, dati.slot),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <>
              <ModuloOggetto key={aperto ? `o${aperto.id}-${aperto.archiviata}` : sc.chiaveNuova} dati={dati} ogg={aperto} modello={aperto ? null : modello}
                             busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
              <ComportamentoOggetto key={aperto ? `b${aperto.id}` : "b-nuovo"} ogg={aperto} dati={dati} busy={busy} fai={fai} />
              <InsegnaOggetto key={aperto ? `i${aperto.id}` : "i-nuovo"} ogg={aperto} dati={dati} />
              <MaterialeOggetto key={aperto ? `m${aperto.id}` : "m-nuovo"} ogg={aperto} dati={dati} />
              <PartiTesto key={aperto ? `t${aperto.id}` : "t-nuovo"} ogg={aperto} dati={dati} />
              {aperto && <EtichetteOggetto key={`e${aperto.id}`} id={aperto.id} nome={aperto.nome} />}
            </>
          : (
            <Win title="Scheda dell'oggetto">
              <p className="small muted">Un oggetto è una definizione del catalogo: le copie dei personaggi la indicano per id e la seguono. Bastano id e nome: un campo vuoto vuol dire «non definito».</p>
              <p className="hint">Valore (in corone) e danno base di un'arma, se non li scrivi, vengono dalla sua rarità.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

type Req = { statistica_id: string; valore: string };

function ModuloOggetto({ dati, ogg, modello, busy, errore, fai, chiudi, creato, nuova, duplica }: {
  dati: SezOggetti; ogg: DefinizioneOggetto | null; busy: boolean; errore: string | null; fai: Fai<SezOggetti>;
  chiudi: () => void; creato: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
  /** B: la definizione da cui nasce la copia: dopo «Crea» le si dà anche ciò che fa (seconda chiamata) */
  modello: DefinizioneOggetto | null;
}) {
  const toast = useToast();
  const testoNum = (v: number | null | undefined) => (v == null ? "" : String(v).replace(".", ","));
  const src = ogg ?? modello;
  const [m, setM] = useState(() => ({
    nome: ogg?.nome ?? (modello ? nomeCopia(modello.nome, dati.oggetti.map((o) => o.nome)) : ""), descrizione: src?.descrizione ?? "", categorie: (src?.categorie ?? []).map(String),
    slot: (src?.slot ?? []) as SlotKey[][], requisiti: (src?.requisiti ?? []).map((r) => ({ statistica_id: String(r.statistica_id), valore: testoNum(r.valore) })) as Req[],
    livello: testoNum(src?.livello_richiesto), valore: testoNum(src?.valore), peso: testoNum(src?.peso), durabilita: testoNum(src?.durabilita_max),
    impilabile: src?.impilabile ?? false, alias: (ogg?.alias ?? []).join(", "), slotInc: testoNum(src?.slot_incantesimi),
    rarita: src?.rarita ?? "", danno: testoNum(src?.danno_base),
  }));
  const [filtroCat, setFiltroCat] = useState("");
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("oggetti", ogg?.id ?? "nuova", m, setM);
  const [livello, valore, peso, durabilita, slotInc, danno] = [numero(m.livello), numero(m.valore), numero(m.peso), numero(m.durabilita), numero(m.slotInc ?? ""), numero(m.danno ?? "")];
  const statRipetuta = new Set(m.requisiti.map((r) => r.statistica_id)).size !== m.requisiti.length;
  const guasto = !m.nome.trim() ? "Dai un nome all'oggetto."
    : m.slot.some((a) => new Set(a).size !== a.length) ? "Un'alternativa ripete uno slot."
    : [valore, peso, danno].some((x) => x != null && (Number.isNaN(x) || x < 0)) ? "Valore, peso e danno base sono numeri da 0 in su, oppure vuoti."
    : [livello, durabilita].some((x) => x != null && (!Number.isInteger(x) || x < 1)) ? "Livello richiesto e durabilità massima sono interi da 1 in su, oppure vuoti."
    : slotInc != null && (!Number.isInteger(slotInc) || slotInc < 1 || slotInc > 99) ? "Gli slot per gli incantesimi sono un intero da 1 a 99, oppure vuoti."
    : m.requisiti.some((r) => !r.statistica_id || !((numero(r.valore) ?? 0) > 0)) ? "Ogni requisito ha una statistica e un valore maggiore di 0."
    : statRipetuta ? "Una statistica compare due volte fra i requisiti."
    : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, categorie: m.categorie.map(Number), slot: alternativeDa(m.slot),
      requisiti: m.requisiti.map((r) => ({ statistica_id: Number(r.statistica_id), valore: numero(r.valore) ?? 0 })),
      livello_richiesto: livello, valore, peso, durabilita_max: durabilita, impilabile: m.impilabile, alias: elencoAlias(m.alias),
      slot_incantesimi: slotInc, rarita: m.rarita || null, danno_base: danno,
    };
    const r = await fai(() => (ogg ? oggettiApi.modificaOggetto(ogg.id, corpo) : oggettiApi.creaOggetto(corpo)));
    if (!r) return;
    bozza.salvato();
    const nuovoId = r.id;
    const note: string[] = [];
    // B: la copia prende anche ciò che fa l'oggetto di partenza (la chiamata del pannello «Ciò che dà e l'uso»)
    if (!ogg && modello && nuovoId != null) {
      const c = comportamentiDi(modello);
      if (c.statistiche?.length || c.concessioni?.length || c.uso) {
        const r2 = await fai(() => oggettiApi.comportamenti(nuovoId, c));
        if (r2) note.push(...(r2.note ?? []));
        else note.push("La copia è nata, ma ciò che fa non si è copiato: scrivilo nel pannello «Ciò che dà e l'uso».");
      }
    }
    toast("CATALOGO", [ogg ? `«${corpo.nome}» aggiornato: vale subito per chi ne ha una copia.` : `«${corpo.nome}» è nel catalogo.`, ...note], { gold: !ogg });
    if (poi) nuova();
    else if (!ogg && nuovoId != null) creato(nuovoId);
  }

  const slotOpz = dati.slot.map((s) => ({ key: s.key, label: s.label, title: s.key }));
  const cats = dati.categorie.filter((c) => !c.archiviata || m.categorie.includes(String(c.id)));
  const catVisibili = filtroCat.trim() ? cerca(cats, filtroCat, true).concat(cats.filter((c) => m.categorie.includes(String(c.id)))) : cats;
  const catUniche = [...new Map(catVisibili.map((c) => [c.id, c])).values()];
  return (
    <Scheda titolo={ogg ? `Scheda · ${ogg.nome}` : "Nuovo oggetto"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} nota="ciò che dà e l'uso si copiano quando premi «Crea»" />
        <Campo label="Nome" largo title="Se lo cambi, le copie lo seguono: l'oggetto è indicato per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Classificano soltanto; anche più d'una">
            Categorie · {m.categorie.length ? m.categorie.map((c) => dati.categorie.find((x) => String(x.id) === c)?.nome ?? c).join(", ") : "nessuna"}
          </legend>
          <input className="input" type="search" value={filtroCat} placeholder="Cerca una categoria" aria-label="Cerca una categoria"
                 onChange={(e) => setFiltroCat(e.target.value)} />
          <div className="scroll-y" style={altezza("180px")}>
            <Scelte legenda="Scegli" opzioni={catUniche.map((c) => ({ key: String(c.id), label: c.nome, title: percorso(c.id, dati.categorie) }))}
                    scelte={m.categorie} onChange={(categorie) => set({ categorie })} />
          </div>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Ogni alternativa è l'insieme di slot che l'oggetto occupa tutti insieme: un anello ha due alternative di uno slot, un'arma a due mani un'alternativa di due slot">
            Slot · {alternativeDa(m.slot).length ? slotTesto(alternativeDa(m.slot), dati.slot) : "non si indossa"}
          </legend>
          <p className="hint">Un'alternativa = gli slot che occupa insieme. Un anello: due alternative (Anello, Anello). A due mani: un'alternativa con le due mani.</p>
          {m.slot.map((alt, i) => (
            <div key={i} className="row">
              <Scelte legenda={`Alternativa ${i + 1}`} opzioni={slotOpz} scelte={alt}
                      onChange={(v) => set({ slot: m.slot.map((a, j) => (j === i ? (v as SlotKey[]) : a)) })} />
              <button type="button" className="btn ghost icon" aria-label={`Togli l'alternativa ${i + 1}`} onClick={() => set({ slot: m.slot.filter((_, j) => j !== i) })}>✕</button>
            </div>
          ))}
          <div className="row"><button type="button" className="btn" disabled={m.slot.length >= dati.slot.length} onClick={() => set({ slot: [...m.slot, []] })}>＋ Alternativa di slot</button></div>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo">
          <legend className="label" title="Chi non li raggiunge tutti non lo equipaggia">Requisiti · {[livello != null ? `Livello ${livello}` : "", ...m.requisiti.filter((r) => r.statistica_id).map((r) => `${dati.statistiche.find((s) => String(s.id) === r.statistica_id)?.codice ?? "?"} ${r.valore}`)].filter(Boolean).join(" · ") || "nessuno"}</legend>
          <Campo label="Livello" title="Vuoto = nessun requisito di livello">
            <input className="input num" inputMode="numeric" value={m.livello} placeholder="—" onChange={(e) => set({ livello: e.target.value })} />
          </Campo>
          {m.requisiti.map((r, i) => (
            <div key={i} className="row">
              <select className="input" value={r.statistica_id} aria-label="Statistica"
                      onChange={(e) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, statistica_id: e.target.value } : x)) })}>
                <option value="">— statistica —</option>
                {dati.statistiche.map((s) => <option key={s.id} value={s.id}>{s.codice} · {s.nome}</option>)}
              </select>
              <input className="input num" inputMode="decimal" value={r.valore} aria-label="Valore minimo"
                     onChange={(e) => set({ requisiti: m.requisiti.map((x, j) => (j === i ? { ...x, valore: e.target.value } : x)) })} />
              <button type="button" className="btn ghost icon" aria-label="Togli il requisito" onClick={() => set({ requisiti: m.requisiti.filter((_, j) => j !== i) })}>✕</button>
            </div>
          ))}
          <div className="row"><button type="button" className="btn" onClick={() => set({ requisiti: [...m.requisiti, { statistica_id: "", valore: "" }] })}>＋ Requisito</button></div>
        </fieldset>
        <Campo label="Valore (corone)" title="Scritto, è tuo; vuoto = il valore della sua rarità, se la rarità ne dice uno (D457)">
          <input className="input num" inputMode="decimal" value={m.valore} placeholder={dallaRarita(ogg, "valore", "non definito")} onChange={(e) => set({ valore: e.target.value })} />
        </Campo>
        <Campo label="Danno base (arma)" title="Il danno dell'attacco del suo uso (formula «arma»). Scritto, è tuo; vuoto = quello della sua rarità (D456)">
          <input className="input num" inputMode="decimal" value={m.danno ?? ""} placeholder={dallaRarita(ogg, "arma", "dalla rarità, o l'arma di chi la usa")} onChange={(e) => set({ danno: e.target.value })} />
        </Campo>
        <Campo label="Peso (kg)" title="Dato mostrato; la regola del carico arriva dopo">
          <input className="input num" inputMode="decimal" value={m.peso} placeholder="non definito" onChange={(e) => set({ peso: e.target.value })} />
        </Campo>
        <Campo label="Durabilità massima" title="Dato mostrato; quando scende si decide con riparazione e crafting">
          <input className="input num" inputMode="numeric" value={m.durabilita} placeholder="non definita" onChange={(e) => set({ durabilita: e.target.value })} />
        </Campo>
        <Campo label="Rarità" title="Una rarità del catalogo (D447). Vuota = non detta">
          <SceltaRarita value={m.rarita ?? ""} vuota="non detta" onChange={(rarita) => set({ rarita })} />
        </Campo>
        <Campo label="Slot per gli incantesimi" title="Un grimorio (D404): quanti incantesimi si scrivono in ogni copia. Vuoto = nessuno">
          <input className="input num" inputMode="numeric" value={m.slotInc ?? ""} placeholder="nessuno" onChange={(e) => set({ slotInc: e.target.value })} />
        </Campo>
        <label className="field" title={ogg?.uso?.cariche ? "Ha le cariche sull'istanza: non si impila, ogni copia ha le sue. Togli le cariche dall'uso per farlo impilare." : "Le copie dello stesso portatore stanno in una sola istanza con la quantità"}>
          <span className="label">Si impila</span>
          <input type="checkbox" checked={m.impilabile && !ogg?.uso?.cariche} disabled={!!ogg?.uso?.cariche}
                 onChange={(e) => set({ impilabile: e.target.checked })} />
        </label>
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        <Azioni esiste={!!ogg} archiviata={!!ogg?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={ogg ? () => duplica(ogg.id) : undefined}
                onArchivia={() => ogg && fai(() => oggettiApi.archiviaOggetto(ogg.id, !ogg.archiviata))} />
      </form>
      {ogg && !ogg.archiviata && (
        <div className="row" style={{ marginTop: 8 }}>
          <span className="small muted">{ogg.copie} {ogg.copie === 1 ? "copia" : "copie"} nel mondo</span>
          <span className="spacer" />
          <BottoneDaiOggetto oggetto={ogg} label="Dai a…" onFatto={() => { void fai(oggettiApi.sezione); }} />
        </div>
      )}
    </Scheda>
  );
}
