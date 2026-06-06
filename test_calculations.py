"""
Test script to verify salary calculations for both NAKD and Oatly employers.
"""
import sys
import os
from datetime import datetime, time

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the calculate_shift function from pylon
from pylon import calculate_shift, time_range

def test_nakd_weekday_evening():
    """Test NAKD weekday evening shift with 40% OB"""
    print("\n=== Testing NAKD Weekday Evening (18:00-23:00) ===")
    shift = {
        "date": "2024-01-08",  # Monday
        "day": "Måndag",
        "start": "18:00",
        "end": "23:00",
        "type": "Arbete",
        "hourly": 150.0,
        "breaks": [],
        "employer": "NAKD"
    }
    
    total, ob, sem = calculate_shift(shift)
    expected_ob = 5 * 150 * 0.40  # 5 hours at 40% OB
    
    print(f"Expected OB: {expected_ob:.2f} kr, Got: {ob:.2f} kr")
    print(f"Total pay: {total:.2f} kr (Base: 750.00 kr, OB: {ob:.2f} kr, SEM: {sem:.2f} kr)")
    assert abs(ob - expected_ob) < 0.01, f"Expected OB {expected_ob:.2f}, got {ob:.2f}"

def test_oatly_weekday_evening():
    """Test Oatly weekday evening shift with flat rate OB"""
    print("\n=== Testing Oatly Weekday Evening (18:00-23:00) ===")
    shift = {
        "date": "2024-01-09",  # Tuesday
        "day": "Tisdag",
        "start": "18:00",
        "end": "23:00",
        "type": "Arbete",
        "hourly": 150.0,
        "breaks": [],
        "employer": "OATLY"
    }
    
    total, ob, sem = calculate_shift(shift)
    # Expected: 5 hours at 40.30 kr/h flat rate (Tuesday-Friday rate)
    expected_ob = 5 * 40.30
    
    print(f"Expected OB: {expected_ob:.2f} kr, Got: {ob:.2f} kr")
    print(f"Total pay: {total:.2f} kr (Base: 750.00 kr, OB: {ob:.2f} kr, SEM: {sem:.2f} kr)")
    assert abs(ob - expected_ob) < 0.01, f"Expected OB {expected_ob:.2f}, got {ob:.2f}"

def test_oatly_overnight():
    """Test Oatly overnight shift with flat rate OB and overnight premium"""
    print("\n=== Testing Oatly Overnight Shift (22:00-06:00) ===")
    shift = {
        "date": "2024-01-08",  # Monday night to Tuesday
        "day": "Måndag",
        "start": "22:00",
        "end": "06:00",
        "type": "Arbete",
        "hourly": 150.0,
        "breaks": [],
        "employer": "OATLY"
    }
    
    total, ob, sem = calculate_shift(shift)
    
    # Calculate expected values
    base_hours = 8  # 22:00-06:00 = 8 hours
    base_pay = base_hours * 150.0
    
    # OB breakdown:
    # 22:00-23:59: 2h * 105.50 kr/h (Monday 18:00-24:00 rate)
    # 00:00-06:00: 6h * 40.30 kr/h (Tuesday 00:00-06:00 rate)
    expected_ob = (2 * 105.50) + (6 * 40.30)
    
    # Overnight premium: 13.96% of base pay
    expected_overnight = base_pay * 0.1396
    
    # Total should be: base + ob + overnight
    expected_total = base_pay + expected_ob + expected_overnight
    
    print(f"Expected OB: {expected_ob:.2f} kr, Got: {ob:.2f} kr")
    print(f"Expected Overnight Premium: {expected_overnight:.2f} kr")
    print(f"Total pay: {total:.2f} kr (Expected: {expected_total:.2f} kr)")
    
    assert abs(ob - expected_ob) < 0.01, f"Expected OB {expected_ob:.2f}, got {ob:.2f}"
    assert abs(total - expected_total) < 0.01, f"Expected total {expected_total:.2f}, got {total:.2f}"

def test_oatly_sunday():
    """Test Oatly Sunday shift with flat rate OB"""
    print("\n=== Testing Oatly Sunday Shift (10:00-18:00) ===")
    shift = {
        "date": "2024-01-14",  # Sunday
        "day": "Söndag",
        "start": "10:00",
        "end": "18:00",
        "type": "Arbete",
        "hourly": 150.0,
        "breaks": [],
        "employer": "OATLY"
    }
    
    total, ob, sem = calculate_shift(shift)
    
    # Expected: 8 hours at 105.50 kr/h flat rate for Sunday
    expected_ob = 8 * 105.50
    
    print(f"Expected OB: {expected_ob:.2f} kr, Got: {ob:.2f} kr")
    print(f"Total pay: {total:.2f} kr (Base: 1200.00 kr, OB: {ob:.2f} kr, SEM: {sem:.2f} kr)")
    assert abs(ob - expected_ob) < 0.01, f"Expected OB {expected_ob:.2f}, got {ob:.2f}"

def test_nakd_overnight():
    """Test NAKD overnight shift with percentage-based OB"""
    print("\n=== Testing NAKD Overnight Shift (22:00-06:00) ===")
    shift = {
        "date": "2024-01-08",  # Monday night to Tuesday
        "day": "Måndag",
        "start": "22:00",
        "end": "06:00",
        "type": "Arbete",
        "hourly": 150.0,
        "breaks": [],
        "employer": "NAKD"
    }
    
    total, ob, sem = calculate_shift(shift)
    
    # Expected OB breakdown:
    # 22:00-22:59: 1h * 150 * 0.40 (40% OB - from Mån–fre 18-23)
    # 23:00-05:59: 7h * 150 * 0.70 (70% OB - from Mån–fre 23-06)
    expected_ob = (1 * 150 * 0.40) + (7 * 150 * 0.70)
    
    print(f"Expected OB: {expected_ob:.2f} kr, Got: {ob:.2f} kr")
    print(f"Total pay: {total:.2f} kr (Base: 1200.00 kr, OB: {ob:.2f} kr, SEM: {sem:.2f} kr)")
    assert abs(ob - expected_ob) < 0.01, f"Expected OB {expected_ob:.2f}, got {ob:.2f}"

if __name__ == "__main__":
    print("=== Running Salary Calculation Tests ===")
    
    # Run all test functions
    test_nakd_weekday_evening()
    test_oatly_weekday_evening()
    test_oatly_overnight()
    test_oatly_sunday()
    test_nakd_overnight()
    
    print("\n=== All tests completed successfully! ===")
