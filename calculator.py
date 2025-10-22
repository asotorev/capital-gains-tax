# Capital Gains Tax Calculator - Business Logic
# Portfolio management and tax calculation classes

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


class ValidationError(Exception):
    """Raised when operation validation fails"""
    pass


class Operation:
    """Stock market operation"""
    def __init__(self, operation, new_price, new_qty):
        self.operation = operation
        self.new_price = new_price
        self.new_qty = new_qty

    @property
    def total_amount(self):
        """Calculate total transaction amount"""
        return self.new_price * self.new_qty

    @classmethod
    def from_dict(cls, data):
        """Create Operation from JSON dictionary with comprehensive validation"""
        # Validate required fields are present
        required_fields = ["operation", "unit-cost", "quantity"]
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise ValidationError(f"Missing required field(s): {', '.join(missing_fields)}")

        # Validate and normalize operation type (case-insensitive)
        raw_operation = data["operation"]
        if not isinstance(raw_operation, str):
            raise ValidationError(f"operation must be a string, got {type(raw_operation).__name__}")

        operation = raw_operation.lower().strip()
        if operation not in ["buy", "sell"]:
            raise ValidationError(f"Invalid operation '{raw_operation}'. Expected 'buy' or 'sell'")

        # Validate and convert price
        raw_price = data["unit-cost"]
        try:
            price = Decimal(str(raw_price))
        except (ValueError, TypeError, InvalidOperation):
            raise ValidationError(f"unit-cost must be a valid number, got '{raw_price}'")

        if price <= 0:
            raise ValidationError(f"unit-cost must be positive, got {price}")

        price = price.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        # Validate and convert quantity
        raw_quantity = data["quantity"]
        if not isinstance(raw_quantity, (int, float)):
            raise ValidationError(f"quantity must be a number, got {type(raw_quantity).__name__}")

        try:
            quantity = int(raw_quantity)
        except (ValueError, TypeError):
            raise ValidationError(f"quantity must be convertible to integer, got '{raw_quantity}'")

        if quantity <= 0:
            raise ValidationError(f"quantity must be positive, got {quantity}")

        return cls(operation, price, quantity)


class Portfolio:
    """Manages stock portfolio state including quantities, weighted averages, and accumulated losses"""

    TAX_RATE = Decimal("0.20")  # 20% tax rate
    EXEMPTION_THRESHOLD = Decimal("20000.00")  # $20,000 exemption threshold

    def __init__(self):
        self.current_qty = 0
        self.current_avg = Decimal('0.00')
        self.accumulated_losses = Decimal('0.00')

    def process_operation(self, operation):
        """Process operation and return tax result"""
        if operation.operation == "buy":
            self._process_buy(operation)
            return TaxResult(Decimal("0.00"))
        elif operation.operation == "sell":
            return self._process_sell(operation)
        else:
            raise ValueError(f"Invalid operation type: {operation.operation}")

    def _process_buy(self, operation):
        """Process buy operation - update portfolio state"""
        if self.current_qty == 0:
            self.current_avg = operation.new_price
        else:
            new_weighted_average = ((self.current_qty * self.current_avg) + (operation.new_qty * operation.new_price)) / (self.current_qty + operation.new_qty)
            self.current_avg = new_weighted_average.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        self.current_qty += operation.new_qty

    def _process_sell(self, operation):
        """Process sell operation with state validation and tax calculation"""
        # Validate cannot sell from empty portfolio
        if self.current_qty == 0:
            raise ValidationError("Cannot sell from empty portfolio")

        # Validate sufficient holdings to prevent overselling
        if operation.new_qty > self.current_qty:
            raise ValidationError(
                f"Cannot sell {operation.new_qty} shares. "
                f"Portfolio only contains {self.current_qty} shares"
            )

        # Calculate profit using current portfolio state
        profit = self._calculate_profit(operation)

        # Update portfolio quantity
        self.current_qty -= operation.new_qty

        # Handle losses -> no tax on losses
        if profit < 0:
            return TaxResult(Decimal("0.00"))

        # Handle exemption threshold -> operations smaller than $20,000 don't pay taxes
        if operation.total_amount <= self.EXEMPTION_THRESHOLD:
            return TaxResult(Decimal("0.00"))

        # Apply accumulated losses to current profit
        taxable_profit = self._deduct_losses(profit)

        # Calculate tax on remaining profit
        tax_amount = (taxable_profit * self.TAX_RATE).quantize(Decimal('0.01'))
        return TaxResult(tax_amount)

    def _calculate_profit(self, operation):
        """Calculate profit from sell operation"""
        base_cost = self.current_avg * operation.new_qty
        profit = operation.total_amount - base_cost

        # Accumulate losses for future profit offset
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
    """Result of tax calculation for an operation"""
    def __init__(self, tax):
        self.tax = tax

    def to_dict(self):
        """Convert to JSON-serializable dictionary"""
        return {"tax": float(self.tax)}