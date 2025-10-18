from odoo import models, fields

class OperationActualWizard(models.TransientModel):
    _name = "steel.operation.actual.wizard"
    _description = "Operations Actual Matrix Wizard Filter"

    partner_id = fields.Many2one('res.partner', string='Client')
    project_id = fields.Many2one('steel.project', string='Project')
    product_ids = fields.Many2many('product.product', string='Products')

    def action_show_matrix(self):
        domain = []
        if self.project_id:
            domain += [('estimate_id.project_id', '=', self.project_id.id)]
        if self.partner_id:
            domain += [('estimate_id.project_id.partner_id', '=', self.partner_id.id)]
        if self.product_ids:
            domain += [('product_id', 'in', self.product_ids.ids)]
        parts = self.env['steel.estimate.part'].search(domain)
        return {
            'name': 'Operations Actual Matrix',
            'type': 'ir.actions.act_window',
            'res_model': 'steel.operation.actual',
            'view_mode': 'tree,form',
            'domain': [('part_id', 'in', parts.ids)],
        }


class SteelOperationActual(models.Model):
    _name = "steel.operation.actual"
    _description = "Actual operations recorded per work order / part"

    operation_id = fields.Many2one('steel.estimate.operation', string='Estimated Operation')
    part_id = fields.Many2one('steel.estimate.part', string='Part')
    workorder_id = fields.Many2one('mrp.workorder', string='Workorder')
    actual_hours = fields.Float()
    actual_workers = fields.Float()
    actual_machines = fields.Float()
    note = fields.Text()