#!/usr/bin/env python3
"""
Test validation logic for critical edge cases
Tests the 4 critical validations: overselling, empty portfolio, negative values, zero quantities
"""

import unittest
from decimal import Decimal
from calculator import Operation, Portfolio, ValidationError


class TestInputValidation(unittest.TestCase):
    """Test input validation in Operation.from_dict()"""

    def test_negative_price(self):
        """Should reject negative unit-cost"""
        data = {"operation": "buy", "unit-cost": -10.00, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("unit-cost must be positive", str(context.exception))
        self.assertIn("-10", str(context.exception))

    def test_negative_quantity(self):
        """Should reject negative quantity"""
        data = {"operation": "buy", "unit-cost": 10.00, "quantity": -100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("quantity must be positive", str(context.exception))
        self.assertIn("-100", str(context.exception))

    def test_zero_price(self):
        """Should reject zero unit-cost"""
        data = {"operation": "buy", "unit-cost": 0.00, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("unit-cost must be positive", str(context.exception))

    def test_zero_quantity(self):
        """Should reject zero quantity"""
        data = {"operation": "sell", "unit-cost": 10.00, "quantity": 0}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("quantity must be positive", str(context.exception))

    def test_both_negative(self):
        """Should reject when both price and quantity are negative"""
        data = {"operation": "sell", "unit-cost": -5.00, "quantity": -50}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        # Should fail on price check first
        self.assertIn("unit-cost must be positive", str(context.exception))

    def test_valid_positive_values(self):
        """Should accept valid positive values"""
        data = {"operation": "buy", "unit-cost": 10.50, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.new_price, Decimal("10.50"))
        self.assertEqual(op.new_qty, 100)


class TestStateValidation(unittest.TestCase):
    """Test portfolio state validation"""

    def test_sell_from_empty_portfolio(self):
        """Should prevent selling from empty portfolio"""
        portfolio = Portfolio()
        sell_op = Operation("sell", Decimal("15.00"), 50)

        with self.assertRaises(ValidationError) as context:
            portfolio.process_operation(sell_op)
        self.assertIn("Cannot sell from empty portfolio", str(context.exception))

    def test_overselling_all_shares(self):
        """Should prevent selling more shares than owned"""
        portfolio = Portfolio()

        # Buy 100 shares
        buy_op = Operation("buy", Decimal("10.00"), 100)
        portfolio.process_operation(buy_op)

        # Try to sell 150 shares
        sell_op = Operation("sell", Decimal("15.00"), 150)
        with self.assertRaises(ValidationError) as context:
            portfolio.process_operation(sell_op)
        self.assertIn("Cannot sell 150 shares", str(context.exception))
        self.assertIn("only contains 100 shares", str(context.exception))

    def test_overselling_after_partial_sell(self):
        """Should prevent overselling after a partial sell"""
        portfolio = Portfolio()

        # Buy 100 shares
        buy_op = Operation("buy", Decimal("10.00"), 100)
        portfolio.process_operation(buy_op)

        # Sell 60 shares (40 remaining)
        sell_op1 = Operation("sell", Decimal("15.00"), 60)
        portfolio.process_operation(sell_op1)

        # Try to sell 50 shares (only 40 available)
        sell_op2 = Operation("sell", Decimal("15.00"), 50)
        with self.assertRaises(ValidationError) as context:
            portfolio.process_operation(sell_op2)
        self.assertIn("Cannot sell 50 shares", str(context.exception))
        self.assertIn("only contains 40 shares", str(context.exception))

    def test_exact_quantity_sell(self):
        """Should allow selling exact quantity owned"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 100)
        portfolio.process_operation(buy_op)

        # Sell exactly 100 shares
        sell_op = Operation("sell", Decimal("15.00"), 100)
        result = portfolio.process_operation(sell_op)

        self.assertEqual(portfolio.current_qty, 0)
        self.assertIsNotNone(result)

    def test_cannot_sell_after_selling_all(self):
        """Should prevent selling after all shares have been sold"""
        portfolio = Portfolio()

        # Buy and sell all shares
        buy_op = Operation("buy", Decimal("10.00"), 100)
        portfolio.process_operation(buy_op)

        sell_op1 = Operation("sell", Decimal("15.00"), 100)
        portfolio.process_operation(sell_op1)

        # Try to sell from now-empty portfolio
        sell_op2 = Operation("sell", Decimal("15.00"), 10)
        with self.assertRaises(ValidationError) as context:
            portfolio.process_operation(sell_op2)
        self.assertIn("Cannot sell from empty portfolio", str(context.exception))


class TestValidationIntegration(unittest.TestCase):
    """Test validation works correctly in realistic scenarios"""

    def test_multiple_buys_prevent_overselling(self):
        """Validation should work correctly across multiple buys"""
        portfolio = Portfolio()

        # Buy 50 shares
        buy_op1 = Operation("buy", Decimal("10.00"), 50)
        portfolio.process_operation(buy_op1)

        # Buy 30 more (80 total)
        buy_op2 = Operation("buy", Decimal("12.00"), 30)
        portfolio.process_operation(buy_op2)

        # Should allow selling 80
        sell_op1 = Operation("sell", Decimal("15.00"), 80)
        result = portfolio.process_operation(sell_op1)
        self.assertIsNotNone(result)

        # Should prevent selling more than 0 remaining
        sell_op2 = Operation("sell", Decimal("15.00"), 1)
        with self.assertRaises(ValidationError):
            portfolio.process_operation(sell_op2)

    def test_validation_preserves_portfolio_state(self):
        """Failed validation should not modify portfolio state"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 100)
        portfolio.process_operation(buy_op)

        # Try invalid sell
        sell_op = Operation("sell", Decimal("15.00"), 150)
        try:
            portfolio.process_operation(sell_op)
        except ValidationError:
            pass

        # Portfolio state should be unchanged
        self.assertEqual(portfolio.current_qty, 100)
        self.assertEqual(portfolio.current_avg, Decimal("10.00"))
        self.assertEqual(portfolio.accumulated_losses, Decimal("0.00"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
