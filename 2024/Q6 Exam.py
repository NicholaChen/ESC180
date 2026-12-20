def is_palindrome(game_str):
    return game_str[::-1] == game_str

def can_win(game_str):
    if is_palindrome(game_str[1:]) or is_palindrome(game_str[:-1]):
        return True
    if not can_win(game_str[1:]):
        return True
    if not can_win(game_str[:-1]):
        return True
    return False

def can_win_with_moves(game_str):
    if is_palindrome(game_str[1:]):
        return (True, True)
    if is_palindrome(game_str[:-1]):
        return (True, False)
    if not can_win(game_str[1:]):
        return (True, True)
    if not can_win(game_str[:-1]):
        return (True, False)
    return (False, None)

import random
if __name__ == "__main__":
    game_string = input("Enter the starting string: ")

    turn = input("Do you want to start? [yes/no] ").lower() == "yes"

    while not is_palindrome(game_string):
        if turn:
            move = input("Left or right? [left/right] ") == "left"

            if move:
                game_string = game_string[1:]
            else:
                game_string = game_string[:-1]
        else:
            move = can_win_with_moves(game_string)

            if move[0]:
                if move[1]:
                    game_string = game_string[1:]
                else:
                    game_string = game_string[:-1]
            else:
                if random.randint(0,1) == 0:
                    game_string = game_string[1:]
                else:
                    game_string = game_string[:-1]
            print(game_string)
        turn = not turn
    
    if turn:
        print("You lost!")
    else:
        print("You won!")