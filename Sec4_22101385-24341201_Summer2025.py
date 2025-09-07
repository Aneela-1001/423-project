from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math
import sys

window_width, window_height = 1000, 600
player_x = 0.0
player_z = 0.0
player_speed = 0.1
forward_speed = 0.1
max_forward_speed = 0.6
enemies = []
enemy_spawn_rate = 50
enemy_lane_positions = [-3.5, -1.2, 1.2, 3.5]
road_width = 8.0
grass_width = 3.0
last_spawn_z = 0
spawn_distance = 40
tree_list = []
cloud_list = []
score = 0
cars_passed = 0
game_over = False
paused = False
cheat_mode = False
close_pass_threshold = 0.5
camera_angle = 0
camera_height = 3
first_person = False


def init_environment():
    global tree_list, cloud_list
    tree_list = []
    cloud_list = []
    for i in range(30):
        side = random.choice([-1, 1])
        x = side * (road_width / 2 + random.uniform(0.5, grass_width - 0.5))
        z = random.uniform(0, 200)
        sway_phase = random.uniform(0, math.pi * 2)
        tree_list.append([x, z, sway_phase])
    for i in range(20):
        x = random.uniform(-15, 15)
        y = random.uniform(5, 8)
        z = random.uniform(0, 300)
        drift = random.uniform(0.001, 0.003)
        cloud_list.append([x, y, z, drift])


def draw_cube(x, y, z, w, h, d, color):
    glColor3f(*color)
    glPushMatrix()
    glTranslatef(x, y + h / 2, z)
    glScalef(w, h, d)
    glutSolidCube(1)
    glPopMatrix()


def draw_car(x, z, color):
    draw_cube(x, 0, z, 0.6, 0.3, 1.2, color)
    draw_cube(x, 0.25, z, 0.4, 0.25, 0.6, color)
    for dx in [-0.25, 0.25]:
        for dz in [-0.4, 0.4]:
            draw_cube(x + dx, 0, z + dz, 0.15, 0.15, 0.15, (0, 0, 0))


def draw_fluffy_tree(x, z, phase):
    sway = 0.2 * math.sin(phase + player_z * 0.05)
    draw_cube(x + sway, 0, z, 0.2, 1, 0.2, (0.55, 0.27, 0.07))
    glColor3f(0, 0.6, 0)
    positions = [(0, 0.8, 0), (0.5, 0.9, 0), (-0.5, 0.85, 0), (0, 0.9, 0.5), (0, 1.0, -0.4)]
    glPushMatrix()
    glTranslatef(x + sway, 0, z)
    for px, py, pz in positions:
        glPushMatrix()
        glTranslatef(px, py, pz)
        glutSolidSphere(0.7, 20, 20)
        glPopMatrix()
    glPopMatrix()


def draw_cloud(x, y, z):
    glColor3f(1, 1, 1)
    positions = [(0, 0, 0), (0.5, 0.2, 0), (-0.5, 0.1, 0), (0, 0.2, 0.5), (0, 0.3, -0.4)]
    glPushMatrix()
    glTranslatef(x, y, z)
    for px, py, pz in positions:
        glPushMatrix()
        glTranslatef(px, py, pz)
        glutSolidSphere(0.8, 20, 20)
        glPopMatrix()
    glPopMatrix()


