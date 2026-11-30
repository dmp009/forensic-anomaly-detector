# Methodology

## Question and design

Can a screen that combines classic forensic ratios with an LLM reading of management's own words separate companies
that later ran into accounting trouble from companies that did not, using only what was public on the screen date?

- **Universe (19 US companies).**
  - Eight later faced accounting allegations, restatements or SEC action: Super Micro Computer, Carvana, Plug Power,
    Block, e.l.f. Beauty, Archer-Daniels-Midland, Macy's and Lovesac.
  - Eleven are large-cap controls: Microsoft, Coca-Cola, Procter & Gamble, Costco, Johnson & Johnson, Home Depot,
    Caterpillar, ADP, PepsiCo, Walmart and Linde.
  - The universe was **chosen with hindsight on purpose**. This is a test of discrimination between two known groups,
    not a simulation of live discovery. Banks and REITs are left out because the ratios do not apply to them.
  - The events and their sources are in `config/events.yaml`.
- **Screen date: 30 June 2024.** Each company is screened on its last five fiscal years whose 10-K was filed by that
  date.
- **Out-of-sample case: Wirecard AG**, screened as of its FY2018 annual report (April 2019), more than a year before
  the collapse.

## Data

| Input | Source | Detail |
|---|---|---|
| Financial statements | SEC XBRL company facts | Each value **as first reported**: the earliest 10-K or 10-K/A that tagged it, not the latest restated figure. A second copy, as known on the screen date, gives the revisions. Fiscal years come from annual periods, so Super Micro's two-year catch-up 10-K of December 2019 is handled. Tags with fallbacks are listed in `fsad/panel.py`. |
| Prices | Yahoo Finance | Total-return closes for the backtest. As-traded closes (split-adjusted closes times later split ratios) for market value of equity, because 10-K share counts are as reported. |
| Management text | MD&A (10-K Item 7) of the last three 10-Ks, plus the year-end earnings release (8-K Item 2.02, Exhibit 99.1) | Earnings-call transcripts are not freely licensed. The release is management's own text for the same quarter. Paragraphs are kept when they speak to the ratio panel (revenue, margins, receivables, inventory, cash flow, reserves, customers, related parties), with up to 28 per MD&A and 12 per release. Each keeps its source, filing date and URL. |
| Restatement history | XBRL facts and `config/events.yaml` | 10-K/A count; changes from first-reported to as-known figures; public events dated **before** the screen date. Outcomes dated after it are withheld. |
| Wirecard | Annual reports 2014-2018 | Every figure with report and page in `config/wirecard.yaml`. The FY2018 column was read from page images and checked against the headline revenue (EUR 2,016.2m) and net income (EUR 347.4m). |

## Ratios

| Measure | Definition | Reference |
|---|---|---|
| Beneish M-Score | -4.84 + 0.920 DSRI + 0.528 GMI + 0.404 AQI + 0.892 SGI + 0.115 DEPI - 0.172 SGAI + 4.679 TATA - 0.327 LVGI; flag above -1.78 | Beneish (1999) |
| Altman Z-Score | 1.2 WC/TA + 1.4 RE/TA + 3.3 EBIT/TA + 0.6 MVE/TL + 1.0 Sales/TA; distress < 1.81, grey 1.81-2.99, safe > 2.99 | Altman (1968) |
| Accruals ratio | (net income - operating cash flow) / average total assets | Sloan (1996) |
| DSO, DIO, DPO | receivables / revenue, inventory / COGS, payables / COGS, times 365 | |
| Also reported | gross margin, SG&A % of revenue, cash conversion (CFO / net income), revenue growth | |

Choices where the textbook formula breaks, each flagged in the input so the model sees it:

- **Missing component.** A Beneish index with missing inputs is set to 1.0 (no change), and TATA to 0. Carvana tags
  no depreciation line, so its DEPI is always neutral.
