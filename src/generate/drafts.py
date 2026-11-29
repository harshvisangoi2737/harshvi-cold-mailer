# -*- coding: utf-8 -*-
"""Write one reviewable draft per professor into review/ (local, git-ignored).

Only the greeting, the research area and the middle paragraph vary. The middle paragraph is the
one project that fits the professor's area; where none fits it only expresses interest. Every
fact comes from the resume. An existing draft is never overwritten (it may have hand edits)
unless --rebuild is given, and never once it is queued.

Usage:  python src/generate/drafts.py [--rebuild]
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sender  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA, REVIEW = ROOT / "data", ROOT / "review"

INTRO = ("I hope you are doing well. I am {name}, a second-year B.S. Chemistry student at IIT Bombay with a minor in "
         "Artificial Intelligence and Data Science (CPI 8.56). I am writing because I would like to work with "
         "you on {area}.")
PROJECTS = {
    "nonadiabatic": ("In an ongoing course project with Prof. Amber Jain, I am studying non-adiabatic dynamics: how "
                     "coupling between potential energy surfaces drives transitions between electronic states beyond "
                     "the Born-Oppenheimer picture. It has made me want to learn how machine learning can help model "
                     "such systems."),
    "keyword_spotting": ("For the Smart India Hackathon, I lead a six-member team building a wake-word detector that "
                         "runs entirely on-device. We are compressing a DS-CNN with int8 quantization in TFLite Micro "
                         "to fit in 256 KB of RAM, and training it on self-recorded audio with noise, pitch and speed "
                         "augmentation."),
    "data_audit": ("In a course project with Prof. Sundeep Oberoi, I worked in a team of five to audit India's "
                   "2020-22 cybercrime statistics across eight data-quality dimensions. We traced five sources of "
                   "error and bias in how cases are reported and proposed a redesigned data pipeline."),
    "hardware": ("In a course project with Prof. Joseph John, I built a wireless remote-controlled dumper truck in a "
                 "team of four, programming two Arduino-compatible boards over ESP-NOW and modelling its parts in "
                 "Fusion 360. I would like to bring that hands-on side together with my chemistry."),
    "interest": ("I do not have project experience in {area} yet, but it brings together the two things I study, "
                 "chemistry and data science, and I would like to learn it properly by working on a real problem. "
                 "I work in Python with PyTorch, scikit-learn and Pandas, and I am currently taking Data Analysis "
                 "for Chemists and AI and Data Science."),
    "interest_ml": ("I do not have project experience in {area} yet, and I would like to learn it properly by working "
                    "on a real problem. I work in Python with PyTorch, scikit-learn and Pandas, and I am currently "
                    "taking AI and Data Science as part of my minor."),
}
ASK = ("I would be grateful for a chance to contribute to your group's research, and I am happy to start with any "
       "small task that would be useful to you.")
CLOSING = ("My resume is attached. Thank you for your time.\n\nWarm regards,\n{name}\n"
           "B.S. Chemistry, Minor in Artificial Intelligence and Data Science\nIndian Institute of Technology Bombay")
AREA = {
    "AI for Materials Discovery": "machine learning for materials discovery",
    "Protein Design & Biomolecular ML": "machine learning for protein design",
    "AI for Catalysis & Electrochemistry": "machine learning for catalysis and electrochemistry",
    "ML for Spectroscopy & Analytical Chemistry": "machine learning for spectroscopy and analytical chemistry",
    "Drug Discovery & Medicinal Chemistry AI": "machine learning for drug discovery",
    "ML Interatomic Potentials & Molecular Simulation": "machine learning for molecular simulation",
    "Molecular Property Prediction & Representation": "machine learning for molecular property prediction",
    "General AI/ML for Chemistry": "machine learning for chemistry",
    "Self-Driving Labs & Lab Automation": "self-driving laboratories",
    "LLMs & Foundation Models for Chemistry": "foundation models for chemistry",
    "Generative Molecular Design": "generative molecular design",
    "ML for Quantum Chemistry / DFT": "machine learning for quantum chemistry",
    "Reaction Prediction & Retrosynthesis": "reaction prediction and retrosynthesis",
}
QUANTUM_AREAS = ("ML for Quantum Chemistry / DFT", "ML Interatomic Potentials & Molecular Simulation")
QUANTUM_TEXT = re.compile(r"(?i)non-?adiabatic|excited[- ]state|photochem|photodynamic|potential energy surface|"
                          r"electronic structure|quantum chem|ab initio")
KWS_AREAS = re.compile(r"(?i)machine learning|deep learning|artificial intelligence|vision|language|"
                       r"reinforcement|\bAI\b")
PROF_TITLE = re.compile(r"(?i)prof|教授|교수|hoogleraar|catedr[aá]tic|ordinari[oa]|associate dean|dean\b")
PARTICLES = {"van", "von", "de", "del", "della", "der", "den", "da", "di", "du", "le", "la", "al", "el", "dos", "das"}
SUFFIXES = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"}


def clean_name(name: str) -> str:
    """Drop invisible format characters and normalise hyphens and spaces."""
    visible = "".join(ch for ch in name if unicodedata.category(ch) != "Cf")
    return re.sub(r"\s+", " ", visible.replace("‐", "-")).strip()


def surname(name: str) -> tuple:
    """(surname, unusual?) from a 'Given Family' display name, keeping particles like 'van'."""
    clean = clean_name(name)
    tokens = [t for t in clean.split(" ") if t.lower().rstrip(",") not in SUFFIXES]
    unusual = (len(tokens) == 1 or len(tokens) > 3 or clean.isupper()
               or bool(re.search(r"(^|\s)[A-Z]\.?$", clean))
               or any(t.lower() in PARTICLES for t in tokens[:-1]) or bool(re.search(r"[^\x00-\x7F]", clean)))
    while len(tokens) > 1 and re.fullmatch(r"[A-Z]\.?", tokens[-1]):
        tokens = tokens[:-1]
    start = len(tokens) - 1
    while start > 1 and tokens[start - 1].lower() in PARTICLES:
        start -= 1
    return " ".join(tokens[start:]).rstrip(","), unusual


def salutation(r: dict) -> str:
    title = "Prof." if PROF_TITLE.search(r.get("title") or "") else "Dr."
    return f"Dear {title} {surname(r['name'])[0]},"


def research_area(r: dict) -> str:
    """The field named in the email; with the quantum project, the professor's quantum-side field."""
    if r["track"] != "pure_ml" and project_for(r) == "nonadiabatic":
        areas = f"{r['env_domain']}; {r['secondary']}"
        return AREA[next((q for q in QUANTUM_AREAS if q in areas), QUANTUM_AREAS[0])]
    return AREA.get(r["env_domain"], r["env_domain"])


