/* Catalogo → Preset (D515, P-6; solo Master). Un preset dei PNG è una voce del catalogo che compone per id pezzi che
   esistono già: l'aspetto (un'etichetta: Ruolo, Età…), il preset da cui eredita, i campi dello strato (fasce, scale,
   profilo, testi, stile dei nomi, gruppi da pescare), le FONTE e PROPOSTA di ogni valore (al passaggio del mouse), gli
   spunti per elenco, i pezzi (abilità con la fascia di grado, oggetti, status, spunti di un gruppo) e l'ambito (dove si
   applica). Salvando, il server lo fa leggere al motore dei PNG: ciò che il motore non sa leggere non si salva. Le
   funzioni pure sono in lib/preset.ts. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../../api/client";
import { pngApi, type ConfrontoPng } from "../../api/png";
import { presetApi, type PresetDef, type SezPreset } from "../../api/preset";
import { Attesa, Azioni, Campo, Elenco, NotaCopia, Scheda, altezza, nomeCopia, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { SceltaRicerca, type Opzione } from "../../components/SceltaRicerca";
import { Tabs } from "../../components/Tabs";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { Loading } from "../../components/Status";
import { AttBar } from "../../components/png/PngParts";
import {
  FASCE, gradi, MODI, NOMI_FASCE, corpoDa, erroreModulo, fonteDi, moduloDa, tipoFonte,
  type ModuloPreset, type RigaAltroPezzo,
} from "../../lib/preset";
import { attLabel } from "../../lib/png";

const TITOLO = "Preset dei PNG";
const parola = (k: string) => k.replace(/_/g, " ");
const TIPI_PEZZO: Record<string, string> = { abilita: "Abilità", oggetto: "Oggetto", status: "Status", spunto: "Spunto" };
const TIPI_AMBITO: Record<string, string> = {
  razza: "Razza", tipo_possedimento: "Tipo di possedimento", preset: "Preset", organizzazione: "Organizzazione", possedimento: "Possedimento",
};

export function Preset() {
  const { dati, errore, busy, error, setError, fai } = useSezione(presetApi.catalogo);
  const sc = useScelta(setError);
  const scelta = sc.scelta;
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const aperta = typeof scelta === "number" ? dati.preset.find((p) => p.id === scelta) ?? null : null;
  const modello = sc.modello != null ? dati.preset.find((x) => x.id === sc.modello) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={dati.preset} scelta={scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuovo preset"
              vuoto="Nessun preset: crea il primo."
              altro={(p) => [p.descrizione, p.aspetto, p.eredita, ...p.ambiti.map((a) => a.nome)]}
              riga={(p) => ({
                sotto: [p.aspetto ?? "", p.ambiti.length ? `vale per ${p.ambiti.map((a) => a.nome).join(" + ")}` : "", p.eredita ? `eredita da ${p.eredita}` : ""]
                  .filter(Boolean).join(" · ") || "si sceglie",
                chips: <>
                  {p.base && <span className="chip gold ab-chip" title="Di base: vale per ogni PNG, prima di ogni altro">base</span>}
                  {p.pezzi.length > 0 && <span className="chip muted ab-chip" title={`${p.pezzi.length} pezzi: spunti, abilità, oggetti, status`}>{p.pezzi.length}</span>}
                  {p.nati > 0 && <span className="chip violet ab-chip" title={`${p.nati} PNG nati da questo preset`}>{p.nati} PNG</span>}
                </>,
                dettaglio: [p.descrizione, ...Object.entries(p.dati).slice(0, 6).map(([k, v]) => `${parola(k)}: ${JSON.stringify(v)}`)].filter(Boolean).join("\n"),
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `p${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} dati={dati} preset={aperta} modello={aperta ? null : modello}
                    busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creato={sc.creato} nuova={sc.nuova} duplica={sc.duplica} />
          : (
            <Win title="Scheda del preset">
              <p className="small muted">Un preset dice entro quali limiti nasce un PNG: fasce, scale, spunti, pezzi del catalogo. Si applica perché il Master lo sceglie (un ruolo, un'età) o perché il PNG sta nel suo <b>ambito</b> (una razza, un tipo di luogo, un'organizzazione, un altro preset). Fra due preset che dicono la stessa cosa vince il più specifico.</p>
              <p className="hint">FONTE e PROPOSTA di ogni valore si leggono passando sopra al segno accanto al campo.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

/** Il segno della FONTE o PROPOSTA di un percorso: il testo al passaggio del mouse. */
function Fonte({ m, percorso }: { m: ModuloPreset; percorso: string }) {
  const t = fonteDi(m.fonti, percorso);
  if (!t) return null;
  const tipo = tipoFonte(t);
  return <span className={`chip ab-chip ${tipo === "proposta" ? "warn" : tipo === "fonte" ? "good" : "muted"}`} title={t}>{tipo === "proposta" ? "P" : tipo === "fonte" ? "F" : "·"}</span>;
}

