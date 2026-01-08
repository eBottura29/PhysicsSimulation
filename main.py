from pg_extensions import *


class Settings:
    BALL_COLOR = WHITE
    WALL_COLOR = GREEN
    WALL_WIDTH = 5  # 0 to fill
    TEMP_WALL_THICKNESS = 100
    MAX_VELOCITY = 500


class Ball:
    def __init__(self, position, velocity, radius):
        self.position = position
        self.velocity = velocity
        self.radius = radius

    def resolve_wall_collisions(self, walls):
        # - loop through all walls and do the following:
        # 1. find which is relevant side: check if the dot product of both vertices (ball position relative to vertex and vector at the vertex pointing towards other vertex) is positive
        # 2. get normal vector of relevant side (pointing outwards)
        # 3. check if ball is colliding with relevant side using dot product of ball position relative to middle point of line and the normal vector (if <= 0 and > -ball.radius or some other arbitrary value)
        # 4. resolve collision by: splitting velocity into horizontal and vertical components (relative to axis of relevant side) and inverting the vertical velocity (only detect if circle is moving towards ground (dot product of vertical velocity and normal vector must be negative))

        for wall in walls:
            # get a list of all lines in the wall
            lines = wall.get_lines()

            # STEP ONE
            relevance_map = {}
            for i, line in enumerate(lines):
                is_relevant = False

                inside_dot_a = Vector2.dot(self.position - line[0], line[0])
                inside_dot_b = Vector2.dot(self.position - line[1], line[1])

                if inside_dot_a and inside_dot_b:
                    is_relevant = True

                relevance_map.update({i: is_relevant})

            # STEP TWO
            items = relevance_map.items()
            relevant = [Vector2(), Vector2()]
            normal = Vector2()

            for index in reversed(items):
                if items[lines[index]]:
                    # TODO: fix the relevant line logic here
                    relevant = lines[index]

            # TODO: find the correct normal vector
            dx = relevant[1].x - relevant[0].x
            dy = relevant[1].y - relevant[0].y
            normal = Vector2(-dy, dx)

            # STEP THREE (TODO: checking for collision using dot product)
            middle = (relevant[1] + relevant[0]) / 2

    def apply_velocity(self):
        self.position += self.velocity * window.delta_time

    def update(self, walls):
        self.resolve_wall_collisions(walls)
        self.apply_velocity()
        self.render()

    def render(self):
        draw_circle(window.SURFACE, Settings.BALL_COLOR, self.position, self.radius)


class Wall:
    def __init__(
        self,
        points: list[Vector2],
    ):
        """**! IMPORTANT !**

        Walls must have at least 3 points (walls must be polygons). Lines have not been tested and might break the simulation."""
        self.points = points

    def get_lines(self):
        lines = []

        for i, point in enumerate(self.points):
            other = Vector2()
            if i < len(self.points):
                other = self.points[i + 1]
            elif i == len(self.points):
                other = self.points[0]

            lines.append([point, other])

        return lines

    def render(self, color=Settings.WALL_COLOR, width=Settings.WALL_WIDTH):
        # draw main wall polygon
        draw_polygon(window.SURFACE, color, self.points, width)

        # draw circle at the edges of lines
        for point in self.points:
            draw_circle(window.SURFACE, color, point, width)


def start():
    global window, balls, walls
    window = get_window()

    balls = [Ball(Vector2(0, 0), Vector2.random_polar() * Settings.MAX_VELOCITY, 10)]  # balls lol

    # rectangular simulation space calculation
    width = window.WIDTH * 0.75
    height = window.HEIGHT * 0.75

    quadrant_I = Vector2(width / 2, height / 2)
    quadrant_II = Vector2(-width / 2, height / 2)
    quadrant_III = Vector2(-width / 2, -height / 2)
    quadrant_IV = Vector2(width / 2, -height / 2)

    # corner_qI = Vector2(window.WIDTH, window.HEIGHT) / 2
    # corner_qII = Vector2(-window.WIDTH, window.HEIGHT) / 2
    # corner_qIII = Vector2(-window.WIDTH, -window.HEIGHT) / 2
    # corner_qIV = Vector2(window.WIDTH, -window.HEIGHT) / 2

    walls = [
        Wall(
            [
                quadrant_I,
                quadrant_II,
                Vector2(quadrant_II.x, quadrant_II.y + Settings.TEMP_WALL_THICKNESS),
                Vector2(quadrant_I.x, quadrant_I.y + Settings.TEMP_WALL_THICKNESS),
            ]
        ),  # top
        Wall(
            [
                quadrant_II,
                quadrant_III,
                Vector2(quadrant_III.x - Settings.TEMP_WALL_THICKNESS, quadrant_III.y),
                Vector2(quadrant_II.x - Settings.TEMP_WALL_THICKNESS, quadrant_II.y),
            ]
        ),  # left
        Wall(
            [
                quadrant_III,
                quadrant_IV,
                Vector2(quadrant_IV.x, quadrant_IV.y - Settings.TEMP_WALL_THICKNESS),
                Vector2(quadrant_III.x, quadrant_III.y - Settings.TEMP_WALL_THICKNESS),
            ]
        ),  # bottom
        Wall(
            [
                quadrant_IV,
                quadrant_I,
                Vector2(quadrant_I.x + Settings.TEMP_WALL_THICKNESS, quadrant_I.y),
                Vector2(quadrant_IV.x + Settings.TEMP_WALL_THICKNESS, quadrant_IV.y),
            ]
        ),  # right
    ]

    set_window(window)


def update():
    global window
    window = get_window()
    window.clear(BLACK)

    if input_manager.get_key_down(pygame.K_ESCAPE):
        window.running = False

    for ball in balls:
        ball.update(walls)

    for wall in walls:
        wall.render()

    set_window(window)


if __name__ == "__main__":
    run(start, update, 2560, 1440, True, "Physics Simulation", 999)
