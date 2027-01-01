<?php
/** Authentication: login, logout, current user, invite (access codes). */

declare(strict_types=1);

require_once __DIR__ . '/helpers.php';

/** Rate limit: max 8 failed attempts per email in the last 15 minutes. */
function login_rate_limited(string $email): bool
{
    $st = db()->prepare(
        "SELECT COUNT(*) c FROM login_attempts
         WHERE email = ? AND ok = 0 AND created_at > ?"
    );
    $st->execute([$email, date('Y-m-d H:i:s', time() - 15 * 60)]);
    return (int) $st->fetch()['c'] >= 8;
}

function record_attempt(string $email, bool $ok): void
{
    $st = db()->prepare('INSERT INTO login_attempts (email, ip, ok) VALUES (?,?,?)');
    $st->execute([$email, client_ip(), $ok ? 1 : 0]);
}

function handle_login(): void
{
    $in = body();
    $email = strtolower(trim((string) ($in['email'] ?? '')));
    $password = (string) ($in['password'] ?? '');
    if ($email === '' || $password === '') {
        json_err('חסרים אימייל או סיסמה');
    }
    if (login_rate_limited($email)) {
        json_err('יותר מדי ניסיונות. נסי שוב בעוד 15 דקות.', 429);
    }
    $st = db()->prepare('SELECT * FROM users WHERE email = ? AND status = \'active\'');
    $st->execute([$email]);
    $user = $st->fetch();
    if (!$user || !password_verify($password, $user['password_hash'])) {
        record_attempt($email, false);
        json_err('אימייל או סיסמה שגויים', 401);
    }
    record_attempt($email, true);
    $cfg = require __DIR__ . '/config.php';
    $token = random_token();
    $exp = date('Y-m-d H:i:s', time() + (int) $cfg['session_ttl']);
    $st = db()->prepare('INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)');
    $st->execute([$token, $user['id'], $exp]);
    log_activity(null, (int) $user['id'], 'login', $email);
    json_out([
        'token' => $token,
        'user'  => public_user($user),
    ]);
}

/** Self-registration for a new client. Creates the account and logs them in. */
function handle_register(): void
{
    $pdo = db(); // loads the settings (env) first
    // Emergency brake on mass sign-ups (bots / abuse): at most N new customers per hour, platform-wide.
    $max = max(1, (int) (env('REGISTER_MAX_PER_HOUR', '30') ?: 30));
    $recent = $pdo->prepare("SELECT COUNT(*) FROM users WHERE role = 'client' AND created_at >= ?");
    $recent->execute([gmdate('Y-m-d H:i:s', time() - 3600)]);
    if ((int) $recent->fetchColumn() >= $max) {
        json_err('יש כרגע יותר מדי הרשמות. נסי שוב בעוד שעה, או כתבי לנו.', 429);
    }
    $in = body();
    $name = trim((string) ($in['name'] ?? ''));
    $email = strtolower(trim((string) ($in['email'] ?? '')));
    $password = (string) ($in['password'] ?? '');
    $businessName = trim((string) ($in['business_name'] ?? ''));
    if ($name === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
        json_err('שם או אימייל לא תקינים');
    }
    if (strlen($password) < 8) {
        json_err('הסיסמה צריכה לפחות 8 תווים');
    }
    $hash = password_hash($password, PASSWORD_BCRYPT);
    try {
        $st = db()->prepare(
            'INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)'
        );
        $st->execute([$name, $email, $hash, 'client']);
    } catch (PDOException $e) {
        json_err('האימייל כבר רשום — נסי להתחבר', 409);
    }
    $userId = last_id('users');
    if ($businessName !== '') {
        $p = db()->prepare('INSERT INTO client_profiles (user_id, business_name) VALUES (?, ?)');
        $p->execute([$userId, $businessName]);
    }
    $cfg = require __DIR__ . '/config.php';
    $token = random_token();
    $exp = date('Y-m-d H:i:s', time() + (int) $cfg['session_ttl']);
    db()->prepare('INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)')
        ->execute([$token, $userId, $exp]);
    log_activity(null, $userId, 'register', $email);
    $st = db()->prepare('SELECT * FROM users WHERE id = ?');
    $st->execute([$userId]);
    json_out(['token' => $token, 'user' => public_user($st->fetch())], 201);
}