type Parte_ = "strato" | "nomi" | "spunti" | "pezzi" | "ambito" | "fonti" | "altro" | "varianti";

function Modulo({ dati, preset, modello, busy, errore, fai, chiudi, creato, nuova, duplica }: {
  dati: SezPreset; preset: PresetDef | null; modello: PresetDef | null; busy: boolean; errore: string | null; fai: Fai<SezPreset>;
  chiudi: () => void; creato: (id: number) => void; nuova: () => void; duplica: (id: number) => void;
}) {
  const toast = useToast();
  const t = dati.telaio;
  const [m, setM] = useState<ModuloPreset>(() => {
    const base = moduloDa(preset ?? modello, t);
    return preset ? base : { ...base, nome: modello ? nomeCopia(modello.nome, dati.preset.map((x) => x.nome)) : "" };
  });
  const [tab, setTab] = useState<Parte_>("strato");
  const set = (p: Partial<ModuloPreset>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("preset", preset?.id ?? "nuova", m, setM);
  const guasto = erroreModulo(m);
  const ruolo = !!preset && preset.aspetto === "Ruolo" && !preset.ambiti.length && !preset.base;

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const poi = vuoleNuova(e);
    const corpo = corpoDa(m);
    const r = await fai(() => (preset ? presetApi.modifica(preset.id, corpo) : presetApi.crea(corpo)));
    if (!r) return;
    const salvato = r.preset.find((x) => x.id === (preset?.id ?? r.id));
    if (salvato) setM(moduloDa(salvato, r.telaio));
    bozza.salvato();
    toast("CATALOGO", [preset ? `«${corpo.nome}» aggiornato: vale per i PNG che nascono da adesso.` : `«${corpo.nome}» è nel catalogo.`, ...(r.note ?? []).slice(0, 3)],
          { gold: !preset });
    if (poi) nuova();
    else if (!preset && r.id != null) creato(r.id);
  }

  const tabs: { key: Parte_; label: string; count?: number }[] = [
    { key: "strato", label: "Fasce e scale" }, { key: "nomi", label: "Nomi" },
    { key: "spunti", label: "Spunti", count: m.spunti.length }, { key: "pezzi", label: "Pezzi", count: m.pezzi.length },
    { key: "ambito", label: "Ambito", count: m.ambiti.length }, { key: "fonti", label: "Fonti", count: m.fonti.length },
    { key: "altro", label: "Altro" }, ...(ruolo ? [{ key: "varianti" as const, label: "Varianti di razza" }] : []),
  ];
  const eredi = dati.preset.filter((p) => p.id !== preset?.id && !p.archiviata).map((p) => ({ value: String(p.id), nome: p.nome, gruppo: p.aspetto ?? "Senza aspetto" }));

  return (
    <Scheda titolo={preset ? `Preset · ${preset.nome}` : "Nuovo preset"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <NotaCopia da={modello?.nome} />
        <Campo label="Nome" title="Se lo cambi, i PNG nati da questo preset lo seguono: è indicato per id">
          <input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} />
        </Campo>
        <Campo label="Aspetto" title="Un'etichetta del catalogo (Ruolo, Età, Razza…): nomina lo strato e mette il preset fra quelli da scegliere. Un dato, non un tipo">
          <select className="input" value={m.aspetto_id} onChange={(e) => set({ aspetto_id: e.target.value })}>
            <option value="">— nessuno —</option>
            {dati.etichette.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
          </select>
        </Campo>
        <Campo label="Descrizione" largo>
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} />
        </Campo>
        <div className="field">
          <span className="label" title="Prende tutto da un altro preset, poi cambia ciò che scrive (un livello)">Eredita da</span>
          <SceltaRicerca label="Eredita da" opzioni={eredi} value={m.eredita_id} vuota="— nessuno —" placeholder="Cerca un preset…"
                         onChange={(v) => set({ eredita_id: v })} />
        </div>
        <label className="ab-check small" title="Vale per ogni PNG, prima di ogni altro preset (come «Taratura»)">
          <input type="checkbox" checked={m.base} onChange={(e) => set({ base: e.target.checked })} /> di base (vale per tutti)
        </label>
        <div className="ab-largo">
          <Tabs tabs={tabs} active={tab} onChange={setTab} label="Parti del preset">
            {tab === "strato" && <Strato m={m} set={set} dati={dati} />}
            {tab === "nomi" && <NomiEditor m={m} set={set} />}
            {tab === "spunti" && <Spunti m={m} set={set} dati={dati} />}
            {tab === "pezzi" && <Pezzi m={m} set={set} dati={dati} />}
            {tab === "ambito" && <Ambito m={m} set={set} dati={dati} self={preset?.id ?? null} />}
            {tab === "fonti" && <Fonti m={m} set={set} />}
            {tab === "altro" && (
              <div className="stack">
                <p className="xs muted">I campi del preset che non hanno un posto qui sopra, come oggetto JSON (canone, dove vive, prezzi, luoghi…). Campi ammessi: {t.campi.join(", ")}.</p>
                <textarea className="input mono" rows={10} value={m.altro} spellCheck={false} onChange={(e) => set({ altro: e.target.value })} />
              </div>
            )}
            {tab === "varianti" && preset && <Varianti presetId={preset.id} />}
          </Tabs>
        </div>
        {preset && <p className="hint ab-largo">{preset.nati ? `${preset.nati} PNG nati da questo preset: restano come sono, i prossimi nascono dal preset nuovo.` : "Nessun PNG è ancora nato da questo preset."}</p>}
        <Azioni esiste={!!preset} archiviata={!!preset?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onDuplica={preset ? () => duplica(preset.id) : undefined}
                onArchivia={() => preset && fai(() => presetApi.archivia(preset.id, !preset.archiviata))} />
      </form>
    </Scheda>
  );
}

type Parte = { m: ModuloPreset; set: (p: Partial<ModuloPreset>) => void };

/* ---------------- fasce, scale, profilo, testi, mestiere ---------------- */
function Strato({ m, set, dati }: Parte & { dati: SezPreset }) {
  const t = dati.telaio;
  const opzScala = (k: string) => [
    ...(t.scale[k] ?? []).map((v) => ({ v: `v:${v}`, n: parola(v) })),
    { v: "s:-1", n: "un gradino in giù" }, { v: "s:1", n: "un gradino in su" },
  ];
  const scalaSel = (k: string, valore: string, onChange: (v: string) => void, label: string) => {
    const opz = opzScala(k);
    const extra = valore && !opz.some((o) => o.v === valore) ? [{ v: valore, n: valore.startsWith("s:") ? `sposta ${valore.slice(2)}` : valore.slice(2) }] : [];
    return (
      <select className="input" aria-label={label} value={valore} onChange={(e) => onChange(e.target.value)}>
        <option value="">—</option>
        {[...opz, ...extra].map((o) => <option key={o.v} value={o.v}>{o.n}</option>)}
      </select>
    );
  };
  return (
    <div className="ps-griglia">
      <fieldset className="ab-gruppo">
        <legend className="label">Fasce</legend>
        {FASCE.map((k) => (
          <div key={k} className="ps-riga">
            <span className="small" title={`${NOMI_FASCE[k]}: [minimo, massimo]. Vuoto = questo preset non lo dice`}>{NOMI_FASCE[k]}</span>
            <input className="input num" inputMode="decimal" aria-label={`${NOMI_FASCE[k]}: minimo`} value={m.fasce[k].da}
                   onChange={(e) => set({ fasce: { ...m.fasce, [k]: { ...m.fasce[k], da: e.target.value } } })} />
            <span className="muted">–</span>
            <input className="input num" inputMode="decimal" aria-label={`${NOMI_FASCE[k]}: massimo`} value={m.fasce[k].a}
                   onChange={(e) => set({ fasce: { ...m.fasce, [k]: { ...m.fasce[k], a: e.target.value } } })} />
            <Fonte m={m} percorso={k} />
          </div>
        ))}
      </fieldset>
      <fieldset className="ab-gruppo">
        <legend className="label">Scale</legend>
        {Object.keys(m.scale).map((k) => (
          <div key={k} className="ps-riga">
            <span className="small">{parola(k)}</span>
            {scalaSel(k, m.scale[k], (v) => set({ scale: { ...m.scale, [k]: v } }), parola(k))}
            <Fonte m={m} percorso={k} />
          </div>
        ))}
        {Object.keys(m.profilo).map((s) => (
          <div key={s} className="ps-riga">
            <span className="small" title="Profilo della statistica: bassa, media, alta, o un gradino rispetto a ciò che arriva">{s}</span>
            {scalaSel("profilo", m.profilo[s], (v) => set({ profilo: { ...m.profilo, [s]: v } }), `Profilo ${s}`)}
            <Fonte m={m} percorso={`profilo.${s}`} />
          </div>
        ))}
        <div className="ps-riga">
          <span className="small" title="Conta nel gruppo">conta</span>
          <select className="input" value={m.conta} onChange={(e) => set({ conta: e.target.value })}>
            <option value="">—</option>
            {t.conta.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <Fonte m={m} percorso="conta" />
        </div>
      </fieldset>
      <fieldset className="ab-gruppo">
        <legend className="label" title="Uno o più gradini: il PNG ne pesca uno">Ricchezza <Fonte m={m} percorso="ricchezza" /></legend>
        <div className="ab-chips">
          {(t.scale.ricchezza ?? []).map((r) => (
            <label key={r} className={`chip ab-scelta ${m.ricchezza.includes(r) ? "violet" : "muted"}`}>
              <input type="checkbox" checked={m.ricchezza.includes(r)}
                     onChange={(e) => set({ ricchezza: e.target.checked ? (t.scale.ricchezza ?? []).filter((x) => x === r || m.ricchezza.includes(x)) : m.ricchezza.filter((x) => x !== r) })} />
              {r}
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset className="ab-gruppo">
        <legend className="label" title="Quanto sposta le frequenze di primo contatto (punti percentuali); vuoto = niente">Atteggiamento <Fonte m={m} percorso="atteggiamento" /></legend>
        <div className="ps-att">
          {t.atteggiamenti.map((a) => (
            <label key={a} className="ps-riga small">
              <span>{attLabel(a)}</span>
              <input className="input num" inputMode="numeric" value={m.atteggiamento[a] ?? ""} aria-label={`Atteggiamento ${parola(a)}`}
                     onChange={(e) => set({ atteggiamento: { ...m.atteggiamento, [a]: e.target.value } })} />
              <Fonte m={m} percorso={`atteggiamento.${a}`} />
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset className="ab-gruppo ps-largo">
        <legend className="label" title="Un mestiere scritto come testo (quando non è una skill del catalogo: quella va fra i pezzi, elenco «mestiere»)">Mestiere scritto <Fonte m={m} percorso="mestiere" /></legend>
        {m.mestiere ? (
          <div className="ps-riga">
            <input className="input" value={m.mestiere.nome} aria-label="Mestiere" placeholder="Armi, Commercio…" onChange={(e) => set({ mestiere: { ...m.mestiere!, nome: e.target.value } })} />
            {(["da", "a"] as const).map((k) => (
              <select key={k} className="input" aria-label={`Mestiere: grado ${k === "da" ? "minimo" : "massimo"}`} value={m.mestiere![k]}
                      onChange={(e) => set({ mestiere: { ...m.mestiere!, [k]: e.target.value } })}>
                <option value="">—</option>
                {gradi().map((g) => <option key={g} value={g}>{g}</option>)}
              </select>
            ))}
            <button type="button" className="btn ghost icon" aria-label="Togli il mestiere scritto" title="Togli" onClick={() => set({ mestiere: null })}>✕</button>
          </div>
        ) : <button type="button" className="btn ghost tv-mini" onClick={() => set({ mestiere: { nome: "", da: "", a: "" } })}>+ Mestiere scritto</button>}
      </fieldset>
      <fieldset className="ab-gruppo ps-largo">
        <legend className="label">Testi</legend>
        {Object.keys(m.testi).map((k) => (
          <label key={k} className="ps-riga small">
            <span>{parola(k)}</span>
            <input className="input" value={m.testi[k]} maxLength={500} onChange={(e) => set({ testi: { ...m.testi, [k]: e.target.value } })} />
            <Fonte m={m} percorso={k} />
          </label>
        ))}
      </fieldset>
    </div>
  );
}

/* ---------------- stile dei nomi ---------------- */
function NomiEditor({ m, set }: Parte) {
  const n = m.nomi;
  const cambia = (p: Partial<typeof n>) => set({ nomi: { ...n, ...p } });
  return (
    <div className="stack">
      <div className="seg" role="group" aria-label="Stile dei nomi">
        {([["nessuno", "Non lo dice"], ["testo", "Un rimando"], ["scritto", "Scritto qui"]] as const).map(([k, l]) => (
          <button key={k} type="button" aria-pressed={n.modo === k} onClick={() => cambia({ modo: k })}>{l}</button>
        ))}
        <Fonte m={m} percorso="nomi" />
      </div>
      <p className="xs muted">Lo stile dei nomi di chi nasce: vince quello del preset più specifico che lo scrive. «Un rimando» = un testo come «dal regno».</p>
      {n.modo === "testo" && <input className="input" value={n.testo} maxLength={200} placeholder="dal regno" aria-label="Rimando dello stile dei nomi" onChange={(e) => cambia({ testo: e.target.value })} />}
      {n.modo === "scritto" && (
        <div className="ps-griglia">
          <label className="field ps-largo"><span className="label">Stile</span>
            <input className="input" value={n.stile} maxLength={500} onChange={(e) => cambia({ stile: e.target.value })} /></label>
          {([["m", "Nomi maschili"], ["f", "Nomi femminili"], ["cognomi", "Cognomi"], ["usati", "Già usati (da evitare)"]] as const).map(([k, l]) => (
            <label key={k} className="field"><span className="label" title="Uno per riga">{l}</span>
              <textarea className="input" rows={5} value={n[k]} onChange={(e) => cambia({ [k]: e.target.value })} /></label>
          ))}
        </div>
      )}
    </div>
  );
}

/* ---------------- spunti per elenco ---------------- */
function Spunti({ m, set, dati }: Parte & { dati: SezPreset }) {
  const t = dati.telaio;
  const elenchi = [...t.rose, ...t.elenchi];
  const [elenco, setElenco] = useState(elenchi[0] ?? "");
  const etichette = useMemo(() => new Map(dati.etichette.map((e) => [e.id, e.nome])), [dati.etichette]);
  const opzioni: Opzione[] = dati.spunti.map((s) => ({ value: String(s.id), nome: s.nome, dettaglio: s.etichette.map((e) => etichette.get(e)).filter(Boolean).join(", ") || undefined }));
  const aggiungi = (voce_id: number | null, nome: string) => {
    if (m.spunti.some((x) => x.elenco === elenco && (voce_id != null ? x.voce_id === voce_id : x.nome === nome))) return;
    set({ spunti: [...m.spunti, { voce_id, nome, elenco, modo: "aggiungi" }] });
  };
  return (
    <div className="stack">
      <p className="xs muted">Le voci delle rose e degli elenchi, per id: lo stesso spunto in due preset è una voce sola. «+» aggiunge a ciò che arriva dagli altri preset, «=» lo sostituisce, «−» toglie.</p>
      <div className="ps-riga">
        <select className="input" aria-label="Elenco" value={elenco} onChange={(e) => setElenco(e.target.value)}>
          <optgroup label="Rose (se ne pesca una voce)">{t.rose.map((r) => <option key={r} value={r}>{parola(r)}</option>)}</optgroup>
          <optgroup label="Elenchi">{t.elenchi.map((r) => <option key={r} value={r}>{parola(r)}</option>)}</optgroup>
        </select>
        <SceltaRicerca className="ps-cerca" label={`Aggiungi uno spunto a «${parola(elenco)}»`} opzioni={opzioni} value="" placeholder="Cerca o scrivi uno spunto…"
                       onChange={(v) => { const s = dati.spunti.find((x) => String(x.id) === v); if (s) aggiungi(s.id, s.nome); }}
                       crea={{ etichetta: (x) => `+ Nuovo spunto «${x}» (nasce salvando)`, fai: async (nome) => { aggiungi(null, nome); return undefined; } }} />
      </div>
      <div className="ps-elenchi scroll-y" style={altezza("min(46vh, 420px)")}>
        {elenchi.filter((e) => m.spunti.some((x) => x.elenco === e)).map((e) => (
          <section key={e} className="ps-elenco">
            <header className="small"><b>{parola(e)}</b> <Fonte m={m} percorso={t.rose.includes(e) ? `rose.${e}` : e} /></header>
            <div className="ab-chips">
              {m.spunti.map((x, i) => x.elenco !== e ? null : (
                <span key={`${x.voce_id ?? x.nome}-${i}`} className={`chip ps-spunto ${x.modo === "togli" ? "bad" : x.modo === "solo" ? "gold" : "muted"}`}
                      title={[MODI.find((o) => o.valore === x.modo)?.titolo, x.voce_id == null ? "spunto nuovo: nasce salvando" : ""].filter(Boolean).join(" · ")}>
                  <button type="button" className="ps-modo" aria-label={`Modo di «${x.nome}»: ${x.modo}. Clic per cambiarlo`}
                          onClick={() => set({ spunti: m.spunti.map((y, j) => j !== i ? y : { ...y, modo: MODI[(MODI.findIndex((o) => o.valore === y.modo) + 1) % MODI.length].valore }) })}>
                    {MODI.find((o) => o.valore === x.modo)?.segno}
                  </button>
                  {x.nome}{x.voce_id == null ? " *" : ""}
                  <button type="button" aria-label={`Togli «${x.nome}»`} onClick={() => set({ spunti: m.spunti.filter((_, j) => j !== i) })}>×</button>
                </span>
              ))}
            </div>
          </section>
        ))}
        {!m.spunti.length && <p className="small muted">Nessuno spunto: il preset prende gli elenchi dagli altri.</p>}
      </div>
    </div>
  );
}

/* ---------------- pezzi: abilità, oggetti, status, spunti di un gruppo ---------------- */
const pezzoVuoto = (): RigaAltroPezzo => ({ voce_id: null, nome: "", tipo: "", elenco: null, modo: "aggiungi", gruppo: "", peso: "", probabilita: "",
                                          grado_min: "", grado_max: "", quantita_min: "", quantita_max: "" });

function Pezzi({ m, set, dati }: Parte & { dati: SezPreset }) {
  const t = dati.telaio;
  const opzioni: Opzione[] = [
    ...dati.pezzi.map((x) => ({ value: `${x.tipo}:${x.id}`, nome: x.nome, gruppo: TIPI_PEZZO[x.tipo] ?? x.tipo })),
    ...dati.spunti.map((x) => ({ value: `spunto:${x.id}`, nome: x.nome, gruppo: "Spunto" })),
  ];
  const cambia = (i: number, p: Partial<RigaAltroPezzo>) => set({ pezzi: m.pezzi.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  const gruppi = [...new Set([...m.pezzi.map((x) => x.gruppo.trim()).filter(Boolean), ...m.gruppi.map((g) => g.nome)])];
  const righeDi = (g: string) => m.gruppi.find((x) => x.nome === g)?.righe ?? "";
  const num = (i: number, k: keyof RigaAltroPezzo, label: string, title: string, x: RigaAltroPezzo) => (
    <input className="input num md-val" inputMode="decimal" value={String(x[k] ?? "")} placeholder={label} aria-label={`Pezzo ${i + 1}: ${label}`} title={title}
           onChange={(e) => cambia(i, { [k]: e.target.value })} />
  );
  return (
    <div className="stack">
      <p className="xs muted">Ciò che il PNG riceve per id. Un'abilità nell'elenco «{t.mestiere}» è il suo mestiere, con la fascia di grado (I–X) da cui si pesca. Le righe di uno stesso <b>gruppo</b> sono una tabella: se ne pescano tante quante dice il gruppo, con i pesi; la probabilità dice quante volte su cento una riga c'è.</p>
      {m.pezzi.length > 0 && (
        <ul className="md-righe scroll-y" style={altezza("min(40vh, 360px)")}>
          {m.pezzi.map((x, i) => (
            <li key={i} className="md-riga">
              <SceltaRicerca className="md-quale" label={`Pezzo ${i + 1}: che cosa`} opzioni={opzioni} value={x.voce_id != null ? `${x.tipo}:${x.voce_id}` : ""}
                             placeholder="Cerca un'abilità, un oggetto, uno status…"
                             onChange={(v) => { const [tipo, id] = v.split(":"); const o = opzioni.find((z) => z.value === v);
                                                cambia(i, { voce_id: Number(id), tipo, nome: o?.nome ?? "", elenco: tipo === "abilita" ? x.elenco : tipo === "spunto" ? x.elenco : null }); }} />
              {x.tipo === "abilita" && (
                <label className="ab-check small" title="È il mestiere del PNG: si pesca il grado nella fascia">
                  <input type="checkbox" checked={x.elenco === t.mestiere} onChange={(e) => cambia(i, { elenco: e.target.checked ? t.mestiere : null })} /> mestiere
                </label>
              )}
              {x.tipo === "spunto" && (
                <select className="input md-tipo" aria-label={`Pezzo ${i + 1}: elenco`} value={x.elenco ?? ""} onChange={(e) => cambia(i, { elenco: e.target.value || null })}>
                  <option value="">— nessun elenco —</option>
                  {[...t.rose, ...t.elenchi].map((r) => <option key={r} value={r}>{parola(r)}</option>)}
                </select>
              )}
              {x.tipo === "abilita" && (["grado_min", "grado_max"] as const).map((k) => (
                <select key={k} className="input md-val" aria-label={`Pezzo ${i + 1}: grado ${k === "grado_min" ? "minimo" : "massimo"}`} value={x[k]}
                        title="La fascia di grado da cui si pesca" onChange={(e) => cambia(i, { [k]: e.target.value })}>
                  <option value="">{k === "grado_min" ? "da —" : "a —"}</option>
                  {gradi().map((g, n) => <option key={g} value={n + 1}>{g}</option>)}
                </select>
              ))}
              {x.tipo === "oggetto" && <>{num(i, "quantita_min", "× min", "Quante copie, al minimo", x)}{num(i, "quantita_max", "× max", "Quante copie, al massimo", x)}</>}
              <input className="input md-val" list="ps-gruppi" value={x.gruppo} placeholder="gruppo" aria-label={`Pezzo ${i + 1}: gruppo`} maxLength={40}
                     title="Il gruppo (tabella di generazione) da cui si pesca; vuoto = la riga c'è sempre" onChange={(e) => cambia(i, { gruppo: e.target.value })} />
              {x.gruppo.trim() && num(i, "peso", "peso", "Il peso nella tabella del gruppo", x)}
              {num(i, "probabilita", "%", "Quante volte su cento la riga c'è (vuoto = sempre)", x)}
              <button type="button" className="btn ghost icon" aria-label={`Togli il pezzo ${i + 1}`} title="Togli" onClick={() => set({ pezzi: m.pezzi.filter((_, j) => j !== i) })}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <datalist id="ps-gruppi">{gruppi.map((g) => <option key={g} value={g} />)}</datalist>
      <div className="row"><button type="button" className="btn ghost tv-mini" onClick={() => set({ pezzi: [...m.pezzi, pezzoVuoto()] })}>+ Pezzo</button></div>
      <fieldset className="ab-gruppo">
        <legend className="label" title="Quante righe si pescano da ogni gruppo; vuoto = la regola del gioco (per il «Veterano», png_veterano_abilita_min/max)">Gruppi <Fonte m={m} percorso="gruppi" /></legend>
        {gruppi.length ? gruppi.map((g) => (
          <div key={g} className="ps-riga small">
            <span>{g}</span>
            <input className="input num" inputMode="numeric" value={righeDi(g)} placeholder="regola" aria-label={`Righe da pescare dal gruppo ${g}`}
                   onChange={(e) => set({ gruppi: [...m.gruppi.filter((x) => x.nome !== g), { nome: g, righe: e.target.value }] })} />
            <span className="xs muted">righe da pescare · {m.pezzi.filter((x) => x.gruppo.trim() === g).length} nel gruppo</span>
            {!m.pezzi.some((x) => x.gruppo.trim() === g) && (
              <button type="button" className="btn ghost icon" aria-label={`Togli il gruppo ${g}`} title="Togli il gruppo vuoto" onClick={() => set({ gruppi: m.gruppi.filter((x) => x.nome !== g) })}>✕</button>
            )}
          </div>
        )) : <p className="small muted">Nessun gruppo.</p>}
        <NuovoGruppo onAggiungi={(g) => !gruppi.includes(g) && set({ gruppi: [...m.gruppi, { nome: g, righe: "" }] })} />
      </fieldset>
    </div>
  );
}

function NuovoGruppo({ onAggiungi }: { onAggiungi: (g: string) => void }) {
  const [g, setG] = useState("");
  const vai = () => { if (g.trim()) { onAggiungi(g.trim().slice(0, 40)); setG(""); } };
  return (
    <div className="ps-riga">
      <input className="input" value={g} placeholder="Nome di un gruppo nuovo" aria-label="Nome di un gruppo nuovo" maxLength={40}
             onChange={(e) => setG(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); vai(); } }} />
      <button type="button" className="btn ghost tv-mini" disabled={!g.trim()} onClick={vai}>+ Gruppo</button>
    </div>
  );
}

/* ---------------- ambito ---------------- */
function Ambito({ m, set, dati, self }: Parte & { dati: SezPreset; self: number | null }) {
  const opzioni: Opzione[] = dati.ambiti.filter((a) => !(a.tipo === "preset" && a.id === self)).map((a) => ({
    value: a.regno_id != null ? `r:${a.regno_id}` : a.possedimento_id != null ? `p:${a.possedimento_id}` : `v:${a.id}`,
    nome: a.nome, gruppo: TIPI_AMBITO[a.tipo] ?? a.tipo,
  }));
  const nome = (v: string) => opzioni.find((o) => o.value === v);
  return (
    <div className="stack">
      <p className="xs muted">Dove il preset si applica da sé: tutte le righe insieme («Fabbro» + «Città» = il fabbro di città). Senza righe il preset si sceglie (un ruolo, un'età) o vale per tutti se è di base. Fra due preset vince chi ha più righe.</p>
      <ul className="md-righe">
        {m.ambiti.map((a, i) => (
          <li key={`${a}-${i}`} className="md-riga">
            <span className="chip muted ab-chip">{nome(a)?.gruppo ?? "?"}</span>
            <span className="small">{nome(a)?.nome ?? a}</span>
            <span className="spacer" />
            <button type="button" className="btn ghost icon" aria-label={`Togli ${nome(a)?.nome ?? a}`} title="Togli" onClick={() => set({ ambiti: m.ambiti.filter((_, j) => j !== i) })}>✕</button>
          </li>
        ))}
      </ul>
      <SceltaRicerca label="Aggiungi una riga d'ambito" opzioni={opzioni.filter((o) => !m.ambiti.includes(o.value))} value="" placeholder="Una razza, un tipo di luogo, un preset, un'organizzazione…"
                     onChange={(v) => v && set({ ambiti: [...m.ambiti, v] })} />
    </div>
  );
}

/* ---------------- FONTE e PROPOSTA ---------------- */
function Fonti({ m, set }: Parte) {
  const cambia = (i: number, p: Partial<ModuloPreset["fonti"][number]>) => set({ fonti: m.fonti.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  return (
    <div className="stack">
      <p className="xs muted">Da dove viene ogni valore: «FONTE documento» o «PROPOSTA: perché», per percorso («livello», «rose.vuole», «profilo.STR»). Il controllo del motore li legge: una fascia oltre il 99 vuole una FONTE.</p>
      <ul className="md-righe scroll-y" style={altezza("min(40vh, 360px)")}>
        {m.fonti.map((f, i) => (
          <li key={i} className="md-riga">
            <input className="input md-tipo mono" value={f.percorso} placeholder="percorso" aria-label={`Fonte ${i + 1}: percorso`} maxLength={80} onChange={(e) => cambia(i, { percorso: e.target.value })} />
            <input className={`input md-quale ${tipoFonte(f.testo) === "proposta" ? "warn-t" : tipoFonte(f.testo) === "fonte" ? "good-t" : ""}`} value={f.testo}
                   placeholder="FONTE … / PROPOSTA: …" aria-label={`Fonte ${i + 1}: testo`} maxLength={500} title={f.testo} onChange={(e) => cambia(i, { testo: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label={`Togli la fonte ${i + 1}`} title="Togli" onClick={() => set({ fonti: m.fonti.filter((_, j) => j !== i) })}>✕</button>
          </li>
        ))}
      </ul>
      <div className="row"><button type="button" className="btn ghost tv-mini" onClick={() => set({ fonti: [...m.fonti, { percorso: "", testo: "" }] })}>+ Fonte</button></div>
    </div>
  );
}

/* ---------------- varianti di razza di un ruolo (prima in Mondo › PNG › Preset) ---------------- */
function Varianti({ presetId }: { presetId: number }) {
  const [conf, setConf] = useState<ConfrontoPng | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => { setConf(null); setErr(null); pngApi.confronta(presetId).then(setConf).catch((e) => setErr(errorText(e))); }, [presetId]);
  if (err) return <p className="hint bad">{err}</p>;
  if (!conf) return <Loading text="Confronto…" />;
  return (
    <div className="stack">
      <p className="xs muted">Solo ciò che cambia rispetto all'umano adulto di un villaggio di Valeria (com'è salvato).</p>
      <div className="png-conf scroll-y" style={altezza("min(46vh, 420px)")}>
        {Object.entries(conf.varianti).map(([razza, v]) => (
          <section key={razza} className="png-conf-c">
            <header><b>{parola(razza)}</b>{v.errori.length > 0 && <span className="chip bad">serve un motivo</span>}</header>
            {v.errori.map((e) => <p key={e} className="xs bad-t">{e}</p>)}
            <ul>
              {Object.entries(v.cambia).map(([k, d]) => (
                <li key={k} className="xs"><span className="muted">{parola(k)}: </span>
                  {"aggiunte" in d
                    ? <>{(d.aggiunte as { voce: string }[]).map((x) => <span key={x.voce} className="good-t">+ {x.voce} </span>)}{(d.tolte as string[]).map((x) => <s key={x} className="muted">{x} </s>)}</>
                    : k === "atteggiamento" ? <AttBar f={d[razza] as Record<string, number>} />
                    : <><s className="muted">{JSON.stringify(d.umano)}</s> → <span className="good-t">{JSON.stringify(d[razza])}</span> <span className="muted">({String(d.da)})</span></>}
                </li>
              ))}
              {!Object.keys(v.cambia).length && <li className="xs muted">Nessuna differenza: vale il preset del ruolo.</li>}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
