# Report

ICLR 2027 style, **6 pages maximum excluding references**. `iclr2027_conference.*`, `fancyhdr.sty`, `natbib.sty` and `math_commands.tex` are the unmodified official files; do not edit them.

```bash
cd report
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

- Open points are marked in red with `\todo{...}`. Find them with `grep -n "todo{" main.tex`.
- `tables/*.tex` and `figures/trace_example.pdf` are written by section 10 and section 9 of the notebook. Do not type result numbers by hand.
- For Overleaf, upload the whole `report/` folder.
