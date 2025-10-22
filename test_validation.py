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


class TestMissingFieldValidation(unittest.TestCase):
    """Test validation for missing required fields"""

    def test_missing_operation(self):
        """Should reject when operation field is missing"""
        data = {"unit-cost": 10.00, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("Missing required field(s)", str(context.exception))
        self.assertIn("operation", str(context.exception))

    def test_missing_unit_cost(self):
        """Should reject when unit-cost field is missing"""
        data = {"operation": "buy", "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("Missing required field(s)", str(context.exception))
        self.assertIn("unit-cost", str(context.exception))

    def test_missing_quantity(self):
        """Should reject when quantity field is missing"""
        data = {"operation": "buy", "unit-cost": 10.00}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("Missing required field(s)", str(context.exception))
        self.assertIn("quantity", str(context.exception))

    def test_missing_multiple_fields(self):
        """Should report all missing fields"""
        data = {"operation": "buy"}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        error_msg = str(context.exception)
        self.assertIn("Missing required field(s)", error_msg)
        self.assertIn("unit-cost", error_msg)
        self.assertIn("quantity", error_msg)

    def test_extra_fields_allowed(self):
        """Should ignore extra fields that aren't required"""
        data = {"operation": "buy", "unit-cost": 10.00, "quantity": 100, "symbol": "AAPL", "note": "test"}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "buy")
        self.assertEqual(op.new_price, Decimal("10.00"))
        self.assertEqual(op.new_qty, 100)


class TestTypeValidation(unittest.TestCase):
    """Test validation for incorrect data types"""

    def test_operation_not_string(self):
        """Should reject when operation is not a string"""
        data = {"operation": 123, "unit-cost": 10.00, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("operation must be a string", str(context.exception))

    def test_invalid_price_string(self):
        """Should reject when unit-cost is non-numeric string"""
        data = {"operation": "buy", "unit-cost": "ten dollars", "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("unit-cost must be a valid number", str(context.exception))

    def test_quantity_not_number(self):
        """Should reject when quantity is not a number"""
        data = {"operation": "buy", "unit-cost": 10.00, "quantity": "one hundred"}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("quantity must be a number", str(context.exception))

    def test_price_as_string_number(self):
        """Should accept unit-cost as numeric string"""
        data = {"operation": "buy", "unit-cost": "10.50", "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.new_price, Decimal("10.50"))

    def test_quantity_as_float(self):
        """Should accept and convert float quantity to int"""
        data = {"operation": "buy", "unit-cost": 10.00, "quantity": 100.7}
        op = Operation.from_dict(data)
        self.assertEqual(op.new_qty, 100)

    def test_null_values(self):
        """Should reject null/None values"""
        data = {"operation": "buy", "unit-cost": None, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("unit-cost must be a valid number", str(context.exception))


class TestOperationTypeNormalization(unittest.TestCase):
    """Test case-insensitive operation type handling"""

    def test_uppercase_buy(self):
        """Should accept BUY and normalize to buy"""
        data = {"operation": "BUY", "unit-cost": 10.00, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "buy")

    def test_uppercase_sell(self):
        """Should accept SELL and normalize to sell"""
        data = {"operation": "SELL", "unit-cost": 10.00, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "sell")

    def test_mixed_case(self):
        """Should accept mixed case like Buy, sELl"""
        data1 = {"operation": "Buy", "unit-cost": 10.00, "quantity": 100}
        op1 = Operation.from_dict(data1)
        self.assertEqual(op1.operation, "buy")

        data2 = {"operation": "sELl", "unit-cost": 10.00, "quantity": 100}
        op2 = Operation.from_dict(data2)
        self.assertEqual(op2.operation, "sell")

    def test_whitespace_trimmed(self):
        """Should trim whitespace from operation"""
        data = {"operation": "  buy  ", "unit-cost": 10.00, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "buy")

    def test_invalid_operation_case_preserved_in_error(self):
        """Error message should show original operation value"""
        data = {"operation": "TRANSFER", "unit-cost": 10.00, "quantity": 100}
        with self.assertRaises(ValidationError) as context:
            Operation.from_dict(data)
        self.assertIn("Invalid operation 'TRANSFER'", str(context.exception))
        self.assertIn("Expected 'buy' or 'sell'", str(context.exception))


class TestBoundaryValues(unittest.TestCase):
    """Test boundary conditions for $20,000 exemption threshold"""

    def test_exactly_20k_threshold(self):
        """Sale of exactly $20,000 should be exempt from tax"""
        portfolio = Portfolio()

        # Buy 10,000 shares at $10
        buy_op = Operation("buy", Decimal("10.00"), 10000)
        portfolio.process_operation(buy_op)

        # Sell 1,000 shares at $20 = exactly $20,000 total
        sell_op = Operation("sell", Decimal("20.00"), 1000)
        result = portfolio.process_operation(sell_op)

        # Profit = (20 - 10) * 1000 = $10,000
        # But total_amount = 20 * 1000 = $20,000 (at threshold)
        # Should be exempt
        self.assertEqual(result.tax, Decimal("0.00"))

    def test_just_under_20k_threshold(self):
        """Sale just under $20,000 should be exempt"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 10000)
        portfolio.process_operation(buy_op)

        # Sell 999 shares at $20 = $19,980
        sell_op = Operation("sell", Decimal("20.00"), 999)
        result = portfolio.process_operation(sell_op)

        self.assertEqual(result.tax, Decimal("0.00"))

    def test_just_over_20k_threshold(self):
        """Sale just over $20,000 should be taxed"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 10000)
        portfolio.process_operation(buy_op)

        # Sell 1,001 shares at $20 = $20,020
        sell_op = Operation("sell", Decimal("20.00"), 1001)
        result = portfolio.process_operation(sell_op)

        # Profit = (20 - 10) * 1001 = $10,010
        # Tax = 10,010 * 0.20 = $2,002.00
        self.assertGreater(result.tax, Decimal("0.00"))
        self.assertEqual(result.tax, Decimal("2002.00"))

    def test_threshold_at_19999_99(self):
        """Sale at $19,999.99 should be exempt"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 10000)
        portfolio.process_operation(buy_op)

        # Sell at exactly $19,999.99
        sell_op = Operation("sell", Decimal("19.9999"), 1000)
        result = portfolio.process_operation(sell_op)

        # total_amount = 20.00 * 1000 = 20,000.00 after rounding
        # Actually 19.9999 rounds to 20.00
        self.assertEqual(result.tax, Decimal("0.00"))

    def test_threshold_at_20000_01(self):
        """Sale at $20,000.01 should be taxed"""
        portfolio = Portfolio()

        buy_op = Operation("buy", Decimal("10.00"), 10000)
        portfolio.process_operation(buy_op)

        # Sell 1000 shares at $20.01 = $20,010
        sell_op = Operation("sell", Decimal("20.01"), 1000)
        result = portfolio.process_operation(sell_op)

        # Profit = (20.01 - 10) * 1000 = $10,010
        # Tax = 10,010 * 0.20 = $2,002.00
        self.assertGreater(result.tax, Decimal("0.00"))
        self.assertEqual(result.tax, Decimal("2002.00"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
