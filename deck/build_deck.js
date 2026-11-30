// Results deck: node deck/build_deck.js (after `python -m deck.export_data`). Output: outputs/forensic_anomaly_detector.pptx
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");
const D = require("./deck_data.json");

const OUT = path.join(__dirname, "..", "outputs", "forensic_anomaly_detector.pptx");
// Sober palette shared with the Streamlit app (twenty companies, no single brand): navy, blue, muted gold, red for risk.
const HEX = { navy: "0F1E3D", ink: "1F2937", white: "FFFFFF", mist: "EEF2F7", slate: "64748B",
  blue: "2558A8", gold: "B7791F", red: "C2362B", grid: "E5E7EB", grey: "9AA5B4" };
const THEME = {
  name: "Forensic", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: HEX.ink, lt1: HEX.white, dk2: HEX.navy, lt2: HEX.mist, accent1: HEX.blue, accent2: HEX.gold,
    accent3: "1F9D55", accent4: "7C3AED", accent5: HEX.slate, accent6: HEX.red, hlink: HEX.blue, folHlink: "7C3AED" },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "AI forensic anomaly detector";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const S = D.summary, R = D.results, SCR = S.rules.flag_screen;
const pct = (x, d = 1, sign = true) => `${sign && x >= 0 ? "+" : ""}${(x * 100).toFixed(d)}%`;

pres.defineSlideMaster({
  title: "Dark", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 40,
      bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.2, w: 11.7, h: 1.6, fontSize: 18,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Dark list", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.6, w: 11.7, h: 1.0, fontSize: 36,
      bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content", background: { color: C.background1 }, margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.1, h: 0.9, fontSize: 28,
      bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "AI forensic anomaly detector  |  github.com/dmp009/forensic-anomaly-detector",
      options: { x: 0.6, y: 7.0, w: 9, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.slate, align: "right" },
});

const content = (section, title) => {
  const s = pres.addSlide({ masterName: "Content", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
};
const text = (s, t, o) => s.addText(t, { isTextBox: true, fontSize: 15, color: C.text1, margin: 0, valign: "top", ...o });
const card = (s, x, y, w, h, name) =>
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 },
    line: { color: C.background2 }, objectName: name });
const bullets = (items) => items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } }));
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  legendFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelColor: HEX.slate, valAxisLabelColor: HEX.slate,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, dataLabelFontSize: 10, dataLabelColor: HEX.ink,
  valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" }, legendFontSize: 11, legendColor: HEX.ink };
const header = (cols) => cols.map((t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.navy } } }));
const table = { fontSize: 12, fontFace: "Calibri", color: HEX.ink, border: { type: "solid", pt: 0.5, color: HEX.grid },
  valign: "middle", rowH: 0.4 };
// two series that never overlap, so one bar per company carries its group's colour
const split = (rows, key, test) => [
  { name: "Later faced allegations or action", labels: rows.map((r) => r.ticker), values: rows.map((r) => (test(r) ? r[key] : 0)) },
  { name: "Control", labels: rows.map((r) => r.ticker), values: rows.map((r) => (test(r) ? 0 : r[key])) },
];

// 1. Title
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "Dark", sectionTitle: "Opening" });
s.addText("Reading the numbers against what management says", { placeholder: "title" });
s.addText("Beneish, Altman and accruals on SEC data as first reported, then Claude reads each company's own MD&A for "
  + "narrative-versus-numbers gaps. Nineteen US companies screened as of 30 June 2024, and Wirecard as of April 2019.",
  { placeholder: "body" });
s.addNotes("The prompt is applied word for word. Every quote the model uses is checked in code against the filing.");

