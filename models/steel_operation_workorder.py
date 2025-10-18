from odoo import models, fields

class SteelOperationWorkorder(models.Model):
    _name = "steel.operation.workorder"
    _description = "Mapping between Estimate Operation and mrp Workorder"

    estimate_id = fields.Many2one('steel.estimate', string='Estimate', ondelete='cascade')
    estimate_operation_id = fields.Many2one('steel.estimate.operation', string='Estimate Operation', ondelete='cascade')
    part_id = fields.Many2one('steel.estimate.part', string='Part')
    production_id = fields.Many2one('mrp.production', string='Manufacturing Order')
    workorder_id = fields.Many2one('mrp.workorder', string='Workorder')
    note = fields.Text()