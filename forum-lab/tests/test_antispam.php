<?php
// Local-only integration tests. Never run against the production forum.
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1') exit(1);
define('IN_PHPBB', true);
$phpbb_root_path = '/var/www/html/';
$phpEx = 'php';
require $phpbb_root_path . 'common.php';
require_once $phpbb_root_path . 'includes/functions_user.php';

use dndtools\discussions\service\spam_guard;
use dndtools\discussions\event\spam_listener;

$checks = 0;
function expect_same($expected, $actual, $name)
{
    global $checks;
    if ($expected !== $actual) throw new RuntimeException($name . ': ' . json_encode($actual));
    $checks++;
}

$long = str_repeat('Uma mensagem longa sobre RPG e aventuras. ', 4);
$links = 'https://one.test https://two.test https://three.test https://four.test';
expect_same('', spam_guard::decision('Olá, pessoal!', []), 'ordinary introduction');
expect_same('', spam_guard::decision('https://one.test https://two.test https://three.test', []), 'three links');
expect_same('DND_SPAM_LINKS', spam_guard::decision($links, []), 'four links');
expect_same('DND_SPAM_LINKS', spam_guard::decision('[url=https://one.test]1[/url] www.two.test https://three.test https://four.test', []), 'BBCode and bare links');
expect_same('', spam_guard::decision('Olá!', array_fill(0, 19, 'Different')), 'nineteen messages');
expect_same('DND_SPAM_RATE', spam_guard::decision('Olá!', array_fill(0, 20, 'Different')), 'twenty messages');
expect_same('', spam_guard::decision('Edited message', array_fill(0, 20, 'Different'), true), 'editing does not add a post');
expect_same('DND_SPAM_DUPLICATE', spam_guard::decision($long, [$long]), 'long duplicate');
expect_same('DND_SPAM_DUPLICATE', spam_guard::decision(mb_strtoupper($long), ['[b:12345678]' . $long . '[/b:12345678]']), 'normalized BBCode duplicate');
expect_same('', spam_guard::decision('Obrigado!', ['Obrigado!']), 'short acknowledgements');
expect_same('DND_SPAM_LINKS', spam_guard::decision($links, [], true), 'editing cannot add link spam');

