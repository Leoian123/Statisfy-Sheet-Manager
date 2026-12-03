# Modello minimo: regola di ramo + eccezione con priorita'
class S:
    def __init__(s, nome, genitori=(), unibile=None):
        s.nome, s.genitori, s.unibile = nome, list(genitori), unibile
    def antenati(s):            # se stesso incluso, con distanza
        out, front, d = {s: 0}, [s], 0
        while front:
            d += 1; nxt = []
            for x in front:
                for g in x.genitori:
                    if g not in out: out[g] = d; nxt.append(g)
            front = nxt
        return out
    def valore(s):              # unibile ereditato; capostipite = no
        if s.unibile is not None: return s.unibile
        vals = [g.valore() for g in s.genitori]
        return all(vals) if vals else False

def comuni(a, b):
    A, B = a.antenati(), b.antenati()
    c = {x: A[x] + B[x] for x in A if x in B}
    if not c: return []
    m = min(c.values())
    return [x for x in c if c[x] == m]

class Ist:                       # istanza addosso a un portatore
    def __init__(s, st, ecc=None): s.st, s.ecc = st, ecc   # ecc=(valore, priorita)

def convivono(nuovo, vecchio):
    if nuovo.st is vecchio.st: return "STESSO"
    nca = comuni(nuovo.st, vecchio.st)
    if not nca: return True
    voci = [(1, all(x.valore() for x in nca))]
    for i in (nuovo, vecchio):
        if i.ecc: voci.append((i.ecc[1], i.ecc[0]))
    best = min(p for p, _ in voci)
    return all(v for p, v in voci if p == best)

def applica(addosso, nuovo):
    resto = []
    for v in addosso:
        r = convivono(nuovo, v)
        if r == "STESSO": return addosso, "stesso status: regola non definita"
        if r: resto.append(v)
    return resto + [nuovo], None

def mostra(t, addosso, nota=None):
    print(f"{t:58s} -> {', '.join(i.st.nome for i in addosso)}" + (f"   [{nota}]" if nota else ""))

Aff = S("Afflizione", unibile=True)
Vel = S("Veleno", [Aff], unibile=False); Vd = S("Veleno debole", [Vel]); Vf = S("Veleno forte", [Vel])
Tos = S("Tossina", [Aff], unibile=False); Tn = S("Tossina nera", [Tos])
For = S("Forma"); Lupo = S("Forma: Lupo", [For]); Drago = S("Forma: Drago", [For]); Rana = S("Forma: Rana", [For])
Ass = S("Assiderato"); Sco = S("Scottato"); Ust = S("Ustione da freddo", [Ass, Sco])
Scudo = S("Scudo")

def prova(t, seq):
    add, nota = [], None
    for i in seq: add, nota = applica(add, i)
    mostra(t, add, nota)

prova("1 Veleno debole, poi forte", [Ist(Vd), Ist(Vf)])
prova("2 Veleno FORTE, poi debole (declassamento)", [Ist(Vf), Ist(Vd)])
prova("3 Veleno forte, poi Veleno (il genitore)", [Ist(Vf), Ist(Vel)])
prova("4 Veleno forte, poi Tossina nera (rami fratelli)", [Ist(Vf), Ist(Tn)])
prova("5 Veleno, poi Veleno (stesso status)", [Ist(Vel), Ist(Vel)])
prova("6 Lupo, poi Drago", [Ist(Lupo), Ist(Drago)])
prova("7 Druido: Lupo e Drago con eccezione si/0", [Ist(Lupo,(True,0)), Ist(Drago,(True,0))])
prova("8 Druido Lupo+Drago, poi Rana nemica (normale)", [Ist(Lupo,(True,0)), Ist(Drago,(True,0)), Ist(Rana)])
prova("9 Lupo normale, poi Rana nemica", [Ist(Lupo), Ist(Rana)])
prova("10 Tossina, poi Tossina nera con eccezione si/0", [Ist(Tos), Ist(Tn,(True,0))])
prova("11 stessa eccezione ma priorita 1", [Ist(Tos), Ist(Tn,(True,1))])
prova("12 vecchio 'mai' p0 contro nuovo 'si' p0", [Ist(Tos,(False,0)), Ist(Tn,(True,0))])
prova("13 Scudo 'non si unisce mai' p0, poi Veleno (estraneo)", [Ist(Scudo,(False,0)), Ist(Vel)])
prova("14 Assiderato, poi Scottato (rami diversi)", [Ist(Ass), Ist(Sco)])
prova("15 Assiderato+Scottato, poi Ustione (due genitori)", [Ist(Ass), Ist(Sco), Ist(Ust)])
prova("16 Ustione da freddo, poi Assiderato", [Ist(Ust), Ist(Ass)])
X = S("X", [Aff, For]); Y = S("Y", [Aff, For])
prova("17 due genitori discordi (Afflizione si, Forma no)", [Ist(X), Ist(Y)])
Mid = S("Veleno raro", [Aff]); M1 = S("Raro A", [Mid]); M2 = S("Raro B", [Mid])
prova("18 ramo intermedio che non dichiara nulla", [Ist(M1), Ist(M2)])
