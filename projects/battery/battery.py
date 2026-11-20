def initialize():
    '''
    Initialize the global variables needed for the simulation.

    Return None.
    '''

    global cur_charge # current battery percentage in percentage points
    global cur_temp # current temperates in degrees Celsius
    global cur_time # current time in minutes
    global good_battery_health # True if good health, False if in bad health
    
    # all times that the battery has charged over 90% in the past 6 hours
    global times_charged_past_90_0
    global times_charged_past_90_1
    global times_charged_past_90_2

    # Set initial values

    cur_time = 0
    good_battery_health = True
    cur_charge = 50.
    cur_temp = 20.

    times_charged_past_90_0 = -360
    times_charged_past_90_1 = -360
    times_charged_past_90_2 = -360

## Helper functions
def my_min(a, b):
    '''
    Return the minimum of a and b equivalent to python min(a, b)

    `a` (float or int)
    `b` (float or int)
    '''

    if a < b:
        return a
    else:
        return b

def over_charged_count(cur_time):
    '''
    Return the number of times (up to 3) that the battery has charged to 90% in
    the past 6 hours

    `cur_time` (float) used as time reference to measure over charges

    Assumes `times_charged_past_90_0`, `times_charged_past_90_1`,
    `times_charged_past_90_2` are defined globally.
    '''
    count = 0
    if times_charged_past_90_0 >= 0 and cur_time - times_charged_past_90_0 \
        < 360:
        count += 1
    if times_charged_past_90_1 >= 0 and cur_time - times_charged_past_90_1 \
        < 360:
        count += 1
    if times_charged_past_90_2 >= 0 and cur_time - times_charged_past_90_2 \
        < 360:
        count += 1
    return count

def add_over_charge():
    '''
    Shift over charge counters to reflect another over charge to 90%.

    Return `None`

    Assumes `cur_time`, `good_battery_health`, `times_charged_past_90_0`, 
    `times_charged_past_90_1`, `times_charged_past_90_2` are defined globally.
    '''
    global times_charged_past_90_0
    global times_charged_past_90_1
    global times_charged_past_90_2

    times_charged_past_90_0, times_charged_past_90_1, times_charged_past_90_2 =\
        cur_time, times_charged_past_90_0, times_charged_past_90_1
    
def simulate_activity(activity, duration):
    '''
    Simulate `activity` ('charge', 'use', 'idle') for `duration` minutes.

    Return None.

    `activity` (str) should be "charge", "use" or "idle"
    `duration` (int) should be a non-negative int

    Assumes `cur_charge`, `cur_temp`, `cur_time`, `good_battery_health`, 
    `times_charged_past_90_0`, `times_charged_past_90_1`, 
    `times_charged_past_90_2` are defined globally.
    '''
    global cur_charge # current battery percentage in percentage points
    global cur_temp # current temperates in degrees Celsius
    global cur_time # current time in minutes
    global good_battery_health # True if good health, False if in bad health

    if duration == 0:
        return
    
    if activity == "charge":
        if cur_charge >= 90:
            add_over_charge() # over 90

            # charged past 90% at least 3 times in the last 6 hours
            if over_charged_count(cur_time) >= 3:
                good_battery_health = False
        
        # fast charging
        fast_charge = duration_fast_charge_possible()

        # can't charge for over the given duration
        fast_charge = my_min(duration, fast_charge)

        cur_charge += 3 * fast_charge
        cur_temp += 0.5 * fast_charge

        cur_time += fast_charge
        duration -= fast_charge

        # slow charging up to 90
        if good_battery_health:
            time_to_90 = 90 - cur_charge
            if time_to_90 < 0: # already over 90%
                time_to_90 = 0
            
            # can't charge for over the given duration
            slow_charge = my_min(time_to_90, duration)

            cur_charge += slow_charge
            cur_temp += slow_charge * 0.25

            cur_time += slow_charge
            duration -= slow_charge

            if cur_charge == 90 and slow_charge > 0:
                add_over_charge() # over 90

                # charged past 90% at least 3 times in the last 6 hours
                if over_charged_count(cur_time) >= 3:
                    good_battery_health = False
        
        if not good_battery_health:
            time_to_80 = 80 - cur_charge
            if time_to_80 < 0: # already over 80%
                time_to_80 = 0
            
            # can't charge for over the given duration
            slow_charge = my_min(time_to_80, duration)

            cur_charge += slow_charge
            cur_temp += slow_charge * 0.25

            cur_time += slow_charge
            duration -= slow_charge
        
        if good_battery_health:
            time_to_100 = 100 - cur_charge
            if time_to_100 < 0: # can't charge over 100%
                time_to_100 = 0
            
            slow_charge = my_min(time_to_100, duration)

            cur_charge += slow_charge
            cur_temp += slow_charge * 0.25

            cur_time += slow_charge
            duration -= slow_charge
        
        cur_temp += 0.25 * duration
        cur_time += duration
    elif activity == "use":
        # use until battery is 0%
        time_to_0 = (cur_charge - 0) / 2

        # can't use for over the given duration
        time_to_0 = my_min(time_to_0, duration)

        cur_charge -= 2 * time_to_0
        cur_temp += time_to_0
        cur_time += time_to_0
        duration -= time_to_0

        # at 0%
        cur_temp -= duration
        cur_time += duration

        if cur_temp > 0:
            cur_temp -= duration

            if cur_temp < 0: # can't go below 0 deg C
                cur_temp = 0
    elif activity == "idle":
        # idle to 0%
        time_to_0 = (cur_charge - 0) / 0.5

        # can't idle for over the given duration
        time_to_0 = my_min(time_to_0, duration)

        cur_charge -= 0.5 * time_to_0

        if cur_temp > 0:
            cur_temp -= duration

            if cur_temp < 0: # can't go below 0 deg C
                cur_temp = 0
        cur_time += duration
    elif activity == "supercool":
        # temp decreases 1C/min for some duration
        cur_temp -= 1 * duration
        cur_time += duration

