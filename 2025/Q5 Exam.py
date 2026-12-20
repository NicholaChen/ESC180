def average_snowfall(measurements):
    count = 0
    t = 0

    for i in measurements:
        if i == 9999. :
            break
        elif i >= 0:
            count += 1
            t += i
    
    if count == 0:
        return 0

    return t / count