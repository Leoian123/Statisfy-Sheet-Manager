/* La sezione Economia (D605, D609, D612, D613; A011 §6): fuori dalla plancia, con cinque viste.
   - Scambio: scegli la controparte, componi «Dai» e «Ricevi», leggi il prezzo riga per riga, esegui o proponi.
   - Registro: gli scambi avvenuti (il Master tutti, ciascuno i suoi), con «Annulla» quando si può.
   - Scadenze: i pagamenti che ricorrono o scadono (paghe, debiti, tributi, affitti), con gli arretrati (D612, D624).
   - Guadagno: le voci del guadagno di un portatore, e da quali scambi vengono (D610).
   - Mondo (solo il Master): il mercato che si muove (D607), luogo per luogo e categoria per categoria.
   Che cosa si può fare lo decide il server. */
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { ScambioContrario } from "../api/economia";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { Guadagno } from "../components/economia/Guadagno";
import { Mondo } from "../components/economia/Mondo";
import { Registro } from "../components/economia/Registro";
import { Scadenze } from "../components/economia/Scadenze";
import { Scambio, type Precompilato } from "../components/economia/Scambio";
import { Tabs, type TabDef } from "../components/Tabs";
import { Win } from "../components/Win";
import { useCurrentCharId } from "../layout/AppShell";
import { daContrario } from "../lib/economia";
import "../styles/offerte.css";
import "../styles/economia.css";

type Vista = "scambio" | "registro" | "scadenze" | "guadagno" | "mondo";
const VISTE: TabDef<Vista>[] = [{ key: "scambio", label: "Scambio" }, { key: "registro", label: "Registro" }, { key: "scadenze", label: "Scadenze" }, { key: "guadagno", label: "Guadagno" }];
const MONDO: TabDef<Vista> = { key: "mondo", label: "Mondo" };

export function Economia() {
  const { user } = useAuth();
  const { chars } = useAppData();
  const [params, setParams] = useSearchParams();
  const master = user?.role === "master";
  const corrente = useCurrentCharId();
  const miei = useMemo(() => (chars ?? []).filter((c) => c.owner_id === user?.id), [chars, user?.id]);
  const [scelto, setScelto] = useState<number | null>(null);
  const pgId = master ? null : (scelto ?? (miei.some((c) => c.id === corrente) ? corrente : miei[0]?.id ?? null));
  const chiesta = params.get("vista");
  const vista: Vista = chiesta === "mondo" ? (master ? "mondo" : "scambio") : VISTE.find((v) => v.key === chiesta)?.key ?? "scambio";
  const [pre, setPre] = useState<Precompilato | null>(null);
  const [giro, setGiro] = useState(0);

  const vai = (v: Vista) => { const p = new URLSearchParams(params); p.set("vista", v); setParams(p, { replace: true }); };
  const contrario = (c: ScambioContrario) => { setPre(daContrario(c)); vai("scambio"); };

  return (
    <div className="ec-root">
      <Win title="Economia" right={!master && miei.length > 1 ? (
        <select className="input ec-pg" aria-label="Con quale personaggio" value={pgId ?? ""} onChange={(e) => setScelto(Number(e.target.value))}>
          {miei.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>) : undefined}>
        <Tabs tabs={master ? [...VISTE, MONDO] : VISTE} active={vista} onChange={vai} label="Viste dell'economia">
          {vista === "mondo" ? <Mondo /> : vista === "scambio"
            ? <Scambio key={pgId ?? "master"} pgId={pgId} pre={pre} onFatto={() => setGiro((x) => x + 1)} />
            : vista === "registro" ? <Registro pgId={pgId} master={!!master} onContrario={contrario} giro={giro} />
              : vista === "guadagno" ? <Guadagno pgId={pgId} master={!!master} />
              : <Scadenze pgId={pgId} master={!!master} onFatto={() => setGiro((x) => x + 1)} />}
        </Tabs>
      </Win>
    </div>
  );
}
