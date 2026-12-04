import argparse
from datetime import UTC, datetime
from pathlib import Path

from cogobs.config import load as load_config
from cogobs.config import mode_sla
from cogobs.ops import save_state, select_mode


def main() -> None:
    parser = argparse.ArgumentParser(description="Select and persist an operations triage mode")
    parser.add_argument("--queue-size", type=int, required=True)
    parser.add_argument("--config", type=Path, default=Path("config/dev.yaml"))
    parser.add_argument("--state", type=Path, default=Path("data/triage_state.json"))
    args = parser.parse_args()

    config = load_config(args.config)
    mode = select_mode(config, args.queue_size)
    state = {
        "mode": mode,
        "queue_size": args.queue_size,
        "sla_hours": mode_sla(config, mode),
        "updated_at": datetime.now(UTC).isoformat(),
    }
    save_state(args.state, state)
    print(f"Selected {mode} triage mode ({state['sla_hours']}h SLA).")


if __name__ == "__main__":
    main()
