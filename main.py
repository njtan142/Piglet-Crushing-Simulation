import pygame
import random
import math
import json
import os
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional

# Settings file path
SETTINGS_FILE = "sow_settings.json"

# Initialize Pygame
pygame.init()

# Screen dimensions
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
PIGPEN_MARGIN = 50
CONTROL_PANEL_HEIGHT = 150

# Pigpen size: 4 square meters = 2m x 2m square
# Using 200 pixels per meter for visualization
PIXELS_PER_METER = 200
PIGPEN_SIZE = 2 * PIXELS_PER_METER  # 2 meters = 400 pixels

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BROWN = (139, 69, 19)
LIGHT_BROWN = (205, 133, 63)
PINK = (255, 182, 193)
DARK_PINK = (255, 105, 180)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
BLUE = (0, 100, 255)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)
STRAW_COLOR = (218, 165, 32)
PANEL_BG = (45, 45, 55)  # Dark panel background
PANEL_SECTION = (60, 60, 70)  # Section background
ACCENT_GREEN = (76, 175, 80)  # Green accent for play
ACCENT_RED = (244, 67, 54)  # Red accent for pause/stop
ACCENT_BLUE = (33, 150, 243)  # Blue accent
ACCENT_ORANGE = (255, 152, 0)  # Orange accent
TEXT_LIGHT = (240, 240, 240)  # Light text
TEXT_DIM = (160, 160, 160)  # Dimmed text

# Sow colors based on state
SOW_COLORS = {
    'standing': (180, 100, 80),   # Reddish brown
    'sitting': (160, 80, 60),     # Darker brown
    'lying': (140, 60, 40)        # Even darker brown
}

PIGLET_COLOR = (255, 200, 200)  # Light pink
CRUSHED_PIGLET_COLOR = (100, 70, 70)  # Dark grayish pink


class SowSettings:
    """Manages sow dimension multipliers with local save/load"""
    def __init__(self):
        # Default multipliers for each state
        self.standing_width = 0.6
        self.standing_height = 0.8
        self.sitting_size = 0.85
        self.lying_width = 1.4
        self.lying_height = 1.0
        self.load()
    
    def load(self):
        """Load settings from file if it exists"""
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'r') as f:
                    data = json.load(f)
                    self.standing_width = data.get('standing_width', self.standing_width)
                    self.standing_height = data.get('standing_height', self.standing_height)
                    self.sitting_size = data.get('sitting_size', self.sitting_size)
                    self.lying_width = data.get('lying_width', self.lying_width)
                    self.lying_height = data.get('lying_height', self.lying_height)
            except (json.JSONDecodeError, IOError):
                pass  # Use defaults if file is corrupted
    
    def save(self):
        """Save settings to file"""
        data = {
            'standing_width': self.standing_width,
            'standing_height': self.standing_height,
            'sitting_size': self.sitting_size,
            'lying_width': self.lying_width,
            'lying_height': self.lying_height
        }
        try:
            with open(SETTINGS_FILE, 'w') as f:
                json.dump(data, f, indent=2)
        except IOError:
            pass


# Global sow settings instance
sow_settings = SowSettings()


class Camera:
    """Handles pan and zoom for the simulation view"""
    def __init__(self, screen_width: int, screen_height: int):
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.zoom = 1.0
        self.min_zoom = 0.25
        self.max_zoom = 4.0
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.panning = False
        self.pan_start_x = 0
        self.pan_start_y = 0
        
    def world_to_screen(self, x: float, y: float) -> Tuple[float, float]:
        """Convert world coordinates to screen coordinates"""
        screen_x = (x + self.offset_x) * self.zoom + self.screen_width / 2 * (1 - self.zoom)
        screen_y = (y + self.offset_y) * self.zoom + self.screen_height / 2 * (1 - self.zoom)
        return screen_x, screen_y
    
    def screen_to_world(self, x: float, y: float) -> Tuple[float, float]:
        """Convert screen coordinates to world coordinates"""
        world_x = (x - self.screen_width / 2 * (1 - self.zoom)) / self.zoom - self.offset_x
        world_y = (y - self.screen_height / 2 * (1 - self.zoom)) / self.zoom - self.offset_y
        return world_x, world_y
    
    def handle_event(self, event: pygame.event.Event, control_panel_top: int) -> bool:
        """Handle pan and zoom events. Returns True if event was consumed."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            # Only pan in the simulation area (above control panel)
            if event.pos[1] < control_panel_top:
                if event.button == 2 or event.button == 3:  # Middle or right click
                    self.panning = True
                    self.pan_start_x = event.pos[0]
                    self.pan_start_y = event.pos[1]
                    return True
                elif event.button == 4:  # Scroll up - zoom in
                    self.zoom_at(event.pos[0], event.pos[1], 1.1)
                    return True
                elif event.button == 5:  # Scroll down - zoom out
                    self.zoom_at(event.pos[0], event.pos[1], 0.9)
                    return True
                    
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 2 or event.button == 3:
                self.panning = False
                return True
                
        elif event.type == pygame.MOUSEMOTION:
            if self.panning:
                dx = event.pos[0] - self.pan_start_x
                dy = event.pos[1] - self.pan_start_y
                self.offset_x += dx / self.zoom
                self.offset_y += dy / self.zoom
                self.pan_start_x = event.pos[0]
                self.pan_start_y = event.pos[1]
                return True
                
        elif event.type == pygame.MOUSEWHEEL:
            # Get mouse position for zoom center
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if mouse_y < control_panel_top:
                if event.y > 0:
                    self.zoom_at(mouse_x, mouse_y, 1.1)
                elif event.y < 0:
                    self.zoom_at(mouse_x, mouse_y, 0.9)
                return True
                
        return False
    
    def zoom_at(self, screen_x: float, screen_y: float, factor: float):
        """Zoom centered on a screen position"""
        # Get world position before zoom
        world_x, world_y = self.screen_to_world(screen_x, screen_y)
        
        # Apply zoom
        new_zoom = self.zoom * factor
        self.zoom = max(self.min_zoom, min(self.max_zoom, new_zoom))
        
        # Adjust offset to keep the point under mouse stationary
        new_world_x, new_world_y = self.screen_to_world(screen_x, screen_y)
        self.offset_x += new_world_x - world_x
        self.offset_y += new_world_y - world_y
    
    def reset(self):
        """Reset camera to default view"""
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.zoom = 1.0


class SowState(Enum):
    STANDING = 'standing'
    SITTING = 'sitting'
    LYING = 'lying'


@dataclass
class CrushingEvent:
    time: float
    piglet_id: int
    sow_id: int


@dataclass
class PigSnapshot:
    """Snapshot of a pig's state at a point in time"""
    pig_id: int
    x: float
    y: float
    width: float
    height: float
    collision_width: float
    collision_height: float
    state: Optional[str] = None  # Only for sows
    crushed: bool = False  # Only for piglets


