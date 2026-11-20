
last_pos_x = None
last_pos_y = None
last_vx = None
last_vy = None

def reflect_y(y, min_y, max_y):
    """Reflect a ball centre across the top and bottom walls."""
    height = max_y - min_y

    if height <= 0:
        return min_y

    period = 2 * height
    offset = (y - min_y) % period

    if offset > height:
        offset = period - offset

    return min_y + offset


def pong_ai(paddle_frect, other_paddle_frect,
            ball_frect, table_size):

    global last_pos_x, last_pos_y, last_vx, last_vy

    # Current ball centre
    bx = ball_frect.pos[0] + ball_frect.size[0] / 2
    by = ball_frect.pos[1] + ball_frect.size[1] / 2

    bw = ball_frect.size[0]
    bh = ball_frect.size[1]

    # Legal range for the ball centre
    min_y = bh / 2
    max_y = table_size[1] - bh / 2

    # Estimate velocity
    if last_pos_x is None:
        vx = 0
        vy = 0
    else:
        vx = bx - last_pos_x
        vy = by - last_pos_y

        # Detect a wall bounce between observations.
        # The engine uses wall_bounce=1.0 and dust_error=0.
        if last_vy is not None:
            if last_vy > 0 and last_pos_y + last_vy > max_y:
                # Bottom wall: reconstruct total vertical travel
                travel = ((max_y - last_pos_y) +
                          (max_y - by))
                if travel > 0:
                    vy = -travel

            elif last_vy < 0 and last_pos_y + last_vy < min_y:
                # Top wall: reconstruct total vertical travel
                travel = ((last_pos_y - min_y) +
                          (by - min_y))
                if travel > 0:
                    vy = travel

    # Determine which paddle we control
    on_left = paddle_frect.pos[0] < other_paddle_frect.pos[0]

    if on_left:
        target_x = (paddle_frect.pos[0] +
                    paddle_frect.size[0] + bw / 2)
        moving_toward = vx < 0
    else:
        target_x = paddle_frect.pos[0] - bw / 2
        moving_toward = vx > 0

    paddle_center = (
        paddle_frect.pos[1] + paddle_frect.size[1] / 2
    )

    if moving_toward and abs(vx) > 1e-8:

        # Frames until collision with paddle face
        t = (target_x - bx) / vx

        # Unfolded vertical destination
        raw_y = by + vy * t

        # Reflect across both boundaries, any number of times
        predicted_y = reflect_y(raw_y, min_y, max_y)

    else:
        # Return toward centre while ball travels away
        predicted_y = table_size[1] / 2

    # Update history
    last_pos_x = bx
    last_pos_y = by

    if vx != 0:
        last_vx = vx

    if vy != 0:
        last_vy = vy

    # Move paddle toward predicted collision
    tolerance = 2

    if paddle_center < predicted_y - tolerance:
        return "down"
    elif paddle_center > predicted_y + tolerance:
        return "up"
    else:
        return None
