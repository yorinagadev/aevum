#!/usr/bin/env python3
"""Aevum - costruisce e aggiorna il catalogo dei romanzi fantasy.
Fonti: Google Books (descrizioni, categorie pulite) e Open Library (copertine, ISBN).
Si tengono solo libri di editori presenti in publishers.txt (esclude da solo il self-publishing),
poi si applicano le regole: niente bambini, audio, ebook, manga, light novel, giochi di ruolo, antologie.
Scrive data/catalog.json e data/report.md
"""
import os, sys, json, time, re, datetime, unicodedata
import requests

UA = "AevumCatalog/1.0 (progetto personale su GitHub)"
START = time.time()
MAX_SECONDS = 4.5 * 3600          # si ferma prima del limite di GitHub
GB_KEY = os.environ.get("GOOGLE_BOOKS_KEY", "").strip()
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
LOG = []

def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.append(line)

def out_of_time():
    return time.time() - START > MAX_SECONDS

# ------------------------------------------------------------------ regole di pulizia
def ents(e): return [x.lower().strip().rstrip('.') for x in e.get('subject',[])]
def pubs(e): return [x.lower() for x in (e.get('publisher') or [])]
def ti(e): return ((e.get('title') or '')+' '+(e.get('original') or '')).lower()
rx=lambda p: re.compile(p)

YA_E=rx(r"young adult|^children: young adult|^children's 12-up|^teen|^ya |teen fantasy|teen fiction|^reading level-grade 1[0-2]")
CHILD_E=rx(r"^juvenile|^children's|^children:|^readers - |^picture books?|^board books?|^early readers?|^chapter books?|^ages? \d|^age \d|^grade|^preschool$|^kindergarten$|^juvenile")
CHILD_PUB=rx(r"children'?s|childrens|puffin|usborne|ladybird|golden books?|barrington stoke|simon spotlight|little simon|grosset|scholastic")
COMIC_E=rx(r"manga|graphic novel|light novel|comic books?|comics & graphic|anime|manhwa|webtoon")
COMIC_T=rx(r"light novel|\(manga\)|manga")
GAME_E=rx(r"plot-your-own|gamebook|game book|role-playing game|rulebook|sourcebook|solo games|game supplement")
GAME_T=rx(r"\b(sourcebook|rulebook|player's handbook|monster manual|dungeon master|campaign setting|adventure module|solo games?)\b")
ANTH_E=rx(r"^anthologies|^anthology|^short stories|^short story|^collected stories|^essays|^collections$")
ANTH_T=rx(r"anthology|year's best|best of the year|nebula awards|omnibus|collected stories|\bshowcase\b|the complete .* stories")
NONFIC_E=rx(r"^biography|^criticism|^leadership$|^philosophy$|^business|^self-help|^foreign language|^education|^world history|^modern history|^history, modern|^history / world|^history$|^imaginary histories|^counterfactual")
FICT_STRONG=rx(r"fantasy fiction|^fiction, fantasy|fiction / fantasy|fiction - fantasy|^fantasy - |^fantasy, |fantastic fiction|epic fantasy|urban fantasy|high fantasy|dark fantasy|fiction_fantasy|science fiction, fantasy|romance - fantasy|fiction, romance, fantasy")
MAGIC_E=rx(r"magia|stregon|strega|streghe|elfi|draghi|drago|vampir|licantrop|mitolog|fantasy|fantastic|incantes|magic|wizard|dragon|elves|elf|fairies|fairy|witch|sorcer|vampire|werewol|mythical|arthurian|goblin|dwarf|dwarves|unicorn|demonolog|necromanc|paranormal|supernatural|gnome|genie|enchant|prophec|quests?|gods|goddess|mythology|legend")
SCIFI_E=rx(r"science fiction|sci-fi|space opera|cyberpunk|star trek|star wars|doctor who|stargate|media tie|novelization|tie-in")
TIEIN_T=rx(r"star trek|star wars|doctor who|stargate|pok[eé]mon|powerpuff|lego|barbie|transformers|my little pony|scooby|spongebob|disney|ben 10|power rangers")
SELFPUB=rx(r"iuniverse|authorhouse|xlibris|createspace|lulu|smashwords|trafford|writer's showcase|1stbooks|booksurge|outskirts|infinity publishing|publishamerica|dorrance|independently published|bookbaby|wheatmark|tate publishing|llumina|booklocker|lightning source|author solutions|archway|balboa press|westbow|page publishing|austin macauley|kindle direct|draft2digital|self-published|self published|cafepress|bookstand|authorhouse|xlibris|vanity|publish america|strategic book|virtualbookworm|aventine press|rainbow ridge|lulu\.com|blurb|ingramspark|bookstand|friesenpress|tellwell|dog ear|ebookit")
DIGITAL=rx(r"open road integrated|ereads|rosetta books|(^|[^a-z])e-?books?([^a-z]|$)|\bdigital\b|kindle|smashwords|draft2digital|bookbaby|endeavour media|bloomsbury reader|head of zeus digital")
AUDIOPUB=rx(r"listening library|highbridge|audioworks|audio|books on tape|recorded books|blackstone|brilliance|tantor|ziplow|naxos|chivers|isis large|clipper")

