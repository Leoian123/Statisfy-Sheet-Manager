import type { Contributo } from "../api/modificatori";
import type { Derived } from "../api/types";
import { fmt } from "../lib/format";
import { contributiCambiati, eModificato, righeSpiegazione, rigaTetto } from "../lib/modificatori";
import { TipRow } from "./TipRow";

/** Derivata compatta: etichetta e valore; formula, calcolo, bonus, nota e fonte nel tooltip. D113 §5: ogni riga porta
 *  i termini della formula (`contributi`); quelli che un modificatore ha cambiato si leggono nel tooltip. */
export function DerivedRow({ d }: { d: Derived & { contributi?: Contributo[] } }) {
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
