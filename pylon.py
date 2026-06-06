import tkinter as tk
from tkinter import messagebox, filedialog, Listbox, END, SINGLE, Scrollbar, Toplevel
from tkcalendar import Calendar
import pyperclip
import json
import os
import csv
from datetime import datetime, date, time, timedelta
from typing import Dict, Any, List, Tuple, Optional
import customtkinter as ctk
import pyperclip

# Import employer rules
from employer_rules import get_rules_for_employer

# --------------------------------------
# SETTINGS
# --------------------------------------
SEMESTER_PERCENT = 0.12  # Default for NAKD
SICK_PERCENT = 0.80
SCHEMA_DIR = "scheman"
BREAKS_FILE = "default_breaks.json"
SESSION_FILE = "session.json"
DEFAULT_EMPLOYER = "NAKD"  # Default employer

os.makedirs(SCHEMA_DIR, exist_ok=True)

# OB rules & percentages - Uppdaterade regler enligt specifikation
OB_RULES = [
    # Måndag natt (00:00-06:00) - +70%
    {"name": "Mån 00-06", "start": 0, "end": 6, "days": ["Måndag"], "percent": 0.7},
    
    # Måndag-fredag morgon (06:00-07:00) - +40%
    {"name": "Mån–fre 06-07", "start": 6, "end": 7, "days": ["Måndag","Tisdag","Onsdag","Torsdag","Fredag"], "percent": 0.4},
    
    # Måndag-fredag kväll (18:00-23:00) - +40%
    {"name": "Mån–fre 18-23", "start": 18, "end": 23, "days": ["Måndag","Tisdag","Onsdag","Torsdag","Fredag"], "percent": 0.4},
    
    # Måndag-fredag natt (23:00-06:00) - +70% (går över midnatt)
    {"name": "Mån–fre 23-06", "start": 23, "end": 6, "days": ["Måndag","Tisdag","Onsdag","Torsdag","Fredag"], "percent": 0.7, "overnight": True},
    
    # Lördag natt (00:00-06:00) - +70%
    {"name": "Lör 00-06", "start": 0, "end": 6, "days": ["Lördag"], "percent": 0.7},
    
    # Lördag dag (06:00-23:00) - +40%
    {"name": "Lör 06-23", "start": 6, "end": 23, "days": ["Lördag"], "percent": 0.4},
    
    # Lördag natt (23:00-00:00) - +70%
    {"name": "Lör 23-00", "start": 23, "end": 0, "days": ["Lördag"], "percent": 0.7, "overnight": True},
    
    # Söndag hela dagen (00:00-24:00) - +100%
    {"name": "Sön 00-24", "start": 0, "end": 24, "days": ["Söndag"], "percent": 1.0}
]

# Skapa en enklare lookup för OB-procent
OB_PERCENT = {rule["name"]: rule["percent"] for rule in OB_RULES}

# --------------------------------------
# UTILS
# --------------------------------------
def normalize_time(t_str):
    if not t_str or not isinstance(t_str, str):
        return None
        
    t_str = t_str.strip()
    
    # If already in HH:MM format, validate and return
    if ':' in t_str:
        try:
            # Try to parse as HH:MM
            h, m = map(int, t_str.split(':'))
            if 0 <= h <= 23 and 0 <= m <= 59:
                return f"{h:02d}:{m:02d}"
            return None
        except (ValueError, IndexError):
            return None
    
    # Handle flexible time formats
    if not t_str.replace('.', '').isdigit():
        return None
    
    # Handle decimal hours (e.g., 7.5 for 7:30)
    if '.' in t_str or ',' in t_str:
        try:
            # Replace comma with dot for decimal point
            hours = float(t_str.replace(',', '.'))
            if 0 <= hours < 24:
                h = int(hours)
                m = int(round((hours - h) * 60))
                if m == 60:  # Handle overflow (e.g., 1.999... becomes 2:00)
                    h += 1
                    m = 0
                if h < 24:  # Still valid after overflow check
                    return f"{h:02d}:{m:02d}"
            return None
        except (ValueError, TypeError):
            return None
    
    # Handle formats like '9' or '930' or '1830'
    if t_str.isdigit():
        # Handle formats like '9' -> '09:00'
        if len(t_str) <= 2:  # Just hours
            hours = int(t_str)
            if 0 <= hours <= 23:
                return f"{hours:02d}:00"
        # Handle formats like '930' -> '09:30' or '1830' -> '18:30'
        elif len(t_str) == 3:  # Format like '930' -> '09:30'
            hours = int(t_str[0])
            minutes = int(t_str[1:3])
            if 0 <= hours <= 9 and 0 <= minutes <= 59:
                return f"0{hours}:{minutes:02d}"
        elif len(t_str) == 4:  # Format like '0930' or '2130'
            hours = int(t_str[:2])
            minutes = int(t_str[2:])
            if 0 <= hours <= 23 and 0 <= minutes <= 59:
                return f"{hours:02d}:{minutes:02d}"
    
    return None

def parse_break_time(time_str):
    """Parse a time string that could be in various formats (e.g., '9', '930', '09:30') into a datetime.time object."""
    time_str = time_str.strip()
    
    # Handle formats like '9' or '930'
    if ':' not in time_str:
        if len(time_str) <= 2:  # Just hours, e.g. '9'
            time_str = f"{time_str.zfill(2)}:00"
        else:  # Format like '930'
            time_str = f"{time_str[:-2].zfill(2)}:{time_str[-2:]}"
    
    # Validate the time format
    try:
        return datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        raise ValueError(f"Invalid time format: {time_str}. Expected HH:MM, HHMM, or H")

def time_range(start_str, end_str, base_date=None):
    """
    Convert start and end time strings to datetime objects, handling overnight shifts.
    Korrekt hantering av pass som går över midnatt (t.ex. 22:30-06:45).
    """
    if base_date is None:
        base_date = datetime.today()
    else:
        base_date = datetime.strptime(base_date, "%Y-%m-%d")
    
    start_time = parse_break_time(start_str)
    end_time = parse_break_time(end_str)
    
    start = datetime.combine(base_date, start_time)
    end = datetime.combine(base_date, end_time)
    
    # If end time is on the next day, add a day
    # This handles cases like 22:30-06:45 where the shift crosses midnight
    if end_time <= start_time:  # Crosses midnight
        end += timedelta(days=1)
        print(f"Shift crosses midnight: {start} to {end} (next day)")
    
    return start, end