function handle_logout(): void
{
    $token = bearer_token();
    if ($token) {
        $st = db()->prepare('DELETE FROM sessions WHERE token = ?');
        $st->execute([$token]);
    }
    json_out(['ok' => true]);
}

function handle_me(): void
{
    $u = require_user();
    json_out(['user' => public_user($u)]);
}

/** Admin creates a new user and issues an access code (חיבור יוזרים עם קוד). */
function handle_create_user(): void
{
    require_admin();
    $in = body();
    $name = trim((string) ($in['name'] ?? ''));
    $email = strtolower(trim((string) ($in['email'] ?? '')));
    $role = ($in['role'] ?? 'agent') === 'admin' ? 'admin' : 'agent';
    if ($name === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
        json_err('שם או אימייל לא תקינים');
    }
    $code = strtoupper(substr(random_token(6), 0, 8));
    // The access code doubles as the initial password (the user changes it later).
    $hash = password_hash($code, PASSWORD_BCRYPT);
    try {
        $st = db()->prepare(
            'INSERT INTO users (name, email, password_hash, role, access_code) VALUES (?,?,?,?,?)'
        );
        $st->execute([$name, $email, $hash, $role, $code]);
    } catch (PDOException $e) {
        json_err('האימייל כבר קיים במערכת', 409);
    }
    log_activity(null, null, 'create_user', $email);
    json_out([
        'ok'   => true,
        'user' => ['name' => $name, 'email' => $email, 'role' => $role, 'access_code' => $code],
    ], 201);
}

/** Change the signed-in user's own password. Other sessions are signed out. */
function handle_change_password(): void
{
    $u = require_user();
    if (($u['via'] ?? '') === 'api_key') {
        json_err('אי אפשר להחליף סיסמה דרך מפתח API', 403);
    }
    $in = body();
    $current = (string) ($in['current'] ?? '');
    $new = (string) ($in['new'] ?? '');
    $email = (string) $u['email'];
    if (login_rate_limited($email)) {
        json_err('יותר מדי ניסיונות. נסי שוב בעוד 15 דקות.', 429);
    }
    $st = db()->prepare('SELECT password_hash FROM users WHERE id = ?');
    $st->execute([(int) $u['id']]);
    if (!password_verify($current, (string) $st->fetchColumn())) {
        record_attempt($email, false);
        json_err('הסיסמה הנוכחית שגויה', 403);
    }
    if (strlen($new) < 8) {
        json_err('הסיסמה החדשה צריכה לפחות 8 תווים');
    }
    if ($new === $current) {
        json_err('הסיסמה החדשה זהה לנוכחית');
    }
    // the one-time access code (shown to the admin) is no longer the password: clear it
    db()->prepare('UPDATE users SET password_hash = ?, access_code = NULL WHERE id = ?')
        ->execute([password_hash($new, PASSWORD_BCRYPT), (int) $u['id']]);
    db()->prepare('DELETE FROM sessions WHERE user_id = ? AND token <> ?')->execute([(int) $u['id'], (string) bearer_token()]);
    log_activity(null, (int) $u['id'], 'change_password', $email);
    json_out(['ok' => true]);
}

/** כתובת האתר לקישורים במיילים. לא נבנית מכותרת Host של הבקשה (מניעת הזרקת קישור). */
function app_url(): string
{
    db();
    return rtrim((string) (env('APP_URL', '') ?: 'https://segev-mkg-leads.onrender.com'), '/');
}

/**
 * "שכחתי סיסמה": שולחת קישור חד-פעמי (שעה) למייל. התשובה זהה תמיד — לא חושפת אם הכתובת רשומה.
 * השליחה מתבצעת מתיבת segevmkg; אם היא עדיין לא מחוברת — מחזירים mail_ready=false והמסך מפנה למנהלת.
 */
