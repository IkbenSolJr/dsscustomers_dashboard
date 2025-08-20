# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime, time

def _dt_start(date):
    if not date:
        return False
    return fields.Datetime.to_string(datetime.combine(date, time.min))

def _dt_end(date):
    if not date:
        return False
    return fields.Datetime.to_string(datetime.combine(date, time.max))

class DSSDashboard(models.TransientModel):
    _name = 'dsscustomers.dashboard'
    _description = 'DSS Customers Dashboard'
    _transient_max_hours = 48

    # Filters (mặc định KHÔNG set ngày -> xem toàn bộ lịch sử)
    name = fields.Char(default='Dashboard', readonly=True)
    date_from = fields.Date(string='From', default=False)
    date_to = fields.Date(string='To', default=False)
    team_id = fields.Many2one('hr.department', string='Team')
    sale_user_id = fields.Many2one('res.users', string='Sale')
    cs_user_id = fields.Many2one('res.users', string='CS')
    pro_user_id = fields.Many2one('res.users', string='Processing')
    visa = fields.Selection(selection=[
        ('482', '482'), ('482dama', '482 DAMA'), ('462', '462'), ('500', '500'),
        ('600', '600'), ('186', '186'), ('186dama', '186 DAMA'), ('403', '403'),
        ('407', '407'), ('494', '494'), ('dubai', 'Dubai'), ('caworkpermit', 'Canada Work Permit'),
        ('ca', 'Canada'), ('uc', 'Úc'), ('nz', 'NZ'), ('laodong', 'Lao động'),
        ('dulich', 'Du lịch'), ('khac', 'Khác')
    ], string='Visa')
    quocgiabook = fields.Selection(selection=[
        ('uc', 'Úc'), ('canada', 'Canada'), ('newzealand', 'New Zealand'),
        ('dubai', 'Dubai'), ('ireland', 'Ireland'), ('balan', 'Ba Lan')
    ], string='Quốc gia')
    currency_id = fields.Many2one('res.currency', string='Currency',
                                  default=lambda self: self.env.company.currency_id.id)

    # SALE KPI
    new_customers = fields.Integer(string='KH mới', compute='_compute_metrics', store=False)
    potential_customers = fields.Integer(string='KH tiềm năng', compute='_compute_metrics', store=False)
    signed_customers = fields.Integer(string='KH ký HĐ', compute='_compute_metrics', store=False)
    conversion_rate = fields.Float(string='Tỷ lệ ký HĐ (%)', compute='_compute_metrics', store=False, digits=(16, 2))

    revenue_expected = fields.Monetary(string='Giá trị HĐ (ký)', currency_field='currency_id', compute='_compute_metrics', store=False)
    revenue_received = fields.Monetary(string='Doanh thu đã thu', currency_field='currency_id', compute='_compute_metrics', store=False)

    # Accounting KPI
    paid_full_customers = fields.Integer(string='KH đã thanh toán đủ', compute='_compute_metrics', store=False)
    debt_customers = fields.Integer(string='KH còn nợ', compute='_compute_metrics', store=False)
    stage1_count = fields.Integer(string='Đợt 1', compute='_compute_metrics', store=False)
    stage2_count = fields.Integer(string='Đợt 2', compute='_compute_metrics', store=False)

    # CS KPI
    cs_active = fields.Integer(string='CS Active', compute='_compute_metrics', store=False)
    cs_granted = fields.Integer(string='Visa Granted', compute='_compute_metrics', store=False)
    cs_thanhly = fields.Integer(string='Đã Thanh lý', compute='_compute_metrics', store=False)
    cs_dangthanhly = fields.Integer(string='Đang Thanh lý', compute='_compute_metrics', store=False)
    cs_tamhoan = fields.Integer(string='Tạm hoãn', compute='_compute_metrics', store=False)

    # Processing - Du học
    study_inprogress = fields.Integer(string='Du học đang xử lý', compute='_compute_metrics', store=False)
    study_granted = fields.Integer(string='Du học Granted', compute='_compute_metrics', store=False)
    study_refused = fields.Integer(string='Du học Refused', compute='_compute_metrics', store=False)

    # Processing - Nghề (XKLĐ)
    work_inprogress = fields.Integer(string='XKLĐ đang xử lý', compute='_compute_metrics', store=False)
    work_granted = fields.Integer(string='XKLĐ Granted', compute='_compute_metrics', store=False)
    work_refused = fields.Integer(string='XKLĐ Refused', compute='_compute_metrics', store=False)

    # Training English
    english_completed = fields.Integer(string='TA hoàn thành', compute='_compute_metrics', store=False)
    english_inprogress = fields.Integer(string='TA đang học', compute='_compute_metrics', store=False)
    english_completion_rate = fields.Float(string='Tỷ lệ hoàn thành TA (%)', compute='_compute_metrics', store=False, digits=(16, 2))

    # Training Work
    worktrain_completed = fields.Integer(string='Nghề hoàn thành', compute='_compute_metrics', store=False)
    worktrain_inprogress = fields.Integer(string='Nghề đang học', compute='_compute_metrics', store=False)
    worktrain_completion_rate = fields.Float(string='Tỷ lệ hoàn thành Nghề (%)', compute='_compute_metrics', store=False, digits=(16, 2))

    # ---------- internal helpers (ALL-TIME) ----------
    def _customer_domain_alltime(self):
        """Không lọc theo ngày -> trả về toàn bộ lịch sử, nhưng vẫn áp dụng các filter phòng ban/người/visa/quốc gia."""
        d = []
        if self.team_id:
            d.append(('teamphutrach', '=', self.team_id.id))
        if self.sale_user_id:
            d.append(('user_id', '=', self.sale_user_id.id))
        if self.cs_user_id:
            d.append(('usercs_id', '=', self.cs_user_id.id))
        if self.pro_user_id:
            d.append(('userpro_id', '=', self.pro_user_id.id))
        if self.visa:
            d.append(('visa', '=', self.visa))
        if self.quocgiabook:
            d.append(('quocgiabook', '=', self.quocgiabook))
        return d

    def _ketoan_domain_alltime(self):
        """Kế toán: chỉ lọc theo ngày TT nếu được nhập; luôn join theo KH all-time (không theo create_date)."""
        d = []
        if self.date_from:
            d.append(('ngaytt', '>=', self.date_from))
        if self.date_to:
            d.append(('ngaytt', '<=', self.date_to))
        nf = self._customer_domain_alltime()
        if nf:
            cust_ids = self.env['dsscustomers.dsscustomers'].search(nf).ids
            d.append(('khachhangkt_ids', 'in', cust_ids or [0]))
        return d

    @api.depends('date_from','date_to','team_id','sale_user_id','cs_user_id','pro_user_id','visa','quocgiabook')
    def _compute_metrics(self):
        Customer = self.env['dsscustomers.dsscustomers'].sudo()
        KT = self.env['dsscustomers.ketoan'].sudo()
        RegEN = self.env['dsscustomers.register'].sudo()
        RegWK = self.env['dsscustomers.registerwork'].sudo()
        ProcStudy = self.env['dsscustomers.processing.duhoc'].sudo()
        ProcWork = self.env['dsscustomers.processing.nghe'].sudo()

        for rec in self:
            cdom = rec._customer_domain_alltime()
            base_cids = Customer.search(cdom).ids

            # Sale KPIs (ALL-TIME)
            rec.new_customers = Customer.search_count(cdom)
            rec.potential_customers = Customer.search_count(cdom + [('danhgiakh','=','tiemnang')])
            rec.signed_customers = Customer.search_count(cdom + [('danhgiakh','=','kyhd')])
            rec.conversion_rate = (rec.signed_customers / rec.potential_customers * 100.0) if rec.potential_customers else 0.0

        # OLD gây lỗi do aggregate totaltt

            # Expected: sum phihopdong of signed customers (ALL-TIME)
        #    signed_ids = Customer.search(cdom + [('danhgiakh','=','kyhd')]).ids
        #    if signed_ids:
        #        sums = Customer.read_group([('id','in', signed_ids)], ['phihopdong:sum','totaltt:sum'], [])
        #        rec.revenue_expected = sums and sums[0].get('phihopdong_sum', 0.0) or 0.0
        #    else:
        #        rec.revenue_expected = 0.0
        # --- NEW (tính bằng Python, không aggregate totaltt)
            signed_recs = Customer.search(cdom + [('danhgiakh', '=', 'kyhd')])
            rec.revenue_expected = sum((c.phihopdong or 0.0) for c in signed_recs)

        # Nếu sau này cần tổng totaltt của KH đã ký, dùng biến dưới (hiện chưa dùng ở dashboard):
        # totaltt_sum = sum((c.totaltt or 0.0) for c in signed_recs)
        
            # Received: sum sotientt, theo ngày TT nếu có nhập, ngược lại ALL-TIME
            kdom = rec._ketoan_domain_alltime()
            sums_kt = KT.read_group(kdom, ['sotientt:sum'], [])
            rec.revenue_received = sums_kt and sums_kt[0].get('sotientt_sum', 0.0) or 0.0

            # Paid full vs Debt (ALL-TIME)
            custs = Customer.search(cdom)
            paid_full = 0
            debt = 0
            for c in custs:
                if c.phihopdong and c.totaltt and c.totaltt >= c.phihopdong:
                    paid_full += 1
                elif (c.phihopdong or 0.0) > (c.totaltt or 0.0):
                    debt += 1
            rec.paid_full_customers = paid_full
            rec.debt_customers = debt

            # Payment stages (theo ngày TT nếu có)
            rec.stage1_count = KT.search_count(kdom + [('giaidoantt','=','Đợt 1'), ('sotientt','>', 0)])
            rec.stage2_count = KT.search_count(kdom + [('giaidoantt','=','Đợt 2'), ('sotientt','>', 0)])

            # CS statuses (ALL-TIME)
            rec.cs_active = Customer.search_count(cdom + [('trangthaics','=','active')])
            rec.cs_granted = Customer.search_count(cdom + [('trangthaics','=','dahoanthanh')])
            rec.cs_thanhly = Customer.search_count(cdom + [('trangthaics','=','thanhly')])
            rec.cs_dangthanhly = Customer.search_count(cdom + [('trangthaics','=','dangthanhly')])
            rec.cs_tamhoan = Customer.search_count(cdom + [('trangthaics','=','tamhoan')])

            # Processing - Study (ALL-TIME)
            rec.study_inprogress = ProcStudy.search_count([('khachhangdh_ids','in', base_cids), ('nhankqpv','=', False)])
            rec.study_granted = ProcStudy.search_count([('khachhangdh_ids','in', base_cids), ('nhankqpv','=','grant')])
            rec.study_refused = ProcStudy.search_count([('khachhangdh_ids','in', base_cids), ('nhankqpv','=','refuse')])

            # Processing - Work (ALL-TIME)
            work_ids = ProcWork.search([('khachhangnghe_ids','in', base_cids)])
            rec.work_granted = len(work_ids.filtered(lambda w: w.hsvisa == 'granted'))
            rec.work_refused = len(work_ids.filtered(lambda w: w.hsvisa == 'refused'))
            rec.work_inprogress = len(work_ids) - (rec.work_granted + rec.work_refused)

            # Training English (ALL-TIME)
            rec.english_completed = RegEN.search_count([('sinhvien_ids','in', base_cids), ('tylehoanthanh','=','100')])
            total_en = RegEN.search_count([('sinhvien_ids','in', base_cids)])
            rec.english_inprogress = max(total_en - rec.english_completed, 0)
            rec.english_completion_rate = (rec.english_completed / total_en * 100.0) if total_en else 0.0

            # Training Work (ALL-TIME)
            rec.worktrain_completed = RegWK.search_count([('sinhvien_ids','in', base_cids), ('tylehoanthanhnghe','=','100')])
            total_wk = RegWK.search_count([('sinhvien_ids','in', base_cids)])
            rec.worktrain_inprogress = max(total_wk - rec.worktrain_completed, 0)
            rec.worktrain_completion_rate = (rec.worktrain_completed / total_wk * 100.0) if total_wk else 0.0

    # ---------- action helpers ----------
    def _act_open_customers(self, domain, name=_('Customers')):
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'dsscustomers.dsscustomers',
            'view_mode': 'tree,form',
            'domain': domain,
            'target': 'current',
        }

    def _act_open_ketoan(self, domain, name=_('Payments')):
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'dsscustomers.ketoan',
            'view_mode': 'tree,form',
            'domain': domain,
            'target': 'current',
        }

    # ---------- smart button actions (ALL-TIME) ----------
    def action_open_new_customers(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime(), _('KH mới (tất cả thời gian)'))

    def action_open_potential(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('danhgiakh','=','tiemnang')], _('KH tiềm năng'))

    def action_open_signed(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('danhgiakh','=','kyhd')], _('KH ký HĐ'))

    def action_open_paid_full(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).filtered(
            lambda c: (c.phihopdong or 0.0) <= (c.totaltt or 0.0)
        ).ids
        return self._act_open_customers([('id','in', cust_ids)], _('KH đã thanh toán đủ'))

    def action_open_debt(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).filtered(
            lambda c: (c.totaltt or 0.0) < (c.phihopdong or 0.0)
        ).ids
        return self._act_open_customers([('id','in', cust_ids)], _('KH còn nợ'))

    def action_open_stage1(self):
        self.ensure_one()
        return self._act_open_ketoan(self._ketoan_domain_alltime() + [('giaidoantt','=','Đợt 1'), ('sotientt','>',0)], _('Thanh toán Đợt 1'))

    def action_open_stage2(self):
        self.ensure_one()
        return self._act_open_ketoan(self._ketoan_domain_alltime() + [('giaidoantt','=','Đợt 2'), ('sotientt','>',0)], _('Thanh toán Đợt 2'))

    def action_open_cs_active(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('trangthaics','=','active')], _('KH Active'))

    def action_open_cs_granted(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('trangthaics','=','dahoanthanh')], _('Visa Granted'))

    def action_open_cs_thanhly(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('trangthaics','=','thanhly')], _('Đã Thanh lý'))

    def action_open_cs_dangthanhly(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('trangthaics','=','dangthanhly')], _('Đang Thanh lý'))

    def action_open_cs_tamhoan(self):
        self.ensure_one()
        return self._act_open_customers(self._customer_domain_alltime() + [('trangthaics','=','tamhoan')], _('Tạm hoãn'))

    def action_open_study_processing(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('Du học đang xử lý'),
            'res_model': 'dsscustomers.processing.duhoc',
            'view_mode': 'tree,form',
            'domain': [('khachhangdh_ids','in', cust_ids), ('nhankqpv','=', False)],
            'target': 'current',
        }

    def action_open_study_result(self, result=False):
        self.ensure_one()
        result = result or self.env.context.get('result_filter')
        if result not in ('grant', 'refuse'):
            raise UserError(_("Giá trị 'result' không hợp lệ: %s") % (result,))
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('Du học: %s') % (result,),
            'res_model': 'dsscustomers.processing.duhoc',
            'view_mode': 'tree,form',
            'domain': [('khachhangdh_ids','in', cust_ids), ('nhankqpv','=', result)],
            'target': 'current',
        }

    def action_open_work_processing(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        work_ids = self.env['dsscustomers.processing.nghe'].sudo().search([('khachhangnghe_ids','in', cust_ids)])
        open_ids = work_ids.filtered(lambda w: w.hsvisa not in ('granted','refused')).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('XKLĐ đang xử lý'),
            'res_model': 'dsscustomers.processing.nghe',
            'view_mode': 'tree,form',
            'domain': [('id','in', open_ids)],
            'target': 'current',
        }

    def action_open_work_result(self, result=False):
        self.ensure_one()
        result = result or self.env.context.get('result_filter')
        if result not in ('granted', 'refused'):
            raise UserError(_("Giá trị 'result' không hợp lệ: %s") % (result,))
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('XKLĐ: %s') % (result,),
            'res_model': 'dsscustomers.processing.nghe',
            'view_mode': 'tree,form',
            'domain': [('khachhangnghe_ids','in', cust_ids), ('hsvisa','=', result)],
            'target': 'current',
        }

    def action_open_english_completed(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('TA hoàn thành'),
            'res_model': 'dsscustomers.register',
            'view_mode': 'tree,form',
            'domain': [('sinhvien_ids','in', cust_ids), ('tylehoanthanh','=','100')],
            'target': 'current',
        }

    def action_open_english_inprogress(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('TA đang học'),
            'res_model': 'dsscustomers.register',
            'view_mode': 'tree,form',
            'domain': [('sinhvien_ids','in', cust_ids), ('tylehoanthanh','!=','100')],
            'target': 'current',
        }

    def action_open_worktrain_completed(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nghề hoàn thành'),
            'res_model': 'dsscustomers.registerwork',
            'view_mode': 'tree,form',
            'domain': [('sinhvien_ids','in', cust_ids), ('tylehoanthanhnghe','=','100')],
            'target': 'current',
        }

    def action_open_worktrain_inprogress(self):
        self.ensure_one()
        cust_ids = self.env['dsscustomers.dsscustomers'].sudo().search(self._customer_domain_alltime()).ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nghề đang học'),
            'res_model': 'dsscustomers.registerwork',
            'view_mode': 'tree,form',
            'domain': [('sinhvien_ids','in', cust_ids), ('tylehoanthanhnghe','!=','100')],
            'target': 'current',
        }
