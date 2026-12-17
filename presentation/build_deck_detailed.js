// presentation/build_deck_detailed.js
// Builds the DETAILED 10-slide deck: presentation/Bull_ELN_backtest_detailed.pptx (then export it to PDF).
// Numbers come from deck_data.json, chart pictures from charts/detail_*.png.
// Every sentence that depends on the result is worked out from the numbers, so it stays true for any data.
// Run, from the project folder:
//   python presentation/make_deck_data.py
//   python presentation/deck_charts_detailed.py
//   node presentation/build_deck_detailed.js
// Needs Node with pptxgenjs (react-icons, react, react-dom and sharp are optional, for icons).

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const d = JSON.parse(fs.readFileSync(path.join(HERE, "deck_data.json"), "utf8"));
const OUT = path.join(HERE, "Bull_ELN_backtest_detailed.pptx");
const CH = (name) => path.join(HERE, "charts", "detail_" + name + ".png");

const THEME = {
  name: "ECD Backtest",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2937", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894",
    accent4: "FCA311", accent5: "0AAC23", accent6: "DC3C3D",
    hlink: "257DE0", folHlink: "6A4CE2",
  },
};
const HX = { muted: "6B7280", navy: "14213D", hedged: "257DE0", nohedge: "F47230", ice: "CADCFC", dark2: "22325A" };

const n0 = (x) => Math.round(x).toLocaleString("en-US");
const sign = (x) => (x >= 0 ? "+" : "−");
const thb = (x) => sign(x) + n0(Math.abs(x)) + " THB";
const pc = (x, k = 2) => sign(x) + Math.abs(x).toFixed(k) + "%";
const pct0 = (x) => Math.round(100 * x) + "%";
const sk = (k) => Math.round(100 * k) + "%";
const fmtDate = (s) => { const [y, m, dd] = String(s).slice(0, 10).split("-"); return `${dd}/${m}/${y}`; };

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

let icon = () => null;
async function loadIcons() {
  try {
    const React = require("react");
    const RDS = require("react-dom/server");
    const sharp = require("sharp");
    const fa = require("react-icons/fa");
    const cache = {};
    for (const [name, col] of [["FaLightbulb", "14213D"], ["FaCheck", "FFFFFF"], ["FaTimes", "FFFFFF"], ["FaExclamationTriangle", "FFFFFF"]]) {
      const svg = RDS.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + col, size: 256 }));
      const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
      cache[name] = "image/png;base64," + buf.toString("base64");
    }
    icon = (name) => cache[name] || null;
  } catch (e) {
    console.log("Icons skipped (" + e.message.split("\n")[0] + ")");
  }
}

