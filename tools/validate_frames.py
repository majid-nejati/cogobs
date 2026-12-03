from cogobs.cli import FRAMES, build_frames
from cogobs.frames import read_frames


def main() -> None:
    if not FRAMES.is_file():
        build_frames()
    count = sum(1 for _ in read_frames(FRAMES))
    print(f"Validated {count} frames from {FRAMES}")


if __name__ == "__main__":
    main()