- **Leases.** Operating-lease right-of-use assets count as hard assets in AQI. Beneish predates ASC 842, and adoption
  would otherwise read as a jump in soft assets (Lovesac's AQI went from 1.0 to 29.5 in the adoption year).
- **Non-positive revenue or margin.** When revenue or gross margin is zero or negative, the revenue-based indices are
  undefined and set to neutral. Plug Power reported negative 2020 revenue after warrant charges.
- **Non-consecutive years.** A year more than 400 days after the previous one gets no M-Score. This applies to
  e.l.f.'s change of fiscal year end.
- **Wirecard (IFRS, expenses by nature).** COGS is cost of materials. SG&A is personnel plus other operating
  expenses. Receivables and payables include the acquiring-business lines, the third-party-partner balances at the
  centre of the fraud.

## The LLM step

- **Prompt.** The prompt is applied verbatim (`prompts/forensic_prompt.txt`). A short output contract
  (`prompts/output_contract.txt`) is added so the answer can be checked in code. It does not change the analysis
  instructions. It requires one JSON object, a paragraph `ref` for every quote, and use of the inputs only, with the
  screen date treated as today.
- **Model.** Claude Sonnet, one company per call, in four batches that mix both groups. The model is never told which
  group a company is in. `fsad/llm.py` reproduces the step through the Anthropic API.
- **Validation** (`fsad/validate.py`). Every answer passes:
  - the enums and 1-10 ranges;
  - quotes under 15 words, found verbatim in the cited paragraph;
  - the date equal to that document's filing date.

  All 20 answers pass.

## Backtest

- **Return window.** Total return from 1 July 2024 to 30 June 2025, against the company's sector SPDR (XLK, XLY, XLI,
  XLF, XLP, XLV, XLB).
- **Flag rules,** fixed before any return was seen:
  - quant: latest M-Score > -1.78;
  - LLM: composite score >= 6;
  - screen: either of the two.
- **Separation from later events.** AUC of the composite score: the probability that a later-troubled company
  outscores a control.

## Results

- **The screen.** It flagged **SMCI, ELF and LOVE**, and all three lagged their sector by more than 25% over the
  next twelve months. Mean excess return was -45.5% for the three flagged names and +2.0% for the rest.
- **Each signal alone.**
  - The M-Score caught SMCI (-1.76) and ELF (-1.62).
  - The pre-set LLM cutoff of 6 caught only Lovesac.
  - The model recommended "pass" on all 20 companies, Wirecard included. It ranks risk well but never commits to a
    short on this evidence, so the flag has to come from its score, not its verdict.
- **Separation from later events.**
  - The composite score separates the groups completely: AUC 1.0. Every later-troubled company scored 2.5 or more,
    and every control 2.0 or less.
  - The M-Score alone gets an AUC of 0.61.
- **Misses.** The screen is not a return forecast.
  - Six names lagged their sector by more than 25%, among them Plug Power, Macy's and PepsiCo, and the screen flagged
    only three of the six.
  - Carvana, scored 4 by the model, outperformed its sector by over 150%.
- **Wirecard: caught in part.**
  - The M-Score never crosses the threshold (-2.6 to -2.3).
  - The model scores it 4 and passes.
  - Both of its gaps point at the real problem: partner receivables called "transitory" while they grew 55% in 2018,
    and an operating cash flow redefined in a way that flattered cash conversion.

## Limitations

- **Hindsight and leakage.**
  - The groups were chosen knowing the outcomes.
  - Five of the eight later-troubled companies already had a public restatement, SEC action or short report at the
    screen date (ADM, LOVE, PLUG, SMCI, XYZ), and it is in their input. Without them the AUC is still 1.0 (CVNA, ELF
    and M against the controls).
  - The model may recognise well-known companies despite the instruction to ignore later events. A blind test would
    need anonymised, pre-cutoff text.
- **Small sample.** With 19 names and 3 flags, no result here is statistically significant. The numbers describe this
  sample.
- **Text coverage.** The model sees keyword-filtered excerpts, not full filings. One batch reported reading the
  longest documents selectively.
- **XBRL tagging.** Tags vary across companies and years. The fallbacks are documented, but a misread tag can move a
  ratio. Super Micro's FY2018 cover-page share count, for one, comes from a filing made 18 months later.
- **Wirecard sources.** Its management text is limited to ten short quotes. The extraction declined to copy long
  passages of the copyrighted reports.

## References

- Altman, E. I. (1968). Financial ratios, discriminant analysis and the prediction of corporate bankruptcy. *The
  Journal of Finance*, 23(4), 589-609. https://doi.org/10.1111/j.1540-6261.1968.tb00843.x
- Beneish, M. D. (1999). The detection of earnings manipulation. *Financial Analysts Journal*, 55(5), 24-36.
  https://doi.org/10.2469/faj.v55.n5.2296
- Sloan, R. G. (1996). Do stock prices fully reflect information in accruals and cash flows about future earnings?
  *The Accounting Review*, 71(3), 289-315.
