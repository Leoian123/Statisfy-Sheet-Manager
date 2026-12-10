/* Le distanze di un possedimento (D510): quante ore servono per andare in un altro possedimento con un mezzo (a piedi,
   a cavallo…). Facoltative. Una riga vale anche al ritorno finché non si scrive la riga del ritorno. Le legge e le
   propone «Il tempo passa»; nessun pezzo ne dipende (la mappa futura potrà incapsularle). */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import type { Possedimento } from "../../api/regni";
import { viaggiApi, type Distanza, type Mezzo } from "../../api/viaggi";
import { n } from "../../lib/format";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { Riga, useAzione } from "./Comuni";

const NUOVO = "nuovo";
const numero = (s: string): number | null => (/^\s*\d+(?:[.,]\d+)?\s*$/.test(s) ? Number(s.trim().replace(",", ".")) : null);

export function Distanze({ p, tutti }: { p: Possedimento; tutti: Possedimento[] }) {
  const [righe, setRighe] = useState<Distanza[] | null>(null);
  const [mezzi, setMezzi] = useState<Mezzo[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [verso, setVerso] = useState<number | null>(null);
  const [mezzo, setMezzo] = useState<string>("");
  const [nuovoMezzo, setNuovoMezzo] = useState("");
  const [ore, setOre] = useState("");
  const [ritorno, setRitorno] = useState("");
  const { busy, run, toast } = useAzione();
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let vivo = true;
    Promise.all([viaggiApi.distanze(p.id), viaggiApi.mezzi()])
      .then(([d, m]) => { if (!vivo) return; setRighe(d); setMezzi(m); setMezzo((x) => x || (m[0] ? String(m[0].id) : NUOVO)); setErr(null); })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [p.id, nonce]);

  const altri = tutti.filter((x) => x.id !== p.id).sort((a, b) => a.nome.localeCompare(b.nome, "it"));
  const h = numero(ore), r = ritorno.trim() ? numero(ritorno) : null;
  const guasto = verso == null ? "Scegli dove si va." : mezzo === NUOVO && !nuovoMezzo.trim() ? "Scrivi il nome del mezzo."
    : h == null || h <= 0 ? "Le ore sono un numero maggiore di zero." : ritorno.trim() && (r == null || r <= 0) ? "Le ore del ritorno sono un numero maggiore di zero (o vuote: le stesse)." : "";

  async function salva() {
    if (guasto || verso == null || h == null) return;
    const ok = await run(async () => {
      const mid = mezzo === NUOVO ? (await viaggiApi.creaMezzo(nuovoMezzo.trim())).id : Number(mezzo);
      await viaggiApi.scrivi({ da_id: p.id, a_id: verso, mezzo_id: mid, ore: h });
      if (r != null && r !== h) await viaggiApi.scrivi({ da_id: verso, a_id: p.id, mezzo_id: mid, ore: r });
      return mid;
    });
    if (ok) {
      toast("REGNI", ["Distanza scritta."]);
      setOre(""); setRitorno(""); setNuovoMezzo(""); setMezzo(String(ok)); setNonce((x) => x + 1);
    }
  }

  async function togli(d: Distanza) {
    const ok = await run(async () => { await viaggiApi.elimina(d.id); return true; });
    if (ok) { toast("REGNI", ["Distanza tolta."]); setNonce((x) => x + 1); }
  }

  return (
    <Win title="Distanze" className="mi-sez" right={<span className="chip muted" title="In ore per mezzo di viaggio, facoltative: «Il tempo passa» le propone per un viaggio (D510). Una riga vale anche al ritorno, finché non scrivi il ritorno">facoltative</span>}>
      <InlineError message={err} />
      {!righe ? (!err && <Loading />) : (
        <div className="stack" style={{ gap: 6 }}>
          {righe.length === 0 ? <p className="small muted">Nessuna distanza scritta.</p> : (
            <ul className="rg-righe scroll-y">
              {righe.map((d) => (
                <Riga key={d.id} titolo={`${d.da.nome} → ${d.a.nome}`}
                  sotto={`${d.mezzo.nome} · ${n(d.ore)} h${d.ritorno_scritto ? "" : " (anche al ritorno)"}`}
                  dettaglio={[`${d.da.nome} → ${d.a.nome}, ${d.mezzo.nome.toLowerCase()}: ${n(d.ore)} ore`,
                    d.ritorno_scritto ? `Il ritorno ha la sua riga: ${n(d.ritorno)} ore` : "Vale anche al ritorno", d.nota].filter(Boolean).join("\n")}
                ><button type="button" className="btn ghost icon" aria-label="Togli" title="Togli questa riga" disabled={busy} onClick={() => togli(d)}>✕</button></Riga>
              ))}
            </ul>
          )}
          <div className="row" style={{ flexWrap: "wrap", gap: 6, alignItems: "flex-end" }}>
            <label className="cl-campo"><span className="small muted">Verso</span>
              <select className="input" value={verso ?? ""} disabled={busy} onChange={(e) => setVerso(e.target.value ? Number(e.target.value) : null)}>
                <option value="">—</option>
                {altri.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
              </select></label>
            <label className="cl-campo"><span className="small muted">Con</span>
              <select className="input" value={mezzo} disabled={busy} onChange={(e) => setMezzo(e.target.value)}>
                {mezzi.map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}
                <option value={NUOVO}>Nuovo mezzo…</option>
              </select></label>
            {mezzo === NUOVO && (
              <label className="cl-campo"><span className="small muted">Nome del mezzo</span>
                <input className="input" value={nuovoMezzo} maxLength={60} disabled={busy} placeholder="In nave" onChange={(e) => setNuovoMezzo(e.target.value)} /></label>
            )}
            <label className="cl-campo"><span className="small muted">Ore</span>
              <input className="input num" inputMode="decimal" value={ore} disabled={busy} onChange={(e) => setOre(e.target.value)} /></label>
            <label className="cl-campo" title="Vuote: le stesse dell'andata"><span className="small muted">Ritorno</span>
              <input className="input num" inputMode="decimal" value={ritorno} disabled={busy} placeholder="uguale" onChange={(e) => setRitorno(e.target.value)} /></label>
            <button type="button" className="btn primary" disabled={busy || !!guasto} title={guasto || undefined} onClick={salva}>Scrivi</button>
          </div>
        </div>
      )}
    </Win>
  );
}
