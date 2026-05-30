import pygame
import random
import heapq

GRID_SIZE = 32
TILE_SIZE = 20
UI_HEIGHT = 60

WIDTH = GRID_SIZE * TILE_SIZE
HEIGHT = GRID_SIZE * TILE_SIZE + UI_HEIGHT

BASE_HP = 5

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Tower Defense")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)

# ---------- A* ----------
def heuristic(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def astar(start, goal):
    open_set = [(0, start)]
    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            return list(reversed(path))

        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        random.shuffle(dirs)

        for dx, dy in dirs:
            nx, ny = current[0] + dx, current[1] + dy

            if not (0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE):
                continue

            neighbor = (nx, ny)
            tentative = g_score[current] + 1

            if neighbor not in g_score or tentative < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative
                f = tentative + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f, neighbor))

    return []

def generate_waypoint_path(start, goal, waypoint_count=4):
    waypoints = []

    for _ in range(waypoint_count):
        waypoints.append(
            (
                random.randint(4, GRID_SIZE-5),
                random.randint(4, GRID_SIZE-5)
            )
        )

    full_points = [start] + waypoints + [goal]

    final_path = []

    for i in range(len(full_points)-1):

        segment = astar(
            full_points[i],
            full_points[i+1]
        )

        if i > 0:
            segment = segment[1:]

        final_path.extend(segment)

    return final_path

# ---------- map ----------
corners = [(0,0),(0,31),(31,0),(31,31)]
base_pos = random.choice(corners)

if base_pos[0] == 0:
    spawn_pos = (31, random.randint(0,31))
elif base_pos[0] == 31:
    spawn_pos = (0, random.randint(0,31))
elif base_pos[1] == 0:
    spawn_pos = (random.randint(0,31), 31)
else:
    spawn_pos = (random.randint(0,31), 0)

path = generate_waypoint_path(
    spawn_pos,
    base_pos,
    waypoint_count=5
)
path_set = set(path)

wave = 1
base_hp = BASE_HP
max_towers = 5

enemies = []
towers = []

wave_in_progress = False
spawned = 0
spawn_timer = 0

NEXT_WAVE = pygame.Rect(WIDTH-160, 10, 150, 35)

class Enemy:
    def __init__(self, hp):
        self.hp = hp
        self.index = 0
        self.timer = 0

    def update(self):
        self.timer += 1

        if self.timer >= 20:
            self.timer = 0

            if self.index < len(path)-1:
                self.index += 1
            else:
                return True

        return False

    @property
    def pos(self):
        return path[self.index]

class Tower:
    def __init__(self,x,y):
        self.x=x
        self.y=y
        self.cooldown=0
        self.range=4

    def update(self):
        if self.cooldown>0:
            self.cooldown-=1
            return

        for enemy in enemies:
            ex,ey=enemy.pos

            d=((self.x-ex)**2+(self.y-ey)**2)**0.5

            if d<=self.range:
                enemy.hp-=1
                self.cooldown=60
                break

running=True

while running:

    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running=False

        if event.type == pygame.MOUSEBUTTONDOWN:

            if NEXT_WAVE.collidepoint(event.pos):
                if not wave_in_progress:
                    wave_in_progress=True
                    spawned=0

            if event.button==1:
                mx,my=event.pos

                if my>UI_HEIGHT:

                    gx=mx//TILE_SIZE
                    gy=(my-UI_HEIGHT)//TILE_SIZE

                    if ((gx,gy) not in path_set and
                        len(towers)<max_towers):

                        occupied=False

                        for t in towers:
                            if t.x==gx and t.y==gy:
                                occupied=True

                        if not occupied:
                            towers.append(Tower(gx,gy))

    if wave_in_progress:

        wave_size = 20 + (wave-1)*5
        enemy_hp = 1 + ((wave-1)//5)

        spawn_timer += 1

        if spawned < wave_size and spawn_timer >= 30:
            spawn_timer = 0
            enemies.append(Enemy(enemy_hp))
            spawned += 1

    for e in enemies[:]:
        if e.update():
            base_hp -= 1
            enemies.remove(e)

    for t in towers:
        t.update()

    enemies = [e for e in enemies if e.hp > 0]

    if wave_in_progress and spawned == (20+(wave-1)*5) and len(enemies)==0:
        wave_in_progress=False
        wave += 1

        if (wave-1) % 5 == 0:
            max_towers += 2

    screen.fill((220,220,220))

    pygame.draw.rect(screen,(180,180,180),(0,0,WIDTH,UI_HEIGHT))

    info = font.render(
        f"Base HP:{base_hp}  Wave:{wave}  Torres:{len(towers)}/{max_towers}",
        True,(0,0,0)
    )
    screen.blit(info,(10,10))

    pygame.draw.rect(screen,(100,220,100),NEXT_WAVE)
    screen.blit(font.render("Proxima Wave",True,(0,0,0)),
                (NEXT_WAVE.x+12,NEXT_WAVE.y+8))

    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):

            rect=pygame.Rect(
                x*TILE_SIZE,
                UI_HEIGHT+y*TILE_SIZE,
                TILE_SIZE,
                TILE_SIZE
            )

            if (x,y)==spawn_pos:
                pygame.draw.rect(screen,(255,80,80),rect)

            elif (x,y)==base_pos:
                pygame.draw.rect(screen,(80,255,80),rect)

            elif (x,y) in path_set:
                pygame.draw.rect(screen,(230,210,90),rect)

            else:
                pygame.draw.rect(screen,(245,245,245),rect)

            pygame.draw.rect(screen,(180,180,180),rect,1)

    for tower in towers:
        pygame.draw.circle(
            screen,
            (0,0,220),
            (tower.x*TILE_SIZE+TILE_SIZE//2,
             UI_HEIGHT+tower.y*TILE_SIZE+TILE_SIZE//2),
            TILE_SIZE//3
        )

    for enemy in enemies:
        ex,ey=enemy.pos

        pygame.draw.circle(
            screen,
            (220,0,0),
            (ex*TILE_SIZE+TILE_SIZE//2,
             UI_HEIGHT+ey*TILE_SIZE+TILE_SIZE//2),
            TILE_SIZE//3
        )

    if base_hp <= 0:
        txt=font.render("GAME OVER",True,(255,0,0))
        screen.blit(txt,(WIDTH//2-70,10))

    pygame.display.flip()

pygame.quit()
