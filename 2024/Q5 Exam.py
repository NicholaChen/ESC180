def maximum_party_size(seats):
    longest_streak = 0

    for row in seats:
        streak = 0

        for i in row:
            if i == 0:
                streak += 1
                if streak > longest_streak:
                    longest_streak = streak
            else:
                streak = 0

    return longest_streak

print(maximum_party_size([[1,0,1,1,1],
[1,0,0,0,0],
[0,0,1,0,0]]))