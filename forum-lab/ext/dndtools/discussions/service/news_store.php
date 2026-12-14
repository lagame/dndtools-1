<?php
namespace dndtools\discussions\service;

/** Persist social activity separately from the owner's Django news records. */
class news_store
{
    public const REACTIONS = ['like' => '👍', 'love' => '❤️', 'care' => '🥰', 'haha' => '😆', 'wow' => '😮', 'sad' => '😢', 'angry' => '😡'];
    private $db;
    private $reactions;
    private $comments;
    private $spam_guard;

    public function __construct($db, $reactions, $comments, $spam_guard)
    {
        $this->db = $db;
        $this->reactions = $reactions;
        $this->comments = $comments;
        $this->spam_guard = $spam_guard;
    }

    private function row($sql)
    {
        $result = $this->db->sql_query($sql);
        $row = $this->db->sql_fetchrow($result);
        $this->db->sql_freeresult($result);
        return $row;
    }

    public function state($news_id, $user_id, $owner, $page)
    {
        $counts = array_fill_keys(array_keys(self::REACTIONS), 0);
        $result = $this->db->sql_query('SELECT reaction, COUNT(*) AS total FROM ' . $this->reactions . ' WHERE news_id = ' . $news_id . ' GROUP BY reaction');
        while ($row = $this->db->sql_fetchrow($result))
        {
            if (isset($counts[$row['reaction']])) $counts[$row['reaction']] = (int) $row['total'];
        }
        $this->db->sql_freeresult($result);
        $mine = $user_id ? $this->row('SELECT reaction FROM ' . $this->reactions . ' WHERE news_id = ' . $news_id . ' AND user_id = ' . $user_id) : false;
        $visible = $owner ? '1=1' : '(c.status = 1' . ($user_id ? ' OR c.user_id = ' . $user_id : '') . ')';
        $where = ' WHERE c.news_id = ' . $news_id . ' AND ' . $visible;
        $count = $this->row('SELECT COUNT(*) AS total FROM ' . $this->comments . ' c' . $where);
        $approved = $this->row('SELECT SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS total, SUM(CASE WHEN status = 0 THEN 1 ELSE 0 END) AS pending FROM ' . $this->comments . ' WHERE news_id = ' . $news_id);
        $pages = max(1, (int) ceil((int) $count['total'] / 10));
        $page = min($pages, max(1, $page));
        $result = $this->db->sql_query_limit('SELECT c.*, u.username, u.user_avatar, u.user_avatar_type FROM ' . $this->comments . ' c JOIN ' . USERS_TABLE . ' u ON u.user_id = c.user_id' . $where . ' ORDER BY c.created_at DESC, c.comment_id DESC', 10, ($page - 1) * 10);
        $comments = [];
        while ($row = $this->db->sql_fetchrow($result)) $comments[] = $row;
        $this->db->sql_freeresult($result);
        return ['counts' => $counts, 'total' => array_sum($counts), 'mine' => $mine['reaction'] ?? '', 'comments' => $comments,
            'comment_count' => (int) $approved['total'], 'pending_count' => $owner ? (int) $approved['pending'] : 0,
            'visible_count' => (int) $count['total'], 'page' => $page, 'pages' => $pages];
    }

