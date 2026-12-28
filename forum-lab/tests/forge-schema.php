<?php
require '/var/www/html/ext/dndtools/discussions/service/forge_configuration.php';
use dndtools\discussions\service\forge_configuration as C;
$count = 0;
function check($value) { global $count; $count++; if (!$value) { throw new RuntimeException('Assertion ' . $count); } }
$base = ['version' => 1, 'name' => 'Espada de João', 'forge_query' => 'equipment=longsword&enhancement=1&abilities=145&abilities=147&mode=guided&step=2',
    'visual' => ['model' => 'longsword', 'effect' => 'fire', 'intensity' => 80, 'duration' => 4]];
$canonical = C::decode(C::encode($base));
check($canonical['visual']['effects'] === ['fire']);
check($canonical['visual']['art_tier'] === 'base');
check(!isset($canonical['visual']['effect']));
check(C::decode(C::encode($canonical)) === $canonical);
$new = $base; $new['forge_query'] .= '&operation=new'; check(strpos(C::decode(C::encode($new))['forge_query'], 'operation=new') !== false);
$canonical['visual']['effects'] = ['acid', 'light', 'healing'];
$canonical['visual']['intensity'] = 150;
$canonical['visual']['art_tier'] = 'greater';
check(C::decode(C::encode($canonical)) === $canonical);
check(strpos(C::open_url($canonical, 7, true), '/pt-br/tools/forge/?equipment=longsword') === 0);
check(substr_count(C::open_url($canonical, 7, false), 'visual_effects=') === 3);
$canonical['visual']['effects'] = [];
check(strpos(C::open_url($canonical, 7, false), 'visual_effect=none') !== false);
$cases = [];
$individual = $canonical;
$individual['visual']['effects'] = ['negative', 'acid', 'poison'];
$individual['visual']['effect_intensities'] = ['negative' => 123.5, 'acid' => 0, 'poison' => 150];
check(C::decode(C::encode($individual)) === $individual);
check(json_decode(C::open_handoff($individual, 7, true)['visual_effect_intensities'], true) === $individual['visual']['effect_intensities']);
foreach ([null, [], (object) [], ['fire' => 80], ['acid' => -1], ['acid' => 151], ['acid' => true], ['acid' => '80']] as $levels) {
    $x = $individual; $x['visual']['effect_intensities'] = $levels; $cases[] = $x;
}
foreach ([true, false] as $follow) {
    $x = $canonical; $x['visual']['follow_equipment'] = $follow;
    check(C::decode(C::encode($x)) === $x);
    check(C::open_handoff($x, 7, true)['visual_follow_equipment'] === ($follow ? 'yes' : 'no'));
}
foreach (['yes', 1, null, []] as $follow) { $x = $canonical; $x['visual']['follow_equipment'] = $follow; $cases[] = $x; }
$x = $base; $x['name'] = str_repeat('ç', 120); check(C::decode(C::encode($x))['name'] === $x['name']);
$x['name'] .= 'ç'; $cases[] = $x;
foreach (['image' => 'bytes', 'url' => 'https://example.test/', 'price' => 0] as $key => $value) { $x = $base; $x[$key] = $value; $cases[] = $x; }
foreach (['version' => 2, 'name' => '', 'forge_query' => ['equipment' => 'longsword']] as $key => $value) { $x = $base; $x[$key] = $value; $cases[] = $x; }
foreach (['model' => 'sword', 'effect' => 'acid', 'duration' => 5, 'intensity' => 151, 'art_tier' => 'mythic', 'frames' => ['blob']] as $key => $value) { $x = $base; $x['visual'][$key] = $value; $cases[] = $x; }
foreach ([-1, '80', true, null] as $value) { $x = $base; $x['visual']['intensity'] = $value; $cases[] = $x; }
foreach ([['fire', 'fire'], ['none'], ['fire', 'ice', 'lightning', 'acid'], [['fire']], ['unknown']] as $effects) { $x = $canonical; $x['visual']['effects'] = $effects; $cases[] = $x; }
$x = $canonical; $x['visual']['effect'] = 'fire'; $cases[] = $x;
foreach (['equipment=longsword&price=1', 'equipment=longsword&redirect=%2F%2Fevil.test', 'equipment=longsword&visual_frames=abc',
    'equipment=longsword&abilities[]=145', 'equipment=longsword&enhancement=6', 'equipment=longsword&equipment=dagger',
    'equipment=https%3A%2F%2Fevil.test', 'equipment=longsword&description=data%3Aimage%2Fpng%3Bbase64%2Cfoo',
    'equipment=longsword&description=file%3AC%3A%2Fsecret', 'equipment=longsword&name=%00x',
    'equipment=longsword&name=%GG', 'equipment=longsword&books=-1', 'equipment=longsword&budget=1000000001',
    'equipment=longsword&quantity=0', 'equipment=longsword&step=4', 'name=missing-equipment',
    'equipment=longsword&' . str_repeat('abilities=145&', 31) . 'name=x'] as $query) { $x = $base; $x['forge_query'] = $query; $cases[] = $x; }
foreach ($cases as $bad)
{
    try { C::decode(C::encode($bad)); check(false); }
    catch (InvalidArgumentException $expected) { check(true); }
}
foreach (['{bad json', str_repeat('x', 32769), '{"version":1}',
    '{"version":1,"name":"x","forge_query":"equipment=longsword","visual":{"model":"longsword","effects":{"0":"fire"},"intensity":10,"duration":4}}'] as $json)
{
    try { C::decode($json); check(false); } catch (InvalidArgumentException $expected) { check(true); }
}
echo json_encode(['passed' => $count]) . "\n";
