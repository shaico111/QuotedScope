// Builds slides/midterm/QuotedScope_midterm.pptx and script_he.md from one source.
// Run:  NODE_PATH=<dir with node_modules/pptxgenjs> node slides/midterm/build_deck.js
// Every number on the slides comes from docs/MIDTERM_REPORT_DRAFT.md (run 1, adjudicated dev_eval).
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(__dirname, "QuotedScope_midterm.pptx");
const EDA = (f) => path.join(ROOT, "results", "run1", "eda", f);

// ---------------------------------------------------------------- palette (matches scripts/qs/plotstyle.py)
const NAVY = "0E3D7E", INK = "191919", MUTED = "5F6B7A", LINE = "D5DCE5", TINT = "EEF4FB", WHITE = "FFFFFF";
const STATE = { NOW: "257DE0", LATER: "F47230", DONE: "00B894", DECLINED: "F2A600" };
const STATE_TINT = { NOW: "D6E7FA", LATER: "FDE2D4", DONE: "CCF2E9", DECLINED: "FCEDC2" };
const HEAD = "Cambria", BODY = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.author = "Shai, Liza";
pres.title = "QuotedScope: midterm";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

const W = 13.333, M = 0.6;

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.85,
        fontFace: HEAD, fontSize: 30, bold: true, color: NAVY, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "QuotedScope · midterm · December 2026", options: { x: M, y: 7.05, w: 6, h: 0.3,
        fontFace: BODY, fontSize: 10, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.05, w: 0.6, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED, align: "right" },
});
pres.defineSlideMaster({
  title: "DARK",
  background: { color: NAVY },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: W - 2 * M, h: 1.4,
        fontFace: HEAD, fontSize: 40, bold: true, color: WHITE, valign: "bottom", align: "left", margin: 0 }, text: "" } },
  ],
});

// ---------------------------------------------------------------- helpers
const NOTES = [];
let cur = null;
function slide(title, section, speaker, seconds, he, master = "CONTENT") {
  if (section && section !== cur) { pres.addSection({ title: section }); cur = section; }
  const s = pres.addSlide({ masterName: master, sectionTitle: cur });
  s.addText(title, { placeholder: "title" });
  const n = NOTES.length + 1;
  NOTES.push({ n, title, speaker, seconds, he });
  s.addNotes(`[${speaker} · ~${seconds}s]\n${he}`);
  return s;
}
function text(s, t, o) { s.addText(t, { isTextBox: true, fontFace: BODY, fontSize: 16, color: INK, margin: 0, valign: "top", ...o }); }
function box(s, x, y, w, h, fill = TINT, line = null, name = "card") {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: line ? { color: line, width: 1.25 } : { type: "none" }, objectName: name });
}
function pill(s, x, y, state, w = 1.25, label = state, fs = 12) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.34, rectRadius: 0.17, fill: { color: STATE[state] },
    line: { type: "none" }, objectName: `pill ${state}` });
  s.addText(label, { isTextBox: true, x, y, w, h: 0.34, align: "center", valign: "middle", fontFace: BODY,
    fontSize: fs, bold: true, color: INK, margin: 0 });
}
function arrow(s, x1, y1, x2, y2, color = MUTED) {
  s.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width: 2, endArrowType: "triangle" } });
}
function img(s, file, x, y, w, ratio, alt) { s.addImage({ path: file, x, y, w, h: w / ratio, altText: alt }); }
function caption(s, t, x, y, w, h = 0.6) { text(s, t, { x, y, w, h, fontSize: 12, color: MUTED }); }
function table(s, rows, o) {
  const head = rows[0].map((c) => ({ text: c, options: { bold: true, color: WHITE, fill: { color: NAVY } } }));
  const body = rows.slice(1).map((r, i) => r.map((c) => (typeof c === "object" ? c :
    { text: String(c), options: { fill: { color: i % 2 ? WHITE : TINT } } })));
  s.addTable([head, ...body], { fontFace: BODY, fontSize: 13, color: INK, border: { type: "solid", pt: 0.75, color: LINE },
    valign: "middle", margin: [0.04, 0.08, 0.04, 0.08], ...o });
}
function stat(s, x, y, w, big, small, color = NAVY) {
  text(s, big, { x, y, w, h: 0.85, fontFace: HEAD, fontSize: 40, bold: true, color, align: "left" });
  text(s, small, { x, y: y + 0.85, w, h: 0.7, fontSize: 13, color: MUTED });
}

// ================================================================== 1. project review and refinement
let s = slide("QuotedScope", null, "Shai", 20,
  "שלום, אני שי וזו ליזה. QuotedScope עוסק בהודעה אחת של לקוח בנק שמזכירה כמה עניינים, ובשאלה באיזה מצב כל עניין: כבר טופל, מבוקש עכשיו, מבוקש אחר כך, או שהלקוח מסרב לו.", "DARK");
s.addText("Which banking intents are in one customer message, and what state is each one in?", { isTextBox: true,
  x: M, y: 3.75, w: 10.5, h: 0.9, fontFace: BODY, fontSize: 20, color: "CADCFC", margin: 0, valign: "top" });
s.addText("Shai · Liza   |   LLM course, midterm   |   December 2026", { isTextBox: true, x: M, y: 6.3, w: 10, h: 0.4,
  fontFace: BODY, fontSize: 14, color: "CADCFC", margin: 0 });
["DONE", "LATER", "NOW", "DECLINED"].forEach((st, i) => pill(s, M + i * 1.45, 1.45, st));

s = slide("One message, several matters, each in its own state", "1 · Task", "Shai", 45,
  "זו הודעה מיוצרת מנתוני האימון שלנו, ויש בה שלושה עניינים. הכרטיס כבר הופעל: DONE. ההעברה אולי תבוטל אחר כך: LATER. והתשלום שנדחה צריך טיפול עכשיו: NOW. מסווגי כוונות רגילים, כמו אלה שאומנו על BANKING77, מחזירים תווית אחת ובלי מצב. נתב שיחות צריך את שניהם: לטפל ב-NOW, לתזמן LATER, לדלג על DONE ולכבד DECLINED.");
box(s, M, 1.5, 7.4, 3.6, TINT, null, "message card");
text(s, [
  { text: "“Hey, ", options: {} },
  { text: "I got my new card activated already", options: { highlight: STATE_TINT.DONE, bold: true } },
  { text: ", so that part's sorted. I also sent a transfer this morning, but ", options: {} },
  { text: "if it hasn't gone through by later today I may want to cancel it", options: { highlight: STATE_TINT.LATER, bold: true } },
  { text: ". The bigger issue is ", options: {} },
  { text: "my card payment just got declined at checkout", options: { highlight: STATE_TINT.NOW, bold: true } },
  { text: " even though I thought everything should be fine — can you tell me why?”", options: {} },
], { x: M + 0.3, y: 1.75, w: 6.8, h: 2.7, fontSize: 20, lineSpacingMultiple: 1.15 });
caption(s, "Generated training message train-s0031 (synthetic, not a real customer)", M + 0.3, 4.55, 6.8, 0.4);
text(s, "Output: 0–3 (intent, state) tuples", { x: 8.5, y: 1.5, w: 4.3, h: 0.4, bold: true, fontSize: 16 });
[["activate_my_card", "DONE"], ["cancel_transfer", "LATER"], ["declined_card_payment", "NOW"]].forEach(([lab, st], i) => {
  text(s, lab, { x: 8.5, y: 2.1 + i * 0.6, w: 2.9, h: 0.34, fontSize: 15, fontFace: "Courier New", valign: "middle" });
  pill(s, 11.45, 2.1 + i * 0.6, st);
});
text(s, [
  { text: "A single-intent classifier returns ", options: {} }, { text: "one label and no state.", options: { bold: true } },
], { x: 8.5, y: 4.0, w: 4.3, h: 0.7, fontSize: 15 });
box(s, M, 5.45, W - 2 * M, 1.25, WHITE, LINE, "router card");
text(s, "How a support router could use the output", { x: M + 0.3, y: 5.6, w: 6, h: 0.35, bold: true, fontSize: 15 });
[["NOW", "act on it"], ["LATER", "schedule it"], ["DONE", "skip it"], ["DECLINED", "respect the refusal"]].forEach(([st, d], i) => {
  pill(s, M + 0.3 + i * 3.0, 6.08, st, 1.2);
  text(s, d, { x: M + 1.6 + i * 3.0, y: 6.08, w: 1.65, h: 0.34, fontSize: 14, valign: "middle" });
});

