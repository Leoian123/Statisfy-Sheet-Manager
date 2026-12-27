/* Catalogo → Gruppi (solo Master, D125). Un gruppo è chi viaggia insieme: un nome e i suoi membri (PG, PNG, esemplari
   di creature). Un portatore sta in un gruppo solo: sceglierlo qui lo sposta da quello in cui era. Fuori dagli scontri
   «alleati» sono i membri del gruppo, e due membri dello stesso gruppo sono «insieme» (D126): uno status «finché
   l'origine lo mantiene» (D124) resta finché chi lo mantiene e chi lo porta sono insieme. Chi esce dal gruppo smette
   di mantenere gli status che vi aveva portato e perde quelli mantenuti dagli altri: lo fa il server. */
import { useState } from "react";
import { gruppiApi, type Gruppi as Dati, type Gruppo } from "../../api/gruppi";
import type { TipoPortatore } from "../../lib/portatori";
import { Attesa, Campo, Elenco, Scelte, Scheda, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { InlineError } from "../../components/Status";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { conferma } from "../../lib/conferma";

const TITOLO = "Gruppi";
const TIPI: { tipo: TipoPortatore; legenda: string }[] = [
  { tipo: "pg", legenda: "Personaggi" }, { tipo: "npc", legenda: "PNG" }, { tipo: "creatura", legenda: "Creature (esemplari vivi)" },
];
const chiave = (tipo: TipoPortatore, id: number) => `${tipo}:${id}`;

export function Gruppi() {
  const { dati, errore, busy, error, setError, fai } = useSezione(gruppiApi.elenco);
  const [scelta, setScelta] = useState<number | "nuova" | null>(null);
  if (!dati) return <Attesa titolo={TITOLO} errore={errore} pronto={false} />;
  const voci = dati.gruppi.map((g) => ({ ...g, alias: [] as string[], archiviata: false }));
  const aperto = typeof scelta === "number" ? dati.gruppi.find((g) => g.id === scelta) ?? null : null;
  const apri = (v: number | "nuova") => { setError(null); setScelta(v); };
  return (
    <div className="ab-pagina">
      <Elenco titolo={TITOLO} voci={voci} scelta={scelta} onScegli={apri} onNuova={() => apri("nuova")} nuova="Nuovo gruppo" blocco={false}
              vuoto="Nessun gruppo: crea quello di chi viaggia insieme."
              altro={(g) => g.membri.map((m) => m.nome)}
              riga={(g) => ({
                sotto: `${g.membri.length} ${g.membri.length === 1 ? "membro" : "membri"}${g.capogruppo ? ` · capogruppo ${g.capogruppo.nome}` : ""}`,
                dettaglio: g.membri.map((m) => m.nome).join(", ") || "Nessun membro",
              })} />
      <div className="ab-lato">
        {scelta === "nuova" || aperto
          ? <Modulo key={aperto ? `g${aperto.id}-${aperto.membri.length}` : "nuovo"} dati={dati} gruppo={aperto} busy={busy} errore={error}
                    fai={fai} chiudi={() => setScelta(null)} creato={setScelta} />
          : (
            <Win title="Scheda del gruppo">
              <p className="small muted">Scegli un gruppo dall'elenco, oppure creane uno nuovo.</p>
              <p className="hint">Fuori dagli scontri gli alleati sono i membri del gruppo: un'aura «finché lo mantiene» resta su chi è nel gruppo di chi la mantiene. Il riposo e «Il tempo passa» propongono i PG del gruppo.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Modulo({ dati, gruppo, busy, errore, fai, chiudi, creato }: {
  dati: Dati; gruppo: Gruppo | null; busy: boolean; errore: string | null; fai: Fai<Dati>;
  chiudi: () => void; creato: (id: number) => void;
}) {
  const toast = useToast();
  const [nome, setNome] = useState(gruppo?.nome ?? "");
  const [membri, setMembri] = useState<string[]>(() => (gruppo?.membri ?? []).map((m) => chiave(m.tipo, m.id)));
  // in quale altro gruppo sta già ognuno: sceglierlo qui lo sposta
  const altrove = new Map(dati.gruppi.filter((g) => g.id !== gruppo?.id).flatMap((g) => g.membri.map((m) => [chiave(m.tipo, m.id), g.nome] as const)));
  // D251: il capogruppo riceve le ricompense «una sola» di una missione e poi le divide; è uno dei membri
  const capoPrima = gruppo?.capogruppo ? chiave(gruppo.capogruppo.tipo, gruppo.capogruppo.id) : "";
  const [capo, setCapo] = useState(capoPrima);
  const [exp, setExp] = useState(gruppo?.exp_modo ?? "divisa");
  const nomeDi = (k: string) => {
    const [t, id] = k.split(":");
    return dati.portatori[t as TipoPortatore]?.find((p) => p.id === Number(id))?.nome ?? gruppo?.membri.find((m) => chiave(m.tipo, m.id) === k)?.nome ?? k;
  };
  const capoValido = capo && membri.includes(capo) ? capo : "";
  const guasto = !nome.trim() ? "Dai un nome al gruppo." : "";

  async function salva(e: React.FormEvent) {
    e.preventDefault();
    if (guasto) return;
    const corpo = membri.map((k) => ({ tipo: k.split(":")[0] as TipoPortatore, id: Number(k.split(":")[1]) }));
    const capoCorpo = capoValido ? { tipo: capoValido.split(":")[0] as TipoPortatore, id: Number(capoValido.split(":")[1]) } : null;
    const r = await fai(() => (gruppo
      ? gruppiApi.modifica(gruppo.id, { nome: nome.trim(), membri: corpo, ...(capoValido !== capoPrima ? { capogruppo: capoCorpo } : {}), ...(exp !== gruppo.exp_modo ? { exp_modo: exp } : {}) })
      : gruppiApi.crea(nome.trim(), corpo)));
    if (!r) return;
    const righe = [gruppo ? `«${nome.trim()}» aggiornato.` : `«${nome.trim()}» creato.`,
      ...(r.spostati ?? []).map((s) => `${s.nome} lascia «${s.da}».`), ...(r.tempo ?? []).map((t) => t.testo)];
    toast("GRUPPO", righe, { gold: !gruppo });
    if (!gruppo && r.id != null) creato(r.id);
  }

  async function allinea() {
    if (!gruppo) return;
    const r = await fai(() => gruppiApi.allinea(gruppo.id));
    if (r) toast("GRUPPO", r.arrivati?.length ? r.arrivati.map((a) => `${a.portatore}: ${a.nome}`) : ["Niente da riapplicare."]);
  }

  async function sciogli() {
    if (!gruppo || !await conferma(`Sciogliere «${gruppo.nome}»? Non viaggeranno più insieme. Il gruppo si archivia: la sua storia e i membri di allora restano, e si riporta fra gli attivi da Mondo → Organizzazioni.`)) return;
    const r = await fai(() => gruppiApi.sciogli(gruppo.id));
    if (r) { toast("GRUPPO", [`«${gruppo.nome}» sciolto e archiviato.`]); chiudi(); }
  }

  return (
    <Scheda titolo={gruppo ? `Gruppo · ${gruppo.nome}` : "Nuovo gruppo"} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <Campo label="Nome" largo>
          <input className="input" value={nome} maxLength={80} required onChange={(e) => setNome(e.target.value)} />
        </Campo>
        {TIPI.map(({ tipo, legenda }) => dati.portatori[tipo].length > 0 && (
          <Scelte key={tipo} legenda={legenda} scelte={membri} onChange={setMembri}
                  title="Un portatore sta in un gruppo solo: sceglierlo qui lo toglie dall'altro"
                  opzioni={dati.portatori[tipo].map((p) => {
                    const k = chiave(tipo, p.id);
                    const da = altrove.get(k);
                    return { key: k, label: da ? `${p.nome} ·` : p.nome, title: da ? `Ora è in «${da}»: sceglierlo lo sposta qui` : p.nome };
                  })} />
        ))}
        {gruppo && (
          <Campo label="Capogruppo" title="Riceve le ricompense «una sola» di una missione del gruppo (una spada, un titolo unico) e poi le divide. È uno dei membri; chi esce dal gruppo smette di esserlo">
            <select className="input" value={capoValido} onChange={(e) => setCapo(e.target.value)}>
              <option value="">Nessuno</option>
              {membri.map((k) => <option key={k} value={k}>{nomeDi(k)}{k.startsWith("pg:") ? "" : " (non è un PG: non incassa)"}</option>)}
            </select>
          </Campo>
        )}
        {gruppo && (
          <Campo label="EXP a caccia insieme" title="Quando più personaggi del gruppo cacciano insieme in una routine">
            <select className="input" value={exp} onChange={(e) => setExp(e.target.value as Gruppo["exp_modo"])}>
              <option value="divisa">Divisa fra chi partecipa</option>
              <option value="intera">Intera a ognuno</option>
            </select>
          </Campo>
        )}
        <div className="row ab-largo ab-azioni">
          {gruppo && <button className="btn danger" type="button" disabled={busy} onClick={sciogli}
                             title="Il gruppo si archivia, come ogni organizzazione: esce dall'elenco, la storia e i membri di allora restano">Sciogli</button>}
          {gruppo && <button className="btn ghost" type="button" disabled={busy} onClick={allinea}
                             title="Le passive «sempre» dei membri riapplicano sui compagni i loro status «finché lo mantiene» (dopo che ne hai tolto uno a mano, o dopo una caduta in scontro)">Riapplica le aure</button>}
          <span className="spacer" />
          <span className="hint bad" role="alert">{guasto}</span>
          <button className="btn primary" type="submit" disabled={busy || !!guasto}>{gruppo ? "Salva" : "Crea"}</button>
        </div>
        <div className="ab-largo"><InlineError message={errore} /></div>
      </form>
    </Scheda>
  );
}
