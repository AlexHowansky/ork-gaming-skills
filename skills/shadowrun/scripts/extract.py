#!/usr/bin/env python3
"""Extract Shadowrun 6th Edition reference data from the yjeroen/foundry-shadowrun6-eden system release zip into
compact, grep-friendly text files: one record per line, pipe-delimited, labeled fields. The system ships only three
small compendium packs; the rest comes from its English language file and the tables in module/config.js. Only those
files are fetched from the zip (with HTTP range requests). The JavaScript is parsed as data, never executed."""
import argparse
import html
import io
import json
import re
import struct
import sys
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Dict

REPO = "yjeroen/foundry-shadowrun6-eden"
UA = {"User-Agent": "ork-gaming-skills-extract"}
CONFIG, STATUSES, LANG = "module/config.js", "module/statusEffects.js", "lang/en.json"


def asset_name(tag: str) -> str:
    return f"shadowrun6-eden-{tag}.zip"


def asset_url(tag: str) -> str:
    return f"https://github.com/{REPO}/releases/download/{tag}/{asset_name(tag)}"


def fetch(url: str, headers=None) -> bytes:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"error: {url}: HTTP {e.code} {e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"error: {url}: {e.reason}")


def latest_tag() -> str:
    """Newest non-draft, non-prerelease tag that has a shadowrun6-eden-release-*.zip."""
    for r in json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases?per_page=20")):
        if not r.get("draft") and not r.get("prerelease") and any(
                x["name"] == asset_name(r["tag_name"]) for x in r.get("assets", [])):
            return r["tag_name"]
    sys.exit("error: no release with a shadowrun6-eden zip found")


class HttpRangeFile(io.RawIOBase):
    """Read-only, seekable view of a remote file that fetches only the byte ranges it is asked for."""

    def __init__(self, url):
        req = urllib.request.Request(url, headers={**UA, "Range": "bytes=0-0"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status != 206:
                    raise ValueError("server ignored the Range header")
                self.url = r.geturl()  # follow the release-asset redirect once
                self.size = int(r.headers["Content-Range"].rsplit("/", 1)[1])
        except urllib.error.HTTPError as e:
            sys.exit(f"error: {url}: HTTP {e.code} {e.reason}")
        except urllib.error.URLError as e:
            sys.exit(f"error: {url}: {e.reason}")
        self.pos = 0
        self.fetched = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n=-1):
        end = self.size if n is None or n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        data = fetch(self.url, {"Range": f"bytes={self.pos}-{end - 1}"})
        self.fetched += len(data)
        self.pos += len(data)
        return data

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def open_files(tag: str) -> Dict[str, bytes]:
    """The zip members this script needs, keyed by name. Uses range requests so the ~75 MB of art is never downloaded;
    falls back to the whole zip if the server doesn't support ranges. Nothing is written to disk."""
    url = asset_url(tag)
    try:
        f = HttpRangeFile(url)
        zf = zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16))
    except ValueError:
        f = None
        zf = zipfile.ZipFile(io.BytesIO(fetch(url)))
    out = {}
    for info in zf.infolist():
        if info.filename in (CONFIG, STATUSES, LANG) or (info.filename.startswith("packs/") and not info.is_dir()):
            out[info.filename] = zf.read(info)
    for name in (CONFIG, STATUSES, LANG):
        if name not in out:
            sys.exit(f"error: {name} not found in {asset_name(tag)}; the system's layout has changed")
    got = f.fetched if f else sum(i.compress_size for i in zf.infolist())
    print(f"{tag}: {got / 1e6:.1f} MB fetched", file=sys.stderr)
    return out


# ---------------------------------------------------------------- LevelDB (read-only, stdlib)

def varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        s += 7
        if c < 0x80:
            return r, i


