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

        print("\nח. דוח פעילות לפי תאריכים וייצוא")
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc)
        d0 = (now - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        d1 = (now + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        q = f"?from={d0}&to={d1}"
        s, b = call("GET", "/api/report" + q, A)
        ra = jget(b)
        check(f"הדוח של לקוח א' סופר רק את הלידים שלו ({ra.get('found')})", s == 200 and ra.get("found") == 2)
        check("הפילוח היומי מסתכם לאותו מספר", sum(d["found"] for d in ra.get("by_day", [])) == ra.get("found"))
        s, b = call("GET", "/api/report" + q, B)
        check("הדוח של לקוח ב' סופר רק את שלו", jget(b).get("found") == 2)
        s, b = call("GET", "/api/report" + q, staff)
        check("הדוח של איש צוות לא סופר לידים של אחרים", jget(b).get("found") == 0)
        s, b = call("GET", "/api/report" + q, admin)
        check("הדוח של המנהלת סופר הכול", jget(b).get("found", 0) >= 5)
        s, _ = call("GET", "/api/report" + q)
        check(f"דוח בלי התחברות ({s})", s == 401)
        for label, qq in [("תאריך לא קיים", "?from=2026-13-01&to=2026-12-01"), ("התחלה אחרי סיום", f"?from={d1}&to={d0}"), ("בלי תאריכים", "")]:
            s, _ = call("GET", "/api/report" + qq, A)
            check(f"דוח עם {label} נדחה ({s})", s == 400)
        s, b = call("GET", "/api/report/export" + q + "&kind=found", A)
        check("ייצוא הדוח של לקוח א' מכיל רק את שלו", s == 200 and "CUST_A_מלון" in b and "CUST_B_" not in b and "POOL_" not in b)
        s, _ = call("GET", "/api/report/export" + q + "&kind=evil", A)
        check(f"סוג ייצוא לא מוכר נדחה ({s})", s == 400)
        s, _ = call("GET", "/api/report/export" + q + "&kind=found")
        check(f"ייצוא בלי התחברות ({s})", s == 401)
        s, b = call("POST", "/api/leads", A, {"company": '=HYPERLINK("http://evil.example","x")', "email": "inj@x.co", "phone": "+972-4-1234567"})
        for path in ["/api/report/export" + q + "&kind=found", "/api/leads/export"]:
            s, b = call("GET", path, A)
            check(f"{path.split('?')[0]}: תא שמתחיל ב-= לא ירוץ כנוסחה באקסל",
                  "'=HYPERLINK" in b and '\n=' not in b and '"=HYPERLINK' not in b and ',=' not in b)
            check(f"{path.split('?')[0]}: מספר טלפון רגיל נשאר כמו שהוא", "+972-4-1234567" in b and "'+972" not in b)

        print("\nט. החלפת סיסמה")
        s, b = call("POST", "/api/account/password", A, {"current": "wrong-one", "new": "newpassword1"})
        check(f"סיסמה נוכחית שגויה נחסמת ({s})", s == 403)
        s, b = call("POST", "/api/account/password", A, {"current": "clientpass1", "new": "short"})
        check(f"סיסמה חדשה קצרה נדחית ({s})", s == 400)
        A2 = login("a@t.t", "clientpass1")
        s, b = call("POST", "/api/account/password", A, {"current": "clientpass1", "new": "newpassword1"})
        check(f"החלפה תקינה עוברת ({s})", s == 200)
        check("הסיסמה הישנה כבר לא נכנסת", login("a@t.t", "clientpass1") is None)
        check("הסיסמה החדשה נכנסת", login("a@t.t", "newpassword1") is not None)
        s, _ = call("GET", "/api/me", A2)
        check(f"מכשיר אחר שהיה מחובר נותק ({s})", s == 401)
        s, _ = call("GET", "/api/me", A)
        check(f"המכשיר שהחליף נשאר מחובר ({s})", s == 200)
        s, _ = call("POST", "/api/account/password", None, {"current": "x", "new": "newpassword2"})
        check(f"החלפת סיסמה בלי התחברות ({s})", s == 401)

        print("\nי. אישור שליחה לכל רשימה")
        seed = (
            'require "%s/api/db.php"; $p=db();'
            '$p->prepare("INSERT INTO agents (name, owner_user_id, offer, subject) VALUES (?,1,?,?)")->execute(["סוכן בדיקה","שלום {שם העסק}, הצעה ל{תחום}","נושא ל{שם העסק}"]);'
            'for($i=1;$i<=3;$i++){ $p->prepare("INSERT INTO leads (agent_id,company,email,sector,status,subject,draft) VALUES (1,?,?,?,\'new\',\'נושא\',\'טיוטה\')")'
            '->execute(["READY_$i","ready$i@x.co","מלונות"]); }'
            '$p->prepare("INSERT INTO leads (agent_id,company,email,sector,status) VALUES (1,\'NODRAFT_1\',\'nd@x.co\',\'מלונות\',\'new\')")->execute();'
            '$p->prepare("INSERT INTO suppressions (email, reason) VALUES (\'ready3@x.co\', \'test\')")->execute();'
        ) % ROOT
        subprocess.run(["php", "-r", seed], env=env, check=True)
        for m, pth in [("GET", "/api/send/queue"), ("POST", "/api/send/approve"), ("POST", "/api/send/prepare"), ("POST", "/api/send/revoke")]:
            s, _ = call(m, pth, A, {"ids": [1]} if m == "POST" else None)
            check(f"{m} {pth} חסום ללקוח ({s})", s == 403)
            s, _ = call(m, pth, staff, {"ids": [1]} if m == "POST" else None)
            check(f"{m} {pth} חסום לאיש צוות ({s})", s == 403)
            s, _ = call(m, pth, None, {"ids": [1]} if m == "POST" else None)
            check(f"{m} {pth} בלי התחברות ({s})", s == 401)
        s, b = call("GET", "/api/send/queue", admin)
        q = jget(b)
        ready = {l["company"]: l["id"] for l in q.get("leads", [])}
        check("רק לידים מוכנים מופיעים לאישור (לא כתובת שביקשה הסרה, לא בלי טיוטה)", set(ready) == {"READY_1", "READY_2"})
        check("המונים נכונים", q["counts"]["ready"] == 2 and q["counts"]["approved"] == 0 and q["counts"]["nodraft"] == 1)
        s, b = call("POST", "/api/send/prepare", admin)
        check(f"הכנת טיוטות עובדת ({s})", s == 200 and jget(b).get("prepared") == 1)
        s, b = call("GET", "/api/send/queue", admin)
        nd = [l for l in jget(b).get("leads", []) if l["company"] == "NODRAFT_1"]
        check("הטיוטה מולאה משם העסק ומההצעה של הסוכן", nd and nd[0]["draft"] == "שלום NODRAFT_1, הצעה למלונות" and nd[0]["subject"] == "נושא לNODRAFT_1")
        check("אחרי הכנת הטיוטה אין יותר ליד בלי טיוטה", jget(b)["counts"]["nodraft"] == 0)
        s, b = call("POST", "/api/send/approve", admin, {"ids": []})
        check(f"אישור בלי בחירה נדחה ({s})", s == 400)
        s, b = call("POST", "/api/send/approve", admin, {"ids": list(range(1, 400))})
        check(f"אישור של יותר מ-200 בבת אחת נדחה ({s})", s == 400)
        s, b = call("POST", "/api/send/approve", admin, {"ids": [ready["READY_1"]], "note": "בדיקה"})
        check(f"אישור ליד אחד עובד ({s})", s == 200 and jget(b).get("approved") == 1)
        s, b = call("POST", "/api/send/approve", admin, {"ids": [ready["READY_1"]]})
        check(f"אישור כפול לאותו ליד לא נספר שוב ({s})", s == 422)
        s, b = call("GET", "/api/send/queue?view=approved", admin)
        check("הליד שאושר עבר לרשימת 'אושרו'", [l["company"] for l in jget(b).get("leads", [])] == ["READY_1"])
        s, b = call("GET", "/api/send/queue", admin)
        check("הליד שאושר כבר לא מחכה לאישור", {l["company"] for l in jget(b).get("leads", [])} == {"READY_2", "NODRAFT_1"})
        s, b = call("POST", "/api/send/revoke", admin, {"ids": [ready["READY_1"]]})
        check(f"ביטול אישור עובד ({s})", s == 200 and jget(b).get("revoked") == 1)
        s, b = call("GET", "/api/send/queue", admin)
        check("אחרי ביטול שני הלידים שוב מחכים לאישור", {l["company"] for l in jget(b).get("leads", [])} == {"READY_1", "READY_2", "NODRAFT_1"})
        s, b = call("GET", "/api/activity", admin)
        check("האישור והביטול נרשמו ביומן", "send_approved" in b and "send_revoked" in b)

        print("\nיא. עימוד ברשימת הלידים")
        for i in range(60):
            add(B, f"PAGE_{i:02d}", f"pg{i}@x.co")
        s, b = call("GET", "/api/leads?limit=20&offset=0", B)
        j = jget(b)
        check("עמוד ראשון מחזיר 20 ומספר כולל נכון", len(j.get("leads", [])) == 20 and j.get("total") == 62)
        s, b = call("GET", "/api/leads?limit=20&offset=60", B)
        check("העמוד האחרון מחזיר את השארית", len(jget(b).get("leads", [])) == 2)
        s, b = call("GET", "/api/leads?limit=9999", B)
        check("בקשת עמוד ענק נחתכת ל-200", jget(b).get("limit") == 200)
        s, b = call("GET", "/api/leads?limit=50&offset=0", A)
        check("העימוד לא חושף לידים של אחרים", jget(b).get("total") == 3 and not any("PAGE_" in l["company"] for l in jget(b).get("leads", [])))

        print("\nיב. שכחתי סיסמה + איפוס")
        s, b = call("POST", "/api/password/forgot", None, {"email": "a@t.t"})
        check(f"בקשת איפוס מחזירה תשובה רגילה ({s})", s == 200 and jget(b).get("ok") is True)
        s, b2 = call("POST", "/api/password/forgot", None, {"email": "nobody@t.t"})
        check("התשובה על כתובת לא רשומה זהה (לא חושפת מי רשום)", jget(b) == jget(b2))
        s, _ = call("POST", "/api/password/reset", None, {"token": "bogus", "new": "brandnewpass1"})
        check(f"קישור מומצא נדחה ({s})", s == 400)
        mk = (
            'require "%s/api/db.php"; $p=db(); $uid=(int)$p->query("SELECT id FROM users WHERE email=\'b@t.t\'")->fetchColumn();'
            '$p->prepare("INSERT INTO password_resets (token_hash,user_id,expires_at) VALUES (?,?,?)")'
            '->execute([hash("sha256","tok-good"),$uid,gmdate("Y-m-d H:i:s",time()+600)]);'
            '$p->prepare("INSERT INTO password_resets (token_hash,user_id,expires_at) VALUES (?,?,?)")'
            '->execute([hash("sha256","tok-old"),$uid,gmdate("Y-m-d H:i:s",time()-600)]);'
        ) % ROOT
        subprocess.run(["php", "-r", mk], env=env, check=True)
        s, _ = call("POST", "/api/password/reset", None, {"token": "tok-old", "new": "brandnewpass1"})
        check(f"קישור שפג תוקפו נדחה ({s})", s == 400)
        s, _ = call("POST", "/api/password/reset", None, {"token": "tok-good", "new": "short"})
        check(f"סיסמה קצרה באיפוס נדחית ({s})", s == 400)
        s, _ = call("GET", "/api/me", B)
        check(f"לפני האיפוס המכשיר של ב' מחובר ({s})", s == 200)
        s, _ = call("POST", "/api/password/reset", None, {"token": "tok-good", "new": "brandnewpass1"})
        check(f"איפוס עם קישור תקף עובד ({s})", s == 200)
        check("הסיסמה החדשה נכנסת", login("b@t.t", "brandnewpass1") is not None)
        check("הסיסמה הישנה לא נכנסת", login("b@t.t", "clientpass1") is None)
        s, _ = call("GET", "/api/me", B)
        check(f"אחרי האיפוס המכשיר הישן נותק ({s})", s == 401)
        s, _ = call("POST", "/api/password/reset", None, {"token": "tok-good", "new": "another-pass-2"})
        check(f"אותו קישור לא עובד פעמיים ({s})", s == 400)

        print("\nיג. המנהלת מנפיקה קוד כניסה חדש")
        s, b = call("GET", "/api/users", admin)
        uid_a = [u["id"] for u in jget(b).get("users", []) if u["email"] == "a@t.t"][0]
        s, _ = call("POST", f"/api/users/{uid_a}/reset", A)
        check(f"לקוח לא יכול לאפס משתמש ({s})", s == 403)
        s, _ = call("POST", f"/api/users/{uid_a}/reset", staff)
        check(f"איש צוות לא יכול לאפס משתמש ({s})", s == 403)
        s, b = call("POST", f"/api/users/{uid_a}/reset", admin)
        code = jget(b).get("user", {}).get("access_code")
        check(f"המנהלת מקבלת קוד חדש ({s})", s == 200 and code)
        check("הקוד החדש משמש להתחברות", login("a@t.t", code) is not None)
        check("הסיסמה הקודמת כבר לא נכנסת", login("a@t.t", "newpassword1") is None)
        s, _ = call("POST", "/api/users/99999/reset", admin)
        check(f"איפוס משתמש שלא קיים ({s})", s == 404)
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
