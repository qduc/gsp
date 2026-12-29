# Offline reading copy

The site is a static rendering of the Markdown in this checkout. It has no JavaScript, external fonts, analytics, forms that submit data, deployment integration or remote dependencies at reading time. The Line Tally selector illustrates two recorded configurations. It does not run generated code. The browser build is available as source text.

Use Python 3.11+ and run from the repository root.

```sh
python3 -m pip install -r site/requirements.txt
python3 tools/site.py --check
python3 tools/site.py --output dist/site
```

Choose a fresh destination for each build. Open the generated `index.html` locally. Relative links support offline review and installation under a versioned path. The builder checks internal links, fragments, raw file targets, duplicate anchors and examples while rendering. It does not contact linked websites. A local copy can be built without a Git checkout. In a clean checkout the footer links to the complete commit ID. Git source archives carry the original identifier through an export marker. A dirty tree or ordinary folder without a revision marker produces an unversioned preview. Keep the source archive and the reading copy together.

The landing page is [a template](home.html) with a small set of curated claims. Keep it synchronized with the [recorded evidence](../experiments/line-tally/README.md) and [release status](../docs/release.md). The [stylesheet](style.css) also handles print and narrow screens. For a publication build use a clean revision and verify the archived copy separately.
