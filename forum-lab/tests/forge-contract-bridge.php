<?php
if (PHP_SAPI !== 'cli' || getenv('DND_FORUM_LAB') !== '1') { exit(1); }
require '/var/www/html/ext/dndtools/discussions/service/forge_configuration.php';
use dndtools\discussions\service\forge_configuration as C;
$requests = json_decode(stream_get_contents(STDIN), true);
$results = [];
foreach ($requests as $row)
{
    $data = C::decode(C::encode($row));
    $results[] = ['configuration' => $data, 'url' => C::open_url($data, 123, true, 7)];
}
echo json_encode($results, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) . "\n";
