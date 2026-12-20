"""Gomoku starter code
You should complete every incomplete function,
and add more functions and variables as needed.

Note that incomplete functions have 'pass' as the first statement:
pass is a Python keyword; it is a statement that does nothing.
This is a placeholder that you should remove once you modify the function.

Author(s): Michael Guerzhoy with tests contributed by Siavash Kazemian.  Last modified: Oct. 19, 2026
"""


def is_empty(board):
    for r in board:
        for i in r:
            if i != " ":
                return False
    return True


def is_bounded(board, y_end, x_end, length, d_y, d_x):
    y_start = y_end - (length - 1) * d_y
    x_start = x_end - (length - 1) * d_x

    bounded = 0

    # Case 1: "head square"
    if (
        y_start - d_y < 0
        or x_start - d_x < 0
        or y_start - d_y >= len(board)
        or x_start - d_x >= len(board)
    ):
        bounded += 1 # out of bounds
    elif board[y_start - d_y][x_start - d_x] == board[y_end][x_end]:
        return None  # returns None if it is a subsequence
    elif board[y_start - d_y][x_start - d_x] != " ":
        bounded += 1 #verifying it

    #Step 2: "tail" square

    if (
        y_end + d_y >= len(board)
        or x_end + d_x >= len(board)
        or y_end + d_y < 0
        or x_end + d_x < 0
    ):
        bounded += 1
    elif board[y_end + d_y][x_end + d_x] == board[y_end][x_end]:
        return None  # returns None if it is a subsequence
    elif board[y_end + d_y][x_end + d_x] != " ":
        bounded += 1

    if bounded == 0:
        return "OPEN"
    elif bounded == 1:
        return "SEMIOPEN"
    return "CLOSED"

def detect_row(board, col, y_start, x_start, length, d_y, d_x):
    a,b,c = detect_row_improved(board, col, y_start, x_start, length, d_y, d_x)

    return a,b

def detect_row_improved(board, col, y_start, x_start, length, d_y, d_x):
    open_seq_count = 0
    semi_open_seq_count = 0
    closed_seq_count = 0

    y = y_start
    x = x_start

    while y >= 0 and x >= 0 and y < len(board) and x < len(board):
        if board[y][x] == col:
            last_y = y + (length - 1) * d_y
            last_x = x + (length - 1) * d_x

            #Check sequence lies within board
            if (last_y >= len(board) or last_y < 0 or last_x >= len(board)
            or last_x < 0):
                break #breaks the outermost while loop - we've reached the end

            #Check it's a sequence of proper length & colour
            same = True
            for i in range(length):
                if board[y + i * d_y][x + i * d_x] != col:
                    same = False
                    break #This isn't a proper case -> break & move on

            #After verifying it's a sequence of proper length & colour
            if same:
                b = is_bounded(board, last_y, last_x, length, d_y, d_x)

                if b == "OPEN":
                    open_seq_count += 1
                elif b == "SEMIOPEN":
                    semi_open_seq_count += 1
                elif b == "CLOSED":
                    closed_seq_count += 1
        y += d_y
        x += d_x

    return open_seq_count, semi_open_seq_count, closed_seq_count

def detect_rows(board, col, length):
    a,b,c = detect_rows_improved(board, col, length)

    return a,b

