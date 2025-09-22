#!/usr/bin/env python3
"""
Mathematical Constraint Validator

Enforces ONLY mathematically possible parameter combinations.
Does NOT enforce trading preferences or risk management opinions.
"""

def validate_mathematical_possibility(params):
    """
    Validate that parameter combinations are mathematically possible to implement.

    ONLY enforces mathematical constraints, NOT trading preferences.

    Returns:
        (is_possible, reason)
    """

    # Mathematical Constraint 1: 11AM loss threshold must be reachable (if present)
    # The loss threshold must be <= stop loss, otherwise the trade will be stopped
    # BEFORE the 11AM rule can trigger
    if 'eleven_am_loss_threshold' in params:
        if params['eleven_am_loss_threshold'] > params['initial_stop_loss']:
            return False, f"11AM loss threshold ({params['eleven_am_loss_threshold']}) exceeds stop loss ({params['initial_stop_loss']}) - rule can never trigger"

    # Mathematical Constraint 2: 11AM tight stop must be implementable (if present)
    # Can't "tighten" a stop to be wider than the original stop
    if 'eleven_am_tight_stop' in params:
        if params['eleven_am_tight_stop'] > params['initial_stop_loss']:
            return False, f"11AM tight stop ({params['eleven_am_tight_stop']}) exceeds initial stop loss ({params['initial_stop_loss']}) - cannot tighten to wider stop"

    # All other combinations are mathematically possible - let optimizer decide what's profitable
    return True, "Mathematically possible"

def test_mathematical_validator():
    """Test the validator with known cases"""

    print("TESTING MATHEMATICAL CONSTRAINT VALIDATOR")
    print("="*60)

    # Test case 1: The invalid parameters from original optimization
    print("\n1. Testing IMPOSSIBLE parameters (from original optimization):")
    impossible_params = {
        'gap_threshold': 28,
        'entry_offset': 0.5,
        'target_offset': 0.5,
        'initial_stop_loss': 20,
        'eleven_am_profit_threshold': 4,
        'eleven_am_loss_threshold': 39,  # > 20, impossible!
        'eleven_am_tight_stop': 8
    }

    for key, value in impossible_params.items():
        print(f"   {key}: {value}")

    is_possible, reason = validate_mathematical_possibility(impossible_params)
    print(f"\nResult: {'POSSIBLE' if is_possible else 'IMPOSSIBLE'}")
    print(f"Reason: {reason}")

    # Test case 2: Mathematically possible parameters
    print("\n" + "="*60)
    print("2. Testing POSSIBLE parameters:")
    possible_params = {
        'gap_threshold': 15,
        'entry_offset': 3.0,
        'target_offset': 0.5,  # Smaller than entry - should be allowed (mathematical preference)
        'initial_stop_loss': 60,
        'eleven_am_profit_threshold': 5,
        'eleven_am_loss_threshold': 45,  # <= 60, possible!
        'eleven_am_tight_stop': 25      # <= 60, possible!
    }

    for key, value in possible_params.items():
        print(f"   {key}: {value}")

    is_possible, reason = validate_mathematical_possibility(possible_params)
    print(f"\nResult: {'POSSIBLE' if is_possible else 'IMPOSSIBLE'}")
    print(f"Reason: {reason}")

    # Test case 3: Edge case - equal values (should be possible)
    print("\n" + "="*60)
    print("3. Testing EDGE CASE (equal values):")
    edge_params = {
        'gap_threshold': 25,
        'entry_offset': 2.0,
        'target_offset': 2.0,
        'initial_stop_loss': 40,
        'eleven_am_profit_threshold': 8,
        'eleven_am_loss_threshold': 40,  # == 40, should be possible
        'eleven_am_tight_stop': 40       # == 40, should be possible
    }

    for key, value in edge_params.items():
        print(f"   {key}: {value}")

    is_possible, reason = validate_mathematical_possibility(edge_params)
    print(f"\nResult: {'POSSIBLE' if is_possible else 'IMPOSSIBLE'}")
    print(f"Reason: {reason}")

    # Test case 4: Unconventional but mathematically valid parameters
    print("\n" + "="*60)
    print("4. Testing UNCONVENTIONAL but mathematically possible:")
    unconventional_params = {
        'gap_threshold': 10,        # Small gap requirement
        'entry_offset': 5.0,        # Large entry offset
        'target_offset': 0.5,       # Small target offset (closer to gap closure)
        'initial_stop_loss': 80,    # Large stop loss (high risk)
        'eleven_am_profit_threshold': 25,  # High profit requirement
        'eleven_am_loss_threshold': 75,    # High loss threshold but <= 80
        'eleven_am_tight_stop': 30         # Reasonable tight stop
    }

    for key, value in unconventional_params.items():
        print(f"   {key}: {value}")

    is_possible, reason = validate_mathematical_possibility(unconventional_params)
    print(f"\nResult: {'POSSIBLE' if is_possible else 'IMPOSSIBLE'}")
    print(f"Reason: {reason}")

    if is_possible:
        print("NOTE: These parameters might seem unconventional (high risk, small target)")
        print("      but they are MATHEMATICALLY POSSIBLE and should be tested!")
        print("      Let the optimizer decide if they're profitable.")

    print("\n" + "="*60)
    print("VALIDATOR TEST COMPLETE")
    print("Key principle: Only reject what's mathematically impossible,")
    print("               let data decide what's profitable!")
    print("="*60)

if __name__ == "__main__":
    test_mathematical_validator()