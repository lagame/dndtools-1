<?php
namespace dndtools\discussions\controller;

use dndtools\discussions\service\forge_configuration;
use phpbb\request\request_interface;
use Symfony\Component\HttpFoundation\RedirectResponse;

class forge_controller
{
    private $db; private $helper; private $request; private $template; private $user; private $table;
    public function __construct($db, $helper, $request, $template, $user, $table)
    {
        $this->db = $db; $this->helper = $helper; $this->request = $request;
        $this->template = $template; $this->user = $user; $this->table = $table;
    }
    private function owner() { return $this->user->data['is_registered'] ? (int) $this->user->data['user_id'] : 0; }
    private function fail($status) { throw new \phpbb\exception\http_exception($status, $status === 403 ? 'LOGIN_REQUIRED' : 'INVALID_FORM'); }
    private function require_owner() { if (!$this->owner()) { $this->fail(403); } }
    private function private_response($response)
    {
        $response->headers->set('Cache-Control', 'private, no-store, max-age=0');
        $response->headers->set('X-Robots-Tag', 'noindex, nofollow');
        $response->headers->set('Referrer-Policy', 'same-origin');
        return $response;
    }
    private function route($name, $args = []) { return $this->helper->route('dndtools_forge_' . $name, $args); }
    private function render($page, $status = 200)
    {
        $this->template->assign_vars([
            'DND_PT' => $this->user->lang_name === 'pt_br', 'DND_LOGGED_IN' => (bool) $this->owner(),
            'DND_FORGE_INDEX' => $this->route('index'), 'DND_FORGE_REVIEW' => $this->route('review'),
            'DND_MY_DND' => $this->helper->route('dndtools_collections_index'),
            'DND_FORGE_LOGIN' => '/forum/ucp.php?mode=login&redirect=' . rawurlencode('app.php/my-dnd/forge'),
        ]);
        return $this->private_response($this->helper->render($page, 'My D&D — Forge', $status, true));
    }
    private function row($id)
    {
        $this->require_owner();
        $result = $this->db->sql_query('SELECT * FROM ' . $this->table . ' WHERE forge_id = ' . (int) $id . ' AND user_id = ' . $this->owner());
        $row = $this->db->sql_fetchrow($result); $this->db->sql_freeresult($result);
        if (!$row) { $this->fail(404); }
        return $row;
    }
    private function decode($json)
    {
        try { return forge_configuration::decode($json); }
        catch (\InvalidArgumentException $e) { $this->fail(400); }
    }
    private function form($data, $id, $revision)
    {
        add_form_key('dnd_forge_configuration');
        $pt = $this->user->lang_name === 'pt_br';
        $models = forge_configuration::models();
        $labels = ['fire' => 'Fogo', 'ice' => 'Frio', 'lightning' => 'Eletricidade', 'acid' => 'Ácido', 'sonic' => 'Sônico',
            'protection' => 'Proteção', 'abjuration' => 'Abjuração', 'concealment' => 'Ocultação', 'force' => 'Força',
            'light' => 'Luz', 'negative' => 'Energia negativa', 'positive' => 'Energia positiva', 'healing' => 'Cura', 'poison' => 'Veneno'];
        $effect_labels = array_map(function ($id) use ($pt, $labels) { return $pt ? $labels[$id] : ucfirst($id); }, $data['visual']['effects']);
        $levels = [];
        foreach ($data['visual']['effects'] as $effect)
        {
            $level = $data['visual']['effect_intensities'][$effect] ?? $data['visual']['intensity'] / sqrt(count($data['visual']['effects']));
            $levels[] = ($pt ? $labels[$effect] : ucfirst($effect)) . ': ' . round($level, 1) . '%';
        }
        $tiers = $pt ? ['base' => 'Base', 'enhanced' => 'Aprimorada', 'greater' => 'Superior'] : ['base' => 'Base', 'enhanced' => 'Enhanced', 'greater' => 'Greater'];
        $this->template->assign_vars([
            'DND_FORGE_JSON' => forge_configuration::encode($data), 'DND_FORGE_NAME' => $data['name'],
            'DND_FORGE_ID' => (int) $id, 'DND_FORGE_REVISION' => (int) $revision,
            'DND_FORGE_MODEL' => !empty($data['visual']['follow_equipment'])
                ? ($pt ? 'Automática, conforme o equipamento e as artes disponíveis' : 'Automatic, following the equipment and available artwork')
                : $models[$data['visual']['model']]['labels'][$pt ? 'pt-br' : 'en'],
            'DND_FORGE_EFFECT' => $effect_labels ? implode(', ', $effect_labels) : ($pt ? 'Nenhum' : 'None'),
            'DND_FORGE_TIER' => $tiers[$data['visual']['art_tier']],
            'DND_FORGE_INTENSITY' => implode('; ', $levels),
            'DND_FORGE_ACTION' => $id ? $this->route('detail', ['forge_id' => (int) $id]) : $this->route('index'),
            'DND_FORGE_OPEN' => $id ? $this->route('open', ['forge_id' => (int) $id]) : '',
        ]);
    }
    private function post_guard()
    {
        $this->require_owner();
        if (!check_form_key('dnd_forge_configuration')) { $this->fail(400); }
    }
    private function conflict($data, $id, $revision)
    {
        $this->form($data, $id, $revision);
        $this->template->assign_vars(['DND_FORGE_CONFLICT' => true, 'DND_FORGE_ACTION' => $this->route('index')]);
        return $this->render('my_dnd_forge_review.html', 409);
    }
    private function posted_configuration()
    {
        // phpBB escapes HTML in request strings; decoding once restores the submitted JSON.
        $json = html_entity_decode($this->request->variable('configuration', '', true, request_interface::POST), ENT_QUOTES, 'UTF-8');
        $data = $this->decode($json);
        if ($this->request->is_set_post('name'))
        {
            $data['name'] = html_entity_decode($this->request->variable('name', '', true, request_interface::POST), ENT_QUOTES, 'UTF-8');
            $data = $this->decode(forge_configuration::encode($data));
        }
        return $data;
    }
    public function review()
    {
        // Non-mutating bridge: no database/session drafts, even for anonymous users.
        $data = $this->posted_configuration();
        $id = $this->request->variable('saved_id', 0, false, request_interface::POST);
        $revision = $this->request->variable('saved_revision', 0, false, request_interface::POST);
        if ($id < 0 || ($id && $revision < 1) || (!$id && $revision)) { $this->fail(400); }
        if ($id && $this->owner() && $revision !== (int) $this->row($id)['revision'])
        {
            return $this->conflict($data, $id, $revision);
        }
        $this->form($data, $id, $revision);
        return $this->render('my_dnd_forge_review.html');
    }
    public function index()
    {
        if ($this->request->is_set_post('action'))
        {
            $this->post_guard();
            if ($this->request->variable('action', '', false, request_interface::POST) !== 'create') { $this->fail(400); }
            $data = $this->posted_configuration();
            $this->db->sql_transaction('begin');
            // Serialize owner limits on DBs with row locks; SQLite serializes writers itself.
            if ($this->db->get_sql_layer() !== 'sqlite3')
            {
                $lock = $this->db->sql_query('SELECT user_id FROM ' . USERS_TABLE . ' WHERE user_id = ' . $this->owner() . ' FOR UPDATE');
                $this->db->sql_freeresult($lock);
            }
            $result = $this->db->sql_query('SELECT COUNT(*) AS total FROM ' . $this->table . ' WHERE user_id = ' . $this->owner());
            $count = (int) $this->db->sql_fetchfield('total'); $this->db->sql_freeresult($result);
            if ($count >= forge_configuration::MAX_SAVED)
            {
                $this->db->sql_transaction('rollback'); $this->form($data, 0, 0);
                $this->template->assign_var('DND_FORGE_LIMIT', true);
                return $this->render('my_dnd_forge_review.html', 409);
            }
            $this->db->sql_query('INSERT INTO ' . $this->table . ' ' . $this->db->sql_build_array('INSERT', [
                'user_id' => $this->owner(), 'name' => $data['name'], 'configuration' => forge_configuration::encode($data),
                'revision' => 1, 'created_at' => time(), 'updated_at' => time(),
            ]));
            $id = (int) $this->db->sql_nextid(); $this->db->sql_transaction('commit');
            return $this->private_response(new RedirectResponse($this->route('detail', ['forge_id' => $id]), 303));
        }
        if ($this->owner())
        {
            $result = $this->db->sql_query('SELECT forge_id, name FROM ' . $this->table . ' WHERE user_id = ' . $this->owner() . ' ORDER BY updated_at DESC, forge_id DESC');
            while ($row = $this->db->sql_fetchrow($result))
            {
                $this->template->assign_block_vars('forges', ['NAME' => $row['name'],
                    'URL' => $this->route('detail', ['forge_id' => (int) $row['forge_id']]),
                    'OPEN' => $this->route('open', ['forge_id' => (int) $row['forge_id']])]);
            }
            $this->db->sql_freeresult($result);
        }
        return $this->render('my_dnd_forge_index.html');
    }
    public function detail($forge_id)
    {
        $row = $this->row($forge_id);
        if ($this->request->is_set_post('action'))
        {
            $this->post_guard();
            $revision = $this->request->variable('revision', 0, false, request_interface::POST);
            if ($revision !== (int) $row['revision'])
            {
                if ($this->request->variable('action', '', false, request_interface::POST) === 'update')
                { return $this->conflict($this->posted_configuration(), (int) $forge_id, $revision); }
                $this->fail(409);
            }
            $where = ' WHERE forge_id = ' . (int) $forge_id . ' AND user_id = ' . $this->owner() . ' AND revision = ' . $revision;
            $action = $this->request->variable('action', '', false, request_interface::POST);
            if ($action === 'delete') { $sql = 'DELETE FROM ' . $this->table . $where; }
            elseif ($action === 'update')
            {
                $data = $this->posted_configuration();
                $sql = 'UPDATE ' . $this->table . ' SET ' . $this->db->sql_build_array('UPDATE', [
                    'name' => $data['name'], 'configuration' => forge_configuration::encode($data),
                    'revision' => $revision + 1, 'updated_at' => time(),
                ]) . $where;
            }
            else { $this->fail(400); }
            $this->db->sql_query($sql);
            if ($this->db->sql_affectedrows() !== 1)
            {
                if ($action === 'update') { return $this->conflict($data, (int) $forge_id, $revision); }
                $this->fail(409);
            }
            return $this->private_response(new RedirectResponse($action === 'delete' ? $this->route('index') :
                $this->route('detail', ['forge_id' => (int) $forge_id]), 303));
        }
        $this->form($this->decode($row['configuration']), (int) $forge_id, (int) $row['revision']);
        return $this->render('my_dnd_forge_review.html');
    }
    public function open($forge_id)
    {
        $row = $this->row($forge_id);
        $handoff = forge_configuration::open_handoff(
            $this->decode($row['configuration']), (int) $forge_id, $this->user->lang_name === 'pt_br', (int) $row['revision']);
        $this->template->assign_vars([
            'DND_FORGE_TARGET' => $handoff['path'], 'DND_FORGE_QUERY' => $handoff['forge_query'],
            'DND_FORGE_ID' => $handoff['saved_id'], 'DND_FORGE_REVISION' => $handoff['saved_revision'],
            'DND_FORGE_MODEL' => $handoff['visual_model'], 'DND_FORGE_INTENSITY' => $handoff['visual_intensity'],
            'DND_FORGE_TIER' => $handoff['visual_art_tier'], 'DND_FORGE_DURATION' => $handoff['visual_duration'],
            'DND_FORGE_EFFECTS' => $handoff['visual_effects'],
            'DND_FORGE_EFFECT_INTENSITIES' => $handoff['visual_effect_intensities'],
            'DND_FORGE_FOLLOW_EQUIPMENT' => $handoff['visual_follow_equipment'],
        ]);
        return $this->render('my_dnd_forge_open.html');
    }
}