def decide(e):
    E=ents(e); P=pubs(e); T=ti(e); yr=e.get('first_publish_year') or 0
    if P and all(AUDIOPUB.search(x) for x in P): return 'audio'
    if re.search(r"\b(unabridged|abridged)\b|audio ?(book|cd|cassette)|\bon cd\b|cassette",T): return 'audio'
    if any(COMIC_E.search(x) for x in E) or COMIC_T.search(T): return 'fumetti / manga / light novel'
    if any(GAME_E.search(x) for x in E) or GAME_T.search(T): return 'manuali GdR / librogame'
    if P and all(SELFPUB.search(x) for x in P): return 'self-publishing'
    if yr>=2010 and P and all(SELFPUB.search(x) or DIGITAL.search(x) for x in P): return 'self-publishing / solo digitale'
    if any(ANTH_E.search(x) for x in E) or ANTH_T.search(T): return 'antologie / raccolte / saggi'
    strong=any(FICT_STRONG.search(x) for x in E)
    fictish=any(re.search(r"fiction|novel|stories|romance",x) for x in E)
    if any(NONFIC_E.search(x) for x in E) and (not fictish or any(x in ('leadership','philosophy') or x.startswith('biograph') for x in E)): return 'non fantasy (saggi ecc.)'
    magic=any(MAGIC_E.search(x) for x in E)
    sci=any(SCIFI_E.search(x) for x in E)
    if TIEIN_T.search(T) and not strong: return 'tie-in non fantasy'
    if any(re.search(r"star trek|media tie|movie/tv tie|doctor who|collectionid:st",x) for x in E) and not strong: return 'tie-in non fantasy'
    if sci and not strong and not magic and not any('fantasy' in x for x in E): return 'non fantasy (fantascienza)'
    FD=re.compile(r"dragon|magic|wizard|witch|sorcer|\belf\b|elves|\bfae\b|fairy|vampire|werewol|kingdom|prophec|sword|demon|curse|realm|\bmage\b|drago|draghi|magia|\bmago|strega|streghe|elfi|regno|spada|profezia|incantes|maledizione|stregon|licantrop")
    dsc=(e.get('excerpt') or '')[:700].lower()
    desc_fant=len(set(FD.findall(dsc)))>=2 or len(set(FD.findall(T)))>=1
    if not strong and not magic and not desc_fant and not any('fantasy' in x for x in E): return 'non fantasy (saggi ecc.)'
    ya=any(YA_E.search(x) for x in E)
    ch=any(CHILD_E.search(x) for x in E) or any(CHILD_PUB.search(x) for x in P)
    if ch and not ya:
        return 'bambini / middle grade'
    if not e.get('author_name'): return 'dati incompleti'
    return None

def audience(e):
    E=ents(e)
    return 'ya' if any(YA_E.search(x) for x in E) else 'adulti'


def audience(e):
    return 'ya' if any(YA_E.search(x) for x in ents(e)) else 'adulti'

# ------------------------------------------------------------------ utilita'
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def get(url, params, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=40)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                log("  (limite richieste, aspetto)", url.split("/")[2])
                time.sleep(20 * (i + 1))
                continue
            if r.status_code >= 500:
                time.sleep(5 * (i + 1))
                continue
            log("  errore HTTP", r.status_code, url.split("/")[2])
            return None
        except Exception as ex:
            log("  errore di rete:", str(ex)[:80])
            time.sleep(4 * (i + 1))
    return None

def load_publishers():
    pubs = []
    path = os.path.join(HERE, "publishers.txt")
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        lang, name = line.split(":", 1)
        pubs.append((lang.strip(), name.strip()))
    return pubs