@dataclass 
class HistoryFrame:
    """A single frame of simulation history"""
    time: float
    sow_snapshots: List[PigSnapshot]
    piglet_snapshots: List[PigSnapshot]


class Pig:
    def __init__(self, x: float, y: float, pig_id: int):
        self.id = pig_id
        self.x = x
        self.y = y
        self.vx = random.uniform(-50, 50)
        self.vy = random.uniform(-50, 50)
        self.direction_change_timer = random.uniform(1, 3)
        self.width = 60
        self.height = 40
        self.collision_width = 50
        self.collision_height = 30
        self.selected = False
        
    def get_collision_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.x - self.collision_width / 2,
            self.y - self.collision_height / 2,
            self.collision_width,
            self.collision_height
        )
    
    def update(self, dt: float, bounds: pygame.Rect):
        # Update direction timer
        self.direction_change_timer -= dt
        if self.direction_change_timer <= 0:
            self.vx = random.uniform(-50, 50)
            self.vy = random.uniform(-50, 50)
            self.direction_change_timer = random.uniform(1, 3)
        
        # Update position
        self.x += self.vx * dt
        self.y += self.vy * dt
        
        # Keep within bounds
        half_w = self.width / 2
        half_h = self.height / 2
        
        if self.x - half_w < bounds.left:
            self.x = bounds.left + half_w
            self.vx = abs(self.vx)
        elif self.x + half_w > bounds.right:
            self.x = bounds.right - half_w
            self.vx = -abs(self.vx)
            
        if self.y - half_h < bounds.top:
            self.y = bounds.top + half_h
            self.vy = abs(self.vy)
        elif self.y + half_h > bounds.bottom:
            self.y = bounds.bottom - half_h
            self.vy = -abs(self.vy)
    
    def contains_point(self, x: float, y: float) -> bool:
        # Check if point is inside the oval
        dx = (x - self.x) / (self.width / 2)
        dy = (y - self.y) / (self.height / 2)
        return dx * dx + dy * dy <= 1
    
    def get_snapshot(self) -> PigSnapshot:
        return PigSnapshot(
            pig_id=self.id,
            x=self.x,
            y=self.y,
            width=self.width,
            height=self.height,
            collision_width=self.collision_width,
            collision_height=self.collision_height
        )
    
    def apply_snapshot(self, snapshot: PigSnapshot):
        self.x = snapshot.x
        self.y = snapshot.y
        self.width = snapshot.width
        self.height = snapshot.height
        self.collision_width = snapshot.collision_width
        self.collision_height = snapshot.collision_height
    
    def draw(self, screen: pygame.Surface, color: Tuple[int, int, int], camera: 'Camera' = None):
        # Get screen coordinates
        if camera:
            screen_x, screen_y = camera.world_to_screen(self.x, self.y)
            scaled_width = self.width * camera.zoom
            scaled_height = self.height * camera.zoom
            scaled_coll_width = self.collision_width * camera.zoom
            scaled_coll_height = self.collision_height * camera.zoom
        else:
            screen_x, screen_y = self.x, self.y
            scaled_width = self.width
            scaled_height = self.height
            scaled_coll_width = self.collision_width
            scaled_coll_height = self.collision_height
        
        # Draw oval body
        rect = pygame.Rect(
            screen_x - scaled_width / 2,
            screen_y - scaled_height / 2,
            scaled_width,
            scaled_height
        )
        pygame.draw.ellipse(screen, color, rect)
        pygame.draw.ellipse(screen, BLACK, rect, 2)
        
        # Draw collision rect in green
        collision_rect = pygame.Rect(
            screen_x - scaled_coll_width / 2,
            screen_y - scaled_coll_height / 2,
            scaled_coll_width,
            scaled_coll_height
        )
        pygame.draw.rect(screen, GREEN, collision_rect, 2)
        
        # Draw selection indicator
        if self.selected:
            pygame.draw.ellipse(screen, YELLOW, rect, 4)


