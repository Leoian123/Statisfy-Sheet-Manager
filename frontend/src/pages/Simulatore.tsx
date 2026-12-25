/* Simulatore (Mondo → Simulatore, solo Master): la **stima** del gesto unico (D224). Chi agisce e contro chi sono
   voci della lista unica delle entità (PG, PNG, esemplari) oppure inventati («a voce»: un bersaglio con vita, difesa,
   evasione e resistenza, o una creatura della scala con livello, rarità e taglia). Per ogni abilità danno o cura
   minimo, medio e massimo, probabilità di colpire, lanci per abbattere, resa per costo. Calcola il server con lo
   stesso motore e la stessa operazione di «Usa abilità»; nessuna scheda cambia. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { gestoApi, type ListaEntita, type RigaSimulatore } from "../api/gesto";
import { Loading } from "../components/Status";
import { Win } from "../components/Win";
import { chiaveEntita, type BersaglioGesto, type EntitaGesto } from "../lib/gesto";
import "../styles/simulatore.css";

type Modo = "entita" | "creatura" | "voce";
interface Lato { modo: Modo; chiave: string; voce: BersaglioGesto }

const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");
const range = (r: RigaSimulatore) => (r.min === r.max ? ni(r.min) : `${ni(r.min)}–${ni(r.max)}`);
const CREATURA: BersaglioGesto = { tipo: "voce", nome: "Creatura", livello: 50, rarita: "Raro", taglia: "Normale" };
const INVENTATO: BersaglioGesto = { tipo: "voce", nome: "Boss", hp: 40000, difesa: 0, evasione: 0, resistenza: 0 };

function entitaDi(l: Lato): BersaglioGesto | null {
  if (l.modo !== "entita") return l.voce;
  const [tipo, id] = l.chiave.split(":");
  return tipo && id ? { tipo: tipo as BersaglioGesto["tipo"], id: Number(id) } : null;
}

function SidePicker({ label, side, set, elenco, lista, allowVoce }: {
  label: string; side: Lato; set: (s: Lato) => void; elenco: EntitaGesto[]; lista: ListaEntita; allowVoce: boolean;
}) {
  const v = side.voce;
  const num = (k: keyof BersaglioGesto, x: string, max = 1e12) => set({ ...side, voce: { ...v, [k]: Math.max(0, Math.min(max, Number(x) || 0)) } });
  return (
    <fieldset className="sim-side">
      <legend className="label">{label}</legend>
      <div className="seg" role="group" aria-label={`${label}: tipo`}>
        <button type="button" aria-pressed={side.modo === "entita"} onClick={() => set({ ...side, modo: "entita", chiave: side.chiave || (elenco[0] ? chiaveEntita(elenco[0]) : "") })}>Dalla lista</button>
        <button type="button" aria-pressed={side.modo === "creatura"} onClick={() => set({ ...side, modo: "creatura", voce: CREATURA })} title="Una creatura inventata: livello, rarità e taglia">Creatura</button>
        {allowVoce && <button type="button" aria-pressed={side.modo === "voce"} onClick={() => set({ ...side, modo: "voce", voce: INVENTATO })} title="Un bersaglio inventato: solo vita, difesa, evasione e resistenza">Solo numeri</button>}
      </div>
      {side.modo === "entita" && (
        <select className="input" aria-label={label} value={side.chiave} onChange={(e) => set({ ...side, chiave: e.target.value })}>
          {elenco.map((p) => <option key={chiaveEntita(p)} value={chiaveEntita(p)}>{p.nome} · Lv {p.livello}{p.sotto ? ` · ${p.sotto}` : ""}</option>)}
        </select>
      )}
      {side.modo === "creatura" && (
        <div className="sim-grid">
          <label><span className="xs muted">Nome</span><input className="input" maxLength={60} value={v.nome ?? ""} onChange={(e) => set({ ...side, voce: { ...v, nome: e.target.value } })} /></label>
          <label><span className="xs muted">Livello</span><input className="input num" type="number" min={0} value={v.livello ?? 1} onChange={(e) => num("livello", e.target.value, 9999)} /></label>
          <label><span className="xs muted">Rarità</span><select className="input" value={v.rarita} onChange={(e) => set({ ...side, voce: { ...v, rarita: e.target.value } })}>{lista.rarita.map((r) => <option key={r}>{r}</option>)}</select></label>
          <label><span className="xs muted">Taglia</span><select className="input" value={v.taglia} onChange={(e) => set({ ...side, voce: { ...v, taglia: e.target.value } })}>{lista.taglie.map((r) => <option key={r}>{r}</option>)}</select></label>
        </div>
      )}
      {side.modo === "voce" && (
        <div className="sim-grid">
          <label><span className="xs muted">Nome</span><input className="input" maxLength={60} value={v.nome ?? ""} onChange={(e) => set({ ...side, voce: { ...v, nome: e.target.value } })} /></label>
          <label><span className="xs muted">Vita</span><input className="input num" type="number" min={1} value={v.hp ?? 1} onChange={(e) => num("hp", e.target.value)} /></label>
          <label><span className="xs muted">Difesa</span><input className="input num" type="number" min={0} value={v.difesa ?? 0} onChange={(e) => num("difesa", e.target.value)} /></label>
          <label><span className="xs muted">Evasione %</span><input className="input num" type="number" min={0} max={95} value={v.evasione ?? 0} onChange={(e) => num("evasione", e.target.value, 95)} /></label>
          <label><span className="xs muted">Resistenza %</span><input className="input num" type="number" min={0} max={100} value={v.resistenza ?? 0} onChange={(e) => num("resistenza", e.target.value, 100)} /></label>
        </div>
      )}
    </fieldset>
  );
}

export function Simulatore() {
  const [lista, setLista] = useState<ListaEntita | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [att, setAtt] = useState<Lato>({ modo: "entita", chiave: "", voce: CREATURA });
  const [ber, setBer] = useState<Lato>({ modo: "voce", chiave: "", voce: INVENTATO });
  const [grado, setGrado] = useState("");
  const [bonus, setBonus] = useState("");
  const [res, setRes] = useState<{ chi: { nome: string }; risultati: RigaSimulatore[] } | null>(null);
  const [resErr, setResErr] = useState<string | null>(null);
  const [focus, setFocus] = useState<string | null>(null);

  useEffect(() => {
    gestoApi.entita().then((l) => {
      setLista(l);
      setAtt((a) => ({ ...a, chiave: l.chi[0] ? chiaveEntita(l.chi[0]) : "" }));
      setBer((b) => ({ ...b, chiave: l.bersagli[0] ? chiaveEntita(l.bersagli[0]) : "" }));
    }).catch((e) => setErr(errorText(e)));
  }, []);

  const body = useMemo(() => {
    const chi = entitaDi(att), contro = entitaDi(ber);
    if (!chi || !contro) return null;
    return {
      chi, bersagli: [{ ...contro, lato: "nemico" as const }],
      ipotesi: {
        risorse_piene: true,
        ...(grado ? { grado: Math.max(1, Math.min(100, Number(grado) || 1)) } : {}),
        ...(bonus ? { bonus_danni: Math.max(-100, Math.min(1000, Number(bonus) || 0)) } : {}),
      },
    };
  }, [att, ber, grado, bonus]);

  useEffect(() => {
    if (!body) return;
    let alive = true;
    const t = window.setTimeout(() => {
      gestoApi.simula(body)
        .then((r) => { if (alive) { setRes(r); setResErr(null); } })
        .catch((e) => { if (alive) { setResErr(errorText(e)); } });
    }, 250);
    return () => { alive = false; window.clearTimeout(t); };
  }, [JSON.stringify(body)]); // eslint-disable-line react-hooks/exhaustive-deps

  if (err) return <Win title="Simulatore"><p className="hint bad">{err}</p></Win>;
  if (!lista) return <Loading text="Preparo il simulatore…" />;

  const rows = res?.risultati ?? [];
  const num = rows.filter((r) => r.medio != null);
  const top = rows.find((r) => r.id === focus) ?? num[0] ?? null;
  const maxAvg = Math.max(1, ...num.map((r) => r.medio ?? 0));
  const maxEff = Math.max(0.0001, ...num.map((r) => r.per_costo ?? 0));
  const contro = top?.bersagli?.[0]?.nome ?? "";

  return (
    <div className="sim">
      <Win title="Simulatore">
        <p className="small muted">La stima di «Usa abilità», abilità per abilità: le schede non cambiano. Chi agisce parte con le risorse piene.</p>
        <div className="sim-sides">
          <SidePicker label="Chi agisce" side={att} set={setAtt} elenco={lista.chi} lista={lista} allowVoce={false} />
          <SidePicker label="Contro" side={ber} set={setBer} elenco={lista.bersagli} lista={lista} allowVoce />
        </div>
        <details className="sim-mods">
          <summary className="small">Ipotesi (facoltative)</summary>
          <div className="sim-grid">
            <label><span className="xs muted">Grado delle abilità</span>
              <input className="input num" type="number" min={1} max={100} placeholder="come in scheda" value={grado} onChange={(e) => setGrado(e.target.value)} /></label>
            <label><span className="xs muted">Bonus danni %</span>
              <input className="input num" type="number" min={-100} max={1000} placeholder="0" value={bonus} onChange={(e) => setBonus(e.target.value)} /></label>
          </div>
        </details>
      </Win>

      {resErr && <p className="hint bad" role="alert">{resErr}</p>}
      {res && top && (
        <Win title={`${top.abilita} · ${res.chi.nome}${contro ? ` contro ${contro}` : ""}`}>
          {top.medio != null ? (
            <div className="sim-kpis">
              <div className="kv"><span className="label">{top.tipo_valore === "danno" ? "Danno a colpo" : top.tipo_valore === "cura" ? "Cura" : "Scudo"}</span><span className="v">{range(top)}</span></div>
              <div className="kv"><span className="label" title="Media del colpo per la probabilità di colpire, con i critici e i blocchi">Atteso a lancio</span><span className="v">{ni(top.medio)}</span></div>
              {top.colpire != null && <div className="kv"><span className="label">Colpire</span><span className="v">{top.colpire}%</span></div>}
              {top.critico != null && top.tipo_valore === "danno" && <div className="kv"><span className="label">Critico</span><span className="v">{top.critico}%</span></div>}
              {top.lanci != null && <div className="kv"><span className="label">Per abbatterlo</span><span className="v">~{ni(top.lanci)} <small>{top.lanci === 1 ? "lancio" : "lanci"}</small></span></div>}
              <div className="kv"><span className="label">Costo</span><span className="v">{top.costo || "—"}</span></div>
            </div>
          ) : <p className="small muted">{top.nota}</p>}
          {top.passi && top.passi.length > 0 && (
            <details className="cb-steps"><summary className="xs">Come è calcolato</summary>
              <ul className="xs mono scroll-y">{top.passi.map((p, i) => <li key={i}>{p}</li>)}</ul></details>
          )}
          <p className="xs muted">«Atteso» = media del colpo × probabilità di colpire, con i critici (×2): per questo può superare il danno a colpo.</p>
        </Win>
      )}

      {res && (
        <Win title="Confronto">
          <div className="sim-table scroll-y" role="table" aria-label="Confronto delle abilità">
            <div className="sim-tr sim-th" role="row">
              <span role="columnheader">Abilità</span><span role="columnheader">Atteso</span><span role="columnheader">Costo</span>
              <span role="columnheader" className="sim-hide">Resa per costo</span>
            </div>
            {rows.map((r) => (
              <button key={r.id} type="button" role="row" className={`sim-tr${top?.id === r.id ? " on" : ""}`} onClick={() => setFocus(r.id)}
                title={r.nota ?? `${range(r)} ${r.tipo_valore ?? ""}`}>
                <span role="cell" className="sim-name">{r.abilita}{r.testo && <small className="muted"> · testo</small>}</span>
                <span role="cell" className="sim-avg">
                  {r.medio != null ? <><i style={{ width: `${(r.medio / maxAvg) * 100}%` }} className={r.tipo_valore} /><b>{ni(r.medio)}</b></> : <small className="muted">—</small>}
                </span>
                <span role="cell" className="mono small">{r.costo || "—"}</span>
                <span role="cell" className="sim-avg sim-hide">
                  {r.per_costo != null ? <><i style={{ width: `${(r.per_costo / maxEff) * 100}%` }} className="eff" /><b>{r.per_costo.toLocaleString("it-IT")}</b></> : <small className="muted">—</small>}
                </span>
              </button>
            ))}
            {!rows.length && <p className="small muted">Nessuna abilità da confrontare.</p>}
          </div>
        </Win>
      )}
    </div>
  );
}