// 2. The answer
s = content("Opening", "Three names flagged; all three lagged their sector by more than 25%");
[[`${SCR.flagged.length} of ${S.n}`, `flagged by the screen: ${SCR.flagged.join(", ")}`, C.text2],
  [`${SCR.flagged_underperformed_by_25pct.length} of ${SCR.flagged.length}`, "flagged names that lagged their sector ETF by more than 25% over the next 12 months", C.accent6],
  [pct(SCR.mean_excess_flagged), `mean 12-month excess return of the flagged names, against ${pct(SCR.mean_excess_not_flagged)} for the rest`, C.accent6],
  [S.auc_composite_vs_later_events.toFixed(2), `AUC of the model's composite score against later accounting events; the M-Score alone gets ${S.auc_m_score_vs_later_events.toFixed(2)}`, C.accent1],
].forEach(([v, l, col], i) => {
  const x = 0.6 + i * 3.1;
  card(s, x, 1.6, 2.8, 2.7, `stat-${i}`);
  text(s, v, { x: x + 0.25, y: 1.85, w: 2.3, h: 1.0, fontSize: 38, bold: true, color: col, fontFace: "Cambria" });
  text(s, l, { x: x + 0.25, y: 2.9, w: 2.3, h: 1.3, fontSize: 12.5, color: C.accent5 });
});
text(s, bullets([
  "Every company that later faced allegations, a restatement or SEC action scored 2.5 or more; every control scored 2.0 or less.",
  "Read it with the caveats: the universe was picked with hindsight, five of the eight had public history at the screen date, and 19 names is a small sample.",
  "Wirecard is caught only in part: the M-Score never flags it, and the model finds the right weak spot but scores it 4 of 10.",
]), { x: 0.6, y: 4.65, w: 12.1, h: 2.1, fontSize: 15.5, paraSpaceAfter: 8 });

// 3. Method
pres.addSection({ title: "Method" });
s = content("Method", "Ratios on first-reported numbers, read against management's own words, then checked");
const flow = ["SEC XBRL, as first reported", "Beneish, Altman, accruals, DSO/DIO/DPO", "MD&A and earnings release excerpts",
  "Verbatim prompt, Claude", "Quotes checked against the filing", "12-month return vs sector ETF"];
flow.forEach((t, i) => {
  const x = 0.6 + i * 2.07;
  const dark = i === 3;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 1.83, h: 1.15, rectRadius: 0.08,
    fill: { color: dark ? C.text2 : C.background2 }, line: { color: dark ? C.text2 : C.background2 }, objectName: `flow-${i}` });
  text(s, t, { x: x + 0.1, y: 1.6, w: 1.63, h: 1.15, fontSize: 12.5, bold: true, align: "center", valign: "middle",
    color: dark ? C.background1 : C.text2 });
  if (i < flow.length - 1) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.86, y: 2.05, w: 0.18, h: 0.26,
    fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `arrow-${i}` });
});
[["Universe", "Eight US companies that later faced accounting allegations, restatements or SEC action (SMCI, CVNA, PLUG, XYZ, ELF, ADM, M, LOVE) and eleven large-cap controls. Chosen with hindsight: the test is separation, not live discovery."],
  ["Point in time", "Five fiscal years per company from the 10-Ks filed by 30 June 2024, each value as first reported. Restatements, SEC actions and short reports dated after that are withheld from the model."],
  ["Checks", "Each answer passes a validator: enums, 1-10 ranges, and every quote under 15 words found verbatim in the paragraph it cites, with that filing's date. 20 of 20 pass."],
].forEach(([h, b], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 3.15, 3.85, 2.6, `method-${i}`);
  text(s, h, { x: x + 0.25, y: 3.35, w: 3.35, h: 0.45, fontSize: 17, bold: true, color: C.text2, fontFace: "Cambria" });
  text(s, b, { x: x + 0.25, y: 3.9, w: 3.35, h: 1.75, fontSize: 13.5, color: C.text1 });
});

// 4. Scores
pres.addSection({ title: "Results" });
s = content("Results", "The model's composite score ranks every later-troubled name above every control");
const byScore = [...R].sort((a, b) => a.composite_risk_score - b.composite_risk_score);
s.addChart(pres.charts.BAR, split(byScore, "composite_risk_score", (r) => r.later_flagged), {
  x: 0.6, y: 1.4, w: 6.6, h: 5.4, barDir: "bar", barGrouping: "stacked", ...chartText, chartColors: [HEX.red, HEX.grey],
  showLegend: true, legendPos: "b", valAxisMinVal: 0, valAxisMaxVal: 7, valAxisMajorUnit: 1, catAxisLabelFontSize: 10,
  showTitle: true, title: "Composite risk score (1-10)", titleFontSize: 13, titleColor: HEX.ink, objectName: "score-chart",
});
s.addTable([header(["Rule", "Flagged", "Mean excess, 12m"]),
  ...[["M-Score > -1.78", "flag_quant"], ["Composite >= 6", "flag_llm"], ["Either (the screen)", "flag_screen"]].map(([l, k]) =>
    [l, S.rules[k].flagged.join(", "), pct(S.rules[k].mean_excess_flagged)])],
  { x: 7.6, y: 1.5, w: 5.1, colW: [1.9, 1.9, 1.3], ...table });
