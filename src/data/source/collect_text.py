"""Gom mọi chữ hiện trên màn hình vào tệp dịch PO, giữ nguyên các câu đã dịch. Chạy từ gốc repo:
    python src/data/source/collect_text.py [en]
Ra hai tệp: src/ui/<tiếng>.po (giao diện) và src/data/<tiếng>.po (các vụ án). Câu gốc tiếng Việt chính là mã tra.
Câu nào chưa dịch thì msgstr để trống và được đếm ở cuối. Câu không còn dùng nữa thì bỏ khỏi tệp."""
import json, os, re, sys

UI, DATA, HOUSE = "src/ui", "src/data", "src/levels/gorston_hall.tscn"
SHOWN = {"name", "note", "text", "title", "ask", "hint", "role", "label", "caption", "middle", "under", "solved", "place", "date", "time", "where", "lost_title", "lost_text", "refuse", "message", "wrong", "right"}
NUMBERS = {"date", "time", "middle"}
SKIPPED = {"about", "clock"}
VOICE = re.compile(r"^(P|N|[a-z_]+(:[a-z_]+)?)$")
is_foreign = lambda s: any(ord(c) > 127 for c in s)
has_letters = lambda s: any(c.isalpha() for c in s)


def read(path): return open(path, encoding="utf-8").read()


def files(folder, ext):
    for root, _, names in os.walk(folder):
        for n in sorted(names):
            if n.endswith(ext) and "source" not in root: yield os.path.join(root, n).replace("\\", "/")


def interface_text():
    """Chữ trong mã nguồn (trong tr("...") và các hằng có dấu tiếng Việt) và trong các màn."""
    for p in files("src", ".gd"):
        body = "\n".join(l.split("push_error")[0] for l in read(p).split("\n") if not re.match(r"\s*(#|@export_group)", l))
        for m in re.finditer(r'\btr\("((?:[^"\\]|\\.)*)"\)|(?:: |:= |get\("\w+", )"((?:[^"\\]|\\.)*)"', body):
            s = m.group(1) if m.group(1) is not None else m.group(2)
            if s and has_letters(s) and (m.group(1) is not None or is_foreign(s)) and "%s dòng" not in s and "không " not in s[:24]: yield s, p
    for p in files(UI, ".tscn"):
        for m in re.finditer(r'^text = "(.*)"$', read(p), re.M):
            if m.group(1).strip() and m.group(1) not in ("Tiếng Việt", "English"): yield m.group(1), p


def case_text():
    """Chữ trong dữ liệu vụ án, theo đúng thứ tự trong tệp, kèm chỗ xuất hiện."""
    def walk(v, where, key=""):
        if key in SKIPPED: return
        if isinstance(v, dict):
            who = v.get("who") or v.get("person")
            for k, x in v.items(): yield from walk(x, f"{where}/{v.get('id', '') or who or ''}".rstrip("/") if k in SHOWN or isinstance(x, (dict, list)) else where, k)
        elif isinstance(v, list):
            if len(v) in (2, 3) and all(isinstance(x, str) for x in v) and VOICE.match(v[0]) and has_letters(v[1]) and not re.fullmatch(r"[a-z]+_[a-z0-9_|]+|Q\d", v[1]): yield v[1], f"{where} [{v[0]}]"
            else:
                for x in v: yield from walk(x, where, key)
        elif isinstance(v, str) and (has_letters(v) or key in NUMBERS) and (is_foreign(v) or key in SHOWN) and not re.fullmatch(r"[a-z0-9_|]+", v): yield v, where
    for p in files(DATA, ".json"):
        for k, v in (json.loads(read(p)) if isinstance(json.loads(read(p)), dict) else {"": json.loads(read(p))}).items(): yield from walk(v, f"{os.path.relpath(p, DATA)}:{k}".replace("\\", "/"), k)
    for m in re.finditer(r'^text = "(.*)"$', read(HOUSE), re.M): yield m.group(1), "bảng tên trên cửa"


def quote(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def load(path):
    """Các câu đã dịch trong một tệp PO."""
    if not os.path.exists(path): return {}
    un = lambda t: json.loads("[" + ",".join(re.findall(r'"(?:[^"\\]|\\.)*"', t)) + "]"); out = {}
    for m in re.finditer(r'^msgid ((?:"(?:[^"\\]|\\.)*"\s*)+)msgstr ((?:"(?:[^"\\]|\\.)*"\s*)+)', read(path), re.M): out["".join(un(m.group(1)))] = "".join(un(m.group(2)))
    return out


def write(path, language, found, extra=None):
    old = {**load(path), **(extra or {})}; seen = {}; L = [f'msgid ""\nmsgstr ""\n"Language: {language}\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n']
    for s, where in found: seen.setdefault(s, []).append(where)
    for s, where in seen.items(): L.append(f"#: {'; '.join(dict.fromkeys(where[:3]))}\nmsgid {quote(s)}\nmsgstr {quote(old.get(s, ''))}\n")
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(L)); empty = [s for s in seen if not old.get(s)]
    print(f"{path}: {len(seen)} câu, còn {len(empty)} câu chưa dịch"); return empty


if __name__ == "__main__":
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    write(f"{UI}/{lang}.po", lang, interface_text()); write(f"{DATA}/{lang}.po", lang, case_text())
