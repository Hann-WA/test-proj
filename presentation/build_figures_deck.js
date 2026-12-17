// presentation/build_figures_deck.js
// Builds a 4-slide deck with ONLY the 4 chosen figures, all text in Poppins:
//   presentation/Bull_ELN_figures.pptx
// Numbers come from deck_data.json, pictures from charts/fig_*.png (made by figure_charts.py).
// Run, from the project folder:
//   python presentation/make_deck_data.py
//   python presentation/figure_charts.py
//   node presentation/build_figures_deck.js
// Poppins must be installed on the computer that opens the deck (files in presentation/fonts/).

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const d = JSON.parse(fs.readFileSync(path.join(HERE, "deck_data.json"), "utf8"));
const OUT = path.join(HERE, "Bull_ELN_figures.pptx");
const CH = (name) => path.join(HERE, "charts", "fig_" + name + ".png");
const FONT = "Poppins";

const THEME = {
  name: "ECD Figures",
  headFontFace: FONT,
  bodyFontFace: FONT,
  colors: {
    dk1: "1F2937", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894",
    accent4: "FCA311", accent5: "0AAC23", accent6: "DC3C3D",
    hlink: "257DE0", folHlink: "6A4CE2",
  },
};

const n0 = (x) => Math.round(x).toLocaleString("en-US");
const sign = (x) => (x >= 0 ? "+" : "−");
const pc = (x, k = 1) => sign(x) + Math.abs(x).toFixed(k) + "%";
const sk = (k) => Math.round(100 * k) + "%";
const fmtDate = (s) => { const [y, m, dd] = String(s).slice(0, 10).split("-"); return `${dd}/${m}/${y}`; };
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
  pres.author = "Han, ECD desk intern";
  pres.title = "Bull ELN backtest - key figures";
  pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
  const C = pres.SchemeColor;
  const footer = d.placeholder ? "PLACEHOLDER DATA – simulated prices, not real INTC" : "Data: " + d.source;

  // one layout: title, subtitle, footer, slide number (all Poppins)
  pres.defineSlideMaster({
    title: "FIGURE",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.75, fontFace: FONT,
          fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "sub", type: "body", x: 0.6, y: 1.1, w: 12.1, h: 0.45, fontFace: FONT,
          fontSize: 15, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
      { text: { text: footer, options: { x: 0.6, y: 7.0, w: 10.5, h: 0.3, fontFace: FONT, fontSize: 9,
          color: d.placeholder ? C.accent6 : C.text1, margin: 0 } } },
    ],
    slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 9, color: "6B7280", align: "right" },
  });

  // figure centred in the space between the subtitle and the "In short" band
  function figureSlide(title, sub, name, alt, takeaway, notes) {
    const s = pres.addSlide({ masterName: "FIGURE", sectionTitle: "Figures" });
    s.addText(title, { placeholder: "title" });
    s.addText(sub, { placeholder: "sub" });
    const box = { x: 0.6, y: 1.7, w: 12.1, h: 4.45 };
    const { w: pw, h: ph } = pngSize(CH(name));
    const k = Math.min(box.w / pw, box.h / ph);
    s.addImage({ path: CH(name), x: box.x + (box.w - pw * k) / 2, y: box.y + (box.h - ph * k) / 2, w: pw * k, h: ph * k, altText: alt });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 6.25, w: 12.1, h: 0.6, rectRadius: 0.1, fill: { color: C.background2 },
      line: { type: "none" }, objectName: "In short band" });
    s.addText([{ text: "In short:  ", options: { bold: true, color: C.text2 } }, { text: takeaway, options: { color: C.text1 } }],
      { x: 0.85, y: 6.25, w: 11.7, h: 0.6, fontFace: FONT, fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
    s.addNotes(notes);
  }

  const ex = d.example;
  const back = ex.PutPayoff + ex.HedgeTrading + ex.Dividends + ex.Costs;
  const w90 = d.windowsTable.filter((r) => Math.abs(r.k - d.strike) < 1e-9);
  const wins = w90.filter((r) => r.pnl > 0).length;
  const meanAbs = (a) => a.reduce((t, x) => t + Math.abs(x), 0) / a.length;
  const closer = meanAbs(w90.map((r) => r.pnl)) < meanAbs(w90.map((r) => r.noh));
  const range = (a) => `${pc(Math.min(...a))} to ${pc(Math.max(...a))}`;
  const big = d.bigYear;
  const h = d.hist, cut = h.sdN / h.sdH;

  pres.addSection({ title: "Figures" });

  // 1. one note, start to finish
  figureSlide(
    `The ${Math.round(ex.TenorM)}-month note ${ex.HedgedPnL >= 0 ? "made" : "lost"} ${sign(ex.HedgedPnL)}${n0(Math.abs(ex.HedgedPnL))} THB`,
    `Sold ${fmtDate(ex.Start)} at strike ${sk(d.strike)}, ends today – THB per 1,000,000 note`,
    "example", "Bar chart: discount given to the client, earned back by the put and the hedge, profit",
    `Maybank gave a ${n0(Math.abs(ex.PremiumGiven))} THB discount and earned ${sign(back)}${n0(Math.abs(back))} THB back with the put and the daily hedge.`,
    "Red: the discount Maybank gave the client at the start (the value of the put). Green: what the put payoff and the daily hedge trading brought back. " +
    "Navy: what is left after paying the client. The bond part always covers what Maybank owes.");

  // 2. every window that ends today
  figureSlide(
    `Today: we made money on ${wins} of ${w90.length} notes`,
    `Hedged result of each note sold X months ago that ends today, strike ${sk(d.strike)}, % of the note`,
    "today", "Bar chart: hedged result of each note by window, green made money, red lost",
    Math.abs(big.pct) >= 10
      ? `The big day: ${big.date}, the stock moved ${sign(big.pct)}${Math.abs(big.pct).toFixed(1)}% in one day. Owning the put, Maybank gained.`
      : "Notes win when the stock moved more than expected and lose when it was calm.",
    "Each bar is one note. 2m is the real product; 3m to 12m are the stress test. Green = Maybank made money, red = lost.");

  // 3. hedged vs no hedge, window by window
  figureSlide(
    closer ? "With the hedge, results stay closer to zero" : "Hedged vs no hedge, window by window",
    `Same notes, with and without the delta hedge, strike ${sk(d.strike)}, % of notional`,
    "windows", "Bar chart: hedged and unhedged P&L for each window from 2 to 12 months",
    `Hedged: ${range(w90.map((r) => r.pnl))}.  No hedge: ${range(w90.map((r) => r.noh))}.`,
    "Blue = delta hedged, orange = the same note with no hedge. The blue numbers under the bars are the hedged results.");

  // 4. all past notes
  figureSlide(
    cut >= 1.2 ? `Over all past notes, the hedge cuts the spread ${cut.toFixed(1)}x` : "Over all past notes, the hedge barely cuts the spread",
    `All ${n0(h.n)} notes with strike ${sk(d.strike)}, every start date and tenor`,
    "histogram", "Histogram: P&L per note with and without the delta hedge",
    `Spread (SD) ${h.sdH.toFixed(2)}% with the hedge vs ${h.sdN.toFixed(2)}% without – about ${Math.round(100 * (1 - h.sdH / h.sdN))}% less.`,
    "Each bar counts the notes whose P&L falls in that 4% bucket. Blue sits closer to zero than orange: the hedge removes part of the uncertainty.");

  await pres.writeFile({ fileName: OUT });
  try {
    const { applyTheme } = require(process.env.PPTX_SKILL_DIR + "/scripts/apply_theme.js");
    await applyTheme(OUT, THEME);
  } catch (e) {
    console.log("Theme colours not applied (" + e.message.split("\n")[0] + ")");
  }
  try { require("child_process").execSync(`zip -dq "${OUT}" "*/"`, { stdio: "ignore" }); } catch (e) { /* nothing to remove */ }
  console.log("Saved " + OUT);
}

main().catch((e) => { console.error(e); process.exit(1); });
