<?php
namespace dndtools\discussions\event;

use Symfony\Component\EventDispatcher\EventSubscriberInterface;

class forge_cleanup_listener implements EventSubscriberInterface
{
    private $db;
    private $table;
    public function __construct($db, $table) { $this->db = $db; $this->table = $table; }
    public static function getSubscribedEvents() { return ['core.delete_user_after' => 'delete_configurations']; }
    public function delete_configurations($event)
    {
        $ids = array_filter(array_map('intval', (array) $event['user_ids']), function ($id) { return $id > 0; });
        if ($ids) { $this->db->sql_query('DELETE FROM ' . $this->table . ' WHERE ' . $this->db->sql_in_set('user_id', $ids)); }
    }
}
