<?php
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1') { exit(1); }
define('IN_PHPBB', true); $phpbb_root_path = '/var/www/html/'; $phpEx = 'php';
require $phpbb_root_path . 'common.php';
require_once $phpbb_root_path . 'includes/functions_user.php';
$username = $argv[2] ?? '';
if (!preg_match('/^chatqa_[a-f0-9]{8}$/D', $username)) { throw new RuntimeException('Fixture username required'); }
$result = $db->sql_query("SELECT user_id FROM " . USERS_TABLE . " WHERE username_clean='" . $db->sql_escape($username) . "'");
$id = (int) $db->sql_fetchfield('user_id'); $db->sql_freeresult($result);
if (!$id) { throw new RuntimeException('Fixture user missing'); }
$table = $table_prefix . 'dnd_forge_configs';
if ($argv[1] === 'limit')
{
    $result = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $table . ' WHERE user_id=' . $id);
    $count = (int) $db->sql_fetchfield('total'); $db->sql_freeresult($result);
    for ($n = $count; $n < 50; $n++)
    {
        $data = ['version' => 1, 'name' => 'Limit fixture ' . $n, 'forge_query' => 'equipment=longsword',
            'visual' => ['model' => 'longsword', 'effects' => [], 'intensity' => 0, 'duration' => 4]];
        $db->sql_query('INSERT INTO ' . $table . ' ' . $db->sql_build_array('INSERT', [
            'user_id' => $id, 'name' => $data['name'], 'configuration' => json_encode($data),
            'revision' => 1, 'created_at' => time(), 'updated_at' => time(),
        ]));
    }
}
if ($argv[1] === 'delete_account')
{
    user_delete('remove', $id);
    foreach ([$table, $table_prefix . 'dnd_collections'] as $t)
    {
        $r = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $t . ' WHERE user_id=' . $id);
        if ((int) $db->sql_fetchfield('total')) { throw new RuntimeException('Account cleanup failed'); }
        $db->sql_freeresult($r);
    }
    echo json_encode(['account_cleanup' => true]) . "\n"; exit;
}
$result = $db->sql_query('SELECT forge_id, name, revision, configuration FROM ' . $table . ' WHERE user_id=' . $id . ' ORDER BY forge_id');
$rows = $db->sql_fetchrowset($result); $db->sql_freeresult($result);
echo json_encode(['count' => count($rows), 'rows' => $argv[1] === 'read' ? $rows : []]) . "\n";