$uid = 0;
$comments = $table_prefix . 'dnd_news_comments';
$guard = $phpbb_container->get('dndtools.discussions.spam_guard');
$store = $phpbb_container->get('dndtools.discussions.news_store');
try
{
    $r = $db->sql_query("SELECT group_id FROM " . GROUPS_TABLE . " WHERE group_name='REGISTERED'");
    $group = (int) $db->sql_fetchfield('group_id');
    $db->sql_freeresult($r);
    $name = 'chatqa_' . bin2hex(random_bytes(4));
    $uid = user_add([
        'username' => $name, 'user_email' => $name . '@example.test',
        'user_password' => $phpbb_container->get('passwords.manager')->hash(bin2hex(random_bytes(20))),
        'group_id' => $group, 'user_type' => USER_NORMAL, 'user_new' => 0,
        'user_regdate' => time(), 'user_posts' => 0, 'user_lang' => 'pt_br',
    ]);
    if (!is_int($uid)) throw new RuntimeException('Could not create local test user');
    $r = $db->sql_query('SELECT * FROM ' . USERS_TABLE . ' WHERE user_id=' . $uid);
    $account = $db->sql_fetchrow($r);
    $db->sql_freeresult($r);
    expect_same('DND_SPAM_LINKS', $guard->check($account, $links), 'new member links');
    $trusted = $account;
    $trusted['user_regdate'] = time() - 172801;
    $trusted['user_posts'] = 3;
    expect_same('', $guard->check($trusted, $links), 'established member references');
    $trusted['user_regdate'] = time();
    expect_same('DND_SPAM_LINKS', $guard->check($trusted, $links), 'new account cannot gain trust immediately');
    $founder = $account;
    $founder['user_type'] = USER_FOUNDER;
    expect_same('', $guard->check($founder, $links), 'founder');

    expect_same('DND_SPAM_LINKS', $store->change(987654, $account, false, 'comment', '', $links, 0, bin2hex(random_bytes(16))), 'news denial');
    $r = $db->sql_query('SELECT COUNT(*) AS total FROM ' . $comments . ' WHERE user_id=' . $uid);
    expect_same(0, (int) $db->sql_fetchfield('total'), 'blocked comment not persisted');
    $db->sql_freeresult($r);
    expect_same('', $store->change(987654, $account, false, 'comment', '', $long, 0, bin2hex(random_bytes(16))), 'ordinary comment');
    $r = $db->sql_query('SELECT comment_id FROM ' . $comments . ' WHERE user_id=' . $uid);
    $cid = (int) $db->sql_fetchfield('comment_id');
    $db->sql_freeresult($r);
    expect_same('DND_SPAM_LINKS', $store->change(987654, $account, false, 'edit', '', $links, $cid, ''), 'news edit denial');
    $r = $db->sql_query('SELECT message FROM ' . $comments . ' WHERE comment_id=' . $cid);
    expect_same($long, $db->sql_fetchfield('message'), 'failed edit preserves previous text');
    $db->sql_freeresult($r);
    $db->sql_query('UPDATE ' . $comments . ' SET created_at=' . (time() - 30) . ' WHERE user_id=' . $uid);
    expect_same('DND_SPAM_DUPLICATE', $store->change(987654, $account, false, 'comment', '', $long, 0, bin2hex(random_bytes(16))), 'cross-news duplicate');
    $r = $db->sql_query('SELECT submission_key FROM ' . $comments . ' WHERE comment_id=' . $cid);
    $key = $db->sql_fetchfield('submission_key');
    $db->sql_freeresult($r);
    expect_same('', $store->change(987654, $account, false, 'comment', '', $long, 0, $key), 'idempotent retry');
    for ($i = 0; $i < 19; $i++)
    {
        $db->sql_query('INSERT INTO ' . $comments . ' ' . $db->sql_build_array('INSERT', [
            'news_id' => 987654, 'user_id' => $uid, 'message' => 'Test ' . $i,
            'created_at' => time() - 30, 'updated_at' => time() - 30,
            'submission_key' => bin2hex(random_bytes(16)), 'status' => 1,
        ]));
    }
    expect_same('DND_SPAM_RATE', $guard->check($account, 'Another post'), 'combined news history used by forum guard');
    expect_same('DND_SPAM_RATE', $store->change(987654, $account, false, 'comment', '', 'Another post', 0, bin2hex(random_bytes(16))), 'news rate denial');

    $request_stub = new class {
        public $values = [];
        public function variable($key, $default, $unicode = false) { return $this->values[$key] ?? $default; }
    };
    $user_stub = new class {
        public $data = [];
        public function lang($key) { return 'translated:' . $key; }
    };
    $user_stub->data = $account;
    $listener = new spam_listener($request_stub, $user_stub, $guard);
    $request_stub->values = ['message' => 'Another post'];
    $event = new ArrayObject(['submit' => true, 'mode' => 'post', 'post_id' => 0, 'error' => []]);
    $listener->posting($event);
    expect_same(['translated:DND_SPAM_RATE'], $event['error'], 'forum submission localized error');
    $request_stub->values = ['dnd_contact_website' => 'https://spam.invalid'];
    $event = new ArrayObject(['submit' => true, 'error' => []]);
    $listener->registration($event);
    expect_same(['translated:DND_SPAM_REGISTRATION'], $event['error'], 'honeypot rejects filled field');
    $request_stub->values = [];
    $event = new ArrayObject(['submit' => true, 'error' => []]);
    $listener->registration($event);
    expect_same([], $event['error'], 'ordinary registration');
    echo json_encode(['passed' => $checks]) . "\n";
}
finally
{
    if ($uid)
    {
        $db->sql_query('DELETE FROM ' . $comments . ' WHERE user_id=' . $uid);
        user_delete('remove', $uid);
    }
}
