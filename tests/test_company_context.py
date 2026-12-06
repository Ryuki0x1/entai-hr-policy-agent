"""Consistency of the fictional reporting chart and demo fixtures."""
import json
import unittest

from core.runtime import ROOT


class CompanyContextTests(unittest.TestCase):
    def test_employee_manager_and_reviewer_references_resolve(self):
        company = json.loads((ROOT / 'domains/company.json').read_text(encoding='utf-8'))
        employees = json.loads((ROOT / 'domains/hr/employees.json').read_text(encoding='utf-8'))
        chart = company['org_chart']
        by_id = {person['id']: person for person in chart}
        self.assertEqual(len(by_id), len(chart))
        self.assertTrue(company['fictional'])
        for employee in employees:
            with self.subTest(employee=employee['employee_id']):
                person = by_id[employee['employee_id']]
                manager = by_id[employee['manager_id']]
                reviewer = by_id[employee['reviewer_id']]
                self.assertEqual(person['name'], employee['name'])
                self.assertEqual(person['reports_to'], manager['id'])
                self.assertEqual(manager['role'], employee['manager_role'])
                self.assertEqual(reviewer['department'], 'People Operations')


if __name__ == '__main__':
    unittest.main()
