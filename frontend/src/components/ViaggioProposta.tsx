/* «Il tempo passa» · le ore di un viaggio (D510): da un possedimento a un altro con un mezzo, le ore scritte fra le
   distanze diventano una proposta per «Quanto». Solo una proposta: il Master la cambia. Si apre a richiesta, così la
   finestra resta su poche righe e i dati si leggono solo se servono. */
import { useEffect, useState } from "react";
import { errorText } from "../api/client";
import { regniApi } from "../api/regni";
import { viaggiApi, type Mezzo } from "../api/viaggi";
import { n } from "../lib/format";
import { InlineError } from "./Status";

export function ViaggioProposta({ onOre, disabled }: { onOre: (ore: number) => void; disabled?: boolean }) {
  const [aperto, setAperto] = useState(false);
  const [luoghi, setLuoghi] = useState<{ id: number; nome: string }[] | null>(null);
  const [mezzi, setMezzi] = useState<Mezzo[]>([]);
  const [da, setDa] = useState<number | null>(null);
  const [a, setA] = useState<number | null>(null);
  const [mezzo, setMezzo] = useState<number | null>(null);
  const [nota, setNota] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!aperto || luoghi) return;
    let vivo = true;
    Promise.all([regniApi.possedimenti(), viaggiApi.mezzi()])
      .then(([p, m]) => {
        if (!vivo) return;
        setLuoghi(p.map((x) => ({ id: x.id, nome: x.nome })).sort((x, y) => x.nome.localeCompare(y.nome, "it")));
        setMezzi(m); setMezzo(m[0]?.id ?? null);
      })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [aperto, luoghi]);

  async function proponi() {
    if (da == null || a == null || mezzo == null) return;
    setErr(null); setNota(null);
    try {
      const p = await viaggiApi.proposta(da, a, mezzo);
      if (p.ore == null) { setNota(`Nessuna distanza scritta fra ${p.da.nome} e ${p.a.nome} ${p.mezzo.nome.toLowerCase()}: scrivila nella scheda del possedimento.`); return; }
      onOre(p.ore);
      setNota(`${p.da.nome} → ${p.a.nome}, ${p.mezzo.nome.toLowerCase()}: ${n(p.ore)} ore${p.diretta ? "" : " (dalla riga del ritorno)"}. Puoi cambiarle.`);
    } catch (e) { setErr(errorText(e)); }
  }

  if (!aperto) {
    return (
      <div>
        <button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => setAperto(true)}
          title="Le ore di un viaggio fra due possedimenti, dalle distanze scritte: una proposta per «Quanto»">Ore di un viaggio…</button>
      </div>
    );
  }
  const sel = (v: number | null, set: (x: number | null) => void, label: string) => (
    <div className="field">
      <label className="label">{label}</label>
      <select className="input" aria-label={label} value={v ?? ""} disabled={disabled || !luoghi} onChange={(e) => set(e.target.value ? Number(e.target.value) : null)}>
        <option value="">—</option>
        {(luoghi ?? []).map((l) => <option key={l.id} value={l.id}>{l.nome}</option>)}
      </select>
    </div>
  );
  return (
    <div className="stack" style={{ gap: 4 }}>
      <div className="ms-tempo-row" role="group" aria-label="Ore di un viaggio">
        {sel(da, setDa, "Da")}
        {sel(a, setA, "A")}
        <div className="field">
          <label className="label" htmlFor="ms-tempo-mezzo">Con</label>
          <select className="input" id="ms-tempo-mezzo" value={mezzo ?? ""} disabled={disabled || !mezzi.length} onChange={(e) => setMezzo(Number(e.target.value))}>
            {mezzi.map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}
          </select>
        </div>
        <button type="button" className="btn ghost" disabled={disabled || da == null || a == null || mezzo == null || da === a} onClick={proponi}
          title="Mette in «Quanto» le ore scritte per questo viaggio (in ore)">Proponi le ore</button>
        <button type="button" className="btn ghost icon" aria-label="Chiudi" title="Chiudi" onClick={() => setAperto(false)}>✕</button>
      </div>
      {nota && <p className="xs muted">{nota}</p>}
      <InlineError message={err} />
    </div>
  );
}
