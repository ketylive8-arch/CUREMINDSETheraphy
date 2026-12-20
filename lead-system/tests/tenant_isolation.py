#!/usr/bin/env python3
"""
בדיקת הפרדת לקוחות (שלב 3 באודיט).

מרימה שרת אמיתי (PHP) על מסד זמני עם: מנהלת, איש צוות (תפקיד agent) ושני לקוחות מדומים,
ואז מנסה מכל כיוון לראות או לשנות מידע של הצד השני. כל בדיקה מדפיסה עברה/נכשלה.

הרצה:  python3 lead-system/tests/tenant_isolation.py
קוד יציאה 0 = הכול עבר. אין שום חיבור לשרת החי ולנתונים אמיתיים.
"""
import json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PORT = int(os.environ.get("TEST_PORT", "18111"))
BASE = f"http://127.0.0.1:{PORT}"
SECRET = "test-hunt-secret"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # בלי פרוקסי: רק שרת מקומי


def call(method, path, token=None, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, method=method, data=data)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        r = OPENER.open(req, timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def jget(text):
    try:
        return json.loads(text)
    except Exception:
        return {}


results = []


def check(desc, ok):
    results.append((desc, bool(ok)))
    print(("  ✓ " if ok else "  ✗ ") + desc)


def main():
    tmp = tempfile.mkdtemp(prefix="isolation-")
    env = dict(os.environ, DB_DSN="sqlite:" + os.path.join(tmp, "t.db"), HUNT_SECRET=SECRET, REGISTER_MAX_PER_HOUR="3")

    # מנהלת + איש צוות (תפקיד agent) ישירות במסד
    boot = (
        'require "%s/api/db.php"; $p=db();'
        '$p->prepare("INSERT INTO users (name,email,password_hash,role) VALUES (?,?,?,?)")'
        '->execute(["מנהלת","admin@t.t",password_hash("adminpass1",PASSWORD_BCRYPT),"admin"]);'
        '$p->prepare("INSERT INTO users (name,email,password_hash,role) VALUES (?,?,?,?)")'
        '->execute(["איש צוות","staff@t.t",password_hash("staffpass1",PASSWORD_BCRYPT),"agent"]);'
    ) % ROOT
    subprocess.run(["php", "-r", boot], env=env, check=True)

    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{PORT}", "api/router.php"], cwd=ROOT, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                OPENER.open(BASE + "/", timeout=1)
                break
            except Exception:
                time.sleep(0.2)

        def login(email, pw):
            s, b = call("POST", "/api/login", body={"email": email, "password": pw})
            return jget(b).get("token")

        def register(n):
            s, b = call("POST", "/api/register", body={"name": f"לקוח {n}", "email": f"{n}@t.t",
                                                         "password": "clientpass1", "business_name": f"עסק {n}"})
            return jget(b).get("token")

        admin, staff = login("admin@t.t", "adminpass1"), login("staff@t.t", "staffpass1")
        A, B = register("a"), register("b")
        assert admin and staff and A and B, "ההכנה נכשלה (התחברות/הרשמה)"

        def add(token, company, email):
            s, b = call("POST", "/api/leads", token, {"company": company, "email": email})
            return jget(b).get("id")

        a_ids = [add(A, "CUST_A_מלון", "a1@x.co"), add(A, "CUST_A_צימר", "a2@x.co")]
        b_ids = [add(B, "CUST_B_קליניקה", "b1@x.co"), add(B, "CUST_B_רופאה", "b2@x.co")]
        pool_id = add(admin, "POOL_מאגר_מנהלת", "pool@x.co")

        def companies(token, path="/api/leads"):
            s, b = call("GET", path, token)
            return s, {l["company"] for l in jget(b).get("leads", [])}

        print("\nא. לקוח רואה רק את הלידים שלו")
        s, names = companies(A)
        check("לקוח א' רואה את שני הלידים שלו", {"CUST_A_מלון", "CUST_A_צימר"} <= names)
        check("לקוח א' לא רואה לידים של לקוח ב'", not any(n.startswith("CUST_B_") for n in names))
        check("לקוח א' לא רואה את מאגר המנהלת", "POOL_מאגר_מנהלת" not in names)
        s, names = companies(B)
        check("לקוח ב' לא רואה לידים של לקוח א'", not any(n.startswith("CUST_A_") for n in names))
        s, b = call("GET", "/api/stats", A)
        check("הספירה במסך הבית של לקוח א' היא 2 בלבד", jget(b).get("total") == 2)
        s, b = call("GET", "/api/leads/export", A)
        check("הייצוא של לקוח א' מכיל רק את שלו", "CUST_A_מלון" in b and "CUST_B_" not in b and "POOL_" not in b)
        s, b = call("GET", "/api/bounces", A)
        check("רשימת 'חזרו' של לקוח א' לא כוללת של אחרים", "CUST_B_" not in b)
        s, names = companies(A, "/api/leads?q=CUST_B_")
        check("חיפוש של לקוח א' אחרי שם של לקוח ב' לא מחזיר כלום", not names)
        s, names = companies(A, "/api/leads?status=" + urllib.request.quote("new' OR '1'='1"))
        check("ניסיון הזרקה בסינון לא חושף לידים של אחרים", not any(n.startswith(("CUST_B_", "POOL_")) for n in names))
        s, b = call("GET", "/api/activity", A)
        check("יומן הפעילות של לקוח א' לא כולל פעולות על לידים של ב'", "CUST_B_" not in b and "b1@x.co" not in b)

        print("\nב. לקוח לא יכול לגעת בליד של לקוח אחר (גם אם מנחש מספר)")
        target = b_ids[0]
        for act, body in [("followup", None), ("resend", None), ("refind", None), ("email", {"email": "evil@x.co"})]:
            s, b = call("POST", f"/api/leads/{target}/{act}", A, body)
            check(f"לקוח א' ניסה '{act}' על ליד של ב': נחסם ({s})", s == 404)
        s, b = call("GET", "/api/leads", admin)
        row = [l for l in jget(b).get("leads", []) if l["id"] == target]
        check("הליד של לקוח ב' נשאר בדיוק כמו שהיה", row and row[0]["status"] == "new" and row[0]["email"] == "b1@x.co")

        print("\nג. לקוח לא נכנס לפעולות ניהול")
        for m, p in [("GET", "/api/users"), ("GET", "/api/agents"), ("GET", "/api/keys"), ("GET", "/api/groups"),
                     ("GET", "/api/wa/status"), ("GET", "/api/hunt/categories"),
                     ("POST", "/api/agents"), ("POST", "/api/users"), ("POST", "/api/keys"),
                     ("POST", "/api/groups")]:
            s, b = call(m, p, A, {"name": "x", "email": "x@x.co", "text": "x"} if m == "POST" else None)
            check(f"{m} {p} חסום ללקוח ({s})", s == 403)

        print("\nד. בלי התחברות או בלי סוד: חסום")
        for p in ["/api/leads", "/api/stats", "/api/activity", "/api/leads/export", "/api/me"]:
            s, _ = call("GET", p)
            check(f"GET {p} בלי התחברות ({s})", s == 401)
        s, _ = call("GET", "/api/leads", "fake-token-123")
        check(f"טוקן מומצא נדחה ({s})", s == 401)
        s, _ = call("POST", "/api/wa/ingest", None, {"text": "מחפשת מעצבת גרפית דחוף"})
        check(f"קליטת הודעות וואטסאפ בלי סוד ({s})", s == 403)
        s, _ = call("GET", "/api/wa/auth")
        check(f"חיבור הוואטסאפ השמור בלי סוד ({s})", s == 403)
        s, _ = call("POST", "/api/hunt/run")
        check(f"הפעלת איסוף בלי סוד ({s})", s == 403)
        s, _ = call("GET", "/api/hunt/report?key=wrong-key")
        check(f"דוח האיסוף עם מפתח שגוי ({s})", s == 403)
        import hashlib
        good = hashlib.sha256((SECRET + "|report").encode()).hexdigest()[:24]
        s, b = call("GET", "/api/hunt/report?key=" + good)
        check(f"דוח האיסוף עם המפתח הנכון עובד ({s}) ולא מציג לידים של לקוחות", s == 200 and "CUST_" not in b)

        print("\nה. איש צוות (תפקיד שאינו מנהלת ואינו לקוח) לא רואה את כל המאגר")
        s, names = companies(staff)
        check("איש צוות לא רואה לידים של לקוחות", not any(n.startswith(("CUST_A_", "CUST_B_")) for n in names))
        check("איש צוות לא רואה את מאגר המנהלת", "POOL_מאגר_מנהלת" not in names)
        s, b = call("GET", "/api/stats", staff)
        check("הספירה של איש צוות לא סופרת לידים של אחרים", jget(b).get("total") == 0)
        s, b = call("GET", "/api/leads/export", staff)
        check("הייצוא של איש צוות לא מכיל לידים של לקוחות", "CUST_" not in b and "POOL_" not in b)
        s, b = call("GET", "/api/activity", staff)
        check("יומן הפעילות של איש צוות לא מכיל פעולות של לקוחות", "CUST_" not in b)
        s, b = call("POST", f"/api/leads/{a_ids[0]}/followup", staff)
        check(f"איש צוות לא יכול לפעול על ליד של לקוח ({s})", s == 404)

        print("\nו. הגנות על הרשמה")
        s, b = call("POST", "/api/register", body={"name": "x", "email": "weak@t.t", "password": "short", "business_name": "x"})
        check(f"סיסמה קצרה מ-8 תווים נדחית ({s})", s == 400)
        s, b = call("POST", "/api/register", body={"name": "ג", "email": "c@t.t", "password": "clientpass1", "business_name": "ג"})
        check(f"ההרשמה השלישית בשעה עוברת ({s})", s == 201)
        s, b = call("POST", "/api/register", body={"name": "ד", "email": "d@t.t", "password": "clientpass1", "business_name": "ד"})
        check(f"ההרשמה הרביעית בשעה נעצרת בבלם החירום ({s})", s == 429)

        print("\nז. המנהלת רואה הכול (כך צריך להיות)")
        s, names = companies(admin)
        check("המנהלת רואה לידים של שני הלקוחות ואת המאגר",
              {"CUST_A_מלון", "CUST_B_קליניקה", "POOL_מאגר_מנהלת"} <= names)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()

    passed = sum(1 for _, ok in results if ok)
    print(f"\nסיכום: עברו {passed} מתוך {len(results)} בדיקות")
    if passed != len(results):
        print("נכשלו:")
        for d, ok in results:
            if not ok:
                print("  - " + d)
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