def draw_road_and_grass():
    start_z = int(player_z // 10) * 10 - 10
    end_z = int(player_z // 10) * 10 + 50

    # Grass
    glColor3f(0.1, 0.6, 0.1)
    glBegin(GL_QUADS)
    glVertex3f(-road_width / 2 - grass_width, 0, end_z)
    glVertex3f(-road_width / 2, 0, end_z)
    glVertex3f(-road_width / 2, 0, start_z)
    glVertex3f(-road_width / 2 - grass_width, 0, start_z)
    glEnd()

    glBegin(GL_QUADS)
    glVertex3f(road_width / 2, 0, end_z)
    glVertex3f(road_width / 2 + grass_width, 0, end_z)
    glVertex3f(road_width / 2 + grass_width, 0, start_z)
    glVertex3f(road_width / 2, 0, start_z)
    glEnd()

    
    glColor3f(0.2, 0.2, 0.2)
    glBegin(GL_QUADS)
    glVertex3f(-road_width / 2, 0, end_z)
    glVertex3f(road_width / 2, 0, end_z)
    glVertex3f(road_width / 2, 0, start_z)
    glVertex3f(-road_width / 2, 0, start_z)
    glEnd()

    
    glColor3f(1, 1, 0)
    for z in range(start_z, end_z, 5):
        glBegin(GL_QUADS)
        glVertex3f(-0.05, 0, z)
        glVertex3f(0.05, 0, z)
        glVertex3f(0.05, 0, z + 2)
        glVertex3f(-0.05, 0, z + 2)
        glEnd()


def draw_text(x, y, text, r=1, g=1, b=1, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(r, g, b)
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))


def game_over_screen():
    global game_over
    game_over = True
    print("Game Over! Score:", score)
    glutPostRedisplay()


def restart_game():
    global score, cars_passed, enemies, forward_speed, game_over, player_x, player_z
    score = 0
    cars_passed = 0
    forward_speed = 0.2
    enemies = []
    player_x = 0.0
    player_z = 0.0
    game_over = False
    init_environment()
    glutIdleFunc(update)
    glutPostRedisplay()


def toggle_pause():
    global paused
    paused = not paused
    if paused:
        glutIdleFunc(None)
    else:
        glutIdleFunc(update)
    glutPostRedisplay()


def update(value=None):
    global player_z, enemies, score, game_over, tree_list, cloud_list, cars_passed
    global forward_speed, enemy_spawn_rate, cheat_mode, last_spawn_z

    if paused or game_over:
        return 

    player_z += forward_speed
    if player_z - last_spawn_z > spawn_distance:
        lane_x = random.choice(enemy_lane_positions)
        enemy_z = player_z + 60
        color = (random.random(), random.random(), random.random())
        lane_timer = random.randint(60, 180)
        lateral_speed = random.uniform(0.03, 0.09)
        enemies.append([lane_x, enemy_z, color, False, lane_x, lane_timer, lateral_speed])
        last_spawn_z = player_z

    remaining = []
    for e in enemies:
        ex, ez, ec, bonus_given, target_x, lane_timer, lateral_speed = e

        if cheat_mode:
            dx = target_x - ex
            if abs(dx) > 0.02:
                step = math.copysign(min(abs(dx), lateral_speed), dx)
                ex += step
            else:
                ex = target_x
            cars_passed += 1
            score += 1
            if cars_passed % 3 == 0:
                forward_speed = min(max_forward_speed, forward_speed + 0.02)
            remaining.append([ex, ez, ec, bonus_given, target_x, lane_timer, lateral_speed])
            continue

        lane_timer -= 1

        if lane_timer <= 0:
            possible_lanes = [lx for lx in enemy_lane_positions if abs(lx - ex) > 0.2]
            if possible_lanes:
                target_x = random.choice(possible_lanes)
            lane_timer = random.randint(120, 300)

        dx = target_x - ex
        if abs(dx) > 0.02:
            step = math.copysign(min(abs(dx), lateral_speed), dx)
            ex += step
        else:
            ex = target_x

        if not bonus_given and abs(player_x - ex) < close_pass_threshold and ez < player_z:
            score += 5
            bonus_given = True

        if ez < player_z - 1:
            cars_passed += 1
            score += 1
            if cars_passed % 3 == 0:
                forward_speed = min(max_forward_speed, forward_speed + 0.02)
        else:
            remaining.append([ex, ez, ec, bonus_given, target_x, lane_timer, lateral_speed])

    enemies[:] = remaining

    for t in tree_list:
        if t[1] < player_z - 10:
            t[1] += 300
    for c in cloud_list:
        c[0] += c[3]
        if c[2] < player_z - 10:
            c[2] += 400
        if c[0] > 15:
            c[0] = -15

    if not cheat_mode:
        for ex, ez, _, _, _, _, _ in enemies:
            if abs(player_x - ex) < 0.5 and abs(player_z - ez) < 1.0:
                game_over_screen()
                break

    glutPostRedisplay()


def special_keys(key, x, y):
    global player_x, camera_height
    if key == GLUT_KEY_LEFT and player_x > -road_width / 2 + 0.5:
        player_x -= player_speed
    elif key == GLUT_KEY_RIGHT and player_x < road_width / 2 - 0.5:
        player_x += player_speed
    elif key == GLUT_KEY_UP:
        camera_height += 0.5
    elif key == GLUT_KEY_DOWN:
        camera_height = max(1, camera_height - 0.5)


def mouse(button, state, x, y):
    global first_person
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        if not game_over:
            toggle_pause()
    elif button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        first_person = not first_person


def keyboard(key, x, y):
    global paused, game_over, cheat_mode, camera_angle
    if key == b'\x1b':
        sys.exit(0)
    elif key in (b'c', b'C'):
        cheat_mode = not cheat_mode
        print("Cheat mode ON" if cheat_mode else "Cheat mode OFF")
    elif key == b' ' and not game_over:
        toggle_pause()
    elif key in (b'r', b'R') and game_over:
        restart_game()
    elif key in (b'a', b'A'):
        camera_angle -= 5
    elif key in (b'd', b'D'):
        camera_angle += 5


def display():
    global game_over, score
    glClearColor(0.4, 0.7, 1.0, 1.0)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()

    if first_person:
        gluLookAt(player_x, 1.2, player_z, player_x, 1.2, player_z + 5, 0, 1, 0)
    else:
        eye_x = player_x + 10 * math.sin(math.radians(camera_angle))
        eye_y = camera_height
        eye_z = player_z - 10 * math.cos(math.radians(camera_angle))
        gluLookAt(eye_x, eye_y, eye_z, player_x, 0, player_z + 20, 0, 1, 0)

    for x, y, z, _ in cloud_list:
        draw_cloud(x, y, z)

    draw_road_and_grass()

    for x, z, phase in tree_list:
        draw_fluffy_tree(x, z, phase)

    draw_car(player_x, player_z, (1, 0, 0))


    for ex, ez, color, _, _, _, _ in enemies:
        draw_car(ex, ez, color)

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, window_width, 0, window_height)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    cheat_text = "ON" if cheat_mode else "OFF"
    draw_text(10, window_height - 55, f"Score: {score} Cheat: {cheat_text}")

    btn_x = window_width // 2
    btn_y = window_height - 25
    glColor3f(1, 1, 0)
    if paused:
        glBegin(GL_TRIANGLES)
        glVertex2f(btn_x - 10, btn_y - 10)
        glVertex2f(btn_x - 10, btn_y + 10)
        glVertex2f(btn_x + 10, btn_y)
        glEnd()
    else:
        glBegin(GL_QUADS)
        glVertex2f(btn_x - 12, btn_y - 10)
        glVertex2f(btn_x - 6, btn_y - 10)
        glVertex2f(btn_x - 6, btn_y + 10)
        glVertex2f(btn_x - 12, btn_y + 10)
        glEnd()
        glBegin(GL_QUADS)
        glVertex2f(btn_x + 6, btn_y - 10)
        glVertex2f(btn_x + 12, btn_y - 10)
        glVertex2f(btn_x + 12, btn_y + 10)
        glVertex2f(btn_x + 6, btn_y + 10)
        glEnd()

    if game_over:
        center_x = window_width // 2 - 80
        center_y = window_height // 2
        draw_text(center_x, center_y, "GAME OVER!", 1, 0, 0, GLUT_BITMAP_HELVETICA_18)
        draw_text(center_x - 50, center_y - 40, "Press R to Restart", 1, 0, 0, GLUT_BITMAP_HELVETICA_18)
        draw_text(center_x - 30, center_y - 70, f"Final Score: {score}", 1, 0, 0, GLUT_BITMAP_HELVETICA_18)

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glutSwapBuffers()


def main():
    init_environment()
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(window_width, window_height)
    glutCreateWindow(b"3D Driving Game Infinite Road")
    glEnable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60, window_width / window_height, 0.1, 1000)
    glMatrixMode(GL_MODELVIEW)
    glutDisplayFunc(display)
    glutSpecialFunc(special_keys)
    glutKeyboardFunc(keyboard)
    glutMouseFunc(mouse)
    glutIdleFunc(update)
    glutMainLoop()


if __name__ == "__main__":
    main()
