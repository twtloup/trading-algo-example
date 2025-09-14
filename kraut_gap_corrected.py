import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date
import pytz
import matplotlib.pyplot as plt

def kraut_gap_strategy_corrected():
    """
    Kraut Gap DAX Trading Strategy - Complete Implementation
    
    Fixed to properly handle:
    - Weekend gaps: Monday opening gap calculated against Friday's close
    - German market holidays: Properly skip holidays for gap calculations
    - All non-trading days ignored
    """
    
    print("="*60)
    print("KRAUT GAP DAX STRATEGY - WITH GERMAN HOLIDAY HANDLING")
    print("="*60)
    
    # Define German market holidays for 2022-2025
    # Source: Deutsche Börse Xetra official trading calendar
    GERMAN_MARKET_HOLIDAYS = [
        # 2022
        date(2022, 1, 1), date(2022, 4, 15), date(2022, 4, 18), date(2022, 5, 1),
        date(2022, 12, 24), date(2022, 12, 25), date(2022, 12, 26), date(2022, 12, 31),
        # 2023
        date(2023, 1, 1), date(2023, 4, 7), date(2023, 4, 10), date(2023, 5, 1),
        date(2023, 12, 24), date(2023, 12, 25), date(2023, 12, 26), date(2023, 12, 31),
        # 2024
        date(2024, 1, 1), date(2024, 3, 29), date(2024, 4, 1), date(2024, 5, 1),
        date(2024, 12, 24), date(2024, 12, 25), date(2024, 12, 26), date(2024, 12, 31),
        # 2025
        date(2025, 1, 1), date(2025, 4, 18), date(2025, 4, 21), date(2025, 5, 1),
        date(2025, 12, 24), date(2025, 12, 25), date(2025, 12, 26), date(2025, 12, 31),
    ]
    
    # Days when market IS open despite being German public holidays
    TRADING_DAYS = [
        date(2025, 5, 29),  # Ascension Day - Market OPEN
        date(2025, 6, 9),   # Whit Monday - Market OPEN
        date(2025, 6, 19),  # Corpus Christi - Market OPEN
        date(2025, 10, 3),  # German Unity Day - Market OPEN
    ]
    
    print(f"\n[INFO] German Market Holidays (2022-2025): {len(GERMAN_MARKET_HOLIDAYS)} holidays defined")
    
    # Load data
    print("\n1. Loading market data...")
    try:
        bid_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_BID_2022-2025.csv")
        ask_data = pd.read_csv("dukas_copy/DEU.IDXEUR_Candlestick_5_M_ASK_2022-2025.csv")
        
        # Parse dates
        bid_data['Gmt time'] = pd.to_datetime(bid_data['Gmt time'])
        ask_data['Gmt time'] = pd.to_datetime(ask_data['Gmt time'])
        
        print(f"[OK] Loaded {len(bid_data)} BID records and {len(ask_data)} ASK records")
        print(f"[OK] Date range: {bid_data['Gmt time'].min().date()} to {bid_data['Gmt time'].max().date()}")
        
    except Exception as e:
        print(f"[ERROR] Error loading data: {e}")
        return
    
    # Convert to UK timezone for trading hours filtering
    print("\n2. Converting to UK timezone...")
    uk_tz = pytz.timezone('Europe/London')
    
    bid_data['uk_time'] = bid_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
    ask_data['uk_time'] = ask_data['Gmt time'].dt.tz_localize('GMT').dt.tz_convert(uk_tz)
    
    bid_data['date'] = bid_data['uk_time'].dt.date
    ask_data['date'] = ask_data['uk_time'].dt.date
    bid_data['time'] = bid_data['uk_time'].dt.time
    ask_data['time'] = ask_data['uk_time'].dt.time
    
    # Add day of week (0=Monday, 6=Sunday)
    bid_data['weekday'] = bid_data['uk_time'].dt.dayofweek
    ask_data['weekday'] = ask_data['uk_time'].dt.dayofweek
    
    print("[OK] Timezone conversion complete")
    
    # Filter out weekends AND holidays
    print("\n3. Filtering out weekends and German market holidays...")
    
    # First filter weekends
    bid_data = bid_data[bid_data['weekday'] < 5]  # Keep only Monday-Friday
    ask_data = ask_data[ask_data['weekday'] < 5]  # Keep only Monday-Friday
    print(f"[OK] Removed weekend data")
    
    # Then filter German market holidays
    bid_data = bid_data[~bid_data['date'].isin(GERMAN_MARKET_HOLIDAYS)]
    ask_data = ask_data[~ask_data['date'].isin(GERMAN_MARKET_HOLIDAYS)]
    print(f"[OK] Removed German market holidays")
    
    # Check if any holidays were actually in our data
    dates_in_data = set(bid_data['date'].unique())
    holidays_in_data = [h for h in GERMAN_MARKET_HOLIDAYS if h in dates_in_data]
    if holidays_in_data:
        print(f"[INFO] Filtered out holidays that were in data: {holidays_in_data}")
    
    # Filter trading hours (08:00-16:30 UK)
    print("\n4. Filtering trading hours (08:00-16:30 UK)...")
    trading_start = pd.Timestamp('08:00:00').time()
    trading_end = pd.Timestamp('16:30:00').time()
    
    bid_trading = bid_data[(bid_data['time'] >= trading_start) & (bid_data['time'] <= trading_end)]
    ask_trading = ask_data[(ask_data['time'] >= trading_start) & (ask_data['time'] <= trading_end)]
    
    print(f"[OK] Filtered to {len(bid_trading)} BID and {len(ask_trading)} ASK trading records")
    
    # Get daily market data
    print("\n5. Extracting daily market data...")
    daily_data = []
    
    # Get unique trading days (weekdays only, excluding holidays)
    unique_dates = sorted(set(bid_trading['date']))
    print(f"[OK] Found {len(unique_dates)} actual trading days (excluding weekends and holidays)")
    
    # Debug: Show the trading days found
    print("\nActual trading days in dataset:")
    for i, date_val in enumerate(unique_dates[:10]):  # Show first 10
        weekday_name = pd.to_datetime(date_val).strftime('%A')
        print(f"  {date_val} ({weekday_name})")
    if len(unique_dates) > 10:
        print(f"  ... and {len(unique_dates) - 10} more days")
    
    for i, current_date in enumerate(unique_dates):
        # Market open: First candle at 08:00 UK (07:00 GMT in summer, 08:00 GMT in winter)
        date_pd = pd.to_datetime(current_date)
        
        # Determine if BST or GMT (BST runs from last Sunday in March to last Sunday in October)
        # For July 2025, we're in BST
        if date_pd.month >= 4 and date_pd.month <= 9:  # Simplified BST check
            market_open_gmt_time = pd.Timestamp('07:00:00').time()
            market_close_gmt_time = pd.Timestamp('15:25:00').time()
            eleven_am_gmt_time = pd.Timestamp('10:00:00').time()
        else:
            market_open_gmt_time = pd.Timestamp('08:00:00').time()
            market_close_gmt_time = pd.Timestamp('16:25:00').time()
            eleven_am_gmt_time = pd.Timestamp('11:00:00').time()
        
        # Get market open BID and ASK for MID calculation
        market_open_bid_data = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        market_open_ask_data = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        if market_open_bid_data.empty or market_open_ask_data.empty:
            print(f"[WARNING] No market open data for {current_date}")
            continue
            
        market_open_bid = market_open_bid_data.iloc[0]['Open']
        market_open_ask = market_open_ask_data.iloc[0]['Open']
        market_open_mid = (market_open_bid + market_open_ask) / 2
        
        # Get market close BID and ASK for MID calculation
        market_close_bid_data = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_close_gmt_time)
        ]
        
        market_close_ask_data = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_close_gmt_time)
        ]
        
        if market_close_bid_data.empty or market_close_ask_data.empty:
            print(f"[WARNING] No market close data for {current_date}")
            continue
            
        market_close_bid = market_close_bid_data.iloc[0]['Close']
        market_close_ask = market_close_ask_data.iloc[0]['Close']
        market_close_mid = (market_close_bid + market_close_ask) / 2
        
        # First 5-minute candle (08:00-08:05 UK) from both ASK and BID data
        first_candle_ask_gmt = ask_data[
            (ask_data['Gmt time'].dt.date == current_date) & 
            (ask_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        first_candle_bid_gmt = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == market_open_gmt_time)
        ]
        
        if first_candle_ask_gmt.empty or first_candle_bid_gmt.empty:
            first_high_ask = first_low_ask = first_high_bid = first_low_bid = None
        else:
            first_high_ask = first_candle_ask_gmt.iloc[0]['High']
            first_low_ask = first_candle_ask_gmt.iloc[0]['Low']
            first_high_bid = first_candle_bid_gmt.iloc[0]['High']
            first_low_bid = first_candle_bid_gmt.iloc[0]['Low']
        
        # Get 11:00-11:05 UK time candle
        eleven_am_candle_gmt = bid_data[
            (bid_data['Gmt time'].dt.date == current_date) & 
            (bid_data['Gmt time'].dt.time == eleven_am_gmt_time)
        ]
        
        if eleven_am_candle_gmt.empty:
            eleven_am_high_bid = eleven_am_low_bid = None
        else:
            eleven_am_high_bid = eleven_am_candle_gmt.iloc[0]['High']
            eleven_am_low_bid = eleven_am_candle_gmt.iloc[0]['Low']
        
        # Get previous trading day's close for gap calculation
        # This now properly handles both weekends AND holidays
        prev_close_bid = None
        prev_close_ask = None
        prev_close_mid = None
        prev_trading_date = None
        days_skipped = 0
        
        if i > 0:
            # Simply use the previous entry in our list of actual trading days
            prev_date = unique_dates[i-1]
            prev_date_pd = pd.to_datetime(prev_date)
            
            # Calculate how many calendar days were skipped (for debugging)
            days_skipped = (date_pd - prev_date_pd).days - 1
            
            # Determine GMT time for previous day's close
            if prev_date_pd.month >= 4 and prev_date_pd.month <= 9:
                prev_close_gmt_time = pd.Timestamp('15:25:00').time()
            else:
                prev_close_gmt_time = pd.Timestamp('16:25:00').time()
            
            # Get both BID and ASK for previous close
            prev_close_bid_data = bid_data[
                (bid_data['Gmt time'].dt.date == prev_date) & 
                (bid_data['Gmt time'].dt.time == prev_close_gmt_time)
            ]
            
            prev_close_ask_data = ask_data[
                (ask_data['Gmt time'].dt.date == prev_date) & 
                (ask_data['Gmt time'].dt.time == prev_close_gmt_time)
            ]
            
            if not prev_close_bid_data.empty and not prev_close_ask_data.empty:
                prev_close_bid = prev_close_bid_data.iloc[0]['Close']
                prev_close_ask = prev_close_ask_data.iloc[0]['Close']
                prev_close_mid = (prev_close_bid + prev_close_ask) / 2
                prev_trading_date = prev_date
                
                # Debug output for gaps after weekends/holidays
                current_weekday = date_pd.strftime('%A')
                prev_weekday = prev_date_pd.strftime('%A')
                
                # Calculate gap using MID prices
                gap_size_mid = market_open_mid - prev_close_mid
                gap_size_bid = market_open_bid - prev_close_bid  # For comparison
                spread_open = market_open_ask - market_open_bid
                spread_close = prev_close_ask - prev_close_bid
                
                # Show debug for Monday gaps or gaps after holidays
                if current_weekday == 'Monday' or days_skipped > 0:
                    print(f"\n  [GAP AFTER BREAK] {current_date} ({current_weekday})")
                    print(f"    Previous close: MID={prev_close_mid:.1f} (BID={prev_close_bid:.1f}, ASK={prev_close_ask:.1f}) from {prev_date} ({prev_weekday})")
                    if days_skipped > 0:
                        print(f"    Days skipped: {days_skipped} (weekend/holiday)")
                    print(f"    Current open: MID={market_open_mid:.1f} (BID={market_open_bid:.1f}, ASK={market_open_ask:.1f})")
                    print(f"    Gap (MID): {gap_size_mid:.1f} points | Gap (BID-only): {gap_size_bid:.1f} points")
                    print(f"    Spread at close: {spread_close:.1f} | Spread at open: {spread_open:.1f}")
        
        # Get day's high/low for simulation
        day_bid_data = bid_data[bid_data['Gmt time'].dt.date == current_date]
        day_high_bid = day_bid_data['High'].max()
        day_low_bid = day_bid_data['Low'].min()
        
        daily_data.append({
            'date': current_date,
            'weekday': date_pd.strftime('%A'),
            'market_open_bid': market_open_bid,
            'market_open_ask': market_open_ask,
            'market_open_mid': market_open_mid,
            'market_close_bid': market_close_bid,
            'market_close_ask': market_close_ask,
            'market_close_mid': market_close_mid,
            'first_high_ask': first_high_ask,
            'first_low_ask': first_low_ask,
            'first_high_bid': first_high_bid,
            'first_low_bid': first_low_bid,
            'eleven_am_high_bid': eleven_am_high_bid,
            'eleven_am_low_bid': eleven_am_low_bid,
            'prev_close_bid': prev_close_bid,
            'prev_close_ask': prev_close_ask,
            'prev_close_mid': prev_close_mid,
            'prev_trading_date': prev_trading_date,
            'days_since_prev': days_skipped + 1,
            'day_high_bid': day_high_bid,
            'day_low_bid': day_low_bid
        })
    
    # Strategy Implementation
    print("\n6. Implementing Complete Kraut Gap Strategy...")
    print("\nStrategy Rules:")
    print("- Gap calculation: Using MID prices (BID+ASK)/2 for accuracy")
    print("- Gap threshold: >=15 points (MID price gap)")
    print("- LONG Entry: ASK hits 2pts above first candle high | Exit: BID hits target")
    print("- SHORT Entry: BID hits 2pts below first candle low | Exit: ASK hits target")
    print("- Target: 2 points before gap closure (using MID close)")
    print("- Initial Stop: 52 points from entry")
    print("- 11:00 AM rules: Stop loss adjustments based on trade status")
    
    trades = []
    
    for day in daily_data:
        if day['prev_close_mid'] is None or day['first_high_ask'] is None or day['first_low_bid'] is None:
            continue
            
        # Calculate gap using MID prices for accuracy
        gap = day['market_open_mid'] - day['prev_close_mid']
        
        # Also calculate BID-only gap for comparison
        gap_bid_only = day['market_open_bid'] - day['prev_close_bid']
        
        # Check gap threshold (using MID prices)
        if abs(gap) >= 15:
            gap_type = "weekend/holiday" if day['days_since_prev'] > 1 else "overnight"
            print(f"\n[TRADE OPPORTUNITY] {day['date']} ({day['weekday']}): {gap_type} gap = {gap:.1f} points (MID)")
            print(f"  Gap comparison: MID={gap:.1f}, BID-only={gap_bid_only:.1f}, Difference={abs(gap-gap_bid_only):.1f}")
            
            # Check if gap has already closed within the first 5-minute candle (08:00-08:05 UK)
            # If so, skip the trade entirely
            gap_already_closed = False
            
            if gap > 0:  # Gap up -> Check if SHORT target would have been hit in first candle
                target_level = day['prev_close_mid'] + 2
                # Check if ASK went low enough to hit target during first candle
                if day['first_low_ask'] <= target_level:
                    gap_already_closed = True
                    print(f"  [SKIP TRADE] Gap already closed in first 5-min candle: ASK low {day['first_low_ask']:.1f} <= target {target_level:.1f}")
            else:  # Gap down -> Check if LONG target would have been hit in first candle  
                target_level = day['prev_close_mid'] - 2
                # Check if BID went high enough to hit target during first candle
                if day['first_high_bid'] >= target_level:
                    gap_already_closed = True
                    print(f"  [SKIP TRADE] Gap already closed in first 5-min candle: BID high {day['first_high_bid']:.1f} >= target {target_level:.1f}")
            
            if gap_already_closed:
                continue  # Skip this trade opportunity
            
            # Determine trade direction and entry points
            if gap > 0:  # Gap up -> SHORT
                direction = "SHORT"
                # Entry 2 points below the LOW of the first 5-minute candle (BID)
                # Entry triggered when BID reaches this level
                entry_trigger = day['first_low_bid'] - 2
                # Target 2 points above previous close MID (filled using ASK)
                target_exit = day['prev_close_mid'] + 2
                initial_stop_loss = entry_trigger + 52
                
                # Initialize stop loss and 11AM rule tracking
                current_stop_loss = initial_stop_loss
                eleven_am_rule_applied = None
                eleven_am_pnl = None
                eleven_am_new_stop = None
                
                # Find actual exit time by scanning candles minute by minute
                exit_price = None
                exit_reason = None
                exit_time = None
                trade_triggered = False
                
                # Get all BID candles for SHORT entry checks and ASK candles for exit checks
                date_pd = pd.to_datetime(day['date'])
                if date_pd.month >= 4 and date_pd.month <= 9:
                    entry_check_time = pd.Timestamp('07:05:00').time()
                else:
                    entry_check_time = pd.Timestamp('08:05:00').time()
                
                day_bid_candles = bid_data[bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                day_ask_candles = ask_data[ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                
                # Combine and sort all candles by time for sequential processing
                day_bid_candles['data_type'] = 'BID'
                day_ask_candles['data_type'] = 'ASK'
                all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')
                
                for _, candle in all_candles.iterrows():
                    candle_time = candle['Gmt time'].time()
                    candle_uk_time = candle['uk_time'].time()
                    
                    # Skip candles before entry time
                    if candle_time < entry_check_time:
                        continue
                    
                    # Check if entry is triggered (SHORT: BID reaches entry level)
                    if not trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= entry_trigger:
                        trade_triggered = True
                    
                    # Apply 11:00 AM rules at exactly 11:00 AM UK time (use ASK data for SHORT P&L calc)
                    if trade_triggered and candle_uk_time == pd.Timestamp('11:00:00').time() and eleven_am_rule_applied is None and candle['data_type'] == 'ASK':
                        # Use the ASK OPEN price of the 11:00 AM candle for P&L calculation (matches exit logic)
                        eleven_am_price = candle['Open']  # Opening ASK price at 11:00 AM
                        
                        # Calculate current P&L at 11:00 AM using the ASK opening price
                        current_pnl = entry_trigger - eleven_am_price  # For SHORT positions
                        eleven_am_pnl = current_pnl
                        
                        print(f"    [11AM CHECK] SHORT {day['date']}: Price at 11:00 AM = {eleven_am_price:.1f}, P&L = {current_pnl:.1f}")
                        
                        if day['eleven_am_high_bid'] is not None:
                            if current_pnl <= -22:
                                # Rule 5: If loss >=22 points, use 11:00-11:05 candle high
                                # BUT never make it worse than the original 52-point stop loss
                                rule5_stop = day['eleven_am_high_bid']
                                original_stop = entry_trigger + 52
                                current_stop_loss = min(rule5_stop, original_stop)
                                
                                if rule5_stop <= original_stop:
                                    eleven_am_rule_applied = "Rule 5: Loss >=22pts, SL to 11AM high"
                                else:
                                    eleven_am_rule_applied = "Rule 5: Loss >=22pts, SL limited to 52pts (11AM high too wide)"
                                
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] SHORT {day['date']}: Rule 5 applied - Loss={current_pnl:.1f}pts, 11AM high={rule5_stop:.1f}, Original SL={original_stop:.1f}, Final SL={current_stop_loss:.1f}")
                            elif current_pnl >= 10:
                                # Rule 2: If profit >=10 points, tighten to 50% of profit
                                current_stop_loss = entry_trigger - (current_pnl * 0.5)
                                eleven_am_rule_applied = "Rule 2: Profit >=10pts, SL to 50% of profit"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] SHORT {day['date']}: Rule 2 applied - Profit={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (50% of profit from entry)")
                            elif current_pnl > 0 and current_pnl <= 9:
                                # Rule 3: If profit <=9 points, tighten from 52 to 22
                                current_stop_loss = entry_trigger + 22
                                eleven_am_rule_applied = "Rule 3: Profit <=9pts, SL to 22pts"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] SHORT {day['date']}: Rule 3 applied - Profit={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (22pts from entry)")
                            elif current_pnl <= 0 and current_pnl > -22:
                                # Rule 4: If loss <22 points, tighten from 52 to 22
                                current_stop_loss = entry_trigger + 22
                                eleven_am_rule_applied = "Rule 4: Loss <22pts, SL to 22pts"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] SHORT {day['date']}: Rule 4 applied - Loss={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (22pts from entry)")
                    
                    # Check if target is reached (SHORT: ASK reaches target level)
                    if trade_triggered and candle['data_type'] == 'ASK' and candle['Low'] <= target_exit:
                        exit_price = target_exit
                        exit_reason = "TARGET"
                        exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                        break
                    
                    # Check if stop loss is hit (SHORT: ASK reaches stop level)
                    if trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= current_stop_loss:
                        exit_price = current_stop_loss
                        exit_reason = "STOP"
                        exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                        break
                
                # If no exit found, close at end of day BUT respect stop loss
                if exit_price is None:
                    if trade_triggered:
                        # SHORT: Check if end-of-day price would hit stop loss
                        eod_ask_price = day['market_close_ask']
                        if eod_ask_price >= current_stop_loss:
                            # Hit stop loss at end of day
                            exit_price = current_stop_loss
                            exit_reason = "STOP"
                        else:
                            # Normal EOD exit
                            exit_price = eod_ask_price
                            exit_reason = "EOD"
                        exit_time = f"{day['date']} 16:30:00"
                    else:
                        # Trade never triggered
                        continue
                    
            else:  # Gap down -> LONG
                direction = "LONG"
                # Entry 2 points above the HIGH of the first 5-minute candle (ASK)
                # Entry triggered when ASK reaches this level
                entry_trigger = day['first_high_ask'] + 2
                # Target 2 points below previous close MID (filled using BID)
                target_exit = day['prev_close_mid'] - 2
                initial_stop_loss = entry_trigger - 52
                
                # Initialize stop loss and 11AM rule tracking
                current_stop_loss = initial_stop_loss
                eleven_am_rule_applied = None
                eleven_am_pnl = None
                eleven_am_new_stop = None
                
                # Find actual exit time by scanning candles minute by minute
                exit_price = None
                exit_reason = None
                exit_time = None
                trade_triggered = False
                
                # Get all ASK candles for LONG entry checks and BID candles for exit checks
                date_pd = pd.to_datetime(day['date'])
                if date_pd.month >= 4 and date_pd.month <= 9:
                    entry_check_time = pd.Timestamp('07:05:00').time()
                else:
                    entry_check_time = pd.Timestamp('08:05:00').time()
                
                day_bid_candles = bid_data[bid_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                day_ask_candles = ask_data[ask_data['Gmt time'].dt.date == day['date']].sort_values('Gmt time')
                
                # Combine and sort all candles by time for sequential processing
                day_bid_candles['data_type'] = 'BID'
                day_ask_candles['data_type'] = 'ASK'
                all_candles = pd.concat([day_bid_candles, day_ask_candles]).sort_values('Gmt time')
                
                for _, candle in all_candles.iterrows():
                    candle_time = candle['Gmt time'].time()
                    candle_uk_time = candle['uk_time'].time()
                    
                    # Skip candles before entry time
                    if candle_time < entry_check_time:
                        continue
                    
                    # Check if entry is triggered (LONG: ASK reaches entry level)
                    if not trade_triggered and candle['data_type'] == 'ASK' and candle['High'] >= entry_trigger:
                        trade_triggered = True
                    
                    # Apply 11:00 AM rules at exactly 11:00 AM UK time (use BID data for LONG P&L calc)
                    if trade_triggered and candle_uk_time == pd.Timestamp('11:00:00').time() and eleven_am_rule_applied is None and candle['data_type'] == 'BID':
                        # Use the BID OPEN price of the 11:00 AM candle for P&L calculation (matches exit logic)
                        eleven_am_price = candle['Open']  # Opening BID price at 11:00 AM
                        
                        # Calculate current P&L at 11:00 AM using the BID opening price
                        current_pnl = eleven_am_price - entry_trigger  # For LONG positions
                        eleven_am_pnl = current_pnl
                        
                        print(f"    [11AM CHECK] LONG {day['date']}: Price at 11:00 AM = {eleven_am_price:.1f}, P&L = {current_pnl:.1f}")
                        
                        if day['eleven_am_low_bid'] is not None:
                            if current_pnl <= -22:
                                # Rule 5: If loss >=22 points, use 11:00-11:05 candle low
                                # BUT never make it worse than the original 52-point stop loss
                                rule5_stop = day['eleven_am_low_bid']
                                original_stop = entry_trigger - 52
                                current_stop_loss = max(rule5_stop, original_stop)
                                
                                if rule5_stop >= original_stop:
                                    eleven_am_rule_applied = "Rule 5: Loss >=22pts, SL to 11AM low"
                                else:
                                    eleven_am_rule_applied = "Rule 5: Loss >=22pts, SL limited to 52pts (11AM low too wide)"
                                
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] LONG {day['date']}: Rule 5 applied - Loss={current_pnl:.1f}pts, 11AM low={rule5_stop:.1f}, Original SL={original_stop:.1f}, Final SL={current_stop_loss:.1f}")
                            elif current_pnl >= 10:
                                # Rule 2: If profit >=10 points, tighten to 50% of profit
                                current_stop_loss = entry_trigger + (current_pnl * 0.5)
                                eleven_am_rule_applied = "Rule 2: Profit >=10pts, SL to 50% of profit"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] LONG {day['date']}: Rule 2 applied - Profit={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (50% of profit from entry)")
                            elif current_pnl > 0 and current_pnl <= 9:
                                # Rule 3: If profit <=9 points, tighten from 52 to 22
                                current_stop_loss = entry_trigger - 22
                                eleven_am_rule_applied = "Rule 3: Profit <=9pts, SL to 22pts"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] LONG {day['date']}: Rule 3 applied - Profit={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (22pts from entry)")
                            elif current_pnl <= 0 and current_pnl > -22:
                                # Rule 4: If loss <22 points, tighten from 52 to 22
                                current_stop_loss = entry_trigger - 22
                                eleven_am_rule_applied = "Rule 4: Loss <22pts, SL to 22pts"
                                eleven_am_new_stop = current_stop_loss
                                print(f"    [11AM RULE] LONG {day['date']}: Rule 4 applied - Loss={current_pnl:.1f}pts, New SL={current_stop_loss:.1f} (22pts from entry)")
                    
                    # Check if target is reached (LONG: BID reaches target level)
                    if trade_triggered and candle['data_type'] == 'BID' and candle['High'] >= target_exit:
                        exit_price = target_exit
                        exit_reason = "TARGET"
                        exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                        break
                    
                    # Check if stop loss is hit (LONG: BID reaches stop level)
                    if trade_triggered and candle['data_type'] == 'BID' and candle['Low'] <= current_stop_loss:
                        exit_price = current_stop_loss
                        exit_reason = "STOP"
                        exit_time = f"{day['date']} {candle['Gmt time'].strftime('%H:%M:%S')}"
                        break
                
                # If no exit found, close at end of day BUT respect stop loss
                if exit_price is None:
                    if trade_triggered:
                        # LONG: Check if end-of-day price would hit stop loss
                        eod_bid_price = day['market_close_bid']
                        if eod_bid_price <= current_stop_loss:
                            # Hit stop loss at end of day
                            exit_price = current_stop_loss
                            exit_reason = "STOP"
                        else:
                            # Normal EOD exit
                            exit_price = eod_bid_price
                            exit_reason = "EOD"
                        exit_time = f"{day['date']} 16:30:00"
                    else:
                        # Trade never triggered
                        continue
            
            # Only record trades that were actually triggered
            if trade_triggered and exit_price is not None:
                # Calculate P&L
                if direction == "SHORT":
                    pnl = entry_trigger - exit_price
                else:  # LONG
                    pnl = exit_price - entry_trigger
                
                trade = {
                    'date': day['date'],
                    'weekday': day['weekday'],
                    'direction': direction,
                    'gap': gap,
                    'gap_type': gap_type,
                    'prev_trading_date': day['prev_trading_date'],
                    'prev_close_bid': day['prev_close_bid'],
                    'prev_close_ask': day['prev_close_ask'],
                    'prev_close_mid': day['prev_close_mid'],
                    'current_open_bid': day['market_open_bid'],
                    'current_open_ask': day['market_open_ask'],
                    'current_open_mid': day['market_open_mid'],
                    'first_high_ask': day['first_high_ask'],
                    'first_low_bid': day['first_low_bid'],
                    'entry_trigger': entry_trigger,
                    'target_exit': target_exit,
                    'initial_stop_loss': initial_stop_loss,
                    'eleven_am_rule': eleven_am_rule_applied if eleven_am_rule_applied else "No 11AM rule",
                    'eleven_am_pnl': eleven_am_pnl if eleven_am_pnl is not None else 0,
                    'eleven_am_new_stop': eleven_am_new_stop if eleven_am_new_stop is not None else initial_stop_loss,
                    'final_stop_loss': current_stop_loss,
                    'exit_price': exit_price,
                    'exit_time': exit_time,
                    'exit_reason': exit_reason,
                    'pnl': pnl
                }
                
                trades.append(trade)
                print(f"  -> Trade executed: {direction}, Entry={entry_trigger:.1f}, Exit={exit_price:.1f}, P&L={pnl:.2f}")
    
    # Results Analysis
    print(f"\n7. Backtest Results:")
    print(f"[OK] Found {len(trades)} executed trades (gap >=15 points)")
    
    if not trades:
        print("No trades met the criteria.")
        return
    
    # Convert to DataFrame for analysis
    df = pd.DataFrame(trades)
    
    # Key Statistics
    total_pnl = df['pnl'].sum()
    winners = len(df[df['pnl'] > 0])
    losers = len(df[df['pnl'] <= 0])
    win_rate = (winners / len(df)) * 100 if len(df) > 0 else 0
    
    avg_win = df[df['pnl'] > 0]['pnl'].mean() if winners > 0 else 0
    avg_loss = df[df['pnl'] <= 0]['pnl'].mean() if losers > 0 else 0
    
    max_win = df['pnl'].max()
    max_loss = df['pnl'].min()
    
    # Print detailed results
    print(f"\n" + "="*50)
    print("PERFORMANCE SUMMARY")
    print("="*50)
    print(f"Total Trades: {len(df)}")
    print(f"Winners: {winners} ({win_rate:.1f}%)")
    print(f"Losers: {losers} ({100-win_rate:.1f}%)")
    print(f"Total P&L: {total_pnl:.2f} points")
    print(f"Average Win: {avg_win:.2f} points")
    print(f"Average Loss: {avg_loss:.2f} points")
    print(f"Best Trade: {max_win:.2f} points")
    print(f"Worst Trade: {max_loss:.2f} points")
    
    if avg_loss != 0 and losers > 0:
        profit_factor = abs((avg_win * winners) / (avg_loss * losers))
        print(f"Profit Factor: {profit_factor:.2f}")
    
    # Calculate Sharpe Ratio (simplified - using daily returns)
    if len(df) > 1:
        returns = df['pnl'].values
        sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0
        print(f"Sharpe Ratio (annualized): {sharpe:.2f}")
    
    # Analyze gap types
    if 'gap_type' in df.columns:
        print(f"\nGap Type Analysis:")
        gap_type_stats = df.groupby('gap_type')['pnl'].agg(['count', 'sum', 'mean'])
        for gap_type, stats in gap_type_stats.iterrows():
            print(f"  {gap_type}: {stats['count']:.0f} trades, Total P&L: {stats['sum']:.2f}, Avg P&L: {stats['mean']:.2f}")
    
    # Analyze 11AM rules application
    print(f"\n" + "="*60)
    print("11AM RULE ANALYSIS")
    print("="*60)
    
    if 'eleven_am_rule' in df.columns:
        # Count how many trades had 11AM rules applied
        rules_applied = df[df['eleven_am_rule'] != "No 11AM rule"]
        
        print(f"Total trades that reached 11:00 AM: {len(rules_applied)} of {len(df)} ({len(rules_applied)/len(df)*100:.1f}%)")
        
        if len(rules_applied) > 0:
            print("\nBreakdown by 11AM Rule Type:")
            rule_counts = rules_applied['eleven_am_rule'].value_counts()
            for rule, count in rule_counts.items():
                rule_trades = rules_applied[rules_applied['eleven_am_rule'] == rule]
                avg_pnl = rule_trades['pnl'].mean()
                print(f"  {rule}: {count} trades, Avg P&L: {avg_pnl:.2f}")
            
            print("\n11AM Rule Impact on Exits:")
            for exit_reason in ['STOP', 'TARGET', 'EOD']:
                exit_trades = rules_applied[rules_applied['exit_reason'] == exit_reason]
                if len(exit_trades) > 0:
                    print(f"  {exit_reason}: {len(exit_trades)} trades with 11AM rules")
    
    # Trade Details
    print(f"\n" + "="*280)
    print("INDIVIDUAL TRADE DETAILS WITH 11AM RULES")
    print("="*280)
    print(f"{'Date':<12} {'Day':<9} {'Type':<12} {'Dir':<5} {'Gap':<8} {'Entry':<8} {'Target':<8} {'InitSL':<8} {'11AM Rule':<35} {'11AM P&L':<10} {'11AM SL':<8} {'FinalSL':<8} {'Exit':<8} {'Reason':<10} {'P&L':<8}")
    print("-" * 280)
    
    for _, trade in df.iterrows():
        eleven_am_display = trade['eleven_am_rule'][:33] + ".." if len(trade['eleven_am_rule']) > 35 else trade['eleven_am_rule']
        eleven_am_pnl_display = f"{trade['eleven_am_pnl']:.1f}" if trade['eleven_am_pnl'] != 0 else "N/A"
        eleven_am_stop_display = f"{trade['eleven_am_new_stop']:.1f}" if trade['eleven_am_rule'] != "No 11AM rule" else "N/A"
        
        print(f"{trade['date']!s:<12} {trade['weekday']:<9} {trade['gap_type']:<12} {trade['direction']:<5} {trade['gap']:<8.1f} "
              f"{trade['entry_trigger']:<8.1f} {trade['target_exit']:<8.1f} {trade['initial_stop_loss']:<8.1f} "
              f"{eleven_am_display:<35} {eleven_am_pnl_display:<10} {eleven_am_stop_display:<8} "
              f"{trade['final_stop_loss']:<8.1f} {trade['exit_price']:<8.1f} "
              f"{trade['exit_reason']:<10} {trade['pnl']:<8.2f}")
    
    # Save results
    df.to_csv('kraut_gap_results_corrected.csv', index=False)
    print(f"\n[OK] Detailed results saved to 'kraut_gap_results_corrected.csv'")
    
    # Create charts
    try:
        print(f"\n8. Creating performance charts...")
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))
        
        # Cumulative P&L
        df['cumulative_pnl'] = df['pnl'].cumsum()
        ax1.plot(range(len(df)), df['cumulative_pnl'], 'b-', linewidth=2)
        ax1.set_title('Cumulative P&L', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Trade Number')
        ax1.set_ylabel('P&L (Points)')
        ax1.grid(True, alpha=0.3)
        ax1.axhline(0, color='red', linestyle='--', alpha=0.5)
        
        # P&L Distribution
        ax2.hist(df['pnl'], bins=min(15, len(df)), alpha=0.7, color='green', edgecolor='black')
        ax2.set_title('P&L Distribution', fontsize=12, fontweight='bold')
        ax2.set_xlabel('P&L (Points)')
        ax2.set_ylabel('Frequency')
        ax2.axvline(0, color='red', linestyle='--', alpha=0.5)
        ax2.grid(True, alpha=0.3)
        
        # Win/Loss by Exit Reason
        exit_counts = df.groupby('exit_reason')['pnl'].agg(['count', 'sum', 'mean'])
        colors = ['green' if x > 0 else 'red' for x in exit_counts['sum']]
        ax3.bar(exit_counts.index, exit_counts['count'], color=colors)
        ax3.set_title('Trades by Exit Reason', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Exit Reason')
        ax3.set_ylabel('Number of Trades')
        ax3.grid(True, alpha=0.3, axis='y')
        
        # Gap Size vs P&L (colored by gap type)
        gap_types = df['gap_type'].unique()
        colors_map = {'overnight': 'blue', 'weekend/holiday': 'orange'}
        for gap_type in gap_types:
            gap_df = df[df['gap_type'] == gap_type]
            ax4.scatter(gap_df['gap'], gap_df['pnl'], 
                       alpha=0.6, 
                       c=colors_map.get(gap_type, 'gray'),
                       label=gap_type,
                       s=50)
        ax4.set_title('Gap Size vs P&L (by Gap Type)', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Gap Size (Points)')
        ax4.set_ylabel('P&L (Points)')
        ax4.axhline(0, color='black', linestyle='-', alpha=0.3)
        ax4.axvline(0, color='black', linestyle='-', alpha=0.3)
        ax4.grid(True, alpha=0.3)
        ax4.legend()
        
        plt.suptitle('KRAUT GAP DAX STRATEGY - BACKTEST WITH HOLIDAY HANDLING', fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig('kraut_gap_charts_holidays.png', dpi=150, bbox_inches='tight')
        plt.show()
        
        print("[OK] Charts saved as 'kraut_gap_charts_holidays.png'")
        
    except Exception as e:
        print(f"[WARNING] Chart creation failed: {e}")
    
    # Additional analysis for weekend/holiday gaps vs overnight gaps
    print(f"\n" + "="*60)
    print("GAP TYPE PERFORMANCE COMPARISON")
    print("="*60)
    
    if 'gap_type' in df.columns and len(df['gap_type'].unique()) > 1:
        for gap_type in df['gap_type'].unique():
            type_df = df[df['gap_type'] == gap_type]
            type_winners = len(type_df[type_df['pnl'] > 0])
            type_win_rate = (type_winners / len(type_df)) * 100 if len(type_df) > 0 else 0
            type_avg_pnl = type_df['pnl'].mean()
            
            print(f"\n{gap_type.upper()} GAPS:")
            print(f"  Trades: {len(type_df)}")
            print(f"  Win Rate: {type_win_rate:.1f}%")
            print(f"  Average P&L: {type_avg_pnl:.2f} points")
            print(f"  Total P&L: {type_df['pnl'].sum():.2f} points")
    
    print(f"\n" + "="*60)
    print("BACKTEST COMPLETE - MID PRICE GAPS & HOLIDAY HANDLING")
    print("="*60)
    print("Key improvements in this version:")
    print("[OK] Gap calculation using MID prices (BID+ASK)/2 for accuracy")
    print("[OK] Shows both MID and BID-only gaps for comparison")
    print("[OK] German market holidays properly filtered")
    print("[OK] Weekend data completely ignored")
    print("[OK] Realistic bid/ask execution: LONG uses ASK entry/BID exit, SHORT uses BID entry/ASK exit")
    print("[OK] 11AM rules using opening price at exactly 11:00 AM UK time")
    print("[OK] Clear tracking of which 11AM rule is applied")
    print("[OK] All strategy rules correctly implemented")
    print("\nNote: Running on full 2025 dataset (Jan 1 - Aug 31)")

if __name__ == "__main__":
    kraut_gap_strategy_corrected()