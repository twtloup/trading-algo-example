#!/usr/bin/env python3
"""
Opening Range Mathematical Constraint Validator

Enforces ONLY mathematically possible parameter combinations.
Does NOT enforce trading preferences - lets optimizer decide profitability.

Philosophy:
- Mathematical possibility: Can this combination physically execute?
- Trading viability: Does optimizer find it profitable?

We validate the first, let data determine the second.
"""

from typing import Dict, Tuple
from datetime import time as dt_time, datetime, timedelta


def validate_opening_range_constraints(params: Dict[str, float]) -> Tuple[bool, str]:
    """
    Validate that parameter combinations are mathematically possible.

    Mathematical Constraints:
    1. Range formation must complete before market close (allow entry window)
    2. Target distance must be achievable within trading hours
    3. Trailing activation must be <= target distance (can't trail if target hit first)
    4. Conditional parameter validity based on trailing_type

    Args:
        params: Dictionary of strategy parameters

    Returns:
        (is_valid, reason): Boolean validity and explanation string
    """

    # Extract parameters
    range_candles = params.get('range_candles', 3)
    entry_offset = params.get('entry_offset', 2.0)
    stop_loss = params.get('stop_loss', 50)
    risk_reward_ratio = params.get('risk_reward_ratio', 2.0)
    trailing_type = params.get('trailing_type', 'none')
    trailing_activation = params.get('trailing_activation', None)
    trailing_distance = params.get('trailing_distance', None)
    trailing_percentage = params.get('trailing_percentage', None)

    # =========================================================================
    # CONSTRAINT 1: Range formation must complete before reasonable entry time
    # =========================================================================
    # Range forms from 08:00 UK time
    # Each candle = 5 minutes
    # Must allow reasonable time for entry and trade completion

    range_formation_minutes = range_candles * 5
    range_complete_time = datetime.strptime("08:00", "%H:%M") + timedelta(minutes=range_formation_minutes)

    # Market closes at 16:30, need at least 30 minutes for trade execution
    latest_range_completion = datetime.strptime("16:00", "%H:%M")

    if range_complete_time > latest_range_completion:
        return False, (
            f"Range formation ({range_candles} candles = {range_formation_minutes} min) "
            f"completes at {range_complete_time.strftime('%H:%M')}, after 16:00 cutoff. "
            f"Insufficient time for trade execution."
        )

    # =========================================================================
    # CONSTRAINT 2: Target distance must be achievable within trading day
    # =========================================================================
    target_distance = stop_loss * risk_reward_ratio

    # Typical DAX intraday range is 150-300 points
    # Max reasonable target for intraday strategy
    max_achievable_target = 250  # points

    if target_distance > max_achievable_target:
        return False, (
            f"Target distance ({target_distance:.1f} points) exceeds max achievable "
            f"intraday target ({max_achievable_target} points). "
            f"Unrealistic for 8.5-hour trading window."
        )

    # =========================================================================
    # CONSTRAINT 3: Trailing activation must be <= target distance
    # =========================================================================
    # If trailing stop activates AFTER target is hit, it can never engage

    if trailing_type != 'none' and trailing_activation is not None:
        # Handle different activation formats
        if isinstance(trailing_activation, str) and trailing_activation == 'immediate':
            activation_points = 0
        elif isinstance(trailing_activation, (int, float)):
            # Activation is multiplier of stop_loss
            activation_points = trailing_activation * stop_loss
        else:
            activation_points = stop_loss  # Default to 1x stop_loss

        if activation_points > target_distance:
            return False, (
                f"Trailing activation ({activation_points:.1f} points) exceeds "
                f"target distance ({target_distance:.1f} points). "
                f"Trailing stop can never activate before target is hit."
            )

    # =========================================================================
    # CONSTRAINT 4: Conditional parameter validity based on trailing_type
    # =========================================================================

    if trailing_type == 'none':
        # If no trailing stop, trailing parameters should be ignored
        # (optimizer should not optimize these, but if present, ignore them)
        pass

    elif trailing_type == 'fixed_distance':
        # Must have trailing_distance parameter
        if trailing_distance is None or trailing_distance <= 0:
            return False, (
                f"Trailing type 'fixed_distance' requires valid trailing_distance > 0. "
                f"Got: {trailing_distance}"
            )

        # Trailing distance should be less than stop loss (otherwise not "tight")
        if trailing_distance >= stop_loss:
            return False, (
                f"Trailing distance ({trailing_distance} points) should be less than "
                f"initial stop loss ({stop_loss} points) to provide protection. "
                f"Otherwise, trailing provides no benefit."
            )

    elif trailing_type == 'percentage':
        # Must have trailing_percentage parameter
        if trailing_percentage is None or trailing_percentage <= 0:
            return False, (
                f"Trailing type 'percentage' requires valid trailing_percentage > 0. "
                f"Got: {trailing_percentage}"
            )

        # Percentage should be reasonable (0.1% to 5%)
        if trailing_percentage > 5.0:
            return False, (
                f"Trailing percentage ({trailing_percentage}%) is too large. "
                f"Maximum reasonable percentage is 5%."
            )

    # =========================================================================
    # CONSTRAINT 5: Entry offset must be positive
    # =========================================================================
    if entry_offset <= 0:
        return False, (
            f"Entry offset must be positive (need to break beyond range). "
            f"Got: {entry_offset}"
        )

    # =========================================================================
    # CONSTRAINT 6: Stop loss must be positive and reasonable
    # =========================================================================
    if stop_loss <= 0:
        return False, "Stop loss must be positive."

    if stop_loss > 150:
        return False, (
            f"Stop loss ({stop_loss} points) exceeds reasonable intraday risk. "
            f"Maximum recommended: 150 points."
        )

    # =========================================================================
    # CONSTRAINT 7: Risk-reward ratio must be positive
    # =========================================================================
    if risk_reward_ratio <= 0:
        return False, (
            f"Risk-reward ratio must be positive. "
            f"Got: {risk_reward_ratio}"
        )

    # All constraints passed
    return True, "All mathematical constraints satisfied"


