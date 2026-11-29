"""La finestra delle novita' al lancio (Autore, 25 nov 2026: «costruiamo una finestra che appare solo al lancio iniziale dove mettiamo di volta in volta una
novita'? come la nuova versione da scaricare o il link a un articolo o a un tutorial», poi «qualcosa di piu' elegante tipo vetrina», «metti anche l'immagine in
un frame», «come primo articolo non parliamo del replayer ma dell'importanza di coinvolgere nuovi amici a testare l'app in fase beta»).

Una vetrina: in alto la novita' principale (immagine in un riquadro, etichetta, titolo, testo, un pulsante), sotto fino a due schede (un articolo, un
tutorial, la pagina dei founder...), la X rotonda in alto a destra. Compare una volta sola per novita': chiusa, il suo id sta in Log_Arena/novita_viste.json e
non torna; una novita' con un id nuovo la riapre.

Il contenuto non sta nell'app: e' un piccolo file JSON sul sito (docs/novita.json, che viene da Distribuzione/modelli/sito/novita.json), letto in sottofondo
all'avvio dall'indirizzo `novita` di aggiornamenti.json. Si aggiorna con `costruisci.py --solo-sito`, senza una versione nuova. Formato:

    {"id": "2026-11-25-bring-a-friend", "scade": "2026-12-31",
     "etichetta": "OPEN BETA", "titolo": "...", "testo": "...", "immagine": "https://.../img/x.jpg",
     "azione": {"testo": "Copy invite link", "tipo": "copia" | "apri", "valore": "https://...", "colore": "azzurro" | "arancio"},
     "schede": [{"tipo": "ARTICLE", "riga": "NOV 18 · LAUNCH", "titolo": "...", "immagine": "https://.../img/y.jpg", "url": "https://..."}]}

Solo indirizzi https; un file rotto, un id mancante o una novita' gia' vista o scaduta non mostrano niente. Un'immagine che non si scarica lascia il suo
riquadro vuoto. L'app non scarica ne' installa niente: «copia» mette il link negli appunti, «apri» lo apre nel browser.

    py -I -X utf8 Companion/App/Schede/Help/novita.py --prova     le prove, con le negative
    py -I -X utf8 Companion/App/Schede/Help/novita.py --vedi      la finestra con una novita' di prova, fuori schermo, in un png
"""
import os, sys
_casa = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(_casa, "percorsi.py")):
    _casa = os.path.dirname(_casa)
if _casa not in sys.path:
    sys.path.insert(0, _casa)
import percorsi  # noqa: E402,F401
import datetime  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
import urllib.request  # noqa: E402
import webbrowser  # noqa: E402

from ambiente import LOGDIR  # noqa: E402
from tema import CI as C  # noqa: E402

IMPOSTAZIONI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aggiornamenti.json")
VISTE = os.path.join(LOGDIR, "novita_viste.json")
CACHE = os.path.join(LOGDIR, "novita_img")
LARGA = 760                 # la finestra
MARGINE = 28
ALTO_IMG = 250              # l'immagine della novita' principale
ALTO_MINI = 118             # la miniatura di una scheda
MASSIMO_IMG = 6 * 1024 * 1024
COLORI = {"azzurro": None, "arancio": ("#f0852d", "#ff9444", "#c96a1f")}     # None: il colore di sempre del pulsante


# --- il contenuto -------------------------------------------------------------------------------------------------------------------------------------

def indirizzo(f=None):
    """L'indirizzo del file delle novita' (la chiave `novita` di aggiornamenti.json), o "" se non c'e'."""
    try:
        with open(f or IMPOSTAZIONI, encoding="utf-8") as g:
            return str(json.load(g).get("novita") or "").strip()
    except (OSError, ValueError):
        return ""


def _https(u):
    return isinstance(u, str) and u.strip().lower().startswith("https://")