def publisher_ok(doc, patterns):
    return any(p.search(norm(x)) for x in doc.get("publisher", []) for p in patterns)

def clean_text(t, n=700):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t[:n].rsplit(" ", 1)[0] + "..." if len(t) > n else t

def make_doc(key, title, authors, year, cover_i, cover_url, isbn, lang, subjects, publishers, excerpt):
    return {"key": key, "title": title, "original": title, "italian_title": None, "english_title": title,
            "author_name": authors, "first_publish_year": year, "cover_i": cover_i, "cover_url": cover_url,
            "isbn": isbn, "language": [lang], "subject": subjects, "edition_key": [], "publisher": publishers,
            "series": [], "excerpt": excerpt, "snapshot": False}

# ------------------------------------------------------------------ Google Books
GB_LANG = {"en": "eng", "it": "ita"}
GB_URL = "https://www.googleapis.com/books/v1/volumes"

def gb_doc(v):
    i = v.get("volumeInfo", {}); s = v.get("saleInfo", {})
    if s.get("isEbook") or i.get("printType") != "BOOK":
        return None
    lang = GB_LANG.get(i.get("language"))
    if not lang or not i.get("title") or not i.get("authors"):
        return None
    isbn = [x["identifier"] for x in i.get("industryIdentifiers", []) if x.get("type") in ("ISBN_13", "ISBN_10")]
    if not isbn:
        return None
    m = re.match(r"(\d{4})", i.get("publishedDate", "") or "")
    if not m:
        return None
    subjects = []
    for c in i.get("categories", []):
        subjects.append(c)
        subjects.extend(p.strip() for p in c.split("/") if p.strip())
    img = (i.get("imageLinks") or {}).get("thumbnail", "")
    cover = img.replace("http://", "https://").replace("&edge=curl", "") if img else None
    title = i["title"] + (": " + i["subtitle"] if i.get("subtitle") else "")
    exc = clean_text(i.get("description", ""))
    return make_doc("/works/GB" + v["id"], title, i["authors"], int(m.group(1)), None, cover, isbn, lang,
                    subjects, [i["publisher"]] if i.get("publisher") else [], exc if len(exc) >= 40 else "")

GB_REQ = 0
GB_BUDGET = 780          # la quota gratuita di Google e' circa 1000 richieste al giorno

def gb_query(q, lang, pages=8, patterns=None, tag=None):
    global GB_REQ
    out, fails, start = [], 0, 0
    for p in range(pages):
        if out_of_time():
            break
        if GB_REQ >= GB_BUDGET:
            return out, "budget"
        params = {"q": q, "langRestrict": lang, "printType": "books", "maxResults": 40, "startIndex": start}
        if GB_KEY:
            params["key"] = GB_KEY
        d = get(GB_URL, params)
        GB_REQ += 1
        time.sleep(0.6)
        if d is None:
            fails += 1
            if fails >= 2:
                return out, False
            continue
        items = d.get("items") or []
        if not items:
            if p == 0:
                log("  (Google non ha restituito risultati per:", q[:60] + ")")
            break
        for v in items:
            doc = gb_doc(v)
            if doc and doc["language"][0] != GB_LANG[lang]:
                continue
            if doc and tag and tag not in doc["subject"]:
                doc["subject"].append(tag)
            if doc and (patterns is None or publisher_ok(doc, patterns)):
                out.append(doc)
        start += len(items)
        if start >= int(d.get("totalItems") or 0):
            break
    return out, True

# ------------------------------------------------------------------ Open Library
OL_LANG = {"en": "eng", "it": "ita"}

def ol_query(pub, lang, patterns, pages=4):
    out = []
    for p in range(1, pages + 1):
        if out_of_time():
            break
        d = get("https://openlibrary.org/search.json", {
            "q": 'subject:fantasy AND publisher:"%s" AND language:%s' % (pub, OL_LANG[lang]),
            "sort": "new", "limit": 100, "page": p,
            "fields": "key,title,author_name,first_publish_year,cover_i,isbn,language,subject,publisher,edition_key"})
        time.sleep(1.1)
        if not d:
            break
        docs = d.get("docs") or []
        for x in docs:
            if not (x.get("title") and x.get("author_name") and x.get("first_publish_year") and x.get("isbn")):
                continue
            langs = x.get("language") or []
            if OL_LANG[lang] not in langs:
                continue
            doc = make_doc(x["key"], x["title"], x["author_name"], x["first_publish_year"], x.get("cover_i"), None,
                           x["isbn"][:6], OL_LANG[lang], x.get("subject", [])[:40], x.get("publisher", [])[:10], "")
            doc["edition_key"] = x.get("edition_key", [])[:5]
            if publisher_ok(doc, patterns):
                out.append(doc)
        if len(docs) < 100:
            break
    return out

