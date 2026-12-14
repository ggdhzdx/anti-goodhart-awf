# `tool.citeguard@1.0.0-rc.1` — Standalone Citation, PDF Quote & Physics Plausibility CLI

Zero-bloat standalone tool bridging `ablesci`-downloaded PDFs and scientific manuscript / computational audits.

## Included Modules
1. `citeguard.py`:
   - `parse`: 7-pass exclusive-span citation parser (`[@key]`, `\cite*`, `@key`, `[1, 4-6]`, DOI, Author-Year) + direct-quote binding.
   - `verify-quote`: NFKC + cross-line hyphenation repair + Hough word-offset voting + Levenshtein PDF page back-locator (supports PyMuPDF `fitz`).
   - `strip-secondary`: strips secondary inline citations from retrieved paper excerpts to prevent "Telephone Game" hallucination; opaque `pqac-<8hex>` key helpers.
   - `lint-evidence`: honesty linter (forbids `support != "unverified"` when `coverage != "passage"`) + Excel CSV formula-injection guard.
   - `audit-bib`: brace-depth-aware BibTeX parser, offline DOI/PMID/ISBN-10/13 validation, duplicate detection, and tortured-phrase scanner.
2. `physics_units_guard.py`:
   - `plausibility`: CODATA-anchored SI order-of-magnitude & dimensionless regime (`Re`, `Pe`, `Kn`) screening.
   - `uncertainty`: dual-track JCGM 100 GUM vs JCGM 101 correlated Cholesky Monte Carlo linearity detector.