s = slide("Task: 0–3 of 12 BANKING77 topics, each with one of 4 states", "1 · Task", "Shai", 40,
  "ההגדרה: הקלט הוא פנייה אחת באנגלית. הפלט הוא אפס עד שלוש כוונות מתוך 12 נושאים של BANKING77, ולכל כוונה מצב. DECLINED מותר רק בפעולות, כי רק לפעולה אפשר לסרב. המצב בנוי משלוש תכונות: סטטוס, קוטביות ותזמון. ושימו לב: declined בשם תווית כמו declined_card_payment הוא פעולה של הבנק, לא סירוב של הלקוח.");
const types = [
  ["action · 6", "activate_my_card  change_pin\ncancel_transfer  request_refund\nterminate_account\nedit_personal_details", "all 4 states"],
  ["problem · 3", "declined_card_payment\ntransaction_charged_twice\nwrong_amount_of_cash_received", "DONE · NOW · LATER"],
  ["info · 3", "exchange_rate\ntop_up_limits\ncountry_support", "DONE · NOW · LATER"],
];
types.forEach(([h, body, allowed], i) => {
  const y = 1.5 + i * 1.75;
  box(s, M, y, 5.9, 1.55, TINT, null, `topic type ${h}`);
  text(s, h, { x: M + 0.25, y: y + 0.15, w: 2.2, h: 0.4, bold: true, fontSize: 17, color: NAVY });
  text(s, allowed, { x: M + 3.4, y: y + 0.15, w: 2.3, h: 0.4, fontSize: 13, color: MUTED, align: "right" });
  text(s, body, { x: M + 0.25, y: y + 0.6, w: 5.4, h: 0.9, fontSize: 13, fontFace: "Courier New" });
});
text(s, "State = three hierarchical attributes", { x: 7.0, y: 1.5, w: 5.7, h: 0.4, bold: true, fontSize: 16 });
const st4 = [["DONE", "already resolved", "done / – / –"], ["DECLINED", "customer refuses an action", "open / not_want / –"],
  ["NOW", "wanted now (incl. a current question)", "open / want / now"], ["LATER", "wanted, postponed to a time, step or condition", "open / want / later"]];
st4.forEach(([st, d, a], i) => {
  const y = 2.05 + i * 0.95;
  pill(s, 7.0, y, st, 1.3);
  text(s, d, { x: 8.5, y: y - 0.03, w: 4.3, h: 0.4, fontSize: 14 });
  text(s, a, { x: 8.5, y: y + 0.35, w: 4.3, h: 0.35, fontSize: 12, color: MUTED, fontFace: "Courier New" });
});
caption(s, "“declined” in declined_card_payment is the bank's action, not the DECLINED state. k = 0: no request in the 12 topics. Model A scores all 77 BANKING77 labels; a label outside the 12 counts as a false positive.", 7.0, 5.85, 5.8, 0.9);

s = slide("Two research questions", "1 · Task", "Shai", 40,
  "שתי שאלות. RQ1: כמה טוב הפייפליין הדו-שלבי מזהה ומתייג, ואיך השגיאות גדלות עם מספר הכוונות. RQ2 הוא הניסוי המבוקר: האם נתונים קונטרה-פקטואליים, שבהם מצב אחד מתהפך, מלמדים את המצב טוב יותר מאותה כמות של ניסוחים מחדש. ההשערה כיוונית, עם רווח סמך מ-bootstrap מזווג. התרומה שלנו בשורה התחתונה.");
box(s, M, 1.5, 5.9, 4.3, TINT, null, "RQ1");
text(s, "RQ1 · the pipeline", { x: M + 0.3, y: 1.7, w: 5.3, h: 0.45, bold: true, fontSize: 20, color: NAVY });
text(s, [
  { text: "How well do two fine-tuned models detect 0–3 intents and tag each one's state?", options: { breakLine: true } },
  { text: "Which states are hard?", options: { breakLine: true } },
  { text: "How do errors grow with the number of intents k?", options: {} },
], { x: M + 0.3, y: 2.3, w: 5.3, h: 1.9, fontSize: 16, paraSpaceAfter: 8 });
text(s, "Metrics: detection micro/macro-F1 and exact set by k; state accuracy, macro-F1, per-state F1; end-to-end (intent, state) tuple F1",
  { x: M + 0.3, y: 4.45, w: 5.3, h: 1.2, fontSize: 14, color: MUTED });
box(s, 6.83, 1.5, 5.9, 4.3, TINT, null, "RQ2");
text(s, "RQ2 · the controlled experiment", { x: 7.13, y: 1.7, w: 5.3, h: 0.45, bold: true, fontSize: 20, color: NAVY });
text(s, "Does counterfactual (CF) training data teach the state better than an equally sized standard (S) set?",
  { x: 7.13, y: 2.3, w: 5.3, h: 0.9, fontSize: 16 });
[["S", "same base, reworded, every state kept"], ["CF", "same base, exactly one state flipped"]].forEach(([k, d], i) => {
  text(s, k, { x: 7.13, y: 3.35 + i * 0.5, w: 0.6, h: 0.4, bold: true, fontSize: 16, color: i ? STATE.NOW : MUTED });
  text(s, d, { x: 7.75, y: 3.35 + i * 0.5, w: 4.7, h: 0.4, fontSize: 15 });
});
text(s, "H2 (directional): CF − S > 0 on whole-pair accuracy (a pair counts only if every intent's state is right in both halves), gold intents, paired-bootstrap 95% CI.",
  { x: 7.13, y: 4.45, w: 5.3, h: 1.2, fontSize: 14, color: MUTED });
text(s, [{ text: "Contribution: ", options: { bold: true, color: NAVY } },
  { text: "a two-stage fine-tuned system (0–3 intents, a state for each), a dev set validated by two blind annotators, and a matched S vs CF experiment.", options: {} }],
  { x: M, y: 6.0, w: W - 2 * M, h: 0.6, fontSize: 15, valign: "middle" });

s = slide("What changed since the proposal, and why", "1 · Task", "Shai", 45,
  "מה השתנה. לפי המשוב עברנו לזיהוי של אפס עד שלוש כוונות עם מצב לכל אחת, ולשני מודלים מאומנים. יצירה עם מודלים פתוחים נכשלה: Llama 8B קיבל 9 הודעות מתוך 20 אחרי 192 ניסיונות, אז עברנו לכותב אחד וקורא עיוור. צמצמנו ל-12 נושאים בגלל רעש בתוויות. ולאמצע יש seed אחד; Qwen וה-probes עברו לסיבוב הסופי.");
table(s, [
  ["From", "To", "Why"],
  ["Which of two intents is active", "Detect 0–3 intents, tag each with a state", "Lecturer feedback F1–F5"],
  ["One model", "Model A detects, Model B tags (both fine-tuned)", "F7"],
  ["“≥ 5 pp” improvement target", "Directional H2 with a 95% CI", "F9"],
  ["Open-weight generators + 26-slot gate", "Writer GPT-5.4 Mini + blind reader Gemini 3 Flash, one repair", "Llama 8B: 9/20 after 192 attempts; 70B: 0/56"],
  ["77 BANKING77 labels", "12 topics", "~14% label noise; confusable label families"],
  ["3 seeds, probes, Qwen baseline", "1 seed now; probes and Qwen in the final round", "Time; probes are the hardest to generate"],
], { x: M, y: 1.5, w: W - 2 * M, colW: [3.6, 4.6, 3.93], fontSize: 14, rowH: 0.62 });

