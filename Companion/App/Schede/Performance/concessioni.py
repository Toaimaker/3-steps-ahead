"""Concede win (25 nov 2026, Autore: «in matchup creiamo una sotto cartella chiamata concede win - raccogliamo i matchup in cui uno specifico deck di oppo ha
perso per concessione / servono almeno 5 game per deck per entrare in questa classifica ... vogliamo dati riguardo il concede, in quanti turni, dopo quali azioni
da parte nostra ecc, vogliamo capire le cause che hanno portato oppo a concedere»).

Per ogni partita vinta per concessione dell'Opponent (fine «Opponent conceded») legge dal dato di mana_aperto:
- quando: il turno di Arena e il giro, nel turno dell'Hero o nel suo, e dopo cosa (il tuo attacco, una tua magia, l'inizio del tuo turno, la sua pescata);
- il tavolo alla resa (l'ultima foto): vite, forza e creature, terre, carte in mano dei due;
- le tue ultime giocate: le magie del turno della resa e del tuo turno prima, i permanenti suoi che hai tolto, le vite che gli hai tolto nel tuo ultimo turno;
- la WIN CHANCE alla resa e il salto del tuo ultimo turno (ev_partita), dove c'e' il conto;
- le cause, grado C, dal tavolo e dalle ultime giocate (CAUSE, in ordine di priorita'): la prima e' la causa principale.

Una causa e' un indizio letto dal log, non quello che l'Opponent ha pensato. Le soglie sono scritte in testa (grado C).
`py -I -X utf8 concessioni.py --prova` le prove con le negative; `--elenco` le concessioni delle tue partite."""
import collections
import os
import sys
_casa = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(_casa, "percorsi.py")):
    _casa = os.path.dirname(_casa)
if _casa not in sys.path:
    sys.path.insert(0, _casa)
import percorsi  # noqa: E402,F401
import dati_analizzatore as DA  # noqa: E402

MINIMO = 5              # partite contro un mazzo per entrare nella classifica (la regola di Autore)
COLPO = 5               # vite tolte nel tuo ultimo turno per dire «un colpo grosso»
WIPE = 3                # suoi permanenti tolti da una sola magia per dire «board wipe»
DISTACCO = 15           # vite di differenza per dire «troppo indietro di vite»
PRESTO = 3              # resa entro il suo terzo turno: «resa presto»
POCHE_TERRE = 2         # terre in campo da cui «a corto di terre» (dal suo quarto turno)

# le cause, in ordine: la prima vera e' la principale
CAUSE = (("letale", "Lethal on board", "your attackers kill through their untapped blockers (and they have no cards in hand)"),
         ("wipe", "Board wipe", f"one of your spells removed {WIPE}+ of their permanents in your last two turns"),
         ("rimozione", "Removal on their threat", "you removed one of their permanents in your last two turns"),
         ("colpo", "Big hit", f"you took {COLPO}+ life in your last turn"),
         ("portata", "Life in reach", "your creatures' power is at least their life"),
         ("senza_campo", "Their board is gone", "they have no creatures and you have some"),
         ("terre", "Mana screw", f"{POCHE_TERRE} lands or fewer from their fourth turn"),
         ("mani_vuote", "Out of cards", "no cards in their hand"),
         ("distacco", "Life gap", f"you are {DISTACCO}+ life ahead"),
         ("presto", "Early concession", f"they conceded by their turn {PRESTO}"),
         ("pescata", "Drew no answer", "they conceded in their own turn, after their draw"))
NOME_CAUSA = {k: n for k, n, _ in CAUSE}
SPIEGA_CAUSA = {k: s for k, _, s in CAUSE}
ALTRO = ("altro", "No clear cause")

QUANDO = ("Your turn", "Their turn")
DOPO = ("after your attack", "after your spell", "at the start of your turn", "in their turn")


def _forza(lato):
    return sum(int(c[3] or 0) for c in lato or [] if len(c) > 4 and c[3] is not None)


