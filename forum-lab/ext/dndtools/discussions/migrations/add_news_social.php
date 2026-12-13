<?php
namespace dndtools\discussions\migrations;

class add_news_social extends \phpbb\db\migration\migration
{
    static public function depends_on()
    {
        return ['\dndtools\discussions\migrations\add_collections'];
    }

    public function update_schema()
    {
        return ['add_tables' => [
            $this->table_prefix . 'dnd_news_reactions' => [
                'COLUMNS' => [
                    'news_id' => ['UINT', 0], 'user_id' => ['UINT', 0],
                    'reaction' => ['VCHAR:8', ''], 'updated_at' => ['TIMESTAMP', 0],
                ],
                'PRIMARY_KEY' => ['news_id', 'user_id'],
                'KEYS' => ['owner' => ['INDEX', 'user_id']],
            ],
            $this->table_prefix . 'dnd_news_comments' => [
                'COLUMNS' => [
                    'comment_id' => ['UINT', null, 'auto_increment'],
                    'news_id' => ['UINT', 0], 'user_id' => ['UINT', 0],
                    'message' => ['TEXT_UNI', ''], 'status' => ['UINT:1', 0],
                    'created_at' => ['TIMESTAMP', 0], 'updated_at' => ['TIMESTAMP', 0],
                    'submission_key' => ['VCHAR:32', ''],
                ],
                'PRIMARY_KEY' => 'comment_id',
                'KEYS' => [
                    'feed' => ['INDEX', ['news_id', 'status', 'created_at']],
                    'owner' => ['INDEX', ['user_id', 'created_at']],
                    'submission' => ['UNIQUE', ['user_id', 'submission_key']],
                ],
            ],
        ]];
    }

    public function revert_schema()
    {
        return ['drop_tables' => [$this->table_prefix . 'dnd_news_comments', $this->table_prefix . 'dnd_news_reactions']];
    }
}