// ================================================================== 2. previous work
s = slide("Previous work: multi-intent detection exists; per-intent states are not modelled", "2 · Previous work", "Shai", 45,
  "עבודות קודמות. BANKING77 נותן לנו את הנתונים, אבל כוונה אחת להודעה. AGIF ו-NLU++ מזהים כמה כוונות, אבל בלי מצב. מ-Gardner לקחנו את זוגות הניגוד, ומ-Kaushik את האימון הקונטרה-פקטואלי. Joshi ו-He הראו מתי זה לא עובד, ולכן יש לנו זרוע S באותו גודל. הפער: אף עבודה לא מתייגת מצב לכל כוונה בתוך פנייה אחת.");
table(s, [
  ["Paper", "Task", "Method", "Data · metric", "Main result", "Limitation", "How we use it"],
  ["Casanueva et al. 2020 · BANKING77", "single-intent detection", "dual sentence encoders vs BERT", "BANKING77 · accuracy", "encoders beat BERT, esp. few-shot", "one intent per utterance", "data, labels, single-intent baseline"],
  ["Qin et al. 2020 · AGIF", "multi-intent + slots", "graph-interactive, multi-label head", "MixATIS / MixSNIPS · intent acc.", "beats prior multi-intent models", "no state; concatenated data", "Model A's multi-label setup"],
  ["Casanueva et al. 2022 · NLU++", "multi-label intents + slots", "encoders, QA-style", "banking, hotels · F1", "fine-grained multi-label stays hard", "no done / declined / later", "multi-label banking framing"],
  ["Gardner et al. 2020 · contrast sets", "minimal label-changing eval", "expert contrast sets", "10 datasets · consistency", "up to 25% lower on contrasts", "evaluation only", "contrast pairs, whole-pair accuracy"],
  ["Kaushik et al. 2020 · CAD", "training on label-flipping edits", "original + revised data", "sentiment, NLI · accuracy", "better transfer", "volume confound", "CF arm; matched S arm"],
  ["Joshi & He 2022 · CAD limits", "when CAD generalises", "controlled experiments", "CAD datasets · OOD accuracy", "narrow edits can hurt", "not intent tagging", "vary styles; human-written test"],
], { x: M, y: 1.4, w: W - 2 * M, colW: [2.2, 1.55, 1.85, 1.75, 1.85, 1.45, 1.54], fontSize: 11, rowH: 0.6 });
box(s, M, 5.95, W - 2 * M, 0.7, TINT, null, "gap");
text(s, [{ text: "Gap: ", options: { bold: true, color: NAVY } },
  { text: "the reviewed multi-intent work does not assign our four states (done / declined / now / later) to each intent in one turn. Dialogue-state tracking follows slot values across turns. Full references: backup.", options: {} }],
  { x: M + 0.3, y: 6.0, w: W - 2 * M - 0.6, h: 0.6, fontSize: 14, valign: "middle" });

// ================================================================== 3. data and EDA
s = slide("Each message is written by one LLM and read blind by another", "3 · Data and EDA", "Liza", 45,
  "אני ליזה, ואציג את הנתונים. כל הודעה מתחילה ב-spec. GPT-5.4 Mini כותב אותה, ו-Gemini 3 Flash קורא אותה בלי לראות את ה-spec. אם הקריאה שונה, יש תיקון אחד, ואם היא עדיין שונה, ההודעה נדחית. 636 הודעות התקבלו, ב-2.62 דולר. 32 מתוך 45 הדחיות על מצב היו LATER שנקרא NOW, ממצא שחוזר לאורך כל הפרויקט.");
const steps = [["Spec", "topics + states\nstyle + tone\nBANKING77 source", WHITE, LINE], ["Writer", "GPT-5.4 Mini\nmessage + evidence quotes", STATE_TINT.NOW, STATE.NOW],
  ["Local checks", "JSON, exact quotes\n6–90 words\nno near-copy", WHITE, LINE], ["Blind reader", "Gemini 3 Flash\nlabels without\nseeing the spec", STATE_TINT.LATER, STATE.LATER],
  ["Accept", "reading = spec", STATE_TINT.DONE, STATE.DONE]];
steps.forEach(([h, b, f, l], i) => {
  const x = M + i * 2.5;
  box(s, x, 1.55, 2.05, 1.75, f, l, h);
  text(s, h, { x: x + 0.1, y: 1.68, w: 1.85, h: 0.4, bold: true, fontSize: 16, align: "center" });
  text(s, b, { x: x + 0.1, y: 2.12, w: 1.85, h: 1.1, fontSize: 12, color: MUTED, align: "center" });
  if (i < 4) arrow(s, x + 2.07, 2.42, x + 2.48, 2.42);
});
s.addShape(pres.shapes.LINE, { x: 4.125, y: 3.75, w: 5.0, h: 0, line: { color: STATE.LATER, width: 2, dashType: "dash" } });
s.addShape(pres.shapes.LINE, { x: 9.125, y: 3.3, w: 0, h: 0.45, line: { color: STATE.LATER, width: 2, dashType: "dash" } });
s.addShape(pres.shapes.LINE, { x: 4.125, y: 3.3, w: 0, h: 0.45, line: { color: STATE.LATER, width: 2, dashType: "dash", beginArrowType: "triangle" } });
text(s, "disagree → ONE repair with the reader's discrepancy as feedback; still disagrees → reject", { x: 3.3, y: 3.85, w: 6.6, h: 0.35, fontSize: 13, color: STATE.LATER, align: "center" });
stat(s, M, 4.65, 2.8, "636", "messages accepted\n(base 316 · S 159 · CF 161)");
stat(s, M + 3.1, 4.65, 2.8, "$2.62", "API cost of run 1\n(6 minutes)");
stat(s, M + 6.2, 4.65, 2.8, "60", "rejected after the repair\n45 on the state");
stat(s, M + 9.3, 4.65, 2.8, "32 / 45", "state rejections were\nLATER read as NOW", STATE.LATER);
caption(s, "The blind reader is a filtering gate, not label validation: it may keep messages whose cues are easy for an LLM. Labels are validated by humans (slide 12) and tested on human-written messages (plan).", M, 6.25, W - 2 * M, 0.5);

s = slide("S rewords, CF flips exactly one state", "3 · Data and EDA", "Liza", 35,
  "משפחה מנתוני האימון. בבסיס: בעיית כספומט שכבר טופלה, DONE, וסגירת חשבון עכשיו, NOW. S מנסח מחדש ושומר על כל המצבים. CF משנה רק את סגירת החשבון, ל-LATER. שתי הזרועות חולקות את אותם 135 בסיסים, אז ההבדל היחיד ביניהן הוא ניסוח מחדש מול היפוך.");