def date_to_weekday(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        days = ["Måndag","Tisdag","Onsdag","Torsdag","Fredag","Lördag","Söndag"]
        return days[dt.weekday()]
    except:
        return None

# --------------------------------------
# CALCULATION
# --------------------------------------
def calculate_shift(shift):
    """
    Beräknar lön för ett enskilt pass med korrekt hantering av:
    - Pass över midnatt (t.ex. 22:30-06:45)
    - OB-regler baserat på tid och veckodag
    - Obetalda raster
    - Detaljerad uppdelning av lön
    
    Args:
        shift: Dictionary containing shift details including:
            - day: Weekday name in Swedish
            - start: Start time (HH:MM)
            - end: End time (HH:MM)
            - hourly: Hourly rate
            - type: Shift type (Arbete, Semester, Sjuk, etc.)
            - breaks: List of break periods
            - is_red: Boolean for red days
            - date: Date in YYYY-MM-DD format (optional)
            - employer: Employer name (defaults to NAKD)
    
    Returns:
        Tuple of (total_pay, ob_pay, sem_pay, breakdown)
    """
    print("\n=== Starting shift calculation ===")
    day = shift.get("day")
    start = shift.get("start")
    end = shift.get("end")
    hourly = shift.get("hourly")
    typ = shift.get("type")
    breaks = shift.get("breaks", [])
    is_red = shift.get("is_red", False)
    employer = shift.get("employer", DEFAULT_EMPLOYER).upper()
    
    print(f"Shift: {day} {start}-{end}, Hourly: {hourly}, Type: {typ}, "
          f"Red day: {is_red}, Employer: {employer}")
    
    # Get rules for the specified employer
    try:
        rules = get_rules_for_employer(employer)
    except ValueError as e:
        print(f"Warning: {e}. Using default employer ({DEFAULT_EMPLOYER})")
        rules = get_rules_for_employer(DEFAULT_EMPLOYER)
        employer = DEFAULT_EMPLOYER
    
    # Initialize totals and breakdown
    base_total = 0
    ob_total = 0
    overtime_total = 0
    overnight_premium = 0  # Initialize overnight_premium
    shift_breakdown = {'has_overnight': False}  # Initialize shift_breakdown
    
    # Convert break times to datetime objects relative to the shift date
    shift_date = shift.get("date", datetime.today().strftime("%Y-%m-%d"))
    print(f"Shift date: {shift_date}")
    sdt, edt = time_range(start, end, shift_date)
    print(f"Shift datetime: {sdt} to {edt}")
    
    # Process breaks into datetime ranges with proper date handling
    break_ranges = []
    for i, b in enumerate(breaks, 1):
        if not b or len(b) < 2:
            continue
            
        try:
            # If break is already in datetime format (from GUI)
            if isinstance(b[0], datetime):
                b_start_dt, b_end_dt = b[0], b[1]
            # If break is a string in format "HH:MM-HH:MM"
            elif isinstance(b, str) and '-' in b:
                b_start, b_end = b.split('-')
                # Determine which date to use for the break
                # If break time is before shift start time, it's on the next day
                break_start_time = datetime.strptime(b_start, "%H:%M").time()
                if break_start_time < sdt.time():
                    # Break is on the next day
                    break_date = (sdt + timedelta(days=1)).strftime("%Y-%m-%d")
                else:
                    # Break is on the same day as shift start
                    break_date = shift_date
                
                b_start_dt = datetime.strptime(f"{break_date} {b_start}", "%Y-%m-%d %H:%M")
                b_end_dt = datetime.strptime(f"{break_date} {b_end}", "%Y-%m-%d %H:%M")
                # Handle breaks that cross midnight
                if b_end_dt <= b_start_dt:
                    b_end_dt += timedelta(days=1)
            # If break is a list with string times ["HH:MM", "HH:MM"]
            elif isinstance(b[0], str) and ':' in b[0]:
                # Determine which date to use for the break
                break_start_time = datetime.strptime(b[0], "%H:%M").time()
                if break_start_time < sdt.time():
                    # Break is on the next day
                    break_date = (sdt + timedelta(days=1)).strftime("%Y-%m-%d")
                else:
                    # Break is on the same day as shift start
                    break_date = shift_date
                
                b_start_dt = datetime.strptime(f"{break_date} {b[0]}", "%Y-%m-%d %H:%M")
                b_end_dt = datetime.strptime(f"{break_date} {b[1]}", "%Y-%m-%d %H:%M")
                if b_end_dt <= b_start_dt:
                    b_end_dt += timedelta(days=1)
            # If break is in string timestamp format
            else:
                b_start_dt = datetime.fromisoformat(b[0]) if isinstance(b[0], str) else b[0]
                b_end_dt = datetime.fromisoformat(b[1]) if isinstance(b[1], str) else b[1]
                
            break_ranges.append((b_start_dt, b_end_dt))
            print(f"Break {i}: {b_start_dt.time()} to {b_end_dt.time()}")
            
        except (ValueError, IndexError, AttributeError) as e:
            print(f"Warning: Could not parse break time: {b}, error: {e}")
    
    # Debug: Print all break ranges
    print(f"Total break ranges: {len(break_ranges)}")
    for i, (b_start, b_end) in enumerate(break_ranges, 1):
        print(f"Break range {i}: {b_start} to {b_end}")
        print(f"  - Break {i} duration: {(b_end - b_start).total_seconds() / 60:.1f} minutes")
        print(f"  - Break {i} within shift: {sdt <= b_start < edt or sdt < b_end <= edt}")
    
    # Calculate total shift duration
    total_minutes = int((edt - sdt).total_seconds() / 60)
    print(f"Total shift minutes: {total_minutes} ({total_minutes/60:.2f} hours)")
    
    # Get the next day for day transitions
    days = ["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"]
    next_day = days[(days.index(day) + 1) % 7]
    print(f"Next day after {day}: {next_day}")
    
    # Track time periods for detailed breakdown
    time_periods = []
    current_period = None
    
    # Process each minute of the shift
    for minute in range(total_minutes):
        current_time = sdt + timedelta(minutes=minute)
        
        # Calculate rate per minute
        rate = hourly / 60
        
        # Check if current minute is in any break (unpaid)
        in_break = False
        for b_start, b_end in break_ranges:
            if b_start <= current_time < b_end:
                in_break = True
                # Debug: Print when we're in a break
                if current_time.minute == 0:  # Only print at the start of each hour
                    print(f"  - {current_time.strftime('%H:%M')}: IN BREAK (unpaid) - {b_start.strftime('%H:%M')} to {b_end.strftime('%H:%M')}")
                break
        
        if in_break:
            continue  # Skip both base pay and OB for break times - these minutes are unpaid
            
        # Determine if we've crossed into the next day
        current_day = next_day if current_time.day != sdt.day else day
        
        # Calculate base pay for this minute (only if not in break)
        base_total += rate
        minute_ob = 0
        minute_overtime = 0
        
        # Handle different shift types
        if typ == "Sjuk":
            minute_ob = rate * SICK_PERCENT
        elif typ == "Semester":
            # No additional OB for vacation
            pass
        elif is_red:
            # 100% OB on red days (unless overridden by employer rules)
            if employer != "OATLY":  # Oatly doesn't have special handling for red days
                minute_ob = rate
        elif current_day == "Söndag" and employer != "OATLY":
            # 100% OB on Sundays (unless overridden by employer rules)
            minute_ob = rate
        
        # Apply employer-specific rules if no OB has been set yet
        if minute_ob == 0:
            if employer == "NAKD":
                # NAKD uses percentage-based OB from OB_RULES
                ob_percent = 0
                current_hour = current_time.hour
                
                # Find matching rule from OB_RULES
                for rule in OB_RULES:
                    # Handle overnight rules (e.g., 23:00-06:00)
                    if rule.get("overnight", False):
                        if current_day in rule["days"] and (current_hour >= rule["start"] or current_hour < rule["end"]):
                            ob_percent = rule["percent"]
                            break
                    else:
                        # Regular rules
                        if current_day in rule["days"] and rule["start"] <= current_hour < rule["end"]:
                            ob_percent = rule["percent"]
                            break
                
                # Calculate OB as percentage of base rate
                minute_ob = rate * ob_percent
                
            elif employer == "OATLY":
                # Oatly uses flat rate OB from rules["flat_bands"]
                current_hour = current_time.hour
                current_minute = current_time.minute
                current_hour_min = current_hour * 60 + current_minute
                
                # Get the actual date for this minute to handle weekdays correctly
                current_date = sdt.date() + timedelta(days=(sdt + timedelta(minutes=minute)).date().toordinal() - sdt.date().toordinal())
                current_weekday = current_date.weekday()  # 0=Monday, 6=Sunday
                
                # For debugging
                # weekdays = ['Måndag', 'Tisdag', 'Onsdag', 'Torsdag', 'Fredag', 'Lördag', 'Söndag']
                # print(f"\nTime: {current_time.strftime('%Y-%m-%d %H:%M')} ({weekdays[current_weekday]})")
                
                # Reset minute_ob for this minute
                minute_ob = 0
                
                # First, calculate base OB based on time and weekday
                if is_red:
                    # For red days, use Sunday rates for all hours
                    for band in rules.get("flat_bands", []):
                        if 6 in band["weekdays"]:
                            start_str = band["start"]
                            end_str = band["end"]
                            
                            # Convert to minutes since midnight
                            start_h, start_m = map(int, start_str.split(':'))
                            end_h, end_m = map(int, end_str.split(':'))
                            
                            band_start_min = start_h * 60 + start_m
                            band_end_min = end_h * 60 + end_m
                            
                            if end_str == "24:00":
                                band_end_min = 24 * 60
                            
                            # Check if current time is within this band
                            if band_start_min <= current_hour_min < band_end_min:
                                minute_ob = band["kr_per_hr"] / 60
                                # print(f"  - RED DAY: Using Sunday rate {band['kr_per_hr']} kr/h for {current_time.strftime('%H:%M')}")
                                break
                else:
                    # For non-red days, use the normal weekday bands
                    for band in rules.get("flat_bands", []):
                        if current_weekday in band["weekdays"]:
                            start_str = band["start"]
                            end_str = band["end"]
                            
                            # Convert to minutes since midnight
                            start_h, start_m = map(int, start_str.split(':'))
                            end_h, end_m = map(int, end_str.split(':'))
                            
                            band_start_min = start_h * 60 + start_m
                            band_end_min = end_h * 60 + end_m
                            
                            if end_str == "24:00":
                                band_end_min = 24 * 60
                            
                            # Check if current time is within this band
                            if band_start_min < band_end_min:
                                # Normal case: band within same day
                                if band_start_min <= current_hour_min < band_end_min:
                                    minute_ob = band["kr_per_hr"] / 60
                                    # print(f"  - Using rate {band['kr_per_hr']} kr/h for {current_time.strftime('%H:%M')} ({weekdays[current_weekday]})")
                                    break
                            else:
                                # Band crosses midnight (e.g., 22:00-06:00)
                                if current_hour_min >= band_start_min or current_hour_min < band_end_min:
                                    minute_ob = band["kr_per_hr"] / 60
                                    # print(f"  - Using overnight rate {band['kr_per_hr']} kr/h for {current_time.strftime('%H:%M')} ({weekdays[current_weekday]})")
                                    break
                
                # Check if any part of the shift falls within the overnight window (00:00-06:00)
                # We'll do this check once per shift, not per minute
                if minute == 0:  # Only check at the start of the shift
                    shift_has_overnight = False
                    shift_minutes = (edt - sdt).total_seconds() / 60
                    
                    # Check each minute of the shift to see if it falls in the overnight window
                    for m in range(int(shift_minutes) + 1):
                        check_time = sdt + timedelta(minutes=m)
                        if 0 <= check_time.hour < 6:  # Between 00:00-06:00
                            shift_has_overnight = True
                            break
                    
                    # Store this in shift_breakdown for later use
                    shift_breakdown['has_overnight'] = shift_has_overnight
                
                # Add 13.96% of base rate for all Oatly shifts
                if employer == "OATLY":
                    minute_ob += rate * 0.1396
                    # print(f"  - Adding 13.96% shift premium: {rate * 0.1396:.2f} kr/h")
            else:
                # Default to NAKD rules for unknown employers
                minute_ob = 0
        
        ob_total += minute_ob
        
        # Track periods for detailed breakdown
        if current_time.minute == 0:  # At the start of each hour
            time_periods.append({
                'time': current_time,
                'day': current_day,
                'hour': current_time.hour,
                'base': rate * 60,  # Hourly rate
                'ob': minute_ob * 60,  # Hourly OB
                'overtime': minute_overtime * 60  # Hourly overtime
            })
    
    # Handle SEM calculation
    sem_amount = 0
    sem_rate = rules.get("sem_rate", 0)
    is_special_shift = typ in ["Semester", "Sjuk", "VAB"]
    
    if typ == "Semester":
        # For Semester: just hours × hourly rate, nothing else
        total = base_total
        ob_total = 0
        overtime_total = 0
        overnight_premium = 0
        sem_amount = 0  # No SEM for Semester shifts
    elif typ in ["Sjuk", "VAB"]:
        # For Sjuk/VAB: 80% of base pay
        total = round(base_total * 0.8, 2)
        ob_total = 0
        overtime_total = 0
        overnight_premium = 0
        sem_amount = 0  # No SEM for sick leave
    else:
        # For regular shifts
        total = base_total + ob_total + overtime_total + overnight_premium
        if employer in ["OATLY", "NAKD"]:
            sem_amount = round(base_total * sem_rate, 2)
        else:
            sem_amount = 0
    
    # Calculate salary without SEM for display
    salary_without_sem = total
    
    # For detailed breakdown
    breakdown = {
        'employer': employer,
        'type': typ,
        'hours': total_minutes/60,
        'hourly_rate': hourly,
        'base_pay': base_total,
        'ob': ob_total,
        'overtime': overtime_total,
        'overnight_premium': overnight_premium,
        'sem': sem_amount,
        'total': total,
        'total_with_sem': total + sem_amount if not is_special_shift else total,
        'is_special_shift': is_special_shift
    }
    
    return total, ob_total, sem_amount, breakdown


def get_detailed_breakdown(shift):
    """
    Returnerar en detaljerad uppdelning av lön för ett pass.
    Inkluderar grundlön, OB, övertid, nattetillägg, SEM och totalt belopp.
    # ... rest of the code remains the same ...
    Använder samma logik som calculate_shift för att hantera raster korrekt.
    
    Args:
        shift: Dictionary containing shift details (same as calculate_shift)
        
    Returns:
        Dictionary with detailed breakdown of pay components
    """
    # Get employer from shift or use default
    employer = shift.get("employer", DEFAULT_EMPLOYER).upper()
    try:
        rules = get_rules_for_employer(employer)
    except ValueError:
        rules = get_rules_for_employer(DEFAULT_EMPLOYER)
        employer = DEFAULT_EMPLOYER
    
    # Calculate total pay with all components
    total, ob, sem, breakdown = calculate_shift(shift)
    
    # Extract components from the shift
    hourly = shift.get("hourly")
    typ = shift.get("type")
    is_red = shift.get("is_red", False)
    
    # Get base pay from the breakdown if available, otherwise calculate it
    base_pay = breakdown.get('base_pay', total - ob - sem)
    
    # Get overnight premium from breakdown if available
    overnight_premium = breakdown.get('overnight_premium', 0)
    
    # If we don't have a breakdown, try to calculate it
    if overnight_premium == 0 and rules.get("overnight_pct"):
        # Need to check if any minute falls in the overnight window
        shift_date = shift.get("date", datetime.today().strftime("%Y-%m-%d"))
        try:
            sdt, edt = time_range(shift.get("start"), shift.get("end"), shift_date)
        except ValueError as e:
            print(f"Error in time_range: {e}")
            sdt, edt = None, None
        
        # Check if shift crosses midnight
        if sdt.date() != edt.date():
            # If shift crosses midnight, it definitely includes the overnight period
            overnight_applies = True
        else:
            # Check if shift includes any part of the overnight window
            overnight_start, overnight_end = rules["overnight_window"]
            shift_start = sdt.time()
            shift_end = edt.time()
            
            # Check if shift overlaps with overnight window
            if overnight_start < overnight_end:  # Normal case (not crossing midnight)
                overnight_applies = (shift_start <= overnight_end and 
                                   shift_end >= overnight_start)
            else:  # Overnight window crosses midnight
                overnight_applies = (shift_start <= overnight_end or 
                                   shift_end >= overnight_start)
        
        if overnight_applies:
            # For Oatly, the overnight premium is already included in the total from calculate_shift
            # So we need to extract it from the total
            if employer == "OATLY":
                # Calculate what the base pay would be without overnight premium
                base_without_overnight = base_pay / (1 + rules["overnight_pct"])
                overnight_premium = base_pay - base_without_overnight
                base_pay = base_without_overnight
    
    # Calculate hours
    shift_start = shift.get("start")
    shift_end = shift.get("end")
    shift_date = shift.get("date", datetime.today().strftime("%Y-%m-%d"))
    sdt, edt = time_range(shift_start, shift_end, shift_date)
    total_minutes = (edt - sdt).total_seconds() / 60
    total_hours = total_minutes / 60
    
    # Calculate break minutes
    break_minutes = 0
    for b in shift.get("breaks", []):
        if len(b) >= 2:
            b_start, b_end = b[:2]
            if isinstance(b_start, str) and isinstance(b_end, str):
                b_start_dt = datetime.strptime(f"{shift_date} {b_start}", "%Y-%m-%d %H:%M")
                b_end_dt = datetime.strptime(f"{shift_date} {b_end}", "%Y-%m-%d %H:%M")
                if b_end_dt < b_start_dt:
                    b_end_dt += timedelta(days=1)
                # Check if break is within shift
                if (sdt <= b_start_dt < edt) or (sdt < b_end_dt <= edt) or \
                   (b_start_dt <= sdt and b_end_dt >= edt):
                    # Calculate overlap
                    overlap_start = max(sdt, b_start_dt)
                    overlap_end = min(edt, b_end_dt)
                    if overlap_start < overlap_end:
                        break_minutes += (overlap_end - overlap_start).total_seconds() / 60
    
    worked_minutes = max(0, total_minutes - break_minutes)
    worked_hours = worked_minutes / 60
    
    # Format the breakdown
    breakdown = {
        'shift_info': {
            'date': shift_date,
            'day': shift.get("day"),
            'start': shift_start,
            'end': shift_end,
            'type': typ,
            'is_red_day': is_red,
            'employer': employer
        },
        'hours': {
            'total_hours': round(total_hours, 2),
            'break_hours': round(break_minutes / 60, 2),
            'worked_hours': round(worked_hours, 2)
        },
        'pay': {
            'hourly_rate': hourly,
            'base_pay': round(base_pay, 2),
            'ob_pay': round(ob, 2),
            'overtime_pay': 0,  # Not implemented yet
            'overnight_premium': round(overnight_premium, 2) if overnight_premium > 0 else 0,
            'semester_pay': round(sem, 2) if sem > 0 else 0,
            'total_pay': round(total, 2)
        },
        'employer': employer,
        'details': {
            'sem_rate': rules["sem_rate"],
            'overnight_applies': overnight_premium > 0,
            'ob_type': 'flat_rate' if employer == 'OATLY' else 'percentage',
            'overnight_pct': rules.get("overnight_pct") if employer == 'OATLY' else None
        }
    }
    
    return breakdown
    breakdown2 = get_detailed_breakdown(test_shift2)
    print(f"Förväntat: Grundlön 8.25h * 150kr = 1237.5kr, OB 70% på natt (23-06)")
    print(f"Faktiskt: Grundlön {breakdown2['pay']['base_pay']}kr, OB {breakdown2['pay']['ob_pay']}kr")
    
    # Test 3: Söndagspass 10:00-18:00 (100% OB)
    test_shift3 = {
        'date': '2024-01-14',  # Söndag
        'day': 'Söndag',
        'start': '10:00',
        'end': '18:00',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('13:00', '13:30')],  # 30 min lunch
        'is_red': False
    }
    
    print("\n--- Test 3: Söndagspass 10:00-18:00 (100% OB) ---")
    total3, ob3, sem3 = calculate_shift(test_shift3)
    breakdown3 = get_detailed_breakdown(test_shift3)
    print(f"Förväntat: Grundlön 7.5h * 150kr = 1125kr, OB 100% = 1125kr")
    print(f"Faktiskt: Grundlön {breakdown3['pay']['base_pay']}kr, OB {breakdown3['pay']['ob_pay']}kr")
    
    # Test 4: Lördag kväll 18:00-02:00 (OB 18:00-23:00 = 40%, 23:00-00:00 = 70%)
    test_shift4 = {
        'date': '2024-01-13',  # Lördag
        'day': 'Lördag',
        'start': '18:00',
        'end': '02:00',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('22:00', '22:30')],  # 30 min rast
        'is_red': False
    }
    
    print("\n--- Test 4: Lördag kväll 18:00-02:00 (OB 18:00-23:00 = 40%, 23:00-00:00 = 70%) ---")
    total4, ob4, sem4 = calculate_shift(test_shift4)
    breakdown4 = get_detailed_breakdown(test_shift4)
    print(f"Förväntat: Grundlön 7.5h * 150kr = 1125kr, OB på lördag kväll (40%) och natt (70%)")
    print(f"Faktiskt: Grundlön {breakdown4['pay']['base_pay']}kr, OB {breakdown4['pay']['ob_pay']}kr")
    
    # Test 5: Pass som sträcker sig över flera OB-perioder - måndag 05:00-09:00
    test_shift5 = {
        'date': '2024-01-15',  # Måndag
        'day': 'Måndag',
        'start': '05:00',
        'end': '09:00',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [],  # Inga raster
        'is_red': False
    }
    
    print("\n--- Test 5: Pass över flera OB-perioder måndag 05:00-09:00 ---")
    print("Förväntat: 05:00-06:00 = 70% OB, 06:00-07:00 = 40% OB, 07:00-09:00 = 0% OB")
    total5, ob5, sem5 = calculate_shift(test_shift5)
    breakdown5 = get_detailed_breakdown(test_shift5)
    print(f"Faktiskt: Grundlön {breakdown5['pay']['base_pay']}kr, OB {breakdown5['pay']['ob_pay']}kr")
    
    # Test 6: Röda dagar (100% OB)
    test_shift6 = {
        'date': '2024-01-01',  # Nyårsdagen
        'day': 'Måndag',
        'start': '10:00',
        'end': '18:00',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('13:00', '13:30')],  # 30 min lunch
        'is_red': True
    }
    
    print("\n--- Test 6: Röd dag 10:00-18:00 (100% OB) ---")
    total6, ob6, sem6 = calculate_shift(test_shift6)
    breakdown6 = get_detailed_breakdown(test_shift6)
    print(f"Förväntat: Grundlön 7.5h * 150kr = 1125kr, OB 100% = 1125kr")
    print(f"Faktiskt: Grundlön {breakdown6['pay']['base_pay']}kr, OB {breakdown6['pay']['ob_pay']}kr")
    
    # Test 7: Pass med raster för att verifiera att raster dras korrekt
    test_shift7 = {
        'date': '2024-01-15',  # Måndag
        'day': 'Måndag',
        'start': '22:30',
        'end': '06:45',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('02:00', '02:30')],  # 30 min rast under natten
        'is_red': False
    }
    
    print("\n--- Test 7: Nattpass med raster 22:30-06:45 (30 min rast 02:00-02:30) ---")
    total7, ob7, sem7 = calculate_shift(test_shift7)
    breakdown7 = get_detailed_breakdown(test_shift7)
    print(f"Förväntat: 8.25h totalt - 0.5h rast = 7.75h arbetade timmar")
    print(f"Faktiskt: {breakdown7['hours']['total_hours']:.2f}h totalt - {breakdown7['hours']['break_hours']:.2f}h rast = {breakdown7['hours']['worked_hours']:.2f}h arbetade")
    print(f"Grundlön: {breakdown7['pay']['base_pay']}kr, OB: {breakdown7['pay']['ob_pay']}kr, Totalt: {breakdown7['pay']['total_pay']}kr")
    
    # Test 8: Verifiera att raster visas korrekt i uppdelningen
    print("\n--- Test 8: Verifiera att raster visas korrekt ---")
    print("Raster i shift:", test_shift7['breaks'])
    print("Raster i breakdown:", breakdown7['hours']['break_hours'])
    
    # Test 9: Verifiera att raster dras korrekt från beräkningen
    print("\n--- Test 9: Verifiera att raster dras korrekt från beräkningen ---")
    print("Förväntat: 8.25h totalt - 0.5h rast = 7.75h arbetade timmar")
    print("Faktiskt arbetade timmar:", breakdown7['hours']['worked_hours'])
    print("Faktiskt raster:", breakdown7['hours']['break_hours'])
    print("Faktiskt totalt:", breakdown7['hours']['total_hours'])
    print("Grundlön (ska vara 7.75h * 150kr = 1162.5kr):", breakdown7['pay']['base_pay'])
    
    # Test 10: Enkel test för att verifiera att raster fungerar
    print("\n--- Test 10: Enkel test för raster ---")
    simple_shift = {
        'date': '2024-01-15',  # Måndag
        'day': 'Måndag',
        'start': '22:30',
        'end': '06:45',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('01:00', '02:00')],  # 1 timme rast
        'is_red': False
    }
    
    print("Testar pass 22:30-06:45 med 1 timme rast 01:00-02:00")
    total10, ob10, sem10 = calculate_shift(simple_shift)
    breakdown10 = get_detailed_breakdown(simple_shift)
    print(f"Förväntat: 8.25h totalt - 1h rast = 7.25h arbetade timmar")
    print(f"Faktiskt: {breakdown10['hours']['total_hours']:.2f}h totalt - {breakdown10['hours']['break_hours']:.2f}h rast = {breakdown10['hours']['worked_hours']:.2f}h arbetade")
    print(f"Grundlön (ska vara 7.25h * 150kr = 1087.5kr): {breakdown10['pay']['base_pay']}kr")
    
    # Test 11: Enkel test för att verifiera att raster fungerar korrekt
    print("\n--- Test 11: Enkel test för raster (22:30-06:45 med rast 01:00-02:00) ---")
    simple_break_shift = {
        'date': '2024-01-15',  # Måndag
        'day': 'Måndag',
        'start': '22:30',
        'end': '06:45',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('01:00', '02:00')],  # 1 timme rast
        'is_red': False
    }
    
    print("Testar pass 22:30-06:45 med 1 timme rast 01:00-02:00")
    total11, ob11, sem11 = calculate_shift(simple_break_shift)
    breakdown11 = get_detailed_breakdown(simple_break_shift)
    print(f"Förväntat: 8.25h totalt - 1h rast = 7.25h arbetade timmar")
    print(f"Faktiskt: {breakdown11['hours']['total_hours']:.2f}h totalt - {breakdown11['hours']['break_hours']:.2f}h rast = {breakdown11['hours']['worked_hours']:.2f}h arbetade")
    print(f"Grundlön (ska vara 7.25h * 150kr = 1087.5kr): {breakdown11['pay']['base_pay']}kr")
    
    # Test 12: Verifiera att break datum fungerar korrekt för nattpass
    print("\n--- Test 12: Verifiera break datum för nattpass ---")
    night_shift_with_break = {
        'date': '2024-01-15',  # Måndag
        'day': 'Måndag',
        'start': '22:30',
        'end': '06:45',
        'hourly': 150,
        'type': 'Arbete',
        'breaks': [('01:00', '02:00')],  # 1 timme rast på natt
        'is_red': False
    }
    
    print("Testar nattpass 22:30-06:45 med rast 01:00-02:00")
    print("Förväntat: Rast ska vara på 2024-01-16 01:00-02:00 (nästa dag)")
    total12, ob12, sem12 = calculate_shift(night_shift_with_break)
    breakdown12 = get_detailed_breakdown(night_shift_with_break)
    print(f"Faktiskt: {breakdown12['hours']['total_hours']:.2f}h totalt - {breakdown12['hours']['break_hours']:.2f}h rast = {breakdown12['hours']['worked_hours']:.2f}h arbetade")
    print(f"Grundlön (ska vara 7.25h * 150kr = 1087.5kr): {breakdown12['pay']['base_pay']}kr")
    
    print("\n=== TEST COMPLETED ===")