def valida(d):
    """Il file delle novita' ripulito, o None se non si puo' mostrare: serve un id, un titolo e un testo; i link e le immagini solo https (un'immagine o un link
    sbagliato si toglie, la novita' resta); al massimo due schede."""
    if not isinstance(d, dict):
        return None
    testo = lambda v, n: str(v).strip()[:n] if isinstance(v, (str, int, float)) else ""
    nid, titolo, corpo = testo(d.get("id"), 80), testo(d.get("titolo"), 120), testo(d.get("testo"), 600)
    if not (nid and titolo and corpo):
        return None
    out = dict(id=nid, scade=testo(d.get("scade"), 10), etichetta=testo(d.get("etichetta"), 60).upper(), titolo=titolo, testo=corpo,
               immagine=d.get("immagine") if _https(d.get("immagine")) else "", azione=None, schede=[])
    a = d.get("azione")
    if isinstance(a, dict) and testo(a.get("testo"), 40) and a.get("tipo") in ("copia", "apri") and _https(a.get("valore")):
        out["azione"] = dict(testo=testo(a["testo"], 40), tipo=a["tipo"], valore=a["valore"].strip(), colore=a.get("colore") if a.get("colore") in COLORI else "azzurro")
    for s in (d.get("schede") if isinstance(d.get("schede"), list) else []):
        if len(out["schede"]) < 2 and isinstance(s, dict) and testo(s.get("titolo"), 90) and _https(s.get("url")):
            out["schede"].append(dict(tipo=testo(s.get("tipo"), 24).upper(), riga=testo(s.get("riga"), 40).upper(), titolo=testo(s["titolo"], 90),
                                      immagine=s.get("immagine") if _https(s.get("immagine")) else "", url=s["url"].strip()))
    return out


def viste():
    try:
        with open(VISTE, encoding="utf-8") as g:
            v = json.load(g)
        return [str(x) for x in v] if isinstance(v, list) else []
    except (OSError, ValueError):
        return []


def segna_vista(nid, f=None):
    """Chiusa la finestra, la novita' non torna (si tengono le ultime 50)."""
    f = f or VISTE
    try:
        v = [x for x in viste() if x != nid] + [nid]
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as g:
            json.dump(v[-50:], g)
    except OSError:
        pass


def da_mostrare(d, visti=None, oggi=None):
    """Una novita' valida, non ancora vista e non scaduta (la scadenza e' l'ultimo giorno in cui si mostra)."""
    if not d:
        return False
    if d["id"] in (viste() if visti is None else visti):
        return False
    if d.get("scade"):
        try:
            if (oggi or datetime.date.today()) > datetime.date.fromisoformat(d["scade"]):
                return False
        except ValueError:
            pass            # una scadenza scritta male non nasconde la novita'
    return True


def _leggi(url, timeout=8):
    import capsule
    req = urllib.request.Request(url, headers={"User-Agent": "CompanionApp"})
    with urllib.request.urlopen(req, timeout=timeout, context=capsule.contesto()) as r:
        return json.loads(r.read(1024 * 1024).decode("utf-8"))


def _scarica(url, timeout=8):
    """L'immagine come PIL (RGB), dalla cache o dal web; None se non si scarica o non e' un'immagine."""
    from PIL import Image
    if not _https(url):
        return None
    f = os.path.join(CACHE, hashlib.sha1(url.encode("utf-8")).hexdigest() + ".img")
    try:
        if os.path.isfile(f):
            with open(f, "rb") as g:
                dati = g.read()
        else:
            import capsule
            req = urllib.request.Request(url, headers={"User-Agent": "CompanionApp"})
            with urllib.request.urlopen(req, timeout=timeout, context=capsule.contesto()) as r:
                dati = r.read(MASSIMO_IMG + 1)
            if len(dati) > MASSIMO_IMG:
                return None
        im = Image.open(io.BytesIO(dati)).convert("RGB")
        if not os.path.isfile(f):
            os.makedirs(CACHE, exist_ok=True)
            with open(f, "wb") as g:
                g.write(dati)
        return im
    except Exception:       # noqa: BLE001 - un'immagine che non c'e' lascia il riquadro vuoto
        return None


