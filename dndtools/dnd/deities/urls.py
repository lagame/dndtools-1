# -*- coding: utf-8 -*-

from django.conf.urls import patterns, url


urlpatterns = patterns(
    'dnd.deities.views',

    # deities
    url(
        r'^$',
        'deity_list',
        name='deity_list',
    ),
    url(r'^pantheons/$', 'pantheon_list', name='pantheon_list'),
    url(r'^pantheons/(?P<pantheon_slug>[^/]+)/$', 'pantheon_detail', name='pantheon_detail'),
    url(r'^portfolios/$', 'portfolio_list', name='deity_portfolio_list'),
    url(r'^portfolios/(?P<portfolio_slug>[^/]+)/$', 'portfolio_detail', name='deity_portfolio_detail'),
    # deities > detail
    url(
        r'^(?P<deity_slug>[^/]+)/$',
        'deity_detail',
        name='deity_detail',
    ),
)
