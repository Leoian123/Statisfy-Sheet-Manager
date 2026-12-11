/* Catalogo → Elenchi (solo Master, D535). Gli elenchi del mondo che la Forgia propone: gli ambienti di un incontro, le
   categorie di bottino del profilo di drop, i modi di acquisizione di una skill, i rapporti fra razze. Ogni riga è una
   voce del catalogo, indicata per id: rinominarla non rompe nulla, archiviarla la toglie dalle scelte nuove. */
import { useEffect, useState, type FormEvent, type KeyboardEvent } from "react";
import { catalogoApi, type ElencoVoce, type SezElenchi, type TipoElenco } from "../../api/catalogo";
import { Attesa, altezza, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { InlineError } from "../../components/Status";
import { Win } from "../../components/Win";
import { nomeTipoVoce } from "../../lib/vocabolari";

/** A che cosa serve ogni elenco (il testo d'aiuto; il nome arriva dal server). */
const SERVE: Partial<Record<TipoElenco, string>> = {
  ambiente: "Dove si svolge un incontro, nella Forgia. Il primo è quello già scelto.",
  categoria_bottino: "Il profilo di drop di un incontro ne pesca tre, una per riga.",
  modo_acquisizione: "Come si acquisisce una skill, nella Forgia. La descrizione è il testo che si legge nella scelta.",
  rapporto_razze: "Il rapporto di una razza con un'altra, nella Forgia.",
};

export function Elenchi() {
  const { dati, errore, busy, error, fai } = useSezione(catalogoApi.elenchi);
  if (!dati) return <Attesa titolo="Elenchi" errore={errore} pronto={false} />;
  return (
    <div className="stack">
      <InlineError message={error} />
      {dati.tipi.map((t) => <Blocco key={t} tipo={t} voci={dati.voci.filter((v) => v.tipo === t)} busy={busy} fai={fai} />)}
    </div>
  );
}

function Blocco({ tipo, voci, busy, fai }: { tipo: TipoElenco; voci: ElencoVoce[]; busy: boolean; fai: Fai<SezElenchi> }) {
  const [nome, setNome] = useState("");
  async function aggiungi(e: FormEvent) {
    e.preventDefault();
    if (nome.trim() && await fai(() => catalogoApi.creaInElenco(tipo, { nome: nome.trim() }))) setNome("");
  }
  const titolo = nomeTipoVoce(tipo);
  return (
    <Win title={titolo} right={<span className="small muted">{voci.filter((v) => !v.archiviata).length} in uso</span>}>
      {SERVE[tipo] && <p className="hint">{SERVE[tipo]}</p>}
      <ul className="ab-cat scroll-y" style={altezza("min(50vh, 420px)")}>
        {voci.map((v, i) => <Riga key={v.id} v={v} prima={i === 0} ultima={i === voci.length - 1} busy={busy} fai={fai} />)}
      </ul>
      <form className="ab-nuova" onSubmit={aggiungi}>
        <input className="input" value={nome} maxLength={120} placeholder="Voce nuova" aria-label={`${titolo}: nome della voce nuova`} onChange={(e) => setNome(e.target.value)} />
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Aggiungi</button>
      </form>
    </Win>
  );
}

function Riga({ v, prima, ultima, busy, fai }: { v: ElencoVoce; prima: boolean; ultima: boolean; busy: boolean; fai: Fai<SezElenchi> }) {
  const [nome, setNome] = useState(v.nome);
  const [descr, setDescr] = useState(v.descrizione);
  useEffect(() => { setNome(v.nome); setDescr(v.descrizione); }, [v.nome, v.descrizione]);
  async function rinomina() {
    const n = nome.trim();
    if (!n || n === v.nome) { setNome(v.nome); return; }
    if (!await fai(() => catalogoApi.modificaInElenco(v.id, { nome: n }))) setNome(v.nome);
  }
  async function descrivi() {
    const t = descr.trim();
    if (t === v.descrizione) { setDescr(t); return; }
    if (!await fai(() => catalogoApi.modificaInElenco(v.id, { descrizione: t || null }))) setDescr(v.descrizione);
  }
  const invio = (e: KeyboardEvent<HTMLInputElement>) => { if (e.key === "Enter") { e.preventDefault(); e.currentTarget.blur(); } };
  return (
    <li className={`ab-cat-r${v.archiviata ? " archiviata" : ""}`}>
      <input className="input ab-cat-nome" value={nome} maxLength={120} disabled={busy} aria-label={`Nome di ${v.nome}`} title="Clicca per rinominare: chi la indica la segue"
        onChange={(e) => setNome(e.target.value)} onBlur={rinomina} onKeyDown={invio} />
      <input className="input ab-cat-alias small" value={descr} maxLength={4000} disabled={busy} placeholder="descrizione" aria-label={`Descrizione di ${v.nome}`} title={descr || "Descrizione"}
        onChange={(e) => setDescr(e.target.value)} onBlur={descrivi} onKeyDown={invio} />
      <button className="btn ghost icon" type="button" disabled={busy || prima} aria-label={`Sposta ${v.nome} più su`} title="Più su" onClick={() => fai(() => catalogoApi.modificaInElenco(v.id, { sposta: -1 }))}>↑</button>
      <button className="btn ghost icon" type="button" disabled={busy || ultima} aria-label={`Sposta ${v.nome} più giù`} title="Più giù" onClick={() => fai(() => catalogoApi.modificaInElenco(v.id, { sposta: 1 }))}>↓</button>
      <button className="btn ghost icon" type="button" disabled={busy} aria-pressed={v.archiviata} aria-label={v.archiviata ? `Riporta ${v.nome} fra le scelte` : `Archivia ${v.nome}`}
        title={v.archiviata ? "Archiviata: clicca per rimetterla fra le scelte" : "Archivia: non si propone più, chi la indica la conserva"}
        onClick={() => fai(() => catalogoApi.modificaInElenco(v.id, { archiviata: !v.archiviata }))}>{v.archiviata ? "◌" : "◉"}</button>
    </li>
  );
}