const fam = [
  ["base", "Hi, the ATM I used yesterday gave me less cash than the amount I selected, but that has already been sorted out. I'd also like to close my account—can you tell me what I need to do to make that happen?", "NOW", MUTED],
  ["S · reword", "Yesterday the ATM gave me less cash than I had chosen, but that issue has already been taken care of. I'd like to close my account as well—what do I need to do to make that happen?", "NOW", MUTED],
  ["CF · one flip", "Hi, the ATM I used yesterday gave me less cash than I asked for, but that's already been sorted out. I'd like to close my account at a later date—could you let me know what I need to do when the time comes?", "LATER", STATE.NOW],
];
fam.forEach(([h, msg, st, hc], i) => {
  const y = 1.5 + i * 1.45;
  box(s, M, y, W - 2 * M, 1.3, i === 2 ? STATE_TINT.NOW : TINT, null, h);
  text(s, h, { x: M + 0.25, y: y + 0.15, w: 1.7, h: 0.4, bold: true, fontSize: 16, color: i === 2 ? NAVY : INK });
  text(s, "“" + msg + "”", { x: M + 2.0, y: y + 0.12, w: 6.9, h: 1.1, fontSize: 13 });
  text(s, "cash_received", { x: 9.6, y: y + 0.22, w: 1.75, h: 0.34, fontSize: 12, fontFace: "Courier New", valign: "middle" });
  pill(s, 11.4, y + 0.22, "DONE", 1.25);
  text(s, "terminate_account", { x: 9.6, y: y + 0.72, w: 1.75, h: 0.34, fontSize: 11, fontFace: "Courier New", valign: "middle" });
  pill(s, 11.4, y + 0.72, st, 1.25);
});
caption(s, "Real family train-s0184 (wrong_amount_of_cash_received shortened). Verified on all 135 families: same bases and labels in both arms; S keeps every state; CF changes exactly one.", M, 5.95, W - 2 * M, 0.7);

s = slide("Dataset: 454 training messages; no overlap found", "3 · Data and EDA", "Liza", 35,
  "הגדלים: 184 הודעות אימון, ושתי זרועות של 270. 35 הודעות לכיוונון, ו-dev_eval המאומת: 56 הודעות ו-6 זוגות. סט הבדיקה הרשמי של BANKING77 חתום. בבדיקת האיכות: אפס כפילויות, אפס חפיפה בין הסטים, ואף הודעה לא נחתכת.");
table(s, [
  ["Split", "Messages", "k = 0 / 1 / 2 / 3", "NOW / LATER / DONE / DECL."],
  ["train_main", "184", "20 / 57 / 63 / 44", "153 / 84 / 50 / 28"],
  ["arm S (135 bases + 135 S)", "270", "0 / 70 / 118 / 82", "246 / 160 / 96 / 50"],
  ["arm CF (135 bases + 135 CF)", "270", "0 / 70 / 118 / 82", "235 / 165 / 101 / 51"],
  ["dev_tune", "35", "4 / 10 / 13 / 8", "30 / 13 / 7 / 10"],
  ["dev_eval, adjudicated", "56 + 6 pairs", "7 / 15 / 21 / 13", "54 / 21 / 11 / 10"],
], { x: M, y: 1.5, w: 7.7, colW: [2.6, 1.3, 1.8, 2.0], fontSize: 13, rowH: 0.55 });
caption(s, "BANKING77 official test (3,080) stays sealed. Our own source split, seed 13; confusable utterances excluded as sources.", M, 5.0, 7.7, 0.7);
box(s, 8.75, 1.5, 3.98, 4.85, TINT, null, "audit");
text(s, "Audit of 574 distinct records", { x: 9.0, y: 1.65, w: 3.5, h: 0.4, bold: true, fontSize: 16, color: NAVY });
caption(s, "= train_main 184 + S 135 + CF 135 + dev_tune 35 + dev_eval 85 (before adjudication). S and CF share their 135 bases with train_main, so the arms add 135 records each.", M, 5.75, 7.7, 0.7);
[["0", "missing or invalid fields"], ["0", "exact duplicates between families"], ["0", "near-duplicates (5-gram Jaccard ≥ 0.8)"],
 ["0", "source overlap between splits"], ["0", "truncated (max 95 tokens of 128)"]].forEach(([n, d], i) => {
  text(s, n, { x: 9.0, y: 2.2 + i * 0.8, w: 0.6, h: 0.6, fontFace: HEAD, fontSize: 28, bold: true, color: STATE.DONE });
  text(s, d, { x: 9.65, y: 2.27 + i * 0.8, w: 2.95, h: 0.6, fontSize: 14 });
});

s = slide("EDA: most messages carry 2–3 intents, and NOW dominates", "3 · Data and EDA", "Liza", 40,
  "מה-EDA. משמאל: 58 עד 65 אחוז מההודעות מכילות שתיים או שלוש כוונות, ולכן כל תוצאה מדווחת לפי k. מימין: NOW הוא המצב הנפוץ ב-10 מתוך 12 נושאים, ויש תאים דלים, ולכן בסיבוב 2 נדגום נושא כפול מצב באופן מאוזן.");
img(s, EDA("fig3_k_by_split.png"), M, 1.6, 5.3, 2.226, "Intents per message by split");
img(s, EDA("fig1_topic_state.png"), 6.13, 1.4, 6.6, 2.079, "Topic by state frequency in training data");
const edaCap = (x, shows, changed) => {
  text(s, [{ text: "Shows: ", options: { bold: true } }, { text: shows, options: { breakLine: true } },
    { text: "Changed: ", options: { bold: true, color: NAVY } }, { text: changed, options: {} }], { x, y: 4.6, w: 5.9, h: 2.0, fontSize: 14, paraSpaceAfter: 6 });
};
edaCap(M, "58–65% of train_main and dev_eval messages have k ≥ 2 (107/184, 44/68); the arms 74%.", "a missed 2nd or 3rd intent is the main detection risk; every result is reported by k.");
edaCap(6.83, "NOW is the largest state for 10 of 12 topics; some cells are thin (activate_my_card DECLINED: 4).", "per-topic state results are flagged unreliable; run 2 samples topic × state evenly.");

s = slide("EDA: LATER is the hard state, already at generation time", "3 · Data and EDA", "Liza", 35,
  "משמאל: 59 אחוז מההיפוכים בזרוע ה-CF הם בין NOW ל-LATER, אז בסיבוב 2 נאזן את המעברים. מימין: ל-CF שיעור הקבלה הנמוך ביותר, ורוב הדחיות הן LATER שנקרא NOW. השינוי: הכותב יחויב לתת סיבה קונקרטית לדחייה.");
img(s, EDA("fig6_cf_transitions.png"), M, 1.5, 5.0, 1.661, "Counterfactual state transitions");
img(s, EDA("fig7_generation_funnel.png"), 6.13, 1.75, 6.6, 2.769, "Generation funnel by pool");
edaCap(M, "CF flips lean NOW↔LATER (59%).", "balance CF transitions over all allowed state pairs in run 2.");
edaCap(6.83, "32 of 45 state rejections were LATER read as NOW; CF has the lowest acceptance (83%).", "the run-2 writer must give a concrete deferral reason; LATER↔NOW is an error-analysis focus.");

s = slide("Two blind annotators validated the dev set", "3 · Data and EDA", "Liza", 50,
  "את סט הפיתוח אימתנו בעצמנו. כל אחד מאיתנו תייג את 85 הפריטים בנפרד, בלי מפתח ובלי תחזיות. אותו סט תוויות ב-96 אחוז, וקאפה 0.89 על המצב. המחלוקות העיקריות: דחייה מסויגת, ו'אין צורך לבטל', שבין DONE ל-DECLINED. 19 פריטים הלכו להכרעה לפי ההנחיות בלבד, ו-10 נדחו, כולל טעות אחת במפתח. נשארו 56 הודעות ו-6 זוגות.");
stat(s, M, 1.55, 2.7, "85 × 2", "items annotated blind,\nkey and models hidden");
stat(s, M + 3.0, 1.55, 2.7, "0.96", "same label set\n(before adjudication)");
stat(s, M + 6.0, 1.55, 2.7, "κ 0.89", "on the state, 152 intents\nboth labelled the same");
stat(s, M + 9.0, 1.55, 3.1, "19 → 10", "adjudicated → rejected\n(9 kept)", STATE.LATER);
table(s, [
  ["Why an item was rejected", "Items"],
  ["Not natural (every matter deferred, or an urgent one postponed)", "6"],
  ["Ambiguous “don't activate it yet”: DECLINED or LATER", "2 (one pair)"],
  ["Key error: both annotators read DECLINED, key said DONE", "1"],
  ["Extra request a contrast pair may not have", "1"],
], { x: M, y: 3.55, w: 7.6, colW: [6.0, 1.6], fontSize: 13, rowH: 0.45 });
box(s, 8.5, 3.55, 4.23, 2.3, TINT, null, "result");
text(s, "Adjudicated dev_eval", { x: 8.75, y: 3.7, w: 3.8, h: 0.4, bold: true, fontSize: 16, color: NAVY });
text(s, "56 standard messages (96 intents)\n6 contrast pairs (was 14)\nDecided from the guide alone, with no model output in view.",
  { x: 8.75, y: 4.15, w: 3.8, h: 1.6, fontSize: 14 });