def ol_enrich(docs, cap=7000):
    n = 0
    for d in sorted(docs, key=lambda x: -x["first_publish_year"]):
        if n >= cap or out_of_time():
            break
        if d.get("excerpt") or d.get("no_desc") or not d["key"].startswith("/works/OL"):
            continue
        j = get("https://openlibrary.org" + d["key"] + ".json", {})
        time.sleep(1.1)
        n += 1
        if not j:
            continue
        desc = j.get("description")
        if isinstance(desc, dict):
            desc = desc.get("value", "")
        t = clean_text(desc or "")
        if len(t) >= 40:
            d["excerpt"] = t
        else:
            d["no_desc"] = True
    log("descrizioni aggiunte da Open Library (tentativi):", n)

# ------------------------------------------------------------------ unione e salvataggio
def dedupe_key(d):
    return norm(d["title"]) + "|" + norm(d["author_name"][0])

def merge(into, new):
    for d in new:
        k = dedupe_key(d)
        cur = into.get(k)
        if not cur:
            into[k] = d
            continue
        for f in ("excerpt", "cover_url", "cover_i"):
            if not cur.get(f) and d.get(f):
                cur[f] = d[f]
        cur["isbn"] = list(dict.fromkeys(cur["isbn"] + d["isbn"]))[:8]
        cur["subject"] = list(dict.fromkeys(cur["subject"] + d["subject"]))[:60]
        cur["publisher"] = list(dict.fromkeys(cur["publisher"] + d["publisher"]))[:10]
        if len(cur["language"]) == 1 and d["language"][0] not in cur["language"]:
            cur["language"] += d["language"]
        if d["first_publish_year"] and d["first_publish_year"] < cur["first_publish_year"]:
            cur["first_publish_year"] = d["first_publish_year"]

GENERIC = ['subject:"Fantasy / Epic"', 'subject:"Fantasy / Dark Fantasy"', 'subject:"Fantasy / Paranormal"',
           'subject:"Fantasy / Romance"', 'subject:"Fantasy / Action & Adventure"', 'subject:"Fantasy / Historical"',
           'subject:"Fantasy / Contemporary"', 'subject:"Fantasy / Humorous"', 'subject:"Fantasy / Arthurian"',
           'subject:"Fantasy / Urban"', 'subject:"Fantasy / Fairy Tales"', 'subject:"Fantasy / Wizards & Witches"']

KW_IT = ["drago", "magia", "mago", "strega", "elfi", "regno", "vampiri", "lupo mannaro", "spada", "profezia", "guerra", "principessa",
         "re", "oscurita", "fate", "demoni", "viaggio", "maledizione", "assassino", "isola", "foresta", "impero", "ladro", "romanzo"]
KW_EN = ["dragon", "magic", "wizard", "witch", "elves", "kingdom", "vampire", "werewolf", "sword", "prophecy", "war", "princess",
         "king", "darkness", "fae", "demon", "quest", "curse", "assassin", "island", "forest", "empire", "thief", "novel"]