def snappy(b):
    _, i = varint(b, 0)
    out = bytearray()
    while i < len(b):
        t = b[i]
        i += 1
        k = t & 3
        if k == 0:  # literal
            n = t >> 2
            if n >= 60:
                nb = n - 59
                n = int.from_bytes(b[i:i + nb], "little")
                i += nb
            n += 1
            out += b[i:i + n]
            i += n
            continue
        if k == 1:
            n, off = ((t >> 2) & 7) + 4, ((t >> 5) << 8) | b[i]
            i += 1
        elif k == 2:
            n, off = (t >> 2) + 1, int.from_bytes(b[i:i + 2], "little")
            i += 2
        else:
            n, off = (t >> 2) + 1, int.from_bytes(b[i:i + 4], "little")
            i += 4
        for _ in range(n):  # copies may overlap their own output
            out.append(out[-off])
    return bytes(out)


def read_block(b, off, size):
    raw = b[off:off + size]
    ctype = b[off + size]
    if ctype == 0:
        return raw
    if ctype == 1:
        return snappy(raw)
    raise ValueError(f"unsupported LevelDB block compression {ctype}")


def block_entries(blk):
    restarts = struct.unpack("<I", blk[-4:])[0]
    end = len(blk) - 4 - 4 * restarts
    i, key = 0, b""
    while i < end:
        shared, i = varint(blk, i)
        unshared, i = varint(blk, i)
        vlen, i = varint(blk, i)
        key = key[:shared] + blk[i:i + unshared]
        i += unshared
        yield key, blk[i:i + vlen]
        i += vlen


def sstable(b):
    """Yield (key, seq, type, value) from an .ldb table file."""
    footer = b[-48:]
    _, i = varint(footer, 0)  # metaindex handle
    _, i = varint(footer, i)
    ioff, i = varint(footer, i)
    isize, i = varint(footer, i)
    for _, handle in block_entries(read_block(b, ioff, isize)):
        off, j = varint(handle, 0)
        size, _ = varint(handle, j)
        for ikey, v in block_entries(read_block(b, off, size)):
            tag = int.from_bytes(ikey[-8:], "little")
            yield ikey[:-8], tag >> 8, tag & 0xFF, v


def wal(b):
    """Yield (key, seq, type, value) from a .log write-ahead log."""
    BLOCK = 32768
    i, rec = 0, b""
    while i + 7 <= len(b):
        if BLOCK - i % BLOCK < 7:  # block trailer padding
            i += BLOCK - i % BLOCK
            continue
        n, t = struct.unpack("<H", b[i + 4:i + 6])[0], b[i + 6]
        if t == 0:  # zero padding / preallocated space
            i += BLOCK - i % BLOCK
            continue
        rec += b[i + 7:i + 7 + n]
        i += 7 + n
        if t in (1, 4):  # FULL or LAST fragment: a complete WriteBatch
            seq, count = struct.unpack("<QI", rec[:12])
            j = 12
            for k in range(count):
                kind = rec[j]
                kl, j = varint(rec, j + 1)
                key = rec[j:j + kl]
                j += kl
                v = None
                if kind == 1:
                    vl, j = varint(rec, j)
                    v = rec[j:j + vl]
                    j += vl
                yield key, seq + k, kind, v
            rec = b""


def read_pack(files: Dict[str, bytes], pack: str) -> Dict[str, dict]:
    """All live documents in packs/<pack>/, keyed by LevelDB key (e.g. '!items!<id>')."""
    best = {}
    for name, data in files.items():
        m = re.fullmatch(rf"packs/{re.escape(pack)}/[^/]+\.(ldb|log)", name)
        if not m:
            continue
        for key, seq, kind, v in (sstable(data) if m.group(1) == "ldb" else wal(data)):
            if key not in best or seq > best[key][0]:
                best[key] = (seq, kind, v)
    return {k.decode(): json.loads(v) for k, (_, kind, v) in sorted(best.items()) if kind == 1}


def packs(files: Dict[str, bytes]):
    return sorted({m.group(1) for n in files for m in [re.match(r"packs/([^/]+)/", n)] if m})


# ---------------------------------------------------------------- JavaScript literals (parsed, never executed)

