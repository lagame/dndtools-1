<?php
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1') { exit(1); }
define('IN_PHPBB', true);
$phpbb_root_path = '/var/www/html/'; $phpEx = 'php';
require $phpbb_root_path . 'common.php';
function collections_hash($db, $prefix)
{
    $rows = [];
    foreach (['dnd_collections' => 'collection_id', 'dnd_collection_items' => 'favorite_id'] as $table => $key)
    {
        $result = $db->sql_query('SELECT * FROM ' . $prefix . $table . ' ORDER BY ' . $key);
        $rows[$table] = $db->sql_fetchrowset($result); $db->sql_freeresult($result);
    }
    return hash('sha256', json_encode($rows));
}
$before = collections_hash($db, $table_prefix);
$migration = '\dndtools\discussions\migrations\add_forge_configurations';
$extensions = $phpbb_container->get('ext.manager');
if (($argv[1] ?? '') === 'cycle')
{
    if (getenv('FORGE_DISPOSABLE_QA') !== '1') { throw new RuntimeException('Disposable lab only'); }
    $r = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $table_prefix . 'dnd_forge_configs');
    if ((int) $db->sql_fetchfield('total')) { throw new RuntimeException('Refuse to drop saved configurations'); }
    $db->sql_freeresult($r);
    $migrator = $phpbb_container->get('migrator');
    for ($i = 0; $i < 20 && $migrator->migration_state($migration) !== false; $i++) { $migrator->revert($migration); }
    if ($migrator->migration_state($migration) !== false) { throw new RuntimeException('Revert not complete'); }
}
if ($phpbb_container->get('migrator')->migration_state($migration) === false)
{
    $extensions->disable('dndtools/discussions'); $extensions->enable('dndtools/discussions');
}
$after = collections_hash($db, $table_prefix);
if ($before !== $after) { throw new RuntimeException('Collections changed during migration'); }
$result = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $table_prefix . 'dnd_forge_configs');
$count = (int) $db->sql_fetchfield('total'); $db->sql_freeresult($result);
$cache->purge();
echo json_encode(['collections_preserved' => true, 'collections_sha256' => $after,
    'migration_complete' => $phpbb_container->get('migrator')->migration_state($migration) !== false,
    'forge_rows' => $count, 'cycle' => ($argv[1] ?? '') === 'cycle']) . "\n";
