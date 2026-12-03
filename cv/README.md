# Academic CV

The English and French CVs use an A4 single-column layout with 11-point body
text, TeX Gyre Pagella and Heros, and right-aligned dates. Publications appear
after the research interests, followed by education, research experience,
conference presentations, and languages. The contact links, DOI and arXiv
references, and conference links are clickable.

## Update and build

Edit the shared English records in `data/profile.json`, the French profile in
`data/profile.fr.json`, and publications in `data/publications.json`. The
builder takes confirmed oral and poster presentations from `data/conferences.json`.
Then run from the site directory:

```sh
python3 cv/build_cv.py
python3 cv/build_cv.py --language fr
```

The default language is English (`--language en`). The builder generates
`cv/shiyi-wei-cv.tex` and writes the English PDF to `files/shiyi-wei-cv.pdf`.
French outputs use the suffix `-fr`: `cv/shiyi-wei-cv-fr.tex` and
`files/shiyi-wei-cv-fr.pdf`. Published paper titles and author names remain in
their original form in both versions. Do not edit the generated TeX files
directly. Rebuild the website after rebuilding the PDFs so the downloads in
`dist/` are refreshed.

Build with Python 3, `latexmk`, XeLaTeX, and the TeX Gyre OpenType fonts. The
builder checks for TeX errors, overflowing boxes, missing glyphs, and a single
page before replacing the downloadable PDF.

Education records contain `university`, `location`, `degree`, `dates`, an
`advisors` list, and optional `details`. An optional `advisor_roles` list supplies
one role per advisor, such as thesis director or co-supervisor. Empty dates remain
blank; use `In progress` only when that status is confirmed. Add only confirmed
education and dates. Publication author order comes directly from the JSON, with
Shiyi's name in bold.

Research experience records contain `role`, `institution`, `location`, `dates`,
`advisors`, and `description`. Languages are records with `language` and `level`.
The CV deliberately excludes private tutoring and skills lists. Historical thesis
plans should remain labelled as an initial project, rather than completed results.

## Visual check

After changing content, render and inspect every page:

```sh
mkdir -p /tmp/shiyi-cv-preview
pdftoppm -png -r 140 files/shiyi-wei-cv.pdf /tmp/shiyi-cv-preview/page
pdftoppm -png -r 140 files/shiyi-wei-cv-fr.pdf /tmp/shiyi-cv-preview/page-fr
```

Check for clipping and incorrect characters. If new content makes the CV exceed
one page, review the length of existing entries and check both language versions
again after editing.