class New(list):
    """Arguments of a `new Name(...)` expression."""

    def __init__(self, name, args):
        super().__init__(args)
        self.name = name


class Expr(str):
    """Source text of an expression that isn't a literal, e.g. a game.settings.get() call."""


class JS:
    """Reader for the object, array and constructor literals in the system's config tables."""

    def __init__(self, src, pos=0):
        self.s, self.i = src, pos

    def error(self, what):
        line = self.s.count("\n", 0, self.i) + 1
        raise ValueError(f"line {line}: expected {what}, found {self.s[self.i:self.i + 30]!r}")

    def ws(self):
        m = re.compile(r"(?:\s+|//[^\n]*|/\*.*?\*/)*", re.S).match(self.s, self.i)
        self.i = m.end()

    def peek(self, tok):
        self.ws()
        return self.s.startswith(tok, self.i)

    def take(self, tok):
        if not self.peek(tok):
            return False
        self.i += len(tok)
        return True

    def need(self, tok):
        if not self.take(tok):
            self.error(tok)

    def match(self, rx):
        self.ws()
        m = re.compile(rx).match(self.s, self.i)
        if m:
            self.i = m.end()
        return m

    def string(self):
        m = self.match(r""""((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)'""")
        if not m:
            self.error("a string")
        text = m.group(1) if m.group(1) is not None else m.group(2)
        return re.sub(r"\\(.)", r"\1", text)

    def skip(self, stops):
        """Skip source text up to one of the characters in `stops` outside any brackets, strings and comments."""
        depth, start = 0, self.i
        while True:
            self.ws()
            if self.i >= len(self.s):
                self.error("end of expression")
            c = self.s[self.i]
            if depth == 0 and c in stops:
                return self.s[start:self.i].strip()
            if c in "\"'":
                self.string()
                continue
            if c == "`":
                m = re.compile(r"`(?:[^`\\]|\\.)*`", re.S).match(self.s, self.i)
                if not m:
                    self.error("a template string")
                self.i = m.end()
                continue
            depth += (c in "([{") - (c in ")]}")
            self.i += 1

    def items(self, close):
        out = []
        while not self.take(close):
            out.append(self.value())
            if not self.take(","):
                self.need(close)
                break
        return out

    def object(self):
        out = {}
        while not self.take("}"):
            if self.match(r"(?:async\s+)?[\w$]+\s*(?=\()"):  # method: skip its parameters and body
                self.need("(")
                self.skip(")")
                self.need(")")
                self.need("{")
                self.skip("}")
                self.need("}")
            else:
                key = self.string() if self.peek('"') or self.peek("'") else None
                if key is None:
                    m = self.match(r"[\w$]+")
                    if not m:
                        self.error("a property name")
                    key = m.group()
                self.need(":")
                out[key] = self.value()
            if not self.take(","):
                self.need("}")
                break
        return out

    def value(self):
        start = self.i
        if self.take("{"):
            return self.object()
        if self.take("["):
            return self.items("]")
        m = self.match(r"new\s+(\w+)\s*\(")
        if m:
            return New(m.group(1), self.items(")"))
        if self.peek('"') or self.peek("'"):
            return self.string()
        m = self.match(r"(true|false|null|-?\d+(?:\.\d+)?)\s*(?=[,}\])])")
        if m:
            t = m.group(1)
            return {"true": True, "false": False, "null": None}[t] if t[0] in "tfn" else float(t) if "." in t else int(t)
        self.i = start
        return Expr(self.skip(",}])"))


def js_table(src, start, name):
    """The non-empty literal that follows the first match of regex `start`."""
    m = re.compile(start, re.M).search(src)
    if not m:
        sys.exit(f"error: {name} not found; the system's source layout has changed")
    try:
        v = JS(src, m.end()).value()
    except ValueError as e:
        sys.exit(f"error: can't read {name}: {e}")
    if not v or isinstance(v, Expr):
        sys.exit(f"error: {name} is empty or not a literal; the system's source layout has changed")
    return v


# ---------------------------------------------------------------- text

