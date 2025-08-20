# -*- coding: utf-8 -*-
{
    'name': 'DSS Customers Dashboard',
    'summary': 'Realtime dashboards for DSS Education (Sale, CS, Processing, Training, Finance)',
    'version': '15.0.1.0.0',
    'category': 'Reporting',
    'author': 'DSS Education',
    'website': 'https://dsseducation.com',
    'depends': ['base', 'mail', 'hr', 'crm', 'board', 'web', 'dsscustomers'],
    'data': [
        'security/dashboard_security.xml',
        'security/ir.model.access.csv',
        'views/dashboard_views.xml',
        'data/dashboard_actions.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'dsscustomers_dashboard/static/src/css/dashboard.css',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
