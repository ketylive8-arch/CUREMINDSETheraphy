<?php
/** Leads: stats, list, bounces, per-lead actions, activity feed, users. */

declare(strict_types=1);

require_once __DIR__ . '/helpers.php';

/**
 * Deny by default: ONLY an admin sees the whole pool. Every other role (client, agent, or any
 * role added later) sees only records it owns. Previously only "client" was restricted, so any
 * other role could read every customer's leads.
 */
function scope_where(array $u): array
{
    if (($u['role'] ?? '') === 'admin') {
        return ['', []];
    }
    return [' AND owner_user_id = ?', [(int) $u['id']]];
}

/** Dashboard counts by status. */
function handle_stats(): void
{
    $u = require_user();
    [$w, $args] = scope_where($u);
    $st = db()->prepare("SELECT status, COUNT(*) c FROM leads WHERE 1=1$w GROUP BY status");
    $st->execute($args);
    $rows = $st->fetchAll();
    $by = [];
    foreach ($rows as $r) {
        $by[$r['status']] = (int) $r['c'];
    }
    $tot = db()->prepare("SELECT COUNT(*) c FROM leads WHERE 1=1$w");
    $tot->execute($args);
    $total = (int) $tot->fetch()['c'];
    json_out([
        'total'    => $total,
        'new'      => $by['new']      ?? 0,
        'sent'     => $by['sent']     ?? 0,
        'bounced'  => $by['bounced']  ?? 0,
        'no_reply' => $by['no_reply'] ?? 0,
        'replied'  => $by['replied']  ?? 0,
        'removed'  => $by['removed']  ?? 0,
    ]);
}

/** List leads, optional ?status= and ?q= search. */
function handle_leads(): void
{
    $u = require_user();
    $status = $_GET['status'] ?? '';
    $q = trim((string) ($_GET['q'] ?? ''));
    [$scopeW, $args] = scope_where($u);
    $sql = "SELECT * FROM leads WHERE 1=1$scopeW";
    if ($status !== '' && $status !== 'all') {
        $sql .= ' AND status = ?';
        $args[] = $status;
    }
    if ($q !== '') {
        $sql .= ' AND (company LIKE ? OR email LIKE ? OR sector LIKE ?)';
        $like = "%$q%";
        array_push($args, $like, $like, $like);
    }
    // עימוד: ברירת מחדל 50 בעמוד (עד 200); total = כמה יש בסך הכול לסינון הזה.
    $cnt = db()->prepare(str_replace('SELECT *', 'SELECT COUNT(*)', $sql));
    $cnt->execute($args);
    $total = (int) $cnt->fetchColumn();
    $limit = max(1, min(200, (int) ($_GET['limit'] ?? 50)));
    $offset = max(0, (int) ($_GET['offset'] ?? 0));
    $sql .= " ORDER BY updated_at DESC, id DESC LIMIT $limit OFFSET $offset";
    $st = db()->prepare($sql);
    $st->execute($args);
    json_out(['leads' => $st->fetchAll(), 'total' => $total, 'limit' => $limit, 'offset' => $offset]);
}

/** Add a lead manually (a lead Kety found herself — e.g. from Facebook).
 * A client's lead is owned by them; an admin's goes to the shared pool. */
function handle_create_lead(): void
{
    $u = require_user();
    $in = body();
    $company = trim((string) ($in['company'] ?? ''));
    if ($company === '') {
        json_err('צריך לפחות שם עסק / ליד');
    }
    $email = strtolower(trim((string) ($in['email'] ?? '')));
    if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) {
        json_err('כתובת מייל לא תקינה');
    }
    // Never add a suppressed (removed/opt-out/bounced) address.
    if ($email !== '') {
        $sup = db()->prepare('SELECT 1 FROM suppressions WHERE lower(email) = ?');
        $sup->execute([$email]);
        if ($sup->fetch()) {
            json_err('הכתובת הזו ברשימת ההסרה — אי אפשר להוסיף אותה', 422);
        }
    }
    $linkedin = trim((string) ($in['linkedin'] ?? ''));
    if ($linkedin !== '' && !preg_match('#^https?://#i', $linkedin)) {
        $linkedin = 'https://' . $linkedin; // tolerate a pasted bare URL
    }
    // a lead added by anyone except an admin belongs to that user; an admin's goes to the shared pool
    $ownerId = (($u['role'] ?? '') === 'admin') ? null : (int) $u['id'];
    db()->prepare(
        'INSERT INTO leads (owner_user_id, company, contact, role, linkedin, email, phone, sector, city, notes, source_url, status)
         VALUES (?,?,?,?,?,?,?,?,?,?,?,?)'
    )->execute([
        $ownerId,
        $company,
        trim((string) ($in['contact'] ?? '')) ?: null,
        trim((string) ($in['role'] ?? '')) ?: null,
        $linkedin ?: null,
        $email ?: null,
        trim((string) ($in['phone'] ?? '')) ?: null,
        trim((string) ($in['sector'] ?? '')) ?: null,
        trim((string) ($in['city'] ?? '')) ?: null,
        trim((string) ($in['notes'] ?? '')) ?: null,
        trim((string) ($in['source_url'] ?? '')) ?: null,
        'new',
    ]);
    $id = last_id('leads');
    log_activity($id, (int) $u['id'], 'add_lead', $company);
    json_out(['ok' => true, 'id' => $id], 201);
}

