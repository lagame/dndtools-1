<?php
namespace dndtools\discussions\migrations;

class add_forge_configurations extends \phpbb\db\migration\migration
{
    static public function depends_on()
    {
        return ['\dndtools\discussions\migrations\add_collections'];
    }

    public function update_schema()
    {
        return ['add_tables' => [$this->table_prefix . 'dnd_forge_configs' => [
            'COLUMNS' => [
                'forge_id' => ['UINT', null, 'auto_increment'], 'user_id' => ['UINT', 0],
                'name' => ['VCHAR:120', ''], 'configuration' => ['MTEXT_UNI', ''],
                'revision' => ['UINT', 1], 'created_at' => ['TIMESTAMP', 0], 'updated_at' => ['TIMESTAMP', 0],
            ],
            'PRIMARY_KEY' => 'forge_id', 'KEYS' => ['owner' => ['INDEX', 'user_id']],
        ]]];
    }

    public function revert_schema()
    {
        return ['drop_tables' => [$this->table_prefix . 'dnd_forge_configs']];
    }
}
