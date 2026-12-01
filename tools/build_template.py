#!/usr/bin/env python3
"""Teardown · blank one-pager memo + Lean Canvas template (he/en DOCX), with a hint in every field.
Usage: python3 tools/build_template.py   → assets/templates/teardown-template-{he,en}.docx
Shares the DOCX helpers of build_docs.py (bidi paragraphs without jc=right)."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_docs import para, run, sub, table, heading, bullets, set_rtl_par, ACC, GREY, TOOL, ROOT
from docx import Document
from docx.shared import Pt, Cm
from docx.oxml import OxmlElement
from docx.enum.text import WD_BREAK

T = {
 "he": dict(title="מזכר Teardown: <שם החברה>", kind="TEARDOWN · מזכר עמוד אחד · תבנית",
   meta=[["אל", "<למי זה מיועד>", "תאריך", "<YYYY-MM-DD>"], ["מאת", "<שם>", "סיווג", "ניתוח לימודי, לא ייעוץ השקעות"], ["בנושא", "<השאלה במשפט אחד>", "", ""]],
   bl="שורה תחתונה", bl_h="משפט או שניים: מה הסוד של העסק, ואיפה הוא חלש. אם הקורא יקרא רק את זה, מה הוא צריך לדעת?",
   card="כרטיס החברה", card_rows=[["מה היא עושה", "<משפט אחד, בלי ז׳רגון>"], ["למי", "<מי משתמש, ומי משלם. לפעמים אלה אנשים שונים>"], ["בכמה", "<המחיר ללקוח, ומה החברה שומרת לעצמה>"], ["עקבו אחרי דולר", "<מי משלם, למי, ומתי: לפני שיש הכנסה, או אחרי?>"]],
   thesis="התזה", thesis_h=["**המודל:** <איך הכסף נכנס>", "**הסקאלה:** <2–3 מספרים, עם מקור לכל אחד>", "**היחידה:** <האם לקוח אחד מרוויח>", "**הסיכון:** <מי סופג את הכישלונות>"],
   canvas="Lean Canvas", blocks=[("1. בעיה", "3 בעיות של הלקוח, ומה הוא עושה היום"), ("2. פתרון", "מה פותר כל בעיה"), ("3. הצעת ערך", "הבטחה אחת במשפט אחד"),
     ("4. יתרון לא הוגן", "מה מתחרה עשיר לא יכול לקנות"), ("5. פלחי לקוחות", "מי משלם ומי רק משתמש"), ("6. מדדי מפתח", "המספר שבודקים כל בוקר"),
     ("7. ערוצים", "איך לקוח מגיע, ובכמה"), ("8. מבנה עלויות", "מה קבוע ומה משתנה"), ("9. זרמי הכנסה", "מה קורה להם במיתון")],
   unit="כלכלה ליחידה", unit_h=["ARPU", "שולי רווח", "נטישה חודשית", "CAC", "LTV", "LTV : CAC", "החזר"],
   unit_f=["תרומה חודשית = ARPU × שולי רווח", "LTV = תרומה חודשית ÷ נטישה חודשית", "החזר (חודשים) = CAC ÷ תרומה חודשית", "סמנו ליד כל מספר: מדווח (מקור), מחושב (נוסחה) או הנחה"],
   risk="מי נושא את הסיכון", risk_h="מי משלם לפני שיודעים אם זה יעבוד? הריצו 3 תרחישים (רע, צפוי, טוב), ובדקו את הסיכוי להפסד, לא רק את הממוצע.",
   moat="חפיר", moat_tbl=["חפיר", "חוזק 1–5", "המבחן: מה יקרה אם מתחרה עם מיליארד דולר ינסה?"], fly="גלגל התנופה: <חוליה> ← <חוליה> ← <חוליה> ← חזרה להתחלה",
   brk="נקודות שבירה", brk_tbl=["#", "סיכון", "מקור (דיווח/ניתוח)", "סבירות 1–3", "השפעה 1–3", "סימן אזהרה", "תיקון"],
   build="מה הייתי בונה (PR/FAQ מקוצר)", pr=["**כותרת:** <מה הלקוח מקבל, במשפט אחד>", "**הבעיה:** <למי, ולמה עכשיו>", "**הפתרון:** <איך זה עובד, 3–4 צעדים>", "**ציטוט של לקוח:** <בדוי, ומסומן כבדוי>",
     "**שאלות קשות:** למה המתחרה הגדול לא יבנה את זה? איך מרוויחים? מה הסיכון הכי גדול?", "**מתי הייתי מוותר:** <מספר אחד שאם הוא נמוך, עוצרים>"],
   verdict="פסק דין ועל מה להסתכל", verdict_h="משפט אחד, ו-3 דברים שכדאי לעקוב אחריהם.",
   disc="ניתוח לימודי, לא ייעוץ השקעות. סמנו כל מספר כמדווח, מחושב או הנחה."),
 "en": dict(title="Teardown memo: <company>", kind="TEARDOWN · ONE-PAGER MEMO · TEMPLATE",
   meta=[["To", "<audience>", "Date", "<YYYY-MM-DD>"], ["From", "<name>", "Classification", "Educational analysis, not investment advice"], ["Re", "<the question in one sentence>", "", ""]],
   bl="Bottom line", bl_h="One or two sentences: what makes the business work, and where it is weak. If the reader reads only this, what must they know?",
   card="Company card", card_rows=[["What it does", "<one sentence, no jargon>"], ["For whom", "<who uses it and who pays; often not the same>"], ["At what price", "<price to the customer, and what the company keeps>"], ["Follow the dollar", "<who pays whom, and when: before revenue exists, or after?>"]],
   thesis="Thesis", thesis_h=["**Model:** <how money comes in>", "**Scale:** <2–3 numbers, each with a source>", "**Unit:** <does one customer make money?>", "**Risk:** <who absorbs the failures?>"],
   canvas="Lean Canvas", blocks=[("1. Problem", "3 customer problems, and today's workaround"), ("2. Solution", "what solves each problem"), ("3. Unique value proposition", "one promise, one sentence"),
     ("4. Unfair advantage", "what a rich rival cannot buy"), ("5. Customer segments", "who pays and who only uses"), ("6. Key metrics", "the number you check every morning"),
     ("7. Channels", "how a customer arrives, and at what cost"), ("8. Cost structure", "what is fixed and what is variable"), ("9. Revenue streams", "what happens to them in a recession")],
   unit="Unit economics", unit_h=["ARPU", "Margin", "Monthly churn", "CAC", "LTV", "LTV : CAC", "Payback"],
   unit_f=["Monthly contribution = ARPU × margin", "LTV = monthly contribution ÷ monthly churn", "Payback (months) = CAC ÷ monthly contribution", "Mark every number: reported (source), calculated (formula) or assumed"],
   risk="Who carries the risk", risk_h="Who pays before anyone knows if it works? Run 3 scenarios (bad, expected, good) and check the chance of a loss, not only the average.",
   moat="Moat", moat_tbl=["Moat", "Strength 1–5", "The test: what if a rival with $1bn tried?"], fly="Flywheel: <link> → <link> → <link> → back to the start",
   brk="Breakpoints", brk_tbl=["#", "Risk", "Source (report/analysis)", "Likelihood 1–3", "Impact 1–3", "Warning signal", "Fix"],
   build="What I'd build (short PR/FAQ)", pr=["**Headline:** <what the customer gets, one sentence>", "**Problem:** <for whom, and why now>", "**Solution:** <how it works, 3–4 steps>", "**Customer quote:** <fictional, and marked as such>",
     "**Hard questions:** why won't the incumbent build it? how does it make money? biggest risk?", "**When I would quit:** <one number that stops the project if it is low>"],
   verdict="Verdict and what to watch", verdict_h="One sentence, and 3 things worth tracking.",
   disc="Educational analysis, not investment advice. Mark every number as reported, calculated or assumed."),
}

def build(lang):
    t = T[lang]; rtl = lang == "he"
    doc = Document(); sec = doc.sections[0]; sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.8); sec.top_margin = Cm(1.4); sec.bottom_margin = Cm(1.4)
    if rtl: sec._sectPr.append(OxmlElement("w:bidi"))
    doc.styles["Normal"].font.name = "Arial"; doc.styles["Normal"].font.size = Pt(10)
    p = para(doc, "", rtl, after=2); run(p, t["kind"], rtl, bold=True, size=8.5, color=TOOL)
    para(doc, t["title"], rtl, size=18, bold=True, after=4)
    table(doc, [], t["meta"], rtl, [1.8, 7.4, 2.4, 5.8], size=8.5, head=False)
    sub(doc, t["bl"], rtl); para(doc, t["bl_h"], rtl, size=9.5, color=GREY)
    sub(doc, t["card"], rtl); table(doc, [], t["card_rows"], rtl, [3.6, 13.8], size=9, head=False)
    sub(doc, t["thesis"], rtl); bullets(doc, t["thesis_h"], rtl, 9.5)
    sub(doc, t["unit"], rtl); table(doc, t["unit_h"], [[""] * 7, [""] * 7], rtl, [2.5] * 7, size=9)
    bullets(doc, t["unit_f"], rtl, 9)
    sub(doc, t["risk"], rtl); para(doc, t["risk_h"], rtl, size=9.5, color=GREY)
    sub(doc, t["verdict"], rtl); para(doc, t["verdict_h"], rtl, size=9.5, color=GREY)
    para(doc, t["disc"], rtl, size=8, color=GREY)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    heading(doc, t["canvas"], rtl)
    for row in (t["blocks"][0:3], t["blocks"][3:6], t["blocks"][6:9]):
        table(doc, [b[0] for b in row], [[f"({b[1]})\n\n\n\n" for b in row]], rtl, [5.8] * 3, size=9)
    sub(doc, t["moat"], rtl); para(doc, t["fly"], rtl, size=9.5, color=GREY)
    table(doc, t["moat_tbl"], [["", "", ""]] * 4, rtl, [5.0, 2.2, 10.2], size=9)
    sub(doc, t["brk"], rtl); table(doc, t["brk_tbl"], [[f"R{i}", "", "", "", "", "", ""] for i in range(1, 5)], rtl, [1.1, 3.0, 2.2, 1.6, 1.6, 4.0, 3.9], size=8.5)
    sub(doc, t["build"], rtl); bullets(doc, t["pr"], rtl, 9.5)
    out = ROOT / "assets" / "templates" / f"teardown-template-{lang}.docx"; out.parent.mkdir(parents=True, exist_ok=True); doc.save(str(out)); print("wrote", out.relative_to(ROOT))

if __name__ == "__main__":
    for lang in ("he", "en"): build(lang)
