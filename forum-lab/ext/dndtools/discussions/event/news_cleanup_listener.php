<?php
namespace dndtools\discussions\event;

use Symfony\Component\EventDispatcher\EventSubscriberInterface;

class news_cleanup_listener implements EventSubscriberInterface
{
    private $db;
    private $reactions;
    private $comments;

    public function __construct($db, $reactions, $comments)
    {
        $this->db = $db;
        $this->reactions = $reactions;
        $this->comments = $comments;
    }

    public static function getSubscribedEvents()
    {
        return ['core.delete_user_after' => 'remove_activity'];
    }

    public function remove_activity($event)
    {
        $ids = array_map('intval', (array) $event['user_ids']);
        if (!$ids) return;
        foreach ([$this->reactions, $this->comments] as $table)
        {
            $this->db->sql_query('DELETE FROM ' . $table . ' WHERE ' . $this->db->sql_in_set('user_id', $ids));
        }
    }
}