function handle_forgot_password(): void
{
    $pdo = db();
    $in = body();
    $email = strtolower(trim((string) ($in['email'] ?? '')));
    require_once __DIR__ . '/mailer.php';
    $ready = mail_ready();
    if (filter_var($email, FILTER_VALIDATE_EMAIL) && $ready) {
        $st = $pdo->prepare("SELECT id, name FROM users WHERE email = ? AND status = 'active'");
        $st->execute([$email]);
        $u = $st->fetch();
        if ($u) {
            $cnt = $pdo->prepare('SELECT COUNT(*) FROM password_resets WHERE user_id = ? AND created_at >= ?');
            $cnt->execute([(int) $u['id'], gmdate('Y-m-d H:i:s', time() - 3600)]);
            if ((int) $cnt->fetchColumn() < 3) { // עד 3 בקשות בשעה לחשבון
                $token = random_token(24);
                $pdo->prepare('INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?,?,?)')
                    ->execute([hash('sha256', $token), (int) $u['id'], gmdate('Y-m-d H:i:s', time() + 3600)]);
                $link = app_url() . '/?reset=' . $token;
                try {
                    smtp_send($email, 'איפוס סיסמה — Segev MKG',
                        "שלום {$u['name']},\n\nביקשת לאפס את הסיסמה. הקישור תקף לשעה אחת:\n$link\n\nאם לא ביקשת — אפשר להתעלם מהמייל, הסיסמה לא תשתנה.");
                    log_activity(null, (int) $u['id'], 'password_reset_sent', $email);
                } catch (Throwable $e) {
                    log_activity(null, (int) $u['id'], 'password_reset_failed', $e->getMessage());
                }
            }
        }
    }
    json_out(['ok' => true, 'mail_ready' => $ready]);
}

/** קובעת סיסמה חדשה מהקישור. הקישור חד-פעמי, וכל המכשירים המחוברים מתנתקים. */
function handle_reset_password(): void
{
    $pdo = db();
    $in = body();
    $token = (string) ($in['token'] ?? '');
    $new = (string) ($in['new'] ?? '');
    if (strlen($new) < 8) {
        json_err('הסיסמה החדשה צריכה לפחות 8 תווים');
    }
    $st = $pdo->prepare('SELECT * FROM password_resets WHERE token_hash = ? AND used = 0 AND expires_at > ?');
    $st->execute([hash('sha256', $token), gmdate('Y-m-d H:i:s')]);
    $r = $st->fetch();
    if ($token === '' || !$r) {
        json_err('הקישור לא תקף או שפג תוקפו. אפשר לבקש קישור חדש.', 400);
    }
    $uid = (int) $r['user_id'];
    $pdo->prepare('UPDATE users SET password_hash = ?, access_code = NULL WHERE id = ?')->execute([password_hash($new, PASSWORD_BCRYPT), $uid]);
    $pdo->prepare('UPDATE password_resets SET used = 1 WHERE user_id = ?')->execute([$uid]);
    $pdo->prepare('DELETE FROM sessions WHERE user_id = ?')->execute([$uid]);
    log_activity(null, $uid, 'password_reset_done', '');
    json_out(['ok' => true]);
}

/** המנהלת מנפיקה קוד כניסה זמני חדש למשתמש (כשאין מייל מחובר, או שהמשתמש נעול בחוץ). */
function handle_admin_reset_user(int $id): void
{
    $a = require_admin();
    $st = db()->prepare('SELECT id, name, email FROM users WHERE id = ?');
    $st->execute([$id]);
    $u = $st->fetch();
    if (!$u) {
        json_err('משתמש לא נמצא', 404);
    }
    if ((int) $u['id'] === (int) $a['id']) {
        json_err('את הסיסמה שלך מחליפים דרך "החשבון שלי"', 400);
    }
    $code = strtoupper(substr(random_token(6), 0, 8));
    db()->prepare('UPDATE users SET password_hash = ?, access_code = ? WHERE id = ?')->execute([password_hash($code, PASSWORD_BCRYPT), $code, $id]);
    db()->prepare('DELETE FROM sessions WHERE user_id = ?')->execute([$id]);
    log_activity(null, (int) $a['id'], 'admin_reset_password', (string) $u['email']);
    json_out(['ok' => true, 'user' => ['name' => $u['name'], 'email' => $u['email'], 'access_code' => $code]]);
}

function public_user(array $u): array
{
    return [
        'id'    => (int) $u['id'],
        'name'  => $u['name'],
        'email' => $u['email'],
        'role'  => $u['role'],
    ];
}
