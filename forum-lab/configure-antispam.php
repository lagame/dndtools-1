<?php
// Preview by default. Apply only after backing up the forum database.
if (PHP_SAPI !== 'cli') exit(1);
define('IN_PHPBB', true);
$phpbb_root_path = '/var/www/html/';
$phpEx = 'php';
require $phpbb_root_path . 'common.php';

$questions = [
    'pt_br' => [
        ['Na sequência mago, dado, dragão, escreva apenas a palavra do meio.', 'dado'],
        ['Na sequência espada, escudo, poção, escreva apenas a primeira palavra.', 'espada'],
    ],
    'en' => [
        ['In the sequence wizard, dice, dragon, enter only the middle word.', 'dice'],
        ['In the sequence sword, shield, potion, enter only the first word.', 'sword'],
    ],
];
$plan = [
    'captcha_plugin' => 'core.captcha.plugins.qa',
    'enable_confirm' => 1,
    'max_reg_attempts' => 5,
    'flood_interval' => max(15, (int) $config['flood_interval']),
];
if (!in_array('--apply', $argv, true))
{
    echo json_encode(['mode' => 'preview', 'config' => $plan,
        'languages' => array_keys($questions), 'post_approval_unchanged' => true]) . "\n";
    exit;
}
$captcha = $phpbb_container->get('captcha.factory')->get_instance('core.captcha.plugins.qa');
if (!$captcha->is_installed()) $captcha->install();
$db->sql_transaction('begin');
try
{
    foreach ($questions as $language => $items)
    {
        $r = $db->sql_query("SELECT lang_id FROM " . LANG_TABLE . " WHERE lang_iso='" . $db->sql_escape($language) . "'");
        $lang_id = (int) $db->sql_fetchfield('lang_id');
        $db->sql_freeresult($r);
        if (!$lang_id) throw new RuntimeException('Required language is not installed: ' . $language);
        foreach ($items as [$question, $answer])
        {
            $r = $db->sql_query('SELECT question_id FROM ' . $table_prefix . "captcha_questions WHERE lang_iso='" . $db->sql_escape($language) . "' AND question_text='" . $db->sql_escape($question) . "'");
            $existing = $db->sql_fetchrow($r);
            $db->sql_freeresult($r);
            if (!$existing) $captcha->acp_add_question([
                'lang_iso' => $language, 'strict' => false,
                'question_text' => $question, 'answers' => [$answer],
            ]);
        }
    }
    foreach ($plan as $key => $value) $config->set($key, $value);
    $db->sql_transaction('commit');
}
catch (\Throwable $error)
{
    $db->sql_transaction('rollback');
    $cache->destroy('config');
    throw $error;
}
echo json_encode(['mode' => 'applied', 'captcha' => $config['captcha_plugin'],
    'post_approval_unchanged' => true]) . "\n";