def detect_rows_improved(board, col, length):
    open_seq_count, semi_open_seq_count, closed_seq_count = 0, 0, 0

    # Top row; y = 0 - detect row vertically (+y) or diagonally (+y +/-x)
    for i in range(len(board)):
        o_1, s_o_1, c_1 = detect_row_improved(board, col, 0, i, length, 1, 0)
        o_2, s_o_2, c_2 = detect_row_improved(board, col, 0, i, length, 1, 1)
        o_3, s_o_3, c_3 = detect_row_improved(board, col, 0, i, length, 1, -1)

        open_seq_count += o_1 + o_2 + o_3
        semi_open_seq_count += s_o_1 + s_o_2 + s_o_3
        closed_seq_count += c_1 + c_2 + c_3

    # Left column; x = 0 - detect rows horiz (+x) or diag rightdown (+y +x)
    for i in range(len(board)):
        o_1, s_o_1, c_1 = detect_row_improved(board, col, i, 0, length, 0, 1)
        if i != 0: # (0, 0) diagonal already counted from the top row
            o_2, s_o_2, c_2 = detect_row_improved(board, col, i, 0, length, 1, 1)
        else:
            o_2 = s_o_2 = c_2 = 0
        
        open_seq_count += o_1 + o_2
        semi_open_seq_count += s_o_1 + s_o_2
        closed_seq_count += c_1 + c_2
    # Right coln; x = len(board)-1 -> detect rows diagonally leftdown (+y -x)
    for i in range(len(board)):
        o, s_o, c = detect_row_improved(board, col, i, len(board) - 1, length, 1, -1)
        # others not needed because "diagonally down left" is only missing case
        open_seq_count += o
        semi_open_seq_count += s_o
        closed_seq_count += c
    return open_seq_count, semi_open_seq_count, closed_seq_count


def search_max(board):
    scores = {}
    for y in range(len(board)):
        for x in range(len(board[y])):
            # shallow copy
            board_ = []

            for r in range(len(board)):
                board_.append([]) #creates the horizontal row for y = r
                for i in board[r]:
                    board_[r].append(i)
                    # ^ works left to right, adding every term in board's row r

            if board_[y][x] == " ":
                board_[y][x] = "b" #adds a "b" onto hypothetical board
                scores[(y, x)] = score(board_) #evaluates hyp. scenario
                # ^ stores dictionary entry: key = move, value = score

    max_score = max(scores.values()) #finds max value = score,

    for k, v in scores.items(): #for key value in the dict. items
        if v == max_score: #if the value entry = the max
            return k[0], k[1] #output the key (moves that give the max score)


def score(board):
    MAX_SCORE = 100000

    open_b = {}
    semi_open_b = {}
    open_w = {}
    semi_open_w = {}

    for i in range(2, 6):
        open_b[i], semi_open_b[i] = detect_rows(board, "b", i)
        open_w[i], semi_open_w[i] = detect_rows(board, "w", i)

    if open_b[5] >= 1 or semi_open_b[5] >= 1:
        return MAX_SCORE

    elif open_w[5] >= 1 or semi_open_w[5] >= 1:
        return -MAX_SCORE

    return (
        -10000 * (open_w[4] + semi_open_w[4])
        + 500 * open_b[4]
        + 50 * semi_open_b[4]
        + -100 * open_w[3]
        + -30 * semi_open_w[3]
        + 50 * open_b[3]
        + 10 * semi_open_b[3]
        + open_b[2]
        + semi_open_b[2]
        - open_w[2]
        - semi_open_w[2]
    )


def is_win(board):
    a, b, c = detect_rows_improved(board, "w", 5)

    if a > 0 or b > 0 or c > 0:
        # if there are nonzero o/so/c seqs of 5 whites
        return "White won"

    a, b, c = detect_rows_improved(board, "b", 5)

    if a > 0 or b > 0 or c > 0:
        #if there are nonzero o/so/c seqs of 5 blacks
        return "Black won"

    for r in board:
        for i in r:
            if i == " ": #if there exists an empty square => game not done
                return "Continue playing"
    return "Draw" #if no open squares found through while loop -> full -> draw


def print_board(board):

    s = "*"
    for i in range(len(board[0]) - 1):
        s += str(i % 10) + "|"
    s += str((len(board[0]) - 1) % 10)
    s += "*\n"

    for i in range(len(board)):
        s += str(i % 10)
        for j in range(len(board[0]) - 1):
            s += str(board[i][j]) + "|"
        s += str(board[i][len(board[0]) - 1])

        s += "*\n"
    s += (len(board[0]) * 2 + 1) * "*"

    print(s)


