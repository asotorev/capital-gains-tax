# Unit tests for Capital Gains Tax Calculator
# Tests Portfolio class functionality and tax calculation logic

import unittest
from decimal import Decimal
from calculator import Operation, Portfolio, TaxResult


class TestOperation(unittest.TestCase):
    """Test Operation dataclass creation and validation"""

    def test_from_dict_conversion(self):
        """Test creating Operation from JSON dictionary"""
        data = {"operation": "buy", "unit-cost": 10.00, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "buy")
        self.assertEqual(op.new_price, Decimal("10.00"))
        self.assertEqual(op.new_qty, 100)

    def test_create_operations(self):
        """Test creating buy and sell operations"""
        buy_op = Operation("buy", Decimal("10.00"), 100)
        self.assertEqual(buy_op.total_amount, Decimal("1000.00"))

        sell_op = Operation("sell", Decimal("15.50"), 50)
        self.assertEqual(sell_op.total_amount, Decimal("775.00"))



class TestPortfolio(unittest.TestCase):
    """Test Portfolio state management"""

    def test_process_buy(self):
        """Test buy operation processing and weighted average calculation"""
        portfolio = Portfolio()

        # First buy: 100 shares at $10.00
        buy_op1 = Operation("buy", Decimal("10.00"), 100)
        result1 = portfolio.process_operation(buy_op1)
        self.assertEqual(result1.tax, Decimal("0.00"))  # No tax on buys
        self.assertEqual(portfolio.current_qty, 100)
        self.assertEqual(portfolio.current_avg, Decimal("10.00"))

        # Second buy: 50 shares at $20.00
        buy_op2 = Operation("buy", Decimal("20.00"), 50)
        result2 = portfolio.process_operation(buy_op2)
        self.assertEqual(result2.tax, Decimal("0.00"))  # No tax on buys
        self.assertEqual(portfolio.current_qty, 150)
        # Weighted average: (100*10 + 50*20) / (100+50) = 2000/150 = 13.33
        self.assertEqual(portfolio.current_avg, Decimal("13.33"))

    def test_process_sell(self):
        """Test sell operation processing"""
        portfolio = Portfolio()

        # Setup: Buy 1000 shares at $10.00
        buy_op = Operation("buy", Decimal("10.00"), 1000)
        portfolio.process_operation(buy_op)

        # Sell 500 shares at $15.00 (profit but under $20k threshold)
        sell_op = Operation("sell", Decimal("15.00"), 500)
        result = portfolio.process_operation(sell_op)
        self.assertEqual(result.tax, Decimal("0.00"))  # Under threshold
        self.assertEqual(portfolio.current_qty, 500)

    def test_calculate_profit(self):
        """Test profit calculation method"""
        portfolio = Portfolio()
        portfolio.current_avg = Decimal("10.00")
        portfolio.current_qty = 1000

        # Test profit calculation
        sell_op = Operation("sell", Decimal("15.00"), 500)
        profit = portfolio._calculate_profit(sell_op)
        # Profit = (15.00 * 500) - (10.00 * 500) = 7500 - 5000 = 2500
        self.assertEqual(profit, Decimal("2500.00"))

        # Test loss calculation and accumulation
        loss_op = Operation("sell", Decimal("5.00"), 200)
        loss = portfolio._calculate_profit(loss_op)
        # Loss = (5.00 * 200) - (10.00 * 200) = 1000 - 2000 = -1000
        self.assertEqual(loss, Decimal("-1000.00"))
        self.assertEqual(portfolio.accumulated_losses, Decimal("1000.00"))

    def test_deduct_losses(self):
        """Test loss deduction from profit"""
        portfolio = Portfolio()

        # Test with no accumulated losses
        taxable = portfolio._deduct_losses(Decimal("1000.00"))
        self.assertEqual(taxable, Decimal("1000.00"))

        # Test with losses greater than profit
        portfolio.accumulated_losses = Decimal("1500.00")
        taxable = portfolio._deduct_losses(Decimal("1000.00"))
        self.assertEqual(taxable, Decimal("0.00"))
        self.assertEqual(portfolio.accumulated_losses, Decimal("500.00"))

        # Test with losses less than profit
        portfolio.accumulated_losses = Decimal("300.00")
        taxable = portfolio._deduct_losses(Decimal("1000.00"))
        self.assertEqual(taxable, Decimal("700.00"))
        self.assertEqual(portfolio.accumulated_losses, Decimal("0.00"))



class TestTaxResult(unittest.TestCase):
    """Test TaxResult dataclass"""

    def test_tax_result_functionality(self):
        """Test tax result creation and conversion"""
        result = TaxResult(Decimal("150.50"))
        self.assertEqual(result.tax, Decimal("150.50"))
        self.assertEqual(result.to_dict(), {"tax": 150.5})



if __name__ == '__main__':
    unittest.main()