def _creature(lato):
    return sum(1 for c in lato or [] if len(c) > 4 and c[3] is not None)


def _terre(lato):
    return sum(1 for c in lato or [] if c[3] is None and not c[2] and DA.e_terra(DA.nome_grp(c[0]) or ""))


def leggi(x):
    """Una partita vinta per concessione -> dict coi dati della resa, o None (non e' una sua concessione, o non c'e' il log)."""
    if x.get("fine") != "Opponent conceded":
        return None
    d = DA._MANA.get(x.get("partita"))
    seat = x.get("seat")
    if not d or seat not in (1, 2) or not d.get("ultima") or not isinstance(d["ultima"][2], dict):
        return None
    t, att, F = d["ultima"]
    me, lui = seat - 1, 2 - seat
    mio_turno = att == seat
    giro = (t + 1) // 2
    lati = F.get("c") or [[], []]
    vite = list(F.get("v") or [None, None])
    mano = list(F.get("n") or [0, 0])
    # i turni dell'Hero: quello della resa (se suo) e quello prima
    miei_t = sorted({t_ for t_, s_, *_ in d.get("azioni") or [] if s_ == seat and t_ <= t} | ({t} if mio_turno else set()))
    ultimi = [t] if mio_turno else []
    prima = [t_ for t_ in range(t - 1, 0, -1) if ((t_ - t) % 2 == 0) == mio_turno]     # i turni dell'Hero prima di t
    if prima:
        ultimi.append(prima[0])
    ultimi = sorted(set(ultimi))
    magie = [DA.nome_intero(DA.nome_grp(g) or "") for t_, s_, cosa, g, _tp in d.get("azioni") or [] if s_ == seat and cosa == "magia" and t_ in ultimi]
    magie = [m for m in magie if m]
    # quello che le tue magie gli hanno tolto, e il board wipe
    suoi_ids = set()
    for kind, t_, _a, f_, _i in d.get("momenti") or []:
        if isinstance(f_, dict):
            suoi_ids |= {c[5] for c in (f_.get("c") or [[], []])[lui] if len(c) > 5}
    tolti, wipe, rimozioni = 0, False, []
    for kind, t_, _a, _f, info in d.get("momenti") or []:
        if kind != "spell" or t_ not in ultimi or not isinstance(info, dict) or info.get("chi") != seat:
            continue
        via = [i for i in DA.colpiti_di(info) if i in suoi_ids]
        if via:
            tolti += len(via)
            rimozioni.append(DA.nome_intero(DA.nome_grp(info.get("g")) or "") or "a card")
            wipe = wipe or len(via) >= WIPE
    # le vite tolte nel tuo ultimo turno: dalla foto di fine del turno prima del tuo ultimo
    foto = {t_: f_ for t_, _a, f_ in d.get("foto") or [] if isinstance(f_, dict)}
    t_mio = max(ultimi) if ultimi else None
    colpo = None
    if t_mio is not None:
        f0 = foto.get(t_mio - 1)
        f1 = F if t_mio == t else foto.get(t_mio)
        if f0 and f1 and (f0.get("v") or [None] * 2)[lui] is not None and (f1.get("v") or [None] * 2)[lui] is not None:
            colpo = f0["v"][lui] - f1["v"][lui]
    # dopo cosa: l'ultimo momento del turno della resa
    ultimo = None
    for kind, t_, a_, _f, info in d.get("momenti") or []:
        if t_ == t and kind in ("comb", "spell"):
            ultimo = (kind, a_, info)
    if not mio_turno:
        dopo = "in their turn"
    elif ultimo and ultimo[0] == "comb" and ultimo[1] == seat:
        dopo = "after your attack"
    elif ultimo and ultimo[0] == "spell" and isinstance(ultimo[2], dict) and ultimo[2].get("chi") == seat:
        dopo = "after your spell"
    else:
        dopo = "at the start of your turn"
    dopo_magia = (DA.nome_intero(DA.nome_grp(ultimo[2].get("g")) or "") if dopo == "after your spell" else None)
    hp, op = _forza(lati[me]), _forza(lati[lui])
    hc, oc = _creature(lati[me]), _creature(lati[lui])
    ht, ot = _terre(lati[me]), _terre(lati[lui])
    vh, vo = vite[me], vite[lui]
    letale = DA.letale(F, seat, True)
    suo_giro = (t // 2) if (x.get("inizia") is True) else ((t + 1) // 2)      # i suoi turni giocati alla resa
    cause = []
    if letale:
        cause.append("letale")
    if wipe:
        cause.append("wipe")
    elif tolti:
        cause.append("rimozione")
    if colpo is not None and colpo >= COLPO:
        cause.append("colpo")
    if vo is not None and hp >= vo > 0 and not letale:
        cause.append("portata")
    if oc == 0 and hc > 0:
        cause.append("senza_campo")
    if suo_giro >= 4 and ot <= POCHE_TERRE:
        cause.append("terre")
    if (mano[lui] or 0) == 0:
        cause.append("mani_vuote")
    if vh is not None and vo is not None and vh - vo >= DISTACCO:
        cause.append("distacco")
    if suo_giro <= PRESTO:
        cause.append("presto")
    if not mio_turno:
        cause.append("pescata")
    ordine = [k for k, _n, _s in CAUSE]
    cause.sort(key=ordine.index)
    p = p_salto = None
    try:
        p = round(DA.p_foto(F, seat, not mio_turno, (t + 2) // 2, x.get("inizia"), x.get("mulligan"), x.get("tipo")))
    except Exception:       # noqa: BLE001 - senza modello niente WIN CHANCE
        p = None
    try:
        import ev_partita as EV
        c_ = EV.partita(x)
        tm = [z for z in (c_ or {}).get("turni") or [] if z.get("mio")]
        if tm:
            p_salto = round(tm[-1]["p1"] - tm[-1]["p0"], 1)
    except Exception:       # noqa: BLE001
        p_salto = None
    return dict(x=x, t=t, giro=giro, suo_giro=suo_giro, quando="Your turn" if mio_turno else "Their turn", dopo=dopo, dopo_magia=dopo_magia,
                vite=(vh, vo), forza=(hp, op), creature=(hc, oc), terre=(ht, ot), mano=(mano[me], mano[lui]), magie=magie, rimozioni=rimozioni,
                tolti=tolti, colpo=colpo, letale=letale, cause=cause, causa=cause[0] if cause else ALTRO[0], p=p, salto=p_salto, turni_miei=len(miei_t))


def nome_causa(k):
    return NOME_CAUSA.get(k, ALTRO[1])


def riepilogo(cc, n_partite=None, n_vinte=None):
    """Le concessioni lette -> i numeri della testata e delle cause."""
    n = len(cc)
    if not n:
        return dict(n=0)
    cause = collections.Counter(c["causa"] for c in cc)
    tutte = collections.Counter(k for c in cc for k in c["cause"])
    magie = collections.Counter(m for c in cc for m in dict.fromkeys(c["magie"]))
    pp = [c["p"] for c in cc if c["p"] is not None]
    return dict(n=n, quota=round(100 * n / n_partite) if n_partite else None, quota_vinte=round(100 * n / n_vinte) if n_vinte else None,
                giro=round(sum(c["suo_giro"] for c in cc) / n, 1), mio_turno=round(100 * sum(1 for c in cc if c["quando"] == "Your turn") / n),
                dopo=collections.Counter(c["dopo"] for c in cc), cause=cause, tutte=tutte, magie=magie, p=round(sum(pp) / len(pp)) if pp else None,
                vite=(round(sum(c["vite"][0] or 0 for c in cc) / n), round(sum(c["vite"][1] or 0 for c in cc) / n)))


def per_mazzo(righe_, minimo=MINIMO):
    """Le righe (le partite della selezione) -> [dict(nome, colori, partite, vinte, concessioni=[...], **riepilogo)] dei mazzi avversari con almeno `minimo`
    partite e almeno una concessione, dalla quota di concessioni piu' alta. «Unknown» non e' un mazzo."""
    gruppi = collections.defaultdict(list)
    for x in righe_:
        if x.get("suo") and x.get("suo") != "Unknown":
            gruppi[x["suo"]].append(x)
    out = []
    for nome, xs in gruppi.items():
        if len(xs) < minimo:
            continue
        cc = [c for c in (leggi(x) for x in xs) if c]
        if not cc:
            continue
        vinte = sum(1 for x in xs if x.get("vinta"))
        var_ = collections.Counter(DA.vs_di(x) for x in xs if DA.vs_di(x))
        out.append(dict(nome=nome, colori=var_.most_common(1)[0][0] if var_ else "", partite=len(xs), vinte=vinte, concessioni=cc,
                        **riepilogo(cc, len(xs), vinte)))
    out.sort(key=lambda z: (-(z["quota"] or 0), -z["n"], z["nome"].lower()))
    return out


# ----------------------------------------------------------------------------------------------------------------- prove
def _prova():
    casi = []
    salva = dict(DA._MANA)
    try:
        # una partita finta: Hero al posto 1, comincia; resa nel turno 7 (suo, posto 1) dopo l'attacco
        cr = lambda g, p, c, i, tap=0: [g, tap, 0, p, c, i, None]
        tr = lambda i: [1, 0, 0, None, None, i, None]
        DA._TERRE["Forest"] = True
        f6 = dict(c=[[cr(10, 4, 4, 1), cr(10, 4, 4, 2)], [cr(11, 2, 2, 3), cr(12, 1, 1, 4), tr(5)]], v=[18, 12], n=[2, 1])
        fu = dict(c=[[cr(10, 4, 4, 1, 1), cr(10, 4, 4, 2, 1)], [tr(5)]], v=[18, 4], n=[2, 0])
        DA._MANA["c1"] = dict(azioni=[[7, 1, "magia", 20, "S"]], foto=[[6, 2, f6]], ultima=[7, 1, fu],
                              momenti=[["fine", 6, 2, f6, None], ["spell", 7, 1, f6, dict(chi=1, g=20, bers=[], colpiti=[3, 4])],
                                       ["comb", 7, 1, fu, dict(att=[[1, 2], [2, 2]], blocchi=[])]])
        x = dict(partita="c1", seat=1, inizia=True, vinta=True, fine="Opponent conceded", tipo="Constructed", mulligan=0, suo="Mono-Red")
        c = leggi(x)
        casi.append(("la resa: turno, nel tuo turno, dopo il tuo attacco", c and c["t"] == 7 and c["quando"] == "Your turn" and c["dopo"] == "after your attack"))
        casi.append(("le cause: rimozione (2 permanenti, non un wipe), colpo da 8, senza campo, mani vuote, portata",
                     c and "rimozione" in c["cause"] and "wipe" not in c["cause"] and c["colpo"] == 8 and "senza_campo" in c["cause"]
                     and "mani_vuote" in c["cause"] and c["tolti"] == 2))
        casi.append(("la causa principale e' la prima nell'ordine", c and c["causa"] == c["cause"][0]))
        # negativa: una partita giocata fino in fondo non e' una concessione
        casi.append(("negativa: giocata fino in fondo, niente", leggi(dict(x, fine="Played to the end")) is None))
        casi.append(("negativa: la tua concessione non conta", leggi(dict(x, fine="You conceded", vinta=False)) is None))
        casi.append(("negativa: senza log niente", leggi(dict(x, partita="nessuna")) is None))
        # la resa nel suo turno: «in their turn», e «Drew no answer»
        DA._MANA["c2"] = dict(azioni=[], foto=[[6, 2, f6], [7, 1, f6]], ultima=[8, 2, f6], momenti=[])
        c2 = leggi(dict(x, partita="c2"))
        casi.append(("nel suo turno: Their turn, in their turn, Drew no answer", c2 and c2["quando"] == "Their turn" and c2["dopo"] == "in their turn"
                     and "pescata" in c2["cause"]))
        casi.append(("negativa: col board pieno non e' «Their board is gone»", c2 and "senza_campo" not in c2["cause"]))
        # il board wipe: una magia che toglie 3 suoi permanenti
        DA._MANA["c3"] = dict(azioni=[], foto=[[6, 2, f6]], ultima=[7, 1, fu],
                              momenti=[["fine", 6, 2, dict(f6, c=[f6["c"][0], f6["c"][1] + [cr(13, 3, 3, 6)]]), None],
                                       ["spell", 7, 1, fu, dict(chi=1, g=21, bers=[], colpiti=[3, 4, 6])]])
        c3 = leggi(dict(x, partita="c3"))
        casi.append(("il board wipe: 3 permanenti suoi", c3 and "wipe" in c3["cause"] and "rimozione" not in c3["cause"]))
        # una sua magia che toglie le tue creature non e' una tua rimozione
        DA._MANA["c4"] = dict(azioni=[], foto=[[6, 2, f6]], ultima=[7, 1, fu],
                              momenti=[["spell", 7, 1, fu, dict(chi=2, g=21, bers=[], colpiti=[1, 2])]])
        c4 = leggi(dict(x, partita="c4"))
        casi.append(("negativa: la sua magia non e' una tua rimozione", c4 and not c4["tolti"] and "rimozione" not in c4["cause"]))
        # la classifica: sotto 5 partite il mazzo non entra
        rr = [dict(x, partita="c1", suo="Deck A")] + [dict(x, partita="zz", suo="Deck A", fine="Played to the end")] * 3
        casi.append(("negativa: 4 partite, il mazzo non entra", per_mazzo(rr) == []))
        rr.append(dict(x, partita="zz", suo="Deck A", fine="Played to the end", vinta=False))
        pm = per_mazzo(rr)
        casi.append(("5 partite: entra, 1 concessione su 5, il 25% delle vinte", len(pm) == 1 and pm[0]["n"] == 1 and pm[0]["quota"] == 20
                     and pm[0]["quota_vinte"] == 25))
        casi.append(("negativa: Unknown non e' un mazzo", per_mazzo([dict(r_, suo="Unknown") for r_ in rr]) == []))
    finally:
        DA._MANA.clear()
        DA._MANA.update(salva)
    ok = sum(1 for _n, v in casi if v)
    for n, v in casi:
        print(("ok    " if v else "ROSSO ") + n)
    print(f"{ok}/{len(casi)}")
    return ok == len(casi)


if __name__ == "__main__":
    if "--prova" in sys.argv:
        sys.exit(0 if _prova() else 1)
    if "--elenco" in sys.argv:
        r = DA.righe()
        cc = [c for c in (leggi(x) for x in r) if c]
        s = riepilogo(cc)
        print(f"{s['n']} concessioni, al suo giro {s.get('giro')}, nel tuo turno {s.get('mio_turno')}%, WIN CHANCE media {s.get('p')}%")
        for k, n in s["cause"].most_common():
            print(f"  {nome_causa(k):28} {n}")
        print("dopo:", dict(s["dopo"]))
        print("le tue magie piu' frequenti prima della resa:", s["magie"].most_common(8))
        for z in per_mazzo([x for x in r if x["tipo"] == "Constructed"])[:15]:
            print(f"  {z['nome'][:30]:30} {z['n']}/{z['partite']} ({z['quota']}%)  giro {z['giro']}  {nome_causa(z['cause'].most_common(1)[0][0])}")