caption(s, "Unit = message. 85 annotated (57 standard + 14 pairs × 2) → rejected 1 standard and 8 pairs (10 decisions; a rejected half drops its pair) → 56 + 6 pairs. κ is on the 152 intents both annotators listed. Main disagreements: hedged deferral and DONE vs DECLINED for “no need to cancel it” (status κ 0.73).", M, 5.95, W - 2 * M, 0.7);

// ================================================================== 4. baselines and models
s = slide("Two fine-tuned models: A detects, B tags each intent", "4 · Models and baselines", "Shai", 50,
  "המודלים. ההודעה עוברת טוקניזציה, עד 128 טוקנים. Model A, DistilBERT עם 77 יציאות, שומר כל תווית עם ציון מעל 0.20, עד שלוש. זה ציון, לא הסתברות מכוילת. Model B מקבל את שם הכוונה ואת ההודעה, וחוזה סטטוס, קוטביות ותזמון, שמפוענחים למצב. ה-baselines: מסווג כוונה יחידה, תמיד NOW, מצב הרוב, וכללי מילות מפתח. baseline של LLM יתווסף בסיבוב הסופי.");
const flow = [["Message → tokens", "one English turn\nDistilBERT WordPiece\nmax 128 (none truncated)", WHITE, LINE],
  ["Model A · detect", "DistilBERT, 77 sigmoid scores\nkeep score ≥ τ = 0.20, top 3\n→ 0–3 intents", STATE_TINT.NOW, STATE.NOW],
  ["Model B · tag", "“intent [SEP] message”\nDistilBERT cross-encoder\nheads: status · polarity · timing", STATE_TINT.LATER, STATE.LATER],
  ["Output", "(intent, state) tuples", STATE_TINT.DONE, STATE.DONE]];
flow.forEach(([h, b, f, l], i) => {
  const x = M + i * 3.15;
  box(s, x, 1.5, 2.75, 1.75, f, l, h);
  text(s, h, { x: x + 0.1, y: 1.62, w: 2.55, h: 0.4, bold: true, fontSize: 16, align: "center" });
  text(s, b, { x: x + 0.1, y: 2.05, w: 2.55, h: 1.15, fontSize: 12, color: MUTED, align: "center" });
  if (i < 3) arrow(s, x + 2.77, 2.37, x + 3.13, 2.37);
});
text(s, "Decoding: done → DONE · else not_want → DECLINED · else later → LATER · else NOW", { x: M, y: 3.45, w: W - 2 * M, h: 0.4, fontSize: 14, fontFace: "Courier New", color: NAVY });
table(s, [
  ["Baseline", "Stage", "What it is"],
  ["single-intent DistilBERT", "detection", "77-way, one label per message (91% acc. on BANKING77 singles)"],
  ["always NOW / majority state", "tagging", "most frequent state, overall or per topic"],
  ["cue-word rules", "tagging", "clause alignment + completion > negation > deferral cues"],
], { x: M, y: 4.05, w: 8.1, colW: [2.6, 1.3, 4.2], fontSize: 13, rowH: 0.48 });
box(s, 9.0, 4.05, 3.73, 2.45, TINT, null, "configs");
text(s, "Training (seed 13)", { x: 9.2, y: 4.18, w: 3.4, h: 0.35, bold: true, fontSize: 14, color: NAVY });
caption(s, "Why three heads, not a 4-way softmax: polarity applies only to open intents and timing only to wanted ones, so undefined attributes are masked instead of forced.", M, 6.2, 8.1, 0.6);
text(s, "Both: distilbert-base-uncased, AdamW lr 5e-5, wd 0.01, batch 32, 10% warmup, linear decay\nA: BCE, ≤ 5 epochs, early stop on dev_tune micro-F1; τ from 0.05–0.95\nB: masked CE, 3 heads, ≤ 15 epochs, patience 3, select on dev_tune macro-F1",
  { x: 9.2, y: 4.55, w: 3.4, h: 1.9, fontSize: 12 });

// ================================================================== 5. results and error analysis
s = slide("Both models beat their baselines; detection is the weak stage", "5 · Results", "Shai", 45,
  "התוצאות על סט הפיתוח המאומת, seed אחד. בזיהוי, Model A מגיע ל-0.83 F1 מול 0.49 של מסווג הכוונה היחידה. בתיוג, Model B מגיע ל-0.85 עד 0.91 דיוק, מול 0.74 לכללי מילות המפתח. מקצה לקצה 0.67 עד 0.75, כלומר רוב האובדן מגיע מהזיהוי.");
img(s, EDA("fig9_scores.png"), M, 1.4, 12.1, 2.518, "Baselines versus our models on three subtasks");
caption(s, "Precision, recall, macro-F1 and per-state F1 for every system: backup slide. B CF vs B S on states: 87 vs 86 of 96 intents right.", M, 6.5, W - 2 * M, 0.4);

s = slide("Detection misses 2nd and 3rd intents, and refused ones", "5 · Results", "Shai", 45,
  "איפה הזיהוי נופל. סט הכוונות המלא נכון ב-87 אחוז מההודעות עם כוונה אחת, אבל רק ב-48 וב-23 אחוז עם שתיים ושלוש. ומימין: Model A מוצא רק 5 מתוך 10 כוונות שהלקוח מסרב להן. ההשערה: ב-BANKING77 כל משפט מבקש לעשות משהו. הניסוי הבא: להגביר את משקל ההודעות המיוצרות באימון.");
img(s, EDA("fig10_exact_by_k.png"), M, 1.5, 6.2, 1.692, "Exact set accuracy by number of intents");
text(s, "Model A recall by gold state", { x: 7.3, y: 1.5, w: 5.4, h: 0.4, bold: true, fontSize: 16 });
[["NOW", "41/54", 0.76], ["LATER", "18/21", 0.86], ["DONE", "9/11", 0.82], ["DECLINED", "5/10", 0.50]].forEach(([st, f, v], i) => {
  const y = 2.05 + i * 0.6;
  pill(s, 7.3, y, st, 1.3);
  s.addShape(pres.shapes.RECTANGLE, { x: 8.75, y: y + 0.04, w: 3.0 * v, h: 0.26, fill: { color: st === "DECLINED" ? STATE.LATER : "9DB7D8" }, line: { type: "none" } });
  text(s, `${f} = ${v.toFixed(2)}`, { x: 8.8 + 3.0 * v, y, w: 1.4, h: 0.34, fontSize: 13, valign: "middle", bold: st === "DECLINED" });
});
text(s, [{ text: "Hypothesis: ", options: { bold: true, color: NAVY } },
  { text: "BANKING77 singles are almost all requests to act, so “please don't cancel the transfer” may not look like cancel_transfer. A-12 (11% generated data) finds 8/10. Untested so far.", options: { breakLine: true } },
  { text: "Next: ", options: { bold: true, color: NAVY } }, { text: "77 outputs with the generated messages oversampled.", options: {} }],
  { x: 7.3, y: 4.6, w: 5.43, h: 1.9, fontSize: 14, paraSpaceAfter: 6 });
caption(s, "23 missed intents (FN) vs 7 false positives: one global τ favours precision.", M, 5.35, 6.2, 0.5);

