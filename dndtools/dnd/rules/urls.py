# -*- coding: utf-8 -*-

from django.conf.urls import patterns, url


urlpatterns = patterns(
    'dnd.rules.views',

    url(r'^conditions/$', 'condition_list', name='rule_condition_list'),
    url(r'^conditions/(?P<condition_id>\d+)/$', 'condition_detail', name='rule_condition_detail'),
    url(
        r'^alignment-and-description/$',
        'alignment_and_description',
        name='alignment_and_description',
    ),

    # Combat hierarchy (dndtools.one-style): /rules/combat/special-attacks/…
    url(r'^combat/$', 'combat_index', name='combat_index'),
    url(
        r'^combat/special-attacks/$',
        'combat_special_attack_list',
        name='combat_special_attack_list',
    ),
    url(
        r'^combat/special-attacks/(?P<rule_slug>[^/]+)--(?P<rule_id>\d+)/$',
        'combat_special_attack_detail',
        name='combat_special_attack_detail',
    ),

    # rules list
    url(
        r'^$',
        'rule_list',
        name='rule_list',
    ),

    # legacy book-scoped rule pages (redirect when the rule has a section path)
    url(
        r'^(?P<rulebook_slug>[^/]+)--(?P<rulebook_id>\d+)/(?P<rule_slug>[^/]+)--(?P<rule_id>\d+)/$',
        'rule_detail',
        name='rule_detail',
    ),

)
