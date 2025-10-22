# Capital Gains Tax Calculator - Business Logic
# Portfolio management and tax calculation classes

from decimal import Decimal, ROUND_HALF_UP


class Operation:
    """Stock market operation with symbol identification"""
    def __init__(self, operation, symbol, new_price, new_qty):
        self.operation = operation
        self.symbol = symbol
        self.new_price = new_price
        self.new_qty = new_qty

    @property
    def total_amount(self):
        """Calculate total transaction amount"""
        return self.new_price * self.new_qty

    @classmethod
    def from_dict(cls, data):
        """Create Operation from JSON dictionary with proper decimal conversion"""
        return cls(
            operation=data["operation"],
            symbol=data["symbol"],
            new_price=Decimal(str(data["unit-cost"])).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
            new_qty=int(data["quantity"])
        )


class Holding:
    """Represents a position in a single asset within the portfolio
    Stores quantity and weighted average cost basis without business logic
    """
    def __init__(self, symbol):
        self.symbol = symbol
        self.current_qty = 0
        self.current_avg = Decimal('0.00')


class Portfolio:
    """Manages multi-asset portfolio for a single investor's taxable account

    Handles multiple stock positions with independent cost basis tracking
    and shared loss accumulation for tax offsetting purposes
    """

    TAX_RATE = Decimal("0.20")  # 20% tax rate
    EXEMPTION_THRESHOLD = Decimal("20000.00")  # $20,000 exemption threshold

    def __init__(self):
        self.holdings = {}  # Dict[symbol -> Holding]
        self.accumulated_losses = Decimal('0.00')

    def process_operation(self, operation):
        """Process buy/sell operation for specific asset"""
        symbol = operation.symbol

        # Get or create holding for this symbol
        if symbol not in self.holdings:
            self.holdings[symbol] = Holding(symbol)

        if operation.operation == "buy":
            self._process_buy(symbol, operation)
            return TaxResult(Decimal("0.00"), symbol)
        elif operation.operation == "sell":
            return self._process_sell(symbol, operation)
        else:
            raise ValueError(f"Invalid operation type: {operation.operation}")

    def _process_buy(self, symbol, operation):
        """Update weighted average for specific holding"""
        holding = self.holdings[symbol]

        if holding.current_qty == 0:
            holding.current_avg = operation.new_price
        else:
            total_cost = (holding.current_qty * holding.current_avg) + (operation.new_qty * operation.new_price)
            total_qty = holding.current_qty + operation.new_qty
            new_weighted_average = total_cost / total_qty
            holding.current_avg = new_weighted_average.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        holding.current_qty += operation.new_qty

    def _process_sell(self, symbol, operation):
        """Process sell operation with tax calculation for specific holding"""
        holding = self.holdings[symbol]

        # Calculate profit using this holding's cost basis
        profit = self._calculate_profit(symbol, operation)

        # Update holding quantity
        holding.current_qty -= operation.new_qty

        # Handle losses -> no tax on losses
        if profit < 0:
            return TaxResult(Decimal("0.00"), symbol)

        # Handle exemption threshold -> operations smaller than $20,000 don't pay taxes
        if operation.total_amount <= self.EXEMPTION_THRESHOLD:
            return TaxResult(Decimal("0.00"), symbol)

        # Apply accumulated losses (shared across all holdings)
        taxable_profit = self._deduct_losses(profit)

        # Calculate tax on remaining profit
        tax_amount = (taxable_profit * self.TAX_RATE).quantize(Decimal('0.01'))
        return TaxResult(tax_amount, symbol)

    def _calculate_profit(self, symbol, operation):
        """Calculate profit from sell operation using holding's cost basis"""
        holding = self.holdings[symbol]
        base_cost = holding.current_avg * operation.new_qty
        profit = operation.total_amount - base_cost

        # Accumulate losses for future profit offset (shared across all holdings)
        if profit < 0:
            self.accumulated_losses += abs(profit)

        return profit.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def _deduct_losses(self, profit):
        """Apply accumulated losses to current profit and return taxable amount"""
        if profit <= 0:
            return Decimal('0.00')

        if self.accumulated_losses <= 0:
            return profit

        if profit <= self.accumulated_losses:
            self.accumulated_losses -= profit
            return Decimal('0.00')
        else:
            taxable_profit = profit - self.accumulated_losses
            self.accumulated_losses = Decimal('0.00')
            return taxable_profit.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


class TaxResult:
    """Result of tax calculation for an operation on a specific asset"""
    def __init__(self, tax, symbol):
        self.tax = tax
        self.symbol = symbol

    def to_dict(self):
        """Convert to JSON-serializable dictionary"""
        return {
            "tax": float(self.tax),
            "symbol": self.symbol
        }