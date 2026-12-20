# Qutb Minar-  Vibecode project in Python
# Includes two libraries i.e. 'pygame' and 'PyOpenGL'
# Controls Used:
#  W, A, S, D= walk, Mouse= look around
#  Space= jump, F= flying on / off
#  E/Q= fly up / down (when flying)
#  Esc= quit

import site, sys
sys.path.append(site.getusersitepackages())

import math
import random
import pygame
from OpenGL.GL import *        

# Display Window
WIDTH, HEIGHT = 1100, 700
pygame.init()
pygame.display.set_mode((WIDTH, HEIGHT), pygame.DOUBLEBUF | pygame.OPENGL)
pygame.display.set_caption("Qutub Minar - Block Model")
clock = pygame.time.Clock()

# Colours (RGB- ranging from 0.0 to 1.0)
RED_SANDSTONE = (0.886, 0.447, 0.357)   #red sandstone
MARBLE        = (0.93, 0.91, 0.87)   #white marble
BALCONY_STONE = (0.60, 0.58, 0.55)   #grey stone
RAILING       = (0.35, 0.23, 0.13)   #dark brown
IRON          = (0.30, 0.31, 0.33)   #The Iron Pillar
GOLD          = (1.00, 0.80, 0.20)   #stop markers
SKY           = (0.61, 0.78, 0.89)   #blue

# Tower measurements (m)
# ---------------------------------------------------------------------
TOTAL_HEIGHT = 72
BASE_RADIUS  = 7.0
TOP_RADIUS   = 1.5
STOREY_TOPS  = [29, 44, 54, 62, 72]   # height where each storey ends

blocks = {}        # full-size blocks:  (x, y, z) -> colour
thin_blocks = []   # thin railing posts: (x, y, z, colour, width)
solid = set()      # every spot the player can't walk through


def radius_at(height):
    """How wide the tower is at a height (it gets thinner going up)."""
    progress = height / TOTAL_HEIGHT          # 0.0 at bottom, 1.0 at top
    return BASE_RADIUS - (BASE_RADIUS - TOP_RADIUS) * progress


def storey_at(height):
    """Which storey (1 to 5) a height belongs to."""
    for number, top in enumerate(STOREY_TOPS, start=1):
        if height <= top:
            return number
    return 5


def ring(y, radius, colour, thin=False, door=False):
    """Place a 1-block-thick circle of blocks at height y."""
    r = int(radius) + 1
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            distance = math.sqrt(dx * dx + dz * dz)
            if radius - 1.2 < distance <= radius:          # on the edge ig?
                if door and abs(dx) <= 1 and dz < 0 and y < 3:
                    continue                               # leaving the doorway
                if thin:
                    thin_blocks.append((dx, y, dz, colour, 0.25))
                else:
                    blocks[(dx, y, dz)] = colour
                solid.add((dx, y, dz))

# Building the tower, the balconies and the Iron Pillar
for h in range(TOTAL_HEIGHT):
    if storey_at(h + 1) <= 3:
        colour = RED_SANDSTONE
    elif h % 4 == 0:
        colour = RED_SANDSTONE          # a red band every 4 layers
    else:
        colour = MARBLE                 # storeys 4-5 were rebuilt in marble
    ring(h, radius_at(h), colour, door=True)

blocks[(0, TOTAL_HEIGHT, 0)] = MARBLE   # small cap on top
solid.add((0, TOTAL_HEIGHT, 0))

for top in STOREY_TOPS[:-1]:            # balconies (none on the very top)
    r = radius_at(top)
    ring(top, r + 1, BALCONY_STONE)
    ring(top, r + 2, BALCONY_STONE)
    ring(top + 1, r + 2, RAILING, thin=True)

for y in range(7):                      # the Iron Pillar is 7 blocks tall
    thin_blocks.append((-14, y, 6, IRON, 0.6))
    solid.add((-14, y, 6))

# End
tour_stops = [
    (0, -11, "The Qutub Minar is in Delhi and is about 72.5 m tall."),
    (11, 0,  "Qutb-ud-din Aibak began building it around 1199."),
    (0, 11,  "His successor Iltutmish added more storeys."),
    (-11, 0, "After lightning damage in 1369, Firuz Shah Tughlaq rebuilt the top in marble."),
    (-8, -8, "It is a UNESCO World Heritage Site, with about 379 steps inside."),
    (-14, 3, "The Iron Pillar nearby is over 1,600 years old and has barely rusted."),
]
visited = []

# Making the Minecraft texture

def make_texture(pixel_function):
    """Build a 16x16 texture. pixel_function(x, y) returns (r, g, b)."""
    data = bytearray()
    for y in range(16):
        for x in range(16):
            data += bytes(pixel_function(x, y))
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)   # keep pixels sharp
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)       # repeat the pattern
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 16, 16, 0, GL_RGB, GL_UNSIGNED_BYTE, bytes(data))
    return tex


