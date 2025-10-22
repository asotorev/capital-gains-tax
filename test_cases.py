#!/usr/bin/env python3
"""
Test all 9 cases from the Capital Gains Tax specification
Validates that our implementation matches the expected outputs exactly
"""

import unittest
from calculator import Portfolio, Operation


class TestSpecificationCases(unittest.TestCase):
    """Test all cases from the specification document"""

    def run_operations(self, operations_data):
        """Helper method to run operations and return tax results"""
        portfolio = Portfolio()
        results = []
        for operation_data in operations_data:
            operation = Operation.from_dict(operation_data)
            tax_result = portfolio.process_operation(operation)
            results.append(tax_result.to_dict())
        return results

    def test_case_1(self):
        """Case #1: Small operations under $20,000 threshold"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 100},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 50},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 50}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_2(self):
        """Case #2: Profitable sale above threshold, then loss"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 5.00, "quantity": 5000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 10000.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_3(self):
        """Case #3: Loss carryforward scenario"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 5.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 3000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 1000.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_4(self):
        """Case #4: Weighted average calculation with no profit/loss"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 25.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 10000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_5(self):
        """Case #5: Multiple buys and sells with weighted average"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 25.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 25.00, "quantity": 5000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 10000.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_6(self):
        """Case #6: Small loss followed by multiple small profits"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 2.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 2000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 2000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 25.00, "quantity": 1000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 3000.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_7(self):
        """Case #7: Complex scenario with buy after sells"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 2.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 2000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 2000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 25.00, "quantity": 1000},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 30.00, "quantity": 4350},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 30.00, "quantity": 650}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 3000.0, "symbol": "STOCK"},
                   {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 3700.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_8(self):
        """Case #8: High profit scenarios"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 50.00, "quantity": 10000},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 50.00, "quantity": 10000}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 80000.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 60000.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_case_9(self):
        """Case #9: High value stocks with complex transactions"""
        operations = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 5000.00, "quantity": 10},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 4000.00, "quantity": 5},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 15000.00, "quantity": 5},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 4000.00, "quantity": 2},
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 23000.00, "quantity": 2},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20000.00, "quantity": 1},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 12000.00, "quantity": 10},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15000.00, "quantity": 3}
        ]
        expected = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"},
                   {"tax": 0.0, "symbol": "STOCK"}, {"tax": 1000.0, "symbol": "STOCK"}, {"tax": 2400.0, "symbol": "STOCK"}]
        result = self.run_operations(operations)
        self.assertEqual(result, expected)

    def test_multi_line_independence(self):
        """Test that multiple lines are processed independently (Case #1 + Case #2)"""
        # Simulate processing two separate lines
        line1 = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 100},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 50},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 15.00, "quantity": 50}
        ]
        line2 = [
            {"operation": "buy", "symbol": "STOCK", "unit-cost": 10.00, "quantity": 10000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 20.00, "quantity": 5000},
            {"operation": "sell", "symbol": "STOCK", "unit-cost": 5.00, "quantity": 5000}
        ]

        result1 = self.run_operations(line1)
        result2 = self.run_operations(line2)

        expected1 = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]
        expected2 = [{"tax": 0.0, "symbol": "STOCK"}, {"tax": 10000.0, "symbol": "STOCK"}, {"tax": 0.0, "symbol": "STOCK"}]

        self.assertEqual(result1, expected1)
        self.assertEqual(result2, expected2)


if __name__ == '__main__':
    unittest.main(verbosity=2)