# Release evidence

The source tree for the editorial revision is 653b15f. The release retains its original implementation, tests, protocol hashes, scores and 50,000-draw noise receipt. The release check recomputes the two analytical expectations and the ratio of the recorded means. It does not generate new draws. Expected rounding is 13.523 and 64.880 in units of squared noise scale, with a ratio of 4.798 and Monte Carlo standard error of 0.014.

The exact two-sided delay comparison is 1.43647227 × 10⁻⁸ for zero versus 27 errors in groups of 4,800. The two extreme tables give twice the ratio of 4,800 choose 27 to 9,600 choose 27. The squared lever-arm ratios at sensor origins are 4.2253 and 3.7636. These checks use the archived score tables and original geometry definitions.

## Typesetting and visual review

Both layouts contain the approved author block and the same declarations. The one-column paper spans ten pages. The two-column alternative spans eight, with references 24 to 45 on the last page. Each supplement spans four. Each LaTeX archive has two root documents, one author file, the shared class, a numerical bibliography style, one bibliography, eleven table inputs and two figures. Each archive is unpacked in a separate empty directory and rebuilt with pdfLaTeX and BibTeX.

The release review covered all 26 pages rendered at 150 dpi. The full-resolution checks covered the outside count 45/447, all five 2400/0 cells, the 4/16 pitch cell, the 41/41 Robot row, both signed headers and the negative TT1 choice. Supplement S1 shows the y and x axes. The zero-delay turning row gives Dual 600/0 and the zero coherent forcing row gives 1200/0 for both M1 and M1-A. RENDER_SHA256.txt lists the page digests. The PDF and rendering checks use Poppler. Pixel hashes may differ on another system.

## Scope

The original study trees, both local checkouts and the 2,066 protected files were compared by SHA-256 in the author's workspace. External trees are not distributed. Offline reviewers can verify the deposited checksums, unit tests, locks, numeric relationships, citations, generated tables, both PDF builds and archive exclusions. See README.md for commands. Publication and journal submission are separate actions.
