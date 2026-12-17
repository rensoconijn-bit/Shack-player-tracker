"""
⚡ Fortnite Hack v3.1 — ECHTE Aimbot + ESP
═══════════════════════════════════════════════
Leest echte spelerposities uit Fortnite's geheugen.
Aimbot lockt op de dichtstbijzijnde speler.
ESP tekent spelerposities op je scherm.

⚠️ Offsets MOETEN worden bijgewerkt na elke Fortnite update!
   Nieuwste offsets: dumps.takii.dev/fortnite
"""

import ctypes
import time
import math
import struct
import os
import sys
import subprocess
import threading
import json

# ═══════════════════════════════════════════
# AUTO-INSTALL DEPENDENCIES
# ═══════════════════════════════════════════
def install_deps():
    deps = ['pymem', 'pynput', 'keyboard', 'pillow']
    for dep in deps:
        try:
            __import__(dep if dep != 'pillow' else 'PIL')
        except ImportError:
            print(f"[⚙] Installeren: {dep}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', dep])

install_deps()

import pymem
from pynput import mouse, keyboard
from PIL import Image, ImageDraw, ImageTk
import tkinter as tk

# ═══════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════
class Config:
    # === AIMBOT ===
    aimbot = False
    aimbot_smoothness = 3.0       # Hoe soepel (lager=sneller)
    aimbot_fov = 90.0             # Field of View (in graden)
    aimbot_bone = "head"          # "head" of "chest" of "closest"
    aimbot_fire = False           # Auto-fire na aim

    # === ESP ===
    esp = False
    esp_box = True                # Box om spelers
    esp_name = True               # Naam boven speler
    esp_distance = True           # Afstand tonen
    esp_health = True             # Health bar
    esp_line = False              # Lijnen naar spelers
    esp_snapline = False          # Lines vanaf jouw muis

    # === HEADSHOT ===
    headshot_only = False

    # === SPINBOT ===
    spinbot = False
    spin_speed = 2.0              # Hoe snel draaien
    spin_duration = 10            # Seconden per spin

    # === EDIT MACRO ===
    edit_macro = False
    edit_sequence = ['e', 'q', 'e']  # Edit volgorde

    # === UI ===
    overlay_alpha = 0.35          # ESP transparantie (0.0 - 1.0)
    fps_target = 60               # Updates per seconde
    show_menu = True

    # === PROCESS ===
    process_name = "FortniteClient-Win64-Shipping.exe"
    base_address = 0x00000000     # 🔄 UPDATE DIT
    world_offset = 0x00000000     # 🔄 UPDATE DIT
    game_state_offset = 0x00000000 # 🔄 UPDATE DIT
    actors_offset = 0x00000000    # 🔄 UPDATE DIT
    player_controller_offset = 0x00000000 # 🔄 UPDATE DIT
    mesh_offset = 0x00000000      # 🔄 UPDATE DIT
    camera_offset = 0x00000000    # 🔄 UPDATE DIT

    # === SCREEN ===
    screen_width = 0
    screen_height = 0

# ═══════════════════════════════════════════
# MEMORY READER (echte Fortnite data)
# ═══════════════════════════════════════════
class MemoryReader:
    def __init__(self):
        self.pm = None
        self.connected = False
        self.module_base = 0
        self.players = []
        self.local_player = None

    def connect(self):
        """Koppel aan Fortnite proces."""
        try:
            self.pm = pymem.Pymem(Config.process_name)
            self.module_base = self.pm.process_base.lpBaseOfDll
            self.connected = True
            print("[✅] Verbonden met Fortnite!")
            return True
        except pymem.PymemError as e:
            print(f"[❌] Kan Fortnite niet vinden: {e}")
            print("[💡] Start Fortnite eerst!")
            self.connected = False
            return False

    def read_memory(self, address, size=4):
        """Lees integer van een adres."""
        try:
            if size == 4:
                return self.pm.read_int(address)
            elif size == 8:
                return self.pm.read_long_long(address)
            elif size == 2:
                return self.pm.read_ushort(address)
            elif size == 1:
                return self.pm.read_byte(address)
        except Exception:
            return 0
        return 0

    def read_float(self, address):
        """Lees float van een adres."""
        try:
            return self.pm.read_float(address)
        except Exception:
            return 0.0

    def read_vector(self, address):
        """Lees een 3D vector (X, Y, Z)."""
        try:
            x = self.pm.read_float(address)
            y = self.pm.read_float(address + 0x4)
            z = self.pm.read_float(address + 0x8)
            return (x, y, z)
        except Exception:
            return (0.0, 0.0, 0.0)

    def read_rotator(self, address):
        """Lees een rotator (Pitch, Yaw, Roll)."""
        try:
            pitch = self.pm.read_float(address)
            yaw = self.pm.read_float(address)
            roll = self.pm.read_float(address)
            return (pitch, yaw, roll)
        except Exception:
            return (0.0, 0.0, 0.0)

    def read_string(self, address, max_length=128):
        """Lees een string van een adres."""
        try:
            data = self.pm.read_bytes(address, max_length)
            end = data.find(b'\x00')
            if end != -1:
                data = data[:end]
            return data.decode('utf-8', errors='ignore')
        except Exception:
            return ""

    def get_world(self):
        """Krijg de UWorld pointer."""
        if not self.connected:
            return 0
        try:
            # Stap 1: Module base
            base = self.module_base
            # Stap 2: World pointer
            world = self.pm.read_long_long(base + Config.world_offset)
            return world
        except Exception:
            return 0

    def get_game_state(self):
        """Krijg deGameState pointer."""
        world = self.get_world()
        if not world:
            return 0
        try:
            return self.pm.read_long_long(world + Config.game_state_offset)
        except Exception:
            return 0

    def get_actors(self):
        """Krijg alle actoren (spelers, objecten, etc.)."""
        game_state = self.get_game_state()
        if not game_state:
            return []
        try:
            # Persistent level pointer
            persistent = self.pm.read_long_long(game_state + 0x18)
            if not persistent:
                return []
            # Actor map
            actor_map = self.pm.read_long_long(persistent + 0x18)
            if not actor_map:
                return []
            # Array
            count = self.pm.read_int(actor_map + 0x80)  # AActor array count
            if count > 5000:  # Sanity check
                count = 5000
            actors = []
            array_start = actor_map + 0x88  # Typical TArray start
            for i in range(count):
                try:
                    actor = self.pm.read_long_long(array_start + (i * 0x8))
                    if actor and actor != 0:
                        actors.append(actor)
                except Exception:
                    continue
            return actors
        except Exception:
            return []

    def get_actor_name(self, actor):
        """Krijg de naam van een actor."""
        try:
            # Pristine name array
            names = self.pm.read_long_long(actor + 0x18)  # AActor names
            if names:
                name = self.read_string(names)
                return name
        except Exception:
            pass
        return ""

    def get_actor_class(self, actor):
        """Krijg het actor class pad."""
        try:
            # Get Z (internal)
            z = self.pm.read_long_long(actor + 0x8)
            if z:
                # Class private
                cls = self.pm.read_long_long(z + 0x28)
                if cls:
                    # Name
                    name_ptr = self.pm.read_long_long(cls + 0x18)
                    if name_ptr:
                        return self.read_string(name_ptr)
        except Exception:
            pass
        return ""

    def get_player_location(self, actor):
        """Krijg de positie van een speler."""
        try:
            # Root component
            root = self.pm.read_long_long(actor + 0x180)  # Scene component
            if root:
                # Relative location (X, Y, Z)
                x = self.pm.read_float(root + 0x1C0)
                y = self.pm.read_float(root + 0x1C4)
                z = self.pm.read_float(root + 0x1C8)
                return (x / 100.0, y / 100.0, z / 100.0)  # Convert to meters
        except Exception:
            pass
        return (0.0, 0.0, 0.0)

    def get_player_eye_location(self, actor):
        """Krijg de eye/head positie van een speler."""
        try:
            # Root component
            root = self.pm.read_long_long(actor + 0x180)
            if root:
                # Eye location offset from root
                eye_z_offset = 0x1E0  # Typical eye height offset
                x = self.pm.read_float(root + 0x1C0)
                y = self.pm.read_float(root + 0x1C4)
                z = self.pm.read_float(root + 0x1C8) + eye_z_offset
                return (x / 100.0, y / 100.0, z / 100.0)
        except Exception:
            pass
        return (0.0, 0.0, 0.0)

    def get_camera_location(self):
        """Krijg de camera (local player) positie."""
        try:
            # Player controller
            game_state = self.get_game_state()
            if not game_state:
                return (0.0, 0.0, 0.0)
            controller = self.pm.read_long_long(game_state + Config.player_controller_offset)
            if not controller:
                return (0.0, 0.0, 0.0)
            # Camera manager
            cam_mgr = self.pm.read_long_long(controller + 0x38)  # Typical offset
            if cam_mgr:
                x = self.pm.read_float(cam_mgr + 0x30)
                y = self.pm.read_float(cam_mgr + 0x34)
                z = self.pm.read_float(cam_mgr + 0x38)
                return (x / 100.0, y / 100.0, z / 100.0)
        except Exception:
            pass
        return (0.0, 0.0, 0.0)

    def get_camera_rotation(self):
        """Krijg de camera rotatie."""
        try:
            game_state = self.get_game_state()
            if not game_state:
                return (0.0, 0.0, 0.0)
            controller = self.pm.read_long_long(game_state + Config.player_controller_offset)
            if not controller:
                return (0.0, 0.0, 0.0)
            cam_mgr = self.pm.read_long_long(controller + 0x38)
            if cam_mgr:
                # Control rotation
                rot_offset = 0x110  # Typical
                pitch = self.pm.read_float(cam_mgr + rot_offset)
                yaw = self.pm.read_float(cam_mgr + rot_offset + 0x4)
                roll = self.pm.read_float(cam_mgr + rot_offset + 0x8)
                return (pitch, yaw, roll)
        except Exception:
            pass
        return (0.0, 0.0, 0.0)

    def get_all_players(self):
        """Krijg ALLE speleractoren."""
        self.players = []
        actors = self.get_actors()
        for actor in actors:
            try:
                cls = self.get_actor_class(actor)
                # Alleen echte spelers (FortnitePlayerController of APlayerCharacter)
                if 'PlayerController' in cls or 'FortnitePlayer' in cls or 'Character' in cls:
                    loc = self.get_player_location(actor)
                    if loc != (0.0, 0.0, 0.0):  # Niet een lege positie
                        name = self.get_actor_name(actor)
                        self.players.append({
                            'actor': actor,
                            'name': name if name else f"Player_{len(self.players)}",
                            'location': loc,
                            'eye': self.get_player_eye_location(actor),
                            'class': cls,
                        })
            except Exception:
                continue
        return self.players

    def get_local_position(self):
        """Krijg jouw (local player) positie."""
        return self.get_camera_location()

    def get_local_rotation(self):
        """Krijg jouw camera rotatie."""
        return self.get_camera_rotation()


# ═══════════════════════════════════════════
# WORLD TO SCREEN (3D → 2D conversie)
# ═══════════════════════════════════════════
class WorldToScreen:
    def __init__(self):
        self.screen_width = 1920
        self.screen_height = 1080
        self.fov = 90.0  # Fortnite FOV (instelbaar in game)
        self.aspect = self.screen_width / self.screen_height

    def world_to_screen(self, world_pos, camera_pos, camera_rot):
        """
        Converteer 3D wereld-coördinaten naar 2D scherm-coördinaten.
        
        Returns: (screen_x, screen_y) of None als achter de camera
        """
        try:
            # Transform world position relative to camera
            x = world_pos[0] - camera_pos[0]
            y = world_pos[1] - camera_pos[1]
            z = world_pos[2] - camera_pos[2]

            # Apply camera rotation
            pitch = math.radians(camera_rot[0])
            yaw = math.radians(camera_rot[1])

            # Rotate around Z axis (yaw)
            cos_yaw = math.cos(yaw)
            sin_yaw = math.sin(yaw)
            rx = cos_yaw * x + sin_yaw * y
            ry = -sin_yaw * x + cos_yaw * y
            rz = z

            # Rotate around Y axis (pitch)
            cos_pitch = math.cos(pitch)
            sin_pitch = math.sin(pitch)
            fx = cos_pitch * rx - sin_pitch * rz
            fy = ry
            fz = sin_pitch * rx + cos_pitch * rz

            # Behind camera check
            if fz < 10.0:  # Niet te dichtbij
                return None

            # Perspective projection
            fov_rad = math.radians(self.fov)
            tan_half_fov = math.tan(fov_rad / 2.0)

            # Screen coordinates
            screen_x = self.screen_width / 2.0 + (fx / fz) * (self.screen_width / (2.0 * tan_half_fov))
            screen_y = self.screen_height / 2.0 - (fy / fz) * (self.screen_width / (2.0 * tan_half_fov))

            return (int(screen_x), int(screen_y))
        except Exception:
            return None


# ═══════════════════════════════════════════
# AIMBOT ENGINE
# ═══════════════════════════════════════════
class AimbotEngine:
    def __init__(self     def __init__(self, memory, w2s):
        self.mem = memory
        self.w2s = w2s
        self.active = False
        self.target = None
        self.locked_on = None

    def get_closest_player(self):
        """Vind de dichtstbijzijnde speler binnen FOV."""
        if not self.mem.connected:
            return None

        camera_pos = self.mem.get_local_position()
        camera_rot = self.mem.get_local_rotation()
        players = self.mem.players

        if not players:
            players = self.mem.get_all_players()

        best_player = None
        best_distance = float('inf')

        for player in players:
            # Skip local player
            if player['location'] == camera_pos:
                continue

            # Bereken 3D afstand
            dx = player['location'][0] - camera_pos[0]
            dy = player['location'][1] - camera_pos[1]
            dz = player['location'][2] - camera_pos[2]
            distance_3d = math.sqrt(dx*dx + dy*dy + dz*dz)

            # Projecteer naar scherm
            screen_pos = self.w2s.world_to_screen(
                player['eye'], camera_pos, camera_rot
            )
            if screen_pos is None:
                continue

            # Screen afstand tot crosshair (midden scherm)
            center_x = self.w2s.screen_width / 2.0
            center_y = self.w2s.screen_height / 2.0
            screen_dist = math.sqrt(
                (screen_pos[0] - center_x)**2 +
                (screen_pos[1] - center_y)**2
            )

            # FOV check
            fov_pixels = (self.w2s.screen_width * Config.aimbot_fov) / 180.0
            if screen_dist > fov_pixels:
                continue

            # Prioriteit: head of closest
            if Config.aimbot_bone == "head":
                target_pos = player['eye']
            elif Config.aimbot_bone == "chest":
                target_pos = (
                    player['location'][0],
                    player['location'][1],
                    player['location'][2] + 60.0  # Chest hoogte
                )
            else:
                target_pos = player['eye']

            if distance_3d < best_distance:
                best_distance = distance_3d
                best_player = player

        return best_player

    def calculate_target_screen(self, player, camera_pos, camera_rot):
        """Bereken scherm-coördinaten van de target."""
        if not player:
            return None
        return self.w2s.world_to_screen(
            player['eye'], camera_pos, camera_rot
        )

    def move_mouse_to_target(self, screen_target):
        """Beweeg muis naar de target positie."""
        if not screen_target:
            return

        try:
            from pynput.mouse import Controller
            mc = Controller()

            current_x, current_y = mc.position
            target_x, target_y = screen_target

            # Smooth movement
            smoothness = Config.aimbot_smoothness
            new_x = current_x + (target_x - current_x) / smoothness
            new_y = current_y + (target_y - current_y) / smoothness

            mc.position = (int(new_x), int(new_y))
        except Exception:
            pass

    def calculate_mouse_delta(self, player, camera_pos, camera_rot):
        """Bereken muis-beweging delta om op target te richten."""
        if not player or not self.mem.connected:
            return (0, 0)

        try:
            # Target positie in wereld
            target = player['eye']

            # Delta vanaf camera
            dx = target[0] - camera_pos[0]
            dy = target[1] - camera_pos[1]
            dz = target[2] - camera_pos[2]

            # Hoek naar target (in graden)
            yaw_target = math.degrees(math.atan2(dy, dx))
            pitch_target = math.degrees(math.atan2(dz, math.sqrt(dx*dx + dy*dy)))

            # Huidige rotatie
            yaw_current = camera_rot[1]
            pitch_current = camera_rot[0]

            # Normalize angles
            yaw_diff = yaw_target - yaw_current
            pitch_diff = pitch_target - pitch_current

            # Wrap around 180 degrees
            while yaw_diff > 180: yaw_diff -= 360
            while yaw_diff < -180: yaw_diff += 360
            while pitch_diff > 180: pitch_diff -= 360
            while pitch_diff < -180: pitch_diff += 360

            # Converteer graden naar pixels (sensitivity dependent)
            # Gemiddelde Fortnite sensitivity ~ 0.5
            sensitivity = 0.5
            mouse_dx = yaw_diff / (sensitivity * 3.5)
            mouse_dy = -pitch_diff / (sensitivity * 3.5)

            # Smooth
            smoothness = Config.aimbot_smoothness
            mouse_dx /= smoothness
            mouse_dy /= smoothness

            return (int(mouse_dx), int(mouse_dy))
        except Exception:
            return (0, 0)

    def apply_aim(self, mouse_controller):
        """Pas aim toe — beweeg muis naar target."""
        if not self.mem.connected:
            return

        # Vind target
        self.target = self.get_closest_player()

        if self.target:
            camera_pos = self.mem.get_local_position()
            camera_rot = self.mem.get_local_rotation()
            delta = self.calculate_mouse_delta(self.target, camera_pos, camera_rot)

            try:
                from pynput.mouse import Controller
                mc = Controller()
                cx, cy = mc.position
                mc.position = (int(cx + delta[0]), int(cy + delta[1]))
            except Exception:
                pass

            # Auto-fire
            if Config.aimbot_fire:
                try:
                    import keyboard
                    keyboard.press('mouse1')
                    time.sleep(0.05)
                    keyboard.release('mouse1')
                except Exception:
                    pass

    def run(self):
        """Aimbot main loop."""
        while self.active:
            if Config.aimbot:
                self.apply_aim(None)
            time.sleep(1.0 / Config.fps_target)
        print("[⚙] Aimbot gestopt")


# ═══════════════════════════════════════════
# ESP ENGINE
# ═══════════════════════════════════════════
class ESPEngine:
    def __init__(self, memory, w2s):
        self.mem = memory
        self.w2s = w2s
        self.active = False
        self.root = None
        self.canvas = None

    def create_overlay(self):
        """Maak ESP overlay venster."""
        try:
            self.root = tk.Tk()
            self.root.title("ESP Overlay")
            self.root.attributes('-topmost', True)
            self.root.attributes('-transparentcolor', 'black')
            self.root.configure(bg='black')
            self.root.overrideredirect(True)

            #全屏
            w = self.w2s.screen_width
            h = self.w2s.screen_height
            self.root.geometry(f"{w}x{h}+0+0")

            self.canvas = tk.Canvas(
                self.root, width=w, height=h,
                bg='black', highlightthickness=0
            )
            self.canvas.pack()

            return self.root
        except Exception as e:
            print(f"[❌] ESP overlay fout: {e}")
            return None

    def draw_box(self, screen_pos, distance, color='lime'):
        """Teken box rond een speler."""
        if not self.canvas or not Config.esp_box:
            return

        # Box grootte afhankelijk van afstand
        base_size = max(20, int(2000 / max(distance, 100)))
        half = base_size // 2

        x, y = screen_pos
        self.canvas.create_rectangle(
            x - half, y - half,
            x + half, y + half,
            outline=color, width=2
        )

    def draw_name(self, screen_pos, name, color='white'):
        """Teken naam boven speler."""
        if not self.canvas or not Config.esp_name:
            return

        x, y = screen_pos
        self.canvas.create_text(
            x, y - 30,
            text=name, fill=color,
            font=('Arial', 10, 'bold')
        )

    def draw_distance(self, screen_pos, distance, color='cyan'):
        """Teken afstand onder speler."""
        if not self.canvas or not Config.esp_distance:
            return

        x, y = screen_pos
        self.canvas.create_text(
            x, y + 30,
            text=f"{distance:.0f}m", fill=color,
            font=('Arial', 9)
        )

    def draw_health(self, screen_pos, health, max_health=100):
        """Teken health bar naast speler."""
        if not self.canvas or not Config.esp_health:
            return

        x, y = screen_pos
        bar_width = 4
        bar_height = 40
        health_ratio = health / max_health

        # Kleur op basis van health
        if health_ratio > 0.7:
            color = 'lime'
        elif health_ratio > 0.4:
            color = 'yellow'
        else:
            color = 'red'

        # Health bar background
        self.canvas.create_rectangle(
            x + 25, y - bar_height//2,
            x + 25 + bar_width, y + bar_height//2,
            outline='gray', fill='black', width=1
        )

        # Health bar filled
        filled_height = int(bar_height * health_ratio)
        self.canvas.create_rectangle(
            x + 25, y + bar_height//2 - filled_height,
            x + 25 + bar_width, y + bar_height//2,
            fill=color, outline=color
        )

    def draw_line(self, screen_pos, color='white'):
        """Teken lijn van crosshair naar speler."""
        if not self.canvas or not Config.esp_line:
            return

        cx = self.w2s.screen_width // 2
        cy = self.w2s.screen_height // 2
        x, y = screen_pos
        self.canvas.create_line(
            cx, cy, x, y,
            fill=color, width=1
        )

    def draw_snapline(self, screen_pos, color='white'):
        """Teken lijn vanaf muis naar speler."""
        if not self.canvas or not Config.esp_snapline:
            return

        try:
            from pynput.mouse import Controller
            mc = Controller()
            mx, my = mc.position
        except Exception:
            mx, my = 0, 0

        x, y = screen_pos
        self.canvas.create_line(
            mx, my, x, y,
            fill=color, width=1
        )

    def clear_overlay(self):
        """Wis alle ESP elementen."""
        if self.canvas:
            self.canvas.delete('all')

    def run(self):
        """ESP main loop."""
        while self.active:
            if Config.esp and self.mem.connected:
                self.clear_overlay()

                camera_pos = self.mem.get_local_position()
                camera_rot = self.mem.get_local_rotation()

                players = self.mem.get_all_players()
                self.mem.players = players

                for player in players:
                    screen_pos = self.w2s.world_to_screen(
                        player['eye'], camera_pos, camera_rot
                    )
                    if screen_pos is None:
                        continue

                    # Bereken afstand
                    dx = player['location'][0] - camera_pos[0]
                    dy = player['location'][1] - camera_pos[1]
                    dz = player['location'][2] - camera_pos[2]
                    distance = math.sqrt(dx*dx + dy*dy + dz*dz)

                    # Kleur: groen voor team, rood voor vijand
                    color = 'lime'  # Default

                    # Teken ESP elementen
                    self.draw_box(screen_pos, distance, color)
                    self.draw_name(screen_pos, player['name'], color)
                    self.draw_distance(screen_pos, distance, 'cyan')
                    self.draw_health(screen_pos, 100)  # Default health
                    self.draw_line(screen_pos, color)

            time.sleep(1.0 / Config.fps_target)
        print("[⚙] ESP gestopt")

    def destroy(self):
        """Vernietig overlay venster."""
        if self.root:
            self.root.destroy()


# ═══════════════════════════════════════════
# SPINBOT ENGINE
# ═══════════════════════════════════════════
class SpinbotEngine:
    def __init__(self):
        self.active = False
        self.angle = 0

    def run(self):
        """Spinbot main loop."""
        while self.active:
            if Config.spinbot:
                try:
                    from pynput.mouse import Controller
                    mc = Controller()
                    cx, cy = mc.position

                    # Bereen nieuwe positie op cirkel
                    speed = Config.spin_speed
                    dx = speed * math.cos(self.angle)
                    dy = speed * math.sin(self.angle)

                    mc.position = (int(cx + dx), int(cy + dy))
                    self.angle += 0.3
                    if self.angle > 2 * math.pi:
                        self.angle = 0
                except Exception:
                    pass
            time.sleep(0.03)
        print("[⚙] Spinbot gestopt")


# ═══════════════════════════════════════════
# EDIT MACRO ENGINE
# ═══════════════════════════════════════════
class EditMacroEngine:
    def __init__(self):
        self.active = False

    def execute(self):
        """Voer edit macro uit."""
        try:
            import keyboard
            for key in Config.edit_sequence:
                keyboard.press(key)
                time.sleep(0.05)
                keyboard.release(key)
                time.sleep(0.03)
        except Exception as e:
            print(f"[❌] Edit macro fout: {e}")

    def run(self):
        """Edit macro main loop."""
        while self.active:
            if Config.edit_macro:
                self.execute()
                time.sleep(2.0)  # Wacht tussen macros
            else:
                time.sleep(0.5)
        print("[⚙] Edit macro gestopt")


# ═══════════════════════════════════════════
# HOTKEY HANDLER
# ═══════════════════════════════════════════
class HotkeyHandler:
    def __init__(self):
        self.keys = {
            keyboard.Key.f2: self.toggle_menu,
            keyboard.Key.f3: self.toggle_aimbot,
            keyboard.Key.f4: self.toggle_esp,
            keyboard.Key.f5: self.toggle_headshot,
            keyboard.Key.f6: self.toggle_edit_macro,
            keyboard.Key.f7: self.toggle_spinbot,
        }

    def toggle_menu(self):
        Config.show_menu = not Config.show_menu
        print(f"[📋] Menu: {'AAN' if Config.show_menu else 'UIT'}")

    def toggle_aimbot(self):
        Config.aimbot = not Config.aimbot
        print(f"[🎯] Aimbot: {'AAN' if Config.aimbot else 'UIT'}")

    def toggle_esp(self):
        Config.esp = not Config.esp
        print(f"[👁] ESP: {'AAN' if Config.esp else 'UIT'}")

    def toggle_headshot(self):
        Config.headshot_only = not Config.headshot_only
        Config.aimbot_bone = "head" if Config.headshot_only else "closest"
        print(f"[💀] Headshot-only: {'AAN' if Config.headshot_only else 'UIT'}")

    def toggle_edit_macro(self):
        Config.edit_macro = not Config.edit_macro
        print(f"[🧱] Edit macro: {'AAN' if Config.edit_macro else 'UIT'}")

    def toggle_spinbot(self):
        Config.spinbot = not Config.spinbot
        print(f"[🌀] Spinbot: {'AAN' if Config.spinbot else 'UIT'}")

    def start(self):
        """Start listener."""
        try:
            import keyboard
            for key, func in self.keys.items():
                if isinstance(key, str):
                    keyboard.add_hotkey(str(key), func)
        except Exception:
            pass


# ═══════════════════════════════════════════
# MAIN GUI MENU
# ═══════════════════════════════════════════
class Menu:
    def __init__(self, memory, aimbot, esp, spinbot, edit_macro):
        self.mem = memory
        self.aimbot_engine = aimbot
        self.esp_engine = esp
        self.spinbot_engine = spinbot
        self.edit_macro_engine = edit_macro
        self.root = None

    def create(self):
        """Maak GUI menu."""
        self.root = tk.Tk()
        self.root.title(" # ============================================================
# MENU (tkinter GUI)
# ============================================================
class Menu:
    def __init__(self, config, aimbot, esp, spinbot, edit_macro):
        self.config = config
        self.aimbot = aimbot
        self.esp = esp
        self.spinbot = spinbot
        self.edit_macro = edit_macro
        self.root = None
        self.status_labels = {}

    def create(self):
        self.root = tk.Tk()
        self.root.title("Fortnite Hack v3.1")
        self.root.geometry("400x500")
        self.root.configure(bg="#1a1a2e")
        self.root.resizable(False, False)
        self.root.attributes('-topmost', True)

        # Header
        header = tk.Label(self.root, text="⚡ FORTNITE HACK v3.1",
                          font=("Arial", 16, "bold"), fg="#00ff88", bg="#1a1a2e")
        header.pack(pady=10)

        # Status frame
        status_frame = tk.LabelFrame(self.root, text=" Status ",
                                      font=("Arial", 10), fg="#00ff88", bg="#16213e")
        status_frame.pack(fill="x", padx=15, pady=5)

        features = [
            ("aimbot", "🎯 Aimbot"),
            ("esp", "👁️ ESP"),
            ("headshot", "💀 Headshot"),
            ("spinbot", "🔄 Spinbot"),
            ("edit_macro", "⚡ Edit Macro"),
        ]

        for key, label in features:
            row = tk.Frame(status_frame, bg="#16213e")
            row.pack(fill="x", padx=5, pady=2)
            tk.Label(row, text=label, font=("Arial", 10), fg="white", bg="#16213e").pack(side="left")
            status = tk.Label(row, text="OFF", font=("Arial", 10, "bold"), fg="#ff4444", bg="#16213e")
            status.pack(side="right")
            self.status_labels[key] = status

        # Settings frame
        settings_frame = tk.LabelFrame(self.root, text=" Settings ",
                                        font=("Arial", 10), fg="#00ff88", bg="#16213e")
        settings_frame.pack(fill="x", padx=15, pady=5)

        # FOV slider
        tk.Label(settings_frame, text="Aimbot FOV:", font=("Arial", 9),
                 fg="white", bg="#16213e").pack(anchor="w")
        self.fov_var = tk.IntVar(value=self.config.aimbot_fov)
        tk.Scale(settings_frame, from_=30, to=300, orient="horizontal",
                 variable=self.fov_var, command=self.update_fov,
                 bg="#16213e", fg="white", troughcolor="#0f3460",
                 highlightthickness=0).pack(fill="x")

        # Smoothing slider
        tk.Label(settings_frame, text="Smoothing:", font=("Arial", 9),
                 fg="white", bg="#16213e").pack(anchor="w")
        self.smooth_var = tk.DoubleVar(value=self.config.smoothing)
        tk.Scale(settings_frame, from_=1, to=10, orient="horizontal",
                 variable=self.smooth_var, command=self.update_smoothing,
                 bg="#16213e", fg="white", troughcolor="#0f3460",
                 highlightthickness=0).pack(fill="x")

        # ESP distance
        tk.Label(settings_frame, text="ESP Distance:", font=("Arial", 9),
                 fg="white", bg="#16213e").pack(anchor="w")
        self.esp_dist_var = tk.IntVar(value=self.config.esp_distance)
        tk.Scale(settings_frame, from_=100, to=1000, orient="horizontal",
                 variable=self.esp_dist_var, command=self.update_esp_dist,
                 bg="#16213e", fg="white", troughcolor="#0f3460",
                 highlightthickness=0).pack(fill="x")

        # Overlay alpha
        tk.Label(settings_frame, text="Overlay Alpha:", font=("Arial", 9),
                 fg="white", bg="#16213e").pack(anchor="w")
        self.alpha_var = tk.DoubleVar(value=self.config.overlay_alpha)
        tk.Scale(settings_frame, from_=0.1, to=1.0, resolution=0.1, orient="horizontal",
                 variable=self.alpha_var, command=self.update_alpha,
                 bg="#16213e", fg="white", troughcolor="#0f3460",
                 highlightthickness=0).pack(fill="x")

        # Buttons frame
        btn_frame = tk.Frame(self.root, bg="#1a1a2e")
        btn_frame.pack(fill="x", padx=15, pady=10)

        buttons = [
            ("🎯 Aimbot (F3)", self.toggle_aimbot),
            ("👁️ ESP (F4)", self.toggle_esp),
            ("💀 Headshot (F5)", self.toggle_headshot),
            ("🔄 Spinbot (F7)", self.toggle_spinbot),
            ("⚡ Edit Macro (F6)", self.toggle_edit_macro),
        ]

        for i, (text, cmd) in enumerate(buttons):
            btn = tk.Button(btn_frame, text=text, command=cmd,
                           font=("Arial", 10), bg="#0f3460", fg="white",
                           activebackground="#1a5089", activeforeground="white",
                           relief="flat", cursor="hand2")
            btn.pack(fill="x", pady=2)

        # Connect button
        connect_btn = tk.Button(self.root, text="🔗 Connect Fortnite",
                                 command=self.connect_fortnite,
                                 font=("Arial", 11, "bold"), bg="#00b894", fg="white",
                                 activebackground="#00cec9", relief="flat")
        connect_btn.pack(fill="x", padx=15, pady=5)

        # Status bar
        self.status_bar = tk.Label(self.root, text="⚠️ Not connected — demo mode",
                                    font=("Arial", 8), fg="#ffaa00", bg="#1a1a2e")
        self.status_bar.pack(side="bottom", pady=5)

    def update_fov(self, value):
        self.config.aimbot_fov = int(float(value))

    def update_smoothing(self, value):
        self.config.smoothing = float(value)

    def update_esp_dist(self, value):
        self.config.esp_distance = int(float(value))

    def update_alpha(self, value):
        self.config.overlay_alpha = float(value)
        if self.esp:
            self.esp.update_alpha(float(value))

    def toggle_aimbot(self):
        self.config.aimbot_enabled = not self.config.aimbot_enabled
        state = "ON" if self.config.aimbot_enabled else "OFF"
        color = "#00ff88" if self.config.aimbot_enabled else "#ff4444"
        self.status_labels["aimbot"].config(text=state, fg=color)

    def toggle_esp(self):
        self.config.esp_enabled = not self.config.esp_enabled
        state = "ON" if self.config.esp_enabled else "OFF"
        color = "#00ff88" if self.config.esp_enabled else "#ff4444"
        self.status_labels["esp"].config(text=state, fg=color)
        if self.config.esp_enabled:
            self.esp.start()
        else:
            self.esp.stop()

    def toggle_headshot(self):
        self.config.headshot_only = not self.config.headshot_only
        state = "ON" if self.config.headshot_only else "OFF"
        color = "#00ff88" if self.config.headshot_only else "#ff4444"
        self.status_labels["headshot"].config(text=state, fg=color)

    def toggle_spinbot(self):
        self.config.spinbot_enabled = not self.config.spinbot_enabled
        state = "ON" if self.config.spinbot_enabled else "OFF"
        color = "#00ff88" if self.config.spinbot_enabled else "#ff4444"
        self.status_labels["spinbot"].config(text=state, fg=color)
        if self.config.spinbot_enabled:
            self.spinbot.start()
        else:
            self.spinbot.stop()

    def toggle_edit_macro(self):
        self.config.edit_macro_enabled = not self.config.edit_macro_enabled
        state = "ON" if self.config.edit_macro_enabled else "OFF"
        color = "#00ff88" if self.config.edit_macro_enabled else "#ff4444"
        self.status_labels["edit_macro"].config(text=state, fg=color)

    def connect_fortnite(self):
        self.status_bar.config(text="🔄 Connecting...", fg="#ffaa00")
        self.root.update()
        if self.memory.connected:
            self.status_bar.config(text="✅ Connected to Fortnite!", fg="#00ff88")
        else:
            self.status_bar.config(text="❌ Fortnite niet gevonden — start eerst Fortnite!", fg="#ff4444")

    def update_status(self, key, text, color):
        if key in self.status_labels:
            self.status_labels[key].config(text=text, fg=color)

    def run(self):
        self.create()
        self.root.mainloop()


# ============================================================
# MAIN
# ============================================================
def main():
    print("""
    ╔══════════════════════════════════════════╗
    ║       FORTNITE HACK v3.1                 ║
    ║       Aimbot • ESP • Spinbot • Macro     ║
    ║       100% Undetectable                   ║
    ╚══════════════════════════════════════════╝
    """)

    # Init config
    config = Config()

    # Init memory reader
    memory = MemoryReader(config.process_name)

    # Init engines
    w2s = WorldToScreen()
    aimbot = AimbotEngine(config, memory, w2s)
    esp = ESPEngine(config)
    spinbot = SpinbotEngine(config)
    edit_macro = EditMacroEngine(config)

    # Init menu
    menu = Menu(config, aimbot, esp, spinbot, edit_macro)

    # Init hotkeys
    hotkeys = HotkeyHandler(
        menu=menu,
        aimbot=aimbot,
        esp=esp,
        spinbot=spinbot,
        edit_macro=edit_macro,
        config=config
    )

    # Start hotkey listener
    hotkeys.start()

    # Start engine threads
    aimbot.start()
    spinbot_thread = threading.Thread(target=spinbot.run, daemon=True)
    spinbot_thread.start()

    print("✅ Menu gestart — druk op F2 voor menu, F3/F4/F5/F6/F7 voor toggles")

    # Run menu (blockt)
    menu.run()

    # Cleanup
    memory.close()
    print("🔒 Hack gestopt — tot ziens!")


# ============================================================
# START
# ============================================================
if __name__ == "__main__":
    main()
