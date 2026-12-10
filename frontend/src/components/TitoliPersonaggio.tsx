/* I titoli di un personaggio (passo 9; D9, D21, D59). Sopra, i titoli del catalogo che possiede: nome, rarità e, passando
   sopra, la descrizione, ciò che cambia ai numeri (già nel calcolo: colonna «Titoli» e valori derivati) e ciò che
   concede (abilità e status, che compaiono e spariscono con il titolo). Il Master dà un titolo del catalogo e lo toglie.
   Sotto, chiusi, i titoli scritti sulla scheda prima del catalogo: dato di prima, solo da leggere, non contano. */
import { useState } from "react";
import { titoliApi, type TitoloDef, type TitoloPosseduto } from "../api/titoli";
import type { Character } from "../api/types";
import { rarityKey } from "../lib/format";
import { useBusy } from "../lib/useCharacter";
import { bonusDi, bonusTesti, motivoNonDare } from "../lib/titoli";
import { Kv, OgOpts, OgRow, OgTipHead, TipLayer, initials, useOgTip } from "./og";
import { SceltaRicerca } from "./SceltaRicerca";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import { Win } from "./Win";
import { conferma } from "../lib/conferma";

export function TitoliPersonaggio({ c, master, onChange }: { c: Character; master: boolean; onChange: (c: Character) => void }) {
  const toast = useToast();
  const { busy, error, run } = useBusy();
  const { tip, tipId, bind } = useOgTip<number>();
  const [catalogo, setCatalogo] = useState<TitoloDef[] | null>(null);
  const [aperto, setAperto] = useState(false);
  const [scelto, setScelto] = useState<number | null>(null);
  const tipT = tip ? c.titoli.find((t) => t.id === tip.key) : undefined;

  async function apri() {
    setAperto(true);
    const r = await run(() => titoliApi.catalogo());
    if (r) {
      const scelte = r.titoli.filter((t) => !motivoNonDare(t, c.id));
      setCatalogo(r.titoli);
      setScelto(scelte[0]?.id ?? null);
    }
  }
  async function dai() {
    if (scelto == null) return;
    const r = await run(() => titoliApi.dai(c.id, scelto));
    if (!r) return;
    onChange(r.character);
    setAperto(false);
    const t = r.character.titoli.find((x) => x.titolo_id === scelto);
    toast("TITOLO", [`${c.name} riceve il titolo «${t?.nome ?? ""}».`, ...r.note], { gold: true });
  }
  async function togli(t: TitoloPosseduto) {
    if (!await conferma(`Togliere «${t.nome}» a ${c.name}? Smette di valere ciò che concede in modo vincolato; ciò che gli ha consegnato resta, bonus compresi.`)) return;
    const r = await run(() => titoliApi.togli(c.id, t.titolo_id));
    if (!r) return;
    onChange(r.character);
    toast("TITOLO", [`«${t.nome}» tolto a ${c.name}.`, ...r.note]);
  }

  return (
    <div className="og-tab">
      <Win og title="Titoli">
        <div className="og-info">
          <Kv k="Titoli posseduti">{c.titoli.length}</Kv>
        </div>
        <div className="og-list scroll-y">
          {c.titoli.length ? c.titoli.map((t) => (
            <OgRow key={t.id} rarity={rarityKey(t.rarita_nome) || undefined} icon={initials(t.nome)} name={t.nome}
              label={`Titolo ${t.nome}${t.rarita_nome ? `, ${t.rarita_nome}` : ""}`}
              meta={<>{t.rarita_nome || "rarità da definire"}{t.unico ? " · unico" : ""}
                {bonusDi(t.concessioni).length > 0 && <> · <span className="og-good">{bonusDi(t.concessioni).map((m) => m.testo).join(" · ")}</span></>}
                {t.concessioni.length > 0 && <> · concede {t.concessioni.map((x) => x.oggetto).join(", ")}</>}</>}
              tipProps={bind(t.id)} />
          )) : <div className="og-empty">Nessun titolo del catalogo.</div>}
        </div>
        {master && c.titoli.length > 0 && (
          <ul className="tt-togli">
            {c.titoli.map((t) => (
              <li key={t.id} className="row small">
                <span className="spacer">{t.nome}</span>
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli il titolo ${t.nome}`}
                  title="Toglie il titolo: smette di valere ciò che concede in modo vincolato; ciò che ha consegnato resta" onClick={() => togli(t)}>Togli</button>
              </li>
            ))}
          </ul>
        )}
        {master && !aperto && <div className="row"><button type="button" className="btn ghost tv-mini" disabled={busy} onClick={apri}>+ Dai titolo</button></div>}
        {master && aperto && (
          !catalogo ? <p className="small muted">{error ? "" : "Caricamento del catalogo…"}</p> : (
            <div className="row">
              {/* A: si cerca scrivendo; un nome nuovo crea il titolo nel catalogo come abbozzo (D6), poi «Dai» */}
              <SceltaRicerca label="Titolo del catalogo" placeholder="Cerca un titolo…" value={scelto == null ? "" : String(scelto)}
                onChange={(v) => setScelto(v ? Number(v) : null)}
                opzioni={catalogo.filter((t) => !t.archiviata && !motivoNonDare(t, c.id))
                  .map((t) => ({ value: String(t.id), nome: `${t.nome}${t.rarita_nome ? ` (${t.rarita_nome})` : ""}`, alias: [t.nome, ...t.alias], dettaglio: t.descrizione || undefined }))}
                crea={{ etichetta: (t) => `+ Crea il titolo «${t}»`, fai: async (nome) => {
                  const r = await titoliApi.crea({ nome, abbozzo: true });
                  setCatalogo(r.titoli);
                  toast("CATALOGO", [`«${nome}» è nel catalogo come abbozzo: completalo in Mondo → Catalogo → Titoli.`], { gold: true });
                  return r.id != null ? String(r.id) : undefined;
                } }} />
              <button type="button" className="btn primary" disabled={busy || scelto == null} onClick={dai}>Dai</button>
              <button type="button" className="btn ghost" onClick={() => setAperto(false)}>Annulla</button>
            </div>
          )
        )}
        <InlineError message={error} />
        <p className="footnote">Passa sopra un titolo per il dettaglio. I suoi bonus sono già nel calcolo (colonna «Titoli» delle statistiche); le abilità e gli status che concede compaiono e spariscono con il titolo.{master ? " Il catalogo dei titoli è in Mondo → Catalogo → Titoli." : ""}</p>
      </Win>
      {tip && tipT && (
        <TipLayer id={tipId} anchor={tip.el} border={tipT.rarita_nome ? `var(--r-${rarityKey(tipT.rarita_nome)})` : undefined}><TitoloTip t={tipT} /></TipLayer>
      )}
    </div>
  );
}

function TitoloTip({ t }: { t: TitoloPosseduto }) {
  const rk = rarityKey(t.rarita_nome);
  return (
    <>
      <OgTipHead name={t.nome} rarity={rk || undefined} />
      <Kv k="Rarità"><span data-rarity={rk || undefined}>{t.rarita_nome || "non definita"}</span></Kv>
      <Kv k="Tipo">Titolo{t.unico ? " unico" : ""}{t.archiviato ? " (archiviato)" : ""}</Kv>
      {t.descrizione && <OgOpts lines={[t.descrizione]} />}
      <div className="og-sep">Ai numeri</div>
      {bonusDi(t.concessioni).length ? <OgOpts lines={bonusTesti(t.concessioni)} /> : <span className="muted">Niente.</span>}
      {t.concessioni.length > 0 && <><div className="og-sep">Concede</div><OgOpts lines={t.concessioni.map((x) => x.testo)} /></>}
    </>
  );
}
