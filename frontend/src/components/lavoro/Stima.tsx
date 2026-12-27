/* L'ambizione (D708): dove si arriverebbe con quelle promesse, letta da chi lavora. Non si sceglie, si legge: cambia mentre si
   compone. Sul banco, prima del primo pezzo, si può dare meno forza a una promessa: è più facile e rende meno. Dei materiali mai
   usati si dice solo che non si sa che cosa portano. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type StimaLavoro } from "../../api/lavoro";
import { n } from "../../lib/format";
import { corpoStima, dettaglioStima, forzaScritta, testoStima, type BozzaProposta } from "../../lib/lavoro";
import "../../styles/lavoro.css";

export function Stima({ s, busy = false, frena }: { s: StimaLavoro; busy?: boolean; frena?: (pezzo: number, forza: number | null) => void }) {
  const si = s.si_cambia && frena ? s.promesse.filter((p) => p.si_abbassa) : [];
  return (
    <div className="lv-stima small" aria-label="Dove arriverebbe">
      <span title={dettaglioStima(s) || undefined}>{!s.semplice && <span className="muted">Arriverebbe a</span>} <b>{testoStima(s)}</b></span>
      {!s.semplice && s.incognite.length > 0 && <span className="muted" title={`Non sai ancora che cosa portano: ${s.incognite.join(", ")}. Si scopre riuscendoci`}>più qualcosa che non conosci</span>}
      {si.length > 0 && <div className="lv-forze">
        <span className="label" title="Vuota = tutta quella che chi lavora sa dare. Meno forza: più facile, e rende meno. Dal primo pezzo in poi non si cambia">Quanta forza dare</span>
        {si.map((p) => <Forza key={`${p.pezzo_id}-${p.tetto ?? ""}`} p={p} busy={busy} frena={(v) => frena?.(p.pezzo_id, v)} />)}
      </div>}
    </div>
  );
}

function Forza({ p, busy, frena }: { p: StimaLavoro["promesse"][number]; busy: boolean; frena: (v: number | null) => void }) {
  const [v, setV] = useState(p.tetto == null ? "" : String(p.tetto).replace(".", ","));
  const letta = forzaScritta(v, p.massima);
  const manda = () => { if (letta !== undefined && letta !== p.tetto) frena(letta); };
  return (
    <label className="lv-forza">
      <span className="lv-forza-nome">{p.nome}</span>
      <input className={`input num${letta === undefined ? " bad" : ""}`} inputMode="decimal" value={v} disabled={busy} placeholder={n(p.massima ?? 0)} aria-invalid={letta === undefined}
             onChange={(e) => setV(e.target.value)} onBlur={manda} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); manda(); } }} />
      <span className="muted num">{p.riesce} su 100</span>
    </label>
  );
}

/** Mentre si compone: la stima si rilegge poco dopo l'ultima modifica. */
export function StimaBozza({ m, pg }: { m: BozzaProposta; pg: number }) {
  const [s, setS] = useState<StimaLavoro | null>(null);
  const [err, setErr] = useState("");
  const corpo = corpoStima(m, pg);
  const chiave = typeof corpo === "string" ? "" : JSON.stringify(corpo);
  useEffect(() => {
    if (!chiave) { setS(null); setErr(""); return; }
    let vivo = true;
    const t = setTimeout(() => {
      lavoroApi.stima(JSON.parse(chiave)).then((r) => { if (vivo) { setS(r); setErr(""); } }).catch((e) => { if (vivo) { setS(null); setErr(errorText(e)); } });
    }, 400);
    return () => { vivo = false; clearTimeout(t); };
  }, [chiave]);
  return (
    <div className="ab-largo">
      {s ? <Stima s={s} /> : <span className="small muted">{err || "Dove arriverebbe: si vede appena c'è una promessa completa."}</span>}
      {s?.promesse.some((p) => p.manca) && <p className="hint">Di qualche promessa non si sa ancora come si fa: non è contata.</p>}
      {s && s.riesce != null && s.riesce < 50 && s.promesse.some((p) => p.si_abbassa) && <p className="hint">È rischioso così com'è. Sul banco, prima di cominciare, si può dare meno forza a una promessa.</p>}
    </div>
  );
}
