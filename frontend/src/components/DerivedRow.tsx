import { useEffect, useState } from "react";
import type { Derived, IstanzaOggetto } from "../api/types";
import { cosaConta } from "../lib/cosaConta";
import { fmt } from "../lib/format";
import { contributiCambiati, eModificato, righeSpiegazione, rigaTetto } from "../lib/modificatori";
import { TipRow } from "./TipRow";

/** Derivata compatta: etichetta e valore; formula, calcolo, bonus, nota e fonte nel tooltip. D113 §5: ogni riga porta
 *  i termini della formula (`contributi`); quelli che un modificatore ha cambiato si leggono nel tooltip. */
export function DerivedRow({ d }: { d: Derived }) {
  const boosted = !!d.bonus;
  const mod = eModificato(d.modificatori);
  const contributi = contributiCambiati(d.contributi);
  return (
    <TipRow
      className="drow"
      tip={
        <>
          <span className="label">Formula</span>
          <span className="mono">{d.formula}</span>
          <span className="mono muted">= {d.explain} = {fmt(d.base, d.fmt)}</span>
          {boosted && (
            <span>
              Bonus oggetti: <b className="num gold-t">{d.bonus > 0 ? "+" : ""}{fmt(d.bonus, d.fmt)}</b> → <b className="num gold-t">{fmt(d.value, d.fmt)}</b>
            </span>
          )}
          {contributi.length > 0 && <>
            <span className="label">Contributi</span>
            {contributi.map((t) => <span className="mono tmod" key={t}>{t}</span>)}
          </>}
          {mod && <>
            <span className="label">Modificatori</span>
            {righeSpiegazione(d.modificatori).map((r) => <span className={`tmod${r.scartato ? " scartato" : ""}`} key={r.testo}>{r.testo}</span>)}
            <span>→ <b className="num mod-t">{fmt(d.value, d.fmt)}</b></span>
          </>}
          {d.tetto
            ? <span className={d.tetto.tagliato ? "warn-t" : "muted"}>{rigaTetto(d.tetto, (n) => fmt(n, d.fmt))}</span>
            : d.cap != null && <span className="muted">Massimo: {fmt(d.cap, d.fmt)}</span>}
          {d.note && <span>{d.note}</span>}
          <span className="muted">Fonte: {d.src}</span>
          {d.disputed && <span className="warn-t">Formula non concordata fra le schede: da decidere.</span>}
        </>
      }
    >
      <span className="dlabel">
        {d.label}
        {d.disputed && <span className="dot warn" aria-hidden="true" />}
        {boosted && <span className="dot gold" aria-hidden="true" />}
        {mod && <span className="dot mod" aria-label="modificata da un effetto in corso (uno status) o da un effetto permanente (un'abilità passiva, di qualunque fonte)" />}
      </span>
      <span className={`dval num${mod ? " mod-t" : boosted ? " gold-t" : ""}`}>{fmt(d.value, d.fmt)}</span>
    </TipRow>
  );
}

export function DerivedLegend({ list }: { list: Derived[] }) {
  return (
    <div className="row xs muted legend">
      <span><span className="dot gold" /> include bonus oggetti</span>
      {list.some((x) => eModificato(x.modificatori)) && <span><span className="dot mod" /> cambiata da un effetto in corso (uno status) o permanente (un'abilità passiva)</span>}
      {list.some((x) => x.disputed) && <span><span className="dot warn" /> formula da decidere</span>}
      <span>Passa sopra un valore per vedere il calcolo</span>
    </div>
  );
}

/** Il pulsante «Che cosa conta» e il suo pannello sopra le derivate: per ogni oggetto indossato, i valori che cambia.
 *  Chiuso finché non si preme (risposta dell'autore del 7 dicembre). */
export function CosaConta({ oggetti, derivate }: { oggetti: IstanzaOggetto[]; derivate: Derived[] }) {
  const [aperto, setAperto] = useState(false);
  const righe = cosaConta(oggetti, derivate);
  useEffect(() => {
    if (!aperto) return;
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAperto(false); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [aperto]);
  return (
    <>
      <button type="button" className="btn ghost tv-mini" aria-expanded={aperto} aria-controls="cosa-conta"
              onClick={() => setAperto((x) => !x)}>Che cosa conta</button>
      {aperto && (
        <div className="cosa-conta" id="cosa-conta" role="dialog" aria-label="Che cosa conta di ciò che indossi">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <span className="label">Che cosa conta di ciò che indossi</span>
            <button type="button" className="btn ghost tv-mini" onClick={() => setAperto(false)} aria-label="Chiudi">✕</button>
          </div>
          {righe.length === 0
            ? <p className="small muted">Non indossa nulla.</p>
            : <ul className="small">
                {righe.map((r) => (
                  <li key={r.oggetto}>
                    <b>{r.oggetto}</b>
                    {r.valori.length
                      ? <ul>{r.valori.map((v) => <li key={v} className="mono">{v}</li>)}</ul>
                      : r.usa ? <span className="muted"> — non cambia i valori della scheda: conta quando lo usi (fra le abilità)</span>
                      : <span className="warn-t"> — non entra in nessun valore della scheda</span>}
                  </li>
                ))}
              </ul>}
          <p className="xs muted">I bonus fissi degli oggetti sono nel totale «Bonus oggetti» di ogni valore; gli usi
            (come il colpo di un'arma) sono fra le abilità.</p>
        </div>
      )}
    </>
  );
}
