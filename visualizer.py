
from collections import defaultdict

import matplotlib.pyplot as plt
from matplotlib.widgets import Button, Slider
from matplotlib.path import Path
from matplotlib.lines import Line2D
from matplotlib.colors import is_color_like
from matplotlib.backend_bases import KeyEvent

from classes import MapData, Zone


Position = tuple[float, float]
Frame = dict[int, Position | None]


class Visualizer:
    """Visualize the drone routing simulation."""

    BACKGROUND = "#0f172a"
    PANEL = "#1e293b"
    TEXT = "#f8fafc"
    MUTED = "#94a3b8"
    DRONE = "#67e8f9"

    COLORS = {
        "start": "#22c55e",
        "end": "#22c55e",
        "normal": "#3b82f6",
        "priority": "#eab308",
        "restricted": "#f97316",
        "blocked": "#ef4444",
    }

    def __init__(
        self,
        map_data: MapData,
        frames: list[Frame]
    ) -> None:
        """Initialize the visualizer with simulation data."""

        if not frames:
            raise ValueError("No simulation frames available")

        self.map_data = map_data
        self.zones = map_data.graph.zones
        self.connections = map_data.graph.connections

        self.start_hub = map_data.start_hub
        self.end_hub = map_data.end_hub
        self.total_drones = map_data.nb_drones

        self.frames = frames
        self.turn = 0
        self.max_turn = len(frames) - 1

        self.paused = True
        self.syncing_slider = False

        self.fig, self.ax = plt.subplots(figsize=(16, 9))

        self.fig.patch.set_facecolor(self.BACKGROUND)

        self.fig.subplots_adjust(
            left=0.05,
            right=0.95,
            bottom=0.26,
            top=0.77
        )

        self.fig.suptitle(
            "FLY-IN",
            fontsize=26,
            fontweight="bold",
            color=self.TEXT,
            y=0.97
        )

        self.fig.text(
            0.5,
            0.925,
            "AUTONOMOUS DRONE ROUTING SIMULATOR",
            ha="center",
            color=self.MUTED,
            fontsize=11
        )

        self.marker = self.create_drone_marker()

        self.create_statistics()
        self.create_controls()

        self.timer = self.fig.canvas.new_timer(interval=600)
        self.timer.add_callback(self.update)

        self.fig.canvas.mpl_connect(
            "key_press_event",
            self.keyboard_control
        )

        self.render()

    def create_drone_marker(self) -> Path:
        """Create a drone-shaped vector marker."""

        vertices = [
            (-0.3, -0.3),
            (-1.0, -0.7),
            (-0.7, -1.0),
            (0.0, -0.4),
            (0.7, -1.0),
            (1.0, -0.7),
            (0.3, -0.3),
            (0.3, 0.3),
            (1.0, 0.7),
            (0.7, 1.0),
            (0.0, 0.4),
            (-0.7, 1.0),
            (-1.0, 0.7),
            (-0.3, 0.3),
            (-0.3, -0.3),
        ]

        return Path(vertices, closed=True)

    def get_zone_color(self, zone: Zone) -> str:
        """Return the display color of a zone."""

        if zone.name == self.start_hub:
            return self.COLORS["start"]

        if zone.name == self.end_hub:
            return self.COLORS["end"]

        if zone.color != "none" and is_color_like(zone.color):
            return zone.color

        return self.COLORS.get(
            zone.zone_type,
            "#64748b"
        )

    def create_statistics(self) -> None:
        """Create dashboard statistics."""

        statistics = [
            (0.17, "TOTAL DRONES"),
            (0.39, "ACTIVE DRONES"),
            (0.61, "DELIVERED"),
            (0.83, "SIMULATION TURN"),
        ]

        for x, label in statistics:
            self.fig.text(
                x,
                0.875,
                label,
                color=self.MUTED,
                fontsize=11,
                ha="center"
            )

        self.total_text = self.fig.text(
            0.17, 0.825,
            str(self.total_drones),
            color="#38bdf8",
            fontsize=25,
            fontweight="bold",
            ha="center"
        )

        self.active_text = self.fig.text(
            0.39, 0.825,
            str(self.total_drones),
            color="#eab308",
            fontsize=25,
            fontweight="bold",
            ha="center"
        )

        self.delivered_text = self.fig.text(
            0.61, 0.825,
            "0",
            color="#22c55e",
            fontsize=25,
            fontweight="bold",
            ha="center"
        )

        self.turn_text = self.fig.text(
            0.83, 0.825,
            f"0 / {self.max_turn}",
            color=self.TEXT,
            fontsize=25,
            fontweight="bold",
            ha="center"
        )

    def update_statistics(self) -> None:
        """Update simulation counters."""

        frame = self.frames[self.turn]

        delivered = sum(
            position is None
            for position in frame.values()
        )

        active = self.total_drones - delivered

        self.active_text.set_text(str(active))
        self.delivered_text.set_text(str(delivered))

        self.turn_text.set_text(
            f"{self.turn} / {self.max_turn}"
        )

    def draw_connections(self) -> None:
        """Draw bidirectional graph connections once."""

        for source, neighbors in self.connections.items():

            for target, capacity in neighbors.items():

                if source >= target:
                    continue

                a = self.zones[source]
                b = self.zones[target]

                self.ax.plot(
                    [a.x, b.x],
                    [a.y, b.y],
                    color="#475569",
                    linewidth=1.5 + min(capacity, 4) * 0.5,
                    alpha=0.85,
                    zorder=1
                )

                if capacity > 1:
                    x = (a.x + b.x) / 2
                    y = (a.y + b.y) / 2

                    self.ax.annotate(
                        f"cap:{capacity}",
                        (x, y),
                        xytext=(0, 8),
                        textcoords="offset points",
                        color=self.MUTED,
                        fontsize=8,
                        ha="center"
                    )

    def draw_zones(self) -> None:
        """Draw zones and their capacities."""

        for zone in self.zones.values():

            color = self.get_zone_color(zone)

            self.ax.scatter(
                zone.x,
                zone.y,
                s=900,
                color=color,
                alpha=0.08,
                zorder=2
            )

            self.ax.scatter(
                zone.x,
                zone.y,
                s=550,
                color=color,
                alpha=0.15,
                zorder=2
            )

            self.ax.scatter(
                zone.x,
                zone.y,
                s=300,
                color=color,
                edgecolors=self.COLORS.get(
                    zone.zone_type, self.TEXT
                ),
                linewidths=2,
                zorder=3
            )

            self.ax.annotate(
                zone.name,
                (zone.x, zone.y),
                xytext=(0, -19),
                textcoords="offset points",
                color=self.TEXT,
                fontsize=9,
                ha="center"
            )

            if zone.name == self.start_hub:
                label = "START"

            elif zone.name == self.end_hub:
                label = "GOAL"

            else:
                label = (
                    f"{zone.zone_type} | "
                    f"cap:{zone.max_drones}"
                )

            self.ax.annotate(
                label,
                (zone.x, zone.y),
                xytext=(0, -31),
                textcoords="offset points",
                color=self.MUTED,
                fontsize=7,
                ha="center"
            )

    def draw_map(self) -> None:
        """Render the graph topology."""

        self.ax.clear()
        self.ax.set_facecolor(self.BACKGROUND)

        self.draw_connections()
        self.draw_zones()

        self.ax.set_aspect("equal")
        self.ax.margins(0.20)

        self.ax.set_xticks([])
        self.ax.set_yticks([])

        for spine in self.ax.spines.values():
            spine.set_visible(False)

    def draw_drones(self) -> None:
        """Draw active drones and group shared positions."""

        frame = self.frames[self.turn]

        grouped: dict[Position, list[int]] = defaultdict(list)

        for drone_id, position in frame.items():

            if position is None:
                continue

            grouped[position].append(drone_id)

        for position, drone_ids in grouped.items():

            x, y = position

            self.ax.scatter(
                x,
                y,
                marker=self.marker,
                s=200,
                color=self.DRONE,
                edgecolors="white",
                linewidths=0.8,
                zorder=5
            )

            if len(drone_ids) == 1:
                label = f"D{drone_ids[0]}"

            elif len(drone_ids) <= 3:
                label = ", ".join(
                    f"D{drone_id}"
                    for drone_id in drone_ids
                )

            else:
                label = f"{len(drone_ids)} drones"

            self.ax.annotate(
                label,
                (x, y),
                xytext=(0, 18),
                textcoords="offset points",
                color=self.DRONE,
                fontsize=9,
                fontweight="bold",
                ha="center",
                zorder=6
            )

    def draw_legend(self) -> None:
        """Display zone type information."""

        handles: list[Line2D] = []

        for name, color in self.COLORS.items():

            if name in ("start", "end"):
                continue

            handles.append(
                Line2D(
                    [0], [0],
                    marker="o",
                    linestyle="None",
                    markerfacecolor=color,
                    markeredgecolor=color,
                    markersize=8,
                    label=name.capitalize()
                )
            )

        handles.append(
            Line2D(
                [0], [0],
                marker=self.marker,
                linestyle="None",
                markerfacecolor=self.DRONE,
                markeredgecolor=self.DRONE,
                markersize=9,
                label="Drone"
            )
        )

        self.ax.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.04),
            ncol=5,
            facecolor=self.BACKGROUND,
            edgecolor="none",
            labelcolor=self.TEXT,
            fontsize=9
        )

    def render(self) -> None:
        """Render the selected simulation turn."""

        self.draw_map()
        self.draw_drones()
        self.draw_legend()
        self.update_statistics()

        self.syncing_slider = True
        self.turn_slider.set_val(self.turn)
        self.syncing_slider = False

        completed = all(
            position is None
            for position in self.frames[self.turn].values()
        )

        if self.turn == self.max_turn and completed:

            self.status_text.set_text("MISSION COMPLETED")
            self.status_text.set_color("#22c55e")

        elif self.paused:

            self.status_text.set_text("PAUSED")
            self.status_text.set_color("#eab308")

        else:

            self.status_text.set_text("SIMULATION RUNNING")
            self.status_text.set_color("#38bdf8")

        self.pause_button.label.set_text(
            "Play" if self.paused else "Pause"
        )

        self.fig.canvas.draw_idle()

    def update(self) -> None:
        """Advance the simulation by one turn."""

        if self.paused:
            return

        if self.turn < self.max_turn:
            self.turn += 1

        if self.turn == self.max_turn:
            self.paused = True
            self.timer.stop()

        self.render()

    def pause(self) -> None:
        """Pause automatic playback."""

        self.paused = True
        self.timer.stop()

    def toggle_pause(self, _: object) -> None:
        """Start or pause automatic playback."""

        if self.max_turn == 0:
            return

        if not self.paused:
            self.pause()

        else:

            if self.turn == self.max_turn:
                self.turn = 0

            self.paused = False
            self.timer.start()

        self.render()

    def restart(self, _: object) -> None:
        """Return to the first turn."""

        self.pause()
        self.turn = 0
        self.render()

    def previous_turn(self, _: object) -> None:
        """Move one turn backward."""

        self.pause()
        self.turn = max(0, self.turn - 1)
        self.render()

    def next_turn(self, _: object) -> None:
        """Move one turn forward."""

        self.pause()
        self.turn = min(self.max_turn, self.turn + 1)
        self.render()

    def select_turn(self, value: float) -> None:
        """Jump to a specific simulation turn."""

        if self.syncing_slider:
            return

        self.pause()

        self.turn = min(
            self.max_turn,
            max(0, int(value))
        )

        self.render()

    def change_speed(self, speed: float) -> None:
        """Update playback speed."""

        self.timer.interval = int(600 / speed)

    def keyboard_control(self, event: KeyEvent) -> None:
        """Handle keyboard navigation."""

        if event.key == "right":
            self.next_turn(None)

        elif event.key == "left":
            self.previous_turn(None)

        elif event.key == " ":
            self.toggle_pause(None)

        elif event.key == "r":
            self.restart(None)

    def create_controls(self) -> None:
        """Create buttons and sliders."""
        restart_ax = self.fig.add_axes(
            (0.08, 0.065, 0.12, 0.045)
        )

        previous_ax = self.fig.add_axes(
            (0.22, 0.065, 0.12, 0.045)
        )

        pause_ax = self.fig.add_axes(
            (0.36, 0.065, 0.12, 0.045)
        )

        next_ax = self.fig.add_axes(
            (0.50, 0.065, 0.12, 0.045)
        )

        speed_ax = self.fig.add_axes(
            (0.73, 0.078, 0.17, 0.022)
        )

        turn_ax = self.fig.add_axes(
            (0.15, 0.155, 0.70, 0.025)
        )

        self.restart_button = Button(
            restart_ax,
            "Restart",
            color=self.PANEL,
            hovercolor="#475569"
        )

        self.previous_button = Button(
            previous_ax,
            "< Previous",
            color=self.PANEL,
            hovercolor="#475569"
        )

        self.pause_button = Button(
            pause_ax,
            "Play",
            color="#166534",
            hovercolor="#15803d"
        )

        self.next_button = Button(
            next_ax,
            "Next >",
            color=self.PANEL,
            hovercolor="#475569"
        )

        buttons = [
            self.restart_button,
            self.previous_button,
            self.pause_button,
            self.next_button
        ]

        for button in buttons:
            button.label.set_color(self.TEXT)
            button.label.set_fontsize(10)

        self.turn_slider = Slider(
            turn_ax,
            "Turn",
            0,
            max(1, self.max_turn),
            valinit=0,
            valstep=1,
            color="#38bdf8",
            valfmt="%d"
        )

        if self.max_turn == 0:
            self.turn_slider.set_active(False)

        self.speed_slider = Slider(
            speed_ax,
            "Speed",
            0.25,
            4.0,
            valinit=1.0,
            valstep=0.25,
            color="#22c55e",
            valfmt="%1.2fx"
        )

        for slider in (
            self.turn_slider,
            self.speed_slider
        ):
            slider.label.set_color(self.TEXT)
            slider.valtext.set_color(self.TEXT)

        self.restart_button.on_clicked(self.restart)

        self.previous_button.on_clicked(
            self.previous_turn
        )

        self.pause_button.on_clicked(
            self.toggle_pause
        )

        self.next_button.on_clicked(self.next_turn)

        self.turn_slider.on_changed(self.select_turn)

        self.speed_slider.on_changed(
            self.change_speed
        )

        self.status_text = self.fig.text(
            0.5,
            0.215,
            "PAUSED",
            ha="center",
            color="#eab308",
            fontsize=10,
            fontweight="bold"
        )

        self.fig.text(
            0.5,
            0.025,
            "SPACE: Play/Pause | "
            "LEFT/RIGHT: Change Turn | "
            "R: Restart",
            ha="center",
            color=self.MUTED,
            fontsize=9
        )

    def show(self) -> None:
        """Display the graphical interface."""

        try:
            plt.show()
        finally:
            self.timer.stop()
