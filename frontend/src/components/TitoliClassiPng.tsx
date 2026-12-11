/* D282: anche un PNG ha titoli e classi, come devozioni e talenti. Nella schermata dell'archivio dei PNG, accanto alla
   devozione: i titoli che possiede e le classi che ha acquisito (l'ultima è l'attuale), con «Dai» e «Togli». Ciò che
   danno ai numeri e ciò che concedono lo calcola il server, come per un PG; qui il dettaglio è nel tooltip. */
import { useState } from "react";
import { classiApi, type ClasseDef, type ClassePosseduta } from "../api/classi";
import { titoliApi, type TitoloDef, type TitoloPosseduto } from "../api/titoli";
import type { EsemplareFonti, EsitoEsemplare } from "../api/famigli";
import type { Npc } from "../api/types";
import type { TipoPossessore } from "../lib/portatori";
import { useBusy } from "../lib/useCharacter";
import { motivoNonDare } from "../lib/titoli";
import { SceltaRicerca } from "./SceltaRicerca";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import { conferma } from "../lib/conferma";

const AIUTO = "Come per un PG: ciò che concede in modo vincolato vale finché lo possiede; il resto gli viene consegnato una volta, e resta suo.";

function tip(x: { nome: string; descrizione: string; rarita_nome: string; concessioni: { testo: string }[] }): string {
  return [x.nome, x.descrizione, x.rarita_nome ? `Rarità: ${x.rarita_nome}` : "",
    x.concessioni.length ? `Concede: ${x.concessioni.map((c) => c.testo).join(" · ")}` : ""].filter(Boolean).join("\n");
}

interface Chi { id: number; name: string; titoli: TitoloPosseduto[]; classi: ClassePosseduta[] }
interface Esito { chi: Chi; note: string[] }
interface Operazioni {
  daiTitolo: (id: number) => Promise<Esito>; togliTitolo: (id: number) => Promise<Esito>;
  daiClasse: (q: { id: number } | { nome: string }) => Promise<Esito & { creata?: boolean }>; togliClasse: (id: number) => Promise<Esito>;
}

const pngChi = (n: Npc): Chi => ({ id: n.id, name: n.name, titoli: n.titoli ?? [], classi: n.classi ?? [] });

/** I titoli e le classi di un PNG, nella schermata dell'archivio. */
export function TitoliClassiPng({ npc, onChange }: { npc: Npc; onChange: (n: Npc) => void }) {
  async function esito<T extends { npc: Npc; note: string[] }>(p: Promise<T>) {
    const r = await p;
    onChange(r.npc);
    return { ...r, chi: pngChi(r.npc) };
  }
  return <TitoliClassi tipo="png" npc={pngChi(npc)} op={{
    daiTitolo: (id) => esito(titoliApi.daiPng(npc.id, id)), togliTitolo: (id) => esito(titoliApi.togliPng(npc.id, id)),
    daiClasse: (q) => esito(classiApi.daiPng(npc.id, q)), togliClasse: (id) => esito(classiApi.togliPng(npc.id, id)),
  }} />;
}

/** D522: lo stesso per un esemplare di creatura, nel pannello del pet. */
export function TitoliClassiEsemplare({ e, onChange }: { e: EsemplareFonti; onChange: (e: EsemplareFonti) => void }) {
  const chi = (x: EsemplareFonti): Chi => ({ id: x.id, name: x.nome, titoli: x.titoli, classi: x.classi });
  async function esito(p: Promise<EsitoEsemplare>) {
    const r = await p;
    onChange(r.creatura);
    return { ...r, chi: chi(r.creatura) };
  }
  return <TitoliClassi tipo="creatura" npc={chi(e)} op={{
    daiTitolo: (id) => esito(titoliApi.daiEsemplare(e.id, id)), togliTitolo: (id) => esito(titoliApi.togliEsemplare(e.id, id)),
    daiClasse: (q) => esito(classiApi.daiEsemplare(e.id, q)), togliClasse: (id) => esito(classiApi.togliEsemplare(e.id, id)),
  }} />;
}

