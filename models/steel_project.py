from odoo import models, fields

class SteelProject(models.Model):
    _name = "steel.project"
    _description = "Steel Project"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True, tracking=True)
    partner_id = fields.Many2one('res.partner', string='Client', tracking=True)
    description = fields.Text()
    product_id = fields.Many2one('product.product', string='Default Product')
    estimation_ids = fields.One2many('steel.estimate', 'project_id', string='Estimations')