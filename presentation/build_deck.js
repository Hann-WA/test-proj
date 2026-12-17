// presentation/build_deck.js
// Builds the SIMPLE 7-slide deck: presentation/Bull_ELN_backtest_simple.pptx (then export it to PDF).
// Numbers come from deck_data.json, chart pictures from charts/.
// Run, from the project folder:
//   python presentation/make_deck_data.py
//   python presentation/deck_charts.py
//   node presentation/build_deck.js
// Needs Node with pptxgenjs (react-icons, react, react-dom and sharp are optional, for icons).

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const HERE = __dirname;
const d = JSON.parse(fs.readFileSync(path.join(HERE, "deck_data.json"), "utf8"));
const OUT = path.join(HERE, "Bull_ELN_backtest_simple.pptx");
const CH = (name) => path.join(HERE, "charts", name + ".png");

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
const HX = { muted: "6B7280", ice: "CADCFC", dark2: "22325A" };

const n0 = (x) => Math.round(x).toLocaleString("en-US");
const sgn = (x) => (x >= 0 ? "+" : "−") + n0(Math.abs(x));
const sk = (k) => Math.round(100 * k) + "%";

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
    for (const [name, col] of [["FaLightbulb", "14213D"], ["FaCheck", "FFFFFF"], ["FaTimes", "FFFFFF"],
                               ["FaExclamationTriangle", "FFFFFF"]]) {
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
  pres.title = "Bull ELN delta-hedge backtest, simple version";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const warnText = d.placeholder ? "PLACEHOLDER DATA – simulated prices, not real INTC" : "Data: " + d.source;
  const warnCol = d.placeholder ? C.accent6 : C.text1;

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
      { placeholder: { options: { name: "sub", type: "body", x: 0.6, y: 1.1, w: 12.1, h: 0.5, fontSize: 18,
          color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
      { text: { text: warnText, options: { x: 0.6, y: 7.0, w: 10.5, h: 0.3, fontSize: 10, bold: d.placeholder, color: warnCol, margin: 0 } } },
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
    s.addImage({ path: CH(name), x: x + (w - pw * k) / 2, y, w: pw * k, h: ph * k, altText: alt });
  }
  // the repeated motif: tinted card with a gold light-bulb circle, "In simple words"
  function simpleCard(s, x, y, w, h, bullets) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: C.background2 }, line: { type: "none" },
      rectRadius: 0.12, objectName: "Simple words card" });
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.3, w: 0.5, h: 0.5, fill: { color: C.accent4 }, line: { type: "none" } });
    const img = icon("FaLightbulb");
    if (img) s.addImage({ data: img, x: x + 0.41, y: y + 0.41, w: 0.28, h: 0.28, altText: "Light bulb icon" });
    s.addText("In simple words", { x: x + 0.95, y: y + 0.3, w: w - 1.2, h: 0.5, fontSize: 18, bold: true, color: C.text2,
      valign: "middle", margin: 0, isTextBox: true });
    s.addText(bullets.map((b, i) => ({ text: b, options: { bullet: { indent: 15 }, breakLine: i < bullets.length - 1, paraSpaceAfter: 14 } })),
      { x: x + 0.3, y: y + 1.05, w: w - 0.55, h: h - 1.25, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  }
  function tick(s, x, y, ok, size = 0.5) {
    s.addShape(pres.shapes.OVAL, { x, y, w: size, h: size, fill: { color: ok ? C.accent5 : C.accent6 }, line: { type: "none" } });
    const im = icon(ok ? "FaCheck" : "FaTimes");
    if (im) s.addImage({ data: im, x: x + size * 0.25, y: y + size * 0.25, w: size * 0.5, h: size * 0.5, altText: ok ? "Yes" : "No" });
  }

  const ex = d.example;
  const w90 = d.windowsTable.filter((r) => Math.abs(r.k - d.strike) < 1e-9);
  const tn = d.tenor, last = tn.TenorM.length - 1;
  const m9 = d.margin[String(d.strike)];
  const back = ex.PutPayoff + ex.HedgeTrading + ex.Dividends + ex.Costs;
  const wins = w90.filter((r) => r.pnl > 0).length;

  // ===================================================== 1. title
  newSection("Question");
  {
    const s = add("TITLE");
    s.addText("Does delta hedging a Bull ELN make money?", { placeholder: "title" });
    s.addText(`A simple summary of my backtest on INTC (data up to ${d.today})`, { placeholder: "body" });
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
    s.addNotes("Seven slides: the question, how the note works, one example, the results, and the answer.");
  }

  // ===================================================== 2. the question
  {
    const s = content("The question", "Maybank sold a Bull ELN 2, 3, … 12 months ago and hedged it every day. Today, is there enough money to:");
    const items = [
      ["1", "Pay the client", "what we owe at the end: 100% in cash, or shares"],
      ["2", "Cover the discount", "the client paid less than 100% at the start"],
      ["3", "Keep a profit", "something left over for Maybank"],
    ];
    const cw = 3.85, gap = (12.1 - 3 * cw) / 2;
    items.forEach(([n, h, t], i) => {
      const x = 0.6 + i * (cw + gap);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.0, w: cw, h: 3.0, rectRadius: 0.12, fill: { color: C.background2 },
        line: { type: "none" }, objectName: "Question " + n });
      s.addText(n, { x: x + 0.35, y: 2.2, w: 1.0, h: 1.1, fontSize: 60, bold: true, color: C.accent4, fontFace: THEME.headFontFace,
        margin: 0, isTextBox: true });
      s.addText(h, { x: x + 0.35, y: 3.35, w: cw - 0.6, h: 0.6, fontSize: 22, bold: true, color: C.text2, margin: 0, isTextBox: true });
      s.addText(t, { x: x + 0.35, y: 3.95, w: cw - 0.6, h: 0.9, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.35, w: 12.1, h: 1.2, rectRadius: 0.12, fill: { color: C.text2 },
      line: { type: "none" }, objectName: "Tenor note" });
    s.addText([
      { text: "Real product: ", options: { bold: true, color: C.accent4 } },
      { text: "the note lasts 1–2 months.   ", options: { color: C.background1 } },
      { text: "Stress test: ", options: { bold: true, color: C.accent4 } },
      { text: "what if it lasted 3–12 months?", options: { color: C.background1 } },
    ], { x: 0.9, y: 5.35, w: 11.5, h: 1.2, fontSize: 18, valign: "middle", margin: 0, isTextBox: true });
    s.addNotes("Every note ends today. We test one note for each length: sold 2 months ago, 3 months ago, up to 12 months ago.");
  }

  // ===================================================== 3. how the note works
  newSection("How it works");
  {
    const s = content("How the note works", `Example: 1,000,000 THB note, strike ${sk(d.strike)}, sold ${Math.round(ex.TenorM)} months ago`);
    const steps = [
      ["Start", `Client pays ${n0(ex.IssuePrice)} THB`, `only ${ex.IssuePct.toFixed(1)}% – a discount`],
      ["Every day", "Maybank buys or sells shares", "to stay safe when the price moves (= delta hedging)"],
      ["End", "Maybank pays back 1,000,000 THB", `or gives shares, if the price fell below ${sk(d.strike)}`],
    ];
    const cw = 3.7, gap = (12.1 - 3 * cw) / 2;
    steps.forEach(([h, big, small], i) => {
      const x = 0.6 + i * (cw + gap);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.0, w: cw, h: 2.9, rectRadius: 0.12, fill: { color: C.background2 },
        line: { type: "none" }, objectName: "Step " + h });
      s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 2.25, w: 0.55, h: 0.55, fill: { color: C.text2 }, line: { type: "none" } });
      s.addText(String(i + 1), { x: x + 0.3, y: 2.25, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1,
        align: "center", valign: "middle", margin: 0, isTextBox: true });
      s.addText(h, { x: x + 1.0, y: 2.25, w: cw - 1.2, h: 0.55, fontSize: 20, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
      s.addText(big, { x: x + 0.3, y: 3.05, w: cw - 0.55, h: 0.8, fontSize: 20, bold: true, color: C.text1, valign: "top", margin: 0, isTextBox: true });
      s.addText(small, { x: x + 0.3, y: 3.9, w: cw - 0.55, h: 0.85, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
      if (i < 2) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + cw + 0.13, y: 3.3, w: 0.2, h: 0.36, rotate: 90,
        fill: { color: C.accent4 }, line: { type: "none" } });
    });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 5.25, w: 12.1, h: 1.35, rectRadius: 0.12, fill: { color: C.text2 },
      line: { type: "none" }, objectName: "Why discount" });
    s.addText([
      { text: "Why the discount? ", options: { bold: true, color: C.accent4 } },
      { text: "The client accepts the risk of getting shares if the price falls. Maybank pays for that risk with the discount, " +
        "then hedges every day so it does not lose when the price moves.", options: { color: C.background1 } },
    ], { x: 0.9, y: 5.25, w: 11.5, h: 1.35, fontSize: 17, valign: "middle", margin: 0, isTextBox: true });
    s.addNotes("In finance words: the note is a discount bond plus a put option that the client sells to Maybank. " +
      "The discount is the price of that put. Delta hedging means holding the right number of shares every day so that price moves do not hurt Maybank.");
  }

  // ===================================================== 4. one example
  newSection("Results");
  {
    const s = content(ex.HedgedPnL > 0 ? "One example: we covered everything" : "One example: we did not cover everything",
      `The ${Math.round(ex.TenorM)}-month note that ends today (THB)`);
    chart(s, "simple_example", 0.6, 1.8, 7.9, 4.95, "Bar chart: discount given, earned back by hedging, profit");
    const checks = [
      ["Pay the client", "what we owe is always covered", true],
      ["Cover the discount", `gave ${n0(Math.abs(ex.PremiumGiven))}, earned back ${n0(back)}`, back + ex.PremiumGiven >= 0],
      ["Keep a profit", `${sgn(ex.HedgedPnL)} THB left over`, ex.HedgedPnL > 0],
    ];
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.9, y: 1.8, w: 3.85, h: 4.95, rectRadius: 0.12, fill: { color: C.background2 },
      line: { type: "none" }, objectName: "Checks card" });
    checks.forEach(([h, t, ok], i) => {
      const y = 2.1 + i * 1.15;
      tick(s, 9.15, y + 0.05, ok);
      s.addText(h, { x: 9.8, y, w: 2.8, h: 0.45, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: 9.8, y: y + 0.45, w: 2.8, h: 0.5, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    });
    s.addText([
      { text: "Why? ", options: { bold: true } },
      { text: (ex.VolRealised > ex.VolPriced ? "The stock moved MORE than we expected." : "The stock moved LESS than we expected.") +
        (Math.abs(d.bigExample.pct) >= 10
          ? ` Biggest day: ${d.bigExample.pct > 0 ? "+" : "−"}${Math.abs(d.bigExample.pct).toFixed(1)}% on ${d.bigExample.date}.`
          : (ex.VolRealised > ex.VolPriced ? " More movement = more profit." : " Less movement = less profit.")) },
    ], { x: 9.15, y: 5.55, w: 3.4, h: 1.05, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    s.addNotes(`Expected movement (priced vol) was ${(100 * ex.VolPriced).toFixed(1)}% per year; the real movement was ${(100 * ex.VolRealised).toFixed(1)}%. ` +
      "Each time the price goes down Maybank buys shares, and each time it goes up Maybank sells. Big moves make this buy-low, sell-high profit larger.");
  }

  // ===================================================== 5. today, every window
  {
    const s = content(`Today: we made money on ${wins} of ${w90.length} notes`, `Each bar = one note sold X months ago that ends today (strike ${sk(d.strike)}, with hedge)`);
    chart(s, "simple_today", 0.6, 1.8, 7.9, 4.95, "Bar chart: result of each note today, green made money, red lost");
    const lo = Math.min(...w90.map((r) => r.pnl)), hi = Math.max(...w90.map((r) => r.pnl));
    simpleCard(s, 8.9, 1.8, 3.85, 4.95, [
      "Green = made money. Red = lost money.",
      `Results go from ${(lo < 0 ? "−" : "+") + Math.abs(lo).toFixed(1)}% to ${(hi < 0 ? "−" : "+") + Math.abs(hi).toFixed(1)}% of the note.`,
      Math.abs(d.bigYear.pct) >= 10
        ? `Most notes include ${d.bigYear.date}, when the stock moved ${d.bigYear.pct > 0 ? "+" : "−"}${Math.abs(d.bigYear.pct).toFixed(1)}% in one day. Maybank owns the put, so a big move helps it.`
        : "Win when the stock moved more than expected. Lose when it was calm.",
    ]);
    s.addNotes("The 2-month note is the real product. The longer ones are the stress test. With no margin, a fair hedge wins about half the time.");
  }

  // ===================================================== 6. hedge is safer
  {
    const cutShort = tn.SDNoHedgePct[0] / tn.SDHedgedPct[0], cutLong = tn.SDNoHedgePct[last] / tn.SDHedgedPct[last];
    const title6 = cutShort >= 1.5 && cutLong >= 1.5 ? "The hedge makes the result much safer"
      : cutShort >= 1.5 ? "The hedge helps short notes, not long ones" : "The hedge did not make the result safer";
    const s = content(title6, "How much the result can go up or down (% of the note), all past notes");
    chart(s, "simple_swing", 0.6, 1.8, 7.9, 4.95, "Bar chart: swing of the result with and without hedge, for 2-month and 12-month notes");
    simpleCard(s, 8.9, 1.8, 3.85, 4.95, [
      `${tn.TenorM[0]}-month notes: the swing goes from ±${tn.SDNoHedgePct[0].toFixed(1)}% to ±${tn.SDHedgedPct[0].toFixed(1)}% with the hedge.`,
      cutShort >= 1.5 ? "So for the real product, delta hedging works." : "So even for the real product, the hedge did not help much.",
      cutLong >= 1.5
        ? `It also works for ${tn.TenorM[last]}-month notes, but the swing is bigger (±${tn.SDHedgedPct[last].toFixed(1)}%): more time for surprises.`
        : `${tn.TenorM[last]}-month notes: not safer (±${tn.SDHedgedPct[last].toFixed(1)}% vs ±${tn.SDNoHedgePct[last].toFixed(1)}%). The stock rose so much that, without a hedge, long notes just lost the discount every time.`,
    ]);
    s.addNotes("The swing is the standard deviation of the result over every start date in the data. " +
      "Long notes have little history behind them (about 1 independent year), so their numbers are less reliable.");
  }

  // ===================================================== 7. the answer
  newSection("Answer");
  {
    const s = add("DARK");
    s.addText("The answer", { placeholder: "title" });
    const pts = [
      [true, "Pay the client", "Yes, always. The bond part grows back to what we owe."],
      [null, "Cover the discount", `Only when the stock moves more than expected. Even hedged, the result can swing about ±${tn.SDHedgedPct[0].toFixed(1)}% (${tn.TenorM[0]}-month notes).`],
      [null, "Keep a profit", `${m9.m90[0] < 3 ? "A small" : "A"} margin is needed: ${m9.m90[0].toFixed(1)}% (${m9.tenor[0]} months) to ${m9.m90[m9.m90.length - 1].toFixed(1)}% (${m9.tenor[m9.tenor.length - 1]} months).`],
    ];
    pts.forEach(([ok, h, t], i) => {
      const y = 1.5 + i * 1.6;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 12.1, h: 1.4, rectRadius: 0.12, fill: { color: HX.dark2 },
        line: { type: "none" }, objectName: "Answer " + (i + 1) });
      s.addText(String(i + 1), { x: 0.9, y, w: 0.8, h: 1.4, fontSize: 44, bold: true, color: C.accent4, fontFace: THEME.headFontFace,
        valign: "middle", margin: 0, isTextBox: true });
      s.addText(h, { x: 1.8, y, w: 3.6, h: 1.4, fontSize: 22, bold: true, color: C.background1, valign: "middle", margin: 0, isTextBox: true });
      s.addText(t, { x: 5.5, y, w: 6.9, h: 1.4, fontSize: 17, color: C.background2, valign: "middle", margin: 0, isTextBox: true });
    });
    s.addText("Limits: hedging once a day (big one-day jumps cannot be hedged), past price movement (not market option prices), " +
      "no trading costs" + (String(d.source).includes("USD") ? ", prices in USD with a THB notional (no FX)." : "."),
      { x: 0.6, y: 6.25, w: 12.1, h: 0.65, fontSize: 14, color: C.background2, valign: "middle", margin: 0, isTextBox: true });
    s.addNotes("The margin numbers are the margin that made 90% of past notes profitable (strike 90%). " +
      "With the real INTC data these numbers will change: rebuild the deck after run_all.py.");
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
