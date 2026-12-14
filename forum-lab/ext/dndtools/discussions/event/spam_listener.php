<?php
namespace dndtools\discussions\event;

use Symfony\Component\EventDispatcher\EventSubscriberInterface;

class spam_listener implements EventSubscriberInterface
{
    private $request;
    private $user;
    private $guard;

    public function __construct($request, $user, $guard)
    {
        $this->request = $request;
        $this->user = $user;
        $this->guard = $guard;
    }

    public static function getSubscribedEvents()
    {
        return [
            'core.user_setup' => 'language',
            'core.ucp_register_data_after' => 'registration',
            'core.posting_modify_submission_errors' => 'posting',
        ];
    }

    public function language($event)
    {
        $sets = $event['lang_set_ext'];
        $sets[] = ['ext_name' => 'dndtools/discussions', 'lang_set' => 'antispam'];
        $event['lang_set_ext'] = $sets;
    }

    public function registration($event)
    {
        if (!$event['submit'] || $event['error']) return;
        $error = $event['error'];
        if ($this->request->variable('dnd_contact_website', '', true) !== '')
        {
            $error[] = $this->user->lang('DND_SPAM_REGISTRATION');
        }
        $event['error'] = $error;
    }

    public function posting($event)
    {
        if (!$event['submit'] || $event['error'] || !in_array($event['mode'], ['post', 'reply', 'quote', 'edit'], true)) return;
        $reason = $this->guard->check($this->user->data, $this->request->variable('message', '', true),
            $event['mode'] === 'edit' ? (int) $event['post_id'] : 0, 0, $event['mode'] === 'edit');
        if ($reason)
        {
            $errors = $event['error'];
            $errors[] = $this->user->lang($reason);
            $event['error'] = $errors;
        }
    }
}
