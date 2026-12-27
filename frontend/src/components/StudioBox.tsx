/* D719: ciò che un PG ha aperto e sta studiando, con «Chiudi»; oppure la scelta di che cosa aprire. Lo usano
   l'inventario (`StudioDi`, fuori dagli scontri) e il comando «Studia» dello scontro. */
import { useCallback, useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { oggettiApi } from "../api/oggetti";
import { studioApi, type ApreCorpo, type StudioAperto, type StudioScelte } from "../api/studio";
import { corpoApri, dettaglioAperto, testoAperto } from "../lib/studio";
import { SceltaRicerca, type Opzione } from "./SceltaRicerca";
import { useToast } from "./Toast";

/** Una riga: che cosa è aperto, e il pulsante che lo chiude. */
export function RigaAperto({ a, nome, busy, no, onChiudi }: {
  a: StudioAperto; /** chi lo ha aperto, se non è già chiaro */ nome?: string; busy: boolean; no?: string | null; onChiudi: () => void;
}) {
  return (
    <div className="row" style={{ justifyContent: "space-between", gap: 8 }}>
      <span className="small" title={dettaglioAperto(a)} style={{ minWidth: 0 }}>{nome && <b>{nome}: </b>}{testoAperto(a)}
        {a.trattenuto && <> <span className="chip warn">trattenuto</span></>}</span>
      <button type="button" className="btn ghost tv-mini" disabled={busy || !!no} onClick={onChiudi}
        aria-label={`Chiudi ${a.oggetto}`} title={no ?? "Smette di studiare. Se studiava un'abilità, i punti li propone il programma e li decide il Master"}>Chiudi</button>
    </div>
  );
}

export function StudioBox({ s, master, busy, no, onApri, onChiudi }: {
  s: StudioScelte; master: boolean; busy: boolean;
  /** perché adesso non può aprire o chiudere */
  no?: { apri?: string | null; chiudi?: string | null }; onApri: (c: ApreCorpo) => void; onChiudi: () => void;
}) {
  const [copia, setCopia] = useState("");
  const [altro, setAltro] = useState("");
  const [abilita, setAbilita] = useState("");
  const [catalogo, setCatalogo] = useState<Opzione[] | null>(null);
  const daAltri = copia === "altro";
  useEffect(() => {
    if (!daAltri || catalogo) return;
    let vivo = true;
    oggettiApi.sezione().then((r) => { if (vivo) setCatalogo(r.oggetti.filter((o) => !o.archiviata).map((o) => ({ value: String(o.id), nome: o.nome }))); },
      () => { if (vivo) setCatalogo([]); });
    return () => { vivo = false; };
  }, [daAltri, catalogo]);
  // le copie con lo stesso nome si distinguono dal numero
  const doppi = useMemo(() => new Set(s.copie.filter((c, i) => s.copie.some((d, j) => i !== j && d.nome === c.nome)).map((c) => c.id)), [s.copie]);
  if (s.aperto) return <RigaAperto a={s.aperto} busy={busy} no={no?.chiudi} onChiudi={onChiudi} />;
  const corpo = corpoApri(daAltri ? "" : s.copie.some((c) => String(c.id) === copia) ? copia : "", daAltri ? altro : "", abilita);
  return (
    <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
      <select className="input" style={{ flex: "1 1 150px", minWidth: 0 }} aria-label="Che cosa apre" value={copia} disabled={busy} onChange={(e) => setCopia(e.target.value)}>
        <option value="">{s.copie.length ? "Che cosa apre…" : "Non ha oggetti"}</option>
        {s.copie.map((c) => <option key={c.id} value={c.id}>{c.nome}{doppi.has(c.id) ? ` · n. ${c.id}` : ""}</option>)}
        {master && <option value="altro">Un oggetto non suo…</option>}
      </select>
      {daAltri && <SceltaRicerca opzioni={catalogo ?? []} value={altro} onChange={setAltro} label="Quale oggetto" disabled={busy || !catalogo}
        placeholder={catalogo ? "Cerca un oggetto…" : "Leggo il catalogo…"} />}
      <select className="input" style={{ flex: "1 1 150px", minWidth: 0 }} aria-label="Che cosa studia" value={abilita} disabled={busy} onChange={(e) => setAbilita(e.target.value)}>
        <option value="">Legge e basta</option>
        {s.abilita.map((a) => <option key={a.id} value={a.id}>Studia {a.nome}</option>)}
      </select>
      <button type="button" className="btn tv-mini" disabled={busy || !corpo || !!no?.apri} onClick={() => corpo && onApri(corpo)}
        title={no?.apri ?? "Da adesso il tempo che passa conta come studio, e vale ciò che l'oggetto fa a chi lo studia. Al primo danno il tempo si ferma"}>Apri</button>
    </div>
  );
}

/** Fuori dagli scontri: legge e cambia da sé; `ver` cambia quando cambiano le copie, `onFatto` rilegge la scheda. */
export function StudioDi({ pgId, master, ver, onFatto }: { pgId: number; master: boolean; ver: string; onFatto: () => void }) {
  const toast = useToast();
  const [s, setS] = useState<StudioScelte | null>(null);
  const [busy, setBusy] = useState(false);
  const leggi = useCallback(() => studioApi.leggi(pgId).then(setS, () => setS(null)), [pgId]);
  useEffect(() => { leggi(); }, [leggi, ver]);
  if (!s || (!s.aperto && !s.copie.length && !master)) return null;
  async function fai(fn: () => Promise<StudioScelte & { note: string[] }>, titolo: string) {
    setBusy(true);
    try {
      const r = await fn();
      setS(r); toast("STUDIO", [titolo, ...r.note]); onFatto();
    } catch (e) { toast("STUDIO", [errorText(e)], { bad: true }); } finally { setBusy(false); }
  }
  return (
    <fieldset className="ab-gruppo" title="Un oggetto aperto resta aperto finché non lo si chiude: il tempo che passa conta come studio">
      <legend className="label">Studio</legend>
      <StudioBox s={s} master={master} busy={busy} onApri={(c) => fai(() => studioApi.apri(pgId, c), "Aperto.")}
        onChiudi={() => fai(() => studioApi.chiudi(pgId), "Chiuso.")} />
    </fieldset>
  );
}