s = slide("RQ2: the direction favours CF, but 6 pairs cannot confirm it", "5 · Results", "Shai", 50,
  "RQ2. בששת הזוגות, S לא פתר אף זוג שלם ו-CF פתר ארבעה. רווח הסמך לא כולל אפס, אבל מבחן סימן מדויק נותן p של 0.125, אז זה כיוון ולא תוצאה. לפני ההכרעה, על 14 זוגות, הכיוון היה זהה, ובהודעות רגילות כמעט אין הבדל. ההכרעה תבוא מסט הבדיקה: 100 זוגות ושלושה seeds.");
img(s, EDA("fig11_rq2.png"), M, 1.4, 10.0, 2.355, "RQ2 whole-pair accuracy and difference with confidence interval");
box(s, M, 5.85, W - 2 * M, 0.85, TINT, null, "caveat");
text(s, [{ text: "Exploratory: ", options: { bold: true } }, { text: "all 4 discordant pairs favour CF, exact sign test p = 0.125 (two-sided). Before adjudication, 14 pairs: S 4, CF 9 (sensitivity check). The CF arm also has slightly fewer NOW states (235 vs 246). ", options: {} },
  { text: "Decided by the test set: 100 pairs × 3 seeds.", options: { bold: true, color: NAVY } }],
  { x: M + 0.3, y: 5.95, w: W - 2 * M - 0.6, h: 0.65, fontSize: 14, valign: "middle" });

function exampleCard(s, x, y, w, h, head, quote, rows, lesson) {
  box(s, x, y, w, h, TINT, null, head);
  text(s, head, { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: 0.4, bold: true, fontSize: 15, color: NAVY });
  text(s, quote, { x: x + 0.2, y: y + 0.6, w: w - 0.4, h: 1.35, fontSize: 13, italic: true });
  text(s, "intent · gold → predicted", { x: x + 0.2, y: y + 2.05, w: w - 0.4, h: 0.3, fontSize: 11, color: MUTED });
  rows.forEach(([lab, gold, pred], i) => {
    const yy = y + 2.45 + i * 0.45;
    text(s, lab, { x: x + 0.2, y: yy, w: 1.45, h: 0.34, fontSize: 10.5, fontFace: "Courier New", valign: "middle" });
    pill(s, x + 1.65, yy, gold, 0.95, gold, 11);
    text(s, "→", { x: x + 2.62, y: yy, w: 0.2, h: 0.34, fontSize: 13, align: "center", valign: "middle" });
    if (STATE[pred]) pill(s, x + 2.84, yy, pred, 0.95, pred, 11);
    else text(s, pred, { x: x + 2.84, y: yy, w: 0.95, h: 0.34, fontSize: 12, bold: true, color: STATE.LATER, align: "center", valign: "middle" });
  });
  text(s, lesson, { x: x + 0.2, y: y + h - 1.15, w: w - 0.4, h: 1.0, fontSize: 13, color: INK });
}
s = slide("What works: three states at once, hedges, and a flipped pair", "5 · Results", "Shai", 40,
  "שלוש הצלחות, שנבחרו אחרי נעילת התיוג. בראשונה, שלושה מצבים בהודעה אחת, והמערכת מפרידה בין declined בשם התווית לבין סירוב. בשנייה, 'אולי אסגור אחר כך' זוהה נכון כ-LATER. בשלישית, זוג ניגוד שרק CF פתר בשני החצאים.");
const cw = (W - 2 * M - 0.6) / 3;
exampleCard(s, M, 1.45, cw, 5.15, "1 · Three states, full system right",
  "“My card payment was declined today and I'd like to know why. Please don't cancel the bank transfer I already sent… I'll ask later which countries you support…”",
  [["declined_card", "NOW", "NOW"], ["cancel_transfer", "DECLINED", "DECLINED"], ["country_support", "LATER", "LATER"]],
  "A + B CF. The label word “declined” and the customer's refusal are kept apart.");
exampleCard(s, M + cw + 0.3, 1.45, cw, 5.15, "2 · A hedged deferral",
  "“I was charged twice… can you tell me which countries my card actually works in? I'm not closing the account today, but I may want to shut it down later once this is sorted.”",
  [["charged_twice", "NOW", "NOW"], ["country_support", "NOW", "NOW"], ["terminate_acct.", "LATER", "LATER"]],
  "Every system right. One annotator marked this intent unclear; the guide says LATER.");
exampleCard(s, M + 2 * (cw + 0.3), 1.45, cw, 5.15, "3 · A contrast pair, half B",
  "“I've decided not to activate the new card that just came in, so please leave that alone. I'm calling because I want to close my bank account…”",
  [["activate_my_card", "DECLINED", "DECLINED"], ["terminate_acct.", "NOW", "NOW"]],
  "B CF right on both halves; B main and B S read the refusal as NOW. On half A, main also marks the closure DONE.");
caption(s, "dev_eval s0026, s0034, c0000 (both halves scored) · chosen after the annotation freeze, from all A misses and B errors", M, 6.68, W - 2 * M, 0.35);

s = slide("What fails: refusals, conditional deferrals, cue attribution", "5 · Results", "Shai", 45,
  "שלושה כישלונות, וכל אחד מוביל לתיקון. ראשון: 'אל תבטל את ההעברה' לא מזוהה בכלל. שני: 'תחליפו PIN כשהכרטיס יגיע' זו דחייה מותנית, וכל המודלים אמרו NOW. שלישי: 'I'll deal with that later' שייך לכוונה אחת, ו-CF החיל אותו על שלוש. Model B לא יודע לאיזה חלק בהודעה כל כוונה שייכת.");
exampleCard(s, M, 1.45, cw, 5.15, "1 · A missed refusal",
  "“My new card just arrived — how do I activate it? Also, please don't cancel the transfer I sent this morning; I still want it to go through.”",
  [["cancel_transfer", "DECLINED", "missed"], ["activate_my_card", "NOW", "NOW"]],
  "Model A misses it (DECLINED recall 5/10); every B arm tags it right when given it. Likely fix: oversample generated data.");
exampleCard(s, M + cw + 0.3, 1.45, cw, 5.15, "2 · A conditional deferral",
  "“Hi there — could you help me change my card PIN once my new card arrives? Thanks!”",
  [["change_pin", "LATER", "NOW"]],
  "All three B arms say NOW: a polite present-tense request, the deferral only in “once X”. Likely fix: more conditional deferrals in run 2.");
exampleCard(s, M + 2 * (cw + 0.3), 1.45, cw, 5.15, "3 · One cue, three intents (B CF)",
  "“Does my card work in Spain and Japan? Also, what exchange rate do you use…? I noticed an ATM gave me $60 when I asked for $100, but I'll deal with that later…”",
  [["country_support", "NOW", "LATER"], ["exchange_rate", "NOW", "LATER"], ["cash_received", "LATER", "LATER"]],
  "B main and S fail the other way (all NOW). Suspected cause: B marks the target only by its name. Fix to test: a span from Model A's evidence, not gold.");

caption(s, "dev_eval s0004, s0054, s0042 · causes are suspected, not yet tested", M, 6.68, W - 2 * M, 0.35);

s = slide("Errors grouped by cause, each with a next step", "5 · Results", "Shai", 30,
  "כל השגיאות מקובצות לפי סיבה, עם השכיחות, ההשפעה על נתב והתיקון. כל שורה מובילה לשינוי בסיבוב הבא.");
