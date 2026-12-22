/* Catalogo → Guadagno (solo Master, D610, D632). Una voce del guadagno dice che cosa sommare del registro degli scambi di
   un portatore (incassato, speso, ricevuto…) e su quale periodo. Il programma sa solo sommare: che cosa sia «il guadagno»
   lo scrive il Master. Una formula che non è una somma di pesi si legge qui e si scrive con l'import. */
import { useState, type FormEvent } from "react";
import { economiaApi, type VoceGuadagnoDef, type VociGuadagno as Dati } from "../../api/economia";
import { Attesa, Azioni, Campo, Elenco, Scheda, useBozza, useScelta, useSezione, vuoleNuova, type Fai } from "../../components/catalogo/Comuni";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { corpoVoce, moduloVoce, testoPeriodo } from "../../lib/guadagno";
import { NOMI_UNITA } from "../../lib/regniMaster";

const TITOLO = "Voci del guadagno";

export function VociGuadagno() {
  const { dati, errore, busy, error, setError, fai } = useSezione(economiaApi.vociGuadagno);
  const sc = useScelta(setError);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const voci = dati.voci.map((v) => ({ ...v, alias: [] as string[] }));
  const aperta = typeof sc.scelta === "number" ? dati.voci.find((v) => v.id === sc.scelta) ?? null : null;
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={voci} scelta={sc.scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova voce" chipAbbozzo blocco={false}
              vuoto="Nessuna voce: il guadagno non ha nulla da mostrare." altro={(v) => [v.descrizione, v.formula_testo]}
              riga={(v) => ({ sotto: `${v.formula_testo || "senza formula"} · ${testoPeriodo(v.periodo_s)}`, dettaglio: v.descrizione || v.nome })} />
      <div className="ab-lato">
        {sc.scelta === "nuova" || aperta
          ? <Modulo key={aperta ? `g${aperta.id}-${aperta.archiviata}` : sc.chiaveNuova} voce={aperta} dati={dati} busy={busy} errore={error} fai={fai}
                    chiudi={sc.chiudi} creata={sc.creato} nuova={sc.nuova} />
          : (
            <Win title="Scheda della voce">
              <p className="small muted">Scegli una voce dall'elenco, oppure creane una nuova.</p>
              <p className="hint">Ogni voce si legge in Economia → Guadagno, per ogni personaggio, e una passiva può prenderne la forza di uno status («alla conclusione di uno scambio»). Commercio non la legge mai.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ voce, dati, busy, errore, fai, chiudi, creata, nuova }: {
  voce: VoceGuadagnoDef | null; dati: Dati; busy: boolean; errore: string | null; fai: Fai<Dati>;
  chiudi: () => void; creata: (id: number) => void; nuova: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState(() => moduloVoce(voce));
  const set = (p: Partial<typeof m>) => setM((x) => ({ ...x, ...p }));
  const bozza = useBozza("voci-guadagno", voce?.id ?? "nuova", m, setM);
  const composta = voce != null && voce.formula != null && voce.pesi == null;
  const corpo = corpoVoce(m, composta);
  const guasto = typeof corpo === "string" ? corpo : "";
  const posto = voce ? dati.voci.findIndex((v) => v.id === voce.id) : -1;
  const sposta = (id: number, di: -1 | 1) => void fai(() => economiaApi.modificaVoceGuadagno(id, { sposta: di }));

  async function salva(e: FormEvent) {
    e.preventDefault();
    if (typeof corpo === "string") return;
    const poi = vuoleNuova(e);
    const r = await fai(() => (voce ? economiaApi.modificaVoceGuadagno(voce.id, corpo) : economiaApi.creaVoceGuadagno(corpo)));
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [voce ? `«${corpo.nome}» aggiornata.` : `«${corpo.nome}» è nel catalogo.`], { gold: !voce });
    if (poi) nuova();
    else if (!voce && r.id != null) creata(r.id);
  }

  return (
    <Scheda titolo={voce ? `Scheda · ${voce.nome}` : "Nuova voce del guadagno"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <Campo label="Nome" largo><input className="input" value={m.nome} maxLength={120} required onChange={(e) => set({ nome: e.target.value })} /></Campo>
        <Campo label="Descrizione" largo title="Che cosa misura, a parole">
          <textarea className="input" rows={2} maxLength={4000} value={m.descrizione} onChange={(e) => set({ descrizione: e.target.value })} /></Campo>
        <fieldset className="ab-largo ab-gruppo" title="Quanto conta ogni somma del registro: 1 la aggiunge, −1 la toglie, 0,5 ne conta metà. Vuoto = non conta">
          <legend className="label">Che cosa somma</legend>
          {composta
            ? <p className="small">{voce.formula_testo}<span className="hint"> · Questa formula non è una somma di pesi: si cambia con Import/Export.</span></p>
            : <div className="vg-pesi">{dati.grandezze.map((g) => (
              <label key={g.chiave} className="vg-peso small"><input className="input num" inputMode="decimal" placeholder="—" value={m.pesi[g.chiave] ?? ""}
                aria-label={`Quanto conta: ${g.nome}`} onChange={(e) => set({ pesi: { ...m.pesi, [g.chiave]: e.target.value } })} /> × {g.nome}</label>))}</div>}
        </fieldset>
        <Campo label="Periodo" largo title="Quanto indietro guarda, dal presente di chi si legge; vuoto = da sempre">
          <span className="row vg-periodo"><input className="input num" inputMode="decimal" placeholder="da sempre" value={m.quanto} onChange={(e) => set({ quanto: e.target.value })} />
            <select className="input" aria-label="Unità del periodo" value={m.unita} onChange={(e) => set({ unita: e.target.value })}>
              {NOMI_UNITA.map((u) => <option key={u.k} value={u.k}>{u.nome}</option>)}</select></span></Campo>
        {voce && <div className="field"><span className="label">Posto in Economia</span><span className="row">
          <button className="btn ghost icon" type="button" disabled={busy || posto <= 0} aria-label="Sposta più su" title="Più su" onClick={() => sposta(voce.id, -1)}>↑</button>
          <button className="btn ghost icon" type="button" disabled={busy || posto === dati.voci.length - 1} aria-label="Sposta più giù" title="Più giù" onClick={() => sposta(voce.id, 1)}>↓</button></span></div>}
        <Azioni esiste={!!voce} archiviata={!!voce?.archiviata} busy={busy} guasto={guasto} errore={errore} conNuova sporco={bozza.sporco}
                onArchivia={() => voce && fai(() => economiaApi.modificaVoceGuadagno(voce.id, { archiviata: !voce.archiviata }))} />
      </form>
    </Scheda>
  );
}