def duration_fast_charge_possible():
    '''
    Return the maximum duration of time as a float in minutes that fast charging
    is possible from the current state of the battery.

    Assumes `cur_charge`, `cur_temp`, `good_battery_health` are defined
    globally.
    '''

    # fast duration currently not possible
    if cur_temp > 40 or cur_charge >= 80 or not good_battery_health:
        return 0

    time_to_temp_40 = (40 - cur_temp) / 0.5
    time_to_charge_80 = (80 - cur_charge) / 3

    return my_min(time_to_temp_40, time_to_charge_80) # return whatever is less

def get_cur_temp():
    '''
    Return the current temperature of the battery in degree Celsius as a float.

    Assumes `cur_temp` is defined globally.
    '''

    return cur_temp

def get_cur_charge():
    '''
    Return the current charge of the battery as percentage as a float.

    Assumes `cur_charge` is defined globally.
    '''

    return cur_charge

def get_cur_battery_health():
    '''
    Return True if the battery is in a good health state, False if the battery
    is in a bad health state.

    Assumes `good_battery_health` is defined globally.
    '''

    return good_battery_health

def charge_time_needed(minutes):
    '''
    Return the time in minutes as a float needed to charge the battery to be
    used for `minutes` minutes, Return `None` if not possible.

    `minutes` (int) should be a non-negative int

    Assumes `cur_charge`, `cur_temp`, `cur_time`, `good_battery_health`,
    `times_charged_past_90_0`, `times_charged_past_90_1`,
    `times_charged_past_90_2` are defined globally.
    '''

    minimum_charge = 2 * minutes # usage uses 2%/min
    if cur_charge >= minimum_charge: # already enough charge
        return 0
    
    duration = 0 # duration until minimum charge is reached

    # copy all battery properties to "simulation" versions
    cur_charge_simulation = cur_charge
    cur_temp_simulation = cur_temp
    cur_time_simulation = cur_time
    good_battery_health_simulation = good_battery_health
    
    if cur_charge_simulation >= 90:
        # charged past 90% at least 3 times in the last 6 hours
        # 2 b/c the third overcharge just happened
        if over_charged_count(cur_time_simulation) >= 2:
            good_battery_health_simulation = False
    
    if minimum_charge > 100: # impossible to charge past 100%
        return None
    
    # impossible to charge past 80% on a bad battery health state
    if minimum_charge > 80 and not good_battery_health_simulation:
        return None
                    
    # fast charging
    fast_charge = duration_fast_charge_possible()
    fast_charge_needed = (minimum_charge - cur_charge_simulation) / 3

    # fast charge for whatever is less
    fast_charge = my_min(fast_charge_needed, fast_charge)

    cur_charge_simulation += 3 * fast_charge
    cur_temp_simulation += 0.5 * fast_charge
    
    cur_time_simulation += fast_charge
    duration += fast_charge

    if cur_charge_simulation == minimum_charge: # reached minimum charge needed
        return duration

    # slow charging up to 90
    if good_battery_health_simulation:
        time_to_90 = 90 - cur_charge_simulation # time needed to charge 90%

        # time needed to charge to the minimum charge
        slow_charge_needed = minimum_charge - cur_charge_simulation
        if time_to_90 < 0:
            time_to_90 = 0
        
        # slow charge for as long as possible until 90%
        slow_charge = my_min(time_to_90, slow_charge_needed)

        cur_charge_simulation += slow_charge
        cur_temp_simulation += slow_charge * 0.25

        cur_time_simulation += slow_charge
        duration += slow_charge

        if cur_charge_simulation == minimum_charge:
            return duration

        if cur_charge_simulation == 90 and slow_charge > 0:
            # 2 b/c the third overcharge just happened
            if over_charged_count(cur_time_simulation) >= 2:
                good_battery_health_simulation = False
        
    if not good_battery_health_simulation:
        time_to_80 = 80 - cur_charge_simulation
        if time_to_80 < 0:
            time_to_80 = 0
        
        slow_charge_needed = minimum_charge - cur_charge_simulation
        if slow_charge_needed < 0:
            slow_charge_needed = 0
        
        # slow charge (with bad health) as long as possible
        slow_charge = my_min(time_to_80, slow_charge_needed)

        cur_charge_simulation += slow_charge
        cur_temp_simulation += slow_charge * 0.25

        cur_time_simulation += slow_charge
        duration += slow_charge
    
        if cur_charge_simulation == minimum_charge:
            return duration
    
    if good_battery_health_simulation:
        time_to_100 = 100 - cur_charge_simulation
        slow_charge_needed = minimum_charge - cur_charge_simulation
        if time_to_100 < 0:
            time_to_100 = 0
        
        # charge to 100% or until the minimum charge needed
        slow_charge = my_min(time_to_100, slow_charge_needed)

        cur_charge_simulation += slow_charge
        cur_temp_simulation += slow_charge * 0.25

        cur_time_simulation += slow_charge
        duration += slow_charge

        if cur_charge_simulation == minimum_charge:
            return duration
    
    return None # not possible to charge to minimium charge

if __name__ == "__main__":
    initialize()
    simulate_activity("idle", 20)
    print(get_cur_temp())
    simulate_activity("supercool", 5)
    print(get_cur_temp())
    simulate_activity("idle", 5)
    print(get_cur_temp())