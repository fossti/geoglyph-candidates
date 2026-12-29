import argparse
import os
import platform
import random
import shutil
import subprocess
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
import yaml


def read_config(path):
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or set(config) != {"model", "data", "seed", "train"}:
        raise ValueError("Нужны разделы model, data, seed, train")
    if type(config["seed"]) is not int or not 0 <= config["seed"] < 2**32 - 2:
        raise ValueError("Некорректный seed")
    for key in ("epochs", "imgsz", "batch"):
        value = config["train"].get(key)
        if type(value) is not int or value < 1:
            raise ValueError(f"{key} должен быть положительным целым числом")
    return config


def train(path):
    config = read_config(path)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    seed = config["seed"]
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    device = 0 if torch.cuda.is_available() else "cpu"

    from ultralytics import YOLO, settings

    settings.update({"tensorboard": True})
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run = Path("runs").resolve() / f"{path.stem}_{stamp}"
    run.mkdir(parents=True)
    shutil.copyfile(path, run / "config.yaml")
    (run / "commit.txt").write_text(commit + "\n", encoding="utf-8")
    packages = ["torch", "torchvision", "ultralytics", "numpy", "PyYAML", "tensorboard"]
    versions = [f"{name}=={version(name)}" for name in packages]
    hardware = torch.cuda.get_device_name(0) if device == 0 else "CPU"
    versions.extend([f"Python {platform.python_version()}", hardware, f"CUDA {torch.version.cuda}"])
    (run / "versions.txt").write_text("\n".join(versions) + "\n", encoding="utf-8")

    model = YOLO(config["model"])
    model.train(data=config["data"], project=str(run.parent), name=run.name,
                exist_ok=True, save=True, val=True, device=device, seed=seed,
                **config["train"])
    print(f"RUN_DIR={run}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Обучение YOLO по настройкам YAML")
    parser.add_argument("--config", type=Path, required=True)
    train(parser.parse_args().config)