def make_empty_board(sz):
    board = []
    for i in range(sz):
        board.append([" "] * sz)
    return board


def analysis(board):
    for c, full_name in [["b", "Black"], ["w", "White"]]:
        print("%s stones" % (full_name))
        for i in range(2, 6):
            open, semi_open = detect_rows(board, c, i)
            print("Open rows of length %d: %d" % (i, open))
            print("Semi-open rows of length %d: %d" % (i, semi_open))


def play_gomoku(board_size):
    board = make_empty_board(board_size)
    board_height = len(board)
    board_width = len(board[0])

    while True:
        print_board(board)
        if is_empty(board):
            move_y = board_height // 2
            move_x = board_width // 2
        else:
            move_y, move_x = search_max(board)

        print("Computer move: (%d, %d)" % (move_y, move_x))
        board[move_y][move_x] = "b"
        print_board(board)
        # analysis(board)

        game_res = is_win(board)
        if game_res in ["White won", "Black won", "Draw"]:
            return game_res

        print("Your move:")
        move_y = int(input("y coord: "))
        move_x = int(input("x coord: "))
        board[move_y][move_x] = "w"
        print_board(board)
        # analysis(board)

        game_res = is_win(board)
        if game_res in ["White won", "Black won", "Draw"]:
            return game_res


def put_seq_on_board(board, y, x, d_y, d_x, length, col):
    for i in range(length):
        board[y][x] = col
        y += d_y
        x += d_x


def test_is_empty():
    board = make_empty_board(8)
    if is_empty(board):
        print("TEST CASE for is_empty PASSED")
    else:
        print("TEST CASE for is_empty FAILED")


def test_is_bounded():
    board = make_empty_board(8)
    x = 5
    y = 1
    d_x = 0
    d_y = 1
    length = 3
    put_seq_on_board(board, y, x, d_y, d_x, length, "w")
    print_board(board)

    y_end = 3
    x_end = 5

    if is_bounded(board, y_end, x_end, length, d_y, d_x) == "OPEN":
        print("TEST CASE for is_bounded PASSED")
    else:
        print("TEST CASE for is_bounded FAILED")


def test_detect_row():
    board = make_empty_board(8)
    x = 5
    y = 1
    d_x = 0
    d_y = 1
    length = 3
    put_seq_on_board(board, y, x, d_y, d_x, length, "w")
    print_board(board)
    if detect_row(board, "w", 0, x, length, d_y, d_x) == (1, 0):
        print("TEST CASE for detect_row PASSED")
    else:
        print("TEST CASE for detect_row FAILED")


def test_detect_rows():
    board = make_empty_board(8)
    x = 5
    y = 1
    d_x = 0
    d_y = 1
    length = 3
    col = "w"
    put_seq_on_board(board, y, x, d_y, d_x, length, "w")
    print_board(board)
    if detect_rows(board, col, length) == (1, 0):
        print("TEST CASE for detect_rows PASSED")
    else:
        print("TEST CASE for detect_rows FAILED")


def test_search_max():
    board = make_empty_board(8)
    x = 5
    y = 0
    d_x = 0
    d_y = 1
    length = 4
    col = "w"
    put_seq_on_board(board, y, x, d_y, d_x, length, col)
    x = 6
    y = 0
    d_x = 0
    d_y = 1
    length = 4
    col = "b"
    put_seq_on_board(board, y, x, d_y, d_x, length, col)
    print_board(board)
    if search_max(board) == (4, 6):
        print("TEST CASE for search_max PASSED")
    else:
        print("TEST CASE for search_max FAILED")


def easy_testset_for_main_functions():
    test_is_empty()
    test_is_bounded()
    test_detect_row()
    test_detect_rows()
    test_search_max()