def subject(r: dict) -> str:
    return f"Interested in {research_area(r)}"


def project_for(r: dict) -> str:
    """Key of the paragraph that fits this professor; an `interest*` key when no project does."""
    area = r["env_domain"]
    if r["track"] == "pure_ml":
        if re.search(r"(?i)data mining|data science", area):
            return "data_audit"
        return "keyword_spotting" if KWS_AREAS.search(area) else "interest_ml"
    if area == "Self-Driving Labs & Lab Automation":
        return "hardware"
    areas = f"{area}; {r['secondary']}"
    if any(q in areas for q in QUANTUM_AREAS) or QUANTUM_TEXT.search(r["paper"]):
        return "nonadiabatic"
    return "interest"


def body(r: dict) -> str:
    area = research_area(r)
    parts = [salutation(r), INTRO.format(name=sender.NAME, area=area), PROJECTS[project_for(r)].format(area=area),
             ASK, CLOSING.format(name=sender.NAME)]
    return "\n\n".join(parts) + "\n"


def draft_text(r: dict) -> str:
    return (f"---\nid: {r['id']}\nstatus: draft\nto: {r['email']}\nname: {clean_name(r['name'])}\n"
            f"university: {r['university']}\nsubject: {subject(r)}\nattachment: {sender.ATTACHMENT}\n---\n\n{body(r)}")


def risk_flags(r: dict) -> list:
    checks = [(r["confidence"] != "high", f"{r['confidence']}-confidence email"),
              (surname(r["name"])[1], "unusual name"), (bool(r["flags"]), r["flags"])]
    return [text for hit, text in checks if hit]


def writable(path: Path, rebuild: bool) -> bool:
    return not path.exists() or (rebuild and "\nstatus: draft\n" in path.read_text())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true", help="rewrite drafts that are not queued yet")
    args = ap.parse_args()
    REVIEW.mkdir(exist_ok=True)
    profs = [r for r in json.loads((DATA / "professors.json").read_text()) if r.get("sendable")]
    for r in profs:
        path = REVIEW / f"{r['id']}.md"
        if writable(path, args.rebuild):
            path.write_text(draft_text(r))
    index = [{"id": r["id"], "name": r["name"], "university": r["university"], "country": r["country"],
              "email": r["email"], "area": research_area(r), "project": project_for(r),
              "greeting": salutation(r), "risk_flags": " | ".join(risk_flags(r))} for r in profs]
    with open(REVIEW / "INDEX.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(index[0]))
        writer.writeheader()
        writer.writerows(index)
    print(f"{len(index)} drafts:", dict(Counter(i["project"] for i in index)))


if __name__ == "__main__":
    main()