# --------------------------------------
# APP
# --------------------------------------
class OBApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("💰 Löneapp Full")
        self.geometry("1100x750")  # Slightly larger window
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Grid configuration - more flexible layout
        for col in range(12):  # More columns for better layout
            self.grid_columnconfigure(col, weight=1 if col in [2,3,4,5] else 0)
        for row in range(6):
            self.grid_rowconfigure(row, weight=1 if row == 4 else 0)  # Main content area gets more space

        padx_val = 3
        pady_val = 5
        button_width = 100
        entry_width = 100

        self.shifts = []
        self.breaks = []
        self.break_date_mode = None  # 'same', 'next', or None
        self.load_default_breaks()
        self.load_session()

        # --- Row 0: Top menu bar ---
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, columnspan=12, padx=5, pady=5, sticky="ew")
        
        # Left side buttons (File operations)
        left_btn_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        left_btn_frame.pack(side="left", fill="x", expand=True)
        
        ctk.CTkButton(left_btn_frame, text="🗓 Kalender", width=100, command=self.open_calendar).pack(side="left", padx=2)
        ctk.CTkButton(left_btn_frame, text="💾 Spara", width=90, command=self.save_schema).pack(side="left", padx=2)
        ctk.CTkButton(left_btn_frame, text="📂 Öppna", width=90, command=self.load_schema).pack(side="left", padx=2)
        
        # Center entries
        center_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        center_frame.pack(side="left", fill="x", expand=True, padx=10)
        
        self.sem_entry = ctk.CTkEntry(center_frame, 
                                    placeholder_text=f"Semester% ({int(SEMESTER_PERCENT*100)}%)", 
                                    width=140)
        self.sem_entry.pack(side="left", padx=2)
        
        self.sick_entry = ctk.CTkEntry(center_frame, 
                                     placeholder_text=f"Sjuklön% ({int(SICK_PERCENT*100)}%)", 
                                     width=130)
        self.sick_entry.pack(side="left", padx=2)
        
        # Right side buttons
        right_btn_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        right_btn_frame.pack(side="right")
        
        ctk.CTkButton(right_btn_frame, 
                     text="Netto", 
                     width=80, 
                     command=lambda: self.open_url("https://www7.skatteverket.se/portal/inkomst-efter-skatt-se-tabell")
                     ).pack(side="right", padx=2)
        
        ctk.CTkButton(right_btn_frame, 
                     text="🧪 Testa", 
                     width=90, 
                     command=self.run_tests,
                     fg_color="#2b8a3e",
                     hover_color="#2b8a3e"
                     ).pack(side="right", padx=2)

        # --- Row 1: Shift input ---
        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.grid(row=1, column=0, columnspan=12, padx=5, pady=5, sticky="ew")
        
        # Date section
        date_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        date_frame.pack(side="left", padx=2)
        
        self.date_e = ctk.CTkEntry(date_frame, placeholder_text="ÅÅÅÅ-MM-DD", width=110)
        self.date_e.pack(side="left", padx=2)
        self.date_e.bind("<FocusOut>", self.sync_day_from_date)
        self.date_e.bind("<KeyRelease>", self.on_shift_date_change)
        
        self.day_dd = ctk.CTkOptionMenu(date_frame, 
                                      values=["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"], 
                                      width=100)
        self.day_dd.pack(side="left", padx=2)
        
        ctk.CTkButton(date_frame, 
                     text="Nästa dag", 
                     width=90, 
                     command=self.set_shift_next_day
                     ).pack(side="left", padx=2)
        
        # Time section
        time_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        time_frame.pack(side="left", padx=5)
        
        self.from_e = ctk.CTkEntry(time_frame, placeholder_text="Från HH:MM", width=90)
        self.from_e.pack(side="left", padx=2)
        
        ctk.CTkLabel(time_frame, text="-").pack(side="left", padx=2)
        
        self.to_e = ctk.CTkEntry(time_frame, placeholder_text="Till HH:MM", width=90)
        self.to_e.pack(side="left", padx=2)
        
        # Type, salary and employer section
        type_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        type_frame.pack(side="left", padx=5)
        
        # Shift type dropdown
        self.type_dd = ctk.CTkOptionMenu(type_frame, 
                                       values=["Arbete", "Semester", "Sjuk", "VAB"], 
                                       width=100)
        self.type_dd.set("Arbete")
        self.type_dd.pack(side="left", padx=2)
        
        # Hourly rate entry
        self.hour_e = ctk.CTkEntry(type_frame, placeholder_text="Timlön", width=90)
        self.hour_e.pack(side="left", padx=2)
        
        # Employer dropdown
        self.employer_dd = ctk.CTkOptionMenu(type_frame,
                                           values=["NAKD", "Oatly"],
                                           width=100)
        self.employer_dd.set("NAKD")
        self.employer_dd.pack(side="left", padx=2)
        
        # Action buttons
        btn_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        btn_frame.pack(side="right", padx=2)
        
        self.red_cb = ctk.CTkCheckBox(btn_frame, text="Röd dag")
        self.red_cb.pack(side="left", padx=5)
        
        ctk.CTkButton(btn_frame, 
                     text="Lägg till pass", 
                     width=110, 
                     command=self.add_shift,
                     fg_color="#2b8a3e",
                     hover_color="#2b8a3e"
                     ).pack(side="left", padx=2)
        
        ctk.CTkButton(btn_frame, 
                     text="Rensa allt", 
                     width=100, 
                     command=self.clear_shifts,
                     fg_color="#c92a2a",
                     hover_color="#c92a2a"
                     ).pack(side="left", padx=2)

        # --- Row 2: Breaks section ---
        break_frame = ctk.CTkFrame(self, fg_color="transparent")
        break_frame.grid(row=2, column=0, columnspan=12, padx=5, pady=2, sticky="ew")
        
        # Break time inputs
        ctk.CTkLabel(break_frame, text="Rasttider:").pack(side="left", padx=2)
        
        self.bs = ctk.CTkEntry(break_frame, placeholder_text="HH:MM", width=70)
        self.bs.pack(side="left", padx=2)
        
        ctk.CTkLabel(break_frame, text="-").pack(side="left", padx=2)
        
        self.be = ctk.CTkEntry(break_frame, placeholder_text="HH:MM", width=70)
        self.be.pack(side="left", padx=2)
        
        # Bind enter key to add break
        self.be.bind('<Return>', lambda e: self.add_break())
        
        # Date selection
        ctk.CTkLabel(break_frame, text="Datum:").pack(side="left", padx=(10, 2))
        
        self.bd = ctk.CTkEntry(break_frame, placeholder_text="ÅÅÅÅ-MM-DD", width=100)
        self.bd.pack(side="left", padx=2)
        self.bd.bind("<KeyRelease>", self.on_break_date_manual_change)
        
        # Date buttons
        date_btn_frame = ctk.CTkFrame(break_frame, fg_color="transparent")
        date_btn_frame.pack(side="left", padx=5)
        
        ctk.CTkButton(date_btn_frame, 
                     text="Samma dag", 
                     width=90, 
                     command=self.set_break_same_day
                     ).pack(side="left", padx=1)
        
        ctk.CTkButton(date_btn_frame, 
                     text="Nästa dag", 
                     width=90, 
                     command=self.set_break_next_day
                     ).pack(side="left", padx=1)
        
        # Action buttons
        action_btn_frame = ctk.CTkFrame(break_frame, fg_color="transparent")
        action_btn_frame.pack(side="right", padx=2)
        
        ctk.CTkButton(action_btn_frame, 
                     text="Lägg till rast", 
                     width=100, 
                     command=self.add_break,
                     fg_color="#2b8a3e",
                     hover_color="#2b8a3e"
                     ).pack(side="left", padx=1)
        
        ctk.CTkButton(action_btn_frame, 
                     text="Rensa raster", 
                     width=90, 
                     command=self.clear_breaks,
                     fg_color="#c92a2a",
                     hover_color="#c92a2a"
                     ).pack(side="left", padx=1)

        # Break list in separate row - smaller height and more compact
        self.bl = ctk.CTkTextbox(self, 
                               height=28, 
                               font=ctk.CTkFont("Segoe UI", size=10),
                               fg_color=("#f0f0f0", "#2b2b2b"),
                               text_color=("#333333", "#f0f0f0"))
        self.bl.grid(row=3, column=0, columnspan=12, padx=5, pady=1, sticky="nsew")

        # --- Row 4: Shift list with scrollbar ---
        list_frame = ctk.CTkFrame(self)
        list_frame.grid(row=4, column=0, columnspan=12, padx=5, pady=5, sticky="nsew")
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        # Listbox with scrollbar - using system colors for better compatibility
        self.listbox = Listbox(list_frame, 
                             font=("Consolas", 10), 
                             selectmode=SINGLE,
                             borderwidth=1, 
                             relief="solid", 
                             highlightthickness=1,
                             bg='white',
                             fg='black',
                             selectbackground='#4f8bff',
                             selectforeground='white')
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        scrollbar = Scrollbar(list_frame, command=self.listbox.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.listbox.config(yscrollcommand=scrollbar.set)
        
        # Make the listbox fill available space
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        # Action buttons for the list
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=5, column=0, columnspan=12, padx=5, pady=(0, 5), sticky="w")
        
        ctk.CTkButton(btn_frame, 
                     text="✏️ Redigera valt pass", 
                     width=140, 
                     command=self.edit_shift,
                     fg_color="#2b8a3e",
                     hover_color="#2b8a3e"
                     ).pack(side="left", padx=2)
        
        ctk.CTkButton(btn_frame, 
                     text="📊 Visa detaljer", 
                     width=120, 
                     command=self.show_detailed_breakdown,
                     fg_color="#1971c2",
                     hover_color="#1971c2"
                     ).pack(side="left", padx=2)
                     
        ctk.CTkButton(btn_frame, 
                     text="💰 Företag", 
                     width=100, 
                     command=self.show_employer_breakdown,
                     fg_color="#6c5ce7",
                     hover_color="#5f27cd"
                     ).pack(side="left", padx=2)
        
        # Make the list area expand to fill space
        self.grid_rowconfigure(4, weight=1)

        # --- Row 6: Summary and export ---
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.grid(row=6, column=0, columnspan=12, padx=5, pady=5, sticky="ew")
        
        # Left side - Export button
        ctk.CTkButton(bottom_frame, 
                     text="💾 Exportera till CSV", 
                     width=140, 
                     command=self.export,
                     fg_color="#5f3dc4",
                     hover_color="#5f3dc4"
                     ).pack(side="left", padx=2)
        
        # Center - Total label
        self.tot_lbl = ctk.CTkLabel(bottom_frame, 
                                  text="💰 Total: 0 kr", 
                                  font=ctk.CTkFont(weight="bold", size=14))
        self.tot_lbl.pack(side="left", padx=20, expand=True)
        
        # Right side - Copy button
        ctk.CTkButton(bottom_frame, 
                     text="📋 Kopiera sammanfattning", 
                     width=180, 
                     command=self.copy_summary,
                     fg_color="#2b8a3e",
                     hover_color="#2b8a3e"
                     ).pack(side="right", padx=2)

    # --- METHODS ---
    def sync_day_from_date(self, event=None):
        date_str = self.date_e.get()
        wd = date_to_weekday(date_str)
        if wd:
            self.day_dd.set(wd)
        # Also update break date if mode is set
        self.on_shift_date_change()

    def on_shift_date_change(self, event=None):
        """Handle when shift date changes - update break date if mode is set"""
        try:
            if self.break_date_mode == 'same':
                # Keep break date same as shift date
                current_date = self.date_e.get()
                if current_date and len(current_date) == 10:  # Valid date format
                    self.bd.delete(0, 'end')
                    self.bd.insert(0, current_date)
            elif self.break_date_mode == 'next':
                # Keep break date as next day after shift date
                current_date = self.date_e.get()
                if current_date and len(current_date) == 10:  # Valid date format
                    next_date = (datetime.strptime(current_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                    self.bd.delete(0, 'end')
                    self.bd.insert(0, next_date)
        except:
            pass

    def on_break_date_manual_change(self, event=None):
        """Handle when user manually changes break date - clear mode"""
        self.break_date_mode = None

    def normalize_and_validate_times(self):
        f = normalize_time(self.from_e.get())
        t = normalize_time(self.to_e.get())
        if not f or not t:
            messagebox.showerror("Fel", "Felaktigt tidformat. Använd HH:MM eller HH.")
            return None, None
        return f, t

    def validate_hourly(self):
        try:
            # Get the input and clean it up
            hourly_str = self.hour_e.get().strip()
            
            # If empty, return None
            if not hourly_str:
                messagebox.showerror("Fel", "Ange en timlön.")
                return None
                
            # Replace comma with dot for decimal point and remove any spaces
            hourly_str = hourly_str.replace(',', '.').replace(' ', '')
            
            # Convert to float and validate
            h = float(hourly_str)
            if h <= 0:
                raise ValueError("Timlön måste vara större än 0.")
                
            # Update the field with standardized format (using period as decimal)
            self.hour_e.delete(0, 'end')
            self.hour_e.insert(0, f"{h:.2f}".replace('.', ','))
            
            return h
            
        except ValueError as e:
            error_msg = str(e) if str(e) != "could not convert string to float" else "Ogiltigt format för timlön."
            messagebox.showerror("Fel", f"{error_msg} Använd formatet 175.5 eller 175,5")
            return None
        except Exception as e:
            messagebox.showerror("Fel", f"Ett oväntat fel uppstod: {str(e)}")
            return None

    def open_calendar(self):
        top = Toplevel(self)
        cal = Calendar(top, date_pattern='yyyy-mm-dd')
        cal.pack(padx=10, pady=10)

        def select_date():
            date = cal.get_date()
            self.date_e.delete(0, 'end')
            self.date_e.insert(0, date)
            wd = date_to_weekday(date)
            if wd:
                self.day_dd.set(wd)
            top.destroy()

        ctk.CTkButton(top, text="Välj datum", command=select_date).pack(pady=5)
        ctk.CTkButton(top, text="Föregående dag", command=lambda: self.change_date(-1)).pack(pady=2)
        ctk.CTkButton(top, text="Nästa dag", command=lambda: self.change_date(1)).pack(pady=2)

    def change_date(self, delta_days):
        date_str = self.date_e.get()
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=delta_days)
            new_date = dt.strftime("%Y-%m-%d")
            self.date_e.delete(0, 'end')
            self.date_e.insert(0, new_date)
            wd = date_to_weekday(new_date)
            if wd:
                self.day_dd.set(wd)
        except:
            pass

    def load_default_breaks(self):
        if os.path.exists(BREAKS_FILE):
            with open(BREAKS_FILE) as f:
                data = json.load(f)
            for s,e in data:
                sd,ed = time_range(s,e)
                self.breaks.append((sd,ed))

    def save_default_breaks(self):
        with open(BREAKS_FILE, 'w') as f:
            json.dump([(b[0].strftime('%H:%M'), b[1].strftime('%H:%M')) for b in self.breaks], f)

    def save_schema(self):
        name = ctk.CTkInputDialog(text='Namn på schema:').get_input()
        if name:
            path = os.path.join(SCHEMA_DIR, f"{name}.json")
            with open(path, 'w') as f:
                json.dump(self.shifts, f, default=str)
            messagebox.showinfo("Sparat", f"Schema sparat som {name}.json")

    def load_schema(self):
        try:
            # Ensure the schema directory exists
            os.makedirs(SCHEMA_DIR, exist_ok=True)
            
            # List all JSON files in the directory
            files = [f for f in os.listdir(SCHEMA_DIR) if f.lower().endswith('.json')]
            
            if not files:
                messagebox.showwarning("Inga filer", "Inga scheman hittades att öppna.")
                return
                
            # Show file selection dialog
            name = ctk.CTkInputDialog(
                title="Välj schema",
                text=f"Tillgängliga scheman:\n{chr(10).join(f'- {f}' for f in sorted(files))}\n\nAnge filnamn att öppna:"
            ).get_input()
            
            if name:
                file_path = os.path.join(SCHEMA_DIR, name)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        self.shifts = json.load(f)
                    self.display_shifts()
                    messagebox.showinfo("Lyckades", f"Schema laddat från {name}")
                except json.JSONDecodeError:
                    messagebox.showerror("Fel", "Ogiltigt schemaformat. Kunde inte läsa filen.")
                except Exception as e:
                    messagebox.showerror("Fel", f"Kunde inte ladda schema: {str(e)}")
        except Exception as e:
            messagebox.showerror("Fel", f"Ett fel uppstod vid läsning av scheman: {str(e)}")

    def add_break(self):
        try:
            # Get break date, use shift date if not specified
            break_date = self.bd.get().strip()
            if not break_date:
                break_date = self.date_e.get()
            
            # Parse break times
            start_time = self.bs.get().strip()
            end_time = self.be.get().strip()
            
            if not start_time or not end_time:
                messagebox.showerror("Fel", "Både start- och sluttid för rast måste anges.")
                return
            
            # Create datetime objects with the specified date
            start_dt = datetime.strptime(f"{break_date} {start_time}", "%Y-%m-%d %H:%M")
            end_dt = datetime.strptime(f"{break_date} {end_time}", "%Y-%m-%d %H:%M")
            
            # Handle breaks that cross midnight
            if end_dt <= start_dt:
                end_dt += timedelta(days=1)
            
            self.breaks.append((start_dt, end_dt))
            self.update_bl()
            self.bs.delete(0, 'end')
            self.be.delete(0, 'end')
            self.bd.delete(0, 'end')
        except Exception as e:
            messagebox.showerror("Fel", f"Felaktigt format för rast. Kontrollera datum (YYYY-MM-DD) och tid (HH:MM).\n\nDetalj: {str(e)}")

    def clear_breaks(self):
        self.breaks.clear()
        self.bl.delete('1.0', 'end')

    def set_shift_next_day(self):
        """Set shift date to next day"""
        try:
            current_date = self.date_e.get()
            if current_date:
                next_date = (datetime.strptime(current_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                self.date_e.delete(0, 'end')
                self.date_e.insert(0, next_date)
                # Update day dropdown
                wd = date_to_weekday(next_date)
                if wd:
                    self.day_dd.set(wd)
                
                # Update break date if mode is set
                if self.break_date_mode == 'same':
                    # Keep break date same as new shift date
                    self.bd.delete(0, 'end')
                    self.bd.insert(0, next_date)
                elif self.break_date_mode == 'next':
                    # Keep break date as next day after new shift date
                    break_next_date = (datetime.strptime(next_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                    self.bd.delete(0, 'end')
                    self.bd.insert(0, break_next_date)
        except:
            pass

    def set_break_same_day(self):
        """Set break date to same day as shift"""
        try:
            current_date = self.date_e.get()
            if current_date:
                self.bd.delete(0, 'end')
                self.bd.insert(0, current_date)
                self.break_date_mode = 'same'
        except:
            pass

    def set_break_next_day(self):
        """Set break date to next day (useful for night shifts)"""
        try:
            current_date = self.date_e.get()
            if current_date:
                next_date = (datetime.strptime(current_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
                self.bd.delete(0, 'end')
                self.bd.insert(0, next_date)
                self.break_date_mode = 'next'
        except:
            pass

    def update_bl(self):
        self.bl.delete('1.0', 'end')
        if not self.breaks:
            self.bl.insert('end', 'Inga raster tillagda')
            return
            
        breaks_text = []
        for i, b in enumerate(self.breaks, 1):
            start_date = b[0].strftime('%Y-%m-%d')
            start_time = b[0].strftime('%H:%M')
            end_date = b[1].strftime('%Y-%m-%d')
            end_time = b[1].strftime('%H:%M')
            
            if start_date == end_date:
                breaks_text.append(f"{i}. {start_time}–{end_time}")
            else:
                breaks_text.append(f"{i}. {start_date} {start_time}–{end_date} {end_time}")
        
        # Display breaks in a more compact format
        self.bl.insert('end', ' | '.join(breaks_text))

    def add_shift(self):
        f, t = self.normalize_and_validate_times()
        if f is None or t is None:
            return
        h = self.validate_hourly()
        if h is None:
            return
        date = self.date_e.get()
        day = self.day_dd.get()
        employer = self.employer_dd.get()
        
        if not date or not day:
            messagebox.showerror("Fel", "Datum och dag måste anges korrekt.")
            return
            
        # Calculate base salary and OB for this shift
        shift_type = self.type_dd.get()
        shift_data = {
            'date': date,
            'day': day,
            'start': f,
            'end': t,
            'hourly': h,
            'type': shift_type,
            'breaks': [b[:2] for b in self.breaks],  # Convert datetime objects to tuples
            'is_red': self.red_cb.get(),
            'employer': employer
        }
        
        # For special shifts (Semester, Sjuk, VAB), calculate directly
        if shift_type in ['Semester', 'Sjuk', 'VAB']:
            # Calculate base hours
            start_time = datetime.strptime(f, '%H:%M')
            end_time = datetime.strptime(t, '%H:%M')
            if end_time <= start_time:
                end_time += timedelta(days=1)
            total_hours = (end_time - start_time).total_seconds() / 3600
            
            # Subtract break times
            for b in self.breaks:
                break_start = datetime.strptime(b[0].strftime('%H:%M'), '%H:%M')
                break_end = datetime.strptime(b[1].strftime('%H:%M'), '%H:%M')
                if break_end <= break_start:
                    break_end += timedelta(days=1)
                break_hours = (break_end - break_start).total_seconds() / 3600
                total_hours -= break_hours
            
            # Calculate pay based on shift type
            if shift_type == 'Semester':
                # Full pay, no deductions or additions
                total = round(total_hours * h, 2)
                ob = 0
                sem = 0
            else:  # Sjuk or VAB
                # 80% of base pay, no OB or SEM
                total = round(total_hours * h * 0.8, 2)
                ob = 0
                sem = 0
                
            shift_data.update({
                'total': total,
                'ob': ob,
                'sem': sem,
                'total_with_sem': total  # No SEM for special shifts
            })
        else:
            # Normal shift - use calculate_shift
            total, ob, sem, breakdown = calculate_shift(shift_data)
            shift_data.update({
                'total': total,
                'ob': ob,
                'sem': sem,
                'total_with_sem': total + sem,
                'breakdown': breakdown
            })
        
        self.shifts.append(shift_data)
        self.save_default_breaks()
        self.display_shifts()
        self.update_bl()

    def display_shifts(self):
        self.listbox.delete(0, END)
        total, obsum, sicksum, semsum = 0, 0, 0, 0
        
        # First pass: Calculate total salary and OB
        for s in self.shifts:
            if s['type'] in ['Semester', 'Sjuk', 'VAB']:
                # For special shifts, show just the total (SEM is not applicable)
                line = (f"{s['date']} {s['day']} {s['type']} {s['start']}-{s['end']} → "
                       f"Lön: {s['total']:.2f} kr")
                if s['type'] == 'Sjuk':
                    sicksum += s['total'] * 0.25  # 25% of sick pay is not paid by employer
            else:
                # For regular shifts, show both with and without SEM
                line = (f"{s['date']} {s['day']} {s['type']} {s['start']}-{s['end']} → "
                       f"Lön: {s['total']:.2f} kr  "
                       f"OB: {s['ob']:.2f} kr  "
                       f"Med SEM: {s['total'] + s['sem']:.2f} kr")
                semsum += s['sem']
                
            self.listbox.insert(END, line)
            total += s['total']
            obsum += s['ob']
        
        # Calculate total with SEM
        total_with_sem = total + semsum
        
        # Update the display with the summary
        summary = (f"💰 Total: {total:.2f} kr   "
                  f"📊 OB: {obsum:.2f} kr   "
                  f"SEM: {semsum:.2f} kr   "
                  f"Total med SEM: {total_with_sem:.2f} kr   "
                  f"Sjuk: {sicksum:.2f} kr")
        self.tot_lbl.configure(text=summary)
        self.current_summary = summary

    def update_bl(self):
        self.bl.delete('1.0', 'end')
        if not self.breaks:
            self.bl.insert('end', 'Inga raster tillagda')
            return
            
        breaks_text = []
        for i, b in enumerate(self.breaks, 1):
            start_date = b[0].strftime('%Y-%m-%d')
            start_time = b[0].strftime('%H:%M')
            end_date = b[1].strftime('%Y-%m-%d')
            end_time = b[1].strftime('%H:%M')
            
            if start_date == end_date:
                breaks_text.append(f"{i}. {start_time}–{end_time}")
            else:
                breaks_text.append(f"{i}. {start_date} {start_time}–{end_date} {end_time}")
        
        # Display breaks in a more compact format
        self.bl.insert('end', ' | '.join(breaks_text))

    def clear_shifts(self):
        """Rensar alla inlagda pass"""
        if self.shifts and messagebox.askyesno("Bekräfta", "Vill du verkligen ta bort alla pass?"):
            self.shifts = []
            self.display_shifts()
            messagebox.showinfo("Rensat", "Alla pass har tagits bort.")

    def copy_summary(self):
        if hasattr(self, 'current_summary'):
            pyperclip.copy(self.current_summary)
            messagebox.showinfo("Kopierat", "Sammanfattningen har kopierats till urklipp.")
        else:
            messagebox.showwarning("Ingen data", "Ingen sammanfattning att kopiera.")

    def load_session(self):
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE) as f:
                    self.shifts = json.load(f)
                self.display_shifts()
            except:
                pass

    def save_session(self):
        with open(SESSION_FILE, 'w') as f:
            json.dump(self.shifts, f, default=str)

    def open_url(self, url):
        import webbrowser
        webbrowser.open(url)

    def on_close(self):
        self.save_session()
        self.destroy()

    # ---------- EDIT SHIFT FEATURE ----------
    def edit_shift(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Ingen selection", "Välj ett pass att redigera.")
            return
        idx = sel[0]
        shift = self.shifts[idx]

        edit_win = Toplevel(self)
        edit_win.title("Redigera pass")
        edit_win.geometry("400x600")
        padx = 10
        pady = 5

        ctk.CTkLabel(edit_win, text="Datum (ÅÅÅÅ-MM-DD):").pack(anchor="w", padx=padx, pady=pady)
        date_entry = ctk.CTkEntry(edit_win)
        date_entry.pack(fill="x", padx=padx)
        date_entry.insert(0, shift["date"])

        ctk.CTkLabel(edit_win, text="Dag:").pack(anchor="w", padx=padx, pady=pady)
        day_menu = ctk.CTkOptionMenu(edit_win, values=["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"])
        day_menu.pack(fill="x", padx=padx)
        day_menu.set(shift["day"])

        ctk.CTkLabel(edit_win, text="Typ:").pack(anchor="w", padx=padx, pady=pady)
        type_menu = ctk.CTkOptionMenu(edit_win, values=["Arbete", "Semester", "Sjuk", "VAB"])
        type_menu.pack(fill="x", padx=padx)
        type_menu.set(shift["type"])

        ctk.CTkLabel(edit_win, text="Starttid (HH:MM):").pack(anchor="w", padx=padx, pady=pady)
        start_entry = ctk.CTkEntry(edit_win)
        start_entry.pack(fill="x", padx=padx)
        start_entry.insert(0, shift["start"])

        ctk.CTkLabel(edit_win, text="Sluttid (HH:MM):").pack(anchor="w", padx=padx, pady=pady)
        end_entry = ctk.CTkEntry(edit_win)
        end_entry.pack(fill="x", padx=padx)
        end_entry.insert(0, shift["end"])

        ctk.CTkLabel(edit_win, text="Timlön:").pack(anchor="w", padx=padx, pady=pady)
        hourly_entry = ctk.CTkEntry(edit_win)
        hourly_entry.pack(fill="x", padx=padx)
        hourly_entry.insert(0, str(shift["hourly"]))

        ctk.CTkLabel(edit_win, text="Arbetsgivare:").pack(anchor="w", padx=padx, pady=pady)
        employer_menu = ctk.CTkOptionMenu(edit_win, values=["NAKD", "Oatly"])
        employer_menu.pack(fill="x", padx=padx)
        employer_menu.set(shift.get("employer", "NAKD"))

        red_var = ctk.BooleanVar(value=shift["is_red"])
        red_cb = ctk.CTkCheckBox(edit_win, text="Röd dag", variable=red_var)
        red_cb.pack(anchor="w", padx=padx, pady=pady)

        ctk.CTkLabel(edit_win, text="Raster (start-slut, en per rad, HH:MM-HH:MM):").pack(anchor="w", padx=padx, pady=pady)
        breaks_text = ctk.CTkTextbox(edit_win, height=80)
        breaks_text.pack(fill="both", padx=padx)
        
        # Handle both string and datetime break formats
        breaks_list = []
        for b in shift["breaks"]:
            if isinstance(b, (list, tuple)) and len(b) == 2:
                # Already in datetime format
                start, end = b
                if hasattr(start, 'strftime') and hasattr(end, 'strftime'):
                    breaks_list.append(f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}")
            elif isinstance(b, str) and '-' in b:
                # String format like "09:00-09:30"
                breaks_list.append(b)
        
        breaks_text.insert("1.0", "\n".join(breaks_list))

        def save_changes():
            new_date = date_entry.get()
            new_day = day_menu.get()
            new_type = type_menu.get()
            new_start = normalize_time(start_entry.get())
            new_end = normalize_time(end_entry.get())
            try:
                new_hourly = float(hourly_entry.get())
                if new_hourly < 0:
                    raise ValueError
            except:
                messagebox.showerror("Fel", "Timlön måste vara ett positivt tal.")
                return
            new_is_red = red_var.get()
            new_employer = employer_menu.get()

            wd = date_to_weekday(new_date)
            if wd != new_day:
                if not messagebox.askyesno("Varning", f"Datumens veckodag är {wd}, men valt är {new_day}. Vill du fortsätta?"):
                    return

            if not new_start or not new_end:
                messagebox.showerror("Fel", "Felaktigt tidformat för start eller slut.")
                return

            new_breaks = []
            for line in breaks_text.get("1.0", "end").strip().split("\n"):
                if line.strip():
                    try:
                        s, e = line.split("-")
                        sd, ed = time_range(s.strip(), e.strip())
                        new_breaks.append((sd, ed))
                    except Exception as e:
                        messagebox.showerror("Fel", f"Felaktigt format på raster: {line}\n\nGiltiga format: HH:MM-HH:MM, HHMM-HHMM, H-H (t.ex. 9-930, 09:00-09:30)")
                        return

            new_shift = {
                "date": new_date,
                "day": new_day,
                "start": new_start,
                "end": new_end,
                "hourly": new_hourly,
                "type": new_type,
                "breaks": new_breaks,
                "is_red": new_is_red,
                "employer": new_employer
            }
            # Calculate the shift with the new format that includes breakdown
            total, ob, sem, breakdown = calculate_shift(new_shift)
            new_shift.update({
                "total": total, 
                "ob": ob, 
                "sem": sem,
                "breakdown": breakdown,
                "total_with_sem": total + sem if new_type not in ["Semester", "Sjuk", "VAB"] else total
            })

            self.shifts[idx] = new_shift
            self.display_shifts()
            self.update_bl()
            edit_win.destroy()

        # Create a frame to hold the buttons side by side
        button_frame = ctk.CTkFrame(edit_win)
        button_frame.pack(fill='x', padx=10, pady=10)
        
        # Save changes button
        ctk.CTkButton(
            button_frame, 
            text="Spara ändringar", 
            command=save_changes,
            fg_color="#2b8a3e",  # Green color for save
            hover_color="#2b8a3e"
        ).pack(side='left', expand=True, padx=5, pady=5)
        
        # Delete shift button
        def delete_shift():
            if messagebox.askyesno("Bekräfta radering", "Är du säker på att du vill radera detta pass?"):
                del self.shifts[idx]
                self.display_shifts()
                self.update_bl()
                edit_win.destroy()
                messagebox.showinfo("Borttaget", "Passet har tagits bort.")
        
        ctk.CTkButton(
            button_frame, 
            text="Radera pass", 
            command=delete_shift,
            fg_color="#c92a2a",  # Red color for delete
            hover_color="#c92a2a"
        ).pack(side='right', expand=True, padx=5, pady=5)

    def show_detailed_breakdown(self):
        """Visa detaljerad uppdelning av valt pass"""
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("Ingen selection", "Välj ett pass att visa uppdelning för.")
            return
        
        idx = sel[0]
        shift = self.shifts[idx]
        
        # Ensure employer is included in the shift
        if "employer" not in shift:
            shift["employer"] = "NAKD"  # Default to NAKD if not specified
            
        breakdown = get_detailed_breakdown(shift)
        
        # Skapa nytt fönster för uppdelning
        breakdown_win = Toplevel(self)
        breakdown_win.title("Detaljerad lönuppdelning")
        breakdown_win.geometry("600x500")
        
        # Skapa scrollbar för lång text
        frame = ctk.CTkFrame(breakdown_win)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        text_widget = ctk.CTkTextbox(frame, font=("Consolas", 12))
        text_widget.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Formatera uppdelningen
        info = breakdown['shift_info']
        hours = breakdown['hours']
        pay = breakdown['pay']
        
        # Hämta raster från shift-objektet
        shift_breaks = shift.get('breaks', [])
        break_text = ""
        if shift_breaks:
            break_text = "\nRASTER:\n"
            for i, b in enumerate(shift_breaks, 1):
                if isinstance(b, (list, tuple)) and len(b) == 2:
                    # Datetime format
                    start, end = b
                    if hasattr(start, 'strftime') and hasattr(end, 'strftime'):
                        break_text += f"Rast {i}: {start.strftime('%H:%M')}-{end.strftime('%H:%M')}\n"
                elif isinstance(b, str) and '-' in b:
                    # String format
                    break_text += f"Rast {i}: {b}\n"
        else:
            break_text = "\nRASTER: Inga raster angivna\n"
        
        detailed_text = f"""
=== DETALJERAD LÖNUPPDELNING ===

PASSINFORMATION:
Datum: {info['date']}
Dag: {info['day']}
Tid: {info['start']} - {info['end']}
Typ: {info['type']}
Röd dag: {'Ja' if info['is_red_day'] else 'Nej'}

TIMAR:
Totalt pass: {hours['total_hours']:.2f} timmar
Raster: {hours['break_hours']:.2f} timmar
Arbetade timmar: {hours['worked_hours']:.2f} timmar
{break_text}
LÖN:
Timlön: {pay['hourly_rate']} kr/timme
Grundlön: {pay['base_pay']} kr
OB-tillägg: {pay['ob_pay']} kr
Övertid: {pay['overtime_pay']} kr
Semesterlön: {pay['semester_pay']} kr

TOTALT: {pay['total_pay']} kr

=== OB-REGELN ===
"""
        
        # Lägg till OB-regler som gäller för detta pass
        shift_date = info['date']
        day = info['day']
        start_time = datetime.strptime(f"{shift_date} {info['start']}", "%Y-%m-%d %H:%M")
        end_time = datetime.strptime(f"{shift_date} {info['end']}", "%Y-%m-%d %H:%M")
        
        # Hantera pass över midnatt
        if end_time <= start_time:
            end_time += timedelta(days=1)
        
        # Visa vilka OB-regler som gäller
        current_time = start_time
        while current_time < end_time:
            current_hour = current_time.hour
            current_day = day
            
            # Om vi har gått över midnatt, uppdatera dagen
            if current_time.day != start_time.day:
                days = ["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"]
                current_day = days[(days.index(day) + 1) % 7]
            
            # Hitta OB-regel för denna timme
            ob_rule = None
            for rule in OB_RULES:
                if current_day in rule["days"] and rule["start"] <= current_hour < rule["end"]:
                    ob_rule = rule
                    break
            
            if ob_rule:
                detailed_text += f"{current_time.strftime('%H:%M')} ({current_day}): {ob_rule['name']} - {ob_rule['percent']*100:.0f}% OB\n"
            else:
                detailed_text += f"{current_time.strftime('%H:%M')} ({current_day}): Ingen OB\n"
            
            current_time += timedelta(hours=1)
        
        text_widget.insert("1.0", detailed_text)
        text_widget.configure(state="disabled")
        
        # Kopiera-knapp
        def copy_breakdown():
            pyperclip.copy(detailed_text)
            messagebox.showinfo("Kopierat", "Uppdelningen har kopierats till urklipp.")
        
        ctk.CTkButton(breakdown_win, text="📋 Kopiera uppdelning", command=copy_breakdown).pack(pady=10)

    def export(self):
        """Exporterar alla pass till en CSV-fil med detaljerad löninformation"""
        if not self.shifts:
            messagebox.showwarning("Inga data", "Det finns inga pass att exportera.")
            return
            
        try:
            # Be användaren välja filplats
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV-filer", "*.csv"), ("Alla filer", "*.*")],
                title="Spara som CSV"
            )
            
            if not file_path:
                return  # Användaren avbröt
                
            # Beräkna totaler för att få korrekt semesterersättning
            total_salary = sum(s['total'] for s in self.shifts)
            total_ob = sum(s['ob'] for s in self.shifts)
            total_sem = total_salary * SEMESTER_PERCENT
            
            # Skapa CSV-fil
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'Datum', 'Dag', 'Typ', 'Start', 'Slut', 'Timlön', 'Timmar',
                    'Grundlön', 'OB-tillägg', 'Semesterersättning', 'Total lön', 'Röd dag'
                ]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, delimiter=';')
                
                # Skriv rubrikrad
                writer.writeheader()
                
                # Skriv varje pass
                for shift in self.shifts:
                    # Beräkna timmar
                    start_time = datetime.strptime(shift['start'], '%H:%M')
                    end_time = datetime.strptime(shift['end'], '%H:%M')
                    if end_time <= start_time:
                        end_time += timedelta(days=1)
                    total_hours = (end_time - start_time).total_seconds() / 3600
                    
                    # Beräkna semesterersättning för detta pass (proportionerlig andel av totalen)
                    shift_ratio = shift['total'] / total_salary if total_salary > 0 else 0
                    shift_sem = total_sem * shift_ratio
                    
                    writer.writerow({
                        'Datum': shift['date'],
                        'Dag': shift['day'],
                        'Typ': shift['type'],
                        'Start': shift['start'],
                        'Slut': shift['end'],
                        'Timlön': f"{shift['hourly']:.2f}".replace('.', ','),
                        'Timmar': f"{total_hours:.2f}".replace('.', ','),
                        'Grundlön': f"{shift['total']:.2f}".replace('.', ','),
                        'OB-tillägg': f"{shift['ob']:.2f}".replace('.', ','),
                        'Semesterersättning': f"{shift_sem:.2f}".replace('.', ','),
                        'Total lön': f"{shift['total'] + shift_sem:.2f}".replace('.', ','),
                        'Röd dag': 'Ja' if shift.get('is_red', False) else 'Nej'
                    })
                
                # Lägg till en sammanfattande rad
                writer.writerow({
                    'Datum': 'SUMMA',
                    'Dag': '',
                    'Typ': '',
                    'Start': '',
                    'Slut': '',
                    'Timlön': '',
                    'Timmar': '',
                    'Grundlön': f"{total_salary:.2f}".replace('.', ','),
                    'OB-tillägg': f"{total_ob:.2f}".replace('.', ','),
                    'Semesterersättning': f"{total_sem:.2f}".replace('.', ','),
                    'Total lön': f"{total_salary + total_sem:.2f}".replace('.', ','),
                    'Röd dag': ''
                })
            
            messagebox.showinfo("Klart", f"Data exporterades till:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("Fel", f"Kunde inte exportera fil: {str(e)}")

    def run_tests(self):
        """Kör testberäkningar för att verifiera att systemet fungerar korrekt"""
        try:
            test_shift_calculations()
            messagebox.showinfo("Tester slutförda", "Testberäkningarna har körts. Kontrollera konsolen för resultat.")
        except Exception as e:
            messagebox.showerror("Testfel", f"Ett fel uppstod vid testning: {str(e)}")
    
    def show_employer_breakdown(self):
        """Visa en sammanställning av intjänad lön per arbetsgivare"""
        # Initialize earnings dictionary for each employer
        employer_earnings = {
            'NAKD': {'base': 0, 'ob': 0, 'sem': 0, 'total': 0, 'hours': 0},
            'Oatly': {'base': 0, 'ob': 0, 'sem': 0, 'total': 0, 'hours': 0},
            'Övriga': {'base': 0, 'ob': 0, 'sem': 0, 'total': 0, 'hours': 0}
        }
        
        # Calculate earnings by employer
        for shift in self.shifts:
            employer = shift.get('employer', 'NAKD').capitalize()
            if employer not in employer_earnings:
                employer = 'Övriga'
                
            # Calculate shift duration in hours
            start_time = datetime.strptime(shift['start'], '%H:%M')
            end_time = datetime.strptime(shift['end'], '%H:%M')
            if end_time < start_time:  # Handle overnight shifts
                end_time = datetime.strptime('23:59', '%H:%M')  # Approximate for calculation
            shift_hours = (end_time - start_time).seconds / 3600
            
            # Add to employer's totals
            employer_earnings[employer]['base'] += shift.get('total', 0) - shift.get('ob', 0)
            employer_earnings[employer]['ob'] += shift.get('ob', 0)
            employer_earnings[employer]['sem'] += shift.get('sem', 0)
            employer_earnings[employer]['total'] += shift.get('total', 0) + shift.get('sem', 0)
            employer_earnings[employer]['hours'] += shift_hours
        
        # Create a new window
        window = ctk.CTkToplevel(self)
        window.title("Lönesammanställning per arbetsgivare")
        window.geometry("500x500")
        window.grab_set()  # Make window modal
        
        # Add a frame for better organization
        frame = ctk.CTkFrame(window)
        frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Add a title
        title = ctk.CTkLabel(frame, text="Lönesammanställning per arbetsgivare", 
                            font=ctk.CTkFont(weight="bold", size=16))
        title.pack(pady=(0, 20))
        
        # Create a text widget to display the breakdown
        text = ctk.CTkTextbox(frame, wrap="word", height=350)
        text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Add the breakdown to the text widget
        for employer, earnings in employer_earnings.items():
            if earnings['total'] > 0:  # Only show employers with earnings
                text.insert("end", f"\n{employer.upper():<10}\n")
                text.insert("end", f"{'Timmar:':<15} {earnings['hours']:>10.2f} h\n")
                text.insert("end", f"{'Grundlön:':<15} {earnings['base']:>10.2f} kr\n")
                text.insert("end", f"{'OB-tillägg:':<15} {earnings['ob']:>10.2f} kr\n")
                text.insert("end", f"{'SEM:':<15} {earnings['sem']:>10.2f} kr\n")
                text.insert("end", "-" * 30 + "\n")
                text.insert("end", f"{'Totalt:':<15} {earnings['total']:>10.2f} kr\n\n")
        
        # Add a close button
        close_btn = ctk.CTkButton(window, text="Stäng", command=window.destroy)
        close_btn.pack(pady=(0, 15))
        
        # Disable text editing
        text.configure(state="disabled")

if __name__ == '__main__':
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    app = OBApp()
    app.mainloop()
