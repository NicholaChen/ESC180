def get_freezing_days(temps):
    l = []

    for i in temps:
        if i < 0:
            l.append(i)
    
    return l