class Sow(Pig):
    def __init__(self, x: float, y: float, pig_id: int):
        super().__init__(x, y, pig_id)
        # Base dimensions
        self.base_width = 100
        self.base_height = 60
        self.width = self.base_width
        self.height = self.base_height
        self.collision_width = 90
        self.collision_height = 50
        self.state = SowState.STANDING
        self.state_change_timer = random.uniform(3, 8)
        self.previous_state = self.state
        self._update_dimensions()
        
    def _update_dimensions(self):
        """Update sow dimensions based on current state using global settings"""
        if self.state == SowState.STANDING:
            # Thinner oval with less radius (smaller overall)
            self.width = self.base_width * sow_settings.standing_width
            self.height = self.base_height * sow_settings.standing_height
            self.collision_width = self.width * 0.9
            self.collision_height = self.height * 0.85
        elif self.state == SowState.SITTING:
            # Circle with less radius (compact)
            size = min(self.base_width, self.base_height) * sow_settings.sitting_size
            self.width = size
            self.height = size
            self.collision_width = self.width * 0.9
            self.collision_height = self.height * 0.9
        elif self.state == SowState.LYING:
            # Larger oval with more radius (spread out)
            self.width = self.base_width * sow_settings.lying_width
            self.height = self.base_height * sow_settings.lying_height
            self.collision_width = self.width * 0.9
            self.collision_height = self.height * 0.85
        
    def update(self, dt: float, bounds: pygame.Rect):
        self.previous_state = self.state
        
        # Update state timer
        self.state_change_timer -= dt
        if self.state_change_timer <= 0:
            # Random state change
            states = list(SowState)
            self.state = random.choice(states)
            self.state_change_timer = random.uniform(3, 8)
            
            # Set speed based on state - only move when standing
            if self.state == SowState.STANDING:
                self.vx = random.uniform(-50, 50)
                self.vy = random.uniform(-50, 50)
            else:
                # Sow doesn't move when sitting or lying
                self.vx = 0
                self.vy = 0
            
            # Update dimensions based on new state
            self._update_dimensions()
        
        # Only update position if standing
        if self.state == SowState.STANDING:
            super().update(dt, bounds)
    
    def is_dangerous_transition(self) -> bool:
        """Check if sow just transitioned to a more dangerous state"""
        if self.previous_state == SowState.STANDING and self.state in [SowState.SITTING, SowState.LYING]:
            return True
        if self.previous_state == SowState.SITTING and self.state == SowState.LYING:
            return True
        return False
    
    def get_snapshot(self) -> PigSnapshot:
        snapshot = super().get_snapshot()
        snapshot.state = self.state.value
        return snapshot
    
    def apply_snapshot(self, snapshot: PigSnapshot):
        super().apply_snapshot(snapshot)
        if snapshot.state:
            self.state = SowState(snapshot.state)
    
    def draw(self, screen: pygame.Surface, color: Tuple[int, int, int] = None, camera: 'Camera' = None):
        if color is None:
            color = SOW_COLORS[self.state.value]
        super().draw(screen, color, camera)
        
        # Draw state indicator
        if camera:
            screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        else:
            screen_x, screen_y = self.x, self.y
        font = pygame.font.Font(None, max(12, int(20 * (camera.zoom if camera else 1))))
        text = font.render(self.state.value.upper(), True, WHITE)
        text_rect = text.get_rect(center=(screen_x, screen_y))
        screen.blit(text, text_rect)


class Piglet(Pig):
    def __init__(self, x: float, y: float, pig_id: int):
        super().__init__(x, y, pig_id)
        self.width = 40
        self.height = 25
        self.collision_width = 30
        self.collision_height = 20
        self.vx = random.uniform(-80, 80)
        self.vy = random.uniform(-80, 80)
        self.crushed = False
    
    def crush(self):
        """Mark piglet as crushed - stops movement and changes color"""
        self.crushed = True
        self.vx = 0
        self.vy = 0
    
    def get_snapshot(self) -> PigSnapshot:
        snapshot = super().get_snapshot()
        snapshot.crushed = self.crushed
        return snapshot
    
    def apply_snapshot(self, snapshot: PigSnapshot):
        super().apply_snapshot(snapshot)
        self.crushed = snapshot.crushed
    
    def update(self, dt: float, bounds: pygame.Rect):
        # Crushed piglets don't move
        if self.crushed:
            return
        super().update(dt, bounds)
        
    def draw(self, screen: pygame.Surface, color: Tuple[int, int, int] = None, camera: 'Camera' = None):
        if color is None:
            color = CRUSHED_PIGLET_COLOR if self.crushed else PIGLET_COLOR
        super().draw(screen, color, camera)


