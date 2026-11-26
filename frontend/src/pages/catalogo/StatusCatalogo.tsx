/* Catalogo → Status (solo Master). È l'unico posto in cui uno status nasce: gli altri editor lo scelgono dall'elenco.
   Uno status può derivare da un altro: ne eredita i flag e i campi lasciati vuoti, e per il motore è anche il suo
   genitore. Genitore, «diventa», tipo di danno e i tre status di una combinazione si scelgono: sono riferimenti.
   D112: uno status non ha modificatori né comportamenti suoi. Sullo status resta ciò che lo descrive (che cos'è,
   quanto dura, come si accumula, quando finisce); ciò che cambia qualcosa a chi lo porta è un'abilità passiva che lo
   status concede, finché dura. Qui si vede l'elenco «Abilità concesse» e, in sola lettura, i comportamenti e i numeri
   che il server ricompone da quelle abilità. Due gesti rapidi, come per i titoli (D82): «aggiungi un bonus» (nasce
   la passiva e la concessione) e «aggiungi un comportamento» (concede la passiva che porta quel comportamento). */
import { useEffect, useState } from "react";
import { abilitaApi, type AbilitaDef } from "../../api/abilita";
import { catalogoApi, type Polarita, type SezStatus, type StatusCat } from "../../api/catalogo";
import { Attesa, Azioni, Campo, CampoAlias, Elenco, Scelte, Scheda, altezza, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ConcessioniEditor } from "../../components/ConcessioniEditor";
import { BonusEditor } from "../../components/BonusEditor";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { erroreBozze, righeDa, testoModificatori, type Bozza } from "../../lib/modificatori";
import { bonusDa, bozzaConcDa, bozzaConcVuota, erroreConcessioni, oggettoDi, righeConcDa } from "../../lib/titoli";
import {
  UNITA, comportamentiStatus, dettaglioStatus, durataParti, durataTesto, elencoAlias, flagEreditati, norm, numeriStatus, numero,
  passiveConComportamento, possibiliGenitori, secondiDi, sottoStatus, type Unita,
} from "../../lib/catalogo";

const TITOLO = "Status";
const PROPRIO = "__proprio";

export function StatusCatalogo() {
  const { dati, errore, busy, error, setError, fai } = useSezione(catalogoApi.status);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  const [polarita, setPolarita] = useState<Polarita | "">("");
  const [derivaDa, setDerivaDa] = useState<number | null>(null);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperto = typeof scelta === "number" ? dati.status.find((s) => s.id === scelta) ?? null : null;
  const apri = (v: number | "nuova", genitore: number | null = null) => { setError(null); setDerivaDa(genitore); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.status} scelta={scelta} onScegli={(id) => apri(id)} onNuova={() => apri("nuova")} nuova="Nuovo status"
              vuoto="Il catalogo è vuoto." altro={(s) => [s.descrizione]} mostra={(s) => !polarita || s.polarita === polarita}
              filtri={
                <select className="input" value={polarita} aria-label="Polarità" onChange={(e) => setPolarita(e.target.value as Polarita | "")}>
                  <option value="">Positivi e negativi</option>
                  <option value="buono">Positivi</option>
                  <option value="cattivo">Negativi</option>
                </select>
              }
              riga={(s) => ({
                sotto: sottoStatus(s, dati),
                chips: <>
                  {s.flags.length > 0 && <span className="chip muted ab-chip" title={`${s.flags.length} flag: passa sopra alla riga per leggerli`}>{s.flags.length}</span>}
                  {s.concessioni.length + s.concessioni_ereditate.length > 0 && (
                    <span className="chip gold ab-chip" title={`Concede: ${[...s.concessioni_ereditate, ...s.concessioni].map((c) => c.oggetto).join(", ")}`}>
                      {s.concessioni.length + s.concessioni_ereditate.length} conc.</span>
                  )}
                  {numeriStatus(s).length > 0 && (
                    <span className="chip violet ab-chip" title={`Le abilità che concede cambiano i numeri di chi lo porta: ${testoModificatori(numeriStatus(s))}`}>
                      ±{numeriStatus(s).length}</span>
                  )}
                  <span className={`chip ab-chip ${s.polarita === "buono" ? "good" : "bad"}`}>{s.polarita === "buono" ? "positivo" : "negativo"}</span>
                </>,
                dettaglio: dettaglioStatus(s, dati),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `s${aperto.id}-${aperto.archiviata}` : `nuovo-${derivaDa}`} dati={dati} status={aperto} derivaDa={derivaDa} busy={busy} errore={error} fai={fai}
                    chiudi={() => setScelta(null)} creato={(id) => apri(id)} deriva={(id) => apri("nuova", id)} />
          : (
            <Win title="Scheda dello status">
              <p className="small muted">Scegli uno status dall'elenco, oppure creane uno nuovo. Per una variante («Veleno forte») apri lo status di partenza e scegli «Crea un derivato».</p>
              <p className="hint">Uno status nasce solo qui: nell'editor delle meccaniche e in «Applica status» si sceglie da questo elenco.</p>
              <p className="hint">Uno status non ha effetti suoi: ciò che cambia a chi lo porta (numeri, danni a ogni turno, comportamenti) è un'abilità passiva che lo status concede finché dura.</p>
            </Win>
          )}
        <Combinazioni dati={dati} busy={busy} fai={fai} errore={scelta == null ? error : null} />
      </div>
    </div>
  );
}

