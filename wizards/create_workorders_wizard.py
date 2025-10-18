from odoo import models, fields
from odoo.exceptions import UserError

class CreateWorkordersWizard(models.TransientModel):
    _name = "steel.create.workorders.wizard"
    _description = "Wizard to create MOs / Workorders from Estimate Parts"

    estimate_id = fields.Many2one('steel.estimate', string='Estimate', required=True)
    part_ids = fields.Many2many('steel.estimate.part', string='Parts')

    def action_create_workorders(self):
        if not self.estimate_id:
            raise UserError("Please select an estimate.")
        parts = self.part_ids or self.estimate_id.part_ids
        return self.estimate_id.create_workorders_for_parts(parts.ids)