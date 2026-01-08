from pg_extensions import *
import math
from collections import defaultdict


class Settings:
    # Rendering
    BALL_COLOR = WHITE
    WALL_COLOR = GREEN
    WALL_WIDTH = 5

    # World
    EDGE_WALL_THICKNESS = 100
    GRID_CELL_SIZE = 300

    # Physics
    INIT_VELOCITY = 1000
    GRAVITY = 1000
    RESTITUTION = 1.0  # 0 = no bounce, 1 = perfect bounce
    FRICTION = 0.0  # 0 = no friction, 1 = full stop


class SpatialGrid:
    def __init__(self, cell_size):
        self.cell_size = cell_size
        self.cells = defaultdict(list)

    def _cell_coords(self, pos):
        return (
            int(pos.x // self.cell_size),
            int(pos.y // self.cell_size),
        )

    def insert_wall(self, wall):
        min_cell = self._cell_coords(wall.aabb_min)
        max_cell = self._cell_coords(wall.aabb_max)

        for x in range(min_cell[0], max_cell[0] + 1):
            for y in range(min_cell[1], max_cell[1] + 1):
                self.cells[(x, y)].append(wall)

    def query(self, pos):
        cx, cy = self._cell_coords(pos)
        nearby = []

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nearby.extend(self.cells.get((cx + dx, cy + dy), []))

        return nearby


class Ball:
    def __init__(self, position, velocity, radius):
        self.position = position
        self.velocity = velocity
        self.radius = radius

    def resolve_wall_collisions(self, walls):
        # - Loop through nearby walls and perform collision detection and response:
        # 1. Broad phase: skip walls whose AABB does not intersect the ball's expanded AABB (ball radius)
        # 2. Narrow phase: for each wall edge, project the ball center onto the edge segment to find
        #    the closest point and select the edge with the minimum distance to the ball
        # 3. Collision test: detect a collision if the distance from the ball center to the closest
        #    point on the edge is less than or equal to the ball radius
        # 4. Collision resolution:
        #    - Compute the outward-facing unit normal of the colliding edge
        #    - Decompose the ball velocity into normal (perpendicular) and tangential (parallel) components
        #    - Reflect the normal component using restitution (bounce)
        #    - Attenuate the tangential component using friction (sliding resistance)
        #    - Apply positional correction along the normal to resolve penetration
        #    - Only resolve the collision if the ball is moving toward the wall (velocity · normal < 0)
        # ChatGPT helped me write this 👍

        for wall in walls:
            # broad phase AABB
            if (
                self.position.x + self.radius < wall.aabb_min.x
                or self.position.x - self.radius > wall.aabb_max.x
                or self.position.y + self.radius < wall.aabb_min.y
                or self.position.y - self.radius > wall.aabb_max.y
            ):
                continue

            closest_dist_sq = float("inf")
            closest_normal = None

            # narrow phase
            for i, (p1, p2) in enumerate(wall.edges):
                edge = wall.edge_dirs[i]
                edge_len_sq = wall.edge_len_sq[i]

                t = Vector2.dot(self.position - p1, edge) / edge_len_sq
                t = max(0, min(1, t))

                closest_point = p1 + edge * t
                diff = self.position - closest_point
                dist_sq = Vector2.dot(diff, diff)

                if dist_sq < closest_dist_sq:
                    normal = wall.normals[i]
                    if Vector2.dot(diff, normal) < 0:
                        normal = -normal

                    closest_dist_sq = dist_sq
                    closest_normal = normal

            if closest_normal is None:
                continue

            if closest_dist_sq > self.radius * self.radius:
                continue

            # collision resolution
            v_dot_n = Vector2.dot(self.velocity, closest_normal)
            if v_dot_n < 0:
                # decompose velocity
                normal_velocity = closest_normal * v_dot_n
                tangential_velocity = self.velocity - normal_velocity

                # apply restitution (bounce)
                normal_velocity = -normal_velocity * Settings.RESTITUTION

                # apply friction (slide damping)
                tangential_velocity *= 1 - Settings.FRICTION

                # recombine velocity
                self.velocity = normal_velocity + tangential_velocity

                # positional correction
                penetration = self.radius - math.sqrt(closest_dist_sq)
                self.position += closest_normal * penetration

    def apply_movement(self):
        self.velocity.y -= Settings.GRAVITY * window.delta_time
        self.position += self.velocity * window.delta_time

    def update(self, walls):
        self.resolve_wall_collisions(walls)
        self.apply_movement()
        self.render()

    def render(self):
        draw_circle(window.SURFACE, Settings.BALL_COLOR, self.position, self.radius)


class Wall:
    def __init__(self, points: list[Vector2]):
        self.points = points

        self.edges = []
        self.edge_dirs = []
        self.edge_len_sq = []
        self.normals = []

        min_x = min(p.x for p in points)
        min_y = min(p.y for p in points)
        max_x = max(p.x for p in points)
        max_y = max(p.y for p in points)

        self.aabb_min = Vector2(min_x, min_y)
        self.aabb_max = Vector2(max_x, max_y)

        count = len(points)
        for i in range(count):
            p1 = points[i]
            p2 = points[(i + 1) % count]

            edge = p2 - p1
            normal = Vector2(-edge.y, edge.x).normalize()

            self.edges.append((p1, p2))
            self.edge_dirs.append(edge)
            self.edge_len_sq.append(Vector2.dot(edge, edge))
            self.normals.append(normal)

    def render(self, color=Settings.WALL_COLOR, width=Settings.WALL_WIDTH):
        draw_polygon(window.SURFACE, color, self.points, width)
        for point in self.points:
            draw_circle(window.SURFACE, color, point, width / 2)


def start():
    global window, balls, walls, grid
    window = get_window()

    balls = [Ball(Vector2(0, 0), Vector2(1, 1).normalize() * Settings.INIT_VELOCITY, 20)]

    width = window.WIDTH * 0.8
    height = window.HEIGHT * 0.8

    q1 = Vector2(width / 2, height / 2)
    q2 = Vector2(-width / 2, height / 2)
    q3 = Vector2(-width / 2, -height / 2)
    q4 = Vector2(width / 2, -height / 2)

    walls = [
        Wall([q1, q2, Vector2(q2.x, q2.y + Settings.EDGE_WALL_THICKNESS), Vector2(q1.x, q1.y + Settings.EDGE_WALL_THICKNESS)]),
        Wall([q2, q3, Vector2(q3.x - Settings.EDGE_WALL_THICKNESS, q3.y), Vector2(q2.x - Settings.EDGE_WALL_THICKNESS, q2.y)]),
        Wall([q3, q4, Vector2(q4.x, q4.y - Settings.EDGE_WALL_THICKNESS), Vector2(q3.x, q3.y - Settings.EDGE_WALL_THICKNESS)]),
        Wall([q4, q1, Vector2(q1.x + Settings.EDGE_WALL_THICKNESS, q1.y), Vector2(q4.x + Settings.EDGE_WALL_THICKNESS, q4.y)]),
    ]

    grid = SpatialGrid(Settings.GRID_CELL_SIZE)
    for wall in walls:
        grid.insert_wall(wall)

    set_window(window)


def update():
    global window
    window = get_window()
    window.clear(BLACK)

    if input_manager.get_key_down(pygame.K_ESCAPE):
        window.running = False

    for ball in balls:
        nearby_walls = grid.query(ball.position)
        ball.update(nearby_walls)

    for wall in walls:
        wall.render()

    set_window(window)


if __name__ == "__main__":
    run(start, update, 2560, 1440, True, "Physics Simulation", 999)