function TitoliClassi({ tipo, npc, op }: { tipo: TipoPossessore; npc: Chi; op: Operazioni }) {
  const toast = useToast();
  const { busy, error, run } = useBusy();
  const [titoli, setTitoli] = useState<TitoloDef[] | null>(null);
  const [classi, setClassi] = useState<ClasseDef[] | null>(null);
  const [aperto, setAperto] = useState<"titolo" | "classe" | null>(null);
  const [scelto, setScelto] = useState("");
  const suoiT: TitoloPosseduto[] = npc.titoli;
  const suoiK: ClassePosseduta[] = npc.classi;

  async function apri(cosa: "titolo" | "classe") {
    setAperto(cosa);
    setScelto("");
    if (cosa === "titolo" && !titoli) { const r = await run(() => titoliApi.catalogo()); if (r) setTitoli(r.titoli); }
    if (cosa === "classe" && !classi) { const r = await run(() => classiApi.catalogo()); if (r) setClassi(r.classi); }
  }
  async function dai() {
    if (!scelto) return;
    const id = Number(scelto);
    const r = await run(() => (aperto === "titolo" ? op.daiTitolo(id) : op.daiClasse({ id })));
    if (!r) return;
    const nome = aperto === "titolo" ? titoli?.find((t) => t.id === id)?.nome : classi?.find((k) => k.id === id)?.nome;
    toast(aperto === "titolo" ? "TITOLO" : "CLASSE", [`${npc.name} riceve «${nome ?? ""}».`, ...r.note], { gold: true });
    setAperto(null);
    setTitoli(null);  // i possessori cambiano: il catalogo si rilegge alla prossima apertura
  }
  async function togliTitolo(t: TitoloPosseduto) {
    if (!await conferma(`Togliere «${t.nome}» a ${npc.name}? Smette di valere ciò che concede in modo vincolato; ciò che gli ha consegnato resta.`)) return;
    const r = await run(() => op.togliTitolo(t.titolo_id));
    if (r) { setTitoli(null); toast("TITOLO", [`«${t.nome}» tolto a ${npc.name}.`, ...r.note]); }
  }
  async function togliClasse(k: ClassePosseduta) {
    if (!await conferma(`Togliere la classe «${k.nome}» a ${npc.name}? L'attuale torna la precedente; ciò che gli ha consegnato resta.`)) return;
    const r = await run(() => op.togliClasse(k.classe_id));
    if (r) { toast("CLASSE", [`«${k.nome}» tolta a ${npc.name}.`, ...r.note]); }
  }

  const sceltaTitoli = (titoli ?? []).filter((t) => !t.archiviata);
  const sceltaClassi = (classi ?? []).filter((k) => !k.archiviata && !suoiK.some((x) => x.classe_id === k.id));
  return (
    <div className="ms-block" title={AIUTO}>
      <span className="label">Titoli e classi</span>
      <ul className="tt-togli">
        {suoiT.map((t) => (
          <li key={`t${t.id}`} className="row small" title={tip(t)}>
            <span className="spacer">Titolo «{t.nome}»{t.unico ? " · unico" : ""}</span>
            <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli il titolo ${t.nome}`} onClick={() => togliTitolo(t)}>Togli</button>
          </li>
        ))}
        {suoiK.map((k) => (
          <li key={`k${k.id}`} className="row small" title={tip(k)}>
            <span className="spacer">Classe «{k.nome}»{k.attuale ? " · attuale" : ""} · dal livello {k.livello_ottenuta}</span>
            <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli la classe ${k.nome}`} onClick={() => togliClasse(k)}>Togli</button>
          </li>
        ))}
        {!suoiT.length && !suoiK.length && <li className="small muted">Nessun titolo, nessuna classe.</li>}
      </ul>
      {aperto == null ? (
        <div className="row">
          <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("titolo")}>+ Dai titolo</button>
          <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("classe")}>+ Dai classe</button>
        </div>
      ) : (
        <div className="row">
          {/* A: si cerca scrivendo; un nome nuovo crea il titolo (abbozzo) o dà subito una classe nuova (abbozzo, D6) */}
          <SceltaRicerca label={aperto === "titolo" ? "Titolo del catalogo" : "Classe del catalogo"} disabled={busy} value={scelto} onChange={setScelto}
            placeholder={aperto === "titolo" ? "Cerca un titolo…" : "Cerca una classe…"}
            opzioni={aperto === "titolo"
              ? sceltaTitoli.filter((t) => !motivoNonDare(t, npc.id, tipo)).map((t) => ({ value: String(t.id), nome: t.nome, alias: t.alias, dettaglio: t.descrizione || undefined }))
              : sceltaClassi.map((k) => ({ value: String(k.id), nome: `${k.nome}${k.madre ? ` (da ${k.madre})` : ""}`, alias: [k.nome, ...k.alias], dettaglio: k.descrizione || undefined }))}
            crea={aperto === "titolo"
              ? { etichetta: (t) => `+ Crea il titolo «${t}»`, fai: async (nome) => {
                  const r = await titoliApi.crea({ nome, abbozzo: true });
                  setTitoli(r.titoli);
                  toast("CATALOGO", [`«${nome}» è nel catalogo come abbozzo: completalo in Mondo → Catalogo → Titoli.`], { gold: true });
                  return r.id != null ? String(r.id) : undefined;
                } }
              : { etichetta: (t) => `+ Dai la classe nuova «${t}»`, fai: async (nome) => {
                  const r = await op.daiClasse({ nome });
                  toast("CLASSE", [`${npc.name} riceve «${nome}».`, ...(r.creata ? [`«${nome}» è nata adesso nel catalogo, come abbozzo: completala in Mondo → Catalogo → Classi.`] : []), ...r.note], { gold: true });
                  setAperto(null); setClassi(null);
                  return undefined;
                } }} />
          <button type="button" className="btn primary tv-mini" disabled={busy || !scelto} onClick={dai}>Dai</button>
          <button type="button" className="btn ghost tv-mini" onClick={() => setAperto(null)}>Annulla</button>
        </div>
      )}
      <InlineError message={error} />
    </div>
  );
}
