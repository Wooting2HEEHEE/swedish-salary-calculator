"""
Employer-specific rules for salary calculations.

This module contains the configuration and rules for different employers.
"""
from typing import Dict, Any, List, TypedDict, Optional
from datetime import time

class TimeRange(TypedDict):
    start: str  # HH:MM format
    end: str    # HH:MM format
    kr_per_hr: float

class EmployerRules(TypedDict):
    sem_rate: float
    overnight_pct: Optional[float]  # None if not applicable
    overnight_window: Optional[tuple[time, time]]  # (start_time, end_time)
    flat_bands: List[Dict[str, Any]]  # List of bands with weekdays, time range, and kr_per_hr

# NAKD rules (keeping existing behavior)
NAKD_RULES: EmployerRules = {
    "sem_rate": 0.12,  # 12% SEM
    "overnight_pct": None,  # Not applicable for NAKD
    "overnight_window": None,  # Not used for NAKD
    "flat_bands": []  # NAKD uses percentage-based OB, not flat rates
}

# Oatly rules
OATLY_RULES: EmployerRules = {
    "sem_rate": 0.125,  # 12.5% SEM
    "overnight_pct": 0.1396,  # 13.96% of base pay for overnight shifts
    "overnight_window": (time(0, 0), time(6, 0)),  # 00:00-06:00 (overnight premium applies to any shift including this period)
    "sunday_rate": 105.50,  # Sunday rate to be applied to all red days
    "flat_bands": [
        # Monday (Måndag)
        {"weekdays": [0], "start": "18:00", "end": "24:00", "kr_per_hr": 105.50},  # 18-24
        {"weekdays": [0], "start": "00:00", "end": "06:00", "kr_per_hr": 105.50},  # 00-06
        
        # Tuesday-Friday (Tisdag-Fredag)
        {"weekdays": [1, 2, 3, 4], "start": "18:00", "end": "24:00", "kr_per_hr": 40.30},  # 18-24
        {"weekdays": [1, 2, 3, 4], "start": "00:00", "end": "06:00", "kr_per_hr": 40.30},  # 00-06
        
        # Saturday (Lördag)
        {"weekdays": [5], "start": "00:00", "end": "18:00", "kr_per_hr": 61.65},  # 00-18
        {"weekdays": [5], "start": "18:00", "end": "24:00", "kr_per_hr": 105.50},  # 18-24
        
        # Sunday (Söndag) - This will be used as the base rate for all red days
        {"weekdays": [6], "start": "00:00", "end": "24:00", "kr_per_hr": 105.50}  # 00-24
    ]
}

def get_rules_for_employer(employer: str) -> EmployerRules:
    """
    Get the rules for a specific employer.
    
    Args:
        employer: The employer name (case-insensitive)
        
    Returns:
        The rules for the specified employer
        
    Raises:
        ValueError: If the employer is not recognized
    """
    employer = employer.upper()
    if employer == "NAKD":
        return NAKD_RULES
    elif employer == "OATLY":
        return OATLY_RULES
    else:
        raise ValueError(f"Unknown employer: {employer}")

def time_in_range(dt: time, start: time, end: time, overnight: bool = False) -> bool:
    """
    Check if a time falls within a range, handling overnight ranges.
    
    Args:
        dt: The time to check
        start: Start time of the range
        end: End time of the range
        overnight: Whether this is an overnight range (crosses midnight)
        
    Returns:
        bool: True if the time is within the range
    """
    if overnight:
        # For overnight ranges (e.g., 23:00-06:00)
        return dt >= start or dt < end
    else:
        # For normal ranges within the same day
        return start <= dt < end