def prova():
    """Test rapido (circa 1 minuto): mostra cosa risponde Google Books e perche' scarta i libri."""
    os.makedirs(DATA, exist_ok=True)
    righe = ["# Prova Google Books", "", "Chiave presente: " + ("si (%d caratteri)" % len(GB_KEY) if GB_KEY else "NO"), ""]
    tests = [("en", 'subject:fantasy inpublisher:"Tor Books"'), ("it", 'subject:fantasy inpublisher:"Mondadori"'),
             ("en", "subject:fantasy"), ("it", "romanzo fantasy")]
    for lang, q in tests:
        params = {"q": q, "langRestrict": lang, "printType": "books", "maxResults": 40}
        if GB_KEY:
            params["key"] = GB_KEY
        righe.append("## " + lang + " - " + q)
        try:
            r = requests.get(GB_URL, params=params, headers={"User-Agent": UA}, timeout=40)
        except Exception as ex:
            righe.append("errore di rete: " + str(ex)[:150]); righe.append(""); continue
        righe.append("HTTP %d" % r.status_code)
        try:
            d = r.json()
        except Exception:
            righe.append("risposta non leggibile: " + r.text[:200]); righe.append(""); continue
        if r.status_code != 200:
            righe.append("messaggio di Google: " + json.dumps(d.get("error", d), ensure_ascii=False)[:500]); righe.append(""); continue
        items = d.get("items") or []
        righe.append("totalItems=%s, restituiti=%d" % (d.get("totalItems"), len(items)))
        why = {}
        for v in items:
            i = v.get("volumeInfo", {}); s = v.get("saleInfo", {})
            if s.get("isEbook"): m = "isEbook=true"
            elif i.get("printType") != "BOOK": m = "printType diverso"
            elif i.get("language") not in GB_LANG: m = "lingua " + str(i.get("language"))
            elif not i.get("authors"): m = "senza autore"
            elif not [x for x in i.get("industryIdentifiers", []) if x.get("type") in ("ISBN_13", "ISBN_10")]: m = "senza ISBN"
            elif not re.match(r"\d{4}", i.get("publishedDate", "") or ""): m = "senza anno"
            else: m = "ACCETTATO"
            why[m] = why.get(m, 0) + 1
        righe.append("motivi: " + json.dumps(why, ensure_ascii=False))
        for v in items[:4]:
            i = v.get("volumeInfo", {})
            righe.append("- %s | editore: %s | ebook: %s | %s" % (i.get("title", "?")[:50], i.get("publisher"),
                         v.get("saleInfo", {}).get("isEbook"), i.get("publishedDate")))
        righe.append(""); time.sleep(1)
    righe.append("## Prova con la funzione vera dello script")
    for lang, q in [("en", 'subject:fantasy inpublisher:"Tor Books"'), ("it", 'subject:fantasy inpublisher:"Mondadori"'), ("it", 'subject:"Fantasy / Epic"')]:
        docs, ok = gb_query(q, lang, pages=2)
        righe.append("%s | %s -> libri accettati: %d (con trama: %d)" % (lang, q, len(docs), sum(1 for x in docs if x.get("excerpt"))))
    righe.append("")
    open(os.path.join(DATA, "prova.md"), "w", encoding="utf-8").write("\n".join(righe))
    print("\n".join(righe))


def italiano():
    """Giro solo italiano (circa 10 minuti): mostra cosa entra e cosa viene scartato, con esempi."""
    os.makedirs(DATA, exist_ok=True)
    plan = [("romanzo fantasy " + k, "it", None) for k in KW_IT] + [("fantasy " + k + " romanzo", "it", None) for k in KW_IT[:12]]
    pats = [re.compile(r"\b" + re.escape(norm(n)) + r"\b") for l, n in load_publishers() if l == "it"]
    plan += [('fantasy inpublisher:"%s"' % n, "it", pats) for l, n in load_publishers() if l == "it"][:25]
    raw, kept, why, samples = {}, 0, {}, {}
    for q, lang, pt in plan:
        docs, ok = gb_query(q, lang, pages=5, patterns=pt, tag=("Fantasy" if pt else None))
        for d in docs:
            raw[dedupe_key(d)] = d
        log("Google Books it", q, "->", len(docs))
        if ok is not True:
            log("Google si e' fermato:", ok)
            break
    for d in raw.values():
        r = decide(d)
        if r:
            why[r] = why.get(r, 0) + 1
            samples.setdefault(r, [])
            if len(samples[r]) < 10:
                samples[r].append("%s | %s | categorie: %s | editore: %s" % (d["title"][:50], ", ".join(d["author_name"])[:30],
                                  "; ".join(d["subject"][:4])[:90], (d["publisher"] or ["-"])[0]))
        else:
            kept += 1
    senza_ed = sum(1 for d in raw.values() if not d["publisher"])
    righe = ["# Giro solo italiano", "", "Libri italiani trovati (senza doppioni): %d" % len(raw),
             "Accettati dalle regole: %d" % kept, "Senza editore indicato da Google: %d" % senza_ed, "", "## Scartati per motivo"]
    for k, v in sorted(why.items(), key=lambda x: -x[1]):
        righe.append("- %s: %d" % (k, v))
    righe.append("")
    for k, v in samples.items():
        righe.append("### Esempi scartati: " + k)
        righe += ["- " + s for s in v]
        righe.append("")
    righe.append("## Registro")
    righe += LOG[-120:]
    open(os.path.join(DATA, "italiano.md"), "w", encoding="utf-8").write("\n".join(righe))
    print("\n".join(righe[:40]))