card(s, 7.6, 3.4, 5.1, 3.3, "score-card");
text(s, [
  { text: "What drives the separation", options: { bold: true, fontSize: 15, color: C.text2, breakLine: true } },
  ...bullets([`Without the five names that had public history at the screen date, the AUC is still ${S.auc_composite_excluding_public_history.toFixed(2)} (CVNA, ELF, M against the controls).`,
    "The model recommended \"pass\" on all 20 companies: it ranks risk well but never commits to a short on this evidence.",
    "It may also recognise well-known names despite the instruction to ignore later events."]),
], { x: 7.85, y: 3.6, w: 4.6, h: 3.0, fontSize: 13, paraSpaceAfter: 5 });

// 5. One gap, in full
const L = D.love, g = L.gaps[0], q = g.contradictory_management_claim;
s = content("Results", "What a gap looks like: Lovesac, the only name scored 6 or more");
card(s, 0.6, 1.4, 7.4, 5.3, "gap-card");
text(s, [
  { text: `${g.gap_id}  |  severity ${g.severity_score.toFixed(1)} / 10  |  ${g.fraud_pattern_match.replace(/_/g, " ")}`, options: { bold: true, fontSize: 14, color: C.accent6, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "The numbers", options: { bold: true, fontSize: 15, color: C.text2, breakLine: true } },
  { text: g.metric_trend, options: { fontSize: 14.5, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "What management said", options: { bold: true, fontSize: 15, color: C.text2, breakLine: true } },
  { text: `“${q.quote}”  (${q.source}, filed ${q.date})`, options: { fontSize: 14.5, italic: true, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Diligence step", options: { bold: true, fontSize: 15, color: C.text2, breakLine: true } },
  { text: g.recommended_diligence_step, options: { fontSize: 14.5 } },
], { x: 0.85, y: 1.6, w: 6.9, h: 5.0 });
text(s, [
  { text: `Composite ${L.composite_risk_score.toFixed(1)} / 10, verdict "${L.recommendation}"`, options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: L.short_thesis_or_pass.split(". ").slice(0, 3).join(". ") + ".", options: { fontSize: 13.5 } },
], { x: 8.4, y: 1.5, w: 4.3, h: 3.6 });
const love = R.find((r) => r.ticker === "LOVE");
card(s, 8.4, 5.3, 4.3, 1.4, "love-outcome");
text(s, `Next 12 months: ${pct(love.return_12m)} against ${pct(love.sector_return_12m)} for XLY. The SEC charged Lovesac in October 2024.`,
  { x: 8.6, y: 5.45, w: 3.9, h: 1.15, fontSize: 13, color: C.text2 });

// 6. Backtest
s = content("Results", "Flags preceded underperformance, but the screen is not a return forecast");
const byExcess = [...R].sort((a, b) => a.excess_12m - b.excess_12m);
s.addChart(pres.charts.BAR, [
  { name: "Flagged by the screen", labels: byExcess.map((r) => r.ticker), values: byExcess.map((r) => (r.flag_screen ? r.excess_12m : 0)) },
  { name: "Not flagged", labels: byExcess.map((r) => r.ticker), values: byExcess.map((r) => (r.flag_screen ? 0 : r.excess_12m)) },
], { x: 0.6, y: 1.4, w: 6.6, h: 5.4, barDir: "bar", barGrouping: "stacked", ...chartText, chartColors: [HEX.red, HEX.grey],
  showLegend: true, legendPos: "b", valAxisLabelFormatCode: "+0%;-0%", catAxisLabelPos: "low", catAxisLabelFontSize: 10,
  showTitle: true, title: "12-month return over the sector ETF, Jul 2024 - Jun 2025", titleFontSize: 13, titleColor: HEX.ink,
  objectName: "excess-chart" });
text(s, bullets([
  `All three flagged names lagged their sector by more than 25%: ${SCR.flagged.map((t) => `${t} ${pct(R.find((r) => r.ticker === t).excess_12m, 0)}`).join(", ")}.`,
  `Six names lagged by more than 25% in all; the screen flagged three of them. Plug Power, Macy's and PepsiCo were missed.`,
  "Carvana scored 4 (two related-party and cost-classification gaps) and then beat its sector by over 150%.",
  "Rules were fixed before returns were looked at. A cutoff of 5 would have flagged SMCI, PLUG and LOVE instead; that is hindsight, so it is reported as exploratory only.",
]), { x: 7.6, y: 1.6, w: 5.1, h: 5.0, fontSize: 14.5, paraSpaceAfter: 10 });

// 7. Wirecard
pres.addSection({ title: "Wirecard" });
const W = D.wdi;
s = content("Wirecard", "Wirecard: the ratios miss it, the model finds the weak spot but passes");
s.addChart(pres.charts.LINE, [
  { name: "M-Score", labels: D.wdi_ratios.map((r) => r.fy_end.slice(0, 4)), values: D.wdi_ratios.map((r) => r.m_score) },
  { name: "Flag threshold", labels: D.wdi_ratios.map((r) => r.fy_end.slice(0, 4)), values: D.wdi_ratios.map(() => -1.78) },
], { x: 0.6, y: 1.4, w: 5.6, h: 3.4, ...chartText, chartColors: [HEX.navy, HEX.red], lineSize: 2, lineDataSymbolSize: 7,
  showLegend: true, legendPos: "b", valAxisMinVal: -3, valAxisMaxVal: -1.5, valAxisLabelFormatCode: "0.0",
  showTitle: true, title: "Beneish M-Score, FY2014-FY2018 (as first reported)", titleFontSize: 13, titleColor: HEX.ink,
  objectName: "wdi-mscore" });
text(s, bullets([
  "The fraud inflated cash held with partners and partner receivables. Margins, growth and accruals kept looking normal, so all eight Beneish indices stay quiet.",
  `Composite ${W.composite_risk_score.toFixed(1)} / 10, verdict "${W.recommendation}": below the pre-set cutoff of 6.`,
]), { x: 0.6, y: 5.0, w: 5.6, h: 1.8, fontSize: 13.5, paraSpaceAfter: 6 });
W.gaps.forEach((gg, i) => {
  const y = 1.4 + i * 2.7;
  card(s, 6.6, y, 6.1, 2.5, `wdi-gap-${i}`);
  text(s, [
    { text: `${gg.gap_id}  |  severity ${gg.severity_score.toFixed(1)}  |  ${gg.fraud_pattern_match.replace(/_/g, " ")}`, options: { bold: true, fontSize: 13, color: C.accent6, breakLine: true } },
    { text: gg.metric_trend.split(". ").slice(0, 2).join(". ") + ".", options: { fontSize: 12, breakLine: true, paraSpaceAfter: 4 } },
    { text: `“${gg.contradictory_management_claim.quote}” (${gg.contradictory_management_claim.source.replace(" (combined management report)", "")})`, options: { fontSize: 12, italic: true, breakLine: true } },
    { text: gg.contradictory_management_claim.context, options: { fontSize: 12, color: C.text2 } },
  ], { x: 6.85, y: y + 0.15, w: 5.6, h: 2.25 });
});

// 8. Limits
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "Dark list", sectionTitle: "Close" });
s.addText("How far the result goes", { placeholder: "title" });
[["Limits", ["Universe chosen with hindsight, 19 names: the separation is descriptive, not statistically significant",
  "The model may recognise the companies; five had public history in their input",
  "Keyword-filtered excerpts, not full filings; no call transcripts; XBRL tags vary by company"]],
["Next steps", ["Re-run blind: anonymised text from before the model's training cutoff, on a random universe",
  "Score full filings and call transcripts with the API runner, and test the cutoff out of sample",
  "Add Dechow F-Score and a cash-at-third-parties check aimed at Wirecard-type frauds"]],
].forEach(([h, items], i) => {
  const x = 0.8 + i * 6.0;
  text(s, h, { x, y: 2.0, w: 5.5, h: 0.5, fontSize: 22, bold: true, color: C.background1, fontFace: "Cambria" });
  text(s, bullets(items), { x, y: 2.7, w: 5.5, h: 3.8, fontSize: 16, color: C.background2, paraSpaceAfter: 10 });
});

pres.writeFile({ fileName: OUT }).then(async () => {
  await applyTheme(OUT, THEME);
  console.log(`wrote ${OUT}`);
});
