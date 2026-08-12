# Type 3 font repro files

Minimal PDFs attached to two bug reports on `veraPDF/veraPDF-library`.
They live on a branch of a fork purely so the issues can link to them;
nothing here is meant to be merged.

| file | isolates |
|---|---|
| `repro-issueA-tj-reversal.pdf` | `TJ` array adjustments scaled by the Type 3 `FontMatrix` |
| `repro-issueB-zero-fontbbox.pdf` | all-zero `/FontBBox` producing zero-height text chunks |

Each file exercises exactly one of the two problems, so a fix for one can be
evaluated without the other interfering. `make_repro_pdfs.py` regenerates both
from scratch with no third-party dependencies; the PDFs are small enough to
read in a text editor.

Expected text in both files, per `pdftotext`: `ABC`.
