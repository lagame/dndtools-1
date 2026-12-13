<?php
// Private local QA only. Never copy this helper to production.
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1') exit(1);
define('IN_PHPBB', true);
$phpbb_root_path = '/var/www/html/';
$phpEx = 'php';
require $phpbb_root_path . 'common.php';
$data = json_decode(stream_get_contents(STDIN), true, 512, JSON_THROW_ON_ERROR);
$action = $data['action'];
$table = $table_prefix . 'dnd_news_comments';
$reactions = $table_prefix . 'dnd_news_reactions';
$id = (int) ($data['news_id'] ?? 0);
if ($action === 'owner_session')
{
    $sid = $data['sid'];
    if (!preg_match('/^[a-f0-9]{32}$/', $sid)) throw new RuntimeException('Invalid QA session');
    $result = $db->sql_query("SELECT user_id FROM " . USERS_TABLE . " WHERE username_clean='ronassic' AND user_type=" . USER_FOUNDER);
    $owner = (int) $db->sql_fetchfield('user_id');
    $db->sql_freeresult($result);
    if (!$owner) throw new RuntimeException('Missing local owner');
    $db->sql_query('UPDATE ' . SESSIONS_TABLE . ' SET session_user_id=' . $owner . " WHERE session_id='" . $db->sql_escape($sid) . "' AND session_user_id=" . ANONYMOUS);
    echo json_encode(['owner_id' => $owner]);
}
elseif ($action === 'delete_session')
{
    if (!preg_match('/^[a-f0-9]{32}$/', $data['sid'])) exit(1);
    $db->sql_query('DELETE FROM ' . SESSIONS_TABLE . " WHERE session_id='" . $db->sql_escape($data['sid']) . "'");
}
elseif (in_array($action, ['age', 'seed', 'clear', 'counts'], true))
{
    if ($id < 1) throw new RuntimeException('Missing QA news');
    // The caller must supply a temporary chatqa_ account even for cleanup.
    if (!preg_match('/^chatqa_[a-f0-9]{8}$/', $data['username'] ?? '')) exit(1);
    $result = $db->sql_query("SELECT user_id FROM " . USERS_TABLE . " WHERE username_clean='" . $db->sql_escape($data['username']) . "'");
    $uid = (int) $db->sql_fetchfield('user_id');
    $db->sql_freeresult($result);
    if (!$uid) throw new RuntimeException('Missing QA account');
    if ($action === 'age') $db->sql_query('UPDATE ' . $table . ' SET created_at=' . (time() - 30) . ' WHERE news_id=' . $id . ' AND user_id=' . $uid);
    elseif ($action === 'clear')
    {
        $db->sql_query('DELETE FROM ' . $table . ' WHERE news_id=' . $id);
        $db->sql_query('DELETE FROM ' . $reactions . ' WHERE news_id=' . $id);
    }
    elseif ($action === 'seed')
    {
        for ($i = 0; $i < 12; $i++) $db->sql_query('INSERT INTO ' . $table . ' ' . $db->sql_build_array('INSERT', [
            'news_id' => $id, 'user_id' => $uid, 'message' => 'QA pagination comment ' . $i,
            'status' => 1, 'created_at' => time() - 60 - $i, 'updated_at' => time() - 60 - $i,
            'submission_key' => bin2hex(random_bytes(16)),
        ]));
    }
    else
    {
        $result = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $table . ' WHERE news_id=' . $id);
        echo json_encode(['comments' => (int) $db->sql_fetchfield('total')]);
        $db->sql_freeresult($result);
    }
}
else throw new RuntimeException('Unknown QA action');