def main():
    os.makedirs(DATA, exist_ok=True)
    pubs = sorted(load_publishers(), key=lambda x: x[0] != "it")
    patterns = [re.compile(r"\b" + re.escape(norm(n)) + r"\b") for _, n in pubs]
    store = {}
    path = os.path.join(DATA, "catalog.json")
    if os.path.exists(path):
        for d in json.load(open(path, encoding="utf-8")):
            store[dedupe_key(d)] = d
    log("libri gia' presenti:", len(store))
    found = []
    gb_ok = True
    # 1) Google Books: prima sottogeneri e parole chiave (italiano per primo), poi editori
    plan = []
    for kw in KW_IT:
        plan.append(("romanzo fantasy " + kw, "it", 10, None))
    for lang, name in pubs:
        if lang == "it":
            plan.append(('fantasy inpublisher:"%s"' % name, lang, 5, "Fantasy"))
    for kw in KW_IT:
        plan.append(("fantasy " + kw + " romanzo", "it", 5, None))
    for q in GENERIC:
        plan.append((q, "en", 10, "Fantasy"))
    for kw in KW_EN:
        plan.append(("subject:fantasy " + kw, "en", 10, "Fantasy"))
    for lang, name in pubs:
        if lang != "it":
            plan.append(('fantasy inpublisher:"%s"' % name, lang, 3, "Fantasy"))
    for q, lang, pg, tg in plan:
        if out_of_time() or gb_ok is not True:
            break
        pat = patterns if "inpublisher" in q else None
        docs, gb_ok = gb_query(q, lang, pages=pg, patterns=pat, tag=tg)
        found += docs
        log("Google Books", lang, q, "->", len(docs))
    log("richieste a Google Books usate:", GB_REQ)
    if gb_ok == "budget":
        log("Google Books: mi fermo al limite giornaliero di sicurezza, il resto alla prossima volta.")
    elif gb_ok is False:
        log("ATTENZIONE: Google Books ha smesso di rispondere (chiave o limite giornaliero).")
    # 3) Open Library, per editore
    for lang, name in pubs:
        if out_of_time():
            break
        docs = ol_query(name, lang, patterns)
        found += docs
        log("Open Library", lang, name, "->", len(docs))
    log("libri trovati in questo giro (prima della pulizia):", len(found))
    merge(store, found)
    all_docs = list(store.values())
    ol_enrich(all_docs)
    # pulizia con le regole
    reasons, kept = {}, []
    for d in all_docs:
        r = decide(d)
        if r:
            reasons[r] = reasons.get(r, 0) + 1
            continue
        if not d.get("excerpt"):
            reasons["senza trama (tenuto, ma non in Scopri)"] = reasons.get("senza trama (tenuto, ma non in Scopri)", 0) + 1
        d["audience"] = audience(d)
        kept.append(d)
    kept.sort(key=lambda d: (-d["first_publish_year"], norm(d["title"])))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, separators=(",", ":"))
    meta = {"aggiornato": datetime.date.today().isoformat(), "libri": len(kept),
            "italiano": sum(1 for d in kept if "ita" in d["language"]),
            "dal_2020": sum(1 for d in kept if d["first_publish_year"] >= 2020),
            "ya": sum(1 for d in kept if d["audience"] == "ya")}
    json.dump(meta, open(os.path.join(DATA, "meta.json"), "w"), ensure_ascii=False)
    rep = ["# Rapporto catalogo " + meta["aggiornato"], "", "Libri nel catalogo: %d" % meta["libri"],
           "In italiano: %d" % meta["italiano"], "Pubblicati dal 2020: %d" % meta["dal_2020"],
           "Young adult: %d" % meta["ya"], "", "## Scartati o segnalati"]
    rep += ["- %s: %d" % (k, v) for k, v in sorted(reasons.items(), key=lambda x: -x[1])]
    rep += ["", "## Registro", ""] + ["    " + l for l in LOG[-400:]]
    open(os.path.join(DATA, "report.md"), "w", encoding="utf-8").write("\n".join(rep))
    log("FINITO:", meta)

if __name__ == "__main__":
    if "--italiano" in sys.argv:
        italiano()
    elif "--prova" in sys.argv:
        prova()
    else:
        main()
