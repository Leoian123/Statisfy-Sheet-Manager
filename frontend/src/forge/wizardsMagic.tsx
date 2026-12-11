/* Forgia · gruppo "Magia": Incantesimo e Miracolo (porting di mockup/screens/wizards-magia.js).
   Che cosa fa l'abilità lo dice la meccanica (passo obbligatorio subito dopo il concetto: danno, cura, status… con le
   loro formule). Gli altri passi danno ciò che la meccanica non copre: sfere, livello ed efficacia, costo Mana,
   ricarica, backlash (incantesimo); potenza `a + b × Fede`, costo, voti (miracolo: nessun requisito, D16). Tutti i numeri li calcola il server: decisioni 6–22
   di docs/PROPOSTE.md; costo e ricarica entrano nella meccanica salvata. */
import type { Draft } from "../api/forge";
import { MechStep, PvMech } from "./MechStep";
import { CheckF, DASH, Decided, NameOr, NumF, Picks, PvRow, PvWin, Ref, SelF, TextF, ni, nf, readNum, useW, type WCtx, type WizardDef } from "./engine";
import { regola, regolaTesto } from "../lib/vocabolari";

// Come si presentano i due alberi di domini di oggi; gli dei e i loro domini vengono dal catalogo (meta.gods). Gli dei
// si raggruppano per il dominio da cui il loro deriva per primo (D152: Solaria, con «Sole», sta fra i Signori della
// Luce): un albero nuovo compare comunque, con un titolo generico.
const DOMINI: Record<string, { signori: string; opposto: string }> = {
  Luce: { signori: "Signori della Luce", opposto: "Ombra" },
  Ombra: { signori: "Signori dell'Ombra", opposto: "Luce" },
};

/** D528: i numeri citati sono le regole della campagna, dal server. */
const testi = () => ({
  costo: `Costo Mana = ${regolaTesto("magia_costo_coefficiente")} × L × (L+1), con L = livello di lancio (livello 1 = ${ni(2 * regola("magia_costo_coefficiente"))}; livello 10 = ${ni(110 * regola("magia_costo_coefficiente"))}). Il Mana si paga sul grado (D395): al livello più basso fra il richiesto e il grado minore del paradigma nelle sfere dell'incantesimo, minimo 1; il costo scritto vale al livello richiesto e scala in proporzione.`,
  // le sfere pure vengono dal catalogo (meta.spheres), non da un elenco scritto qui
  gravita: "Backlash (D391): i punti sono la somma dei fattori (lo scarto peggiore fra livello richiesto e grado, la sfera pura, la coppia peggiore, il rischio della meccanica diviso la percentuale per punto, gli status e le passive con una riga sul rischio: un modificatore vale su tutto, «tetto 0» lo azzera, la protezione toglie un punto per intensità). Probabilità = punti × la percentuale per punto; gravità = la base × il moltiplicatore + i punti. Pesi, percentuale, moltiplicatore, base e fasce sono regole della campagna. Al lancio si tira un d100 prima degli effetti: se avviene, chi lancia prende lo status della fascia e la fascia decide l'esito (D395, dati dello status): minore va a segno, moderato va ridotto, maggiore e oltre fallisce; danno a chi lancia = gravità × il moltiplicatore della fascia, il catastrofico manda a terra.",
  severa: "Se due sfere si giudicano diversamente nella matrice vale il giudizio più severo.",
  traverso: `Uso traverso: +${regolaTesto("magia_via_traversa")} al livello di lancio per ogni sfera usata fuori dal suo campo naturale.`,
  gradoConsigliato: "Il livello di lancio è il livello richiesto: si lancia sempre con il grado pieno del paradigma. Se il grado in una sfera è sotto, lo scarto entra nel backlash (overcast); qui si stima con il grado che il PG ha oggi, al lancio vale quello del nodo scelto, e il Master può toglierlo dopo.",
  efficacia: `Efficacia = livello base + linea di potere + sintonia. La metamagia aumenta costo e rischio, non la potenza. Le formule «Incantesimo» della meccanica la usano: ${regolaTesto("incantesimo_danno_min")}–${regolaTesto("incantesimo_danno_max")} × efficacia × molt. magico.`,
  miracoli: `I miracoli sono skill come gli incantesimi: entrano tra le skill attive del PG (Grado I · ${regolaTesto("miracolo_progresso_iniziale")}%) e salgono di Grado. Livelli 1–${regola("magia_livello_massimo")}.`,
  costoMiracolo: `Costo suggerito = ${regolaTesto("miracolo_costo_coefficiente")} × L × (L+1) Mana (livello 1 = ${ni(2 * regola("miracolo_costo_coefficiente"))}). Un miracolo può anche non avere costo: metti 0.`,
  potenza: "Potenza = (1 + c × (grado − 1)) × (a + b × Fede). c è quanto il grado del miracolo la moltiplica: con 1 il grado X vale ×10, con 0 il grado non conta. a è ciò che il miracolo fa senza Fede, b quanto aggiunge ogni punto di Fede: si decidono qui, senza valori predefiniti. Ogni effetto della meccanica ne usa una percentuale. Nessun requisito di Fede, di classe o di favore; il favore del dio non entra nel calcolo.",
  profilo: "Profilo di ogni dio: nature affini, tono, voti e tabù.",
  abuso: "Conseguenze dell'abuso: −1 o −2 favore, oppure Maledizione divina.",
});
/** D461 (scelta 5304 rivista): i testi che citano un numero di regola lo leggono dalle regole della campagna
 *  (`magia_regole` della Forgia), così cambiano quando il Master le cambia. Senza (un backend di prima): i semi. */
