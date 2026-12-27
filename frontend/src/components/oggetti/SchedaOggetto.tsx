/*
 * La scheda di un oggetto (tavolo simulato del 7 dicembre: lettere, mappa, carte e valore erano solo nel tooltip,
 * che chi gioca da telefono o con l'agente non vede). Variante A, «finestra di sistema»: rarità, categorie, dove sta,
 * ciò che dà, l'uso, i requisiti mancanti, la descrizione, slot, peso, valore e durabilità.
 * «Leggi» apre la descrizione sulla pergamena (variante C): vale per ogni oggetto che ha una descrizione, una lettera
 * come una daga, senza un campo «documento» (scelta del 7 dicembre: la categoria classifica soltanto, D159, D119).
 * D507: la descrizione è il testo che il portatore legge adesso (le parti del testo che legge, dal server). Il Master
 * vede in più tutte le parti, con la condizione, se il portatore le legge e «Rivela a…» per ognuna.
 */
import { useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import type { IstanzaOggetto, SlotDef } from "../../api/types";
import { rarityKey } from "../../lib/format";
import { NOMI_MODO, type ParteLetta } from "../../api/oggettoParti";
import { nomeStatus, quotaRequisitiTesto, requisitiMancantiTesto, slotTesto, testoDurabilita, testoOcculta, testoUso } from "../../lib/oggetti";
import { durataBreve } from "../../lib/missioni";
import { testoPromessa } from "../../lib/opere";
import { RivelaA } from "../visione/RivelaA";
import "../../styles/scheda-oggetto.css";

const nf = (v: number) => (Math.round((Number(v) || 0) * 100) / 100).toLocaleString("it-IT");

function Riga({ k, children }: { k: string; children: ReactNode }) {
  return <div className="so-riga"><span className="so-k">{k}</span><span>{children}</span></div>;
}

/** D507, solo il Master: le parti del testo, ognuna con la condizione, se il portatore la legge e «Rivela a…». */
function PartiDelTesto({ parti, oggetto }: { parti: ParteLetta[]; oggetto: string }) {
  return (
    <section>
      <h4 className="so-sez" title="Si leggono in ordine: una parte letta si aggiunge al testo di prima o lo sostituisce">Parti del testo</h4>
      <ul className="so-lista so-parti">
        {parti.map((p) => (
          <li key={p.id}>
            <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
              <span className={`chip${p.letta ? " good" : ""}`} title={p.perche || undefined}>{p.letta ? "✓ la legge" : "○ non la legge"}</span>
              <span className="xs muted">{p.ordine}. {NOMI_MODO[p.modo]} · {p.condizione}</span>
              <span className="spacer" />
              <RivelaA dato={{ tipo: "parte", id: p.id, nome: `«${oggetto}», parte ${p.ordine}` }} />
            </div>
            <p className="so-descr">{p.testo}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function SchedaOggetto({ x, slot = [], chiudi, azioni }: {
  x: IstanzaOggetto; slot?: SlotDef[]; chiudi: () => void; azioni?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [leggi, setLeggi] = useState(false);
  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);
  const req = requisitiMancantiTesto(x);
  const quota = quotaRequisitiTesto(x);
  const testo = x.descrizione?.trim() ?? "";
  const dove = x.indossata.length ? `Indossato: ${slotTesto([x.indossata], slot)}` : "Nella borsa";
  const effetti = [
    ...(x.concede ?? []),
    ...(x.uso ? [`Uso: ${testoUso(x.uso)}`
      + (x.uso.cariche_istanza ? ` · cariche ${x.uso.cariche_istanza.disponibili}/${x.uso.cariche_istanza.max}` : "")] : []),
  ];
  return createPortal(
    <dialog ref={ref} className="mc-dlg so-dlg" aria-label={`Scheda di «${x.nome}»`}
            onCancel={(e) => { e.preventDefault(); if (leggi) setLeggi(false); else chiudi(); }}>
      <div className="mc-dlgh so-testa">
        <span className="so-tag">[{leggi ? "DOCUMENTO" : "OGGETTO"}]</span>
        <span className="xs muted">Copia n. {x.id}</span>
        <button type="button" className="btn icon ghost" aria-label="Chiudi" onClick={chiudi}>✕</button>
      </div>
      <div className="mc-dlgb so-corpo">
        <h3 className="so-nome" data-rarity={x.rarita ? rarityKey(x.rarita) : undefined}>
          {x.nome}{x.quantita > 1 && <span className="so-q"> ×{x.quantita}</span>}
        </h3>
        {leggi ? (
          <div className="so-pergamena" role="document">{testo}</div>
        ) : (
          <>
            <div className="so-chips">
              {x.rarita_nome && <span className="chip" data-rarity={rarityKey(x.rarita ?? "")}>{x.rarita_nome}</span>}
              {(x.categorie_nomi ?? []).map((c) => <span key={c.id} className="chip">{c.nome}</span>)}
              <span className={`chip${x.indossata.length ? " good" : ""}`}>{x.indossata.length ? "Indossato" : "Nella borsa"}</span>
              {x.archiviato && <span className="chip muted">Archiviato nel catalogo</span>}
            </div>
            {x.opera && x.opera.promesse.length > 0 && (
              <section>
                <h4 className="so-sez" title="La qualità è la più bassa fra le promesse">Com'è fatto{x.opera.qualita ? ` · ${x.opera.qualita.nome}` : ""}</h4>
                <ul className="so-lista">{x.opera.promesse.map((p) => <li key={p.id}>{testoPromessa(p)}</li>)}</ul>
              </section>
            )}
            {effetti.length > 0 && (
              <section>
                <h4 className="so-sez">Effetti</h4>
                <ul className="so-lista">{effetti.map((t, i) => <li key={i}>{t}</li>)}</ul>
              </section>
            )}
            {x.status && x.status.length > 0 && (
              <section>
                <h4 className="so-sez" title="Gli status messi su questa copia sola: le altre copie non li hanno">Su questa copia</h4>
                <ul className="so-lista">{x.status.map((s) => (
                  <li key={s.id}>{nomeStatus(s)}{s.durata_s != null ? ` · ancora ${durataBreve(s.durata_s)}` : ""}{s.occulta !== undefined && <span className="xs muted"> · {testoOcculta(s)}</span>}
                    {s.descrizione && <p className="so-descr">{s.descrizione}</p>}</li>
                ))}</ul>
              </section>
            )}
            {testo && (
              <section>
                <h4 className="so-sez" title={x.parti ? "Il testo che il portatore legge adesso (D507)" : undefined}>
                  {x.parti ? "Ciò che legge adesso" : "Descrizione"}
                </h4>
                <p className="so-descr">{testo}</p>
              </section>
            )}
            {x.parti && x.parti.length > 0 && <PartiDelTesto parti={x.parti} oggetto={x.nome} />}
            {(req || quota) && (
              <section>
                <h4 className="so-sez">Requisiti</h4>
                {req && <p className="so-req">{x.indossata.length ? "Non li raggiunge più: se lo toglie, non può rimetterlo" : "Non si può ancora equipaggiare"}: {req}</p>}
                {quota && <p className="small muted">{quota}</p>}
              </section>
            )}
            <section className="so-piede">
              <Riga k="Dove">{dove}</Riga>
              {x.opera?.base && x.opera.base !== x.nome && <Riga k="Nato da">{x.opera.base}</Riga>}
              {x.slot && x.slot.length > 0 && <Riga k="Si indossa">{slotTesto(x.slot, slot)}</Riga>}
              <Riga k="Peso">{x.peso != null ? `${nf(x.peso)} kg` : "non noto"}</Riga>
              <Riga k="Valore">{x.valore != null ? `${nf(x.valore)} corone` : "non noto"}</Riga>
              {testoDurabilita(x) && <Riga k="Durabilità">{x.rotta ? <span className="bad">{testoDurabilita(x)}</span> : testoDurabilita(x)}</Riga>}
            </section>
          </>
        )}
      </div>
      <div className="row mc-dlgf">
        {testo && (leggi
          ? <button type="button" className="btn" onClick={() => setLeggi(false)}>Torna alla scheda</button>
          : <button type="button" className="btn primary" onClick={() => setLeggi(true)}>Leggi</button>)}
        {!leggi && azioni}
        <button type="button" className="btn" onClick={chiudi}>Chiudi</button>
      </div>
    </dialog>,
    document.body,
  );
}