/** Bounced list with reasons (רשימת מיילים שחזרו). */
function handle_bounces(): void
{
    $u = require_user();
    [$w, $args] = scope_where($u);
    $st = db()->prepare("SELECT * FROM leads WHERE status = 'bounced'$w ORDER BY updated_at DESC");
    $st->execute($args);
    json_out(['bounces' => $st->fetchAll()]);
}

/** Download the (scoped) leads as a CSV file that Excel opens directly. */
function handle_export(): void
{
    $u = require_user();
    // Export honours the same status + search filter as the on-screen list, so
    // "export" downloads exactly what the user is looking at (e.g. only the
    // leads that have not been sent yet) — one aggregated list, not the whole pool.
    $status = $_GET['status'] ?? '';
    $q = trim((string) ($_GET['q'] ?? ''));
    [$w, $args] = scope_where($u);
    $sql = "SELECT company, contact, role, linkedin, email, phone, sector, city, status, bounce_reason, sent_at, replied_at, notes
            FROM leads WHERE 1=1$w";
    if ($status !== '' && $status !== 'all') {
        $sql .= ' AND status = ?';
        $args[] = $status;
    }
    if ($q !== '') {
        $sql .= ' AND (company LIKE ? OR email LIKE ? OR sector LIKE ?)';
        $like = "%$q%";
        array_push($args, $like, $like, $like);
    }
    $sql .= ' ORDER BY company';
    $st = db()->prepare($sql);
    $st->execute($args);
    $headers = ['חברה', 'איש קשר', 'תפקיד', 'לינקדאין', 'מייל', 'טלפון', 'תחום', 'עיר', 'סטטוס', 'סיבת חזרה', 'נשלח', 'ענה', 'הערות'];
    http_response_code(200);
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="segev-leads-' . date('Y-m-d') . '.csv"');
    $out = fopen('php://output', 'w');
    fwrite($out, "\xEF\xBB\xBF"); // UTF-8 BOM so Excel shows Hebrew correctly
    fputcsv($out, $headers);
    foreach ($st->fetchAll() as $r) {
        fputcsv($out, array_map('csv_safe', array_values($r)));
    }
    fclose($out);
    exit;
}

/**
 * Fetch a lead the current user is allowed to act on. A client may only reach
 * their own leads (owner_user_id = their id); an admin reaches the whole pool.
 * This enforces object-level authorization — without it a logged-in client
 * could read/modify another tenant's lead by guessing its id (IDOR).
 */
function find_lead(int $id, array $u): array
{
    [$w, $args] = scope_where($u);
    $st = db()->prepare("SELECT * FROM leads WHERE id = ?$w");
    $st->execute(array_merge([$id], $args));
    $lead = $st->fetch();
    if (!$lead) {
        json_err('ליד לא נמצא', 404);
    }
    return $lead;
}

function touch_lead(int $id, array $fields): void
{
    $fields['updated_at'] = date('Y-m-d H:i:s');
    $sets = implode(', ', array_map(fn ($k) => "$k = ?", array_keys($fields)));
    $args = array_values($fields);
    $args[] = $id;
    $st = db()->prepare("UPDATE leads SET $sets WHERE id = ?");
    $st->execute($args);
}

