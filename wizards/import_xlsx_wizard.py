from odoo import models, fields
from odoo.exceptions import UserError
import base64
import io

try:
    import openpyxl
except Exception:
    openpyxl = None

class ImportXLSXWizard(models.TransientModel):
    _name = "steel.import.xlsx.wizard"
    _description = "Import XLSX for Estimates"

    file = fields.Binary("XLSX File", required=True)
    filename = fields.Char()
    estimate_id = fields.Many2one('steel.estimate', string='Estimate', required=True)
    import_type = fields.Selection([('parts','Parts'),('components','Components'),('operations','Operations')], default='parts')

    def action_import(self):
        if not openpyxl:
            raise UserError("Python package openpyxl is required to import XLSX. Install it on the server.")
        wb = openpyxl.load_workbook(filename=io.BytesIO(base64.b64decode(self.file)), data_only=True)
        sheet = wb.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            raise UserError("The uploaded file is empty.")
        header = [str(x).strip() if x is not None else '' for x in rows[0]]
        data_rows = rows[1:]
        if self.import_type == 'parts':
            model = self.env['steel.estimate.part']
            for r in data_rows:
                vals = {}
                for c, h in enumerate(header):
                    if h.lower() in ('name','part','part name'):
                        vals['name'] = r[c]
                    if h.lower() in ('product','product_code','product_id'):
                        prod = None
                        if r[c]:
                            prod = self.env['product.product'].search([('default_code','=',str(r[c]))], limit=1)
                            if not prod:
                                prod = self.env['product.product'].search([('name','ilike',str(r[c]))], limit=1)
                            if prod:
                                vals['product_id'] = prod.id
                    if h.lower() in ('quantity','qty'):
                        vals['quantity'] = r[c] or 0.0
                vals['estimate_id'] = self.estimate_id.id
                model.create(vals)
        elif self.import_type == 'components':
            model = self.env['steel.estimate.component']
            for r in data_rows:
                vals = {'estimate_id': self.estimate_id.id}
                for c, h in enumerate(header):
                    if h.lower() in ('part','part name'):
                        part = self.env['steel.estimate.part'].search([('name','=',str(r[c])),('estimate_id','=',self.estimate_id.id)], limit=1)
                        if part:
                            vals['part_id'] = part.id
                    if h.lower() in ('product','material'):
                        prod = None
                        if r[c]:
                            prod = self.env['product.product'].search([('default_code','=',str(r[c]))], limit=1)
                            if not prod:
                                prod = self.env['product.product'].search([('name','ilike',str(r[c]))], limit=1)
                            if prod:
                                vals['product_id'] = prod.id
                    if h.lower() in ('quantity','qty'):
                        vals['quantity'] = r[c] or 0.0
                model.create(vals)
        else:
            model = self.env['steel.estimate.operation']
            for r in data_rows:
                vals = {'estimate_id': self.estimate_id.id}
                for c, h in enumerate(header):
                    if h.lower() in ('part','part name'):
                        part = self.env['steel.estimate.part'].search([('name','=',str(r[c])),('estimate_id','=',self.estimate_id.id)], limit=1)
                        if part:
                            vals['part_id'] = part.id
                    if h.lower() in ('operation','name'):
                        vals['name'] = r[c]
                    if h.lower() in ('workers','worker'):
                        vals['worker_qty'] = r[c] or 0.0
                    if h.lower() in ('machines','machine'):
                        vals['machine_qty'] = r[c] or 0.0
                    if h.lower() in ('hours','time','time_hours'):
                        vals['time_hours'] = r[c] or 0.0
                model.create(vals)
        return {'type': 'ir.actions.act_window_close'}