# Unit tests for Capital Gains Tax Calculator
# Tests Portfolio class functionality and tax calculation logic

import unittest
from decimal import Decimal
from calculator import Operation, Portfolio, TaxResult


class TestOperation(unittest.TestCase):
    """Test Operation dataclass creation and validation"""

    def test_from_dict_conversion(self):
        """Test creating Operation from JSON dictionary"""
        data = {"operation": "buy", "symbol": "AAPL", "unit-cost": 10.00, "quantity": 100}
        op = Operation.from_dict(data)
        self.assertEqual(op.operation, "buy")
        self.assertEqual(op.symbol, "AAPL")
        self.assertEqual(op.new_price, Decimal("10.00"))
        self.assertEqual(op.new_qty, 100)

    def test_create_operations(self):
        """Test creating buy and sell operations"""
        buy_op = Operation("buy", "AAPL", Decimal("10.00"), 100)
        self.assertEqual(buy_op.total_amount, Decimal("1000.00"))

        sell_op = Operation("sell", "GOOGL", Decimal("15.50"), 50)
        self.assertEqual(sell_op.total_amount, Decimal("775.00"))



class TestPortfolio(unittest.TestCase):
    """Test Portfolio state management"""

    def test_process_buy(self):
        """Test buy operation processing and weighted average calculation"""
        portfolio = Portfolio()

        # First buy: 100 shares at $10.00
        buy_op1 = Operation("buy", "AAPL", Decimal("10.00"), 100)
        result1 = portfolio.process_operation(buy_op1)
        self.assertEqual(result1.tax, Decimal("0.00"))  # No tax on buys
        self.assertEqual(result1.symbol, "AAPL")
        self.assertEqual(portfolio.holdings["AAPL"].current_qty, 100)
        self.assertEqual(portfolio.holdings["AAPL"].current_avg, Decimal("10.00"))

        # Second buy: 50 shares at $20.00
        buy_op2 = Operation("buy", "AAPL", Decimal("20.00"), 50)
        result2 = portfolio.process_operation(buy_op2)
        self.assertEqual(result2.tax, Decimal("0.00"))  # No tax on buys
        self.assertEqual(result2.symbol, "AAPL")
        self.assertEqual(portfolio.holdings["AAPL"].current_qty, 150)
        # Weighted average: (100*10 + 50*20) / (100+50) = 2000/150 = 13.33
        self.assertEqual(portfolio.holdings["AAPL"].current_avg, Decimal("13.33"))

    def test_process_sell(self):
        """Test sell operation processing"""
        portfolio = Portfolio()

        # Setup: Buy 1000 shares at $10.00
        buy_op = Operation("buy", "AAPL", Decimal("10.00"), 1000)
        portfolio.process_operation(buy_op)

        # Sell 500 shares at $15.00 (profit but under $20k threshold)
        sell_op = Operation("sell", "AAPL", Decimal("15.00"), 500)
        result = portfolio.process_operation(sell_op)
        self.assertEqual(result.tax, Decimal("0.00"))  # Under threshold
        self.assertEqual(result.symbol, "AAPL")
        self.assertEqual(portfolio.holdings["AAPL"].current_qty, 500)

    def test_calculate_profit(self):
        """Test profit calculation method"""
        portfolio = Portfolio()

        # Setup a holding manually
        from calculator import Holding
        portfolio.holdings["AAPL"] = Holding("AAPL")
        portfolio.holdings["AAPL"].current_avg = Decimal("10.00")
        portfolio.holdings["AAPL"].current_qty = 1000

        # Test profit calculation
        sell_op = Operation("sell", "AAPL", Decimal("15.00"), 500)
        profit = portfolio._calculate_profit("AAPL", sell_op)
        # Profit = (15.00 * 500) - (10.00 * 500) = 7500 - 5000 = 2500
        self.assertEqual(profit, Decimal("2500.00"))

        # Test loss calculation and accumulation
        loss_op = Operation("sell", "AAPL", Decimal("5.00"), 200)
        loss = portfolio._calculate_profit("AAPL", loss_op)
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

    def test_multi_asset_portfolio(self):
        """Test portfolio with multiple assets and cross-asset loss offsetting"""
        portfolio = Portfolio()

        # Buy AAPL
        buy_aapl = Operation("buy", "AAPL", Decimal("150.00"), 1000)
        result = portfolio.process_operation(buy_aapl)
        self.assertEqual(result.tax, Decimal("0.00"))
        self.assertEqual(result.symbol, "AAPL")

        # Buy GOOGL
        buy_googl = Operation("buy", "GOOGL", Decimal("2800.00"), 100)
        result = portfolio.process_operation(buy_googl)
        self.assertEqual(result.tax, Decimal("0.00"))
        self.assertEqual(result.symbol, "GOOGL")

        # Verify both holdings exist
        self.assertIn("AAPL", portfolio.holdings)
        self.assertIn("GOOGL", portfolio.holdings)
        self.assertEqual(portfolio.holdings["AAPL"].current_qty, 1000)
        self.assertEqual(portfolio.holdings["GOOGL"].current_qty, 100)

        # Sell GOOGL at loss
        sell_googl = Operation("sell", "GOOGL", Decimal("2700.00"), 100)
        result = portfolio.process_operation(sell_googl)
        self.assertEqual(result.tax, Decimal("0.00"))  # Loss, no tax
        self.assertEqual(result.symbol, "GOOGL")
        # Loss = (2700 - 2800) * 100 = -10,000
        self.assertEqual(portfolio.accumulated_losses, Decimal("10000.00"))

        # Sell AAPL at profit (above $20k threshold)
        sell_aapl = Operation("sell", "AAPL", Decimal("160.00"), 500)
        result = portfolio.process_operation(sell_aapl)
        # Profit = (160 - 150) * 500 = 5,000
        # Taxable = 5,000 - 10,000 = 0 (losses cover it)
        self.assertEqual(result.tax, Decimal("0.00"))
        self.assertEqual(result.symbol, "AAPL")
        # Remaining losses = 10,000 - 5,000 = 5,000
        self.assertEqual(portfolio.accumulated_losses, Decimal("5000.00"))

        # Verify holdings updated correctly
        self.assertEqual(portfolio.holdings["AAPL"].current_qty, 500)
        self.assertEqual(portfolio.holdings["GOOGL"].current_qty, 0)



class TestTaxResult(unittest.TestCase):
    """Test TaxResult dataclass"""

    def test_tax_result_functionality(self):
        """Test tax result creation and conversion"""
        result = TaxResult(Decimal("150.50"), "AAPL")
        self.assertEqual(result.tax, Decimal("150.50"))
        self.assertEqual(result.symbol, "AAPL")
        self.assertEqual(result.to_dict(), {"tax": 150.5, "symbol": "AAPL"})



if __name__ == '__main__':
    unittest.main()