TAG_BLOCK = re.compile(r"</?(p|div|li|ul|ol|h[1-6]|tr|table|thead|tbody|section|blockquote)\b[^>]*>", re.I)


def clean(s) -> str:
    if not s or not isinstance(s, str):
        return ""
    # instructions for operating the Foundry sheet, not rules
    s = re.sub(r"<blockquote>(?:(?!</blockquote>).)*?SYSTEM NOTE.*?</blockquote>", "", s, flags=re.S)
    s = re.sub(r"@(\w+)\[([^\]]+)\](?:\{([^}]*)\})?", lambda m: m.group(3) or m.group(2), s)
    s = re.sub(r"<h[1-6][^>]*>(.*?)</h[1-6]>", r" /[\1]/ ", s, flags=re.S | re.I)
    s = re.sub(r"<[hb]r\s*/?>", " / ", s, flags=re.I)
    s = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", ",", s, flags=re.I)
    s = re.sub(r"</tr>", ";", s, flags=re.I)
    s = TAG_BLOCK.sub(" / ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("|", "¦")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" ([,.;:)])", r"\1", s)
    s = re.sub(r"( /)+ (?=/ )", " ", s)
    return re.sub(r"^(\s*/\s)+|(\s/\s*)+$", "", s).strip()


def rec(*fields) -> str:
    return "|".join(str(f) for f in fields if f not in (None, ""))


def lab(k, v):
    v = clean(str(v)) if v not in (None, "") else ""
    return f"{k}:{v}" if v else ""


# ---------------------------------------------------------------- formatters

ATTRS = {"a": "Attack", "s": "Sleaze", "d": "Data Processing", "f": "Firewall", "deviceRating": "Device Rating",
         "encryptionRating": "Encryption Rating", "rating": "Device Rating", "piloting": "Piloting"}
WHEN = {"PRE": "before the roll", "POST": "after the roll", "ANYTIME": "any time"}
TARGETS = {"yourself": "yourself", "living_network": "living network", "ic": "IC", "techno": "technomancer",
           "physical": "physical location"}
MOD_TYPES = {"weapon_mod": "weapon mod", "accessory_weapon": "weapon accessory", "armor_mod": "armor mod"}
QUALITY_NAMES = {"Build Tough": "Built Tough"}  # upstream typo


