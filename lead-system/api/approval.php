<?php
/**
 * אישור שליחה מתועד לכל רשימה (שלב 4).
 * המערכת שולחת מייל רק לליד שקטי אישרה במפורש (send_ok) — לא דגל כללי.
 * כל אישור נרשם כאצווה: מי אישר, מתי, וכמה לידים.
 */
declare(strict_types=1);

require_once __DIR__ . '/helpers.php';

/** תנאי SQL אחד ל"ליד שמוכן להישלח" — אותו תנאי שהשולח (mailer) בודק. */
const SEND_READY_SQL = "l.status = 'new' AND l.agent_id IS NOT NULL AND l.email IS NOT NULL AND l.email <> ''
    AND l.draft IS NOT NULL AND l.draft <> '' AND l.subject IS NOT NULL AND l.subject <> ''
    AND NOT EXISTS (SELECT 1 FROM suppressions s WHERE LOWER(s.email) = LOWER(l.email))
    AND NOT EXISTS (SELECT 1 FROM leads o WHERE LOWER(o.email) = LOWER(l.email) AND o.id <> l.id AND o.status <> 'new')";

function send_count(string $where): int
{
    return (int) db()->query("SELECT COUNT(*) FROM leads l WHERE $where")->fetchColumn();
}

/** רשימה לאישור + מונים. view: ready (מחכים לאישור) | approved (אושרו וממתינים לשליחה) | nodraft (בלי טיוטה). */
function handle_send_queue(): void
{
    require_admin();
    $view = (string) ($_GET['view'] ?? 'ready');
    $limit = max(1, min(50, (int) ($_GET['limit'] ?? 20)));
    $offset = max(0, (int) ($_GET['offset'] ?? 0));
    $ready = SEND_READY_SQL;
    $where = match ($view) {
        'approved' => "$ready AND l.send_ok IS NOT NULL",
        'nodraft'  => "l.status = 'new' AND l.agent_id IS NOT NULL AND l.email IS NOT NULL AND l.email <> ''
                       AND (l.draft IS NULL OR l.draft = '') AND COALESCE(l.notes,'') NOT LIKE '%בחיפוש ברשת%'",
        default    => "$ready AND l.send_ok IS NULL",
    };
    $rows = db()->query(
        "SELECT l.id, l.company, l.email, l.sector, l.city, l.subject, l.draft, l.send_ok, l.send_batch
           FROM leads l WHERE $where ORDER BY l.id ASC LIMIT $limit OFFSET $offset"
    )->fetchAll();
    $cfg = mail_cfg_safe();
    json_out([
        'leads'  => $rows,
        'counts' => [
            'ready'    => send_count("$ready AND l.send_ok IS NULL"),
            'approved' => send_count("$ready AND l.send_ok IS NOT NULL"),
            'nodraft'  => send_count("l.status = 'new' AND l.agent_id IS NOT NULL AND l.email IS NOT NULL AND l.email <> ''
                          AND (l.draft IS NULL OR l.draft = '') AND COALESCE(l.notes,'') NOT LIKE '%בחיפוש ברשת%'"),
        ],
        'mailbox_connected' => $cfg['connected'],
        'daily_cap'         => $cfg['cap'],
        'paused'            => $cfg['paused'],
    ]);
}

function mail_cfg_safe(): array
{
    require_once __DIR__ . '/mailer.php';
    $c = mail_cfg();
    return ['connected' => mail_ready(), 'cap' => $c['cap'], 'paused' => getenv('SEND_PAUSED') === '1'];
}

/** מכינה טיוטה (מההצעה של הסוכן שמצא את הליד) ללידים שאין להם — עד 100 בכל לחיצה. */
function handle_send_prepare(): void
{
    require_admin();
    require_once __DIR__ . '/hunter.php';
    $pdo = db();
    $rows = $pdo->query(
        "SELECT * FROM leads WHERE status = 'new' AND agent_id IS NOT NULL AND email IS NOT NULL AND email <> ''
            AND (draft IS NULL OR draft = '') AND COALESCE(notes,'') NOT LIKE '%בחיפוש ברשת%'
          ORDER BY id ASC LIMIT 100"
    )->fetchAll();
    $agents = [];
    $done = 0;
    $skipped = 0;
    foreach ($rows as $l) {
        $aid = (int) $l['agent_id'];
        if (!isset($agents[$aid])) {
            $st = $pdo->prepare('SELECT * FROM agents WHERE id = ?');
            $st->execute([$aid]);
            $agents[$aid] = $st->fetch() ?: [];
        }
        $offer = $agents[$aid] ? hunt_pick_offer(hunt_offers($agents[$aid]), (string) $l['sector']) : null;
        if (!$offer) {
            $skipped++;
            continue;
        }
        $lead = ['company' => $l['company'], 'sector' => $l['sector'], 'city' => $l['city'] ?? '', 'website' => $l['website'] ?? '', 'about' => ''];
        $subject = hunt_tidy(hunt_fill((string) ($offer['subject'] ?? ''), $lead));
        $draft = hunt_tidy(hunt_fill((string) $offer['text'], $lead));
        if ($draft === '' || $subject === '') {
            $skipped++;
            continue;
        }
        $pdo->prepare('UPDATE leads SET subject = ?, draft = ?, updated_at = ? WHERE id = ?')
            ->execute([$subject, $draft, gmdate('Y-m-d H:i:s'), (int) $l['id']]);
        $done++;
    }
    log_activity(null, null, 'prepare_drafts', "הוכנו $done טיוטות");
    json_out(['ok' => true, 'prepared' => $done, 'skipped' => $skipped]);
}

/** מאשרת שליחה ללידים שנבחרו (רק כאלה שבאמת מוכנים). מתעדת אצווה. */
function handle_send_approve(): void
{
    $u = require_admin();
    $in = body();
    $ids = array_values(array_unique(array_filter(array_map('intval', (array) ($in['ids'] ?? [])), fn ($i) => $i > 0)));
    if (!$ids) {
        json_err('לא נבחרו לידים');
    }
    if (count($ids) > 200) {
        json_err('אפשר לאשר עד 200 לידים בכל פעם');
    }
    $ph = implode(',', array_fill(0, count($ids), '?'));
    $st = db()->prepare("SELECT l.id FROM leads l WHERE l.id IN ($ph) AND " . SEND_READY_SQL . ' AND l.send_ok IS NULL');
    $st->execute($ids);
    $ok = array_map('intval', array_column($st->fetchAll(), 'id'));
    if (!$ok) {
        json_err('אף אחד מהלידים שנבחרו לא מוכן לאישור (אולי כבר אושר או הוסר)', 422);
    }
    $note = mb_substr(trim((string) ($in['note'] ?? '')), 0, 200);
    db()->prepare('INSERT INTO send_batches (approved_by, lead_count, note) VALUES (?,?,?)')->execute([(int) $u['id'], count($ok), $note ?: null]);
    $batch = last_id('send_batches');
    $ph2 = implode(',', array_fill(0, count($ok), '?'));
    db()->prepare("UPDATE leads SET send_ok = ?, send_batch = ? WHERE id IN ($ph2)")->execute(array_merge([gmdate('Y-m-d H:i:s'), $batch], $ok));
    log_activity(null, (int) $u['id'], 'send_approved', "אצווה #$batch · " . count($ok) . ' לידים');
    json_out(['ok' => true, 'batch' => $batch, 'approved' => count($ok), 'skipped' => count($ids) - count($ok)]);
}

/** מבטלת אישור (לפני שליחה) ללידים שנבחרו, או לכל מה שאושר וטרם נשלח. */
function handle_send_revoke(): void
{
    $u = require_admin();
    $in = body();
    $ids = array_values(array_unique(array_filter(array_map('intval', (array) ($in['ids'] ?? [])), fn ($i) => $i > 0)));
    if ($ids) {
        $ph = implode(',', array_fill(0, count($ids), '?'));
        $st = db()->prepare("UPDATE leads SET send_ok = NULL WHERE status = 'new' AND send_ok IS NOT NULL AND id IN ($ph)");
        $st->execute($ids);
    } elseif (!empty($in['all'])) {
        $st = db()->prepare("UPDATE leads SET send_ok = NULL WHERE status = 'new' AND send_ok IS NOT NULL");
        $st->execute();
    } else {
        json_err('לא נבחרו לידים');
    }
    $n = $st->rowCount();
    log_activity(null, (int) $u['id'], 'send_revoked', "בוטל אישור ל-$n לידים");
    json_out(['ok' => true, 'revoked' => $n]);
}