const fmtR = (n: number) => String(n).replace(".", ",");
function R(m: WCtx["meta"]) {
  const r = m.magia_regole ?? { lancio_divisore: 3, combinazione_tempo: 1.5, ricarica_divisore: 2, ricarica_minima: 1, zona_sintonia: 2 };
  const pct = Math.round((r.combinazione_tempo - 1) * 100);
  return {
    tempo: `Tempo di lancio ⌈L/${fmtR(r.lancio_divisore)}⌉ turni; combinazione ${pct >= 0 ? "+" : "−"}${Math.abs(pct)}%.`,
    ricarica: `Ricarica ⌈L/${fmtR(r.ricarica_divisore)}⌉ turni (minimo ${fmtR(r.ricarica_minima)}).`,
    ricaricaDiv: fmtR(r.ricarica_divisore),
    metaSfera: `Metamagie di sfera: +${m.sphere_meta_lv} livelli ciascuna.`,
    sintonia: `Con più sfere la sintonia della zona si somma sfera per sfera, limite ±${fmtR(r.zona_sintonia)}.`,
  };
}
const roman = (x: WCtx, n: number) => (n > 0 ? x.meta.roman[Math.min(10, n)] : "—");
const toneCls = (t: string) => ({ good: "wz-ok", warn: "wz-warn", bad: "wz-bad" } as Record<string, string>)[t] ?? "";

