/* Mondo → Visione (solo Master, D354 passo 5): tutte le visioni scritte (il Master rivela o nega),
   da filtrare per chi guarda, per tipo di dato o per testo, da togliere; a destra il modulo per scriverne una nuova e
   «Perché vede così?». Lo stesso modulo si apre con «Rivela a…» accanto a PNG, combattenti, legami, missioni e
   relazioni. Le regole (fonti, gradi, chi è parte) le decide il server (app/visione.py). */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../api/client";
import { nomeTipoDato, nomeTipoOss, visioneApi, type TipoDatoVisione, type Visione as RigaV } from "../api/visione";
import { InlineError, Loading } from "../components/Status";
import { ModuloVisione, RigheVisione, rigaVisione, useScelte } from "../components/visione/RivelaA";
import { Win } from "../components/Win";
import "../styles/visione.css";

export function Visione() {
  const [nonce, setNonce] = useState(0);
  const { scelte, errore } = useScelte(nonce);
  const [righe, setRighe] = useState<RigaV[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [chi, setChi] = useState("");
  const [tipo, setTipo] = useState("");
  const [q, setQ] = useState("");

  useEffect(() => {
    visioneApi.elenco().then((r) => { setRighe(r.visioni); setErr(null); }, (e) => setErr(errorText(e)));
  }, [nonce]);

  const visibili = useMemo(() => {
    const t = q.trim().toLowerCase();
    return (righe ?? []).filter((v) => (!chi || `${v.osservatore.tipo}:${v.osservatore.id}` === chi)
      && (!tipo || v.dato.tipo === tipo) && (!t || `${rigaVisione(v)} ${v.nota}`.toLowerCase().includes(t)));
  }, [righe, chi, tipo, q]);
  const osservatori = useMemo(() => {
    const m = new Map<string, string>();
    (righe ?? []).forEach((v) => m.set(`${v.osservatore.tipo}:${v.osservatore.id}`, `${v.osservatore.nome} (${nomeTipoOss(v.osservatore.tipo)})`));
    return [...m.entries()].sort((a, b) => a[1].localeCompare(b[1]));
  }, [righe]);
  const tipi = useMemo(() => [...new Set((righe ?? []).map((v) => v.dato.tipo))], [righe]);

  return (
    <div className="vi-pagina">
      <Win title="Visioni scritte">
        <p className="hint">Chi vede che cosa oltre a ciò che dicono le regole: i permessi del Master (vincono su tutto, anche quando nascondono). Ciò che si sa da qualcuno sta fra i ricordi. Esserne parte, percepire e la partenza non sono righe: li dice «Perché vede così?».</p>
        <div className="vi-filtri">
          <select className="input" value={chi} onChange={(e) => setChi(e.target.value)} aria-label="Chi guarda">
            <option value="">Chiunque guardi</option>
            {osservatori.map(([k, n]) => <option key={k} value={k}>{n}</option>)}
          </select>
          <select className="input" value={tipo} onChange={(e) => setTipo(e.target.value)} aria-label="Che cosa">
            <option value="">Ogni dato</option>
            {tipi.map((t) => <option key={t} value={t}>{nomeTipoDato(t as TipoDatoVisione)}</option>)}
          </select>
          <input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Cerca…" aria-label="Cerca" />
        </div>
        {err && <InlineError message={err} />}
        {!righe ? !err && <Loading /> : (
          <div className="scroll-y vi-elenco">
            <RigheVisione righe={visibili} onTolta={() => setNonce((n) => n + 1)}
              vuoto={righe.length ? "Nessuna riga con questi filtri." : "Nessuna visione scritta: valgono le regole."} />
          </div>
        )}
      </Win>
      <Win title="Nuovo permesso o notizia">
        {errore && <InlineError message={errore} />}
        {scelte ? <ModuloVisione scelte={scelte} onScritta={() => setNonce((n) => n + 1)} /> : !errore && <Loading />}
      </Win>
    </div>
  );
}
