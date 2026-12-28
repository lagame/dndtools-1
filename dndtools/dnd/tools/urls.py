from django.conf.urls import patterns, url
from dnd.tools.discovery import discover_items
from dnd.tools.forge_views import forge_view


urlpatterns = patterns(
    'dnd.tools.views',

    url(r'^$', 'tools_index', name='tools_index'),
    url(r'^item-creation/$', 'item_creation', name='tools_item_creation'),
    url(r'^item-upgrades/$', 'item_upgrades', name='tools_item_upgrades'),
    url(r'^ability-scores/$', 'ability_scores', name='tools_ability_scores'),
    url(r'^search/$', 'tool_search', name='tools_search'),
    url(r'^discover/$', discover_items, name='tools_discover'),
    url(r'^forge/$', forge_view, name='tools_forge'),
)