class Button:
    def __init__(self, x: int, y: int, width: int, height: int, text: str, color: Tuple[int, int, int] = GRAY, text_color: Tuple[int, int, int] = None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = tuple(min(c + 40, 255) for c in color)
        self.text_color = text_color if text_color else (WHITE if sum(color) < 400 else BLACK)
        self.is_hovered = False
        self.border_radius = 6
        
    def draw(self, screen: pygame.Surface):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=self.border_radius)
        if self.is_hovered:
            pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=self.border_radius)
        
        font = pygame.font.Font(None, 22)
        text = font.render(self.text, True, self.text_color)
        text_rect = text.get_rect(center=self.rect.center)
        screen.blit(text, text_rect)
        
    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class Slider:
    def __init__(self, x: int, y: int, width: int, height: int, min_val: float, max_val: float, initial: float, label: str, track_color: Tuple[int, int, int] = None, handle_color: Tuple[int, int, int] = None):
        self.rect = pygame.Rect(x, y, width, height)
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial
        self.label = label
        self.dragging = False
        self.track_color = track_color if track_color else (80, 80, 90)
        self.handle_color = handle_color if handle_color else ACCENT_BLUE
        
    def draw(self, screen: pygame.Surface, show_label: bool = True):
        # Draw label
        if show_label:
            font = pygame.font.Font(None, 18)
            text = font.render(f"{self.label}: {self.value:.2f}", True, TEXT_LIGHT)
            screen.blit(text, (self.rect.x, self.rect.y - 16))
        
        # Draw track background
        track_height = 6
        track_rect = pygame.Rect(self.rect.x, self.rect.y + self.rect.height // 2 - track_height // 2, self.rect.width, track_height)
        pygame.draw.rect(screen, self.track_color, track_rect, border_radius=3)
        
        # Draw filled portion
        normalized = (self.value - self.min_val) / (self.max_val - self.min_val)
        filled_width = int(normalized * self.rect.width)
        if filled_width > 0:
            filled_rect = pygame.Rect(self.rect.x, track_rect.y, filled_width, track_height)
            pygame.draw.rect(screen, self.handle_color, filled_rect, border_radius=3)
        
        # Draw handle
        handle_x = self.rect.x + normalized * self.rect.width
        handle_radius = 8
        pygame.draw.circle(screen, self.handle_color, (int(handle_x), self.rect.y + self.rect.height // 2), handle_radius)
        pygame.draw.circle(screen, WHITE, (int(handle_x), self.rect.y + self.rect.height // 2), handle_radius - 2)
        
    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.dragging = True
                self._update_value(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self._update_value(event.pos[0])
                return True
        return False
    
    def _update_value(self, mouse_x: int):
        normalized = (mouse_x - self.rect.x) / self.rect.width
        normalized = max(0, min(1, normalized))
        self.value = self.min_val + normalized * (self.max_val - self.min_val)


class ParameterEditor:
    def __init__(self):
        self.visible = False
        self.pig: Optional[Pig] = None
        self.rect = pygame.Rect(0, 0, 250, 200)
        self.sliders: List[Slider] = []
        
    def show(self, pig: Pig, screen_width: int, screen_height: int):
        self.visible = True
        self.pig = pig
        
        # Position the editor near the pig but within screen bounds
        self.rect.x = min(max(10, int(pig.x) + 50), screen_width - self.rect.width - 10)
        self.rect.y = min(max(10, int(pig.y) - 100), screen_height - CONTROL_PANEL_HEIGHT - self.rect.height - 10)
        
        # Create sliders for parameters
        self.sliders = [
            Slider(self.rect.x + 20, self.rect.y + 50, 200, 20, 20, 150, pig.width, "Width"),
            Slider(self.rect.x + 20, self.rect.y + 100, 200, 20, 15, 100, pig.height, "Height"),
            Slider(self.rect.x + 20, self.rect.y + 150, 200, 20, 10, 140, pig.collision_width, "Collision W"),
        ]
        
    def hide(self):
        self.visible = False
        self.pig = None
        
    def draw(self, screen: pygame.Surface):
        if not self.visible:
            return
            
        # Draw background
        pygame.draw.rect(screen, WHITE, self.rect)
        pygame.draw.rect(screen, BLACK, self.rect, 2)
        
        # Draw title
        font = pygame.font.Font(None, 24)
        title = "Sow Parameters" if isinstance(self.pig, Sow) else "Piglet Parameters"
        text = font.render(title, True, BLACK)
        screen.blit(text, (self.rect.x + 10, self.rect.y + 10))
        
        # Draw sliders
        for slider in self.sliders:
            slider.draw(screen)
            
    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.visible:
            return False
            
        for i, slider in enumerate(self.sliders):
            if slider.handle_event(event):
                # Update pig parameters
                if self.pig:
                    if i == 0:
                        self.pig.width = slider.value
                    elif i == 1:
                        self.pig.height = slider.value
                    elif i == 2:
                        self.pig.collision_width = slider.value
                        self.pig.collision_height = slider.value * (self.pig.height / self.pig.width)
                return True
                
        # Check for click outside to close
        if event.type == pygame.MOUSEBUTTONDOWN:
            if not self.rect.collidepoint(event.pos):
                self.hide()
                if self.pig:
                    self.pig.selected = False
                return True
                
        return False


class Simulation:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Sow & Piglet Crushing Simulation")
        self.clock = pygame.time.Clock()
        
        # Simulation state
        self.running = True
        self.paused = False
        self.speed = 1.0
        self.time = 0.0
        
        # Pigpen bounds - 4 square meters (2m x 2m), centered horizontally
        pigpen_x = (SCREEN_WIDTH - PIGPEN_SIZE) // 2
        pigpen_y = PIGPEN_MARGIN
        self.pigpen = pygame.Rect(
            pigpen_x,
            pigpen_y,
            PIGPEN_SIZE,
            PIGPEN_SIZE
        )
        
        # Create pigs
        self.sows: List[Sow] = []
        self.piglets: List[Piglet] = []
        self.next_id = 0
        
        # Create initial sows
        for i in range(2):
            x = random.randint(self.pigpen.left + 100, self.pigpen.right - 100)
            y = random.randint(self.pigpen.top + 100, self.pigpen.bottom - 100)
            self.sows.append(Sow(x, y, self.next_id))
            self.next_id += 1
            
        # Create initial piglets
        for i in range(6):
            x = random.randint(self.pigpen.left + 50, self.pigpen.right - 50)
            y = random.randint(self.pigpen.top + 50, self.pigpen.bottom - 50)
            self.piglets.append(Piglet(x, y, self.next_id))
            self.next_id += 1
        
        # Crushing events
        self.crushing_events: List[CrushingEvent] = []
        self.active_overlaps: set = set()  # Track current overlaps (piglet_id, sow_id)
        
        # UI elements - organized layout
        # Left section: Simulation controls
        self.play_button = Button(20, SCREEN_HEIGHT - 100, 90, 35, "Play", ACCENT_GREEN)
        self.add_piglet_button = Button(120, SCREEN_HEIGHT - 100, 90, 35, "+ Piglet", ACCENT_BLUE)
        self.add_sow_button = Button(220, SCREEN_HEIGHT - 100, 90, 35, "+ Sow", ACCENT_ORANGE)
        
        # Center section: Speed control
        self.speed_slider = Slider(340, SCREEN_HEIGHT - 85, 150, 20, 0.1, 3.0, 1.0, "Speed", handle_color=ACCENT_GREEN)
        
        # Right section: View controls  
        self.reset_view_button = Button(SCREEN_WIDTH - 110, SCREEN_HEIGHT - 100, 100, 35, "Reset View", PANEL_SECTION)
        
        self.parameter_editor = ParameterEditor()
        
        # Bottom row: Sow dimension sliders
        slider_y = SCREEN_HEIGHT - 35
        slider_width = 100
        slider_spacing = 115
        self.sow_sliders = [
            Slider(20, slider_y, slider_width, 20, 0.3, 2.0, sow_settings.standing_width, "Stand W", handle_color=ACCENT_ORANGE),
            Slider(20 + slider_spacing, slider_y, slider_width, 20, 0.3, 2.0, sow_settings.standing_height, "Stand H", handle_color=ACCENT_ORANGE),
            Slider(20 + slider_spacing * 2, slider_y, slider_width, 20, 0.3, 2.0, sow_settings.sitting_size, "Sit Size", handle_color=ACCENT_ORANGE),
            Slider(20 + slider_spacing * 3, slider_y, slider_width, 20, 0.3, 2.0, sow_settings.lying_width, "Lie W", handle_color=ACCENT_ORANGE),
            Slider(20 + slider_spacing * 4, slider_y, slider_width, 20, 0.3, 2.0, sow_settings.lying_height, "Lie H", handle_color=ACCENT_ORANGE),
        ]
        
        # Camera for pan and zoom
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        
        # History recording for playback
        self.history: List[HistoryFrame] = []
        self.history_max_duration = 120.0  # Keep 2 minutes of history for replay
        self.record_interval = 1/30  # Record at 30fps
        self.last_record_time = 0.0
        
        # Event replay buttons (clickable areas for each event)
        self.event_buttons: List[Tuple[pygame.Rect, CrushingEvent]] = []
        
        # Playback state
        self.playback_mode = False
        self.playback_time = 0.0
        self.playback_start_time = 0.0
        self.playback_end_time = 0.0
        self.playback_event_time = 0.0  # Time of the crushing event
        self.playback_speed = 1.0
        self.playback_slider = Slider(200, SCREEN_HEIGHT - 85, 400, 20, 0, 10, 5, "Timeline", handle_color=ACCENT_ORANGE)
        self.exit_playback_button = Button(SCREEN_WIDTH - 120, SCREEN_HEIGHT - 100, 110, 35, "Exit Replay", ACCENT_RED)
        
        # Pending playback (waiting to record post-event)
        self.pending_playback = False
        self.pending_event_time = 0.0  # Time of the FIRST event that triggered recording
        self.latest_event_time = 0.0   # Time of the LATEST event (to extend recording if needed)
        self.post_event_duration = 5.0  # Record 5 seconds after event
        
    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0  # Delta time in seconds
            
            self.handle_events()
            
            if self.playback_mode:
                # Update playback
                self.update_playback(dt)
            elif self.pending_playback:
                # Continue recording after event for post-event duration
                self.update(dt * self.speed)
                
                # Check if we've recorded enough post-event for the LATEST event
                if self.time >= self.latest_event_time + self.post_event_duration:
                    self.finalize_playback()
            elif not self.paused:
                self.update(dt * self.speed)
                
            self.draw()
            
        pygame.quit()
    
    def update_playback(self, dt: float):
        """Update playback state"""
        if not self.paused:
            self.playback_time += dt * self.playback_speed
            
            # Loop playback
            if self.playback_time > self.playback_end_time:
                self.playback_time = self.playback_start_time
            elif self.playback_time < self.playback_start_time:
                self.playback_time = self.playback_end_time
        
        # Update slider to match playback time
        self.playback_slider.value = self.playback_time - self.playback_start_time
        
        # Apply the frame
        frame = self.get_interpolated_frame(self.playback_time)
        if frame:
            self.apply_playback_frame(frame)
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            # Handle camera pan/zoom first
            if self.camera.handle_event(event, SCREEN_HEIGHT - CONTROL_PANEL_HEIGHT):
                continue
            
            # Handle playback-specific controls
            if self.playback_mode:
                if self.exit_playback_button.handle_event(event):
                    self.playback_mode = False
                    self.paused = True
                    # Restore to last recorded state
                    if self.history:
                        self.apply_playback_frame(self.history[-1])
                    continue
                
                if self.playback_slider.handle_event(event):
                    self.playback_time = self.playback_start_time + self.playback_slider.value
                    frame = self.get_interpolated_frame(self.playback_time)
                    if frame:
                        self.apply_playback_frame(frame)
                    continue
                
                if self.play_button.handle_event(event):
                    self.paused = not self.paused
                    continue
                    
                continue  # Skip other controls in playback mode
                
            # Handle UI elements
            if self.parameter_editor.handle_event(event):
                continue
                
            if self.play_button.handle_event(event):
                self.paused = not self.paused
            
            if self.add_sow_button.handle_event(event):
                self.add_sow()
            
            if self.add_piglet_button.handle_event(event):
                self.add_piglet()
            
            if self.reset_view_button.handle_event(event):
                self.camera.reset()
                
            if self.speed_slider.handle_event(event):
                self.speed = self.speed_slider.value
            
            # Handle sow dimension sliders
            for i, slider in enumerate(self.sow_sliders):
                if slider.handle_event(event):
                    if i == 0:
                        sow_settings.standing_width = slider.value
                    elif i == 1:
                        sow_settings.standing_height = slider.value
                    elif i == 2:
                        sow_settings.sitting_size = slider.value
                    elif i == 3:
                        sow_settings.lying_width = slider.value
                    elif i == 4:
                        sow_settings.lying_height = slider.value
                    # Save settings and update all sows
                    sow_settings.save()
                    for sow in self.sows:
                        sow._update_dimensions()
                
            # Handle pig selection
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    # Check for event button clicks (replay past events)
                    for btn_rect, crush_event in self.event_buttons:
                        if btn_rect.collidepoint(event.pos):
                            self.replay_event(crush_event)
                            break
                    
                    if event.pos[1] < SCREEN_HEIGHT - CONTROL_PANEL_HEIGHT:
                        # Convert screen coordinates to world coordinates
                        world_x, world_y = self.camera.screen_to_world(event.pos[0], event.pos[1])
                        clicked_pig = None
                        
                        # Check sows first (they're bigger)
                        for sow in self.sows:
                            if sow.contains_point(world_x, world_y):
                                clicked_pig = sow
                                break
                                
                        # Check piglets
                        if not clicked_pig:
                            for piglet in self.piglets:
                                if piglet.contains_point(world_x, world_y):
                                    clicked_pig = piglet
                                    break
                        
                        # Deselect all pigs
                        for pig in self.sows + self.piglets:
                            pig.selected = False
                            
                        if clicked_pig:
                            clicked_pig.selected = True
                            self.parameter_editor.show(clicked_pig, SCREEN_WIDTH, SCREEN_HEIGHT)
                        
    def record_history(self):
        """Record current state to history"""
        sow_snapshots = [sow.get_snapshot() for sow in self.sows]
        piglet_snapshots = [piglet.get_snapshot() for piglet in self.piglets]
        
        frame = HistoryFrame(
            time=self.time,
            sow_snapshots=sow_snapshots,
            piglet_snapshots=piglet_snapshots
        )
        self.history.append(frame)
        
        # Remove old history beyond max duration
        while self.history and self.history[0].time < self.time - self.history_max_duration:
            self.history.pop(0)
    
    def start_playback(self, event_time: float):
        """Start playback mode centered on an event (called after post-event recording)"""
        if not self.history:
            return
            
        self.playback_mode = True
        self.playback_event_time = event_time
        
        # Set timeline: 5 seconds before to 5 seconds after the event
        self.playback_start_time = max(self.history[0].time, event_time - 5.0)
        self.playback_end_time = min(self.history[-1].time, event_time + 5.0)
        self.playback_time = self.playback_start_time
        
        # Update slider range
        duration = self.playback_end_time - self.playback_start_time
        self.playback_slider.min_val = 0
        self.playback_slider.max_val = max(0.1, duration)  # Prevent zero range
        self.playback_slider.value = 0
        self.playback_slider.label = "Replay"
        
        self.paused = True  # Start paused at beginning
    
    def finalize_playback(self):
        """Called after post-event recording is complete"""
        self.pending_playback = False
        self.start_playback(self.pending_event_time)
    
    def add_sow(self):
        """Add a new sow to the simulation"""
        x = random.randint(self.pigpen.left + 60, self.pigpen.right - 60)
        y = random.randint(self.pigpen.top + 60, self.pigpen.bottom - 60)
        self.sows.append(Sow(x, y, self.next_id))
        self.next_id += 1
    
    def add_piglet(self):
        """Add a new piglet to the simulation"""
        x = random.randint(self.pigpen.left + 30, self.pigpen.right - 30)
        y = random.randint(self.pigpen.top + 30, self.pigpen.bottom - 30)
        self.piglets.append(Piglet(x, y, self.next_id))
        self.next_id += 1
    
    def replay_event(self, crush_event: CrushingEvent):
        """Replay a specific crushing event from history"""
        if not self.history:
            return
        
        event_time = crush_event.time
        
        # Check if we have history covering this event
        if self.history[0].time > event_time or self.history[-1].time < event_time:
            # Event is not in history range, can't replay
            return
        
        self.paused = True
        self.start_playback(event_time)
    
    def get_interpolated_frame(self, time: float) -> Optional[HistoryFrame]:
        """Get interpolated frame at given time"""
        if not self.history:
            return None
            
        # Find surrounding frames
        prev_frame = None
        next_frame = None
        
        for i, frame in enumerate(self.history):
            if frame.time <= time:
                prev_frame = frame
            if frame.time >= time and next_frame is None:
                next_frame = frame
                break
        
        if prev_frame is None:
            return self.history[0] if self.history else None
        if next_frame is None or prev_frame == next_frame:
            return prev_frame
            
        # Interpolate between frames
        t = (time - prev_frame.time) / (next_frame.time - prev_frame.time)
        
        interpolated_sows = []
        for prev_snap, next_snap in zip(prev_frame.sow_snapshots, next_frame.sow_snapshots):
            interpolated_sows.append(PigSnapshot(
                pig_id=prev_snap.pig_id,
                x=prev_snap.x + (next_snap.x - prev_snap.x) * t,
                y=prev_snap.y + (next_snap.y - prev_snap.y) * t,
                width=prev_snap.width + (next_snap.width - prev_snap.width) * t,
                height=prev_snap.height + (next_snap.height - prev_snap.height) * t,
                collision_width=prev_snap.collision_width + (next_snap.collision_width - prev_snap.collision_width) * t,
                collision_height=prev_snap.collision_height + (next_snap.collision_height - prev_snap.collision_height) * t,
                state=next_snap.state if t > 0.5 else prev_snap.state
            ))
        
        interpolated_piglets = []
        for prev_snap, next_snap in zip(prev_frame.piglet_snapshots, next_frame.piglet_snapshots):
            interpolated_piglets.append(PigSnapshot(
                pig_id=prev_snap.pig_id,
                x=prev_snap.x + (next_snap.x - prev_snap.x) * t,
                y=prev_snap.y + (next_snap.y - prev_snap.y) * t,
                width=prev_snap.width + (next_snap.width - prev_snap.width) * t,
                height=prev_snap.height + (next_snap.height - prev_snap.height) * t,
                collision_width=prev_snap.collision_width + (next_snap.collision_width - prev_snap.collision_width) * t,
                collision_height=prev_snap.collision_height + (next_snap.collision_height - prev_snap.collision_height) * t,
                crushed=next_snap.crushed if t > 0.5 else prev_snap.crushed
            ))
        
        return HistoryFrame(time=time, sow_snapshots=interpolated_sows, piglet_snapshots=interpolated_piglets)
    
    def apply_playback_frame(self, frame: HistoryFrame):
        """Apply a history frame to the pigs"""
        for snapshot in frame.sow_snapshots:
            for sow in self.sows:
                if sow.id == snapshot.pig_id:
                    sow.apply_snapshot(snapshot)
                    break
        
        for snapshot in frame.piglet_snapshots:
            for piglet in self.piglets:
                if piglet.id == snapshot.pig_id:
                    piglet.apply_snapshot(snapshot)
                    break
    
    def update(self, dt: float):
        self.time += dt
        
        # Record history periodically
        if self.time - self.last_record_time >= self.record_interval:
            self.record_history()
            self.last_record_time = self.time
        
        # Update all pigs
        for sow in self.sows:
            sow.update(dt, self.pigpen)
            
        for piglet in self.piglets:
            piglet.update(dt, self.pigpen)
            
        # Check for crushing events
        self.check_crushing()
        
    def check_crushing(self):
        current_overlaps = set()
        
        for piglet in self.piglets:
            piglet_rect = piglet.get_collision_rect()
            
            for sow in self.sows:
                sow_rect = sow.get_collision_rect()
                
                if piglet_rect.colliderect(sow_rect):
                    overlap_key = (piglet.id, sow.id)
                    current_overlaps.add(overlap_key)
                    
                    # Check for crushing event (dangerous state transition while overlapping)
                    if sow.is_dangerous_transition() and not piglet.crushed:
                        # Crush the piglet
                        piglet.crush()
                        # Record the crushing event
                        event = CrushingEvent(self.time, piglet.id, sow.id)
                        self.crushing_events.append(event)
                        # Record this frame
                        self.record_history()
                        
                        if not self.pending_playback:
                            # First event - start pending playback
                            self.pending_playback = True
                            self.pending_event_time = self.time
                            self.latest_event_time = self.time
                        else:
                            # Another event during recording - extend recording window
                            # but keep the first event time for replay
                            self.latest_event_time = self.time
                        
        self.active_overlaps = current_overlaps
        
    def draw(self):
        self.screen.fill(STRAW_COLOR)
        
        # Draw pigpen
        self.draw_pigpen()
        
        # Draw pigs first
        for sow in self.sows:
            sow.draw(self.screen, camera=self.camera)
            
        for piglet in self.piglets:
            piglet.draw(self.screen, camera=self.camera)
        
        # Draw overlap warnings on top of pigs
        self.draw_overlap_warnings()
            
        # Draw parameter editor
        self.parameter_editor.draw(self.screen)
        
        # Draw control panel
        self.draw_control_panel()
        
        pygame.display.flip()
        
    def draw_pigpen(self):
        # Get screen coordinates for pigpen
        left, top = self.camera.world_to_screen(self.pigpen.left, self.pigpen.top)
        right, bottom = self.camera.world_to_screen(self.pigpen.right, self.pigpen.bottom)
        width = right - left
        height = bottom - top
        screen_rect = pygame.Rect(left, top, width, height)
        
        # Draw pen background
        pygame.draw.rect(self.screen, LIGHT_BROWN, screen_rect)
        
        # Draw fence
        pygame.draw.rect(self.screen, BROWN, screen_rect, max(2, int(8 * self.camera.zoom)))
        
        # Draw fence posts
        post_spacing = 50 * self.camera.zoom
        post_size = max(2, int(10 * self.camera.zoom))
        
        for x in range(int(left), int(right), max(1, int(post_spacing))):
            pygame.draw.rect(self.screen, DARK_GRAY, (x - post_size//2, top - post_size, post_size, post_size * 2))
            pygame.draw.rect(self.screen, DARK_GRAY, (x - post_size//2, bottom - post_size, post_size, post_size * 2))
            
        for y in range(int(top), int(bottom), max(1, int(post_spacing))):
            pygame.draw.rect(self.screen, DARK_GRAY, (left - post_size, y - post_size//2, post_size * 2, post_size))
            pygame.draw.rect(self.screen, DARK_GRAY, (right - post_size, y - post_size//2, post_size * 2, post_size))
            
    def draw_overlap_warnings(self):
        """Draw warning indicators for overlapping pigs"""
        for piglet in self.piglets:
            piglet_rect = piglet.get_collision_rect()
            
            for sow in self.sows:
                sow_rect = sow.get_collision_rect()
                
                if piglet_rect.colliderect(sow_rect):
                    # Calculate intersection rectangle in world coordinates
                    intersect_left = max(piglet_rect.left, sow_rect.left)
                    intersect_top = max(piglet_rect.top, sow_rect.top)
                    intersect_right = min(piglet_rect.right, sow_rect.right)
                    intersect_bottom = min(piglet_rect.bottom, sow_rect.bottom)
                    
                    # Convert to screen coordinates
                    screen_left, screen_top = self.camera.world_to_screen(intersect_left, intersect_top)
                    screen_right, screen_bottom = self.camera.world_to_screen(intersect_right, intersect_bottom)
                    intersect_width = screen_right - screen_left
                    intersect_height = screen_bottom - screen_top
                    
                    # Draw blue overlay for intersection
                    if intersect_width > 0 and intersect_height > 0:
                        intersect_surface = pygame.Surface((int(intersect_width), int(intersect_height)), pygame.SRCALPHA)
                        intersect_surface.fill((*BLUE, 150))  # Blue with alpha
                        self.screen.blit(intersect_surface, (screen_left, screen_top))
                        # Draw border
                        pygame.draw.rect(self.screen, BLUE, 
                                        (screen_left, screen_top, intersect_width, intersect_height), 2)
                    
                    # Draw warning indicator
                    center_x = (piglet.x + sow.x) / 2
                    center_y = (piglet.y + sow.y) / 2
                    screen_center_x, screen_center_y = self.camera.world_to_screen(center_x, center_y)
                    
                    # Pulsing effect
                    pulse = abs(math.sin(self.time * 5)) * 0.5 + 0.5
                    radius = int((20 + pulse * 10) * self.camera.zoom)
                    
                    # Draw warning circle
                    if radius > 0:
                        warning_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                        alpha = int(150 * pulse)
                        pygame.draw.circle(warning_surface, (*RED, alpha), (radius, radius), radius)
                        self.screen.blit(warning_surface, (screen_center_x - radius, screen_center_y - radius))
                    
                    # Draw exclamation mark
                    font = pygame.font.Font(None, max(12, int(36 * self.camera.zoom)))
                    text = font.render("!", True, RED)
                    text_rect = text.get_rect(center=(screen_center_x, screen_center_y))
                    self.screen.blit(text, text_rect)
                    
    def draw_control_panel(self):
        # Draw panel background with gradient effect
        panel_rect = pygame.Rect(0, SCREEN_HEIGHT - CONTROL_PANEL_HEIGHT, SCREEN_WIDTH, CONTROL_PANEL_HEIGHT)
        pygame.draw.rect(self.screen, PANEL_BG, panel_rect)
        
        # Draw top accent line
        pygame.draw.line(self.screen, ACCENT_BLUE, (0, panel_rect.top), (SCREEN_WIDTH, panel_rect.top), 3)
        
        font = pygame.font.Font(None, 22)
        small_font = pygame.font.Font(None, 18)
        
        if self.pending_playback:
            # Recording mode - red accent
            pygame.draw.line(self.screen, ACCENT_RED, (0, panel_rect.top), (SCREEN_WIDTH, panel_rect.top), 3)
            
            time_since_latest = self.time - self.latest_event_time
            time_remaining = self.post_event_duration - time_since_latest
            
            events_in_window = sum(1 for e in self.crushing_events 
                                   if e.time >= self.pending_event_time and e.time <= self.latest_event_time)
            
            # Recording indicator with icon
            rec_x = SCREEN_WIDTH // 2 - 180
            pygame.draw.circle(self.screen, ACCENT_RED, (rec_x + 8, SCREEN_HEIGHT - 115), 6)
            record_text = font.render(f" REC  {events_in_window} event(s) - {time_remaining:.1f}s", True, TEXT_LIGHT)
            self.screen.blit(record_text, (rec_x + 20, SCREEN_HEIGHT - 122))
            
            # Progress bar
            progress = time_since_latest / self.post_event_duration
            bar_width = 300
            bar_x = SCREEN_WIDTH // 2 - 150
            bar_y = SCREEN_HEIGHT - 85
            pygame.draw.rect(self.screen, PANEL_SECTION, (bar_x, bar_y, bar_width, 12), border_radius=6)
            if progress > 0:
                pygame.draw.rect(self.screen, ACCENT_RED, (bar_x, bar_y, int(bar_width * progress), 12), border_radius=6)
            
        elif self.playback_mode:
            # Playback mode - orange accent
            pygame.draw.line(self.screen, ACCENT_ORANGE, (0, panel_rect.top), (SCREEN_WIDTH, panel_rect.top), 3)
            
            # Mode indicator
            mode_text = font.render(">> REPLAY MODE", True, ACCENT_ORANGE)
            self.screen.blit(mode_text, (20, SCREEN_HEIGHT - 130))
            
            # Play/pause button
            self.play_button.text = "> Play" if self.paused else "|| Pause"
            self.play_button.color = ACCENT_GREEN if self.paused else ACCENT_ORANGE
            self.play_button.draw(self.screen)
            
            # Timeline slider
            self.playback_slider.draw(self.screen)
            
            # Event marker on timeline
            if self.playback_slider.max_val > 0:
                event_offset = self.playback_event_time - self.playback_start_time
                event_normalized = event_offset / self.playback_slider.max_val
                marker_x = self.playback_slider.rect.x + event_normalized * self.playback_slider.rect.width
                pygame.draw.polygon(self.screen, ACCENT_RED, [
                    (marker_x, self.playback_slider.rect.y - 8),
                    (marker_x - 5, self.playback_slider.rect.y - 15),
                    (marker_x + 5, self.playback_slider.rect.y - 15)
                ])
            
            # Exit button
            self.exit_playback_button.draw(self.screen)
            
            # Time info
            current_offset = self.playback_time - self.playback_start_time
            total_duration = self.playback_end_time - self.playback_start_time
            time_info = small_font.render(f"{current_offset:.1f}s / {total_duration:.1f}s", True, TEXT_DIM)
            self.screen.blit(time_info, (self.playback_slider.rect.x, SCREEN_HEIGHT - 55))
            
            # Event info
            event_offset = self.playback_event_time - self.playback_start_time
            event_info = small_font.render(f"Event @ {event_offset:.1f}s", True, ACCENT_RED)
            self.screen.blit(event_info, (self.playback_slider.rect.right - 80, SCREEN_HEIGHT - 55))
            
        else:
            # Normal mode
            # Status and time info (top left)
            time_text = font.render(f"Time: {self.time:.1f}s", True, TEXT_LIGHT)
            self.screen.blit(time_text, (520, SCREEN_HEIGHT - 138))
            
            status_color = ACCENT_RED if self.paused else ACCENT_GREEN
            status_text = small_font.render("PAUSED" if self.paused else "RUNNING", True, status_color)
            self.screen.blit(status_text, (520, SCREEN_HEIGHT - 118))
            
            # Play/pause button with dynamic styling
            self.play_button.text = "> Play" if self.paused else "|| Pause"
            self.play_button.color = ACCENT_GREEN if self.paused else ACCENT_RED
            self.play_button.draw(self.screen)
            
            # Add buttons
            self.add_piglet_button.draw(self.screen)
            self.add_sow_button.draw(self.screen)
            
            # Speed slider
            self.speed_slider.draw(self.screen)
            
            # Sow dimension sliders
            for slider in self.sow_sliders:
                slider.draw(self.screen)
            
            # View controls (right side)
            self.reset_view_button.draw(self.screen)
            
            zoom_text = small_font.render(f"Zoom: {self.camera.zoom:.1f}x", True, TEXT_DIM)
            self.screen.blit(zoom_text, (SCREEN_WIDTH - 100, SCREEN_HEIGHT - 95))
            
            # Crushing events panel (right section)
            self.draw_metrics()
        
    def draw_metrics(self):
        font = pygame.font.Font(None, 22)
        small_font = pygame.font.Font(None, 18)
        
        # Clear event buttons
        self.event_buttons = []
        
        # Events section background
        section_rect = pygame.Rect(SCREEN_WIDTH - 400, SCREEN_HEIGHT - 145, 390, 135)
        pygame.draw.rect(self.screen, PANEL_SECTION, section_rect, border_radius=8)
        
        # Section header
        pygame.draw.rect(self.screen, ACCENT_RED, 
                        (section_rect.x, section_rect.y, section_rect.width, 24), 
                        border_top_left_radius=8, border_top_right_radius=8)
        title = font.render(f"! CRUSHING EVENTS ({len(self.crushing_events)})", True, TEXT_LIGHT)
        self.screen.blit(title, (section_rect.x + 10, section_rect.y + 4))
        
        # Recent events (show last 4) - make them clickable
        y_offset = SCREEN_HEIGHT - 115
        recent_events = self.crushing_events[-4:] if self.crushing_events else []
        
        for event in reversed(recent_events):
            # Check if this event can be replayed (has history covering the event)
            can_replay = (self.history and 
                         self.history[0].time <= event.time and 
                         self.history[-1].time >= event.time)
            
            # Create button rect
            btn_rect = pygame.Rect(section_rect.x + 5, y_offset - 2, section_rect.width - 10, 22)
            
            # Hover effect
            mouse_pos = pygame.mouse.get_pos()
            is_hovered = btn_rect.collidepoint(mouse_pos) and can_replay
            
            if can_replay:
                self.event_buttons.append((btn_rect, event))
                if is_hovered:
                    pygame.draw.rect(self.screen, PANEL_BG, btn_rect, border_radius=4)
                    pygame.draw.rect(self.screen, ACCENT_BLUE, btn_rect, 1, border_radius=4)
            
            # Draw event text
            text_color = ACCENT_BLUE if (can_replay and is_hovered) else (TEXT_LIGHT if can_replay else TEXT_DIM)
            event_text = small_font.render(
                f"t={event.time:.1f}s  Piglet #{event.piglet_id} → Sow #{event.sow_id}",
                True, text_color
            )
            self.screen.blit(event_text, (section_rect.x + 25, y_offset + 2))
            
            # Draw replay indicator
            if can_replay:
                icon_color = ACCENT_BLUE if is_hovered else TEXT_DIM
                replay_text = small_font.render(">", True, icon_color)
                self.screen.blit(replay_text, (section_rect.x + 10, y_offset + 2))
            
            y_offset += 24
            
        if not self.crushing_events:
            no_events = font.render("No events recorded", True, TEXT_DIM)
            self.screen.blit(no_events, (section_rect.x + 10, SCREEN_HEIGHT - 95))


if __name__ == "__main__":
    simulation = Simulation()
    simulation.run()
