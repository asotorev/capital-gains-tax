#!/usr/bin/env python3
"""
Capital Gains Tax Calculator CLI

Reads JSON operations from stdin and outputs tax calculations to stdout.
Each line represents an independent simulation.
Stops processing after 3 consecutive errors to protect against malicious input.
"""

import json
import sys
from typing import List, Dict, Any
from calculator import Portfolio, Operation, ValidationError


def process_operations_line(operations_data: List[Dict[str, Any]]) -> List[Dict[str, float]]:
    """Process a single line of operations with independent portfolio state"""
    portfolio = Portfolio()
    results = []

    for operation_data in operations_data:
        operation = Operation.from_dict(operation_data)
        tax_result = portfolio.process_operation(operation)
        results.append(tax_result.to_dict())

    return results


def main():
    """Main CLI entry point with consecutive error tracking"""
    consecutive_errors = 0
    MAX_CONSECUTIVE_ERRORS = 3

    try:
        input_text = sys.stdin.read().strip()

        for line_number, line in enumerate(input_text.split('\n'), start=1):
            if not line.strip():
                continue

            try:
                operations = json.loads(line)
                results = process_operations_line(operations)
                print(json.dumps(results))

                # Reset error counter on success
                consecutive_errors = 0

            except json.JSONDecodeError as e:
                consecutive_errors += 1
                print(f"Error on line {line_number}: Invalid JSON - {e.msg}", file=sys.stderr)

                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"FATAL: {MAX_CONSECUTIVE_ERRORS} consecutive errors detected. Stopping processing.", file=sys.stderr)
                    sys.exit(1)

            except ValidationError as e:
                consecutive_errors += 1
                print(f"Error on line {line_number}: {e}", file=sys.stderr)

                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"FATAL: {MAX_CONSECUTIVE_ERRORS} consecutive errors detected. Stopping processing.", file=sys.stderr)
                    sys.exit(1)

            except Exception as e:
                consecutive_errors += 1
                print(f"Error on line {line_number}: Unexpected error - {e}", file=sys.stderr)

                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"FATAL: {MAX_CONSECUTIVE_ERRORS} consecutive errors detected. Stopping processing.", file=sys.stderr)
                    sys.exit(1)

    except Exception as e:
        print(f"Fatal error reading input: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()