def some_tests():
    board = make_empty_board(8)

    board[0][5] = "w"
    board[0][6] = "b"
    y = 5
    x = 2
    d_x = 0
    d_y = 1
    length = 3
    put_seq_on_board(board, y, x, d_y, d_x, length, "w")
    print_board(board)
    analysis(board)

    # Expected output:
    #       *0|1|2|3|4|5|6|7*
    #       0 | | | | |w|b| *
    #       1 | | | | | | | *
    #       2 | | | | | | | *
    #       3 | | | | | | | *
    #       4 | | | | | | | *
    #       5 | |w| | | | | *
    #       6 | |w| | | | | *
    #       7 | |w| | | | | *
    #       *****************
    #       Black stones:
    #       Open rows of length 2: 0
    #       Semi-open rows of length 2: 0
    #       Open rows of length 3: 0
    #       Semi-open rows of length 3: 0
    #       Open rows of length 4: 0
    #       Semi-open rows of length 4: 0
    #       Open rows of length 5: 0
    #       Semi-open rows of length 5: 0
    #       White stones:
    #       Open rows of length 2: 0
    #       Semi-open rows of length 2: 0
    #       Open rows of length 3: 0
    #       Semi-open rows of length 3: 1
    #       Open rows of length 4: 0
    #       Semi-open rows of length 4: 0
    #       Open rows of length 5: 0
    #       Semi-open rows of length 5: 0

    y = 3
    x = 5
    d_x = -1
    d_y = 1
    length = 2

    put_seq_on_board(board, y, x, d_y, d_x, length, "b")
    print_board(board)
    analysis(board)

    # Expected output:
    #        *0|1|2|3|4|5|6|7*
    #        0 | | | | |w|b| *
    #        1 | | | | | | | *
    #        2 | | | | | | | *
    #        3 | | | | |b| | *
    #        4 | | | |b| | | *
    #        5 | |w| | | | | *
    #        6 | |w| | | | | *
    #        7 | |w| | | | | *
    #        *****************
    #
    #         Black stones:
    #         Open rows of length 2: 1
    #         Semi-open rows of length 2: 0
    #         Open rows of length 3: 0
    #         Semi-open rows of length 3: 0
    #         Open rows of length 4: 0
    #         Semi-open rows of length 4: 0
    #         Open rows of length 5: 0
    #         Semi-open rows of length 5: 0
    #         White stones:
    #         Open rows of length 2: 0
    #         Semi-open rows of length 2: 0
    #         Open rows of length 3: 0
    #         Semi-open rows of length 3: 1
    #         Open rows of length 4: 0
    #         Semi-open rows of length 4: 0
    #         Open rows of length 5: 0
    #         Semi-open rows of length 5: 0
    #

    y = 5
    x = 3
    d_x = -1
    d_y = 1
    length = 1
    put_seq_on_board(board, y, x, d_y, d_x, length, "b")
    print_board(board)
    analysis(board)

    #        Expected output:
    #           *0|1|2|3|4|5|6|7*
    #           0 | | | | |w|b| *
    #           1 | | | | | | | *
    #           2 | | | | | | | *
    #           3 | | | | |b| | *
    #           4 | | | |b| | | *
    #           5 | |w|b| | | | *
    #           6 | |w| | | | | *
    #           7 | |w| | | | | *
    #           *****************
    #
    #
    #        Black stones:
    #        Open rows of length 2: 0
    #        Semi-open rows of length 2: 0
    #        Open rows of length 3: 0
    #        Semi-open rows of length 3: 1
    #        Open rows of length 4: 0
    #        Semi-open rows of length 4: 0
    #        Open rows of length 5: 0
    #        Semi-open rows of length 5: 0
    #        White stones:
    #        Open rows of length 2: 0
    #        Semi-open rows of length 2: 0
    #        Open rows of length 3: 0
    #        Semi-open rows of length 3: 1
    #        Open rows of length 4: 0
    #        Semi-open rows of length 4: 0
    #        Open rows of length 5: 0
    #        Semi-open rows of length 5: 0