/** Numero con valore suggerito dal server: vuoto (null) = usa il suggerito; "Ripristina" torna al suggerito. */
function SuggNum({ path, label, sugg, unit, why, hint, min = 0 }: { path: string; label: string; sugg: number | undefined; unit?: string; why: string; hint?: string; min?: number }) {
  const x = useW();
  const own = x.d[path];
  const v = own ?? sugg ?? "";
  const id = `wz-${x.id}-${path}`;
  return (
    <div className="field">
      <label className="label" htmlFor={id}>{label} <Decided why={why} /></label>
      <div className="wz-num">
        <input className="input" id={id} type="number" inputMode="numeric" min={min} step={1} value={String(v)}
          onChange={(e) => x.set(path, readNum(e.target.value))} />
        {unit && <span className="small muted">{unit}</span>}
        {own != null && <button type="button" className="btn ghost" onClick={() => x.set(path, null)}>Ripristina {sugg != null ? ni(sugg) : ""}</button>}
      </div>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

function LevelStepper({ label, why }: { label: string; why?: string }) {
  const x = useW();
  const lv = Number(x.d.level) || 1;
  const id = `wz-${x.id}-level`;
  return (
    <div className="field">
      <label className="label" htmlFor={id}>{label} {why && <Decided why={why} />}</label>
      <div className="wz-num">
        <button type="button" className="btn icon" aria-label="Livello −1" disabled={lv <= 1} onClick={() => x.set("level", Math.max(1, lv - 1))}>−</button>
        <input className="input" id={id} type="number" inputMode="numeric" min={1} max={x.meta.spell_max_level} step={1} value={String(x.d.level ?? "")} onChange={(e) => x.set("level", readNum(e.target.value))} />
        <button type="button" className="btn icon" aria-label="Livello +1" disabled={lv >= x.meta.spell_max_level} onClick={() => x.set("level", Math.min(x.meta.spell_max_level, lv + 1))}>+</button>
      </div>
    </div>
  );
}

/** PG che impara l'abilità. Nella revisione di una richiesta è quello della richiesta: non si cambia. */
const charSel = (x: WCtx) => {
  if (x.mode === "approve") {
    const c = x.meta.characters.find((ch) => String(ch.id) === String(x.d.charId));
    return <p className="small"><span className="muted">PG della richiesta:</span> <b>{c ? `${c.name} · ${c.classe || "—"} · Lv ${c.level}` : "—"}</b></p>;
  }
  return <SelF path="charId" label={x.mode === "player" ? "Personaggio che lo impara" : "PG"} opts={x.meta.characters.map((c) => ({ v: String(c.id), l: `${c.name} · ${c.classe || "—"} · Lv ${c.level}` }))} />;
};

/** Ultimo passo nella richiesta del giocatore: decide il Master. */
const PlayerNote = ({ what, ch }: { what: string; ch: string }) => (
  <Ref>Con «Invia al Master» la richiesta parte così com'è: se il Master la approva, {what} entra tra le skill attive di {ch} (Grado I · 1%). Requisiti non soddisfatti, costo e ricarica li valuta lui: può ritoccarli o chiederti modifiche.</Ref>
);

/* =====================================================================
   7. INCANTESIMO
   ===================================================================== */
function toggleSphere(x: WCtx, k: string) {
  x.upd((d) => {
    const at = (d.spheres as Draft[]).findIndex((s) => s.s === k);
    if (at >= 0) { d.spheres.splice(at, 1); d.meta = (d.meta as string[]).filter((m) => m !== `sph:${k}`); }
    else d.spheres.push({ s: k, role: d.spheres.length ? "" : "forma", trav: false });
  });
}

const incantesimo: WizardDef = {
  id: "incantesimo", kind: "spells", group: "Magia", title: "Incantesimo",
  desc: "Il mago compone le sfere: livello, metamagia, costo Mana, backlash e grimorio.",
  heading: "Nuovo incantesimo",
  intro: "Il giocatore descrive l'effetto, il Master lo traduce in meccanica e ne valuta sfere, livello, costo e rischi (Magia_Creazione_Incantesimi.txt, Magic.txt).",
  fresh: (meta) => ({ name: "", effect: "", origin: "grimorio", spheres: [], combo: false, level: 1, meta: [],
    env: { zone: "", ley: 0 }, risk: { fonti: [] },
    cost: null, cd: null, mech: null, charId: meta.characters[0] ? String(meta.characters[0].id) : "", assign: true, force: false }),
  saveLabel: (x) => (x.d.assign && x.c.can_skill && x.c.char ? `Salva e aggiungi a ${x.c.char.name}` : "Salva nella libreria"),
  playerHeading: "Richiedi un incantesimo",
  playerIntro: "Componi l'incantesimo con il sistema delle sfere: effetto, meccanica, sfere, livello, costo e rischi. I numeri li calcola il System; il Master lo rivede e lo approva o lo respinge.",
  steps: [
    { render: (x) => <>
      <TextF path="name" label="Nome dell'incantesimo" req max={40} ph="Es. Palla di Fuoco"
        hint={x.c.name_taken ? <span className="wz-warn">Esiste già un incantesimo con questo nome nella libreria.</span> : "Da 2 a 40 caratteri."} />
      <TextF path="effect" label="Effetto dichiarato dal giocatore" req area rows={4} max={600} ph="Es. Una sfera di fuoco che esplode al contatto e incendia l'area."
        hint="È il giocatore a descrivere l'effetto; al passo successivo diventa una meccanica, poi il narratore ne valuta sfere, costo e rischi." />
      <Picks path="origin" label="Origine" cls="wz-cards" opts={x.meta.spell_origins.map((o) => ({ v: o.key, l: <b>{o.name}</b>, sub: o.text }))} />
    </> },
    { render: () => <MechStep kind={() => "incantesimo"} required /> },
    { render: (x) => {
      const sel = x.d.spheres as Draft[];
      const reqs = (x.c.reqs ?? []) as Draft[];
      const pairs = (x.c.pairs ?? []) as Draft[];
      return <>
        <p className="small muted">Scegli una o più sfere, quante ne vuoi: la prima è la principale. Più sfere danno più controllo, non per forza più potenza.</p>
        <div className="wz-spheres" role="group" aria-label="Sfere arcane">
          {x.meta.spheres.map((s) => {
            const on = sel.some((y) => y.s === s.key);
            return <button key={s.key} type="button" className="wz-sph" aria-pressed={on} title={s.field} onClick={() => toggleSphere(x, s.key)}>
              <b>{s.key}</b><span className="xs muted">{s.it}{s.pure ? " · pura" : ""}</span></button>;
          })}
        </div>
        {sel.length > 0 && <ol className="wz-sel">{sel.map((y, i) => {
          const sp = x.meta.spheres.find((s) => s.key === y.s);
          const r = reqs[i];
          return <li key={y.s} className="wz-selrow">
            <div className="wz-selh"><b>{i + 1}. {y.s}</b>{i === 0 && <span className="chip gold">principale</span>}
              {r && <span className="chip muted"
                title={`Solo informazione. ${x.c.char?.name ?? "Il PG"} ${r.studiata ? `ha Grado ${roman(x, r.has)} in ${r.s} (complessivo ${r.complessivo})` : `non ha ancora studiato ${r.s}`}; il livello di lancio è ${r.rec}. L'incantesimo si può avere e lanciare comunque: sotto il livello di lancio conta come overcast, calcolato al lancio sul nodo scelto.`}>
                PG {r.studiata ? roman(x, r.has) : "—"} · lancio {r.rec}</span>}
              <span className="wz-tools">
                <button type="button" className="btn icon" aria-label={`Sposta ${y.s} in su`} disabled={i === 0}
                  onClick={() => x.upd((d) => { [d.spheres[i - 1], d.spheres[i]] = [d.spheres[i], d.spheres[i - 1]]; })}>↑</button>
                <button type="button" className="btn icon" aria-label={`Togli ${y.s}`} onClick={() => toggleSphere(x, y.s)}>×</button>
              </span></div>
            <div className="wz-grid2">
              <TextF path={`spheres.${i}.role`} label={`Ruolo di ${y.s}`} list="wz-roles" max={40} ph="forma, innesco…" />
              <CheckF path={`spheres.${i}.trav`} label={`Uso traverso (+${regolaTesto("magia_via_traversa")} lv)`} after={<Decided why={testi().traverso} />} hint={`Effetto fuori dal campo naturale: ${sp?.field.toLowerCase()}.`} />
            </div>
          </li>;
        })}</ol>}
        <datalist id="wz-roles">{x.meta.spell_roles.map((r) => <option key={r} value={r} />)}</datalist>
        <div className="wz-box"><span className="label">Compatibilità (Magic.txt, Compatibility matrix)</span>
          {sel.length < 2
            ? <span className="small muted">{sel.length ? "Una sola sfera: nessuna coppia da valutare." : "Nessuna sfera scelta."} {sel.length && x.meta.compat_notes[sel[0].s] ? `${sel[0].s}: ${x.meta.compat_notes[sel[0].s]}.` : ""}</span>
            : <>
              <div className="wz-pairs">{pairs.map((p) => <span key={p.a + p.b} className={`chip ${p.tone}`} tabIndex={0} title={p.views.join(" · ") + (p.disagree ? " → vale la più severa" : "")}>{p.a} + {p.b}: {p.name}</span>)}
                {pairs.some((p) => p.disagree) && <Decided why={testi().severa} />}</div>
              {pairs.some((p) => p.level === "D") && <div className="sysmsg bad" role="alert"><span className="tag">[AVVISO]</span>
                <span>Coppia pericolosa: {pairs.filter((p) => p.level === "D").map((p) => `${p.a} + ${p.b}`).join(", ")}. Il narratore può chiedere una prova di controllo; il backlash sale.</span></div>}
            </>}
        </div>
        <CheckF path="combo" label="Combinazione di incantesimi già consolidati (fusione, layering…)"
          hint={`Mana ×${regolaTesto("magia_combinazione_costo")}, tempo di lancio ×${regolaTesto("magia_combinazione_tempo")} (Magic.txt). Nessun grado minimo: sotto il livello di lancio conta come overcast, come ogni incantesimo.`} />
        <p className="xs muted">I gradi mostrati sono di {x.c.char?.name ?? "—"} (si cambia all'ultimo passo) e sono solo un'informazione: un incantesimo si può avere anche senza conoscerne la sfera.</p>
      </>;
    } },
    { render: (x) => {
      const L = x.c.levels as Draft | undefined;
      const keys = (x.d.spheres as Draft[]).map((s) => s.s as string);
      return <>
        <LevelStepper label={`Livello base (1–${x.meta.spell_max_level})`} />
        <Picks path="meta" label="Metamagia (Magic.txt, Metamagic enhancement)" multi opts={x.meta.metamagic.map((m) => ({ v: m.key, l: <>{m.name} <span className="wz-lv">+{m.lv}</span></>, title: `${m.en}: ${m.text}` }))} />
        {keys.length > 0 && <Picks path="meta" label="Metamagia di sfera" multi after={<Decided why={R(x.meta).metaSfera} />}
          opts={keys.map((k) => ({ v: `sph:${k}`, l: <>{x.meta.sphere_meta[k]?.name} <span className="xs muted">{k}</span> <span className="wz-lv">+{x.meta.sphere_meta_lv}</span></>, title: `${k}: ${x.meta.sphere_meta[k]?.text}` }))} />}
        <div className="wz-grid2">
          <SelF path="env.zone" label="Sintonia della zona" opts={x.meta.zones.map((z) => ({ v: z.key, l: `${z.name}${z.plus ? ` · ${z.plus} +${regolaTesto("magia_zona_sintonia")}${z.minus ? `, ${z.minus} −${regolaTesto("magia_zona_sintonia")}` : ""}` : ""}` }))} />
          <SelF path="env.ley" label="Linea di potere" num opts={x.meta.ley_lines.map((l) => ({ v: l.v, l: `${l.name}${l.surge ? ` · ${l.surge}% sbalzo selvaggio` : ""}` }))} />
        </div>
        {L && <div className="wz-box">
          <div className="row wz-between"><span className="label">Livello di lancio</span><span className={`wz-big ${L.cast > x.meta.spell_max_level ? "wz-bad" : ""}`}>{L.cast || "—"}</span></div>
          <span className="wz-calc">= base <b>{L.base}</b> + metamagia <b>{L.meta}</b>{L.trav ? <> + traverso <b>{L.trav}</b></> : null}{L.cast > x.meta.spell_max_level ? ` · massimo ${x.meta.spell_max_level}` : ""}</span>
          <div className="row wz-between"><span className="label">Livello di efficacia <Decided why={testi().efficacia} /></span><span className="wz-big">{L.eff}</span></div>
          <span className="wz-calc">= base <b>{L.base}</b> + linea <b>{L.ley}</b> + sintonia <b>{L.zone >= 0 ? "+" : "−"}{Math.abs(L.zone)}</b>{L.zone_parts.length ? ` (${L.zone_parts.join(", ")})` : ""}</span>
          {L.zone_parts.length > 1 && <Decided why={R(x.meta).sintonia} />}
          {x.c.ley_surge > 0 && <span className="small wz-warn">Sbalzo selvaggio: +{x.c.ley_surge}% di probabilità (Magic.txt, Ley line proximity)</span>}
        </div>}
      </>;
    } },
    { render: (x) => {
      const B = x.c.backlash as Draft | undefined;
      const L = x.c.levels as Draft | undefined;
      const mp = x.c.char?.mp;
      const cost = Number(x.d.cost ?? x.c.sugg?.cost);
      const G = x.c.costo_grado as Draft | undefined;
      return <>
        <div className="wz-grid2">
          <SuggNum path="cost" label="Costo Mana" sugg={x.c.sugg?.cost} unit="MP" min={1} why={testi().costo}
            hint={L ? `Suggerito: ${ni(x.c.sugg?.cost)} MP (${regolaTesto("magia_costo_coefficiente")} × ${L.cast} × ${L.cast + 1}${x.d.combo ? ` × ${regolaTesto("magia_combinazione_costo")} combinazione` : ""}).${G ? ` ${x.c.char?.name ?? "Il PG"} paga ${ni(G.valore)} MP (sul grado: livello ${G.livello}).` : ""}${mp && cost ? ` ${Math.round(((G ? G.valore : cost) / mp) * 100)}% del Mana massimo di ${x.c.char.name} (${ni(mp)}).` : ""}` : undefined} />
          <SuggNum path="cd" label="Ricarica" sugg={x.c.sugg?.cd} unit="turni" why={R(x.meta).ricarica} hint={L ? `Suggerito: ${x.c.sugg?.cd} turni (⌈${L.cast} / ${R(x.meta).ricaricaDiv}⌉).` : undefined} />
        </div>
        <p className="xs muted">Il costo lo decide il narratore e si può contrattare: il valore suggerito è un punto di partenza.</p>
        <div className="wz-box"><span className="label">Tempo di lancio <Decided why={R(x.meta).tempo} /></span>
          <span className="wz-big">{x.c.turns ?? "—"} {x.c.turns === 1 ? "turno" : "turni"}</span></div>
        <BacklashFonti />
        {B && <div className="wz-box">
          <div className="row wz-between"><span className="label">Backlash stimato <Decided why={testi().gravita} /></span>
            <span className={`chip ${backlashTone(B)}`}>{nf(B.probabilita)}% · gravità {nf(B.gravita)}{B.fascia_nome ? ` · ${B.fascia_nome}` : ""}</span></div>
          {(B.fattori as Draft[]).length > 0
            ? <ul className="wz-list">{(B.fattori as Draft[]).map((f, i) => <li key={i}><span className="num">{f.v >= 0 ? "+" : "−"}{nf(Math.abs(f.v))}</span> {f.label}</li>)}</ul>
            : <span className="small muted">Nessun fattore: punti 0.</span>}
          <span className="wz-calc">punti <b>{nf(B.punti)}</b>· base della gravità <b>{nf(B.base?.v)}</b> ({B.base?.tipo === "grado" ? "grado" : "livello richiesto"})</span>
          {B.senza_pg && <span className="xs muted">Senza un PG lo scarto non si stima: si vede al lancio.</span>}
          {B.fascia && !B.fascia_nome && <span className="xs muted">La fascia non ha uno status nel catalogo.</span>}
        </div>}
      </>;
    } },
    { render: (x) => {
      const reqs = (x.c.reqs ?? []) as Draft[];
      const ch = x.c.char as Draft | null;
      const cost = Number(x.c.cost);
      return <>
        <SpellCard />
        {charSel(x)}
        <div className="wz-box"><span className="label">Le sfere di {ch?.name ?? "—"}</span>
          {ch ? <ul className="wz-reqs">
            {reqs.map((r) => <li key={r.s}><span>{r.s} <span className="xs muted">{r.studiata ? `Grado ${roman(x, r.has)}${r.pct != null ? ` · ${r.pct}%` : ""} · complessivo ${r.complessivo}` : "non ancora studiata"}</span></span>
              <span className="muted" title="Solo informazione: non blocca l'assegnazione. L'overcast si calcola al lancio, sul nodo scelto.">{r.status === "ok" ? `livello di lancio ${r.rec}` : `sotto il livello di lancio ${r.rec}`}</span></li>)}
            <li><span>Mana massimo <span className="xs muted">{ni(ch.mp)} MP</span></span><span className={cost <= ch.mp ? "wz-ok" : "wz-warn"}>{cost <= ch.mp ? "✓" : "costo oltre il massimo"}</span></li>
            <li><span>Classe <span className="xs muted">{ch.classe || "—"}</span></span><span className={ch.mage ? "wz-ok" : "muted"}>{ch.mage ? "✓ Incantatore" : "—"}</span></li>
          </ul> : <span className="small muted">Nessun PG.</span>}
          {((x.c.avvisi ?? []) as string[]).length > 0 && <div className="sysmsg" role="status"><span className="tag">[AVVISO]</span>{((x.c.avvisi ?? []) as string[]).map((t) => <span key={t}>{t}.</span>)}<span className="xs muted">Si assegna lo stesso.</span></div>}
          <span className="xs muted">Grado nella sfera = quello della sua conoscenza fra le abilità del catalogo che il PG conosce (sezione «Abilità» della scheda).</span>
        </div>
        {x.mode === "player" ? (x.c.can_skill ? <PlayerNote what="l'incantesimo" ch={ch?.name ?? "il tuo PG"} /> : <Ref>Un incantesimo improvvisato non diventa una skill: se il Master lo approva resta nella libreria della campagna.</Ref>) : <>
          {x.mode === "forge" && <CheckF path="assign" disabled={!x.c.can_skill} label={`Aggiungi al grimorio di ${ch?.name ?? "—"}`}
            hint={x.c.can_skill ? "Diventa una skill attiva di Grado I all'1%." : "Un incantesimo improvvisato non diventa una skill."} />}
          {x.mode === "approve" && <Ref>{x.c.can_skill ? `Approvando entra nella libreria e nel grimorio di ${ch?.name ?? "—"} (Grado I · 1%).` : "Improvvisato: approvando entra solo nella libreria."}</Ref>}
        </>}
      </>;
    } },
  ],
  preview: (x) => {
    const { d, c } = x;
    const L = c.levels as Draft | undefined;
    const B = c.backlash as Draft | undefined;
    const pairs = (c.pairs ?? []) as Draft[];
    const w = c.worst as Draft | null | undefined;
    const reqs = (c.reqs ?? []) as Draft[];
    const over = reqs.filter((r) => r.status === "overcast").length;
    const ori = x.meta.spell_origins.find((o) => o.key === d.origin);
    return (
      <PvWin tag="INCANTESIMO" head={<NameOr s={d.name} ph="Incantesimo senza nome" />}>
        <PvMech />
        <PvRow label="Origine" tip={ori?.text}>{ori?.name ?? "—"}</PvRow>
        <PvRow label="Sfere" tip={(d.spheres as Draft[]).map((s, i) => `${i + 1}. ${s.s}: ${String(s.role).trim() || "ruolo da indicare"}${s.trav ? " · uso traverso (+1 lv)" : ""}`)}>
          {(d.spheres as Draft[]).map((s) => s.s).join(" + ") || DASH}</PvRow>
        <PvRow label="Compatibilità" tip={pairs.map((p) => `${p.a} + ${p.b}: ${p.name}${p.disagree ? " (vale la più severa)" : ""}`)}>
          {w ? <span className={toneCls(w.tone)}>{w.name}</span> : DASH}</PvRow>
        <PvRow label="Livello di lancio" tip={L ? [`Base ${L.base} + metamagia ${L.meta}${L.trav ? ` + traverso ${L.trav}` : ""}`, (c.meta_names ?? []).length ? `Metamagia: ${c.meta_names.join(", ")}` : ""] : undefined}>
          <span className={L && L.cast > x.meta.spell_max_level ? "wz-bad" : ""}>{L?.cast || "—"}</span></PvRow>
        <PvRow label="Efficacia" tip={L ? [`Base ${L.base} + linea di potere ${L.ley} + sintonia ${L.zone}`, testi().efficacia] : undefined}>{L?.eff ?? "—"}</PvRow>
        <PvRow label="Costo Mana" tip={L ? [`Suggerito: ${regolaTesto("magia_costo_coefficiente")} × ${L.cast} × ${L.cast + 1}${d.combo ? ` × ${regolaTesto("magia_combinazione_costo")}` : ""} = ${ni(c.sugg?.cost)} MP`, d.cost != null ? "Valore modificato a mano (contrattato)" : "", c.costo_grado ? `Si paga sul grado (livello ${c.costo_grado.livello}): ${ni(c.costo_grado.valore)} MP` : ""] : undefined}>
          {c.cost != null ? `${ni(c.costo_grado ? c.costo_grado.valore : c.cost)} MP` : "—"}</PvRow>
        <PvRow label="Tempo di lancio" tip={R(x.meta).tempo}>{c.turns ?? "—"} t</PvRow>
        <PvRow label="Ricarica" tip={c.sugg ? `Suggerito: ${c.sugg.cd}` : undefined}>{c.cd ?? "—"} t</PvRow>
        <PvRow label="Backlash" tip={B ? [...(B.fattori as Draft[]).map((f) => `${f.v >= 0 ? "+" : "−"}${Math.abs(f.v)} ${f.label}`), `Punti ${nf(B.punti)}`, B.fascia_nome ? `Fascia: ${B.fascia_nome}` : ""] : undefined}>
          {B ? <span className={toneCls(backlashTone(B))}>{nf(B.probabilita)}% · gravità {nf(B.gravita)}</span> : "—"}</PvRow>
        <PvRow label="Sfere del PG" tip={["Solo informazione: l'overcast si calcola al lancio, sul nodo scelto.", ...reqs.map((r) => `${r.s}: ${r.studiata ? `Grado ${roman(x, r.has)}, complessivo ${r.complessivo}` : "non studiata"} · livello di lancio ${r.rec}`)]}>
          <span className="muted">{!c.char ? "—" : over ? `${over} sotto il livello di lancio` : "al livello di lancio"}</span></PvRow>
      </PvWin>
    );
  },
};

/** Il tono del backlash stimato: dalla sola probabilità (nessuna soglia di fascia scritta qui, D391). */
function backlashTone(B: Draft): string {
  const p = Number(B.probabilita) || 0;
  return p <= 0 ? "good" : p < 50 ? "warn" : "bad";
}

/** I fattori situazionali del backlash (D391): gli status e le passive del catalogo con una riga sul rischio,
 *  dati dal System (`backlash.fonti`); per ognuno quante volte conta nella stima (`risk.fonti` = [{tipo, id, n}]). */
function BacklashFonti() {
  const x = useW();
  const fonti = ((x.c.backlash?.fonti ?? []) as Draft[]);
  const scelte = ((x.d.risk?.fonti ?? []) as Draft[]);
  const uguale = (f: Draft, tipo: string, id: number) => (f.tipo ?? "status") === tipo && f.id === id;
  const n = (tipo: string, id: number) => Number(scelte.find((f) => uguale(f, tipo, id))?.n ?? 0);
  const set = (tipo: string, id: number, v: number) => x.upd((d) => {
    const cur = ((d.risk ??= {}).fonti ??= []) as Draft[];
    const i = cur.findIndex((f) => uguale(f, tipo, id));
    if (v > 0) { if (i >= 0) cur[i].n = v; else cur.push({ tipo, id, n: v }); } else if (i >= 0) cur.splice(i, 1);
  });
  return <fieldset className="wz-fs"><legend className="label">Fattori situazionali del backlash</legend>
    {fonti.length === 0 ? <span className="small muted">Nessuno status o passiva del catalogo cambia il rischio di backlash.</span>
      : <ul className="wz-list">{fonti.map((f) => <li key={`${f.tipo}:${f.id}`} className="row wz-between">
        <span title={f.testo}>{f.nome} <span className="xs muted">{f.tipo === "status" ? "status" : "passiva"} · {f.testo}</span></span>
        <input type="number" className="input" style={{ width: "7ch" }} min={0} max={99} value={n(f.tipo, f.id)} aria-label={`Quante volte conta ${f.nome}`}
          onChange={(e) => set(f.tipo, f.id, Math.max(0, Math.min(99, Math.trunc(Number(e.target.value) || 0))))} />
      </li>)}</ul>}
    <span className="xs muted">Solo per la stima: al lancio contano gli status e le passive che chi lancia ha davvero.</span>
  </fieldset>;
}

function SpellCard() {
  const { d, c, meta } = useW();
  const ori = meta.spell_origins.find((o) => o.key === d.origin)?.name ?? "—";
  const L = c.levels as Draft | undefined;
  return (
    <div className="sysmsg gold wz-sys anim-in" role="group" aria-label="Scheda dell'incantesimo">
      <span className="tag">[INCANTESIMO] {String(d.name).trim() || "Senza nome"}</span>
      <span><span className="muted">Livello</span> {L?.cast} (base {L?.base}{L?.meta ? ` + metamagia ${L.meta}` : ""}{L?.trav ? ` + traverso ${L.trav}` : ""}) · <span className="muted">efficacia</span> {L?.eff}</span>
      <span><span className="muted">Sfere</span> {(d.spheres as Draft[]).map((s) => `${s.s} (${String(s.role).trim() || "?"}${s.trav ? ", traverso" : ""})`).join(" + ") || "—"}</span>
      {(c.meta_names ?? []).length > 0 && <span><span className="muted">Metamagia</span> {c.meta_names.join(", ")}</span>}
      <span><span className="muted">Costo</span> {ni(c.cost)} MP · <span className="muted">Lancio</span> {c.turns} t · <span className="muted">Ricarica</span> {c.cd} t</span>
      <span><span className="muted">Rischio</span> backlash {nf(c.backlash?.probabilita)}% · gravità {nf(c.backlash?.gravita)}{c.backlash?.fascia_nome ? ` (${c.backlash.fascia_nome})` : ""}</span>
      <span><span className="muted">Effetto</span> {String(d.effect).trim() || "—"}</span>
      {c.mech?.text && <span><span className="muted">Meccanica</span> {c.mech.text}</span>}
      <span><span className="muted">Origine</span> {ori}{d.combo ? " · combinazione" : ""}</span>
    </div>
  );
}

/* =====================================================================
   8. MIRACOLO
   ===================================================================== */
const miracolo: WizardDef = {
  id: "miracolo", kind: "miracles", group: "Magia", title: "Miracolo",
  desc: "Un personaggio chiede a un dio: natura, meccanica, potenza (a + b × Fede), costo, voti e tabù.",
  heading: "Nuovo miracolo",
  intro: "Un miracolo non usa le sfere arcane: lo concede un dio, e la sua potenza cresce con la Fede di chi lo invoca. Il tipo di danno, se non lo scegli, è il dominio del dio.",
  fresh: (meta) => ({ god: "", name: "", nature: "guarigione", effect: "", level: 1, potenzaA: "", potenzaB: "", potenzaC: "", cost: null, cd: null,
    vows: [], customVows: "", against: "indebolito", againstNote: "", mech: null,
    charId: String(meta.characters[0]?.id ?? ""), assign: true, force: false }),
  saveLabel: (x) => (x.d.assign && x.c.char ? `Salva e assegna a ${x.c.char.name}` : "Salva nella libreria"),
  playerHeading: "Richiedi un miracolo",
  playerIntro: "Scegli la divinità, descrivi il miracolo e la sua meccanica, la potenza, i voti e i tabù. Il miracolo esiste solo se il Master lo accetta, anche modificato: è il dio a confezionarlo.",
  steps: [
    { render: (x) => <>
      {Array.from(new Set(x.meta.gods.map((g) => g.domain_root || g.domain))).map((dom) => (
        <Picks key={dom} path="god" label={DOMINI[dom]?.signori ?? `Signori: ${dom || "senza dominio"}`} cls="wz-cards"
          opts={x.meta.gods.filter((g) => (g.domain_root || g.domain) === dom).map((g) => ({ v: g.key, l: <span className="row" style={{ gap: 6 }}><b>{g.name}</b>{g.domain_root === g.domain && <span className="chip gold" title="Il suo dominio non deriva da nessuno">originario</span>}</span>,
            sub: <>{g.epithet} · {g.sphere}<br /><span className="muted">Tono:</span> {g.tone}</> }))} />
      ))}
      <span className="xs muted">Profilo di ogni dio <Decided why={testi().profilo} /></span>
    </> },
    { render: (x) => <>
      <TextF path="name" label="Nome del miracolo" req max={40} ph="Es. Luce che Risana"
        hint={x.c.name_taken ? <span className="wz-warn">Esiste già un miracolo con questo nome nella libreria.</span> : "Da 2 a 40 caratteri."} />
      <Picks path="nature" label="Natura" opts={x.meta.natures.map((n) => ({ v: n.key, l: n.name, title: n.text }))} />
      {x.d.god && <span className="small"><span className={`chip ${x.c.affine ? "good" : "warn"}`}>{x.c.affine ? "Affine" : "Fuori dominio"}</span>{" "}
        {x.c.affine ? "Rientra nel dominio del dio." : "Non è fra le nature del dio: lo valuta il Master."}</span>}
      <TextF path="effect" label="Effetto" req area rows={4} max={600} ph="Es. Una luce calda chiude le ferite di un alleato a portata di voce." />
    </> },
    { render: () => <MechStep kind={() => "miracolo"} required /> },
    { render: (x) => {
      const P = x.c.power as { definita: boolean; anteprima: { fede: number; valore: number }[]; valore: number | null;
                               per_grado?: { grado: number; valori: { fede: number; valore: number }[] }[] } | undefined;
      return <>
        <LevelStepper label={`Livello del miracolo (1–${x.meta.spell_max_level})`} why={testi().miracoli} />
        <div className="wz-grid2">
          <NumF path="potenzaA" label="Potenza senza Fede (a)" step={0.01} ph="es. 50" after={<Decided why={testi().potenza} />}
            hint="Ciò che il miracolo fa con Fede 0." />
          <NumF path="potenzaB" label="Per ogni punto di Fede (b)" step={0.01} ph="es. 0,1" hint="Quanto aggiunge ogni punto di Fede." />
          <NumF path="potenzaC" label="Per grado (c)" step={0.01} min={0} ph={regolaTesto("miracolo_potenza_grado")} hint={`Quanto il grado moltiplica la potenza: vuoto = ${regolaTesto("miracolo_potenza_grado")}, 0 = il grado non conta.`} />
          <SuggNum path="cost" label="Costo Mana" sugg={x.c.sugg?.cost} unit="MP" min={0} why={testi().costoMiracolo} hint={`Suggerito: ${ni(x.c.sugg?.cost)} MP. 0 = nessun costo.`} />
          <SuggNum path="cd" label="Ricarica" sugg={x.c.sugg?.cd} unit="turni" why={R(x.meta).ricarica} />
        </div>
        <div className="wz-box">
          <span className="label">Potenza = (1 + c × (grado − 1)) × (a + b × Fede)</span>
          {P?.definita ? <>
            {(P.per_grado ?? [{ grado: 1, valori: P.anteprima }]).map((g) => (
              <span key={g.grado} className="small">Grado {g.grado}: {g.valori.map((r) => `Fede ${ni(r.fede)} → ${nf(r.valore)}`).join(" · ")}</span>
            ))}
            {x.c.char && P.valore != null && <span className="small">Con la Fede di {x.c.char.name} ({ni(x.c.char_fede)}), al grado I: <b>{nf(P.valore)}</b></span>}
          </> : <span className="small muted">Indica a e b: non hanno un valore predefinito. Scegliendo un modello nel passo Meccanica si riempiono da soli.</span>}
          <span className="xs muted">Ogni effetto della meccanica ne usa una percentuale («Della potenza»). Gli effetti con un'altra base non dipendono dalla Fede.</span>
        </div>
      </>;
    } },
    { render: (x) => {
      const god = x.meta.gods.find((g) => g.key === x.d.god);
      return <>
        <Picks path="vows" label={`Condizioni, voti e tabù di ${god?.name ?? "—"}`} multi cls="wz-vows" after={<Decided why={testi().profilo} />} opts={(god?.vows ?? []).map((v) => ({ v, l: v }))} />
        <TextF path="customVows" label="Altri voti o condizioni (uno per riga)" area rows={3} max={400} ph="Es. Solo alla luce del giorno" />
        <Picks path="against" label="Se usato contro la volontà del dio" cls="wz-cards" after={<Decided why={testi().abuso} />}
          opts={x.meta.against.map((a) => ({ v: a.key, l: <b>{a.name}</b>, sub: a.text }))} />
        <TextF path="againstNote" label="Nota del Master (facoltativa)" max={200} ph="Es. Morteus manda un corvo a reclamare il debito" />
      </>;
    } },
    { render: (x) => {
      const ch = x.c.char as Draft | null;
      const P = x.c.power as { definita: boolean; valore: number | null } | undefined;
      return <>
        <div className="sysmsg gold wz-sys anim-in" role="group" aria-label="Scheda del miracolo">
          <span className="tag">[MIRACOLO] {String(x.d.name).trim() || "Senza nome"}</span>
          <span><span className="muted">Dio</span> {x.meta.gods.find((g) => g.key === x.d.god)?.name ?? "—"} · <span className="muted">Natura</span> {x.meta.natures.find((n) => n.key === x.d.nature)?.name}{x.c.affine ? "" : " (fuori dominio)"}</span>
          <span><span className="muted">Livello</span> {x.c.level} · <span className="muted">Potenza</span> {P?.definita ? `${nf(x.d.potenzaA)} + ${nf(x.d.potenzaB)} × Fede` : "non definita"}</span>
          <span><span className="muted">Costo</span> {Number(x.c.cost) ? `${ni(x.c.cost)} MP` : "nessuno"} · <span className="muted">Ricarica</span> {x.c.cd} t</span>
          <span><span className="muted">Voti</span> {(x.c.vows ?? []).join(" · ") || "—"}</span>
          {x.c.mech?.text && <span><span className="muted">Meccanica</span> {x.c.mech.text}</span>}
        </div>
        {charSel(x)}
        {ch && <div className="wz-box"><span className="label">Su {ch.name}</span>
          <span className="small">Fede {ni(x.c.char_fede)}{x.c.char_fede ? "" : " (non ha ancora la statistica: la potenza è a)"}
            {P?.definita && P.valore != null ? <> → potenza <b>{nf(P.valore)}</b></> : null}</span>
          <span className="xs muted">Nessun requisito: né classe, né Fede minima, né favore del dio.</span>
        </div>}
        {x.mode === "player" ? <PlayerNote what="il miracolo" ch={ch?.name ?? "il tuo PG"} /> : <>
          {x.mode === "forge" && <CheckF path="assign" label={`Assegna a ${ch?.name ?? "—"}`} hint="Lo conosce dal grado I, all'1%." />}
          <Ref>{x.mode === "approve" ? `Approvando entra nella libreria e fra le abilità di ${ch?.name ?? "—"} (Grado I · 1%).` : "Il miracolo entra comunque nella libreria e nel catalogo delle abilità."}</Ref>
        </>}
      </>;
    } },
  ],
  preview: (x) => {
    const { d, c } = x;
    const god = x.meta.gods.find((g) => g.key === d.god);
    const nat = x.meta.natures.find((n) => n.key === d.nature);
    const ag = x.meta.against.find((a) => a.key === d.against);
    const P = c.power as { definita: boolean; anteprima: { fede: number; valore: number }[]; valore: number | null } | undefined;
    return (
      <PvWin tag="MIRACOLO" head={<NameOr s={d.name} ph="Miracolo senza nome" />}>
        <PvMech />
        <PvRow label="Divinità" tip={god ? [god.epithet, god.sphere, `Tono: ${god.tone}`] : undefined}>{god?.name ?? DASH}</PvRow>
        <PvRow label="Dominio" tip={god && DOMINI[god.domain_root] ? `Opposto: ${DOMINI[god.domain_root].opposto}` : undefined}>
          {god ? `${god.domain}${god.domain_root && god.domain_root !== god.domain ? ` (da ${god.domain_root})` : ""}` : DASH}</PvRow>
        <PvRow label="Natura" tip={nat?.text}><span className={god && !c.affine ? "wz-warn" : ""}>{nat ? `${nat.name}${god && !c.affine ? " · fuori dominio" : ""}` : "—"}</span></PvRow>
        <PvRow label="Livello" tip={testi().miracoli}>{c.level || "—"}</PvRow>
        <PvRow label="Potenza" tip={P?.definita ? [testi().potenza, ...P.anteprima.map((r) => `Fede ${ni(r.fede)} → ${nf(r.valore)}`)] : testi().potenza}>
          {P?.definita ? `${nf(d.potenzaA)} + ${nf(d.potenzaB)} × Fede` : DASH}</PvRow>
        <PvRow label="Costo Mana" tip={c.sugg ? [`Suggerito: 12,5 × ${c.level} × ${c.level + 1} = ${ni(c.sugg.cost)} MP`, "0 = nessun costo"] : undefined}>{c.cost != null ? (Number(c.cost) ? `${ni(c.cost)} MP` : "nessuno") : "—"}</PvRow>
        <PvRow label="Ricarica" tip={c.sugg ? `Suggerito: ${c.sugg.cd}` : undefined}>{c.cd ?? "—"} t</PvRow>
        {P?.definita && P.valore != null && <PvRow label={`Potenza (${c.char?.name ?? "PG"})`} tip={`Fede ${ni(c.char_fede)}`}>{nf(P.valore)}</PvRow>}
        <PvRow label="Voti e tabù" tip={c.vows}>{(c.vows ?? []).length || DASH}</PvRow>
        <PvRow label="Contro la volontà" tip={ag ? [ag.text, String(d.againstNote ?? "").trim()] : undefined}>{ag?.name ?? DASH}</PvRow>
        {x.mode !== "player" && <PvRow label="Assegnazione">{!d.assign ? "solo libreria" : `a ${c.char?.name ?? "—"}`}</PvRow>}
      </PvWin>
    );
  },
};

export const MAGIC_WIZARDS = [incantesimo, miracolo];
