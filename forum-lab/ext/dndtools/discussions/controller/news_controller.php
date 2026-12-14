<?php
namespace dndtools\discussions\controller;

class news_controller
{
    private $auth;
    private $db;
    private $helper;
    private $request;
    private $template;
    private $user;
    private $store;

    public function __construct($auth, $db, $helper, $request, $template, $user, $store)
    {
        $this->auth = $auth;
        $this->db = $db;
        $this->helper = $helper;
        $this->request = $request;
        $this->template = $template;
        $this->user = $user;
        $this->store = $store;
    }

    private function record($id)
    {
        $host = getenv('DND_FORUM_CATALOG_HOST') ?: 'localhost';
        $context = stream_context_create(['http' => [
            'header' => "Host: $host\r\nX-Forwarded-Proto: https\r\n", 'timeout' => 3, 'ignore_errors' => true,
        ]]);
        $body = @file_get_contents('http://app:8765/forum-record/news/' . $id . '/', false, $context);
        if ($body === false || !str_contains($http_response_header[0] ?? '', ' 200 ')) return null;
        $record = json_decode($body, true);
        return is_array($record) && is_string($record['name'] ?? null) && ($record['path'] ?? '') === '/news/' . $id . '/' ? $record : null;
    }

    public function display($id)
    {
        $id = (int) $id;
        $record = $this->record($id);
        if (!$record) throw new \phpbb\exception\http_exception(404, 'NO_TOPIC');
        $this->user->add_lang_ext('dndtools/discussions', 'news');
        $pt = $this->user->lang_name === 'pt_br';
        $uid = !empty($this->user->data['is_registered']) && empty($this->user->data['is_bot']) &&
            in_array((int) $this->user->data['user_type'], [USER_NORMAL, USER_FOUNDER], true) ? (int) $this->user->data['user_id'] : 0;
        $owner = $uid && $this->user->data['username_clean'] === 'ronassic' && (int) $this->user->data['user_type'] === USER_FOUNDER;
        $forum_id = \dndtools\discussions\event\posting_listener::forum_id($this->db, 'rulebook');
        $can_comment = $uid && $forum_id && $this->auth->acl_get('f_reply', $forum_id);
        $path = ($pt ? '/pt-br' : '') . $record['path'];
        $page = max(1, min(100000, $this->request->variable('page', 1)));
        $error = '';
        $notice = '';
        $status = 200;
        $draft = '';
        $open = $this->request->variable('comments', 0) === 1;
        $compact = $this->request->variable('compact', 0) === 1;
        if ($this->request->server('REQUEST_METHOD') === 'POST')
        {
            $action = $this->request->variable('action', '');
            $draft = trim(html_entity_decode($this->request->variable('message', '', true), ENT_QUOTES | ENT_HTML5, 'UTF-8'));
            if (!$uid) { $error = 'DND_NEWS_SIGN_IN'; $status = 403; }
            elseif (!check_form_key('dnd_news_' . $id)) { $error = 'DND_NEWS_INVALID_FORM'; $status = 400; }
            elseif ($action !== 'react' && !$can_comment && !$owner) { $error = 'DND_NEWS_NOT_ALLOWED'; $status = 403; }
            else
            {
                $error = $this->store->change($id, $this->user->data, $owner, $action,
                    $this->request->variable('reaction', ''), $draft, $this->request->variable('comment_id', 0),
                    $this->request->variable('submission_key', ''));
                if ($error) $status = in_array($error, ['DND_NEWS_FLOOD', 'DND_SPAM_RATE'], true) ? 429 : ($error === 'DND_NEWS_NOT_ALLOWED' ? 403 : 422);
                else { $notice = 'DND_NEWS_SAVED'; $draft = ''; }
            }
            $open = $action !== 'react' || $this->request->variable('comments_open', 0) === 1;
        }
        $state = $this->store->state($id, $uid, $owner, $page);
        foreach ($state['counts'] as $code => $count)
        {
            $this->template->assign_block_vars('reactions', [
                'CODE' => $code, 'EMOJI' => \dndtools\discussions\service\news_store::REACTIONS[$code],
                'LABEL' => $this->user->lang('DND_NEWS_' . strtoupper($code)), 'COUNT' => $count, 'SELECTED' => $state['mine'] === $code,
            ]);
        }
        foreach ($state['comments'] as $comment)
        {
            $author = (int) $comment['user_id'] === $uid;
            $this->template->assign_block_vars('comments', [
                'ID' => (int) $comment['comment_id'], 'MESSAGE' => $comment['message'],
                'AUTHOR' => html_entity_decode($comment['username'], ENT_QUOTES, 'UTF-8'),
                'INITIAL' => utf8_substr(html_entity_decode($comment['username'], ENT_QUOTES, 'UTF-8'), 0, 1),
                'AVATAR' => $comment['user_avatar'] && $comment['user_avatar_type'] === 'avatar.driver.upload' ? '/forum/download/file.php?avatar=' . rawurlencode($comment['user_avatar']) . '&thumb=1' : '',
                'PROFILE' => '/forum/memberlist.php?mode=viewprofile&u=' . (int) $comment['user_id'],
                'DATE' => $this->user->format_date($comment['created_at']),
                'ISO_DATE' => gmdate('c', $comment['created_at']),
                'EDITED' => (int) $comment['updated_at'] > (int) $comment['created_at'],
                'STATUS' => (int) $comment['status'], 'OWN' => $author, 'CAN_DELETE' => $author || $owner,
                'OWNER' => utf8_clean_string($comment['username']) === 'ronassic',
            ]);
        }
        add_form_key('dnd_news_' . $id);
        $params = ['id' => $id, 'dnd_lang' => $pt ? 'pt-br' : 'en-us'];
        if ($compact) $params['compact'] = 1;
        $this->template->assign_vars([
            'DND_PT' => $pt, 'NEWS_NAME' => $record['name'], 'NEWS_ID' => $id, 'NEWS_COMPACT' => $compact,
            'NEWS_ACTION' => $this->helper->route('dndtools_news_social', $params),
            'NEWS_PATH' => $path, 'NEWS_LOGGED_IN' => (bool) $uid, 'NEWS_CAN_COMMENT' => (bool) $can_comment,
            'NEWS_OWNER' => (bool) $owner, 'NEWS_OPEN' => $open, 'NEWS_DRAFT' => $draft,
            'NEWS_ERROR' => $error ? $this->user->lang($error) : '', 'NEWS_NOTICE' => $notice ? $this->user->lang($notice) : '',
            'NEWS_LOGIN' => '/forum/ucp.php?mode=login&redirect=' . rawurlencode('..' . $path),
            'NEWS_TOTAL' => $state['total'], 'NEWS_COMMENT_COUNT' => $state['comment_count'],
            'NEWS_TOTAL_LABEL' => $this->user->lang('DND_NEWS_REACTION_COUNT', $state['total']),
            'NEWS_PENDING_COUNT' => $state['pending_count'],
            'NEWS_VISIBLE_COUNT' => $state['visible_count'], 'NEWS_CURRENT' => $state['mine'],
            'NEWS_CURRENT_EMOJI' => \dndtools\discussions\service\news_store::REACTIONS[$state['mine']] ?? '♡',
            'NEWS_CURRENT_LABEL' => $state['mine'] ? $this->user->lang('DND_NEWS_' . strtoupper($state['mine'])) : $this->user->lang('DND_NEWS_REACT'),
            'NEWS_SUBMISSION_KEY' => bin2hex(random_bytes(16)), 'NEWS_PAGE' => $state['page'], 'NEWS_PAGES' => $state['pages'],
            'NEWS_PREVIOUS' => $state['page'] > 1 ? $this->helper->route('dndtools_news_social', $params + ['page' => $state['page'] - 1, 'comments' => 1]) : '',
            'NEWS_NEXT' => $state['page'] < $state['pages'] ? $this->helper->route('dndtools_news_social', $params + ['page' => $state['page'] + 1, 'comments' => 1]) : '',
        ]);
        $response = $this->helper->render('news.html', $record['name'], $status, true);
        $response->headers->set('Cache-Control', 'private, no-store, max-age=0');
        $response->headers->set('X-Robots-Tag', 'noindex, nofollow');
        $response->headers->set('X-Frame-Options', 'SAMEORIGIN');
        return $response;
    }
}