def block_pixel(x, y):
    if x in (0, 15) or y in (0, 15):
        return (170, 170, 170)
    v = random.randint(220, 255)
    return (v, v, v)


def grass_pixel(x, y):
    v = random.randint(0, 30)
    return (70 + v, 125 + v, 45 + v // 2)


block_tex = make_texture(block_pixel)
grass_tex = make_texture(grass_pixel)

# Each face mtlb which way it faces
FACES = [
    ((0, 1, 0),  [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], 1.00),   # top
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], 0.50),   # bottom
    ((1, 0, 0),  [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], 0.80),   # east
    ((-1, 0, 0), [(0, 0, 1), (0, 1, 1), (0, 1, 0), (0, 0, 0)], 0.80),   # west
    ((0, 0, 1),  [(1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)], 0.65),   # south
    ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], 0.90),   # north
]
UV = [(0, 0), (0, 1), (1, 1), (1, 0)]


def draw_box(x, y, z, colour, width=1.0, height=1.0, hide_hidden=False):
    """Draw one box. (x, z) is its centre, y is its bottom."""
    half = width / 2
    for (nx, ny, nz), corners, shade in FACES:
        if hide_hidden and (x + nx, y + ny, z + nz) in blocks:
            continue
        glColor3f(colour[0] * shade, colour[1] * shade, colour[2] * shade)
        for (cx, cy, cz), (u, v) in zip(corners, UV):
            glTexCoord2f(u, v)
            glVertex3f(x - half + cx * width, y + cy * height, z - half + cz * width)


tower_list = glGenLists(1)
glNewList(tower_list, GL_COMPILE)
glBindTexture(GL_TEXTURE_2D, block_tex)
glBegin(GL_QUADS)
for (x, y, z), colour in blocks.items():
    draw_box(x, y, z, colour, hide_hidden=True)
for (x, y, z, colour, width) in thin_blocks:
    draw_box(x, y, z, colour, width=width)
for (x, z, fact) in tour_stops:                    #flat gold squares
    draw_box(x, 0, z, GOLD, width=2, height=0.06)
glEnd()

#Grass ground
glBindTexture(GL_TEXTURE_2D, grass_tex)
glColor3f(1, 1, 1)
glBegin(GL_QUADS)
for gx in range(-150, 150, 10):
    for gz in range(-150, 150, 10):
        for cx, cz in [(0, 0), (0, 10), (10, 10), (10, 0)]:
            glTexCoord2f(cx, cz)          
            glVertex3f(gx + cx, 0, gz + cz)
glEnd()
glEndList()

#3D view, depth and fog
glEnable(GL_DEPTH_TEST)          
glEnable(GL_TEXTURE_2D)
glClearColor(*SKY, 1)
glEnable(GL_FOG)                 
glFogi(GL_FOG_MODE, GL_LINEAR)
glFogfv(GL_FOG_COLOR, (*SKY, 1))
glFogf(GL_FOG_START, 80)
glFogf(GL_FOG_END, 220)


#On-screen text
font_big = pygame.font.SysFont("arial", 22, bold=True)
font_small = pygame.font.SysFont("arial", 16)


def draw_text(text, x, y, font, colour=(40, 25, 15), box=(243, 236, 224, 235)):
    """Draw text in a cream box. (x, y) = top-left corner on the screen."""
    label = font.render(text, True, colour)
    surface = pygame.Surface((label.get_width() + 20, label.get_height() + 12), pygame.SRCALPHA)
    surface.fill(box)
    surface.blit(label, (10, 6))
    pixels = pygame.image.tostring(surface, "RGBA", True)
    glWindowPos2d(x, HEIGHT - y - surface.get_height())   # OpenGL counts y from the bottom
    glDrawPixels(surface.get_width(), surface.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, pixels)
    return surface.get_width()



#The player's movements
player_x, player_y, player_z = 0.0, 0.0, -28.0    # start in front of the tower
speed_y = 0.0                                     # up/down speed (for jumping)
yaw, pitch = 0.0, 0.1                             # which way you're looking
flying = False
on_ground = True
message = "Walk to the gold squares for a history tour!"


def blocked(px, py, pz):
    """Would the player's body be inside a block at this spot?"""
    for ox in (-0.3, 0.3):
        for oz in (-0.3, 0.3):
            for oy in (0.1, 0.9, 1.6):            # feet, middle, head
                if (round(px + ox), math.floor(py + oy), round(pz + oz)) in solid:
                    return True
    return False


# Hide the mouse and keep it inside the window, so it can turn the camera
pygame.mouse.set_visible(True)
pygame.event.set_grab(True)
pygame.mouse.get_rel()   # reset

