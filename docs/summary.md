# One-page summary

## What I built

A forensic screen that reads a company's numbers against what management says about them.

1. **Ratios.** For each company, five fiscal years of statements are taken from SEC XBRL filings **as first
   reported**, before any restatement. From them the screen computes the Beneish M-Score (8 variables), the Altman
   Z-Score, Sloan accruals, DSO, DIO, DPO and cash conversion. The gap between first-reported and later figures is
   kept as a revision history.
2. **Text.** Paragraphs that speak to those ratios are pulled from the MD&A of the last three 10-Ks and the
   year-end earnings releases (8-K, Exhibit 99.1). Each paragraph keeps its filing date and URL.
3. **LLM reading.** Claude receives the ratio panel, the history and the excerpts with the forensic prompt
   verbatim. It returns narrative-versus-numbers gaps, a fraud-pattern match, a severity score, a diligence step
   and a composite risk score from 1 to 10, as one JSON object.
4. **Validation.** Code checks every answer: enums, ranges, and every quote found verbatim in the paragraph it
   cites, with that filing's date. All 20 answers pass.
5. **Backtest.** Twelve-month total return after the screen date, against the company's sector SPDR, under flag
   rules fixed before any return was looked at.

The work ships as a Streamlit app, an 8-slide deck, and the [methodology](methodology.md).

## What data I used

| Data | Source |
|---|---|
| Financial statements, 19 US companies | SEC XBRL company facts (free, public) |
| MD&A and earnings releases | SEC EDGAR filings |
| Restatements, SEC actions and short reports | `config/events.yaml`, each with its source URL |
| Prices | Yahoo Finance: total-return closes for returns, as-traded closes for market value |
| Wirecard | Annual reports 2014-2018, with report and page for every figure |

The universe has eight companies that later faced accounting allegations, restatements or SEC action (SMCI, CVNA,
PLUG, XYZ, ELF, ADM, M, LOVE) and eleven large-cap controls. The screen date is **30 June 2024**. Wirecard is
screened as of its FY2018 annual report (April 2019).

## What I found

- **The screen flagged 3 of 19 names: SMCI, ELF and LOVE. All three lagged their sector by more than 25%** over the
  next twelve months. Their mean excess return was -45.5%, against +2.0% for the other sixteen.
- **The composite score separates the two groups completely (AUC 1.0).** Every later-troubled company scored 2.5 or
  more, and every control 2.0 or less. The M-Score alone reaches an AUC of 0.61. The separation holds without the
  five companies whose trouble was already public at the screen date.
- **The screen misses as well as hits.** Six names lagged by more than 25%, and three of them were not flagged
  (Plug Power, Macy's, PepsiCo). Carvana scored 4 and then beat its sector by 151%. The model recommended "pass" on
  all 20 companies, so the useful output is its score, not its verdict.
- **Wirecard is caught only in part.** The M-Score stays between -2.6 and -2.3 and never crosses -1.78. The model
  scores it 4 of 10 and passes. Both of its gaps point at the real problem: partner receivables described as
  "transitory" while they grew 55% in 2018, and an operating cash flow redefined in a way that flattered cash
  conversion.

## How far it goes

The universe was chosen with hindsight and has 19 names, so the result describes this sample and is not
statistically significant. The model may recognise well-known companies despite the instruction to ignore later
events. A blind test needs anonymised text from before the model's training cutoff, on a random universe.
