from odoo.tests.common import TransactionCase
from odoo.tests import tagged
import base64
import io

try:
    import openpyxl
except Exception:
    openpyxl = None

@tagged('post_install', '-at_install')
class TestEstimateMO(TransactionCase):

    def setUp(self):
        super().setUp()
        if not openpyxl:
            self.skipTest("openpyxl not available in test environment")
        Product = self.env['product.product']
        Uom = self.env['uom.uom'].search([], limit=1)
        self.product = Product.create({'name': 'Test SemiProduct', 'type': 'product', 'uom_id': Uom.id})
        Project = self.env['steel.project']
        Estimate = self.env['steel.estimate']
        self.project = Project.create({'name': 'Test Project'})
        self.estimate = Estimate.create({'name': 'Est1', 'project_id': self.project.id})
        self.part = self.env['steel.estimate.part'].create({
            'estimate_id': self.estimate.id,
            'name': 'Part A',
            'product_id': self.product.id,
            'quantity': 2.0,
        })
        self.operation = self.env['steel.estimate.operation'].create({
            'estimate_id': self.estimate.id,
            'part_id': self.part.id,
            'name': 'Cutting',
            'time_hours': 1.5
        })

    def test_create_mos_for_parts(self):
        action = self.estimate.create_workorders_for_parts([self.part.id])
        prod_model = self.env['mrp.production']
        mos = prod_model.search([('origin', 'ilike', self.estimate.name)])
        self.assertTrue(mos, "Manufacturing order should be created by the helper")

    def test_import_wizard_sample_xlsx(self):
        import openpyxl as opx
        wb = opx.Workbook()
        ws = wb.active
        ws.append(['Part', 'Product', 'Quantity'])
        ws.append(['Part A', self.product.name, 2])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        binary = base64.b64encode(buf.read())
        wizard = self.env['steel.import.xlsx.wizard'].create({
            'file': binary,
            'filename': 'sample.xlsx',
            'estimate_id': self.estimate.id,
            'import_type': 'parts'
        })
        wizard.action_import()
        parts = self.env['steel.estimate.part'].search([('estimate_id', '=', self.estimate.id), ('name', '=', 'Part A')])
        self.assertTrue(parts, "Import should create or find 'Part A' entry")