def find_winning_move(n, permission):
    min_move = None


    for j in [1,2,3]:
        if n - j == 0:
            if min_move == None:
                min_move = j
            elif j < min_move:
                min_move = j
        
        if n - j in permission and permission[n-j] == 0:
            if min_move == None:
                min_move = j
            elif j < min_move:
                min_move = j

    return min_move

import random

def play_game(n, permissions):
    turn = True # T - Santa, F - Grinch
    while n > 0:
        if turn:
            a = find_winning_move(n, permissions)

            if a == None:
                n -= 1
            else:
                n -= a
        else:
            a = random.randint(1, min(n, 3))

            n -= a
        
        if n in permissions:
            n = permissions[n]

        turn = not turn
    
    if turn:
        return "Grinch"
    else:
        return "Santa"