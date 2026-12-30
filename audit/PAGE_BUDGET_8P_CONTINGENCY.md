# Eight-page contingency for author review

Both versions are supplied. The contingency uses the same author block, declarations, claims and 45 publications. It includes four supplemental pages. This layout does not establish a fee rule.

Run the preview with python audit/preview_8p.py or build both packages with python -m audit.package. The source transformation is in audit/layouts.py. The table lists line numbers for the primary article and, for relocated sections, numbers from the original supplement before inserting the shared author configuration.

| Main input lines | Edit for the shorter article | Destination or check |
|---|---|---|
| 3–4, 20 | Add class option iicol, A4 horizontal margins 25 mm, vertical margins 28 mm, twocolumn layout and 1 em emergency stretch after the title | Keep the approved author block and abstract |
| 67–71 | Break the projection display after the positive-part minimizer | Keep both expressions in §3.1 |
| 76–80 | Align the weighted residual and put the lower bound on the second line | Keep the inequality in §3.1 |
| 85–89 | Number the veto on the first line, then display the dynamic mean separately | Retain Eq. (3) and its label |
| 104, 123–124 | Make fair, overall and strata tables span both columns at the top | Tables 1, 4, 5 become 1, 2, 3. Let LaTeX update references |
| 108, 114 | Move pitch.tex with caption, cite S3 at the pitch abstention sentence | S3 after supplement line 56, before 58, Table S3 |
| 109–112, 131–134 | Span both columns with top floats for both plots | Preserve widths and captions |
| 120, 122 | Move flow.tex and cite S4 plus the stratified table | S4 after line 74, before 76, Table S6 |
| 129–130 | Move margins.tex, cite S4 with Fig. 2 | S4 after line 85, before 87, Table S7 |
| 137–138 | Move rates.tex, cite S4 after the TT1 sign choice | S4 after line 88, Table S8 |
| 140–157 | Keep limitations and all declarations | Retain the AI statement in both locations |
| 159–160 | Allow line breaks in DOI links, use 0.15 em between entries, avoid page breaks within entries | Verify all 45 labels and final page |

The shorter supplement uses 18 mm margins and small text after the title, with 7 pt separation before and after floats. Section breaks flow continuously. Its first two tables are the spectral and amplitude tables. S3–S8 are pitch, delay, flex, flow, margins and rates in that order.

The main article queues wide floats ahead of their callouts to avoid late placement. Table 1 and Fig. 1 appear on page 4, Tables 2 and 3 on page 5, and Fig. 2 on page 6. Page 8 is entirely references 24–45.
