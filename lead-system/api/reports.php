<?php
/**
 * דוח פעילות לפי טווח תאריכים (יומן) + ייצוא. כל משתמש רואה רק את הנתונים שלו
 * (אותו סינון בעלות כמו מרכז הלידים), מנהלת רואה הכול.
 */

declare(strict_types=1);

require_once __DIR__ . '/helpers.php';
require_once __DIR__ . '/leads.php'; // scope_where()

/** ?from=&to= (תאריכים בשעון ישראל) → גבולות בשעון UTC, כמו שהזמנים נשמרים במסד. */
function report_range(): array
{
    $from = (string) ($_GET['from'] ?? '');
    $to = (string) ($_GET['to'] ?? '');
    $valid = static fn (string $d): bool => preg_match('/^\d{4}-\d{2}-\d{2}$/', $d) === 1
        && checkdate((int) substr($d, 5, 2), (int) substr($d, 8, 2), (int) substr($d, 0, 4));
    if (!$valid($from) || !$valid($to)) {
        json_err('תאריכים לא תקינים');
    }
    if ($from > $to) {
        json_err('תאריך ההתחלה מאוחר מתאריך הסיום');
    }
    if ((strtotime($to) - strtotime($from)) > 366 * 86400) {
        json_err('אפשר לבחור טווח של עד שנה');
    }
    $il = new DateTimeZone('Asia/Jerusalem');
    $utc = new DateTimeZone('UTC');
    $a = (new DateTime("$from 00:00:00", $il))->setTimezone($utc)->format('Y-m-d H:i:s');
    $b = (new DateTime("$to 23:59:59", $il))->setTimezone($utc)->format('Y-m-d H:i:s');
    return [$from, $to, $a, $b];
}

/** זמן UTC מהמסד → שעון ישראל, לתצוגה בקובץ. */
function il_time(?string $utc): string
{
    if (!$utc) {
        return '';
    }
    try {
        return (new DateTime($utc, new DateTimeZone('UTC')))->setTimezone(new DateTimeZone('Asia/Jerusalem'))->format('d.m.Y H:i');
    } catch (Throwable $e) {
        return $utc;
    }
}

function handle_report(): void
{
    $u = require_user();
    [$from, $to, $a, $b] = report_range();
    [$w, $args] = scope_where($u);
    $pdo = db();

    $count = static function (string $col, string $extra = '') use ($pdo, $w, $args, $a, $b): int {
        // $col הוא תמיד אחד משלושה שמות קבועים מהקוד, לא קלט
        $st = $pdo->prepare("SELECT COUNT(*) FROM leads WHERE $col >= ? AND $col <= ?$extra$w");
        $st->execute(array_merge([$a, $b], $args));
        return (int) $st->fetchColumn();
    };

    // פעולות שנרשמו ביומן (חזרה, הסרה, בקשת שיחה) — רק של לידים בבעלות המשתמש
    $st = $pdo->prepare(
        "SELECT a.action, COUNT(*) c FROM activity a JOIN leads l ON l.id = a.lead_id
          WHERE a.created_at >= ? AND a.created_at <= ? AND a.action IN ('bounced','removed','callback_request')$w
          GROUP BY a.action"
    );
    $st->execute(array_merge([$a, $b], $args));
    $acts = [];
    foreach ($st->fetchAll() as $r) {
        $acts[$r['action']] = (int) $r['c'];
    }

    $st = $pdo->prepare(
        "SELECT COALESCE(sector, 'ללא תחום') s, COUNT(*) c FROM leads
          WHERE created_at >= ? AND created_at <= ?$w GROUP BY COALESCE(sector, 'ללא תחום') ORDER BY c DESC LIMIT 10"
    );
    $st->execute(array_merge([$a, $b], $args));
    $bySector = array_map(static fn ($r) => ['sector' => $r['s'], 'count' => (int) $r['c']], $st->fetchAll());

    // פילוח יומי (לפי יום בשעון ישראל)
    $days = [];
    for ($t = strtotime($from); $t <= strtotime($to); $t += 86400) {
        $days[date('Y-m-d', $t)] = ['day' => date('Y-m-d', $t), 'found' => 0, 'sent' => 0];
    }
    $bucket = static function (string $col, string $key) use ($pdo, $w, $args, $a, $b, &$days): void {
        $st = $pdo->prepare("SELECT $col FROM leads WHERE $col >= ? AND $col <= ?$w LIMIT 50000");
        $st->execute(array_merge([$a, $b], $args));
        $il = new DateTimeZone('Asia/Jerusalem');
        foreach ($st->fetchAll(PDO::FETCH_COLUMN) as $ts) {
            $d = (new DateTime((string) $ts, new DateTimeZone('UTC')))->setTimezone($il)->format('Y-m-d');
            if (isset($days[$d])) {
                $days[$d][$key]++;
            }
        }
    };
    $bucket('created_at', 'found');
    $bucket('sent_at', 'sent');

    json_out([
        'from'       => $from,
        'to'         => $to,
        'found'      => $count('created_at'),
        'with_email' => $count('created_at', " AND email IS NOT NULL AND email <> ''"),
        'sent'       => $count('sent_at'),
        'replied'    => $count('replied_at'),
        'callback'   => $acts['callback_request'] ?? 0,
        'bounced'    => $acts['bounced'] ?? 0,
        'removed'    => $acts['removed'] ?? 0,
        'by_sector'  => $bySector,
        'by_day'     => array_values($days),
    ]);
}

/** ייצוא CSV של הטווח: kind = found (נמצאו) · sent (נשלחו) · replied (ענו). */
function handle_report_export(): void
{
    $u = require_user();
    [$from, $to, $a, $b] = report_range();
    $kind = (string) ($_GET['kind'] ?? 'found');
    $col = ['found' => 'created_at', 'sent' => 'sent_at', 'replied' => 'replied_at'][$kind] ?? null;
    if ($col === null) {
        json_err('סוג ייצוא לא מוכר');
    }
    [$w, $args] = scope_where($u);
    $st = db()->prepare(
        "SELECT company, sector, city, email, phone, status, created_at, sent_at, replied_at, source_url, notes
           FROM leads WHERE $col >= ? AND $col <= ?$w ORDER BY $col DESC"
    );
    $st->execute(array_merge([$a, $b], $args));
    http_response_code(200);
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="segev-' . $kind . '-' . $from . '_' . $to . '.csv"');
    $out = fopen('php://output', 'w');
    fwrite($out, "\xEF\xBB\xBF"); // כדי שאקסל יציג עברית
    fputcsv($out, ['חברה', 'תחום', 'עיר', 'מייל', 'טלפון', 'סטטוס', 'נמצא', 'נשלח', 'ענה', 'מקור', 'הערות']);
    foreach ($st->fetchAll() as $r) {
        fputcsv($out, array_map('csv_safe', [
            $r['company'], $r['sector'], $r['city'], $r['email'], $r['phone'], $r['status'],
            il_time($r['created_at']), il_time($r['sent_at']), il_time($r['replied_at']), $r['source_url'], $r['notes'],
        ]));
    }
    fclose($out);
    exit;
}