class Extractor:
    def __init__(self, files):
        self.files = files
        self.en = json.loads(files[LANG].decode("utf-8"))
        self.sr = self.need(self.en, "shadowrun6")
        self.config = files[CONFIG].decode("utf-8")
        self.out = defaultdict(list)

    @staticmethod
    def need(o, *path):
        """A value from the language file; missing ones are an error, so renamed keys can't silently drop data."""
        for k in path:
            if not isinstance(o, dict) or k not in o:
                sys.exit(f"error: {'.'.join(path)} not found in {LANG}; the system's source layout has changed")
            o = o[k]
        return o

    def table(self, name):
        return js_table(self.config, rf"^\s*{name}\s*=\s*(?:new Map\()?", f"{CONFIG} {name}")

    def add(self, fname, *fields):
        self.out[fname].append(rec(*fields))

    def attr(self, key):
        return ATTRS.get(key) or self.need(self.en, "attrib", key)

    def pool(self, *keys):
        names = [self.attr(k) for k in keys if k]
        return f"{names[0]} × 2" if len(names) == 2 and names[0] == names[1] else " + ".join(names)

    def skill(self, key, spec=None):
        name = self.need(self.en, "skill", key)
        return f"{name} ({self.need(self.sr, 'special', key, spec)})" if spec else name

    def source(self, code, page=0):
        if not code:
            return ""
        return self.need(self.en, "PDF", "book", code) + (f" p.{page}" if page else "")

    # -- Matrix and combat

    def matrix_actions(self):
        text = self.need(self.sr, "matrixaction")
        for table, book in (("MATRIX_ACTIONS", "core"), ("MATRIX_ACTIONS_HS", "hack_slash")):
            for key, a in self.table(table).items():
                t = self.need(text, key)
                defense = self.pool(a["attr1"], a["attr2"])
                if a.get("IC"):  # intrusion countermeasures share the table; the system rolls a host's rating x 2
                    self.add("ic", t["name"], "IC", lab("act", "Major" if a["major"] else "Minor"),
                             lab("test", "Host Rating × 2"), lab("def", defense), lab("src", self.source(book)),
                             clean(t["hint"]))
                    continue
                test = ""
                if a["skill"] and a["attrib"]:  # no attribute: nothing to roll
                    test = f"{self.skill(a['skill'], a['specialization'])} + {self.attr(a['attrib'])}"
                alt = self.pool(a.get("attr1_alt"), a.get("attr2_alt"))
                if alt and alt != defense:
                    defense += f" or {alt} (higher)"
                access = [n for n in ("outsider", "user", "admin") if a[n] is True]
                errata = any(isinstance(a[n], Expr) for n in ("outsider", "user", "admin"))
                notes = [t["hint"]]
                notes += [t[k] for k in ("defense_test", "link_locked") if t.get(k)]
                if errata:
                    notes.append("Errata note from the Foundry system: Outsider-only access is likely an oversight in "
                                 "Hack & Slash; it offers Outsider/User/Admin as an option, as for Data Spike and Tarpit.")
                self.add("matrix-actions", t["name"], "matrix action",
                         lab("act", ("Major" if a["major"] else "Minor") + (", Anytime" if a.get("anytime") else "")),
                         lab("test", test), lab("def", defense), lab("thr", a["threshold"] or ""),
                         lab("access", "/".join(n.capitalize() for n in access)),
                         lab("legal", "Illegal" if a["illegal"] else "Legal"),
                         lab("linked", self.attr(a["linkedAttr"]) if a["linkedAttr"] else ""),
                         lab("tgt", ", ".join(TARGETS.get(x, x) for x in a["targets"])),
                         lab("src", self.source(book)), " / ".join(clean(n) for n in notes))

    def combat_actions(self):
        for key, a in self.table("COMBAT_ACTIONS").items():
            t = self.need(self.sr, "action", key)
            who = "Awakened" if a.get("isAwakened") else "Technomancer" if a.get("isTechno") else ""
            self.add("combat-actions", t["name"], "combat action",
                     lab("act", ("Major" if a["major"] else "Minor") + (", Anytime" if a.get("anytime") else "")),
                     lab("req", who), clean(t["hint"]))

    def programs(self):
        for p in self.table("PROGRAMS"):
            key, kind = p
            t = self.need(self.sr, "program", key)
            self.add("programs", t["name"], "hacking program" if kind else "basic program",
                     lab("legal", "Illegal" if kind else "Legal"), clean(t["desc"]))

    def edge(self):
        for b in self.table("EDGE_BOOSTS"):
            cost, key, when = b[:3]
            target = "opponent's roll allowed" if len(b) > 3 else ""
            self.add("edge", self.need(self.sr, "edge_boost", key), "edge boost", lab("cost", f"{cost} Edge"),
                     lab("when", WHEN[when]), lab("tgt", target))
        for a in self.table("EDGE_ACTIONS"):
            cost, key, cat = a[:3]
            self.add("edge", self.need(self.sr, "edge_action", key), "edge action", lab("cost", f"{cost} Edge"),
                     lab("cat", cat.capitalize()), lab("skill", self.skill(a[3]) if len(a) > 3 else ""))

    def skills(self):
        for key, d in self.table("ATTRIB_BY_SKILL"):
            specs = self.sr["special"].get(key) or {}
            self.add("skills", self.skill(key), "skill", lab("attr", self.attr(d[0])),
                     lab("untrained", "yes" if d[1] else "no"),
                     lab("specs", ", ".join(v for v in specs.values() if isinstance(v, str))))

    def complex_forms(self):
        for key, f in self.need(self.table("COMPLEX_FORMS"), "list").items():
            skill, spec, a1, a2 = (list(f) + [None])[:4]
            thr = f[4] if len(f) > 4 else ""
            self.add("complex-forms", key.replace("_", " ").title(), "complex form",
                     lab("test", f"{self.skill(skill, spec)} + Resonance" if skill else ""),
                     lab("def", self.pool(a1, a2)), lab("thr", thr))

    def statuses(self):
        seen = {}
        for s in js_table(self.files[STATUSES].decode("utf-8"), r"^export default\s*", STATUSES):
            key = s["name"]
            if key.startswith("EFFECT.Status"):  # Foundry's own labels
                name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", key[len("EFFECT.Status"):])
            else:
                name = self.need(self.en, *key.split("."))
            levels = "yes" + (f" (max {s['maxLevel']})" if s.get("maxLevel") else "") if s.get("hasLevels") else ""
            seen[name] = seen.get(name) or levels
        for name, levels in seen.items():
            self.add("statuses", name, "status", lab("levels", levels))

    # -- compendium packs

    def packs(self):
        for pack, fmt in (("gear_mods", self.gear_mod), ("qualities", self.quality), ("sprite_powers", self.sprite_power)):
            pack_docs = read_pack(self.files, pack)
            docs = {k: v for k, v in pack_docs.items() if k.startswith("!items!")}
            folders = {v["_id"]: v["name"] for k, v in pack_docs.items() if k.startswith("!folders!")}
            if not docs:
                sys.exit(f"error: pack {pack} is missing or empty; the system's layout has changed")
            for d in docs.values():
                fmt(d["name"], d["system"], folders.get(d.get("folder"), ""))
        unknown = set(packs(self.files)) - {"gear_mods", "qualities", "sprite_powers"}
        if unknown:
            print(f"warning: skipping unknown packs: {', '.join(sorted(unknown))}", file=sys.stderr)

    def gear_mod(self, name, s, folder):
        self.add("gear-mods", clean(name), MOD_TYPES.get(s.get("type"), "gear mod"), lab("avail", s.get("availDef")),
                 lab("price", f"{s['price']:,}¥" if s.get("price") else ""), lab("rating", s.get("rating") or ""),
                 lab("src", self.source(s.get("product"), s.get("page"))), clean(s.get("description")))

    def quality(self, name, s, folder):
        name = re.sub(r" \(1\)$", "", clean(name))
        positive = folder.startswith("Positive") if folder else s.get("category") == "ADVANTAGE"
        kind = "positive quality" if positive else "negative quality"  # the category field has mistakes
        self.add("qualities", QUALITY_NAMES.get(name, name), kind, lab("karma", s.get("value") or ""),
                 lab("src", self.source(s.get("product"), s.get("page"))), clean(s.get("description")))

    def sprite_power(self, name, s, folder):
        self.add("sprite-powers", clean(name), "sprite power", lab("dur", (s.get("duration") or "").capitalize()),
                 lab("src", self.source(s.get("product"), s.get("page"))), clean(s.get("description")))

    # -- rules text from tooltips and settings

    def rules(self):
        def add(name, *text):
            self.add("rules", name, "rules", " / ".join(clean(t) for t in text))

        title = self.need(self.en, "SR6", "title")
        add("Matrix > PAN", self.need(title, "pan"), self.need(title, "pan_admin"))
        add("Matrix > Device Limit", self.need(title, "deviceLimit"))
        add("Matrix > Living Network", re.sub(r"<p>[^<]*FoundryVTT.*?</p>", "", self.need(title, "living_network")))
        add("Matrix > Device Rating", self.need(self.en, "SR6", "Item", "base", "FIELDS", "deviceRating", "tooltip"))
        add("Matrix > Linked Attack and Sleaze Actions",
            "Some Matrix actions are linked to Attack or Sleaze (the `linked` label). If the linked attribute is lower "
            "than the other one, the test takes a dice pool penalty equal to the difference.")
        host = self.need(self.en, "SR6", "Actor", "host", "FIELDS")
        add("Matrix > Host Attributes", self.need(host, "rating", "error.foundation"),
            self.need(host, "rating", "error.framework"))
        for key, name in (("resolutionGrade", "Host Resolution Grades"), ("scale", "Host Scales")):
            add(f"Matrix > {name}", *self.need(host, key, "choices").values())
        add("Legwork > Results", *(f"{n} hits: {t}" if n != "1" else f"1 hit: {t}"
                                   for n, t in self.need(self.sr, "legwork", "results").items()))
        add("SIN > Fake SIN Ratings", *(t for k, t in self.need(self.sr, "sin").items() if t.startswith("(R")))
        kinds = []
        for key, d in self.table("MOR_DEFINITIONS").items():
            magic, resonance, spells, powers = (list(d) + [False] * 4)[:4]
            has = [n for n, on in (("Magic", magic), ("Resonance", resonance), ("spells", spells),
                                   ("adept powers", powers)) if on]
            kinds.append(f"{self.need(self.sr, 'mortype', key)}: {', '.join(has) or 'none'}")
        add("Magic and Resonance > Character Types", *kinds)
        settings = self.need(self.sr, "settings")
        add("Tests > Dice Pool Cap", self.need(settings, "hardDiceCap", "hint"))
        for key in ("matrixSoakByPanLeader", "controlRigPerception", "bleeding", "armorLessensDmg", "rollStrengthCombat",
                    "highStrengthAddsDamage", "highStrengthReducesRecoil", "cantDodgeBullets",
                    "expandedSpecializations"):
            s = self.need(settings, key)
            add(f"Optional Rule > {s['name']}", s["hint"])

    def run(self):
        for step in (self.matrix_actions, self.combat_actions, self.programs, self.edge, self.skills,
                     self.complex_forms, self.statuses, self.packs, self.rules):
            step()
        return self.out