function Modulo({ dati, status, derivaDa, busy, errore, fai, chiudi, creato, deriva }: {
  dati: SezStatus; status: StatusCat | null; derivaDa: number | null; busy: boolean; errore: string | null; fai: Fai<SezStatus>;
  chiudi: () => void; creato: (id: number) => void; deriva: (id: number) => void;
}) {
  const toast = useToast();
  const madre = derivaDa != null ? dati.status.find((s) => s.id === derivaDa) ?? null : null;
  const durata = durataParti(status?.propri.durata_suggerita_s ?? null, dati.turno_secondi);
  const [m, setM] = useState(() => ({
    nome: status?.nome ?? "", descrizione: status?.descrizione ?? "", polarita: (status?.polarita ?? madre?.polarita ?? "cattivo") as Polarita,
    parent_id: status ? status.parent_id : derivaDa, categoria: status?.propri.categoria ?? "", flags: status?.flags_propri ?? [],
    stack: status?.propri.stack_max == null ? "" : String(status.propri.stack_max), soglia: status?.propri.soglia == null ? "" : String(status.propri.soglia),
    diventa_id: status?.propri.diventa_id ?? null as number | null, durata: durata.valore, unita: durata.unita as Unita,
    dispellabile: status?.dispellabile ?? madre?.dispellabile ?? true,
    tipo: status?.propri.tipo_danno == null ? "" : status.propri.tipo_danno === `voce:${status.id}` ? PROPRIO : status.propri.tipo_danno,
    alias: (status?.alias ?? []).join(", "),
    conc: (status?.concessioni ?? []).map(bozzaConcDa),
    // il gesto «aggiungi un bonus»: le righe scritte adesso, il nome della passiva che nasce, se è vincolata allo
    // status (di norma sì: vale finché lo status è addosso)
    mods: [] as Bozza[], bonusNome: "", bonusVinc: true,
  }));
  /** le abilità passive del catalogo, per il gesto «aggiungi un comportamento» */
  const [passive, setPassive] = useState<{ abilita: AbilitaDef[]; nomi: Record<string, string> } | null>(null);
  useEffect(() => {
    let vivo = true;
    abilitaApi.catalogo().then((c) => {
      if (vivo) setPassive({ abilita: c.abilita, nomi: Object.fromEntries((c.flag ?? []).map((f) => [f.v, f.nome])) });
    }).catch(() => undefined);  // senza, il gesto rapido non c'è: la passiva si concede dall'elenco qui sopra
    return () => { vivo = false; };
  }, []);
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const genitore = m.parent_id == null ? null : dati.status.find((s) => s.id === m.parent_id) ?? null;
  const ereditati = flagEreditati(dati.status, m.parent_id);
  const stack = numero(m.stack), soglia = numero(m.soglia), tempo = numero(m.durata);
  const secondi = m.durata.trim() === "" ? null : secondiDi(tempo, m.unita, dati.turno_secondi);
  const intero = (n: number | null) => n == null || (Number.isInteger(n) && n >= 1 && n <= 99);
  const guasto = !m.nome.trim() ? "Dai un nome allo status."
    : !intero(stack) ? "Gli stack massimi sono un intero da 1 a 99, oppure vuoto."
    : !intero(soglia) ? "La soglia è un intero da 1 a 99, oppure vuota."
    : m.durata.trim() !== "" && secondi == null ? "La durata suggerita è un numero maggiore di zero, oppure vuota."
    : m.diventa_id != null && soglia == null ? "Per trasformarsi in un altro status serve la soglia di stack."
    : erroreBozze(m.mods) || erroreConcessioni(m.conc, dati.concedibili);
  const nomeTipo = (rif: string | null) => dati.tipi_danno.find((t) => t.rif === rif)?.nome ?? rif ?? "";
  const eredita = (v: string | number | null | undefined, testo = (x: string | number) => String(x)) =>
    (genitore && v != null && v !== "" ? `da ${genitore.nome}: ${testo(v)}` : "");
  const basi = status ? Object.entries(dati.basi).filter(([, id]) => id === status.id).map(([f]) => f) : [];
  const figli = status ? dati.status.filter((s) => s.parent_id === status.id).length : 0;
  const altri = dati.status.filter((s) => s.id !== status?.id && (!s.archiviata || s.id === m.diventa_id))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
  // D112: sullo status restano solo i flag che dicono quando finisce e le altre regole; i comportamenti sono delle
  // abilità passive che concede
  const regole = dati.flags.filter((f) => !f.modificatore).map((f) => ({ key: f.key, label: f.testo, title: f.key }));
  const concesse = m.conc.flatMap((c) => { const o = oggettoDi(c); return o?.tipo === "abilita" ? [o.id] : []; });
  const daConcedere = passive ? passiveConComportamento(passive.abilita, passive.nomi, concesse) : [];
  const comportamenti = status ? comportamentiStatus(status, dati) : [];
  const numeri = status ? numeriStatus(status) : [];

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = {
      nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, polarita: m.polarita, parent_id: m.parent_id, categoria: m.categoria || null,
      flags: m.flags.filter((f) => !ereditati.includes(f)), stack_max: stack, soglia, diventa_id: m.diventa_id, durata_suggerita_s: secondi,
      dispellabile: m.dispellabile, tipo_danno: m.tipo && m.tipo !== PROPRIO ? m.tipo : null, danno_proprio: m.tipo === PROPRIO, alias: elencoAlias(m.alias),
      // D112: nessun `modificatori`: un bonus diventa una passiva concessa (nasce con la concessione, come per un titolo)
      bonus: bonusDa(righeDa(m.mods), m.bonusNome, m.bonusVinc), concessioni: righeConcDa(m.conc),
    };
    const r = await fai(() => (status ? catalogoApi.modificaStatus(status.id, corpo) : catalogoApi.creaStatus(corpo)));
    if (!r) return;
    const salvato = r.status.find((x) => x.id === (status?.id ?? r.id));
    if (salvato) set({ conc: salvato.concessioni.map(bozzaConcDa), mods: [], bonusNome: "", bonusVinc: true });
    toast("CATALOGO", [status ? `«${corpo.nome}» aggiornato: vale subito per chi lo ha addosso.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? [])],
          { gold: !status });
    if (!status && r.id != null) creato(r.id);
  }

  return (
    <Scheda titolo={status ? `Scheda · ${status.nome}` : madre ? `Nuovo derivato di ${madre.nome}` : "Nuovo status"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" title="Se lo cambi, il nome di prima resta fra gli altri nomi: le abilità già scritte lo ritrovano">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Polarità" title="Il motore la usa per dissolvi, ruba e cure: positivo = beneficio, negativo = dannoso">
          <select className="input" value={m.polarita} onChange={(e) => set({ polarita: e.target.value as Polarita })}>
            <option value="cattivo">Negativo</option>
            <option value="buono">Positivo</option>
          </select>
        </Campo>
        <Campo label="Deriva da" title="Un derivato eredita i flag e i campi lasciati vuoti, e per il motore è anche il suo genitore: chi resiste a Veleno resiste a Veleno forte">
          <select className="input" value={m.parent_id ?? ""} onChange={(e) => set({ parent_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">— nessuno: è uno status di base —</option>
            {possibiliGenitori(dati.status, status?.id ?? null, m.parent_id).map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Categoria" title="Status della stessa categoria si escludono a vicenda">
          <select className="input" value={m.categoria} onChange={(e) => set({ categoria: e.target.value })}>
            <option value="">{eredita(genitore?.categoria) || "— nessuna —"}</option>
            {dati.categorie.map((c) => <option key={c.key} value={c.key} title={c.testo}>{c.key}</option>)}
          </select>
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione ?? ""} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <Campo label="Durata suggerita" title="Solo un suggerimento per chi lo applica. Vuota = resta finché non viene rimosso">
          <span className="ct-colore">
            <input className="input num" inputMode="decimal" value={m.durata} onChange={(e) => set({ durata: e.target.value })}
                   placeholder={eredita(genitore?.durata_suggerita_s, (s) => durataTesto(Number(s), dati.turno_secondi)) || "perenne"} />
            <select className="input" value={m.unita} aria-label="Unità della durata" onChange={(e) => set({ unita: e.target.value as Unita })}>
              {UNITA.map((u) => <option key={u} value={u}>{u}</option>)}
            </select>
          </span>
        </Campo>
        <Campo label="Stack massimi" title="Quanti stack può accumulare. Vuoto = nessun limite">
          <input className="input num" inputMode="numeric" value={m.stack} placeholder={eredita(genitore?.stack_max) || "nessun limite"} onChange={(e) => set({ stack: e.target.value })} />
        </Campo>
        <Campo label="Soglia di stack" title="Raggiunti questi stack lo status sparisce e diventa l'altro, da solo">
          <input className="input num" inputMode="numeric" value={m.soglia} placeholder={eredita(genitore?.soglia) || "nessuna"} onChange={(e) => set({ soglia: e.target.value })} />
        </Campo>
        <Campo label="Alla soglia diventa">
          <select className="input" value={m.diventa_id ?? ""} onChange={(e) => set({ diventa_id: e.target.value ? Number(e.target.value) : null })}>
            <option value="">— niente —</option>
            {altri.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Tipo di danno" largo title="Il tipo del danno a turno, o della resistenza o vulnerabilità che dà">
          <select className="input" value={m.tipo} onChange={(e) => set({ tipo: e.target.value })}>
            <option value="">{genitore?.tipo_danno ? `da ${genitore.nome}: ${nomeTipo(genitore.tipo_danno)}` : "— nessuno —"}</option>
            <option value={PROPRIO}>È lui stesso un tipo di danno (come Veleno)</option>
            {dati.tipi_danno.filter((t) => t.rif !== `voce:${status?.id}` && (!t.archiviata || t.rif === m.tipo))
              .map((t) => <option key={t.rif} value={t.rif}>{t.nome} · {t.origine}</option>)}
          </select>
        </Campo>
        <label className="ab-check small ab-largo" title="Un effetto «dissolvi» o «purifica» può toglierlo">
          <input type="checkbox" checked={m.dispellabile} onChange={(e) => set({ dispellabile: e.target.checked })} /> si può dissolvere
        </label>
        <Scelte legenda="Quando finisce e altre regole" opzioni={regole} scelte={m.flags} fisse={ereditati} onChange={(flags) => set({ flags })} />
        <fieldset className="ab-largo ab-gruppo" title="Le abilità (e gli status) del catalogo che lo status dà a chi lo ha addosso: è il solo modo in cui uno status cambia qualcosa a chi lo porta. Vincolata: vale finché lo status dura, e chi ha maturato un progresso suo sull'abilità lo tiene. Non vincolata: la riceve una volta, quando lo status arriva, e resta sua">
          <legend className="label">Abilità concesse</legend>
          <ConcessioniEditor righe={m.conc} onChange={(conc) => set({ conc })} cat={dati.concedibili} fonte="lo status" status disabled={busy} />
          {genitore && [...genitore.concessioni_ereditate, ...genitore.concessioni].length > 0 && (
            <p className="hint" title={[...genitore.concessioni_ereditate, ...genitore.concessioni].map((c) => c.testo).join("\n")}>
              Da {genitore.nome} eredita anche: {[...genitore.concessioni_ereditate, ...genitore.concessioni].map((c) => c.oggetto).join(", ")}.
            </p>
          )}
          <div className="row">
            <select className="input md-quale" value="" disabled={busy || daConcedere.length === 0} aria-label="Aggiungi un comportamento"
                    title="Concede allo status, in modo vincolato, l'abilità passiva del catalogo che porta quel comportamento: vale per chiunque lo porti, finché dura. Un comportamento che non è in elenco si crea in Mondo → Abilità: un'abilità passiva con quel comportamento"
                    onChange={(e) => { if (e.target.value) set({ conc: [...m.conc, { ...bozzaConcVuota(), oggetto: `a:${e.target.value}`, vincolata: true }] }); }}>
              <option value="">{daConcedere.length ? "+ Aggiungi un comportamento…" : passive ? "Nessun altro comportamento da aggiungere" : "Comportamenti: caricamento…"}</option>
              {daConcedere.map((a) => <option key={a.id} value={a.id}>{a.comportamenti} — «{a.nome}»</option>)}
            </select>
          </div>
        </fieldset>
        <fieldset className="ab-largo ab-gruppo" title="Un bonus ai numeri di chi porta lo status (statistiche, valori derivati, massimi, potenza dei miracoli). Salvando nasce un'abilità passiva che porta il bonus, e lo status la concede. Una riga «dalla fonte» prende il valore dall'intensità con cui lo status è applicato; una riga con il valore scritto vale per ogni stack">
          <legend className="label">Aggiungi un bonus ai numeri</legend>
          <BonusEditor id="ct-mod" righe={m.mods} onChange={(mods) => set({ mods })} nome={m.bonusNome} onNome={(bonusNome) => set({ bonusNome })}
                       vincolata={m.bonusVinc} onVincolata={(bonusVinc) => set({ bonusVinc })} concessioni={status?.concessioni ?? []}
                       fonte="lo status" disabled={busy} />
        </fieldset>
        {status && (comportamenti.length > 0 || numeri.length > 0) && (
          <div className="ab-largo stack" role="group" aria-label="Che cosa fa a chi lo porta, in sola lettura">
            <span className="label" title="Ricomposto dalle abilità che lo status concede in modo vincolato, sue ed ereditate. Si cambia sull'abilità che lo porta (Mondo → Abilità), oppure togliendo o aggiungendo una concessione">Che cosa fa a chi lo porta (dalle abilità concesse)</span>
            {comportamenti.length > 0 && <p className="small" title={comportamenti.join("\n")}><span className="muted">Comportamenti</span> {comportamenti.join(" · ")}</p>}
            {numeri.length > 0 && <p className="small" title={numeri.map((x) => x.testo).join("\n")}><span className="muted">Numeri</span> {testoModificatori(numeri)}</p>}
          </div>
        )}
        <CampoAlias value={m.alias} onChange={(alias) => set({ alias })} />
        {basi.length > 0 && (
          <p className="hint ab-largo">È lo status che il motore applica da solo per: {basi.join(", ")}. Vale il più vecchio fra quelli di base non archiviati con quel flag: archiviando questo, passa al successivo.</p>
        )}
        {status && figli > 0 && <p className="hint ab-largo">{figli} {figli === 1 ? "status deriva" : "status derivano"} da questo: ciò che cambi qui vale anche per loro.</p>}
        {status && (
          <div className="row ab-largo">
            <button type="button" className="btn ghost" disabled={busy || status.archiviata} title={`Crea una variante di ${status.nome}: eredita flag e campi vuoti`}
                    onClick={() => deriva(status.id)}>Crea un derivato</button>
          </div>
        )}
        <Azioni esiste={!!status} archiviata={!!status?.archiviata} busy={busy} guasto={guasto} errore={errore}
                onArchivia={() => status && fai(() => catalogoApi.archiviaStatus(status.id, !status.archiviata))} />
      </form>
    </Scheda>
  );
}

function Combinazioni({ dati, busy, fai, errore }: { dati: SezStatus; busy: boolean; fai: Fai<SezStatus>; errore: string | null }) {
  const [a, setA] = useState(""), [b, setB] = useState(""), [r, setR] = useState("");
  const scelte = dati.status.filter((s) => !s.archiviata).sort((x, y) => norm(x.nome).localeCompare(norm(y.nome), "it"));
  const guasto = a && b && a === b ? "Servono due status diversi." : "";
  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    if (!a || !b || !r || guasto) return;
    if (await fai(() => catalogoApi.creaCombinazione(Number(a), Number(b), Number(r)))) { setA(""); setB(""); setR(""); }
  }
  const scegli = (v: string, set: (x: string) => void, label: string) => (
    <select className="input" value={v} aria-label={label} onChange={(e) => set(e.target.value)}>
      <option value="">{label}</option>
      {scelte.map((s) => <option key={s.id} value={s.id}>{s.nome}</option>)}
    </select>
  );
  return (
    <Win title="Combinazioni" right={<span className="small muted">{dati.combinazioni.length}</span>}>
      <p className="hint">Chi ha addosso i due status può vederli diventare il terzo. Il programma non lo fa da solo: apre una richiesta e decidi tu. Vale anche per i derivati.</p>
      {dati.combinazioni.length > 0 && (
        <ul className="ab-cat scroll-y" style={altezza("min(30vh, 240px)")}>
          {dati.combinazioni.map((c) => (
            <li key={c.id} className="ab-cat-r">
              <span className="ab-sotto">{c.a_nome} + {c.b_nome} → <strong>{c.risultato_nome}</strong></span>
              <button type="button" className="btn ghost icon" disabled={busy} aria-label={`Togli la combinazione ${c.a_nome} più ${c.b_nome}`}
                      title="Togli la regola. Le richieste già aperte restano" onClick={() => fai(() => catalogoApi.eliminaCombinazione(c.id))}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <form className="ct-combo" onSubmit={aggiungi}>
        {scegli(a, setA, "Primo status")}
        {scegli(b, setB, "Secondo status")}
        {scegli(r, setR, "Diventano")}
        <button className="btn primary" type="submit" disabled={busy || !a || !b || !r || !!guasto}>Aggiungi</button>
      </form>
      <span className="hint bad" role="alert">{guasto}</span>
      <InlineError message={errore} />
    </Win>
  );
}
