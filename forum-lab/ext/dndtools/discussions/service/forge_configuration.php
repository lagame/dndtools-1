<?php
namespace dndtools\discussions\service;

/** Storage/transport validation only. Django recalculates all game rules and prices. */
class forge_configuration
{
    const MAX_BYTES = 32768;
    const MAX_QUERY_BYTES = 24000;
    const MAX_SAVED = 50;

    public static function models()
    {
        static $models;
        if ($models === null)
        {
            $manifest = json_decode(file_get_contents(__DIR__ . '/../config/forge_models.json'), true);
            if (!is_array($manifest) || ($manifest['version'] ?? null) !== 1 || empty($manifest['models']))
            { throw new \RuntimeException('Forge model manifest unavailable.'); }
            $models = $manifest['models'];
            foreach ($models as $id => $model)
            {
                if (!preg_match('/^[a-z][a-z0-9_]{0,49}$/D', $id) || !isset($model['labels']['en'], $model['labels']['pt-br']))
                { throw new \RuntimeException('Invalid Forge model manifest.'); }
            }
        }
        return $models;
    }

    private static function invalid()
    {
        throw new \InvalidArgumentException('Invalid forge configuration.');
    }

    private static function text($value, $limit)
    {
        if (!is_string($value) || !preg_match('//u', $value) ||
            preg_match('/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/', $value) ||
            preg_match('/(?:[a-z][a-z0-9+.-]*:\/\/|data:|blob:|file:|base64|\/\/)/i', $value) ||
            preg_match_all('/./us', $value) > $limit)
        {
            self::invalid();
        }
        return $value;
    }

    public static function decode($json)
    {
        if (!is_string($json) || strlen($json) > self::MAX_BYTES) { self::invalid(); }
        $shape = json_decode($json, false, 8);
        if (!is_object($shape) || !isset($shape->visual) || !is_object($shape->visual) ||
            (isset($shape->visual->effects) && !is_array($shape->visual->effects))) { self::invalid(); }
        $data = json_decode($json, true, 8);
        if (!is_array($data) || json_last_error() !== JSON_ERROR_NONE ||
            count($data) !== 4 || !isset($data['version'], $data['name'], $data['forge_query'], $data['visual']) ||
            $data['version'] !== 1) { self::invalid(); }
        $data['name'] = trim(self::text($data['name'], 120));
        if ($data['name'] === '') { self::invalid(); }
        $data['forge_query'] = self::query($data['forge_query']);
        $v = $data['visual'];
        if (!is_array($v) || count($v) !== 4 + (int) array_key_exists('art_tier', $v) + (int) array_key_exists('follow_equipment', $v) + (int) array_key_exists('effect_intensities', $v) || !isset($v['model'], $v['intensity'], $v['duration']) ||
            !is_string($v['model']) || !isset(self::models()[$v['model']]) ||
            !(is_int($v['intensity']) || is_float($v['intensity'])) || !is_finite((float) $v['intensity']) ||
            $v['intensity'] < 0 || $v['intensity'] > 150 || $v['duration'] !== 4) { self::invalid(); }
        if (isset($v['effect']) && isset($v['effects'])) { self::invalid(); }
        if (isset($v['effect']))
        {
            if (!in_array($v['effect'], ['none', 'fire', 'ice', 'lightning'], true)) { self::invalid(); }
            $v['effects'] = $v['effect'] === 'none' ? [] : [$v['effect']];
            unset($v['effect']);
        }
        if (!isset($v['effects']) || !is_array($v['effects']) || array_values($v['effects']) !== $v['effects'] ||
            count($v['effects']) > 3) { self::invalid(); }
        $seen = [];
        foreach ($v['effects'] as $effect)
        {
            if (!is_string($effect) || !in_array($effect, ['fire', 'ice', 'lightning', 'acid', 'sonic', 'protection',
                'abjuration', 'concealment', 'force', 'light', 'negative', 'positive', 'healing', 'poison'], true) ||
                isset($seen[$effect])) { self::invalid(); }
            $seen[$effect] = true;
        }
        if (array_key_exists('art_tier', $v) && !in_array($v['art_tier'], ['base', 'enhanced', 'greater'], true)) { self::invalid(); }
        $v['art_tier'] = $v['art_tier'] ?? 'base';
        if (array_key_exists('follow_equipment', $v) && !is_bool($v['follow_equipment'])) { self::invalid(); }
        if (array_key_exists('effect_intensities', $v))
        {
            if (!is_object($shape->visual->effect_intensities) || !$v['effect_intensities'] || count($v['effect_intensities']) > 3) { self::invalid(); }
            foreach ($v['effect_intensities'] as $effect => $level)
            {
                if (!isset($seen[$effect]) || !(is_int($level) || is_float($level)) ||
                    !is_finite((float) $level) || $level < 0 || $level > 150) { self::invalid(); }
            }
        }
        $data['visual'] = $v;
        if (strlen(self::encode($data)) > self::MAX_BYTES) { self::invalid(); }
        return $data;
    }

    public static function encode($data)
    {
        return json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
    }

