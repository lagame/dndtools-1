<?php
// Disposable cloned lab only: adapt the clone's canonical URL, never the source volume.
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1' || getenv('FORGE_DISPOSABLE_QA') !== '1') { exit(1); }
define('IN_PHPBB', true); $phpbb_root_path = '/var/www/html/'; $phpEx = 'php';
require $phpbb_root_path . 'common.php';
foreach (['server_name' => '127.0.0.1', 'server_port' => 18776, 'server_protocol' => 'http://',
    'force_server_vars' => 1, 'cookie_secure' => 0, 'cookie_domain' => '', 'cookie_path' => '/',
    'email_enable' => 0] as $key => $value) { $config->set($key, $value); }
$cache->purge(); echo "Disposable URL and mail isolation configured.\n";
