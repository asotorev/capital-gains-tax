#!/usr/bin/env python3
"""
Test main.py error handling and consecutive error blocking
"""

import unittest
import subprocess
import sys


class TestConsecutiveErrorBlocking(unittest.TestCase):
    """Test that main.py stops after 3 consecutive errors"""

    def run_main_with_input(self, input_data):
        """Helper to run main.py with given input and capture output"""
        process = subprocess.Popen(
            [sys.executable, 'main.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate(input=input_data)
        return process.returncode, stdout, stderr

    def test_three_consecutive_json_errors_stops_processing(self):
        """Should stop after 3 consecutive JSON errors"""
        input_data = """{invalid json
{also invalid
{still invalid
[{"operation": "buy", "unit-cost": 10.00, "quantity": 100}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should exit with error code
        self.assertEqual(returncode, 1)

        # Should have error messages for each line
        self.assertIn("Error on line 1", stderr)
        self.assertIn("Error on line 2", stderr)
        self.assertIn("Error on line 3", stderr)

        # Should have fatal message
        self.assertIn("FATAL: 3 consecutive errors detected", stderr)

        # Line 4 should NOT be processed
        self.assertEqual(stdout.strip(), "")

    def test_successful_operation_resets_error_counter(self):
        """Success should reset consecutive error counter"""
        input_data = """{invalid
{invalid
[{"operation": "buy", "unit-cost": 10.00, "quantity": 100}]
{invalid
{invalid
[{"operation": "buy", "unit-cost": 10.00, "quantity": 100}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should succeed (error counter resets after line 3)
        self.assertEqual(returncode, 0)

        # Should have processed line 3 and line 6
        lines = stdout.strip().split('\n')
        self.assertEqual(len(lines), 2)

    def test_mixed_error_types_all_count_toward_limit(self):
        """Different error types should all increment counter"""
        input_data = """{invalid json
[{"operation": "buy", "unit-cost": -10.00, "quantity": 100}]
[{"operation": "sell", "unit-cost": 10.00, "quantity": 100}]
[{"operation": "buy", "unit-cost": 10.00, "quantity": 100}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should exit after 3 errors
        self.assertEqual(returncode, 1)

        # Line 1: JSON error
        self.assertIn("Error on line 1", stderr)
        self.assertIn("Invalid JSON", stderr)

        # Line 2: Validation error (negative price)
        self.assertIn("Error on line 2", stderr)

        # Line 3: Validation error (sell from empty portfolio)
        self.assertIn("Error on line 3", stderr)

        # Should have fatal message
        self.assertIn("FATAL: 3 consecutive errors detected", stderr)

        # Line 4 should NOT be processed
        self.assertEqual(stdout.strip(), "")

    def test_two_errors_then_success_continues(self):
        """Two errors followed by success should continue processing"""
        input_data = """{invalid
{invalid
[{"operation": "buy", "unit-cost": 10.00, "quantity": 10000}, {"operation": "sell", "unit-cost": 15.00, "quantity": 5000}]
[{"operation": "buy", "unit-cost": 20.00, "quantity": 100}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should succeed
        self.assertEqual(returncode, 0)

        # Should have processed lines 3 and 4 (each line produces one output array)
        lines = stdout.strip().split('\n')
        self.assertEqual(len(lines), 2)

        # Should have errors for lines 1 and 2
        self.assertIn("Error on line 1", stderr)
        self.assertIn("Error on line 2", stderr)

        # Should NOT have fatal message
        self.assertNotIn("FATAL", stderr)

    def test_valid_input_no_errors(self):
        """Valid input should process without errors"""
        input_data = """[{"operation": "buy", "unit-cost": 10.00, "quantity": 10000}, {"operation": "sell", "unit-cost": 15.00, "quantity": 5000}]
[{"operation": "buy", "unit-cost": 20.00, "quantity": 10000}, {"operation": "sell", "unit-cost": 25.00, "quantity": 5000}]
[{"operation": "buy", "unit-cost": 30.00, "quantity": 10000}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should succeed
        self.assertEqual(returncode, 0)

        # Should have processed all 3 lines (each line produces one output array)
        lines = stdout.strip().split('\n')
        self.assertEqual(len(lines), 3)

        # Should have no errors
        self.assertEqual(stderr.strip(), "")

    def test_empty_lines_do_not_count_as_errors(self):
        """Empty lines should be skipped, not counted as errors"""
        input_data = """{invalid

{invalid

{invalid
[{"operation": "buy", "unit-cost": 10.00, "quantity": 100}]
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should exit after 3 errors (empty lines don't count)
        self.assertEqual(returncode, 1)

        # Should have fatal message
        self.assertIn("FATAL: 3 consecutive errors detected", stderr)

    def test_error_messages_include_line_numbers(self):
        """Error messages should include specific line numbers"""
        input_data = """{invalid
[{"operation": "buy", "unit-cost": -10.00, "quantity": 100}]
{another invalid
"""
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        # Should have line-specific error messages
        self.assertIn("line 1", stderr)
        self.assertIn("line 2", stderr)
        self.assertIn("line 3", stderr)


class TestErrorMessageQuality(unittest.TestCase):
    """Test that error messages are clear and helpful"""

    def run_main_with_input(self, input_data):
        """Helper to run main.py with given input"""
        process = subprocess.Popen(
            [sys.executable, 'main.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate(input=input_data)
        return process.returncode, stdout, stderr

    def test_json_error_message_clarity(self):
        """JSON errors should indicate the problem"""
        input_data = "{invalid json"
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        self.assertIn("Invalid JSON", stderr)
        self.assertIn("line 1", stderr)

    def test_validation_error_message_clarity(self):
        """Validation errors should show the specific problem"""
        input_data = '[{"operation": "buy", "unit-cost": -10.00, "quantity": 100}]'
        returncode, stdout, stderr = self.run_main_with_input(input_data)

        self.assertIn("unit-cost must be positive", stderr)
        self.assertIn("line 1", stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