# ---------------------------------------------------------------- main

def check(out: Path) -> int:
    """Compare the installed tag in out/VERSION against the latest release. Returns 1 if outdated."""
    vf = out / "VERSION"
    text = vf.read_text(encoding="utf-8").split() if vf.exists() else []
    have = text[0] if text else None
    new = latest_tag()
    print(f"shadowrun: installed {have or 'none'}, latest {new} ({'up to date' if have == new else 'update available'})")
    return 0 if have == new else 1


def utf8_stdio():
    """Print UTF-8 even where the default is a legacy code page (Windows, output piped to a tool)."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def write_text(path, text):
    """Write UTF-8 with LF line endings on every platform."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    utf8_stdio()
    ap = argparse.ArgumentParser(description=f"Extract Shadowrun 6e reference data from the {REPO} release zip.")
    ap.add_argument("--tag", metavar="TAG", help="release tag, e.g. release-4.0.11 or 4.0.11 (default: latest)")
    ap.add_argument("--out", default=Path(__file__).resolve().parent.parent / "data", type=Path,
                    help="output directory (default: the skill's data directory)")
    ap.add_argument("--check", action="store_true", help="compare installed data with the latest release and exit")
    a = ap.parse_args()
    if a.check:
        sys.exit(check(a.out))
    tag = a.tag or latest_tag()
    tag = tag if tag.startswith("release-") else f"release-{tag}"
    files = Extractor(open_files(tag)).run()
    a.out.mkdir(parents=True, exist_ok=True)
    for old in a.out.glob("*.txt"):
        old.unlink()
    index = []
    for fname, lines in sorted(files.items()):
        lines.sort(key=str.lower)
        write_text(a.out / f"{fname}.txt", "\n".join(lines) + "\n")
        index += [rec(*line.split("|")[:2], fname) for line in lines]
        print(f"{len(lines):6} {fname}")
    index.sort(key=str.lower)
    write_text(a.out / "index.txt", "\n".join(index) + "\n")
    write_text(a.out / "VERSION", f"{tag} {asset_url(tag)}\n")
    print(f"-> {a.out}")


if __name__ == "__main__":
    main()
