# Capital Gains Tax Calculator

A command-line application that calculates capital gains tax for stock market operations based on tax regulations.

## Business Rules

This application calculates capital gains tax following this priority order:

1. **No Tax on Purchases**: Buy operations never incur taxes
2. **Weighted Average Pricing**: Uses weighted average base cost for profit/loss calculations

   ```
   new_weighted_average = ((current_qty × current_avg) + (new_qty × new_price)) / (current_qty + new_qty)
   ```

3. **Exemption Threshold**: Sell operations with total amount ≤ $20,000 are exempt from taxes
4. **Loss Handling**: Losses are accumulated for future profit offset
   - Losses are tracked regardless of the $20,000 exemption threshold
   - Future profits are reduced by accumulated losses before tax calculation
   - Losses persist across operations within the same simulation line
   - Each input line represents an independent simulation
5. **Tax Application**: 20% tax rate applied to remaining profit after loss deduction

## Input/Output Format

**Input**: JSON arrays via stdin, one array per line containing operations:

```json
[
  { "operation": "buy", "unit-cost": 10.0, "quantity": 100 },
  { "operation": "sell", "unit-cost": 15.0, "quantity": 50 }
]
```

**Output**: JSON arrays via stdout with tax amounts for each operation:

```json
[{ "tax": 0.0 }, { "tax": 0.0 }]
```

## Usage

```bash
python3 main.py < input.txt
```

The application reads JSON operation arrays from stdin and outputs corresponding tax arrays to stdout.

## Example Cases

**Case 1 - Small Operations (No Tax)**

```
Input:  [{"operation":"buy", "unit-cost":10.00, "quantity": 100}]
Output: [{"tax": 0.0}]
```

**Case 2 - Profitable Sale**

```
Input:  [{"operation":"buy", "unit-cost":10.00, "quantity": 10000},
         {"operation":"sell", "unit-cost":20.00, "quantity": 5000}]
Output: [{"tax": 0.0}, {"tax": 10000.0}]
```

**Case 3 - Loss Carryforward**

```
Input:  [{"operation":"buy", "unit-cost":10.00, "quantity": 10000},
         {"operation":"sell", "unit-cost":5.00, "quantity": 5000},
         {"operation":"sell", "unit-cost":20.00, "quantity": 3000}]
Output: [{"tax": 0.0}, {"tax": 0.0}, {"tax": 1000.0}]
```

## Project Structure

```
capital-gains-tax/
├── main.py             # CLI entry point and stdin/stdout handling
├── calculator.py        # Core business logic and Portfolio class
├── test_calculator.py  # Unit tests for components and business logic
├── test_cases.py       # Integration tests (all 9 specification cases)
├── .gitignore          # Git ignore configuration
└── README.md          # Project documentation
```

## Running

```bash
# Run the application
python3 main.py < input.txt

# Run unit tests
python3 test_calculator.py

# Run specification test cases (all 9 cases)
python3 test_cases.py

# Run both test suites
python3 test_calculator.py && python3 test_cases.py
```

## Technical and Architectural Decisions

### Design Decisions

**Separation of Concerns**: Business logic (calculator.py) separate from CLI handling (main.py) for better maintainability.

**Single Responsibility**: Each class has a clear, focused purpose - Operation handles transaction data, Portfolio manages state and calculations.

**Independent Processing**: Operations are processed within a single simulation line. Each input line creates a fresh Portfolio instance to ensure complete independence between simulations, as required by the specifications.

**Decimal Precision**: Used Python's `Decimal` class for all financial calculations to avoid floating-point precision issues. All values are rounded to 2 decimal places using `ROUND_HALF_UP` as specified.

**Immutable Operations**: Operation objects represent individual transactions without side effects, making them safe to pass around.

**Clear Logic Flow**: Tax calculations follow a predictable sequence of steps as outlined in the business rules priority order.

**Clear Naming**: Method and variable names clearly indicate their purpose for better code readability.

**Minimal Comments**: Code is self-documenting with strategic comments only for complex business logic.

### Framework and Library Choices

**Standard Library Only**: The solution uses only Python's standard library as recommended by the challenge specifications:

- `decimal.Decimal` for precise financial calculations
- `json` for parsing input/output
- `sys` for stdin/stdout handling
- `unittest` for testing framework

**No External Dependencies**: Deliberately avoided external frameworks to keep the solution lightweight as specified in the challenge requirements.

### Testing Strategy

**Dual Testing Approach**:

- `test_calculator.py`: Unit tests for individual components and business logic
- `test_cases.py`: Integration tests with end-to-end validation of all 9 specification cases

**Test Coverage**: Tests cover all business rules, edge cases, and the complete specification examples to ensure correctness.

The solution prioritizes simplicity and correctness over premature optimization, following the challenge's emphasis on creating a maintainable, well-tested solution.
