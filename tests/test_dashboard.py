# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo import fields

class TestDSSDashboard(TransactionCase):

    def setUp(self):
        super().setUp()
        Partner = self.env['res.partner']
        self.p1 = Partner.create({'name': 'KH A'})
        self.p2 = Partner.create({'name': 'KH B'})
        Cust = self.env['dsscustomers.dsscustomers']
        self.c1 = Cust.create({'khachhang_id': self.p1.id, 'danhgiakh': 'tiemnang'})
        self.c2 = Cust.create({'khachhang_id': self.p2.id, 'danhgiakh': 'kyhd', 'phihopdong': 1000})
        self.env['dsscustomers.ketoan'].create({
            'khachhangkt_ids': self.c2.id,
            'giaidoantt': 'Đợt 1',
            'sotientt': 600,
            'ngaytt': fields.Date.today(),
        })

    def test_kpi_basic(self):
        wiz = self.env['dsscustomers.dashboard'].create({})
        self.assertGreaterEqual(wiz.new_customers, 2)
        self.assertGreaterEqual(wiz.potential_customers, 1)
        self.assertGreaterEqual(wiz.signed_customers, 1)
        self.assertGreaterEqual(wiz.revenue_expected, 1000)
        self.assertGreaterEqual(wiz.revenue_received, 600)