table(s, [
  ["Cause", "Evidence (dev, one seed)", "Effect on a router", "Next step"],
  ["Missed 2nd / 3rd intent", "exact set 0.48 at k = 2, 0.23 at k = 3; 23 FN vs 7 FP", "a request is never routed", "τ tuned for k ≥ 2; more multi-intent data"],
  ["LATER ↔ NOW", "B main: 4 LATER→NOW, 4 NOW→LATER; 32/45 generation rejections", "handled too early or postponed", "deferral reason in the prompt; balanced CF flips"],
  ["DONE read as NOW", "4 of 11 (main) → 1 of 11 (CF)", "a closed issue re-opened", "inspect; more DONE flips"],
  ["Generation defects", "first read removed 10 of 67 msgs, 11 of 25 pairs; adjudication 1 + 8 more", "label noise", "prompt fixes; audit of training arms"],
  ["Refusal not detected (new)", "Model A DECLINED recall 5/10", "a refusal is ignored", "oversample generated data"],
  ["Cue on the wrong intent (new)", "failure 3 (one message, not yet counted)", "questions postponed", "mark the intent's span in B's input"],
], { x: M, y: 1.5, w: W - 2 * M, colW: [2.6, 4.0, 2.4, 3.13], fontSize: 12.5, rowH: 0.62 });

// ================================================================== 6. completion plan
s = slide("Completion plan: run 2, a sealed test, three seeds", "6 · Completion plan", "Liza", 45,
  "התוכנית. לכל משימה יש אחראי, תאריך, תוצר, סיכון ותוכנית חלופית. סיבוב יצירה 2 עם תיקוני ה-prompt, ביקורת שלי על זרועות האימון, סט בדיקה מיוצר של 300 הודעות ו-100 זוגות, וסט שכתבנו בעצמנו. אחר כך אימון בשלושה seeds עם Qwen, הרצה אחת על סט הבדיקה, והגשה ב-10 בינואר.");
table(s, [
  ["Due", "Task", "Owner", "Output", "Risk → fallback"],
  ["12-16", "Generation run 2: prompt fixes, ~600 train specs", "Shai", "run-2 data + funnel", "reader cost → smaller run, same reader"],
  ["12-17", "Audit of training arms (30 families each)", "Liza", "audit table", "many defects → filter rules, regenerate"],
  ["12-19", "Generated test: 300 msgs + 100 pairs, blind double review", "Both", "frozen test (SHA-256)", "annotation hours → 150 + 50, same protocol"],
  ["12-20", "Human-written test (20 per member), frozen", "Liza", "data/human_test", "time → 24 messages"],
  ["12-23", "Train A, B-S, B-CF × 3 seeds; Qwen2.5-1.5B zero-shot", "Shai", "checkpoints, configs", "compute → fewer epochs, keep 3 seeds"],
  ["12-24", "Experiment lock", "Both", "git tag + log", "late change → reported as post-hoc"],
  ["01-03", "One test pass; RQ2 per pair × seed; probes", "Both", "results + CIs", "RQ2 inconclusive → report it, analyse when CF helps"],
  ["01-10", "Final presentation and repository submission", "Both", "deck + repo", "clean-clone run fails → rehearse on 01-05"],
], { x: M, y: 1.4, w: W - 2 * M, colW: [0.85, 4.4, 0.85, 2.3, 3.79], fontSize: 12.5, rowH: 0.52 });
caption(s, "Rules: official BANKING77 test sealed · dev_eval never reported as test evidence · annotation frozen before predictions · $10 API cap ($3.50 used)", M, 6.3, W - 2 * M, 0.4);

s = slide("What run 1 shows, and what it does not", "6 · Completion plan", "Shai", 25,
  "לסיכום: הפייפליין עובד מקצה לקצה, שני המודלים עוקפים את ה-baselines, וסט הפיתוח אומת בידי שני בני אדם. עוד לא הראינו אפקט CF מוכח, והכללה להודעות שבני אדם כתבו. בשורה אחת: הזיהוי הוא צוואר הבקבוק, ו-CF מבטיח אבל עוד לא מוכח. תודה, נשמח לשאלות.", "DARK");

const col = (x, h, items, c) => {
  s.addText(h, { isTextBox: true, x, y: 3.85, w: 5.8, h: 0.45, fontFace: HEAD, fontSize: 20, bold: true, color: c, margin: 0 });
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { isTextBox: true, x, y: 4.4, w: 5.8, h: 2.4, fontFace: BODY, fontSize: 15, color: WHITE, margin: 0, valign: "top", paraSpaceAfter: 6 });
};
col(M, "Shown", ["The two-stage pipeline works end to end", "Both models beat their baselines (F1 0.83; state acc. 0.85–0.91)",
  "Human-validated dev set: state κ 0.89", "RQ2 direction favours CF, before and after adjudication"], "7FE0C9");
col(6.9, "Not yet shown", ["A confirmed CF effect (1 seed, 6 pairs)", "Generalisation to human-written messages", "A prompt-based LLM baseline",
  "Reliable detection of refused intents and k = 3 messages"], "F9B994");
s.addText("Detection is the bottleneck; CF tagging is promising but unconfirmed.", { isTextBox: true, x: M, y: 6.55, w: W - 2 * M, h: 0.45, fontFace: HEAD, fontSize: 18, bold: true, color: "7FE0C9", margin: 0 });

// ================================================================== backup
s = slide("Backup · per-topic results", "Backup", "Shai", 0, "גיבוי: תוצאות לפי נושא. Model A חלש ב-request_refund, cancel_transfer ו-country_support, ובכל המקרים הבעיה היא recall. A-12 משתפר בדיוק בשלושה האלה.");
img(s, EDA("fig8_topic_f1.png"), M, 1.4, 9.6, 1.797, "Per-topic F1");

s = slide("Backup · detector scope and training mix (Model A vs A-12)", "Backup", "Shai", 0,
  "גיבוי: השוואה בין Model A ל-A-12. A-12 משנה שני דברים בבת אחת, מספר היציאות ואחוז הנתונים המיוצרים, ולכן ההשוואה לא מפרידה ביניהם. A-12 אופטימי, כי ב-dev אין בקשות מחוץ ל-12 הנושאים.");
table(s, [
  ["Detector", "Outputs", "Training data", "P / R / micro-F1", "Exact set k = 2 / 3"],
  ["Model A (main)", "77", "9,005 singles + 184 generated (2%)", "0.913 / 0.760 / 0.830", "0.48 / 0.23"],
  ["Model A, out-of-scope dropped", "77 → 12", "same model", "0.986 / 0.760 / 0.859", "0.52 / 0.23"],
  ["Model A-12", "12", "1,514 singles + 184 generated (11%)", "1.000 / 0.896 / 0.945", "0.90 / 0.54"],
], { x: M, y: 1.5, w: W - 2 * M, colW: [2.9, 1.1, 3.6, 2.5, 2.03], fontSize: 14, rowH: 0.6 });
text(s, [{ text: "A-12 changes two things at once: the number of outputs and the share of generated multi-intent data. ", options: {} },
  { text: "Planned test: 77 outputs with the generated messages oversampled.", options: { bold: true } }], { x: M, y: 4.3, w: W - 2 * M, h: 1, fontSize: 15 });

s = slide("Backup · each annotator against the key", "Backup", "Liza", 0,
  "גיבוי: כל מתייג מול המפתח, כלומר מול התוויות שהמחולל התכוון אליהן. זו לא מדידה של הקורא העיוור, כי על נתונים שהתקבלו הקורא שווה למפתח בהגדרה.");
table(s, [
  ["Measure", "Shai", "Liza"],
  ["Exact match with the key", "0.93", "0.86"], ["Label + state F1", "0.96", "0.93"], ["Contrast pairs: intended flip seen", "12 / 14", "11 / 14"],
  ["Marked unclear", "4", "6"], ["Marked not natural", "0", "7"],
  ["κ status / polarity / timing (between annotators)", "0.73 / 1.00 / 0.98", ""],
], { x: M, y: 1.5, w: 8.5, colW: [4.9, 1.8, 1.8], fontSize: 14, rowH: 0.55 });
caption(s, "Reader vs human is circular on accepted data: a message was kept only when the reader agreed with the key. To measure a reader, use one that did not filter the data.", M, 5.6, 11.5, 0.7);

