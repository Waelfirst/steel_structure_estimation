from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)

class SteelEstimate(models.Model):
    _name = "steel.estimate"
    _description = "Estimation (versioned)"

    name = fields.Char(required=True, default=lambda self: "Estimation")
    project_id = fields.Many2one('steel.project', string='Project', required=True, ondelete='cascade')
    date = fields.Date(default=fields.Date.context_today)
    active = fields.Boolean(default=True)
    state = fields.Selection([('draft', 'Draft'), ('confirmed', 'Confirmed')], default='draft')
    version = fields.Integer(default=1)
    note = fields.Text()
    part_ids = fields.One2many('steel.estimate.part', 'estimate_id', string='Parts')
    component_ids = fields.One2many('steel.estimate.component', 'estimate_id', string='Components')
    operation_ids = fields.One2many('steel.estimate.operation', 'estimate_id', string='Operations')
    operation_workorder_ids = fields.One2many('steel.operation.workorder', 'estimate_id', string='Operation to Workorders')

    def action_confirm(self):
        for rec in self:
            rec.state = 'confirmed'

    def action_open_create_workorders_wizard(self):
        """Open the Create Work Orders wizard for this estimate.
        Called from a form button with type='object'.
        """
        self.ensure_one()
        return {
            'name': _('Create Work Orders'),
            'type': 'ir.actions.act_window',
            'res_model': 'steel.create.workorders.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_estimate_id': self.id},
        }

    def create_workorders_for_parts(self, part_ids):
        """Create Manufacturing Orders (mrp.production) for selected parts and map estimate ops to workorders.

        - Creates MO with BOM if found.
        - Confirms MO to force workorder creation where routing exists.
        - Maps estimate.operation -> mrp.workorder by pair order when workorders exist.
        """
        self = self.ensure_one()
        mrp_prods_env = self.env['mrp.production']
        created_mos = mrp_prods_env.browse()
        for part in self.env['steel.estimate.part'].browse(part_ids):
            if not part.product_id:
                raise ValidationError(_("Part %s has no product set.") % (part.name or _('(no name)')))
            bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', part.product_id.product_tmpl_id.id)], limit=1)
            mo_vals = {
                'product_id': part.product_id.id,
                'product_qty': part.quantity or 1.0,
                'product_uom_id': part.product_id.uom_id.id,
                'origin': "Estimate/%s" % (self.name or ''),
                'company_id': self.env.company.id,
            }
            if bom:
                mo_vals['bom_id'] = bom.id
                if getattr(bom, 'routing_id', False):
                    mo_vals['routing_id'] = bom.routing_id.id
            mo = mrp_prods_env.create(mo_vals)
            created_mos |= mo
            try:
                mo.action_confirm()
            except Exception as e:
                _logger.exception("Could not confirm MO %s: %s", mo.id, e)

        # Create mapping records between estimate operations and created workorders where possible
        mapped_model = self.env['steel.operation.workorder']
        for mo in created_mos:
            # match parts in this estimate by product
            parts_for_mo = self.part_ids.filtered(lambda p: p.product_id == mo.product_id)
            for part in parts_for_mo:
                est_ops = self.operation_ids.filtered(lambda o: o.part_id == part).sorted('id')
                wo_candidates = mo.workorder_ids.sorted('sequence') if mo.workorder_ids else self.env['mrp.workorder']
                for est_op, wo in zip(est_ops, wo_candidates):
                    mapped_model.create({
                        'estimate_id': self.id,
                        'estimate_operation_id': est_op.id,
                        'workorder_id': wo.id,
                        'production_id': mo.id,
                        'part_id': part.id,
                    })
        return {
            'name': _('Created Manufacturing Orders'),
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', created_mos.ids)],
        }


class SteelEstimatePart(models.Model):
    _name = "steel.estimate.part"
    _description = "Estimated Part (semi-product)"

    estimate_id = fields.Many2one('steel.estimate', required=True, ondelete='cascade')
    name = fields.Char(required=True)
    product_id = fields.Many2one('product.product', string='Product')
    quantity = fields.Float(default=1.0)
    unit_id = fields.Many2one('uom.uom', string='Unit', related='product_id.uom_id', store=True)
    note = fields.Text()

    _sql_constraints = [
        ('estimate_part_unique', 'unique(estimate_id, product_id, name)', 'Part already exists in this estimate.')
    ]


class SteelEstimateComponent(models.Model):
    _name = "steel.estimate.component"
    _description = "Estimated Component (raw material)"

    estimate_id = fields.Many2one('steel.estimate', required=True, ondelete='cascade')
    part_id = fields.Many2one('steel.estimate.part', string='Part', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Material', required=True)
    quantity = fields.Float(default=0.0)
    unit_id = fields.Many2one('uom.uom', string='Unit', related='product_id.uom_id', store=True)


class SteelEstimateOperation(models.Model):
    _name = "steel.estimate.operation"
    _description = "Estimated Operation (man-hours, machine-time)"

    estimate_id = fields.Many2one('steel.estimate', required=True, ondelete='cascade')
    part_id = fields.Many2one('steel.estimate.part', string='Part', ondelete='cascade', required=True)
    name = fields.Char(string='Operation', required=True)
    routing_id = fields.Many2one('mrp.routing', string='Routing (optional)')
    operation_ref = fields.Char(string='Operation Reference (optional)')
    worker_qty = fields.Float(string='Workers', default=1.0)
    machine_qty = fields.Float(string='Machines', default=0.0)
    time_hours = fields.Float(string='Estimated Hours', default=0.0)
    note = fields.Text()