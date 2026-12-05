"""Tags for each video: the YouTube publish year, up to 2 format tags and up to 3 topic tags.

Format and topic tags are chosen automatically from the title, channel and English summary.
To correct a video, put its full list of format/topic tags in data/tags.json:
    {"<video id>": ["talk", "reading"]}
The year tag is always added automatically.
"""
import json
import os
import re

# slug: (Portuguese label, English label)
LABELS = {
    "talk": ("Palestra", "Talk"),
    "interview": ("Entrevista", "Interview"),
    "tv": ("TV", "TV"),
    "radio": ("Rádio", "Radio"),
    "lesson": ("Videoaula", "Video lesson"),
    "study-methods": ("Como estudar", "Study methods"),
    "intelligence": ("Inteligência", "Intelligence"),
    "reading": ("Leitura", "Reading"),
    "parenting": ("Pais e filhos", "Parenting"),
    "teachers": ("Professores", "Teachers"),
    "exams": ("Provas e concursos", "Exams"),
    "brain": ("Cérebro", "Brain"),
    "brazil-education": ("Educação no Brasil", "Brazilian education"),
    "screens": ("Telas e internet", "Screens & internet"),
    "computing": ("Informática", "Computing"),
    "msx": ("MSX", "MSX"),
    "sci-fi": ("Ficção científica", "Science fiction"),
}
FORMATS = ["radio", "lesson", "tv", "interview", "talk"]
TOPICS = ["msx", "computing", "sci-fi", "study-methods", "intelligence", "reading", "parenting",
          "teachers", "exams", "brain", "brazil-education", "screens"]

# Format: matched against title + channel + English brief ("tv" only against title + channel,
# because many briefs mention TV as a topic). Videos matching no format are "talk".
FORMAT_RE = {
    "radio": r"plug eldorado|\bradio\b|rádio",
    "lesson": r"\bmsx\b|dbase|curso de basic|video ?aula",
    "tv": r"\btv\b|nova stella|gazeta|\bcqc\b|rede vida|l[ií]ngua afiada|programa jb|"
          r"jovem pan|educar para ser grande|mulheres",
    "interview": r"interview|entrevista|hangout|mentes brilhantes|live (stream|show)",
    "talk": r"\btalk\b|lecture|palestra|seminar|workshop|semin[aá]rio|\bclass\b|speech|aula",
}
# Topics: counted in title + English brief + summary; (pattern, minimum hits).
TOPIC_RE = {
    "msx": (r"\bmsx\b|dbase|hotbit|expert\b", 1),
    "computing": (r"computer|computing|software|windows|\bpc\b|programm|hardware|e-?mails?\b|"
                  r"website|internet|browser|printer|\bbasic\b|download", 3),
    "sci-fi": (r"science fiction|sci-fi|\bclarke\b|asimov|star trek|2001|heinlein|space odyssey|tolkien|hobbit", 2),
    "study-methods": (r"\bstud(y|ying|ied|ies)\b|homework|lesson taught|class given|"
                      r"\bstudents?\b|\bpupils?\b|handwrit|notebook", 3),
    "intelligence": (r"intelligen|\biq\b|smarter", 2),
    "reading": (r"\bread(s|ing|er|ers)?\b|for pleasure|literature|hobbit|monteiro lobato", 3),
    "parenting": (r"\bparents?\b|\bchild(ren)?\b|\bmothers?\b|\bfathers?\b|famil|upbringing|\bbab(y|ies)\b", 3),
    "teachers": (r"\bteachers?\b|teaching", 3),
    "exams": (r"\bexams?\b|vestibular|concursos?|entrance|bar exam|\boab\b|\benem\b|fuvest|"
              r"civil[- ]service|residency", 3),
    "brain": (r"\bbrain|neur|synap|\bsleep|\bmemor|cerebell|\brem\b", 3),
    "brazil-education": (r"brazil\w*\s+(education|school)|\bpisa\b|constructiv|freire|vygotsky|piaget|"
                         r"\bideb\b|education (system|in brazil)|school system", 2),
    "screens": (r"screens?\b|smartphone|cell ?phone|tablet|\bmsn\b|social network|video ?games?|"
                r"\btelevision\b|\btv\b|internet addict|digital", 3),
}


def auto_tags(title, channel, brief_en, summary_en):
    head = f"{title} {channel} {brief_en}".lower()
    body = f"{title} {brief_en} {summary_en}".lower()
    tc = f"{title} {channel}".lower()
    fmt = [f for f in FORMATS if re.search(FORMAT_RE[f], tc if f == "tv" else head)]
    if "tv" not in fmt and re.search(r"(tv|television) (programme|program|show|interview|segment)|"
                                     r"talk show|tv puc|nova stella|rede vida|tv gazeta", brief_en.lower()):
        fmt = ["tv"] + fmt
    fmt = fmt or ["talk"]
    if "radio" in fmt or "lesson" in fmt:          # radio shows and MSX lessons aren't talks/TV
        fmt = [f for f in fmt if f not in ("talk", "tv", "interview")] or fmt
    if "tv" in fmt and "talk" in fmt:
        fmt.remove("talk")
    scores = []
    for t in TOPICS:
        pat, minimum = TOPIC_RE[t]
        n = len(re.findall(pat, body))
        if n >= minimum:
            scores.append((n / minimum, t))
    if "msx" in [t for _, t in scores]:   # MSX implies computing; its SCREEN command isn't "screens"
        scores = [s for s in scores if s[1] not in ("computing", "screens")] + [(99, "computing")]
    topics = [t for _, t in sorted(scores, key=lambda s: -s[0])[:3]]
    return fmt[:2] + sorted(topics, key=TOPICS.index)


def load_overrides(root):
    p = os.path.join(root, "data", "tags.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def tags_for(r, overrides):
    s = r["summ"].get("en", {})
    tags = overrides.get(r["id"]) or auto_tags(r["title"], r["channel"], s.get("brief", ""),
                                               s.get("summary", ""))
    bad = [t for t in tags if t not in LABELS]
    if bad:
        raise ValueError(f"{r['id']}: unknown tag(s) {bad} in data/tags.json")
    return [r["upload_date"][:4]] + tags


def label(tag, lang):
    return LABELS[tag][0 if lang == "pt" else 1] if tag in LABELS else tag
