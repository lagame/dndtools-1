from django.conf.urls import patterns, url


urlpatterns = patterns(
    'dnd.tools.views',

    url(r'^$', 'tools_index', name='tools_index'),
    url(r'^item-creation/$', 'item_creation', name='tools_item_creation'),
    url(r'^ability-scores/$', 'ability_scores', name='tools_ability_scores'),
    url(r'^search/$', 'tool_search', name='tools_search'),
)