    /** A user-row lock serializes reaction changes, retry deduplication and flood checks. */
    public function change($news_id, $user, $owner, $action, $reaction, $message, $comment_id, $key)
    {
        $uid = (int) $user['user_id'];
        if ($action === 'react' && $reaction !== '' && !isset(self::REACTIONS[$reaction])) return 'DND_NEWS_INVALID_REACTION';
        if (in_array($action, ['comment', 'edit'], true) && (trim($message) === '' || utf8_strlen($message) > 2000)) return 'DND_NEWS_INVALID_COMMENT';
        if ($action === 'comment' && !preg_match('/^[a-f0-9]{32}$/', $key)) return 'DND_NEWS_INVALID_FORM';
        if (!in_array($action, ['react', 'comment', 'edit', 'delete', 'approve', 'hide'], true)) return 'DND_NEWS_INVALID_FORM';
        $this->db->sql_transaction('begin');
        try
        {
            $this->db->sql_query('UPDATE ' . USERS_TABLE . ' SET user_id = user_id WHERE user_id = ' . $uid);
            if ($action === 'react')
            {
                $where = ' WHERE news_id = ' . $news_id . ' AND user_id = ' . $uid;
                $this->db->sql_query('DELETE FROM ' . $this->reactions . $where);
                if ($reaction !== '')
                {
                    $this->db->sql_query('INSERT INTO ' . $this->reactions . ' ' . $this->db->sql_build_array('INSERT', [
                        'news_id' => $news_id, 'user_id' => $uid, 'reaction' => $reaction, 'updated_at' => time(),
                    ]));
                }
            }
            elseif ($action === 'comment')
            {
                $duplicate = $this->row('SELECT comment_id FROM ' . $this->comments . " WHERE user_id = $uid AND submission_key = '" . $this->db->sql_escape($key) . "'");
                if (!$duplicate)
                {
                    $last = $this->row('SELECT MAX(created_at) AS latest FROM ' . $this->comments . ' WHERE user_id = ' . $uid);
                    if ((int) $last['latest'] > time() - 15)
                    {
                        $this->db->sql_transaction('rollback');
                        return 'DND_NEWS_FLOOD';
                    }
                    $reason = $this->spam_guard->check($user, $message);
                    if ($reason)
                    {
                        $this->db->sql_transaction('rollback');
                        return $reason;
                    }
                    $approved = $this->row('SELECT COUNT(*) AS total FROM ' . $this->comments . ' WHERE user_id = ' . $uid . ' AND status = 1');
                    $status = ($owner || empty($user['user_new']) || (int) $approved['total'] >= 3) ? 1 : 0;
                    $this->db->sql_query('INSERT INTO ' . $this->comments . ' ' . $this->db->sql_build_array('INSERT', [
                        'news_id' => $news_id, 'user_id' => $uid, 'message' => $message, 'status' => $status,
                        'created_at' => time(), 'updated_at' => time(), 'submission_key' => $key,
                    ]));
                }
            }
            else
            {
                $comment = $this->row('SELECT * FROM ' . $this->comments . ' WHERE comment_id = ' . $comment_id . ' AND news_id = ' . $news_id);
                $own_comment = $comment && (int) $comment['user_id'] === $uid;
                if (!$comment || (!$owner && !$own_comment) || (in_array($action, ['approve', 'hide'], true) && !$owner) || ($action === 'edit' && !$own_comment))
                {
                    $this->db->sql_transaction('rollback');
                    return 'DND_NEWS_NOT_ALLOWED';
                }
                if ($action === 'delete')
                {
                    $this->db->sql_query('DELETE FROM ' . $this->comments . ' WHERE comment_id = ' . $comment_id);
                }
                else
                {
                    $values = ['updated_at' => time()];
                    if ($action === 'edit')
                    {
                        $reason = $this->spam_guard->check($user, $message, 0, $comment_id, true);
                        if ($reason)
                        {
                            $this->db->sql_transaction('rollback');
                            return $reason;
                        }
                        $values['message'] = $message;
                        // Hidden or pending content cannot bypass review by editing.
                        $reviewed = $this->row('SELECT COUNT(*) AS total FROM ' . $this->comments . ' WHERE user_id = ' . $uid . ' AND status = 1');
                        $trusted = $owner || empty($user['user_new']) || (int) $reviewed['total'] >= 3;
                        $values['status'] = (int) $comment['status'] === 1 && $trusted ? 1 : 0;
                    }
                    else $values['status'] = $action === 'approve' ? 1 : 2;
                    $this->db->sql_query('UPDATE ' . $this->comments . ' SET ' . $this->db->sql_build_array('UPDATE', $values) . ' WHERE comment_id = ' . $comment_id);
                }
            }
            $this->db->sql_transaction('commit');
        }
        catch (\Throwable $error)
        {
            $this->db->sql_transaction('rollback');
            throw $error;
        }
        return '';
    }
}