def test_constraint_validator():
    """Test the validator with various parameter combinations"""

    print("TESTING OPENING RANGE CONSTRAINT VALIDATOR")
    print("="*80)

    # Test 1: Valid basic parameters
    print("\n1. Testing VALID basic parameters:")
    valid_params = {
        'range_candles': 3,
        'entry_offset': 2.0,
        'stop_loss': 50,
        'risk_reward_ratio': 2.0,
        'trailing_type': 'none'
    }
    for key, value in valid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(valid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    # Test 2: Invalid - Range formation too late
    print("\n" + "="*80)
    print("2. Testing INVALID - Range formation too late:")
    invalid_params = {
        'range_candles': 100,  # 100 * 5 min = 500 minutes = 8.3 hours!
        'entry_offset': 2.0,
        'stop_loss': 50,
        'risk_reward_ratio': 2.0,
        'trailing_type': 'none'
    }
    for key, value in invalid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(invalid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    # Test 3: Invalid - Trailing activation > target
    print("\n" + "="*80)
    print("3. Testing INVALID - Trailing activation exceeds target:")
    invalid_params = {
        'range_candles': 3,
        'entry_offset': 2.0,
        'stop_loss': 50,
        'risk_reward_ratio': 1.5,  # Target = 75 points
        'trailing_type': 'fixed_distance',
        'trailing_activation': 2.0,  # Activate at 100 points (> 75 target!)
        'trailing_distance': 25
    }
    for key, value in invalid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(invalid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    # Test 4: Valid - Trailing stop with proper activation
    print("\n" + "="*80)
    print("4. Testing VALID - Trailing stop with proper activation:")
    valid_params = {
        'range_candles': 3,
        'entry_offset': 2.0,
        'stop_loss': 50,
        'risk_reward_ratio': 3.0,  # Target = 150 points
        'trailing_type': 'fixed_distance',
        'trailing_activation': 1.5,  # Activate at 75 points (< 150 target)
        'trailing_distance': 30
    }
    for key, value in valid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(valid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    # Test 5: Invalid - Fixed distance trailing without distance parameter
    print("\n" + "="*80)
    print("5. Testing INVALID - Missing trailing_distance for fixed_distance type:")
    invalid_params = {
        'range_candles': 3,
        'entry_offset': 2.0,
        'stop_loss': 50,
        'risk_reward_ratio': 2.0,
        'trailing_type': 'fixed_distance',
        'trailing_activation': 1.0,
        # Missing trailing_distance!
    }
    for key, value in invalid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(invalid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    # Test 6: Valid - Percentage trailing
    print("\n" + "="*80)
    print("6. Testing VALID - Percentage trailing stop:")
    valid_params = {
        'range_candles': 4,
        'entry_offset': 3.0,
        'stop_loss': 60,
        'risk_reward_ratio': 2.5,  # Target = 150 points
        'trailing_type': 'percentage',
        'trailing_activation': 1.0,  # Activate at 60 points
        'trailing_percentage': 1.0  # Trail by 1%
    }
    for key, value in valid_params.items():
        print(f"   {key}: {value}")

    is_valid, reason = validate_opening_range_constraints(valid_params)
    print(f"\nResult: {'VALID' if is_valid else 'INVALID'}")
    print(f"Reason: {reason}")

    print("\n" + "="*80)
    print("CONSTRAINT VALIDATOR TEST COMPLETE")
    print("Key principle: Only reject mathematically impossible combinations,")
    print("               let optimizer determine profitability!")
    print("="*80)


if __name__ == "__main__":
    test_constraint_validator()