async function main() {
  await loadIcons();
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
  pres.author = "Han, ECD desk intern";
  pres.title = "Bull ELN delta-hedge backtest, detailed version";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const warnText = d.placeholder ? "PLACEHOLDER DATA – simulated prices, not real INTC. Method is real, numbers are not." : "Data: " + d.source;
  const usd = String(d.source).includes("USD");

  // ---------------- layouts ----------------
  pres.defineSlideMaster({
    title: "TITLE",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.7, w: 11.7, h: 2.0, fontFace: THEME.headFontFace,
          fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.9, w: 11.7, h: 1.0, fontSize: 20,
          color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.8, fontFace: THEME.headFontFace,
          fontSize: 34, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "sub", type: "body", x: 0.6, y: 1.1, w: 12.1, h: 0.5, fontSize: 16,
          color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
      { text: { text: warnText, options: { x: 0.6, y: 7.0, w: 10.5, h: 0.3, fontSize: 10, bold: d.placeholder,
          color: d.placeholder ? C.accent6 : C.text1, margin: 0 } } },
    ],
    slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HX.muted, align: "right" },
  });
  pres.defineSlideMaster({
    title: "DARK",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 12.1, h: 0.8, fontFace: THEME.headFontFace,
          fontSize: 34, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: warnText, options: { x: 0.6, y: 7.0, w: 10.5, h: 0.3, fontSize: 10, bold: true, color: C.accent4, margin: 0 } } },
    ],
    slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HX.ice, align: "right" },
  });

  let section = "";
  const add = (master) => pres.addSlide({ masterName: master, sectionTitle: section });
  const newSection = (t) => { section = t; pres.addSection({ title: t }); };
  function content(title, sub) {
    const s = add("CONTENT");
    s.addText(title, { placeholder: "title" });
    if (sub) s.addText(sub, { placeholder: "sub" });
    return s;
  }
  function chart(s, name, x, y, w, h, alt) {
    const { w: pw, h: ph } = pngSize(CH(name));
    const k = Math.min(w / pw, h / ph);
    s.addImage({ path: CH(name), x, y, w: pw * k, h: ph * k, altText: alt });
  }
  function meaningCard(s, x, y, w, h, bullets, heading = "What it means") {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: C.background2 }, line: { type: "none" },
      rectRadius: 0.12, objectName: "Meaning card" });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.3, w: 0.5, h: 0.5, fill: { color: C.accent4 }, line: { type: "none" } });
    const img = icon("FaLightbulb");
    if (img) s.addImage({ data: img, x: x + 0.41, y: y + 0.41, w: 0.28, h: 0.28, altText: "Light bulb icon" });
    s.addText(heading, { x: x + 0.95, y: y + 0.3, w: w - 1.2, h: 0.5, fontSize: 18, bold: true, color: C.text2,
      valign: "middle", margin: 0, isTextBox: true });
    s.addText(bullets.map((b, i) => ({ text: b, options: { bullet: { indent: 15 }, breakLine: i < bullets.length - 1, paraSpaceAfter: 8 } })),
      { x: x + 0.3, y: y + 1.0, w: w - 0.55, h: h - 1.2, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  }
  function statBox(s, x, y, w, h, big, label, col) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, line: { type: "none" }, fill: { color: C.background1 } });
    s.addText(big, { x: x + 0.15, y: y + 0.08, w: w - 0.3, h: h * 0.56, fontSize: 30, bold: true, color: col,
      fontFace: THEME.headFontFace, valign: "bottom", margin: 0, isTextBox: true });
    s.addText(label, { x: x + 0.15, y: y + h * 0.64, w: w - 0.3, h: h * 0.32, fontSize: 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  }
  function numberCircle(s, x, y, txt) {
    s.addShape(pres.shapes.OVAL, { x, y, w: 0.55, h: 0.55, fill: { color: C.text2 }, line: { type: "none" } });
    s.addText(txt, { x, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle",
      margin: 0, isTextBox: true });
  }

  // ---------------- numbers used in the sentences ----------------
  const ex = d.example;
  const w90 = d.windowsTable.filter((r) => Math.abs(r.k - d.strike) < 1e-9);
  const tn = d.tenor, last = tn.TenorM.length - 1;
  const m9 = d.margin[String(d.strike)];
  const v = d.volGapStats;
  const cutFirst = tn.RiskCut[0], cutLast = tn.RiskCut[last];
  const cutMin = Math.min(...tn.RiskCut), cutMax = Math.max(...tn.RiskCut);
  const worksAll = cutMin >= 1.5;
  const below1 = tn.TenorM.filter((m, i) => tn.RiskCut[i] < 1);
  const histCut = d.hist.sdN / d.hist.sdH;
  const big = d.bigYear, bigTxt = `${sign(big.pct)}${Math.abs(big.pct).toFixed(1)}% on ${big.date}`;
  const gotShares = ex.S_T < ex.K;

  // ===================================================== 1. title
  newSection("Question");
  {
    const s = add("TITLE");
    s.addText("Does delta hedging a Bull ELN make money?", { placeholder: "title" });
    s.addText(`Backtest on INTC, data up to ${d.today} – detailed version`, { placeholder: "body" });
    if (d.placeholder) {
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 5.3, w: 7.6, h: 0.75, rectRadius: 0.1,
        fill: { color: C.accent6 }, line: { type: "none" }, objectName: "Placeholder badge" });
      const img = icon("FaExclamationTriangle");
      if (img) s.addImage({ data: img, x: 1.0, y: 5.45, w: 0.42, h: 0.42, altText: "Warning icon" });
      s.addText("Built on PLACEHOLDER data: the method is real, the numbers are not",
        { x: 1.6, y: 5.3, w: 6.7, h: 0.75, fontSize: 16, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
    } else {
      s.addText([{ text: "Data: ", options: { bold: true, color: C.accent4 } }, { text: d.source, options: { color: C.background2 } }],
        { x: 0.8, y: 5.3, w: 11.7, h: 0.6, fontSize: 16, valign: "middle", margin: 0, isTextBox: true });
    }
    s.addNotes("Ten slides: the question, how the test works, the answer for one note, then the results for all windows and tenors, and the conclusions.");
  }

  // ===================================================== 2. question + short answer
  {
    const s = content("The question and the short answer", "Every window is one note that starts X months ago and matures today");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.85, w: 4.5, h: 4.9, rectRadius: 0.12, fill: { color: C.text2 },
      line: { type: "none" }, objectName: "Question card" });
    s.addText("“If Maybank sold a Bull ELN 2, 3, … 12 months ago and delta hedged it every day, do we make money today?”",
      { x: 0.9, y: 2.1, w: 3.95, h: 1.5, fontSize: 17, italic: true, color: C.background1, valign: "top", margin: 0, isTextBox: true });
    s.addText([
      { text: "Short answer", options: { bold: true, color: C.accent4, fontSize: 16, breakLine: true } },
      { text: "The bond is always covered.", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: "The put premium comes back only when the stock moves MORE than priced.", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: worksAll ? `Hedging cuts the risk ${cutMin.toFixed(1)}–${cutMax.toFixed(1)}x, also for 3–12 months.`
                       : `Hedging cuts the risk ${cutFirst.toFixed(1)}x for ${tn.TenorM[0]}-month notes, but not for long notes.`,
        options: { bullet: { indent: 15 }, breakLine: true } },
      { text: "The profit must come from the margin.", options: { bullet: { indent: 15 } } },
    ], { x: 0.9, y: 3.75, w: 3.95, h: 2.85, fontSize: 14, color: C.background2, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 6 });

    const X0 = 5.9, W = 6.4, Y0 = 2.25, ROW = 0.37;
    s.addText("12 months ago", { x: X0 - 0.2, y: 1.8, w: 2, h: 0.3, fontSize: 12, color: C.text1, margin: 0, isTextBox: true });
    s.addText(`Today = ${d.today}`, { x: X0 + W - 2.4, y: 1.8, w: 2.6, h: 0.3, fontSize: 12, bold: true, color: C.text2,
      align: "right", margin: 0, isTextBox: true });
    d.windows.slice().reverse().forEach((m, i) => {
      const y = Y0 + i * ROW, x = X0 + ((12 - m) / 12) * W;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: X0 + W - x, h: 0.27, rectRadius: 0.06,
        fill: { color: m <= 2 ? C.accent4 : C.accent1 }, line: { type: "none" }, objectName: `Window ${m}m` });
      s.addText(`${m}m`, { x: x - 0.6, y, w: 0.5, h: 0.27, fontSize: 12, color: C.text1, align: "right", valign: "middle", margin: 0, isTextBox: true });
    });
    s.addShape(pres.shapes.LINE, { x: X0 + W, y: 2.15, w: 0, h: d.windows.length * ROW + 0.1, line: { color: HX.navy, width: 1.5, dashType: "dash" } });
    const ly = Y0 + d.windows.length * ROW + 0.2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: ly, w: 0.3, h: 0.2, rectRadius: 0.04, fill: { color: C.accent4 }, line: { type: "none" } });
    s.addText("Real product (1–2 months)", { x: X0 + 0.4, y: ly - 0.05, w: 2.6, h: 0.3, fontSize: 12, color: C.text1, margin: 0, isTextBox: true });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0 + 3.2, y: ly, w: 0.3, h: 0.2, rectRadius: 0.04, fill: { color: C.accent1 }, line: { type: "none" } });
    s.addText("Stress test (3–12 months)", { x: X0 + 3.6, y: ly - 0.05, w: 2.8, h: 0.3, fontSize: 12, color: C.text1, margin: 0, isTextBox: true });
    s.addNotes("Each bar is one note. All notes end today, the last close in the data file. The real Bull ELN lives 1 or 2 months (gold). " +
      "The longer notes (blue) are the supervisor's stress test. The short answer on the left is explained on the next slides.");
  }

  // ===================================================== 3. how the test works
  newSection("Method");
  {
    const s = content("How the test works", "The note = discount bond + a put the client sells. Maybank owns the put and hedges it");
    const steps = [
      ["Day 0: sale", `Client pays ${ex.IssuePct.toFixed(2)}% = bond ${(100 * ex.BondPV / d.notional).toFixed(2)}% − put ${ex.PutPremiumPct.toFixed(2)}%. Maybank now owns the put.`],
      ["Every day", "Maybank holds −delta × N shares: buys when the stock falls, sells when it rises. Cash earns r."],
      ["Maturity", "Stock ≥ strike: pay 100% cash. Stock < strike: deliver N = Notional / K shares."],
      ["Today", "The cash left is the profit. Older notes are carried to today at r."],
    ];
    const cw = 2.85, gap = 0.233;
    steps.forEach(([h, t], i) => {
      const x = 0.6 + i * (cw + gap);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.85, w: cw, h: 2.5, rectRadius: 0.12, fill: { color: C.background2 },
        line: { type: "none" }, objectName: "Step " + h });
      numberCircle(s, x + 0.3, 2.05, String(i + 1));
      s.addText(h, { x: x + 1.0, y: 2.05, w: cw - 1.2, h: 0.55, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: x + 0.3, y: 2.75, w: cw - 0.55, h: 1.5, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
      if (i < 3) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + cw + 0.04, y: 2.95, w: 0.16, h: 0.3, rotate: 90,
        fill: { color: C.accent4 }, line: { type: "none" } });
    });
    const fx = Math.exp(d.rate * ex.CarryDaysToToday / 252), gx = Math.exp(d.rate * ex.TenorDays / 252) * fx;
    const ex5 = [["Issue price received", ex.IssuePrice, "+"], ["Interest on cash", ex.IssuePrice * (gx - 1), "+"],
      ["Hedge trading, costs, dividends", ex.HedgeTrading + ex.Costs + ex.Dividends, "+"],
      [gotShares ? "Shares given to the client (value)" : "Paid to the client", -ex.Payout * fx, "−"],
      ["Cash left = profit", ex.HedgedPnL, "="]];
    s.addText(`Worked example – ${Math.round(ex.TenorM)}-month window, strike ${sk(d.strike)}, sold ${fmtDate(ex.Start)} (THB):`,
      { x: 0.6, y: 4.55, w: 12.1, h: 0.4, fontSize: 16, bold: true, color: C.text2, margin: 0, isTextBox: true });
    const bw = 2.2, bg = (12.1 - 5 * bw) / 4;
    ex5.forEach(([lab, val], i) => {
      const x = 0.6 + i * (bw + bg), end = i === 4;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 5.05, w: bw, h: 1.15, rectRadius: 0.1, line: { type: "none" },
        fill: { color: end ? C.text2 : C.background2 }, objectName: "Example " + lab });
      s.addText(sign(val) + n0(Math.abs(val)), { x: x + 0.12, y: 5.13, w: bw - 0.24, h: 0.55, fontSize: 22, bold: true,
        color: end ? C.accent4 : (val >= 0 ? C.text2 : C.accent6), fontFace: THEME.headFontFace, valign: "middle", margin: 0, isTextBox: true });
      s.addText(lab, { x: x + 0.12, y: 5.68, w: bw - 0.24, h: 0.45, fontSize: 12, color: end ? C.background2 : C.text1, valign: "top", margin: 0, isTextBox: true });
      // values carry their own sign, so "+" between boxes and "=" before the result reads correctly
      if (i < 4) s.addText(i === 3 ? "=" : "+", { x: x + bw, y: 5.05, w: bg, h: 1.15, fontSize: 22, bold: true, color: C.text2,
        align: "center", valign: "middle", margin: 0, isTextBox: true });
    });
    s.addText(`The code checks this sum with an assert for every note. With no hedge, the same note would end at ${thb(ex.UnhedgedPnL)}.`,
      { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, italic: true, color: C.text1, margin: 0, isTextBox: true });
    s.addNotes("The client buys the note at a discount: the bond present value minus the value of the put the client sells. " +
      "If the stock ends below the strike, the client receives shares worth less than the notional. Maybank owns the put and hedges with -delta x N shares. " +
      (usd ? "The prices are in USD while the notional is in THB; no FX is modelled, so read the THB amounts as if the price were in THB. " : "") +
      "Every THB goes through one cash account, so the cash left at the end is the profit.");
  }

  // ===================================================== 4. bond + premium covered, and why
  newSection("Results");
  {
    const s = content("Did Maybank cover the bond and the premium?",
      `Example: ${Math.round(ex.TenorM)}-month window, strike ${sk(d.strike)}, sold ${fmtDate(ex.Start)}, matures today`);
    chart(s, "waterfall_money", 0.6, 1.7, 5.95, 3.95, "Waterfall: bond leg, put premium given, put payoff, hedge trading, margin and costs, profit");
    chart(s, "waterfall_why", 6.75, 1.7, 5.95, 3.95, "Waterfall: gamma gains, theta, vol re-mark and other, profit");
    const back = ex.PutPayoff + ex.HedgeTrading + ex.Dividends + ex.Costs;
    const gammaWon = ex.Gamma + ex.Theta >= 0;
    const checks = [
      ["Bond covered", `Bond leg ${thb(ex.BondLeg)}: the bond part grown at r is exactly what we owe.`, true],
      [back + ex.PremiumGiven >= 0 ? "Premium covered" : "Premium not covered", `Gave ${thb(ex.PremiumGiven)}; put + hedge brought back ${thb(back)}.`, back + ex.PremiumGiven >= 0],
      [ex.HedgedPnL > 0 ? "Profit kept" : "No profit",
       `Gamma ${thb(ex.Gamma)} ${gammaWon ? "beat" : "lost to"} theta ${thb(ex.Theta)}: realised vol ${(100 * ex.VolRealised).toFixed(1)}% ${ex.VolRealised >= ex.VolPriced ? ">" : "<"} priced ${(100 * ex.VolPriced).toFixed(1)}%.`,
       ex.HedgedPnL > 0],
    ];
    const cw = 3.9, gap = (12.1 - 3 * cw) / 2;
    checks.forEach(([h, t, ok], i) => {
      const x = 0.6 + i * (cw + gap), y = 5.75;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: 1.1, rectRadius: 0.1, fill: { color: C.background2 },
        line: { type: "none" }, objectName: "Check " + (i + 1) });
      s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.2, w: 0.45, h: 0.45, fill: { color: ok ? C.accent5 : C.accent6 }, line: { type: "none" } });
      const im = icon(ok ? "FaCheck" : "FaTimes");
      if (im) s.addImage({ data: im, x: x + 0.31, y: y + 0.31, w: 0.23, h: 0.23, altText: ok ? "Check mark" : "Cross" });
      s.addText(`${i + 1}. ${h}`, { x: x + 0.8, y: y + 0.15, w: cw - 1.0, h: 0.5, fontSize: 16, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: x + 0.2, y: y + 0.65, w: cw - 0.35, h: 0.42, fontSize: 12, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
    s.addNotes(`Left: where the money went. The bond leg is zero. Maybank gave a discount (the put premium) of ${thb(ex.PremiumGiven)}. ` +
      `The put paid ${thb(ex.PutPayoff)} and the daily hedge trading gave ${thb(ex.HedgeTrading)}, so ${thb(ex.HedgedPnL)} is left. ` +
      `Biggest one-day move in this note: ${sign(d.bigExample.pct)}${Math.abs(d.bigExample.pct).toFixed(1)}% on ${d.bigExample.date}. ` +
      "Right: why. Re-hedging earns gamma gains when the stock moves; owning the put costs theta every day. " +
      "'Vol re-mark and other' includes the put being re-priced with a new rolling vol and the part of a big jump that a daily hedge cannot follow.");
  }

  // ===================================================== 5. window by window
  {
    const s = content("Do we make money today? Window by window", `Strike ${sk(d.strike)}: hedged vs no hedge, % of notional, every note matures today`);
    chart(s, "windows", 0.6, 1.75, 8.0, 5.0, "Bar chart: hedged and unhedged P&L for each window from 2 to 12 months");
    const allW = d.windowsTable, winH = allW.filter((r) => r.pnl > 0).length, winN = allW.filter((r) => r.noh > 0).length;
    const hMin = Math.min(...w90.map((r) => r.pnl)), hMax = Math.max(...w90.map((r) => r.pnl));
    const nMin = Math.min(...w90.map((r) => r.noh)), nMax = Math.max(...w90.map((r) => r.noh));
    meaningCard(s, 8.9, 1.8, 3.85, 4.95, [
      `Hedged: ${pc(hMin, 1)} to ${pc(hMax, 1)}. No hedge: ${pc(nMin, 1)} to ${pc(nMax, 1)}.`,
      `All 3 strikes: Maybank made money on ${winH} of ${allW.length} windows hedged, ${winN} with no hedge.`,
      Math.abs(big.pct) >= 10
        ? `Most windows include ${big.date}: the stock moved ${sign(big.pct)}${Math.abs(big.pct).toFixed(1)}% in one day. A daily hedge cannot follow that jump; as owner of the put, Maybank gained.`
        : "The hedge does not guarantee a profit: the result depends on how much the stock moved.",
    ]);
    s.addNotes("Each pair of bars is one window: a note sold X months ago that matures today. Blue = delta hedged, orange = the same note with no hedge. " +
      "The other strikes are in output/tables/B_windows.csv.");
  }

  // ===================================================== 6. risk cut
  {
    const title6 = histCut >= 1.5 ? `Does delta hedging work? It cuts the risk about ${histCut.toFixed(1)}x`
                                  : "Does delta hedging work? Not much, over all tenors";
    const s = content(title6, `Every start date in the data, all tenors, strike ${sk(d.strike)}`);
    chart(s, "histogram", 0.6, 1.75, 8.0, 5.0, "Histogram: P&L per note with and without the delta hedge");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.9, y: 1.8, w: 3.85, h: 4.95, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" } });
    statBox(s, 9.1, 2.0, 1.65, 1.4, d.hist.sdH.toFixed(1) + "%", "SD hedged", HX.hedged);
    statBox(s, 10.9, 2.0, 1.65, 1.4, d.hist.sdN.toFixed(1) + "%", "SD no hedge", HX.nohedge);
    s.addText([
      { text: "Hedged notes sit closer to 0.", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: "No-hedge notes follow the stock: big losses and big gains.", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: `Risk cut = ${histCut.toFixed(1)}x: the hedge removes about ${Math.round(100 * (1 - d.hist.sdH / d.hist.sdN))}% of the spread.`,
        options: { bullet: { indent: 15 }, bold: true } },
    ], { x: 9.15, y: 3.65, w: 3.4, h: 2.9, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 8 });
    s.addNotes("SD (standard deviation) measures how spread out the results are. This slide mixes all tenors; the next slides split them. " +
      "The hedge does not remove the cost of the put, but it should remove most of the uncertainty about the result.");
  }

  // ===================================================== 7. vol gap
  {
    const s = content("What decides win or lose: the vol gap", "Realised vol (how much the stock really moved) minus the vol used to price the put");
    chart(s, "vol_gap", 0.6, 1.75, 8.0, 5.0, "Scatter: hedged P&L against realised minus priced vol");
    meaningCard(s, 8.9, 1.8, 3.85, 4.95, [
      `Correlation ${v.corr.toFixed(2)}: the dots follow a clear line.`,
      `Stock moved MORE than priced: Maybank made money on ${pct0(v.upWin)} of notes (average ${pc(v.upAvg)}).`,
      `Moved LESS: made money on only ${pct0(v.dnWin)} (average ${pc(v.dnAvg)}).`,
      "Direction does not matter much once hedged – the size of the moves does.",
    ]);
    s.addNotes("Each dot is one note. Right of zero, the stock moved more than the vol we priced: gamma gains beat theta and Maybank wins. " +
      "Left of zero, the stock was calmer than priced: theta wins and Maybank loses. Darker dots are longer notes.");
  }

  // ===================================================== 8. tenor stress test
  {
    const s = content(worksAll ? "Longer notes: the hedge still works, but risk grows" : "Longer notes: the hedge stops helping",
      `Supervisor's stress test: tenors 3 to 12 months, strike ${sk(d.strike)}`);
    chart(s, "tenor", 0.6, 1.75, 8.0, 5.0, "Line chart: spread of P&L with and without hedge for tenors 2 to 12 months");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.9, y: 1.8, w: 3.85, h: 4.95, rectRadius: 0.12, fill: { color: C.background2 }, line: { type: "none" } });
    statBox(s, 9.1, 2.0, 1.65, 1.35, cutFirst.toFixed(1) + "x", `risk cut at ${tn.TenorM[0]}m`, HX.hedged);
    statBox(s, 10.9, 2.0, 1.65, 1.35, cutLast.toFixed(1) + "x", `risk cut at ${tn.TenorM[last]}m`, cutLast < 1 ? "DC3C3D" : HX.hedged);
    const items = worksAll ? [
      { text: `Still works: risk cut ${cutMin.toFixed(1)}x–${cutMax.toFixed(1)}x at every tenor.`, options: { bold: true, breakLine: true } },
      { text: "Longer notes are harder because:", options: { breakLine: true } },
      { text: "more time for realised vol to drift from priced vol", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: "more vega: a long put reacts more to vol changes", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: `more at stake: put premium ${tn.AvgPutPremiumPct[0].toFixed(1)}% → ${tn.AvgPutPremiumPct[last].toFixed(1)}%`, options: { bullet: { indent: 15 } } },
    ] : [
      { text: below1.length ? `For ${below1[0]}–${below1[below1.length - 1]} months the hedged spread is BIGGER than with no hedge.`
                            : `The risk cut falls to ${cutMin.toFixed(1)}x for long notes.`, options: { bold: true, breakLine: true } },
      { text: "Why:", options: { breakLine: true } },
      { text: "the stock rose a lot, so unhedged long notes just lost the discount: a steady loss", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: "hedged long notes carry a bigger, longer bet on vol", options: { bullet: { indent: 15 }, breakLine: true } },
      { text: `put premium ${tn.AvgPutPremiumPct[0].toFixed(1)}% → ${tn.AvgPutPremiumPct[last].toFixed(1)}%`, options: { bullet: { indent: 15 } } },
    ];
    s.addText(items, { x: 9.15, y: 3.55, w: 3.45, h: 3.1, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 6 });
    s.addNotes("The numbers on the chart are the risk cut: SD with no hedge divided by SD with the hedge. Below 1x means the hedge made the result more spread out. " +
      "With about two years of data, a 12-month note has only about one non-overlapping period, so long-tenor results rest on very little history.");
  }

  // ===================================================== 9. margin
  {
    const s = content("How much margin keeps a profit?", "Upfront margin (% of notional) that the client pays on top of the fair price");
    chart(s, "margin", 0.6, 1.75, 8.0, 5.0, "Bar chart: margin needed for 90% of notes and for the average note to make money, by tenor");
    meaningCard(s, 8.9, 1.8, 3.85, 4.95, [
      `Real product (${m9.tenor[0]}m): about ${m9.m90[0].toFixed(1)}% margin makes 90% of notes profitable.`,
      `It rises to about ${m9.m90[m9.m90.length - 1].toFixed(1)}% at ${m9.tenor[m9.tenor.length - 1]}m, because the hedged spread widens.`,
      `For only an AVERAGE profit, ${Math.min(...m9.mavg).toFixed(1)}%–${Math.max(...m9.mavg).toFixed(1)}% is enough: on average the hedge is close to fair.`,
      "The margin is the real source of Maybank's profit.",
    ]);
    s.addNotes("The margin is cash Maybank keeps on day 0 (issue price = fair price + margin). It adds the same amount to every note, " +
      "so the 90% margin is the 90th percentile of what each note needs to break even. All strikes are in output/tables/F_margin_needed.csv.");
  }

  // ===================================================== 10. takeaways
  newSection("Conclusion");
  {
    const s = add("DARK");
    s.addText("Key takeaways", { placeholder: "title" });
    const pts = [
      ["The bond is always covered", "Its present value grows at r to exactly what we owe. The bond leg is 0 in every note."],
      ["The hedge decides the premium", "The put premium comes back only if realised vol ≥ priced vol (gamma ≥ theta)."],
      worksAll
        ? [`Hedging cuts the risk ${cutMin.toFixed(1)}–${cutMax.toFixed(1)}x`, `Also for 3–12 month notes, but the hedged spread grows: ${tn.SDHedgedPct[0].toFixed(1)}% → ${tn.SDHedgedPct[last].toFixed(1)}%.`]
        : ["Hedging helps short notes", `Risk cut ${cutFirst.toFixed(1)}x at ${tn.TenorM[0]} months, only ${cutLast.toFixed(1)}x at ${tn.TenorM[last]}. Big jumps (${bigTxt}) cannot be hedged daily.`],
      ["Profit must come from margin", `About ${m9.m90[0].toFixed(1)}% margin made 90% of ${m9.tenor[0]}-month notes profitable (${m9.m90[m9.m90.length - 1].toFixed(1)}% at ${m9.tenor[m9.tenor.length - 1]} months).`],
    ];
    pts.forEach(([h, t], i) => {
      const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 2.35;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 2.15, rectRadius: 0.12, fill: { color: HX.dark2 },
        line: { type: "none" }, objectName: "Takeaway " + (i + 1) });
      s.addText(String(i + 1), { x: x + 0.3, y: y + 0.2, w: 0.8, h: 0.9, fontSize: 44, bold: true, color: C.accent4,
        fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
      s.addText(h, { x: x + 1.2, y: y + 0.25, w: 4.5, h: 0.6, fontSize: 20, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: x + 1.2, y: y + 0.9, w: 4.5, h: 1.1, fontSize: 15, color: C.background2, valign: "top", margin: 0, isTextBox: true });
    });
    s.addText([
      { text: "Limits: ", options: { bold: true, color: C.accent4 } },
      { text: "hedge once a day at the close (big jumps cannot be hedged) · historical 25-day vol, not implied vol · no trading costs · " +
        "long tenors have only 1–3 independent periods" + (d.placeholder ? " · placeholder prices" : "") +
        (usd ? " · prices in USD, notional in THB (no FX)" : ""), options: { color: C.background2 } },
    ], { x: 0.6, y: 6.2, w: 12.1, h: 0.65, fontSize: 14, valign: "middle", margin: 0, isTextBox: true });
    s.addNotes("These four points answer the supervisor's question. To check: confirm the big one-day move in the work file, " +
      "and whether the hedge would really be done in a Thai DR (ratio, FX, trading hours).");
  }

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
