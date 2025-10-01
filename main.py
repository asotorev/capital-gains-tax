#!/usr/bin/env python3
"""
Capital Gains Tax Calculator CLI

Reads JSON operations from stdin and outputs tax calculations to stdout.
Each line represents an independent simulation.
"""

import json
import sys
from typing import List, Dict, Any
from calculator import Portfolio, Operation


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
    """Main CLI entry point"""
    try:
        # Read all input from stdin
        input_text = sys.stdin.read().strip()

        # Process each line independently
        for line in input_text.split('\n'):
            if line.strip():  # Skip empty lines
                operations = json.loads(line)
                results = process_operations_line(operations)
                print(json.dumps(results))

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()