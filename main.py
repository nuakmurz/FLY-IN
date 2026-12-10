
import argparse

from parser import MapParser
from algorithms.alternative_routes import find_alternative_routes
from simulation.simulation import Simulation


def main() -> None:
    """Run the drone routing simulation."""
    parser = argparse.ArgumentParser(
        description="Fly-in Drone Routing Simulator"
    )
    parser.add_argument(
        "map_file",
        help="Path to the map file"
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Enable graphical visualization"
    )
    args = parser.parse_args()
    try:
        data = MapParser(args.map_file).parse()
        paths = find_alternative_routes(
            data.graph,
            data.start_hub,
            data.end_hub,
            data.nb_drones
        )
        if not paths:
            raise ValueError("No path to destination")
        sim = Simulation(data, paths)
        sim.run(record_frames=args.gui)
        if args.gui:
            from visualizer import Visualizer
            visualizer = Visualizer(data, sim.frames)
            visualizer.show()
    except ImportError as error:
        print(f"Import error: {error}")

    except (OSError, ValueError) as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()