/**
 * Re-find a real address for a bounced/unknown lead.
 * Marks the lead as being re-researched and logs it. The actual web lookup is
 * performed by the daily agent / a background job (documented in SPEC); the
 * system never invents an address — a human-verified address is required
 * before the status returns to 'new' and becomes sendable again.
 */
function handle_refind(int $id): void
{
    $u = require_user();
    $lead = find_lead($id, $u);
    touch_lead($id, ['status' => 'refinding', 'notes' => trim(($lead['notes'] ?? '') . "\n[איתור מייל מחדש התחיל]")]);
    log_activity($id, (int) $u['id'], 'refind', $lead['company']);
    json_out(['ok' => true, 'status' => 'refinding']);
}

/** Save a verified new address for a lead and make it sendable again. */
function handle_set_email(int $id): void
{
    $u = require_user();
    $lead = find_lead($id, $u);
    $email = strtolower(trim((string) (body()['email'] ?? '')));
    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
        json_err('כתובת מייל לא תקינה');
    }
    // Never allow a suppressed (removed / opt-out / bounced) address back in.
    $sup = db()->prepare('SELECT 1 FROM suppressions WHERE lower(email) = ?');
    $sup->execute([$email]);
    if ($sup->fetch()) {
        json_err('הכתובת הזו ברשימת ההסרה — אי אפשר לפנות אליה שוב', 422);
    }
    touch_lead($id, ['email' => $email, 'status' => 'new', 'bounce_reason' => null]);
    log_activity($id, (int) $u['id'], 'set_email', "$lead[company] → $email");
    json_out(['ok' => true, 'email' => $email, 'status' => 'new']);
}

/**
 * Queue a (re)send. If no sending source is configured the system refuses to
 * pretend — it marks the lead 'queued' and tells the UI there is no live
 * sending channel yet. Real sending happens through the mailer once SMTP
 * credentials for segevmkg are set, and only after human approval.
 */
function handle_resend(int $id): void
{
    $u = require_user();
    $lead = find_lead($id, $u);
    if (!filter_var($lead['email'] ?? '', FILTER_VALIDATE_EMAIL)) {
        json_err('אין כתובת מייל תקינה לליד הזה — צריך קודם לאתר כתובת', 422);
    }
    $cfg = require __DIR__ . '/config.php';
    $canSend = $cfg['smtp_host'] !== '' && $cfg['smtp_user'] !== '';
    touch_lead($id, ['status' => 'queued']);
    log_activity($id, (int) $u['id'], 'queue_resend', $lead['company']);
    json_out([
        'ok'        => true,
        'status'    => 'queued',
        'can_send'  => $canSend,
        'message'   => $canSend
            ? 'נכנס לתור השליחה'
            : 'נכנס לתור — אך עדיין אין מקור שליחה מוגדר (SMTP). ברגע שתגדירי, יישלח.',
    ]);
}

/** Generate a final follow-up email draft (דוגמת מייל אחרון) for a no-reply lead. */
function handle_followup(int $id): void
{
    $u = require_user();
    $lead = find_lead($id, $u);
    $cfg = require __DIR__ . '/config.php';
    $company = $lead['company'] ?: 'שלום';
    $subject = 'מייל אחרון מצידי — ' . $company;
    $body = "שלום $company,\n\n"
        . "שלחתי אליכם לפני כמה ימים ולא קיבלתי תשובה — אני מניחה שהתקופה עמוסה, ולגמרי בסדר.\n\n"
        . "זה המייל האחרון שלי בנושא, רק כדי לוודא שלא נפל בין הכיסאות: אני מתקינה לעסקים "
        . "סוכן AI שעובד 24/7 — עונה לכל פנייה תוך שניות, עוקב אחרי כל ליד עד סגירה, "
        . "ומביא כל בוקר דוח קצר אחד של מה שקרה.\n\n"
        . "אם זה לא רלוונטי כרגע — תגידו מילה ואסגור את הנושא. "
        . "אם כן מעניין, ענו \"כן\" ואחזור עם שני מועדים לשיחה קצרה.\n\n"
        . $cfg['signature'] . "\n\n"
        . "להסרה מרשימת התפוצה, השיבו \"הסרה\".";
    touch_lead($id, ['last_followup_at' => date('Y-m-d H:i:s')]);
    log_activity($id, (int) $u['id'], 'followup_draft', $company);
    json_out([
        'ok'      => true,
        'to'      => $lead['email'],
        'subject' => $subject,
        'body'    => $body,
    ]);
}

