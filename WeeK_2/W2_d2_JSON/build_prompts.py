"""Build the 3 image prompts and 1 video prompt from tamil_prompt.json.

Run:  python3 build_prompts.py
Only tamil_prompt.json is edited by hand. Each variant copies it, applies its
own change, and the script checks that nothing else moved.
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "prompts"
# SCALE = Subject, Composition, Action, Location, Aesthetic (+ avoid list)
REQUIRED = ["subject",
            "composition.camera", "composition.aspect_ratio",
            "action",
            "location.setting.place", "location.setting.era",
            "location.setting.time_of_day",
            "aesthetic.lighting", "aesthetic.palette", "aesthetic.style",
            "avoid"]

# file name -> {field path: new value}
VARIANTS = {
    "image_1_base": {},
    "image_2_golden_hour": {
        "location.setting.time_of_day": "golden hour"},
    "image_3_close_up": {
        "composition.camera.shot": "close-up of her hands tying the jasmine buds"},
    "video_motion": {"motion": {
        "subject_motion": "her fingers loop the banana fibre and pull one knot "
                          "tight around a pair of jasmine buds",
        "camera_move": "slow, steady slide from left to right",
        "duration_seconds": 5}},
}


def get_field(data, path):
    for key in path.split("."):
        data = data.get(key) if isinstance(data, dict) else None
    return data


def set_field(data, path, value):
    *parents, last = path.split(".")
    for key in parents:
        data = data[key]
    data[last] = value


def changed_fields(old, new, prefix=""):
    """List every field path that differs between two prompts."""
    changes = []
    for key in list(dict.fromkeys([*old, *new])):
        a, b = old.get(key), new.get(key)
        if isinstance(a, dict) and isinstance(b, dict):
            changes += changed_fields(a, b, f"{prefix}{key}.")
        elif a != b:
            changes.append(prefix + key)
    return changes


def main():
    base = json.loads((HERE / "tamil_prompt.json").read_text(encoding="utf-8"))
    missing = [f for f in REQUIRED if not get_field(base, f)]
    if missing:
        raise SystemExit(f"tamil_prompt.json is missing: {', '.join(missing)}")

    OUT.mkdir(exist_ok=True)
    for name, edits in VARIANTS.items():
        prompt = copy.deepcopy(base)
        for path, value in edits.items():
            set_field(prompt, path, value)
        changes = changed_fields(base, prompt)
        if changes != list(edits):
            raise SystemExit(f"{name}: expected {list(edits)}, got {changes}")
        (OUT / f"{name}.json").write_text(
            json.dumps(prompt, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        print(f"{name:<22} changed: {', '.join(changes) or 'nothing (base)'}")


if __name__ == "__main__":
    main()