def carica(url, leggi=_leggi, scarica=_scarica):
    """Legge il file delle novita' e le sue immagini. -> {"dati": ..., "immagini": {url: PIL o None}}, oppure None (niente da mostrare)."""
    try:
        d = valida(leggi(url))
    except Exception:       # noqa: BLE001 - senza rete o con un file rotto non si mostra niente
        return None
    if not da_mostrare(d):
        return None
    urls = [u for u in [d["immagine"]] + [s["immagine"] for s in d["schede"]] if u]
    return dict(dati=d, immagini={u: scarica(u) for u in urls})


# --- il disegno ---------------------------------------------------------------------------------------------------------------------------------------

def riquadro(im, w, h, bordo, r=8, sopra_solo=False, fondo=None):
    """L'immagine tagliata a misura (come il «cover» del web), con gli angoli tondi e un filo di bordo, in antialias (disegnato a 4x). Senza immagine, il
    riquadro vuoto. sopra_solo: tondi solo gli angoli in alto (la miniatura di una scheda); fondo: il colore sotto l'immagine."""
    from PIL import Image, ImageDraw
    k = 4
    W, H = w * k, h * k
    base = Image.new("RGBA", (W, H), fondo or "#0b0e14")
    if im is not None:
        sc = max(W / im.width, H / im.height)
        z = im.resize((max(W, round(im.width * sc)), max(H, round(im.height * sc))), Image.LANCZOS)
        x0, y0 = (z.width - W) // 2, (z.height - H) // 2
        base.paste(z.crop((x0, y0, x0 + W, y0 + H)), (0, 0))
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=r * k, fill=255)
    if sopra_solo:
        d.rectangle((0, H // 2, W - 1, H - 1), fill=255)
    base.putalpha(mask)
    if bordo:
        ImageDraw.Draw(base).rounded_rectangle((0, 0, W - 1, H - 1), radius=r * k, outline=bordo, width=k)
    return base.resize((w, h), Image.LANCZOS)


def scheda_img(im, w, h, bordo, fondo):
    """Una scheda: il riquadro col fondo, la miniatura in alto (angoli tondi solo sopra), il bordo."""
    from PIL import Image, ImageDraw
    k = 4
    pieno = riquadro(None, w, h, None, fondo=fondo)
    mini = riquadro(im, w, ALTO_MINI, None, sopra_solo=True, fondo="#0b0e14")
    # i quattro angoli della miniatura sono tondi: quelli in basso si ricoprono con un rettangolo dritto
    dritto = Image.new("RGBA", (w, ALTO_MINI), (0, 0, 0, 0))
    dritto.paste(riquadro(im, w, ALTO_MINI, None, r=1, fondo="#0b0e14").crop((0, ALTO_MINI // 2, w, ALTO_MINI)), (0, ALTO_MINI // 2))
    pieno.alpha_composite(mini, (0, 0))
    pieno.alpha_composite(dritto, (0, 0))
    gran = pieno.resize((w * k, h * k), Image.LANCZOS)
    ImageDraw.Draw(gran).rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=8 * k, outline=bordo, width=k)
    return gran.resize((w, h), Image.LANCZOS)


def tondo_x(r, fondo, bordo, segno="#ffffff"):
    """La X di chiusura: un tondo col bordo e la croce, in antialias."""
    from PIL import Image, ImageDraw
    k = 4
    d = 2 * r
    im = Image.new("RGBA", (d * k, d * k), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    g.ellipse((k, k, d * k - k - 1, d * k - k - 1), fill=fondo, outline=bordo, width=k)
    c, a = d * k // 2, int(r * k * 0.36)
    g.line((c - a, c - a, c + a, c + a), fill=segno, width=int(k * 1.7))
    g.line((c - a, c + a, c + a, c - a), fill=segno, width=int(k * 1.7))
    return im.resize((d, d), Image.LANCZOS)


class Novita:
    """La finestra: si disegna tutta su una tela (immagini, testi, X, schede); il pulsante e' quello dell'app (pulsante_solido)."""

    def __init__(self, tk, root, F, dati, immagini, su_chiusa=None, x=None, y=None):
        from PIL import ImageTk
        self.tk, self.root, self.F, self.d, self.su_chiusa = tk, root, F, dati, su_chiusa
        self.aperti = []                    # i link aperti col clic (le prove li guardano)
        self.f = tk.Toplevel(root)
        self.f.title("What's new")
        self.f.configure(bg=C["scheda"])
        self.f.resizable(False, False)
        self.c = tk.Canvas(self.f, width=LARGA, height=200, bg=C["scheda"], highlightthickness=0, bd=0)
        self.c.pack()
        self._img = []                      # le immagini restano vive finche' c'e' la finestra
        c, d = self.c, dati
        larga = LARGA - 2 * MARGINE
        y = 56
        im0 = ImageTk.PhotoImage(riquadro(immagini.get(d["immagine"]), larga, ALTO_IMG, C["azzurro"]))
        self._img.append(im0)
        c.create_image(MARGINE, y, anchor="nw", image=im0)
        y += ALTO_IMG + 16
        if d["etichetta"]:
            c.create_text(MARGINE, y, anchor="nw", text=d["etichetta"], font=F(8, True), fill=C["azzurro"])
            y += 20
        t = c.create_text(MARGINE, y, anchor="nw", text=d["titolo"], font=F(17, True), fill=C["titolo"], width=larga)
        y = c.bbox(t)[3] + 12
        az = d["azione"]
        largo_b = 190 if az else 0
        corpo = c.create_text(MARGINE, y, anchor="nw", text=d["testo"], font=F(10), fill=C["grigio"], width=larga - largo_b - (24 if az else 0))
        fine_corpo = c.bbox(corpo)[3]
        self.b_azione = None
        if az:
            from widget import pulsante_solido
            self.b_azione = pulsante_solido(tk, F, c, az["testo"], False, self.azione, alto=38, bg=C["scheda"], colori=COLORI[az["colore"]], icona=False)
            self.b_azione.configure(width=largo_b)
            c.create_window(LARGA - MARGINE, y + max(0, (fine_corpo - y - 38) // 2), anchor="ne", window=self.b_azione)
        y = max(fine_corpo, y + 38 if az else 0) + 18
        self.schede = []
        ancho = (larga - 14) // 2
        alto_s = ALTO_MINI + 66
        for i, s in enumerate(d["schede"]):
            x0 = MARGINE + i * (ancho + 14)
            normale = ImageTk.PhotoImage(scheda_img(immagini.get(s["immagine"]), ancho, alto_s, C["filo"], C["cap"]))
            sopra = ImageTk.PhotoImage(scheda_img(immagini.get(s["immagine"]), ancho, alto_s, C["azzurro"], C["cap"]))
            self._img += [normale, sopra]
            tag = f"s{i}"
            it = c.create_image(x0, y, anchor="nw", image=normale, tags=(tag,))
            if s["tipo"]:
                r = c.create_text(x0 + 18, y + 17, anchor="w", text=s["tipo"], font=F(8, True), fill=C["titolo"], tags=(tag,))
                bb = c.bbox(r)
                chip = c.create_rectangle(bb[0] - 8, bb[1] - 4, bb[2] + 8, bb[3] + 4, fill=C["fondo"], outline=C["filo"], tags=(tag,))
                c.tag_lower(chip, r)
            if s["riga"]:
                c.create_text(x0 + 12, y + ALTO_MINI + 10, anchor="nw", text=s["riga"], font=F(8), fill=C["muto"], tags=(tag,))
            c.create_text(x0 + 12, y + ALTO_MINI + 28, anchor="nw", text=s["titolo"], font=F(10, True), fill=C["titolo"], width=ancho - 24, tags=(tag,))
            c.tag_bind(tag, "<Button-1>", lambda e, u=s["url"]: self.apri(u))
            c.tag_bind(tag, "<Enter>", lambda e, it=it, im=sopra: (c.itemconfigure(it, image=im), c.configure(cursor="hand2")))
            c.tag_bind(tag, "<Leave>", lambda e, it=it, im=normale: (c.itemconfigure(it, image=im), c.configure(cursor="")))
            self.schede.append(tag)
        if d["schede"]:
            y += alto_s
        y += MARGINE
        c.configure(height=y)
        x_n, x_s = ImageTk.PhotoImage(tondo_x(16, C["fondo"], C["filo2"])), ImageTk.PhotoImage(tondo_x(16, C["evidenza"], C["azzurro"]))
        self._img += [x_n, x_s]
        self.x = c.create_image(LARGA - 14, 14, anchor="ne", image=x_n, tags=("x",))
        c.tag_bind("x", "<Button-1>", lambda e: self.chiudi())
        c.tag_bind("x", "<Enter>", lambda e: (c.itemconfigure(self.x, image=x_s), c.configure(cursor="hand2")))
        c.tag_bind("x", "<Leave>", lambda e: (c.itemconfigure(self.x, image=x_n), c.configure(cursor="")))
        self.f.protocol("WM_DELETE_WINDOW", self.chiudi)
        self.f.bind("<Escape>", lambda e: self.chiudi())
        self.f.update_idletasks()
        try:
            self.f.transient(root)
            px = x if x is not None else root.winfo_rootx() + max(0, (root.winfo_width() - LARGA) // 2)
            self.f.geometry(f"{LARGA}x{y}+{px}+{self._y(root, y)}")
        except Exception:       # noqa: BLE001 - la posizione e' un di piu'
            pass

    @staticmethod
    def _y(root, alto):
        return root.winfo_rooty() + max(0, (root.winfo_height() - alto) // 3)

    def apri(self, url):
        """Il link nel browser: solo https, come tutti i link dell'app."""
        if _https(url):
            self.aperti.append(url)
            try:
                webbrowser.open(url)
            except Exception:       # noqa: BLE001
                pass

    def azione(self):
        a = self.d["azione"]
        if not a:
            return
        if a["tipo"] == "apri":
            self.apri(a["valore"])
            return
        try:                                # «copia»: il link negli appunti (un invito da incollare a un amico)
            self.root.clipboard_clear()
            self.root.clipboard_append(a["valore"])
            self.root.update()
        except Exception:       # noqa: BLE001
            return
        self.b_azione.metti("Copied", False)
        self.f.after(2200, lambda: self.b_azione.winfo_exists() and self.b_azione.metti(a["testo"], False))

    def chiudi(self):
        segna_vista(self.d["id"])
        try:
            self.f.destroy()
        except Exception:       # noqa: BLE001
            pass
        if self.su_chiusa:
            self.su_chiusa()


def avvia(tk, root, F, url=None, su_chiusa=None):
    """Al lancio: legge le novita' in un filo (file e immagini) e, se ce n'e' una nuova, apre la finestra. Senza rete o senza niente di nuovo non fa nulla.
    Mai piu' di 25 s di attesa."""
    url = url or indirizzo()
    if not url:
        return
    risultato = {}

    def lavoro():
        risultato["r"] = carica(url) or False
    threading.Thread(target=lavoro, daemon=True).start()
    prova = [0]

    def guarda():
        prova[0] += 1
        r = risultato.get("r")
        if r is None:
            if prova[0] < 70:
                root.after(350, guarda)
            return
        if r:
            try:
                Novita(tk, root, F, r["dati"], r["immagini"], su_chiusa=su_chiusa)
            except Exception as e:      # noqa: BLE001 - la finestra delle novita' non ferma l'app
                print("novita:", e)
    root.after(350, guarda)


# --- le prove -----------------------------------------------------------------------------------------------------------------------------------------

def _esempio():
    return {"id": "2026-11-25-bring-a-friend", "scade": "2099-12-31", "etichetta": "open beta · help us build it", "titolo": "Bring a friend into the beta",
            "testo": "3 Steps Ahead is free and in open beta, and it gets better with every person who tests it. A friend brings new decks, other formats and the bugs we "
                     "haven't met yet. Send them the link and have them share their games.",
            "immagine": "https://example.org/a.jpg",
            "azione": {"testo": "Copy invite link", "tipo": "copia", "valore": "https://example.org/beta", "colore": "azzurro"},
            "schede": [{"tipo": "article", "riga": "nov 18 · launch", "titolo": "Building the tracker in the open: join and help", "immagine": "https://example.org/b.jpg", "url": "https://example.org/b"},
                       {"tipo": "founding beta", "riga": "50 numbered spots", "titolo": "Join as a founder", "immagine": "https://example.org/c.jpg", "url": "https://example.org/c"}]}


def _immagini_finte():
    from PIL import Image
    return {"https://example.org/a.jpg": Image.new("RGB", (1200, 750), "#1b2f4d"), "https://example.org/b.jpg": Image.new("RGB", (1200, 750), "#33527a"),
            "https://example.org/c.jpg": None}      # una che non si scarica


def prova(vedi=False):
    import tempfile
    import tkinter as tk
    global VISTE
    casi = []
    vero_viste, vero_web = VISTE, webbrowser.open
    VISTE = os.path.join(tempfile.mkdtemp(), "novita_viste.json")
    aperti = []
    webbrowser.open = lambda u, *a, **k: aperti.append(u)
    root = tk.Tk(); root.geometry("1000x800+7000+0")
    F = lambda n, g=False: ("Segoe UI", n, "bold" if g else "normal")
    try:
        d = valida(_esempio())
        casi.append(("il file giusto: titolo, testo, azione e due schede", bool(d) and d["azione"]["tipo"] == "copia" and len(d["schede"]) == 2 and d["etichetta"] == "OPEN BETA · HELP US BUILD IT"))
        casi.append(("negativa: senza id, senza titolo o senza testo non c'e' novita'", valida({**_esempio(), "id": ""}) is None and valida({**_esempio(), "titolo": ""}) is None
                     and valida({**_esempio(), "testo": " "}) is None and valida("x") is None and valida(None) is None))
        r = valida({**_esempio(), "immagine": "http://example.org/a.jpg", "azione": {"testo": "Go", "tipo": "apri", "valore": "http://example.org"},
                    "schede": [{"titolo": "t", "url": "javascript:alert(1)"}, {"titolo": "u", "url": "https://example.org/u", "immagine": "ftp://x"}, {"titolo": "v", "url": "https://example.org/v"}, {"titolo": "w", "url": "https://example.org/w"}]})
        casi.append(("negativa: solo https (l'immagine e l'azione sbagliate si tolgono, il link sbagliato salta la scheda, al massimo due schede)",
                     r["immagine"] == "" and r["azione"] is None and [s["url"] for s in r["schede"]] == ["https://example.org/u", "https://example.org/v"] and r["schede"][0]["immagine"] == ""))
        casi.append(("azione di un tipo sconosciuto: nessuna azione", valida({**_esempio(), "azione": {"testo": "x", "tipo": "scarica", "valore": "https://example.org"}})["azione"] is None))
        casi.append(("una novita' non vista e non scaduta si mostra", da_mostrare(d, visti=[], oggi=datetime.date(2026, 12, 1))))
        casi.append(("negativa: gia' vista non si mostra", not da_mostrare(d, visti=[d["id"]])))
        casi.append(("negativa: scaduta non si mostra (l'ultimo giorno si', il dopo no)", da_mostrare({**d, "scade": "2026-12-31"}, visti=[], oggi=datetime.date(2026, 12, 31))
                     and not da_mostrare({**d, "scade": "2026-12-31"}, visti=[], oggi=datetime.date(2027, 1, 1))))
        casi.append(("una scadenza scritta male non nasconde la novita'", da_mostrare({**d, "scade": "domani"}, visti=[])))
        c = carica("https://example.org/novita.json", leggi=lambda u: _esempio(), scarica=lambda u: _immagini_finte().get(u))
        casi.append(("carica: il file e le sue tre immagini (una non scaricata)", bool(c) and len(c["immagini"]) == 3 and c["immagini"]["https://example.org/c.jpg"] is None))
        casi.append(("negativa: un file illeggibile o senza rete non mostra niente",
                     carica("x", leggi=lambda u: (_ for _ in ()).throw(OSError("no rete"))) is None and carica("x", leggi=lambda u: "non e' un oggetto") is None))
        w = Novita(tk, root, F, d, _immagini_finte(), x=7100)
        root.update()
        testi = [w.c.itemcget(i, "text") for i in w.c.find_all() if w.c.type(i) == "text"]
        casi.append(("la finestra: etichetta, titolo, testo e i titoli delle due schede (anche quella senza immagine)", all(t in testi for t in (
            "OPEN BETA · HELP US BUILD IT", "Bring a friend into the beta", "Building the tracker in the open: join and help", "Join as a founder", "ARTICLE", "FOUNDING BETA"))))
        casi.append(("niente esce dalla tela: ogni elemento sta nella finestra", all(0 <= w.c.bbox(i)[0] and w.c.bbox(i)[2] <= LARGA and w.c.bbox(i)[3] <= int(w.c["height"]) for i in w.c.find_all() if w.c.bbox(i))))
        w.azione(); root.update()
        casi.append(("il pulsante «copia» mette il link negli appunti e dice «Copied»", root.clipboard_get() == "https://example.org/beta" and w.b_azione.testo() == "Copied"))
        w.c.event_generate("<Button-1>", x=MARGINE + 20, y=int(w.c["height"]) - 40); root.update()
        casi.append(("il clic su una scheda apre il suo link nel browser", aperti == ["https://example.org/b"]))
        w.apri("javascript:alert(1)")
        casi.append(("negativa: un link che non e' https non si apre", aperti == ["https://example.org/b"]))
        casi.append(("negativa: prima di chiuderla la novita' non e' vista", d["id"] not in viste()))
        if vedi:
            try:
                import piattaforma
                from PIL import Image
                qui = os.path.join(percorsi.ROOT, "Distribuzione", "modelli", "sito", "img")
                veri = {"https://example.org/a.jpg": "hero_performance.jpg", "https://example.org/b.jpg": "hero_decks.jpg", "https://example.org/c.jpg": "hero_builder.jpg"}
                im_vere = {u: Image.open(os.path.join(qui, n)).convert("RGB") for u, n in veri.items() if os.path.isfile(os.path.join(qui, n))}
                v = Novita(tk, root, F, d, im_vere, x=60)
                v.f.attributes('-alpha', 0.01); v.f.lower(); root.update()
                out = os.path.join(LOGDIR, "novita_anteprima.png")
                v.f.deiconify(); v.f.update(); v.f.update(); piattaforma.foto_finestra(v.c).save(out)
                print("anteprima:", out)
                v.chiudi()
            except Exception as e:      # noqa: BLE001
                print("anteprima non riuscita:", e)
        chiusa = []
        w.su_chiusa = lambda: chiusa.append(1)
        w.chiudi(); root.update()
        casi.append(("la X: la finestra si chiude, la novita' e' vista e non torna", not w.f.winfo_exists() and d["id"] in viste() and chiusa == [1]
                     and not da_mostrare(valida(_esempio()))))
        senza = Novita(tk, root, F, valida({"id": "solo", "titolo": "T", "testo": "Solo testo"}), {}, x=7100)
        root.update()
        casi.append(("una novita' senza immagine, senza azione e senza schede si disegna lo stesso", senza.b_azione is None and not senza.schede and senza.f.winfo_exists()))
        senza.chiudi()
    finally:
        VISTE = vero_viste
        webbrowser.open = vero_web
        root.destroy()
    for n, ok in casi:
        print(("ok    " if ok else "ROSSO ") + n)
    print(f"{sum(1 for _n, ok in casi if ok)}/{len(casi)}")
    return all(ok for _n, ok in casi)


if __name__ == "__main__":
    sys.exit(0 if prova(vedi="--vedi" in sys.argv) else 1)
