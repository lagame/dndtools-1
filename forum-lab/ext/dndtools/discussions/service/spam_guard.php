<?php
namespace dndtools\discussions\service;

/** Extra checks for accounts which have not established a participation history. */
class spam_guard
{
    private $db;
    private $comments;

    public function __construct($db, $comments)
    {
        $this->db = $db;
        $this->comments = $comments;
    }

    public static function normalize($message)
    {
        $message = html_entity_decode($message, ENT_QUOTES | ENT_HTML5, 'UTF-8');
        $message = preg_replace('/\[[^\]]+\]/u', '', $message);
        return mb_strtolower(trim(preg_replace('/\s+/u', ' ', strip_tags($message))), 'UTF-8');
    }

    public static function decision($message, $history, $editing = false)
    {
        if (preg_match_all('~(?:https?://|www\.)[^\s<>\[\]]+~iu', $message) > 3)
        {
            return 'DND_SPAM_LINKS';
        }
        if (!$editing && count($history) >= 20) return 'DND_SPAM_RATE';
        $text = self::normalize($message);
        if (mb_strlen($text, 'UTF-8') >= 80)
        {
            foreach ($history as $previous)
            {
                if ($text === self::normalize($previous)) return 'DND_SPAM_DUPLICATE';
            }
        }
        return '';
    }

    public function check($user, $message, $post_id = 0, $comment_id = 0, $editing = false)
    {
        if ((int) $user['user_type'] === USER_FOUNDER) return '';
        $uid = (int) $user['user_id'];
        $established = (int) $user['user_regdate'] <= time() - 172800;
        $contributions = (int) $user['user_posts'];
        if ($established && $contributions >= 3) return '';
        $result = $this->db->sql_query('SELECT COUNT(*) AS total FROM ' . $this->comments . ' WHERE user_id = ' . $uid . ' AND status = 1');
        $contributions += (int) $this->db->sql_fetchfield('total');
        $this->db->sql_freeresult($result);
        if ($established && $contributions >= 3) return '';

        $history = [];
        $since = time() - 3600;
        $queries = [
            'SELECT post_text AS message FROM ' . POSTS_TABLE . ' WHERE poster_id = ' . $uid . ' AND post_time > ' . $since . ' AND post_id <> ' . (int) $post_id . ' ORDER BY post_time DESC',
            'SELECT message FROM ' . $this->comments . ' WHERE user_id = ' . $uid . ' AND created_at > ' . $since . ' AND comment_id <> ' . (int) $comment_id . ' ORDER BY created_at DESC',
        ];
        foreach ($queries as $sql)
        {
            $result = $this->db->sql_query_limit($sql, 20);
            while ($row = $this->db->sql_fetchrow($result)) $history[] = $row['message'];
            $this->db->sql_freeresult($result);
        }
        return self::decision($message, $history, $editing);
    }
}
