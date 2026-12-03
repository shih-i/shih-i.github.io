#!/usr/bin/env python3
"""Build the academic CV from the website's shared JSON records."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


CV_DIR = Path(__file__).resolve().parent
SITE_DIR = CV_DIR.parent
LABELS = {
    "en": {
        "research": "Research Interests",
        "title": "Academic CV",
        "education": "Education",
        "publications": "Publications",
        "experience": "Research Experience",
        "languages": "Languages",
        "presentations": "Conference Presentations",
        "poster": "Poster presentation",
        "oral": "Oral presentation",
        "advisor": "Advisor",
        "advisors": "Advisors",
        "and": "and",
    },
    "fr": {
        "research": "Intérêts de recherche",
        "title": "CV académique",
        "education": "Formation",
        "publications": "Publications",
        "experience": "Expérience en recherche",
        "languages": "Langues",
        "presentations": "Présentations en conférence",
        "poster": "Présentation d’un poster",
        "oral": "Présentation orale",
        "advisor": "Encadrant",
        "advisors": "Encadrants",
        "and": "et",
    },
}
SEPARATOR = r"\enspace\textperiodcentered\enspace "


def latex_escape(value):
    """Render literal JSON text safely in a LaTeX argument."""
    escapes = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "$": r"\$",
        "&": r"\&",
        "#": r"\#",
        "%": r"\%",
        "_": r"\_",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "\n": " ",
        "\r": " ",
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "--",
        "\u2013": "--",
        "\u2014": "---",
    }
    return "".join(escapes.get(char, char) for char in str(value))


def join_names(names, conjunction="and"):
    if len(names) <= 1:
        return "".join(names)
    if len(names) == 2:
        return f" {conjunction} ".join(names)
    return ", ".join(names[:-1]) + f" {conjunction} " + names[-1]


def link(url, label):
    return r"\href{" + latex_escape(url) + "}{" + latex_escape(label) + "}"


def advisor_line(item, labels):
    advisors = item.get("advisors") or []
    roles = item.get("advisor_roles") or []
    if roles:
        if len(roles) != len(advisors):
            raise ValueError("advisor_roles must contain one role for each advisor.")
        return " · ".join(f"{role}: {name}" for role, name in zip(roles, advisors))
    if advisors:
        label = labels["advisor"] if len(advisors) == 1 else labels["advisors"]
        return label + ": " + join_names(advisors, labels["and"])
    return ""


def section(title, entries):
    if not entries:
        return ""
    return "\n".join([r"\cvsection{" + latex_escape(title) + "}", *entries])


def entry_heading(title, detail):
    return r"\cventry{" + title + "}{" + latex_escape(detail) + "}"


def detail_line(*parts):
    return r"\cvdetail{" + SEPARATOR.join(latex_escape(part) for part in parts if part) + "}"


def education_section(education, labels):
    entries = []
    for item in education:
        entries.extend([
            entry_heading(latex_escape(item["degree"]), item.get("dates") or ""),
            detail_line(item["university"], item.get("location"), advisor_line(item, labels)),
        ])
        if item.get("details"):
            entries.append(detail_line(*item["details"]))
    return section(labels["education"], entries)


def publications_section(publications, name, labels):
    entries = []
    for paper in sorted(publications, key=lambda p: p.get("published", str(p["year"])), reverse=True):
        authors = [
            r"\textbf{" + latex_escape(author) + "}"
            if author == name else latex_escape(author)
            for author in paper["authors"]
        ]
        citation = (
            r"\textit{" + latex_escape(paper["journal"]) + r"} \textbf{" + latex_escape(paper["volume"]) + "}, "
            + latex_escape(paper["article"]) + " (" + latex_escape(paper["year"]) + ")"
        )
        references = [citation]
        if paper.get("doi"):
            references.append(link("https://doi.org/" + paper["doi"], "DOI " + paper["doi"]))
        if paper.get("arxiv"):
            references.append(link("https://arxiv.org/abs/" + paper["arxiv"], "arXiv " + paper["arxiv"]))
        entries.extend([
            r"\cvpaper{\foreignlanguage{english}{" + latex_escape(paper["title"]) + "}}",
            r"\cvdetail{" + join_names(authors, labels["and"]) + "}",
            r"\cvdetail{" + SEPARATOR.join(references) + "}",
        ])
    return section(labels["publications"], entries)


def research_experience_section(experience, labels):
    entries = []
    for item in experience:
        entries.extend([
            entry_heading(latex_escape(item["role"]), item.get("dates") or ""),
            detail_line(item["institution"], item.get("location"), advisor_line(item, labels)),
        ])
        if item.get("description"):
            entries.append(latex_escape(item["description"]) + r"\par")
    return section(labels["experience"], entries)


def presentations_section(conferences, labels):
    types = {"Poster presentation": labels["poster"], "Oral presentation": labels["oral"]}
    presentations = [
        event for event in conferences
        if event["status"] == "attended" and event["participation"] in types
    ]
    entries = []
    for event in sorted(presentations, key=lambda event: event["start_date"], reverse=True):
        presentation = types[event["participation"]]
        if event.get("duration_minutes"):
            presentation += f" ({event['duration_minutes']:d} min)"
        entries.append(entry_heading(link(event["url"], event["title"]), presentation))
    return section(labels["presentations"], entries)


def languages_section(languages, labels):
    entries = [
        r"\textbf{" + latex_escape(item["language"]) + "} (" + latex_escape(item["level"]) + ")"
        for item in languages
    ]
    return section(labels["languages"], [SEPARATOR.join(entries)] if entries else [])


def make_document(profile, publications, language="en", *, conferences=(), website_url="", affiliation=""):
    labels = LABELS[language]
    name = profile["name"]
    heading = profile.get("cv_name") or name
    interests = detail_line(*profile["interests"]) if profile.get("interests") else ""
    sections = [
        section(labels["research"], [interests] if interests else []),
        publications_section(publications, name, labels),
        education_section(profile.get("education") or [], labels),
        research_experience_section(profile.get("research_experience") or [], labels),
        presentations_section(conferences, labels),
        languages_section(profile.get("languages") or [], labels),
    ]
    babel = "english,main=french" if language == "fr" else "english"
    preamble = (
        "% Generated by cv/build_cv.py. Edit the JSON records and simplecv.sty.\n"
        "\\documentclass[a4paper,11pt]{article}\n"
        f"\\usepackage[{babel}]{{babel}}\n"
        "\\usepackage{simplecv}\n"
        f"\\hypersetup{{pdftitle={{{latex_escape(name)} — {latex_escape(labels['title'])}}},"
        f"pdfauthor={{{latex_escape(name)}}}}}\n"
        "\\begin{document}\n"
    )
    email = profile["email"]
    contacts = [link("mailto:" + email, email)]
    if website_url:
        address = urlsplit(website_url)
        contacts.append(link(website_url, address.netloc + address.path.rstrip("/")))
    role = SEPARATOR.join(latex_escape(part) for part in (profile.get("role"), affiliation) if part)
    header = (
        r"\cvheader{" + latex_escape(heading) + "}\n"
        + "{" + role + "}\n"
        + "{" + SEPARATOR.join(contacts) + "}\n"
    )
    return preamble + header + "\n\n".join(filter(None, sections)) + "\n\n" + r"\end{document}" + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=sorted(LABELS), default="en", help="CV language (default: en)")
    args = parser.parse_args()
    basename = "shiyi-wei-cv-fr" if args.language == "fr" else "shiyi-wei-cv"
    tex_path = CV_DIR / f"{basename}.tex"
    pdf_path = CV_DIR / f"{basename}.pdf"
    output_path = SITE_DIR / "files" / f"{basename}.pdf"
    data = SITE_DIR / "data"
    site_profile = json.loads((data / "profile.json").read_text(encoding="utf-8"))
    profile = (
        site_profile if args.language == "en"
        else json.loads((data / "profile.fr.json").read_text(encoding="utf-8"))
    )
    conferences = json.loads((data / "conferences.json").read_text(encoding="utf-8"))
    publications = json.loads((data / "publications.json").read_text(encoding="utf-8"))
    latexmk = shutil.which("latexmk")
    if latexmk is None:
        raise SystemExit("latexmk is required. Install a TeX distribution with XeLaTeX and the TeX Gyre fonts.")
    document = make_document(
        profile, publications, args.language,
        conferences=conferences, website_url=site_profile.get("website_url", ""),
        affiliation=site_profile.get("institution", ""),
    )
    tex_path.write_text(document, encoding="utf-8")
    result = subprocess.run(
        [latexmk, "-xelatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", tex_path.name],
        cwd=CV_DIR,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(result.returncode)
    if not pdf_path.is_file() or not pdf_path.read_bytes().startswith(b"%PDF-"):
        raise SystemExit("XeLaTeX did not produce a valid PDF file.")
    log_path = CV_DIR / f"{basename}.log"
    log = log_path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"Overfull \\[hv]box|Missing character:", log):
        raise SystemExit(f"The CV has overflowing text or missing glyphs; review {log_path} before publishing it.")
    page_match = re.search(r"^Output written on .*?\((\d+) pages?", log, re.MULTILINE)
    if page_match is None:
        raise SystemExit(f"Could not verify the CV page count in {log_path}.")
    if page_match.group(1) != "1":
        raise SystemExit(f"The CV has {page_match.group(1)} pages. Review the content and spacing in {tex_path}.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_path, output_path)
    print(f"Built {output_path} (1 page)")


if __name__ == "__main__":
    main()