    public static function query($query)
    {
        if (!is_string($query) || strlen($query) > self::MAX_QUERY_BYTES || $query === '') { self::invalid(); }
        $multi = ['abilities', 'secondary_abilities', 'shield_abilities', 'existing_abilities',
            'existing_secondary_abilities', 'existing_shield_abilities', 'books'];
        $ids = ['equipment', 'material', 'craft_template', 'secondary_material', 'shield_equipment', 'shield_material'];
        $flags = ['masterwork', 'double', 'secondary_masterwork', 'shield_attack', 'shield_masterwork'];
        $enum = ['size' => ['F', 'D', 'T', 'S', 'M', 'L', 'H', 'G', 'C'],
            'attack_mode' => ['', 'melee', 'ranged'], 'operation' => ['', 'new', 'upgrade'],
            'mode' => ['guided', 'advanced'], 'step' => ['1', '2', '3']];
        $ranges = ['quantity' => [1, 10000], 'composite_strength' => [0, 100],
            'strength_mod' => [-20, 100], 'dex_mod' => [-20, 100], 'base_attack_bonus' => [0, 100]];
        foreach (['enhancement', 'secondary_enhancement', 'shield_enhancement', 'existing_enhancement',
            'existing_secondary_enhancement', 'existing_shield_enhancement'] as $key) { $ranges[$key] = [0, 5]; }
        $counts = []; $pairs = [];
        foreach (explode('&', $query) as $pair)
        {
            if ($pair === '' || count($pairs) >= 300 || preg_match('/%(?![a-f0-9]{2})/i', $pair)) { self::invalid(); }
            $parts = explode('=', $pair, 2);
            if (count($parts) !== 2) { self::invalid(); }
            $key = urldecode($parts[0]); $value = urldecode($parts[1]);
            self::text($value, $key === 'description' ? 2000 : ($key === 'name' ? 120 : 100));
            $counts[$key] = ($counts[$key] ?? 0) + 1;
            if ($counts[$key] > (in_array($key, $multi, true) ? ($key === 'books' ? 100 : 30) : 1)) { self::invalid(); }
            if (in_array($key, $multi, true) || in_array($key, $ids, true))
            {
                if ($value !== '' && !preg_match('/^[a-zA-Z0-9_:-]{1,100}$/D', $value)) { self::invalid(); }
                if ($key === 'books' && !preg_match('/^[0-9]{1,10}$/D', $value)) { self::invalid(); }
            }
            elseif (in_array($key, $flags, true))
            {
                if (!in_array($value, ['', 'yes'], true)) { self::invalid(); }
            }
            elseif (isset($enum[$key]))
            {
                if (!in_array($value, $enum[$key], true)) { self::invalid(); }
            }
            elseif (isset($ranges[$key]))
            {
                if ($value !== '' && (!preg_match('/^-?[0-9]{1,6}$/D', $value) ||
                    (int) $value < $ranges[$key][0] || (int) $value > $ranges[$key][1])) { self::invalid(); }
            }
            elseif ($key === 'budget')
            {
                if ($value !== '' && (!preg_match('/^[0-9]{1,10}(?:\.[0-9]{1,2})?$/D', $value) ||
                    (float) $value > 1000000000)) { self::invalid(); }
            }
            elseif (!in_array($key, ['name', 'description'], true)) { self::invalid(); }
            $pairs[] = rawurlencode($key) . '=' . rawurlencode($value);
        }
        if (empty($counts['equipment'])) { self::invalid(); }
        $normalized = implode('&', $pairs);
        if (strlen($normalized) > self::MAX_QUERY_BYTES) { self::invalid(); }
        return $normalized;
    }

    public static function open_url($data, $id, $portuguese, $revision = 1)
    {
        // The origin and path cannot be supplied by a saved record or caller.
        $data = self::decode(self::encode($data));
        $visual = $data['visual'];
        $effects = '';
        foreach ($visual['effects'] as $effect) { $effects .= '&visual_effects=' . rawurlencode($effect); }
        // Explicit none prevents a reopener from applying a default visual effect.
        if (!$visual['effects']) { $effects = '&visual_effect=none'; }
        if (array_key_exists('follow_equipment', $visual)) { $effects .= '&visual_follow_equipment=' . ($visual['follow_equipment'] ? 'yes' : 'no'); }
        if (isset($visual['effect_intensities'])) { $effects .= '&visual_effect_intensities=' . rawurlencode(self::encode($visual['effect_intensities'])); }
        return ($portuguese ? '/pt-br' : '') . '/tools/forge/?' . $data['forge_query'] . '&' .
            http_build_query(['saved_id' => (int) $id, 'saved_revision' => (int) $revision, 'visual_model' => $visual['model'],
                'visual_intensity' => $visual['intensity'], 'visual_art_tier' => $visual['art_tier'],
                'visual_duration' => $visual['duration']], '', '&', PHP_QUERY_RFC3986) . $effects;
    }

    public static function open_handoff($data, $id, $portuguese, $revision = 1)
    {
        $data = self::decode(self::encode($data));
        $visual = $data['visual'];
        return [
            'path' => ($portuguese ? '/pt-br' : '') . '/tools/forge/',
            'forge_query' => $data['forge_query'],
            'saved_id' => (int) $id,
            'saved_revision' => (int) $revision,
            'visual_model' => $visual['model'],
            'visual_intensity' => $visual['intensity'],
            'visual_art_tier' => $visual['art_tier'],
            'visual_duration' => $visual['duration'],
            'visual_effects' => $visual['effects'],
            'visual_effect_intensities' => isset($visual['effect_intensities']) ? self::encode($visual['effect_intensities']) : '',
            'visual_follow_equipment' => !empty($visual['follow_equipment']) ? 'yes' : 'no',
        ];
    }
}
