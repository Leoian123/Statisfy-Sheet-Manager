/* Forgia · gruppo "Mondo": PNG (sul motore dei preset, come Mondo → PNG) e Incontro. */
import { useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { forgeApi, type DropProfile, type Draft } from "../api/forge";
import type { Combattimento, Composizione, Scheda, Strati } from "../api/png";
import { Avvisi, ComposizioneView, StratiForm, useCatalogo } from "../components/png/PngParts";
import { SceltaRicerca } from "../components/SceltaRicerca";
import type { PngScontro } from "../api/scontri";
import { aggiungiBottino, bottinoDaVoce, nomeOggetto, opzioniBottino, quantitaBottino, togliBottino, type RigaBottinoIncontro } from "../lib/bottinoIncontro";
import { PNG_MAX, aggiungiPng, latoPng, nomePng, opzioniPng, pngDaVoce, togliPng } from "../lib/pngIncontro";
import { chiaveRarita, concedeTesto, conNome, propostaTesto, specieDiProprio, type RigaCreatura } from "../lib/bestiario";
import { SETTE, SETTE_HELP, SETTE_LABEL, bozzaNuova, maiuscola, nuovoSeme, parola } from "../lib/png";
import {
  DASH, Decided, filled, Lines, NameOr, NumF, Picks, Proposal, PvRow, PvSec, PvText, PvWin, RarityChip, Ref,
  SelF, TextF, nf, ni, useW, type WizardDef, GroupF } from "./engine";
import { regolaTesto } from "../lib/vocabolari";
import { gradoRarita, testoExp } from "../lib/format";
import { nomeVoce, opzioniElenco, primaVoce } from "../lib/forgiaElenchi";

/* =====================================================================
   5. PNG — stesso motore e stessi pezzi della pagina Mondo → PNG (app/png, components/png).
   La bozza è strati + seme + campi scritti a mano; il server pesca e compone a ogni modifica.
   Il wizard produce sempre una scheda completa (Sistema_PNG §4); comparse e schede veloci stanno in Mondo → PNG.
   ===================================================================== */
function PngStrati() {
  const x = useW();
  const { cat, err } = useCatalogo();
  if (err) return <p className="hint bad">{err}</p>;
  if (!cat) return <p className="small muted">Leggo i preset…</p>;
  const comp = x.c.composizione as Composizione | undefined;
  return <>
    <StratiForm cat={cat} idp="wz-png" value={x.d as Strati} onChange={(v) => x.upd((d) => { Object.assign(d, v); })} />
    {comp && <ComposizioneView c={comp} />}
    <Ref>Ogni valore porta lo strato che l'ha deciso: passaci sopra per il file, la riga e FONTE o PROPOSTA. I preset si ritoccano in Mondo → Catalogo → Preset.</Ref>
  </>;
}

function PngPersona() {
  const x = useW();
  const s = x.c.scheda as Scheda | undefined;
  return <>
    <TextF path="nome" label="Nome" max={100} ph={s?.nome ?? ""} hint={s?.nome.startsWith("[") ? "Per questa razza e questo regno i documenti non danno uno stile di nomi: scrivilo tu." : "Vuoto = il nome pescato."} />
    <div className="wz-grid2">
      <NumF path="livello" label="Livello" min={1} max={999} ph={s ? String(s.livello) : ""} hint={x.c.rank ? `Rango di potere: ${x.c.rank}` : undefined} />
      <SelF path="genere" label="Genere" opts={[{ v: "", l: `pescato${s ? ` (${s.genere === "f" ? "donna" : "uomo"})` : ""}` }, { v: "f", l: "donna" }, { v: "m", l: "uomo" }]} />
    </div>
    <div className="png-wz-pesca">
      <span className="label">Seme</span><span className="mono small">{x.d.seme}</span>
      <button type="button" className="btn" onClick={() => x.upd((d) => { d.seme = nuovoSeme(); })} title="Ciò che hai scritto a mano resta">Rigenera la pescata</button>
    </div>
    <Ref>Lo stesso seme ridà la stessa persona: è salvato nella scheda, così si sa sempre da dove viene.</Ref>
  </>;
}

function PngSette() {
  const x = useW();
  const s = x.c.scheda as Scheda | undefined;
  if (!s) return <p className="small muted">Scegli prima gli strati.</p>;
  const campi = ["vuole", "teme", "difetto", "forestieri", "prezzo", "vita", "contraddizione", ...("perche_qui" in s ? ["perche_qui"] : []), "voce"];
  return <>
    <Ref>Gli spunti pescati sono un punto di partenza: riscrivili sul luogo e sulla persona (non «teme il debito col fornitore» ma un nome, una cifra, una scadenza). La contraddizione non si pesca.</Ref>
    {campi.map((k) => (
      <TextF key={k} path={`campi.${k}`} label={SETTE_LABEL[k]} area rows={k === "voce" || k === "contraddizione" ? 2 : 1} max={300}
        req={k === "contraddizione" || k === "perche_qui"}
        ph={String((s as unknown as Record<string, unknown>)[k] ?? (k === "contraddizione" ? s.contraddizione_spunto ?? "" : ""))}
        hint={[SETTE_HELP[k], s.origine?.[k]].filter(Boolean).join(" · ")} />
    ))}
  </>;
}

const png: WizardDef = {
  id: "png", kind: "npcs", group: "Mondo", title: "PNG",
  desc: "Persona completa dai preset (ruolo, età, razza, luogo): entra nell'archivio di Mondo → PNG.",
  heading: "Nuovo PNG",
  intro: "I PNG non sanno che gli Immortali sono giocatori: li vedono come forestieri. La morte di un PNG è definitiva (Sistema PNG, Regola aurea). Il ritratto si aggiunge dall'archivio in Mondo → PNG.",
  fresh: () => ({ ...bozzaNuova(), storia: {}, note: "" }),
  saveLabel: () => "Salva nell'archivio PNG",
  steps: [
    { render: () => <PngStrati /> },
    { render: () => <PngPersona /> },
    { render: () => <PngSette /> },
    { render: () => <>
      <div className="wz-grid2"><TextF path="storia.origine" label="Origine" area rows={2} /><TextF path="storia.eventi" label="Eventi formativi" area rows={2} /></div>
      <TextF path="storia.relazioni" label="Relazioni importanti" ph="es. cognato del sergente Hald" />
      <TextF path="storia.obiettivo_lungo" label="Obiettivo a lungo termine" />
      <TextF path="storia.ganci" label="Ganci per le quest" area rows={2} />
      <div className="wz-secret"><TextF path="storia.segreto" label="Segreto (solo Master)" area rows={2} /></div>
      <Ref>Facoltativo: la scheda completa di Sistema_PNG §4. Personalità, paure e obiettivo a breve vengono dai sette campi.</Ref>
    </> },
    { render: () => <>
      <TextF path="note" label="Note del Master" area rows={3} ph="es. Si fida di Kelvin, che le deve due notti non pagate" hint="Fiducia, debiti, che cosa sa dei forestieri: le leggi solo tu." />
      <Ref>L'affinità parte dal valore del luogo (−1 in un villaggio) e si aggiorna dopo ogni sessione dall'archivio.</Ref>
    </> },
  ],
  preview: ({ c }) => {
    const s = c.scheda as Scheda | undefined;
    const b = c.combattimento as Combattimento | undefined;
    return (
      <PvWin tag="PNG" head={s ? s.nome : <span className="muted">PNG senza strati validi</span>}>
        {!s ? <Avvisi errori={(c.errori as string[]) ?? []} /> : <>
          <PvRow label="Livello" tip={c.rank ? `Rango di potere: ${c.rank} · ${s.origine?.livello ?? ""}` : undefined}><span className="num">{s.livello}</span></PvRow>
          <PvRow label="Ruolo">{maiuscola(parola(s.ruolo))}{s.mestiere?.nome ? ` · ${s.mestiere.nome}${s.mestiere.grado ? ` ${s.mestiere.grado}` : ""}` : ""}</PvRow>
          <PvRow label="Razza · età">{parola(s.razza)} · {s.eta.apparente} anni{s.eta.vera && s.eta.vera !== s.eta.apparente ? ` (veri ${s.eta.vera})` : ""}</PvRow>
          <PvRow label="Luogo">{s.luogo}</PvRow>
          <PvRow label="Tratti">{s.tratti.join(", ")}</PvRow>
          <PvSec label="I sette campi" />
          {SETTE.map((k) => <PvText key={k} label={SETTE_LABEL[k]} text={(s as unknown as Record<string, unknown>)[k]} />)}
          {"perche_qui" in s && <PvText label="Perché è qui" text={s.perche_qui} />}
          <PvSec label="Voce e agganci" />
          <PvText label="Voce" text={s.voce} />
          <PvText label="Può dare" text={s.puo_dare.join("; ")} />
          <PvText label="Dice di no se" text={s.no_tipici.join("; ")} />
          <PvSec label="Combattimento" />
          {b?.combatte
            ? <><PvRow label="Vita" tip={b.formula_vita}><span className="num">{ni(b.vita)}</span></PvRow>
                <PvRow label="Danno base" tip={b.formula_danno}><span className="num">{ni(b.danno)}</span></PvRow></>
            : <PvRow label="Non combatte" tip={b?.nota}>{s.addestramento}</PvRow>}
          {(c.avvisi as string[])?.length > 0 && <><PvSec label="Avvisi" /><Avvisi avvisi={c.avvisi as string[]} /></>}
        </>}
      </PvWin>
    );
  },
};

/* =====================================================================
   6. INCONTRO
   ===================================================================== */
const propDiff = () => "difficoltà = (Vita totale creature × Danno atteso creature) / (Vita totale gruppo × Danno atteso gruppo). I PNG dell'archivio contano con la loro scheda: con il gruppo se alleati, con le creature se nemici (D512). Danno atteso = danno × probabilità media di colpire l'altra parte: precisione − evasione, entro i limiti minimo e massimo per colpire; dei PG la precisione e l'evasione della scheda, delle creature quelle della scala del loro livello (D502). Danno di un PG = Base arma equipaggiata (o media della rarità tipica per il suo livello) × max(molt. fisico, molt. magico) × attacchi per turno. Soglie: "
  + ["banale", "facile", "equilibrato", "difficile", "mortale"].map((f) => `<${regolaTesto(`difficolta_${f}_max`)} ${f[0].toUpperCase()}${f.slice(1)}`).join(", ") + ", oltre Impossibile.";
const DEC_DIFF = "la difficoltà la decide il Master al momento; la stima calcolata è solo un riferimento.";
const decExp = () => `la rarità moltiplica l'EXP per ${gradoRarita()}, come la forza della creatura. Quando chiudi l'incontro scegli se ogni PG prende l'EXP intera o se va divisa nel gruppo.`;
const DEC_LOOT = "il bottino lo decide il Master; il profilo di drop è un suggerimento generato al momento.";
const propDrop = () => `profilo: un tiro d100 per creatura (max ${regolaTesto("bottino_tiri_max")}). Le soglie dipendono dal tipo di profilo (Avaro, Normale, Generoso, Tesoro), la rarità parte da quella della creatura più rara; monete: Corone = numero di creature × grado di rarità² / ${regolaTesto("bottino_corone_divisore")}, per un fattore da ${regolaTesto("bottino_corone_min")} a ${regolaTesto("bottino_corone_max")}, più 0–${regolaTesto("bottino_scellini_max")} Scellini.`;
const pad = (n: number) => String(n).padStart(2, "0");

function DropBox() {
  const x = useW();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const pf = x.d.drop as DropProfile | null;
  const valid = (x.c.valid ?? 0) > 0;
  async function run(fn: () => Promise<void>) {
    setBusy(true); setErr(null);
    try { await fn(); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <GroupF label={<>Profilo di drop <Decided why={DEC_LOOT} /> <Proposal why={propDrop()} /></>}>
      {pf ? <div className="wz-drop">
        <div className="small"><b>Profilo {pf.kind}</b> · <span className="muted">{pf.text}</span></div>
        <div className="table-wrap"><table className="t wz-drop-t"><thead><tr><th>d100</th><th>Risultato</th></tr></thead><tbody>
          {pf.rows.map((r) => <tr key={r.from}><td className="num">{pad(r.from)}–{r.to === 100 ? "100" : pad(r.to)}</td><td>{r.rarity && <><RarityChip rarity={r.rarity} /> </>}{r.what}</td></tr>)}
        </tbody></table></div>
        <div className="xs muted">Tiri: {pf.rolls} (uno per creatura, max 6) · Monete: {pf.corone} Corone, {pf.scellini} Scellini · {pf.mats.map((m) => `${m.qty}× ${m.name}`).join(", ")}</div>
      </div> : <p className="small muted">Nessun profilo: generane uno, oppure scrivi direttamente il bottino.</p>}
      <div className="row">
        <button type="button" className="btn" disabled={!valid || busy}
          onClick={() => run(async () => { const p = await forgeApi.dropProfile(x.d.creatures); x.set("drop", p); })}>
          {pf ? "Rigenera profilo" : "Genera profilo di drop"}</button>
        <button type="button" className="btn ghost" disabled={!pf || busy} title="Scrive il risultato nel bottino deciso dal Master, che puoi poi correggere"
          onClick={() => run(async () => { const r = await forgeApi.dropRoll(pf!); x.set("lootNote", r.text); })}>Tira il bottino</button>
      </div>
      {err && <span className="hint bad" role="alert">{err}</span>}
      <span className="hint">Rarità di riferimento: {x.c.top_rarity ?? "Comune"} (creatura più rara) · arma {x.c.top_rarity ?? "Comune"}: Base danno {x.c.weapon_base_range ?? "—"}.</span>
    </GroupF>
  );
}

/** Il nome di una creatura dell'incontro (D68): si scrive o si sceglie fra le specie del Bestiario. Scelta una specie,
    il suo livello di base e la sua rarità arrivano già scritti nella riga; il Master li cambia e valgono per
    quell'esemplare. Scelta la specie, un altro nome è il nome proprio di quella creatura, che resta della sua specie
    («Stacca» la toglie). Un nome che non è nel Bestiario resta un nome: la specie nasce quando la creatura entra in uno scontro. */
function CreaturaF({ i }: { i: number }) {
  const x = useW();
  const riga = x.d.creatures[i] as RigaCreatura;
  const specie = x.meta.bestiario.find((s) => s.id === riga.creatura_id);
  const id = `wz-${x.id}-creatures-${i}-name`;
  return (
    <div className="field wz-grow">
      <label className="label" htmlFor={id}>Creatura</label>
      <input className="input" id={id} type="text" autoComplete="off" placeholder="es. Lupo grigio" list={`wz-${x.id}-specie`} value={String(riga.name ?? "")}
        onChange={(e) => x.upd((d) => { d.creatures[i] = conNome(d.creatures[i] as RigaCreatura, e.target.value, x.meta.bestiario); })} />
      {specie && <span className="hint" title="Livello e rarità che cambi qui valgono per queste creature: la specie nel Bestiario resta com'è.">
        {specieDiProprio(riga, x.meta.bestiario) ? `Specie del Bestiario: ${specie.nome}` : "Dal Bestiario"}{propostaTesto(specie) ? ` · ${propostaTesto(specie)}` : " (senza livello né rarità)"}
        {specieDiProprio(riga, x.meta.bestiario) && <> · <button type="button" className="btn ghost tv-mini" title="Il nome che hai scritto è di un'altra creatura, non di questa specie"
          onClick={() => x.upd((d) => { d.creatures[i].creatura_id = null; })}>Stacca</button></>}</span>}
      {/* D546: abilità e status del mostro sono quelli che la specie concede: qui si vedono, nel Bestiario si scrivono */}
      {specie ? (
        <span className="hint" title="Abilità e status che la specie concede a ogni suo esemplare, anche nemico. Si cambiano nel Bestiario e valgono per tutti i suoi esemplari.">
          {concedeTesto(specie) || "Solo Attacca e Passa: la specie non concede abilità né status"} · <Link to={`/master/catalogo/bestiario?voce=${specie.id}`} target="_blank" rel="noopener">abilità nel Bestiario</Link>
        </span>
      ) : String(riga.name ?? "").trim() !== "" && (
        <span className="hint">Specie nuova: nasce quando la creatura entra in uno scontro, con solo Attacca e Passa. Le sue abilità si danno poi nel Bestiario.</span>
      )}
    </div>
  );
}

/** D502: le scelte rapide dei PG dell'incontro. «Tutto il gruppo» = i PG del gruppo (o quelli al tavolo, D406);
    «Nessuno» toglie tutti. Si sceglie sempre: nessun PG è scelto da solo. */
function PartyQuick() {
  const x = useW();
  const gruppo = x.meta.characters.filter((c) => (x.meta.gruppo ?? []).includes(c.id)).map((c) => c.id);
  const scelti = (x.d.party ?? []) as number[];
  return <span className="row wz-quick">
    <button type="button" className="btn ghost" disabled={!gruppo.length}
      title={gruppo.length ? "Sceglie i PG del gruppo (o quelli al tavolo, se la sessione lo dice)" : "Nessun gruppo ha PG: scegli i PG uno per uno"}
      onClick={() => x.set("party", gruppo)}>Tutto il gruppo</button>
    <button type="button" className="btn ghost" disabled={!scelti.length} onClick={() => x.set("party", [])}>Nessuno</button>
  </span>;
}

/** D512: i PNG dell'archivio che entrano nell'incontro (D508), cercati per nome e altri nomi; ognuno ha la sua parte.
    Combattono con la loro scheda: la stima della difficoltà li conta con il gruppo (alleati) o con le creature (nemici). */
function PngIncontroF() {
  const x = useW();
  const archivio = x.meta.png ?? [];
  const scelti = (x.d.png ?? []) as PngScontro[];
  const conti = new Map(((x.c.png ?? []) as Draft[]).map((p) => [p.id as number, p]));
  if (!archivio.length && !scelti.length) return null;
  return (
    <GroupF label={<span title="Combatte con la sua scheda: Vita, risorse e status restano dopo lo scontro (D508)">PNG dell'archivio</span>}>
      {scelti.map((p) => {
        const k = conti.get(p.id);
        const nome = nomePng(archivio, p.id);
        return <div key={p.id} className="row">
          <span style={{ flex: 1 }} title={k?.hp != null ? `Lv ${k.level} · Vita ${ni(k.hp)} · danno ${ni(k.dmg)} (${k.weapon})` : undefined}>{nome}</span>
          {k?.hp != null && <span className="chip muted" title={`Lv ${k.level} · precisione ${nf(k.precisione)}, evasione ${nf(k.evasione)}`}>Vita {ni(k.hp)}</span>}
          <select className="input sm-sel" aria-label={`Parte di ${nome}`} value={p.lato}
            onChange={(e) => x.set("png", latoPng(scelti, p.id, e.target.value as PngScontro["lato"]))}>
            <option value="nemici">nemici</option>
            <option value="alleati">alleati</option>
          </select>
          <button type="button" className="btn icon ghost" aria-label={`Togli ${nome}`} onClick={() => x.set("png", togliPng(scelti, p.id))}>✕</button>
        </div>;
      })}
      {scelti.length < PNG_MAX && opzioniPng(archivio, scelti).length > 0 && (
        <SceltaRicerca opzioni={opzioniPng(archivio, scelti)} value="" label="Aggiungi un PNG dell'archivio" placeholder="Cerca un PNG per nome o altro nome…"
          onChange={(v) => x.set("png", aggiungiPng(scelti, v))} />
      )}
    </GroupF>
  );
}

/** D553: il bottino dell'incontro, oggetti del catalogo con la quantità. Alla vittoria la chiusura dello scontro li
    propone, e il Master li dà ai PG. Il testo libero «Bottino deciso dal Master» resta accanto. */
function BottinoIncontroF() {
  const x = useW();
  const oggetti = x.meta.concedibili?.oggetti ?? [];
  const righe = (x.d.bottino ?? []) as RigaBottinoIncontro[];
  const opzioni = opzioniBottino(oggetti, righe);
  return (
    <GroupF label={<span title="Alla vittoria arrivano nella chiusura dello scontro, e li dai ai PG">Oggetti del bottino</span>}>
      {righe.map((r) => {
        const nome = nomeOggetto(oggetti, r.oggetto_id);
        return <div key={r.oggetto_id} className="row">
          <span style={{ flex: 1 }}>{nome}</span>
          <input className="input sm-sel" style={{ width: 80 }} type="number" min={1} max={9999} aria-label={`Quantità di ${nome}`} value={r.quantita}
            onChange={(e) => x.set("bottino", quantitaBottino(righe, r.oggetto_id, Math.max(1, Math.floor(Number(e.target.value) || 1))))} />
          <button type="button" className="btn icon ghost" aria-label={`Togli ${nome}`} onClick={() => x.set("bottino", togliBottino(righe, r.oggetto_id))}>✕</button>
        </div>;
      })}
      {opzioni.length > 0 ? (
        <SceltaRicerca opzioni={opzioni} value="" label="Aggiungi un oggetto del catalogo" placeholder="Cerca un oggetto per nome…"
          onChange={(v) => x.set("bottino", aggiungiBottino(righe, v))} />
      ) : !righe.length && <span className="hint">Il catalogo non ha oggetti: creali nella Forgia (Oggetto) o nel catalogo.</span>}
    </GroupF>
  );
}

const incontro: WizardDef = {
  id: "incontro", kind: "encounters", group: "Mondo", title: "Incontro",
  desc: "Scontro con creature dalle formule del Combat: difficoltà stimata, EXP per rarità, profilo di drop.",
  heading: "Nuovo incontro",
  intro: () => `Le creature seguono il Combat: Danno base = (${regolaTesto("creatura_danno_base")} + livello×${regolaTesto("creatura_danno_per_livello")}) × rarità; Vita = (${regolaTesto("creatura_vita_base")} + livello×${regolaTesto("creatura_vita_per_livello")}) × rarità × taglia. La rarità vale ${gradoRarita()}, anche per l'EXP.`,
  // D502: un incontro nuovo parte senza PG scelti (mai tutti i PG del DB): «Tutto il gruppo» li sceglie in un clic.
  // Il livello di partenza è la media del gruppo, se c'è, altrimenti 1.
  fresh: (meta) => {
    const gruppo = meta.characters.filter((c) => (meta.gruppo ?? []).includes(c.id));
    const level = gruppo.length ? Math.round(gruppo.reduce((s, c) => s + c.level, 0) / gruppo.length) : 1;
    return { name: "", place: "", ambiente_id: primaVoce(meta.elenchi.ambiente), conditions: "", party: [], level,
      creatures: [{ name: "", level, rarity: "comune", size: "Normale", count: 1 }], png: [], hooks: "", lootNote: "", bottino: [], masterDiff: "", drop: null };
  },
  // D502: «Apri / Modifica» della libreria: la voce salvata torna bozza (ciò che il server ha calcolato si ricalcola)
  fromEntry: (e) => {
    const v = e.data as Draft;
    const diff = (v.difficulty ?? {}) as { label?: string; byMaster?: boolean };
    const loot = (v.loot ?? {}) as { profile?: DropProfile | null; note?: string };
    return { name: v.name ?? e.name, place: v.place ?? "", ambiente_id: v.ambiente_id ?? "", env: v.env ?? "", conditions: v.conditions ?? "",
      party: Array.isArray(v.party) ? v.party : [], level: v.level ?? 1,
      creatures: ((v.creatures ?? []) as Draft[]).map((c) => ({ name: c.name, level: c.level, count: c.count, rarity: c.rarity, size: c.size,
        ...(c.creatura_id != null ? { creatura_id: c.creatura_id } : {}) })), png: pngDaVoce(v.png),
      hooks: v.hooks ?? "", lootNote: loot.note ?? "", bottino: bottinoDaVoce(v.loot), masterDiff: diff.byMaster ? diff.label ?? "" : "", drop: loot.profile ?? null };
  },
  steps: [
    { render: (x) => <>
      <TextF path="name" label="Nome dell'incontro" req max={60} ph="es. Imboscata al guado" />
      <div className="wz-grid2">
        <TextF path="place" label="Luogo" req ph="es. Guado del Salice, a nord di Alba Chiara" />
        <SelF path="ambiente_id" label="Ambiente" opts={opzioniElenco(x.meta.elenchi.ambiente, x.d.ambiente_id)} />
      </div>
      <TextF path="conditions" label="Condizioni ambientali" area rows={2} ph="es. Nebbia fitta: −20% precisione a distanza; acqua alle ginocchia" />
    </> },
    { render: (x) => <>
      <Picks path="party" label="PG che partecipano" multi req after={<PartyQuick />} opts={x.meta.characters.map((c) => ({ v: c.id, l: c.name, sub: `Lv ${c.level} · ${c.classe}` }))} />
      <div className="wz-grid2">
        <NumF path="level" label="Livello del gruppo" req min={1} max={999} />
        <GroupF label="Media">
          <div className="row"><span className="small">Media dei PG scelti: <b className="num">{x.c.avg_level ?? "—"}</b></span>
            <button type="button" className="btn ghost" disabled={!x.c.avg_level} onClick={() => x.set("level", x.c.avg_level)}>Usa la media</button></div>
        </GroupF>
      </div>
      <Ref>Il livello del gruppo serve per l'EXP indicativa e come livello iniziale delle creature; difficoltà ed EXP alla chiusura usano i PG scelti, uno per uno.</Ref>
    </> },
    { render: (x) => <>
      <datalist id={`wz-${x.id}-specie`}>{x.meta.bestiario.map((s) => <option key={s.id} value={s.nome}>{propostaTesto(s)}</option>)}</datalist>
      <Lines what="la creatura" items={x.d.creatures as Draft[]} minItems={(x.d.png ?? []).length ? 0 : 1} onRemove={(i) => x.upd((d) => { d.creatures.splice(i, 1); d.drop = null; })} render={(_, i) => {
        const k = (x.c.creatures ?? [])[i];
        return <>
          <CreaturaF i={i} />
          <NumF path={`creatures.${i}.level`} label="Livello" cls="wz-narrow" min={0} max={9999} />
          <NumF path={`creatures.${i}.count`} label="Numero" cls="wz-narrow" min={1} max={99} />
          <SelF path={`creatures.${i}.rarity`} label="Rarità" opts={[
            ...(x.meta.rarities.some((r) => r.chiave === x.d.creatures[i].rarity) ? [] : [{ v: String(x.d.creatures[i].rarity ?? ""), l: String(x.d.creatures[i].rarity ?? "") }]),
            ...x.meta.rarities.map((r) => ({ v: r.chiave, l: r.name }))]} />
          <SelF path={`creatures.${i}.size`} label="Taglia" opts={x.meta.sizes.map((s) => ({ v: s.v, l: `${s.v} ×${nf(s.m)}` }))} />
          {k && <div className="wz-calc">
            <span className="chip muted" title={`(${regolaTesto("creatura_vita_base")} + livello×${regolaTesto("creatura_vita_per_livello")}) × rarità × taglia = ${k.hp_formula}`}>Vita {ni(k.hp)}</span>
            <span className="chip muted" title={`(${regolaTesto("creatura_danno_base")} + livello×${regolaTesto("creatura_danno_per_livello")}) × rarità = ${k.dmg_formula}`}>Danno {ni(k.dmg)}</span>
          </div>}
        </>;
      }} />
      <div className="row"><button type="button" className="btn" disabled={x.d.creatures.length >= 12}
        onClick={() => x.upd((d) => { d.creatures.push({ name: "", level: Number(d.level) || 1, rarity: "comune", size: "Normale", count: 1 }); })}>＋ Aggiungi creatura</button></div>
      <PngIncontroF />
      {x.meta.bestiario.length > 0 && <Ref>Scrivendo il nome puoi scegliere una specie del Bestiario: livello di base e rarità arrivano già scritti, li puoi cambiare e valgono per queste creature.</Ref>}
      <Ref>Goblin, lupi e bestie ordinarie sono Comuni; i draghi Leggendari. La taglia cambia solo la Vita: {x.meta.sizes.map((t) => `${t.v} ×${String(t.m).replace(".", ",")}`).join(", ")}.</Ref>
    </> },
    { render: (x) => <>
      <DropBox />
      <SelF path="masterDiff" label="Difficoltà decisa dal Master" opts={[{ v: "", l: "Usa la stima" }, ...x.meta.difficulty.map((d) => d.label)]}
        hint="Facoltativa: la stima calcolata nell'anteprima è solo un riferimento." />
      <BottinoIncontroF />
      <TextF path="lootNote" label="Bottino deciso dal Master" area rows={4} ph="es. Zanna di lupo (Comune), 12 Scellini"
        hint="Testo libero, accanto agli oggetti: il programma non lo trasforma in oggetti." />
      <TextF path="hooks" label="Ganci narrativi" area rows={3} ph="es. Uno dei lupi porta un collare con lo stemma di Orsino" />
      <Ref>Bersagli inermi o inattivi danno metà EXP (Progressione, Sezione 2).</Ref>
    </> },
  ],
  preview: ({ d, c, meta }) => {
    const cs = ((d.creatures ?? []) as Draft[]).map((cr, i) => ({ cr, k: (c.creatures ?? [])[i] })).filter(({ cr, k }) => k && filled(cr.name));
    const diff = c.difficulty as Draft | null;
    const exp = c.exp as { pct: number; parts: string[] } | undefined;
    const byPc = (c.exp_by_pc ?? []) as Draft[];
    const powers = (c.powers ?? []) as Draft[];
    const pngs = (c.png ?? []) as Draft[];
    const pf = d.drop as DropProfile | null;
    const rarNome = (v: string) => meta.rarities.find((r) => r.chiave === chiaveRarita(v, meta.rarities.map((r2) => ({ chiave: r2.chiave, nome: r2.name }))))?.name ?? v;
    return (
      <PvWin tag="INCONTRO" head={<NameOr s={d.name} ph="Incontro senza nome" />}>
        <PvRow label="Luogo">{filled(d.place) ? <>{d.place.trim()} <span className="muted">· {nomeVoce(meta.elenchi.ambiente, d.ambiente_id) || d.env}</span></> : DASH}</PvRow>
        <PvRow label="Gruppo" tip={((c.party ?? []) as Draft[]).map((p) => `${p.name} · Lv ${p.level}`)}>{(c.party ?? []).length} PG · lv <span className="num">{d.level}</span>
          {pngs.some((p) => p.lato === "alleati" && !p.manca) && <span className="xs muted"> + {pngs.filter((p) => p.lato === "alleati" && !p.manca).length} PNG</span>}</PvRow>
        <PvSec label="Creature" />
        {cs.length ? cs.map(({ cr, k }, i) => (
          <PvRow key={i} label={`${cr.count}× ${String(cr.name).trim()}`} tip={[`Lv ${cr.level} · ${rarNome(String(cr.rarity ?? ""))} · ${cr.size}`, `Vita = ${k.hp_formula} = ${ni(k.hp)}`, `Danno base = ${k.dmg_formula} = ${ni(k.dmg)}`]}>
            <span className="num">{ni(k.hp)}</span> <span className="xs muted">Vita</span> · <span className="num">{ni(k.dmg)}</span> <span className="xs muted">danno</span>
          </PvRow>)) : <PvRow label="Creature">{DASH}</PvRow>}
        {pngs.length > 0 && <>
          <PvSec label="PNG dell'archivio" />
          {pngs.map((p) => <PvRow key={p.id} label={p.manca ? `PNG ${p.id}` : String(p.name)}
            tip={p.manca ? "Non è più nell'archivio: toglilo." : [`Lv ${p.level} · con la sua scheda`, `Vita ${ni(p.hp)}`,
              `Danno ${ni(p.dmg)} (${p.weapon}: ${ni(p.base)} × ${nf(p.molt)} × ${nf(p.att)})`, `Precisione ${nf(p.precisione)} · evasione ${nf(p.evasione)}`,
              p.lato === "alleati" ? "Nella stima conta con il gruppo." : "Nella stima conta con le creature."]}>
            {p.manca ? <span className="chip bad">non c'è più</span> : <>{p.lato} · <span className="num">{ni(p.hp)}</span> <span className="xs muted">Vita</span></>}
          </PvRow>)}
        </>}
        <PvSec label="Valutazione" extra={<Decided why={DEC_DIFF} />} />
        {d.masterDiff && <PvRow label="Difficoltà"><span className={`chip ${c.master_tone ?? "muted"}`}>{d.masterDiff}</span> <span className="xs muted">decisa dal Master</span></PvRow>}
        <PvRow label={d.masterDiff ? "Stima" : "Difficoltà (stima)"} tip={diff ? [
          `Creature: Vita ${ni(diff.c_hp)} × Danno ${ni(diff.c_dmg)}`, `Gruppo: Vita ${ni(diff.p_hp)} × Danno ${ni(diff.p_dmg)}`, `Rapporto: ${diff.ratio == null ? "∞" : nf(diff.ratio)}`,
          ...powers.map((p) => `${p.name}: Vita ${ni(p.hp)}, danno ${ni(p.dmg)} (${p.weapon}: ${ni(p.base)} × ${nf(p.molt)} × ${nf(p.att)})`),
          ...pngs.filter((p) => !p.manca).map((p) => `${p.name} (PNG, ${p.lato}): Vita ${ni(p.hp)}, danno ${ni(p.dmg)}`)] : undefined}>
          {diff ? <><span className={`chip ${diff.tone}`}>{diff.label}</span> <Proposal why={propDiff()} /></> : DASH}
        </PvRow>
        <PvRow label="EXP intera per PG" tip={exp && cs.length ? [`PG di livello ${d.level}: ${nf(exp.pct)}%`, ...exp.parts, "",
          ...byPc.map((p) => `${p.name} (Lv ${p.level}): ${nf(p.pct)}%`), "",
          testoExp(),
          "Intera o divisa: si sceglie alla chiusura dell'incontro, nella Libreria della Forgia."] : undefined}>
          {exp && cs.length ? <><span className="num">{nf(exp.pct)}%</span> <Decided why={decExp()} /></> : DASH}
        </PvRow>
        <PvRow label="Profilo di drop" tip={pf ? pf.rows.map((r) => `${pad(r.from)}–${r.to === 100 ? "100" : pad(r.to)}: ${r.what}`) : "Il bottino lo decide il Master; il profilo è facoltativo."}>
          {pf ? <>{pf.kind} · <RarityChip rarity={pf.top} /></> : DASH}</PvRow>
        <PvSec label="Scena" />
        <PvText label="Condizioni" text={d.conditions} />
        <PvText label="Ganci" text={d.hooks} />
        {((d.bottino ?? []) as RigaBottinoIncontro[]).length > 0 && <PvText label="Oggetti del bottino"
          text={((d.bottino ?? []) as RigaBottinoIncontro[]).map((r) => `${nomeOggetto(meta.concedibili?.oggetti ?? [], r.oggetto_id)}${r.quantita > 1 ? ` × ${r.quantita}` : ""}`).join(", ")} />}
        {filled(d.lootNote) && <PvText label="Bottino deciso" text={d.lootNote} />}
      </PvWin>
    );
  },
};

export const WORLD_WIZARDS = [png, incontro];
