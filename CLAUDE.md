# CLAUDE.md — CureMindset

פלטפורמת אימון רגשי בעברית (RTL, mobile-first) של קטי שגב. אתר חי ב-ketysegev.com עם נתוני משתמשות אמיתיים.

## לפני שמתחילים (חיסכון בטוקנים)
- אל תקרא את כל קבצי ה-md בשורש. קרא רק את מה שהמשימה צריכה, לפי הטבלה למטה.
- המפרט המלא (גרסה 2.0, לשעבר CLAUDE.md) נמצא ב-`docs/SPEC_V2.md`. קרא אותו רק במשימת עיצוב מחדש או מבנה.
  מסמכים אחרים שמפנים ל-"CLAUDE.md §N" מתכוונים לסעיף N במסמך הזה.
- רשימת התיקונים הפתוחה: `CLAUDE_SITE_FIXES_2026-10-14.md` (סדר: P0-1 → P0-3 → P0-2 → P1...).

## כללי ברזל
1. משפצים, לא בונים מאפס. לא נוגעים ב-DB בצורה הרסנית.
2. Preview בלבד. שום שינוי ב-production בלי אישור.
3. אין לשנות כותרות, קופי מכירתי, מבנה IA או טענות עובדתיות בלי אישור מראש מקטי או מאלרה (`CONTENT_OWNERSHIP.md`).
4. הפרומפט הקליני קבוע. מטמיעים, לא כותבים מחדש.
5. הניסיון הוא 3 ימים, לא 14.
6. `server/safety.js` רץ לפני כל AI. אסור לעקוף.
7. CTA צף אחד לכל היותר באתר הציבורי, ורק באישור קטי.
8. כל תבנית עיצוב חדשה נמדדת מול `AZARIA_DESIGN_REFERENCE.md`.
9. first-paint של כל עמוד ציבורי מתחת ל-2 שניות ב-4G, נמדד בכל PR שנוגע לתבנית.
10. כל שינוי נבדק ב-3 רוחבים (390/768/1440) לפני מיזוג, ואחרי דפלוי בודקים את הנתיב הנקי (בלי .html) בלייב.
11. בסוף כל שינוי: דוח קצר של מה השתנה, מה עובד, מה לא מוכן.

## Stack
React 18 UMD + Babel בדפדפן (בלי build) · Tailwind מהודר (`styles.css`) · Express 5 + node-sqlite3-wasm (`server/`) · OpenAI בצד שרת + RAG מ-`server/knowledge_base/` · Frontend ב-Vercel, Backend ב-Render (`curemindsetheraphy`) · Node 22.

## איפה למצוא מה
| צריך | קובץ |
|---|---|
| למה ה-stack הזה | `DECISIONS.md` |
| צבעים, פונטים | `DESIGN_TOKENS.md` |
| מי מאשר תוכן | `CONTENT_OWNERSHIP.md` |
| טענות טיפוליות מותרות | `CONTENT_CLAIMS_REVIEW.md` |
| מה ממומש מול האפיון | `SPEC_COVERAGE.md` |
| SEO | `SEO_MAP.md` |
| המפרט המלא | `docs/SPEC_V2.md` |

## בדיקות
`npm test` (node --test). שינוי ב-chat, safety או auth: להריץ גם security-review.
