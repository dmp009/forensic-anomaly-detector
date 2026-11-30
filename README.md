# AI forensic anomaly detector

[![CI](https://github.com/dmp009/forensic-anomaly-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/dmp009/forensic-anomaly-detector/actions/workflows/ci.yml)

**Live demo:** https://forensic-anomaly-detector.streamlit.app

A short-seller's first pass, automated. Classic forensic ratios (Beneish M-Score, Altman Z, accruals, working-capital
days) are computed on SEC data **as first reported**, then Claude reads each company's own MD&A and earnings releases
and looks for places where management's story and the numbers disagree. Every quote it cites is checked against the
filing in code.

Nineteen US companies are screened as of **30 June 2024**: eight that later faced accounting allegations,
restatements or SEC action, and eleven large-cap controls. Wirecard is screened as of April 2019, more than a year
before its collapse.

## Results

| Rule (fixed before returns were seen) | Flagged | Mean 12-month excess return vs sector ETF |
|---|---|---:|
| M-Score > -1.78 | SMCI, ELF | -49.9% |
| LLM composite score >= 6 | LOVE | -36.8% |
| **Either (the screen)** | **SMCI, ELF, LOVE** | **-45.5%** (rest: +2.0%) |

- **All three flagged names lagged their sector by more than 25%** from July 2024 to June 2025.
- **The composite score ranks every later-troubled company above every control (AUC 1.0)**: 2.5 or more against 2.0
  or less. The M-Score alone gets 0.61. The separation holds without the five names whose trouble was already public.
- **It misses too.** Plug Power, Macy's and PepsiCo lagged by more than 25% and were not flagged. Carvana scored 4
  and beat its sector by 151%. The model said "pass" on all 20 companies: use its score, not its verdict.
- **Wirecard: caught in part.** The M-Score never crosses the threshold (-2.6 to -2.3). The model scores it 4 and
  passes, but both of its gaps target the real problem: partner receivables called "transitory" while they grew 55%,
  and a redefined operating cash flow.

## How it works

```
SEC XBRL (as first reported) ─► Beneish, Altman, accruals, DSO/DIO/DPO ─┐
SEC filings: MD&A + earnings releases ─► paragraphs with date and URL ──┼─► verbatim prompt ─► Claude ─► JSON
config/events.yaml: history known at the screen date ───────────────────┘                              │
                         fsad.validate: schema, ranges, verbatim quotes ◄──────────────────────────────┘
                         fsad.backtest: 12-month return vs sector SPDR, AUC
```

| Piece | What it does |
|---|---|
| `fsad/sec.py`, `fsad/panel.py` | EDGAR client with cache; statements as first reported and as known at the screen date |
| `fsad/ratios.py` | Beneish, Altman, accruals, working-capital days, revisions |
| `fsad/mdna.py` | MD&A (10-K Item 7) and earnings-release paragraphs, keyword-filtered |
| `fsad/inputs.py` | One prompt input per company: ratio panel, history, excerpts |
| `prompts/forensic_prompt.txt` | The prompt, verbatim; `output_contract.txt` adds only the JSON contract |
| `fsad/llm.py` | Runs the prompt through the Anthropic API (`make llm`) |
| `fsad/validate.py` | Checks every answer, including each quote against its source paragraph |
| `fsad/wirecard.py` | The Wirecard case from its IFRS annual reports |
| `fsad/backtest.py` | Flags, returns, AUC and robustness checks |

The committed analyses were produced in a Claude session, without an API key, from exactly these inputs and prompt.
Anyone with `ANTHROPIC_API_KEY` can rerun them with `make llm`.

## Deliverables

- **App** (`make app`): screen results, each company's gaps with links to the filings, Wirecard, the backtest and the
  methodology.
- **Deck**: `outputs/forensic_anomaly_detector.pptx`, 8 slides.
- **Docs**: [`docs/summary.md`](docs/summary.md) (one page) and [`docs/methodology.md`](docs/methodology.md).

## Run it

```bash
make install      # Python 3.13 venv
make test         # ratios checked by hand, validator, backtest, every app page
make validate     # re-check every committed answer
make app          # Streamlit
make data         # refresh SEC data and prices (network; set SEC_CONTACT in .env)
```

## Limits

The universe was chosen with hindsight and has 19 names: the result describes this sample and is not statistically
significant. The model may recognise well-known companies. It reads keyword-filtered excerpts, not full filings or
call transcripts, and XBRL tags vary by company. Research project, not investment advice.

---

### Résumé en français

Détecteur d'anomalies comptables assisté par IA. Les ratios forensiques classiques (M-Score de Beneish, Z-Score
d'Altman, accruals, délais clients, stocks et fournisseurs) sont calculés sur les données XBRL de la SEC telles que
publiées initialement, avant tout retraitement. Claude lit ensuite le rapport de gestion (MD&A) et les communiqués de
résultats de chaque société et relève les écarts entre le discours de la direction et les chiffres. Chaque citation
est vérifiée mot pour mot dans le document source. Sur 19 sociétés américaines au 30 juin 2024, le filtre en signale
trois (SMCI, ELF, LOVE), qui ont toutes sous-performé leur secteur de plus de 25 % sur les douze mois suivants. Le
score composite classe toutes les sociétés ensuite mises en cause au-dessus de tous les témoins. Wirecard n'est
détecté qu'en partie : le M-Score reste sous le seuil, mais le modèle cible bien les créances sur partenaires. Univers
choisi a posteriori et échantillon réduit : résultat descriptif. Livrables : application Streamlit, présentation et
documentation.