s = slide("Backup · a logged run on one training message (notebook 07)", "Backup", "Shai", 0,
  "גיבוי: הרצה מתועדת ממחברת 07. Model A מצא שתיים מתוך שלוש כוונות, ופספס את country_support במצב LATER, גם על הודעת אימון.");
table(s, [
  ["Step", "Output"],
  ["Model A scores (τ = 0.20)", "transaction_charged_twice 0.679 ✓ · change_pin 0.438 ✓ · next labels ≤ 0.054"],
  ["Model B · transaction charged twice [SEP] …", "status open 0.99 · polarity want 0.99 · timing now 0.99 → NOW (gold NOW)"],
  ["Model B · change pin [SEP] …", "status open 0.99 · polarity not_want 0.99 → DECLINED (gold DECLINED)"],
  ["Final", "2 of 3 gold tuples; country_support (LATER) missed by Model A"],
], { x: M, y: 1.5, w: W - 2 * M, colW: [4.0, 8.13], fontSize: 14, rowH: 0.62 });
caption(s, "Message train-s0178: “I've been charged twice for the same grocery payment and need help checking why. I'll ask about which countries my card works in later. Please leave my PIN as it is; I don't want it changed.”", M, 4.9, W - 2 * M, 0.8);


s = slide("Backup · every metric we promised (dev_eval, one seed)", "Backup", "Shai", 0,
  "גיבוי: כל המדדים שהבטחנו בשקף 4, כולל macro-F1 ו-F1 לכל מצב. LATER הוא המצב החלש אצל כללי מילות המפתח, ו-DONE משתפר הכי הרבה בזרוע CF.");
table(s, [
  ["Detector", "TP / FP / FN", "Precision", "Recall", "Micro-F1", "Macro-F1", "Exact set"],
  ["single-intent", "37 / 19 / 59", "0.661", "0.385", "0.487", "0.391", "0.232"],
  ["Model A", "73 / 7 / 23", "0.913", "0.760", "0.830", "0.842", "0.589"],
  ["Model A, out-of-scope dropped", "73 / 1 / 23", "0.986", "0.760", "0.859", "0.842", "0.625"],
  ["Model A-12", "86 / 0 / 10", "1.000", "0.896", "0.945", "0.940", "0.839"],
], { x: M, y: 1.4, w: W - 2 * M, colW: [3.2, 1.9, 1.4, 1.4, 1.4, 1.4, 1.43], fontSize: 13, rowH: 0.42 });
table(s, [
  ["Tagger (gold intents)", "Accuracy", "Macro-F1", "NOW F1", "LATER F1", "DONE F1", "DECLINED F1"],
  ["majority state", "0.552", "0.214", "0.71", "0.15", "0.00", "0.00"],
  ["cue rules", "0.740", "0.642", "0.82", "0.09", "0.76", "0.89"],
  ["B main", "0.854", "0.846", "0.87", "0.81", "0.70", "1.00"],
  ["B S", "0.896", "0.891", "0.92", "0.84", "0.86", "0.95"],
  ["B CF", "0.906", "0.907", "0.92", "0.84", "0.91", "0.95"],
], { x: M, y: 3.85, w: W - 2 * M, colW: [3.2, 1.5, 1.5, 1.5, 1.5, 1.5, 1.43], fontSize: 13, rowH: 0.42 });
caption(s, "Detection: 56 standard messages, 96 gold intents; macro-F1 over the 12 labels present. Tagging: 96 gold intents (NOW 54, LATER 21, DONE 11, DECLINED 10). Source: results/run1/evaluation.json.", M, 6.5, W - 2 * M, 0.5);

s = slide("Backup · Model B confusion (rows gold, columns predicted)", "Backup", "Shai", 0,
  "גיבוי: מטריצות בלבול של שלוש הזרועות. ההבדל העיקרי בין main ל-CF הוא DONE שנקרא NOW: ארבע פעמים מול פעם אחת. NOW ל-LATER נשאר בכל הזרועות.");
const CM = {
  "B main": [[7, 0, 4, 0], [0, 10, 0, 0], [2, 0, 48, 4], [0, 0, 4, 17]],
  "B S": [[9, 0, 2, 0], [0, 10, 0, 0], [1, 0, 49, 4], [0, 1, 2, 18]],
  "B CF": [[10, 0, 1, 0], [0, 10, 0, 0], [1, 0, 48, 5], [0, 1, 1, 19]],
};
const ST = ["DONE", "DECL.", "NOW", "LATER"];
Object.entries(CM).forEach(([name, m], j) => {
  const x = M + j * 4.1;
  text(s, name, { x, y: 1.45, w: 3.8, h: 0.4, bold: true, fontSize: 16, color: NAVY });
  const rows = [["gold \\ pred", ...ST], ...m.map((r, i) => [ST[i], ...r.map((v, k) => (
    { text: String(v), options: { bold: i === k, fill: { color: i === k ? "D9F2EA" : (v ? "FDE3D3" : WHITE) } } }))])];
  table(s, rows, { x, y: 1.95, w: 3.8, colW: [1.0, 0.7, 0.7, 0.7, 0.7], fontSize: 13, rowH: 0.45 });
});
caption(s, "Errors: main 14, S 10, CF 9 of 96. The categories on slide 19 overlap and refer to different models, so their counts are not additive.", M, 4.6, W - 2 * M, 0.5);

s = slide("Backup · references", "Backup", "Shai", 0,
  "גיבוי: הרשימה הביבליוגרפית המלאה של העבודות בשקף 6.");
text(s, [
  "Casanueva, I., Temčinas, T., Gerz, D., Henderson, M., Vulić, I. (2020). Efficient Intent Detection with Dual Sentence Encoders. NLP4ConvAI Workshop, ACL.",
  "Qin, L., Xu, X., Che, W., Liu, T. (2020). AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling. Findings of EMNLP.",
  "Casanueva, I., Vulić, I., Spithourakis, G., Budzianowski, P. (2022). NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for Natural Language Understanding in Task-Oriented Dialogue. Findings of NAACL.",
  "Gardner, M., et al. (2020). Evaluating Models' Local Decision Boundaries via Contrast Sets. Findings of EMNLP.",
  "Kaushik, D., Hovy, E., Lipton, Z. (2020). Learning the Difference that Makes a Difference with Counterfactually-Augmented Data. ICLR.",
  "Joshi, N., He, H. (2022). An Investigation of the (In)effectiveness of Counterfactually Augmented Data. ACL.",
].map((t, i, a) => ({ text: t, options: { bullet: true, breakLine: i < a.length - 1 } })), { x: M, y: 1.5, w: W - 2 * M, h: 4.5, fontSize: 15, paraSpaceAfter: 10 });
caption(s, "Supporting works and the verification of each claim: docs/references.md.", M, 6.2, W - 2 * M, 0.4);

// ---------------------------------------------------------------- write deck + script
pres.writeFile({ fileName: OUT }).then(() => {
  const total = NOTES.reduce((a, n) => a + n.seconds, 0);
  const lines = ["# QuotedScope: midterm presentation script (Hebrew)", "",
    "Generated by `slides/midterm/build_deck.js` together with the deck; the same text is in each slide's speaker notes.",
    `Main deck: ~${Math.round(total / 60)} minutes. Backup slides have no timing.`, ""];
  NOTES.forEach((n) => {
    lines.push(`## ${n.n}. ${n.title}`, "", `**${n.speaker}**${n.seconds ? ` · ~${n.seconds} s` : " · backup"}`, "", `<div dir="rtl">`, "", n.he, "", "</div>", "");
  });
  fs.writeFileSync(path.join(__dirname, "script_he.md"), lines.join("\n"), "utf8");
  console.log("wrote", OUT, "slides:", NOTES.length, "main seconds:", total);
});