/** Recent activity feed — every action the system performed. */
function handle_activity(): void
{
    $u = require_user();
    // Anyone except an admin sees only their own activity; an admin sees the whole feed.
    if (($u['role'] ?? '') !== 'admin') {
        $st = db()->prepare(
            "SELECT a.*, l.company FROM activity a
             LEFT JOIN leads l ON l.id = a.lead_id
             WHERE a.user_id = ?
             ORDER BY a.id DESC LIMIT 100"
        );
        $st->execute([(int) $u['id']]);
        $rows = $st->fetchAll();
    } else {
        $rows = db()->query(
            "SELECT a.*, l.company FROM activity a
             LEFT JOIN leads l ON l.id = a.lead_id
             ORDER BY a.id DESC LIMIT 100"
        )->fetchAll();
    }
    json_out(['activity' => $rows]);
}

/** The current user's client profile (business + desired leads), or null. */
function handle_get_profile(): void
{
    $u = require_user();
    $st = db()->prepare('SELECT * FROM client_profiles WHERE user_id = ?');
    $st->execute([(int) $u['id']]);
    $p = $st->fetch();
    if ($p) {
        $p['target_sectors'] = json_decode($p['target_sectors'] ?? '[]', true) ?: [];
    }
    json_out(['profile' => $p ?: null]);
}

/** Save the onboarding answers: business type, desired sectors, regions, goal. */
function handle_set_profile(): void
{
    $u = require_user();
    $in = body();
    $businessName = trim((string) ($in['business_name'] ?? ''));
    $businessType = trim((string) ($in['business_type'] ?? ''));
    $sectors = is_array($in['target_sectors'] ?? null) ? $in['target_sectors'] : [];
    $regions = trim((string) ($in['regions'] ?? ''));
    $goal = trim((string) ($in['goal'] ?? ''));
    $wantsText = trim((string) ($in['wants_text'] ?? ''));
    $agentInstructions = trim((string) ($in['agent_instructions'] ?? ''));
    // Daily leads schedule — a time like "08:00" and whether it's on.
    $dailyTime = trim((string) ($in['daily_time'] ?? ''));
    if ($dailyTime !== '' && !preg_match('/^([01]\d|2[0-3]):[0-5]\d$/', $dailyTime)) {
        $dailyTime = '';
    }
    $dailyEnabled = !empty($in['daily_enabled']) && $dailyTime !== '' ? 1 : 0;
    if ($businessType === '') {
        json_err('צריך לבחור סוג עסק');
    }
    $sectorsJson = json_encode(array_values($sectors), JSON_UNESCAPED_UNICODE);
    $uid = (int) $u['id'];
    $exists = db()->prepare('SELECT business_name FROM client_profiles WHERE user_id = ?');
    $exists->execute([$uid]);
    $existing = $exists->fetch();
    if ($existing) {
        // Keep the name entered at registration if onboarding left it blank.
        if ($businessName === '') {
            $businessName = (string) ($existing['business_name'] ?? '');
        }
        db()->prepare(
            'UPDATE client_profiles SET business_name=?, business_type=?, target_sectors=?, regions=?, goal=?, wants_text=?, agent_instructions=?, daily_time=?, daily_enabled=?, status=\'active\' WHERE user_id=?'
        )->execute([$businessName, $businessType, $sectorsJson, $regions, $goal, $wantsText, $agentInstructions, $dailyTime ?: null, $dailyEnabled, $uid]);
    } else {
        db()->prepare(
            'INSERT INTO client_profiles (user_id, business_name, business_type, target_sectors, regions, goal, wants_text, agent_instructions, daily_time, daily_enabled) VALUES (?,?,?,?,?,?,?,?,?,?)'
        )->execute([$uid, $businessName, $businessType, $sectorsJson, $regions, $goal, $wantsText, $agentInstructions, $dailyTime ?: null, $dailyEnabled]);
    }
    log_activity(null, $uid, 'onboarding', "$businessType · " . implode(',', $sectors));
    json_out(['ok' => true]);
}

function handle_users(): void
{
    require_admin();
    $rows = db()->query(
        'SELECT id, name, email, role, status, access_code, created_at FROM users ORDER BY id'
    )->fetchAll();
    json_out(['users' => $rows]);
}