# ---------------------------------------------------------------------
# STEP 11: The game loop (runs about 60 times every second)
# ---------------------------------------------------------------------
running = True
time_passed = 0.0
while running:
    dt = min(clock.tick(60) / 1000, 0.05)    # seconds since the last frame
    time_passed += dt

    # --- Keyboard and window events ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            if event.key == pygame.K_f:
                flying = not flying
                speed_y = 0

    # --- Mouse turns the camera ---
    mouse_dx, mouse_dy = pygame.mouse.get_rel()
    yaw -= mouse_dx * 0.004
    pitch = max(-1.5, min(1.5, pitch - mouse_dy * 0.004))

    # --- Walking ---
    keys = pygame.key.get_pressed()
    forward_x, forward_z = math.sin(yaw), math.cos(yaw)
    right_x, right_z = -forward_z, forward_x
    move_x = move_z = 0
    if keys[pygame.K_w]: move_x += forward_x; move_z += forward_z
    if keys[pygame.K_s]: move_x -= forward_x; move_z -= forward_z
    if keys[pygame.K_d]: move_x += right_x;   move_z += right_z
    if keys[pygame.K_a]: move_x -= right_x;   move_z -= right_z
    length = math.hypot(move_x, move_z) or 1
    speed = 14 if flying else 7
    new_x = player_x + move_x / length * speed * dt
    new_z = player_z + move_z / length * speed * dt
    if not blocked(new_x, player_y, player_z):   # move x and z separately
        player_x = new_x                          # so you slide along walls
    if not blocked(player_x, player_y, new_z):
        player_z = new_z

    # --- Up and down: flying or gravity ---
    if flying:
        if keys[pygame.K_e] or keys[pygame.K_SPACE]:
            player_y += 12 * dt
        if keys[pygame.K_q]:
            player_y = max(0, player_y - 12 * dt)
    else:
        if keys[pygame.K_SPACE] and on_ground:
            speed_y = 8.5                         # jump!
            on_ground = False
        speed_y -= 25 * dt                        # gravity pulls you down
        new_y = player_y + speed_y * dt
        if speed_y < 0 and (new_y <= 0 or blocked(player_x, new_y, player_z)):
            player_y = 0 if new_y <= 0 else math.floor(new_y) + 1   # land
            speed_y = 0
            on_ground = True
        elif speed_y > 0 and blocked(player_x, new_y, player_z):
            speed_y = 0                           # bumped your head
        else:
            player_y = new_y
            on_ground = False

    # --- Tour stops ---
    for number, (sx, sz, fact) in enumerate(tour_stops):
        near = abs(player_x - sx) <= 1.3 and abs(player_z - sz) <= 1.3 and player_y < 2
        if near and number not in visited:
            visited.append(number)
            message = "Stop " + str(len(visited)) + " of " + str(len(tour_stops)) + ": " + fact
            print(message)                        # also shows in the IDLE Shell
            if len(visited) == len(tour_stops):
                message += "  Tour finished! Press F and fly up."

    # --- Draw the 3D world ---
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    # Camera lens: 70 degree view, see from 0.1 to 500 blocks away
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    near = 0.1
    top = near * math.tan(math.radians(70 / 2))
    glFrustum(-top * WIDTH / HEIGHT, top * WIDTH / HEIGHT, -top, top, near, 500)
    # Camera position: turn the world the opposite way to where we look
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glRotatef(math.degrees(-pitch), 1, 0, 0)          # look up / down
    glRotatef(180 - math.degrees(yaw), 0, 1, 0)       # look left / right
    glTranslatef(-player_x, -(player_y + 1.6), -player_z)   # eyes 1.6 blocks up
    glCallList(tower_list)

    # Spinning gold cubes above stops you haven't visited yet
    glBindTexture(GL_TEXTURE_2D, block_tex)
    for number, (sx, sz, fact) in enumerate(tour_stops):
        if number in visited:
            continue
        glPushMatrix()
        glTranslatef(sx, 2.0 + math.sin(time_passed * 2 + number) * 0.2, sz)
        glRotatef(time_passed * 90, 0, 1, 0)
        glBegin(GL_QUADS)
        draw_box(0, 0, 0, GOLD, width=0.5, height=0.5)
        glEnd()
        glPopMatrix()

    # --- Draw the text on top ---
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    draw_text("Qutub Minar  |  stops visited: " + str(len(visited)) + "/" + str(len(tour_stops)),
              12, 12, font_big, colour=(181, 98, 58))
    draw_text("WASD walk | Mouse look | Space jump | F fly (" + ("on" if flying else "off") +
              ") | E/Q up/down | Esc quit", 12, 52, font_small)
    msg_width = font_small.size(message)[0] + 20
    draw_text(message, (WIDTH - msg_width) // 2, HEIGHT - 50, font_small)
    glDisable(GL_BLEND)
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_DEPTH_TEST)

    pygame.display.flip()     # show the finished picture

pygame.quit()
